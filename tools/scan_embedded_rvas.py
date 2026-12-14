import argparse
from collections import defaultdict
from pathlib import Path

import capstone
import pefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("minimum", type=lambda value: int(value, 0))
    parser.add_argument("maximum", type=lambda value: int(value, 0))
    args = parser.parse_args()
    pe = pefile.PE(str(args.binary), fast_load=False)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    hits = defaultdict(list)
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        begin = entry.struct.BeginAddress
        end = entry.struct.EndAddress
        code = pe.get_data(begin, end - begin)
        for insn in md.disasm(code, begin):
            for operand in insn.operands:
                value = None
                kind = None
                if operand.type == capstone.x86.X86_OP_IMM:
                    value = operand.imm
                    kind = "imm"
                elif operand.type == capstone.x86.X86_OP_MEM and operand.mem.base != capstone.x86.X86_REG_RIP:
                    value = operand.mem.disp
                    kind = "disp"
                if value is not None and args.minimum <= value <= args.maximum:
                    hits[value].append((begin, insn.address, kind, insn.mnemonic, insn.op_str))
    for value, locations in sorted(hits.items()):
        print(f"\n{value:#x} ({len(locations)} sites)")
        for begin, address, kind, mnemonic, op_str in locations:
            print(f"  function={begin:#x} address={address:#x} {kind}: {mnemonic} {op_str}")


if __name__ == "__main__":
    main()
