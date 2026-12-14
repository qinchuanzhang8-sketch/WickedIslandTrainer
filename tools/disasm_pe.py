import argparse
from pathlib import Path

import capstone
import pefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("needles", nargs="*")
    parser.add_argument("--context", type=int, default=0)
    parser.add_argument("--function", type=lambda value: int(value, 0), action="append", default=[])
    args = parser.parse_args()
    data = args.binary.read_bytes()
    pe = pefile.PE(data=data)
    image_base = pe.OPTIONAL_HEADER.ImageBase
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    functions = []
    requested_functions = set(args.function)
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        begin = entry.struct.BeginAddress
        end = entry.struct.EndAddress
        if args.function and not args.needles and not any(begin <= requested < end for requested in requested_functions):
            continue
        try:
            code = pe.get_data(begin, end - begin)
        except Exception:
            continue
        instructions = list(md.disasm(code, begin))
        functions.append((begin, end, instructions))

    targets = {}
    for needle in args.needles:
        for encoding, encoded in (("ascii", needle.encode("ascii")), ("utf16", needle.encode("utf-16le"))):
            start = 0
            while True:
                offset = data.find(encoded, start)
                if offset < 0:
                    break
                try:
                    rva = pe.get_rva_from_offset(offset)
                except Exception:
                    start = offset + 1
                    continue
                targets.setdefault(needle, []).append((encoding, offset, rva))
                start = offset + 1

    for requested in args.function:
        for begin, end, instructions in functions:
            if begin <= requested < end:
                print(f"\n===== Function RVA {begin:#x}-{end:#x} =====")
                for insn in instructions:
                    print(f"  {image_base + insn.address:016x}  {insn.mnemonic:8s} {insn.op_str}")
                break
        else:
            print(f"Function {requested:#x} not found")

    for needle, occurrences in targets.items():
        print(f"\n===== {needle!r} =====")
        for encoding, offset, target_rva in occurrences:
            print(f"--- {encoding} file={offset:#x} rva={target_rva:#x} va={image_base + target_rva:#x} ---")
            found = False
            for begin, end, instructions in functions:
                hit_indexes = []
                for index, insn in enumerate(instructions):
                    for operand in insn.operands:
                        if operand.type == capstone.x86.X86_OP_MEM and operand.mem.base == capstone.x86.X86_REG_RIP:
                            destination = insn.address + insn.size + operand.mem.disp
                            if destination == target_rva:
                                hit_indexes.append(index)
                                found = True
                if hit_indexes:
                    print(f"Function RVA {begin:#x}-{end:#x}")
                    if args.context:
                        indexes = sorted({j for hit in hit_indexes for j in range(max(0, hit - args.context), min(len(instructions), hit + args.context + 1))})
                        selected = [instructions[j] for j in indexes]
                    else:
                        selected = instructions
                    for insn in selected:
                        print(f"  {image_base + insn.address:016x}  {insn.mnemonic:8s} {insn.op_str}")
            if not found:
                print("  No RIP-relative xref in exception function table")


if __name__ == "__main__":
    main()
