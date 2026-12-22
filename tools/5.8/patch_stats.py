"""把 mod 里人物属性的硬编码偏移从 26.11.22 版重定向到 26.12.20 版（UE5.8 结构位移后的同名属性）。

做法：在三个已知代码块里扫描 `lea rXX,[rdi+disp32]` / `mov edx,imm32`，
命中旧偏移表就原地替换为对应新偏移（等长，disp32/imm32 不变长）。

用法: python patch_stats.py <in.dll> <out.dll>
"""
import struct
import sys

import pefile

MAP = {
    0x0AB8: 0x0AD8,   # HealthRegeneration（面板"疲劳值"槽）
    0x0AC0: 0x0AE0,   # MaxHealth
    0x0AC8: 0x0AE8,   # Health
    0x06E8: 0x0708,   # Energy
    0x06F0: 0x0710,   # MaxEnergy
    0x06F8: 0x0718,   # EnergyRegeneration
    0x1320: 0x1388,   # Hunger
    0x1328: 0x1390,   # MaxHunger
    0x1330: 0x1398,   # HungerConsumption
    0x1338: 0x13A0,   # Thirst
    0x1340: 0x13A8,   # MaxThirst
    0x1348: 0x13B0,   # ThirstConsumption
    0x1350: 0x13B8,   # Weight
    0x1358: 0x13C0,   # MaxWeight
    0x11B8: 0x1220,   # Oxygen
    0x11C0: 0x1228,   # MaxOxygen
}

RANGES = [(0x16A00, 0x17100), (0x1FA00, 0x1FF00), (0x20180, 0x20500)]
REG = {0x8F: 'rcx', 0x97: 'rdx', 0x87: 'rax', 0xBF: 'rdi', 0x8E: 'rsi', 0xB7: 'rdi'}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    body = bytearray(open(src, 'rb').read())
    pe = pefile.PE(data=bytes(body), fast_load=True)
    s = next(x for x in pe.sections if x.Name.rstrip(b'\0') == b'.text')
    va, pr = s.VirtualAddress, s.PointerToRawData
    hits = []
    for a, b in RANGES:
        for rva in range(a, b - 7):
            o = pr + (rva - va)
            p = body[o:o + 7]
            kind = None
            if p[0] == 0x48 and p[1] == 0x8D and p[2] in REG:
                v = struct.unpack_from('<i', p, 3)[0]
                kind = 'lea ' + REG[p[2]]
            elif p[0] == 0xBA:
                v = struct.unpack_from('<I', p, 1)[0]
                kind = 'mov edx'
            else:
                continue
            if v in MAP:
                off = 3 if kind.startswith('lea') else 1
                old = struct.unpack_from('<I', body, o + off)[0]
                struct.pack_into('<I', body, o + off, MAP[v])
                hits.append((rva, kind, v, MAP[v]))
    for h in hits:
        print('%08x  %-8s %#06x -> %#06x' % h)
    print('total %d sites patched' % len(hits))
    open(dst, 'wb').write(bytes(body))
    print('written', dst)


if __name__ == '__main__':
    main()
