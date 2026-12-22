import struct, hashlib

SRC = r"build\wickedmod_v5.dll"
DST = r"build\wickedmod_v9.dll"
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
CODE_RVA = 0x11B0BC

PAIRS = [
    (0x0AE0, 0x0AE8),  # MaxHealth -> Health
    (0x0710, 0x0708),  # MaxEnergy -> Energy
    (0x1390, 0x1388),  # MaxHunger -> Hunger
    (0x13A8, 0x13A0),  # MaxThirst -> Thirst
    (0x1228, 0x1220),  # MaxOxygen -> Oxygen
]

code = bytearray()
fixups = []
code += b"\x48\x89\x7c\x24\x68"  # mov [rsp+0x68], rdi   (save pawn)

def call_to(tgt):
    fixups.append((len(code), tgt))
    code.extend(b"\xe8\x00\x00\x00\x00")

for mx, cur in PAIRS:
    code += b"\x48\x8b\x7c\x24\x68"                    # mov rdi,[rsp+0x68]
    code += b"\x48\x8d\x8f" + struct.pack("<i", mx)     # lea rcx,[rdi+mx]
    code += b"\x41\xb8\x08\x00\x00\x00"                 # mov r8d,8
    code += b"\x48\x8d\x54\x24\x70"                     # lea rdx,[rsp+0x70]
    call_to(0x1FC80)
    code += b"\xf2\x0f\x10\x54\x24\x70"                 # movsd xmm2,[rsp+0x70]
    code += b"\x48\x8b\x4c\x24\x68"                     # mov rcx,[rsp+0x68]
    code += b"\xba" + struct.pack("<I", cur)            # mov edx,cur
    call_to(0x21080)
call_to(0x20153)  # actually jmp, fix below
# replace last with jmp
auto = fixups[-1]
code[auto[0]] = 0xE9

for pos, tgt in fixups:
    ins = CODE_RVA + pos
    struct.pack_into("<i", code, pos+1, tgt - (ins + 5))

print("shellcode len", len(code), "limit", 0x200-0xBC, "end", hex(CODE_RVA+len(code)))
assert CODE_RVA + len(code) <= WIFX["va"] + 0x200

struct.pack_into("<I", d, WIFX["hdr"]+8, 0x200)
fo = WIFX["rptr"] + 0xBC
d[fo:fo+len(code)] = code

fo2 = rva2f(0x20023)
assert d[fo2:fo2+3] == b"\x48\x8d\x0d", d[fo2:fo2+7].hex()
rel = CODE_RVA - (0x20023 + 5)
d[fo2:fo2+7] = b"\xe9" + struct.pack("<i", rel) + b"\x90\x90"

open(DST, "wb").write(d)
print("wrote", DST, len(d), hashlib.sha256(d).hexdigest().upper())
