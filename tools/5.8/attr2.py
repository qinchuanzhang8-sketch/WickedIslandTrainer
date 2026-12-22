"""按 FName 解析 BP_AttributesComponent 的属性数组（步长 0x18）
用法: attr2.py <base> <pid> <comp_hex>
"""
import ctypes, struct, sys
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
RVA_POOL = 0xA791DC0
base = int(sys.argv[1], 16)
pid = int(sys.argv[2])
comp = int(sys.argv[3], 16)
h = k32.OpenProcess(0x1F0FFF, False, pid)

def rd(a, n):
    b = ctypes.create_string_buffer(n)
    g = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(g)):
        return None
    return b.raw

def q(a):
    b = rd(a, 8)
    return struct.unpack("<Q", b)[0] if b else None

POOL = None
def fname_str(idx):
    global POOL
    if POOL is None:
        POOL = base + RVA_POOL
    blk = q(POOL + 0x10 + ((idx >> 16) * 8))
    if not blk:
        return None
    e = blk + (idx & 0xFFFF) * 2
    hb = rd(e, 2)
    if not hb:
        return None
    hv = struct.unpack("<H", hb)[0]
    ln = hv >> 6
    wide = hv & 1
    if ln == 0 or ln > 200:
        return None
    raw = rd(e + 2, ln * (2 if wide else 1))
    if not raw:
        return None
    if wide:
        return raw.decode("utf-16-le", "replace")
    return raw.decode("latin1")

ARR = [("BaseAttributes", 0xC8), ("PlayerAttributes", 0xD8), ("EquipmentAttributes", 0xE8),
       ("EffectAttributes", 0xF8), ("SelectedItemAttributes", 0x108),
       ("CalculatedAttributes", 0x118), ("SmartCalculatedAttributes", 0x158)]
for name, off in ARR:
    ptr = q(comp + off)
    num = struct.unpack("<I", rd(comp + off + 8, 4))[0]
    if not ptr or num == 0 or num > 400:
        print("%s ptr=%s num=%d" % (name, hex(ptr) if ptr else 0, num))
        continue
    print("== %s num=%d ptr=%s" % (name, num, hex(ptr)))
    for i in range(num):
        e = ptr + i * 0x18
        b = rd(e, 0x18)
        if not b:
            break
        fidx = struct.unpack_from("<I", b, 0)[0]
        f2 = struct.unpack_from("<I", b, 4)[0]
        fval = struct.unpack_from("<f", b, 8)[0]
        dval = struct.unpack_from("<d", b, 8)[0]
        s = fname_str(fidx)
        s2 = fname_str(f2)
        print("  [%2d] %-40s f=%-12.4g d=%-12.4g (raw2=%08x '%s')" % (i, s, fval, dval, f2, s2))

