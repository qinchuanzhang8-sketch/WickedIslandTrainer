import ctypes,struct,sys
k32=ctypes.WinDLL('kernel32'); k32.OpenProcess.restype=ctypes.c_void_p
k32.ReadProcessMemory.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
base=int(sys.argv[1],16); pid=int(sys.argv[2]); pawn=int(sys.argv[3],16); mod=int(sys.argv[4],16)
h=k32.OpenProcess(0x1F0FFF,False,pid)
def rd(a,n):
    b=ctypes.create_string_buffer(n); g=ctypes.c_size_t()
    if not k32.ReadProcessMemory(h,ctypes.c_void_p(a),b,n,ctypes.byref(g)): return None
    return b.raw
def q(a):
    b=rd(a,8); return struct.unpack('<Q',b)[0] if b else 0
def dd(a):
    b=rd(a,8); return struct.unpack('<d',b)[0] if b else None
def ff(a):
    b=rd(a,4); return struct.unpack('<f',b)[0] if b else None
comp=q(pawn+0x6F0)
print('comp',hex(comp))
bp=q(comp+0xC8); bn=struct.unpack('<I',rd(comp+0xD0,4))[0]
cp=q(comp+0x118); cn=struct.unpack('<I',rd(comp+0x120,4))[0]
print('Base ptr',hex(bp),'num',bn)
print('Calc ptr',hex(cp),'num',cn)
print('Base[22] Hunger float =',ff(bp+22*0x18+8))
print('Calc[22]        float =',ff(cp+22*0x18+8))
print('pawn+0x1388 shadow double =',dd(pawn+0x1388))
print('pawn+0x1390 =',dd(pawn+0x1390))
print('pawn+0x13A0 =',dd(pawn+0x13A0),' 0x13B8 =',dd(pawn+0x13B8))
print('pawn+0xAE8 =',dd(pawn+0xAE8),'0xAE0 =',dd(pawn+0xAE0))
print('mod L (last) =',dd(mod+0x11B3F8))
print('snapshot 0x10A118 =',dd(mod+0x10A118),'0x10A148 =',dd(mod+0x10A148))
