import struct, hashlib

SRC = r"build\wickedmod_v9.dll"
DST = r"build\wickedmod_v11.dll"
d = bytearray(open(SRC, "rb").read())

pe = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, pe+6)[0]
optsz = struct.unpack_from("<H", d, pe+20)[0]
secoff = pe + 24 + optsz
secs = {}
for i in range(nsec):
    o = secoff + 40*i
    name = d[o:o+8].rstrip(b"\0").decode()
    vsize, va, rsize, rptr = struct.unpack_from("<IIII", d, o+8)
    secs[name] = dict(hdr=o, va=va, vsize=vsize, rsize=rsize, rptr=rptr)

def rva2f(rva):
    for n, s in secs.items():
        if s["va"] <= rva < s["va"] + max(s["vsize"], s["rsize"]):
            return s["rptr"] + (rva - s["va"])
    raise ValueError(hex(rva))

WIFX = secs[".wifx"]
assert WIFX["vsize"] == 0x200 and WIFX["rsize"] == 0x200
struct.pack_into("<I", d, WIFX["hdr"]+8, 0x400)
struct.pack_into("<I", d, WIFX["hdr"]+16, 0x400)
d.extend(b"\x00" * 0x200)

CODE_RVA  = 0x11B1C0
TABLE_RVA = 0x11B2C0
L_RVA     = 0x11B2E0
PATCH_AT  = 0x20457

PAIRS = [
    (0x218, 0x1388),   # Base[22] Hunger    <-> pawn+0x1388
    (0x008, 0x0AE0),   # Base[0]  MaxHealth <-> pawn+0xAE0
    (0x020, 0x0710),   # Base[1]  MaxEnergy <-> pawn+0x710
]

code = bytearray()
rel32_fix = []
jcc32 = []   # (pos_of_rel32)

def call_to(tgt):
    off = len(code) + 1
    code.extend(b"\xE8\x00\x00\x00\x00")
    rel32_fix.append((off, tgt))

def lea_rip(patch_list, tgt_rva):
    off = len(code) + 3
    code.extend(b"\x4C\x8D\x0D\x00\x00\x00\x00")     # lea r9,[rip+disp32]
    patch_list.append((off, tgt_rva))

def je32():
    off = len(code) + 2
    code.extend(b"\x0F\x84\x00\x00\x00\x00")
    jcc32.append((off, "je"))
    return off

def jb32():
    off = len(code) + 2
    code.extend(b"\x0F\x82\x00\x00\x00\x00")
    jcc32.append((off, "jb"))
    return off

code += b"\x48\x83\xEC\x08"      # sub rsp,8
call_to(0x87C98)
code += b"\x48\x83\xC4\x08"      # add rsp,8

code += b"\x48\x8B\x87\xF0\x06\x00\x00"   # mov rax,[rdi+0x6F0]
code += b"\x48\x85\xC0"                   # test rax,rax
f1 = je32()
code += b"\x48\x8B\x88\xC8\x00\x00\x00"   # mov rcx,[rax+0xC8]
code += b"\x48\x85\xC9"                   # test rcx,rcx
f2 = je32()
code += b"\x83\xB8\xD0\x00\x00\x00\x17"   # cmp dword [rax+0xD0],23
f3 = jb32()
code += b"\x4D\x31\xC0"                   # xor r8,r8

p_loop = len(code)
lea_rip(rel32_fix, TABLE_RVA)             # lea r9,[rip+TABLE]
code += b"\x43\x8B\x04\xC1"               # mov eax,[r9+r8*8]
code += b"\x43\x8B\x54\xC1\x04"           # mov edx,[r9+r8*8+4]
code += b"\x4C\x8D\x14\x01"               # lea r10,[rcx+rax]
code += b"\x4C\x8D\x1C\x17"               # lea r11,[rdi+rdx]
lea_rip(rel32_fix, L_RVA)                 # lea r9,[rip+L]
code += b"\x4F\x8D\x0C\xC1"               # lea r9,[r9+r8*8]
code += b"\xF2\x41\x0F\x10\x09"           # movsd xmm1,[r9]
code += b"\x66\x0F\xEF\xDB"               # pxor xmm3,xmm3
code += b"\x66\x0F\x2E\xCB"               # ucomisd xmm1,xmm3
f4 = je32()
code += b"\xF2\x41\x0F\x10\x03"           # movsd xmm0,[r11]
code += b"\x66\x0F\x2E\xC1"               # ucomisd xmm0,xmm1
f5 = je32()
code += b"\xF2\x0F\x5A\xD0"               # cvtsd2ss xmm2,xmm0
code += b"\xF3\x41\x0F\x11\x12"           # movss [r10],xmm2
code += b"\xF2\x41\x0F\x11\x01"           # movsd [r9],xmm0
f6 = len(code) + 1
code += b"\xEB\x00"                       # jmp next (rel8)

p_init = len(code)
code += b"\xF3\x41\x0F\x10\x02"           # movss xmm0,[r10]
code += b"\xF3\x0F\x5A\xC0"               # cvtss2sd xmm0,xmm0
code += b"\xF2\x41\x0F\x11\x03"           # movsd [r11],xmm0
code += b"\xF2\x41\x0F\x11\x01"           # movsd [r9],xmm0

p_next = len(code)
code += b"\x49\xFF\xC0"                   # inc r8
code += b"\x49\x83\xF8\x03"               # cmp r8,3
f7 = len(code) + 1
code += b"\x72\x00"                       # jb loop (rel8)

p_done = len(code)
code += b"\xC3"

# resolve rel8
code[f6] = (p_next - (f6+1)) & 0xFF
code[f7] = (p_loop - (f7+1)) & 0xFF

# resolve jcc32
for off, kind in jcc32:
    if kind in ("je", "jb"):
        tgt = p_init if off in (f4, f5) else p_done
    ins_end = CODE_RVA + off + 4
    struct.pack_into("<i", code, off, (CODE_RVA + tgt) - ins_end)

for off, tgt in rel32_fix:
    struct.pack_into("<i", code, off, tgt - (CODE_RVA + off + 4))

print("code len", len(code), "end 0x%x" % (CODE_RVA + len(code)))
assert CODE_RVA + len(code) <= TABLE_RVA

fo = WIFX["rptr"] + (CODE_RVA - WIFX["va"])
d[fo:fo+len(code)] = code
tbl = b"".join(struct.pack("<ii", e, s) for e, s in PAIRS)
fo = WIFX["rptr"] + (TABLE_RVA - WIFX["va"])
d[fo:fo+len(tbl)] = tbl

fo2 = rva2f(PATCH_AT)
assert d[fo2] == 0xE8
d[fo2:fo2+5] = b"\xE8" + struct.pack("<i", CODE_RVA - (PATCH_AT+5))
open(DST, "wb").write(d)
print("wrote", DST, len(d), hashlib.sha256(d).hexdigest().upper())
