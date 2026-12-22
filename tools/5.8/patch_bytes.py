"""在已有 DLL 上做等长字节补丁。用法: patch_bytes.py in.dll out.dll rva=hexbytes [rva=hexbytes ...]"""
import sys
import pefile

src, dst = sys.argv[1], sys.argv[2]
patches = []
for a in sys.argv[3:]:
    rva, hb = a.split('=')
    patches.append((int(rva, 16), bytes.fromhex(hb)))

d = bytearray(open(src, 'rb').read())
p = pefile.PE(data=bytes(d), fast_load=True)
for rva, nb in patches:
    off = p.get_offset_from_rva(rva)
    d[off:off + len(nb)] = nb
    print('patched rva %#x (file %#x) -> %s' % (rva, off, nb.hex()))
open(dst, 'wb').write(bytes(d))
print('wrote', dst, len(d), 'bytes')
