"""给 wickedmod.dll 打 FName->宽字符 语义修复补丁（适配 UE5.8）。

根因：5.6 的 FName::ToString(FString&) 会把文本写进调用方预置缓冲区，5.8 改为整体替换
FString（Data 指向新堆块）。mod 的 0x1FCC0 只从结构里读 Num，于是宽字符名恒为空 ->
类继承比对恒假 -> 物品库/生物库全 0。

做法：把 0x1FCC0 整体替换为 shim，直接从 FNamePool 解析名字（不调用引擎 ToString，
不用堆、不加锁），写进调用方缓冲区并回填长度。

用法: python build_fix.py <输入dll> <输出dll> [pool_rva] [--count]
"""
import os
import struct
import sys

import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

POOL_RVA_DEFAULT = 0xA791DC0
GETBASE_RVA = 0x2BA90      # mod 内 GetModuleHandle(NULL) 跳板
TARGET_FUNC = 0x1FCC0      # NameToWide(fname, buf, cap, &len) -> bool

SHIM_ASM = """
    push rbx
    push rsi
    push rdi
    push r12
    push r13
    sub rsp, 0x30
{c1}
    mov rbx, rdx
    mov r12d, r8d
    mov rdi, r9
    mov esi, dword ptr [rcx]
    call {getbase}
    add rax, {pool}
{c2}
    mov ecx, esi
    shr ecx, 16
    mov rax, qword ptr [rax + 0x10 + rcx*8]
    test rax, rax
    jnz haveblk
    xor r8d, r8d
    xor r9d, r9d
    jmp empty
haveblk:
    mov ecx, esi
    and ecx, 0xFFFF
    lea r13, [rax + rcx*2]
    movzx r8d, word ptr [r13]
    lea r9, [r13 + 2]
empty:
    mov edx, r8d
    shr edx, 6
    cmp edx, r12d
    jle clamped
    mov edx, r12d
clamped:
    test rdi, rdi
    je nolen
    mov dword ptr [rdi], edx
nolen:
    test rbx, rbx
    je done
    xor ecx, ecx
    test edx, edx
    jle nullterm
    test r8d, 1
    jnz wloop
aloop:
    movzx eax, byte ptr [r9 + rcx]
    mov word ptr [rbx + rcx*2], ax
    inc ecx
    cmp ecx, edx
    jl aloop
    jmp nullterm
wloop:
    mov ax, word ptr [r9 + rcx*2]
    mov word ptr [rbx + rcx*2], ax
    inc ecx
    cmp ecx, edx
    jl wloop
nullterm:
    mov word ptr [rbx + rcx*2], 0
done:
{c3}
    mov al, 1
    add rsp, 0x30
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbx
    ret
"""


def fix_counter_disps(code, base_rva, counter_rva):
    body = bytearray(code)
    idx = 0
    off = 0
    while off < len(body) - 6:
        if body[off] == 0xFF and body[off + 1] == 0x05:
            disp = counter_rva + idx * 4 - (base_rva + off + 6)
            body[off + 2:off + 6] = struct.pack('<i', disp)
            idx += 1
            off += 6
            continue
        off += 1
    return bytes(body), idx


def add_section(pe, body, name, rva, code, characteristics):
    fa = pe.OPTIONAL_HEADER.FileAlignment
    sa = pe.OPTIONAL_HEADER.SectionAlignment
    n = pe.FILE_HEADER.NumberOfSections
    hdr_end = pe.FILE_HEADER.SizeOfOptionalHeader + pe.DOS_HEADER.e_lfanew + 24
    first_raw = min(s.PointerToRawData for s in pe.sections if s.SizeOfRawData)
    need = hdr_end + (n + 1) * 40
    if need > first_raw:
        raise SystemExit('no room for another section header (%#x > %#x)' % (need, first_raw))
    raw_size = (len(code) + fa - 1) // fa * fa
    raw_ptr = (len(body) + fa - 1) // fa * fa
    body.extend(b'\x00' * (raw_ptr - len(body)))
    body.extend(code + b'\x00' * (raw_size - len(code)))
    hdr = struct.pack('<8sIIIIIIHHI', name, len(code), rva, raw_size, raw_ptr,
                      0, 0, 0, 0, characteristics)
    off = hdr_end + n * 40
    body[off:off + 40] = hdr
    struct.pack_into('<H', body, pe.DOS_HEADER.e_lfanew + 6, n + 1)
    sizeimg_off = pe.DOS_HEADER.e_lfanew + 24 + (56 if pe.OPTIONAL_HEADER.Magic == 0x20b else 60)
    size_img = pe.OPTIONAL_HEADER.SizeOfImage
    new_img = rva + (len(code) + sa - 1) // sa * sa
    if new_img > size_img:
        struct.pack_into('<I', body, sizeimg_off, new_img)
    print('section %s va %#x vsize %#x rawptr %#x rawsize %#x sizeimg %#x->%#x' % (
        name.decode(), rva, len(code), raw_ptr, raw_size, size_img, max(size_img, new_img)))


def predict_new_rva(pe):
    sa = pe.OPTIONAL_HEADER.SectionAlignment
    last = max(pe.sections, key=lambda s: s.VirtualAddress)
    return ((last.VirtualAddress + max(last.Misc_VirtualSize, last.SizeOfRawData)) + sa - 1) // sa * sa


def main():
    src, dst = sys.argv[1], sys.argv[2]
    pool_rva = POOL_RVA_DEFAULT
    for a in sys.argv[3:]:
        if a.startswith('--'):
            continue
        pool_rva = int(a, 0)
    counters = '--count' in sys.argv

    data = open(src, 'rb').read()
    pe = pefile.PE(data=data, fast_load=True)
    shim_rva = predict_new_rva(pe)
    c = '    inc dword ptr [rip + 0]' if counters else ''
    asm = SHIM_ASM.format(getbase=hex(GETBASE_RVA), pool=hex(pool_rva), c1=c, c2=c, c3=c)
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    code, cnt = ks.asm(asm, addr=shim_rva)
    code, nfix = fix_counter_disps(bytes(code), shim_rva, shim_rva + 0x100)
    print('shim rva %#x size %d (%d insns), counter sites %d' % (shim_rva, len(code), cnt, nfix))

    body = bytearray(data)
    off = pe.get_offset_from_rva(TARGET_FUNC)
    body[off:off + 5] = b'\xE9' + struct.pack('<i', shim_rva - (TARGET_FUNC + 5))
    print('patch %#x (file %#x) -> jmp %#x' % (TARGET_FUNC, off, shim_rva))

    add_section(pe, body, b'.wifx', shim_rva, code, 0xE0000020)
    open(dst, 'wb').write(bytes(body))
    print('written', dst, os.path.getsize(dst))


if __name__ == '__main__':
    main()
