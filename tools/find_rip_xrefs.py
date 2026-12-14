import argparse
import bisect
import struct
from pathlib import Path

import capstone
import pefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("target_rva", type=lambda value: int(value, 0))
    parser.add_argument("--function", action="store_true")
    args = parser.parse_args()
    data = args.binary.read_bytes()
    pe = pefile.PE(data=data, fast_load=False)
    text = next(section for section in pe.sections if section.Name.startswith(b".text"))
    raw_start = text.PointerToRawData
    raw_data = data[raw_start:raw_start + text.SizeOfRawData]
    target = args.target_rva
    candidates = []
    for index in range(4, len(raw_data) - 4):
        displacement = struct.unpack_from("<i", raw_data, index)[0]
        instruction_end = text.VirtualAddress + index + 4
        if instruction_end + displacement == target:
            candidates.append(index)

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    function_ranges = sorted((entry.struct.BeginAddress, entry.struct.EndAddress) for entry in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [item[0] for item in function_ranges]
    hits = []
    for disp_index in candidates:
        disp_end = raw_start + disp_index + 4
        for prefix in range(3, 16):
            start_file = disp_end - prefix
            if start_file < raw_start:
                continue
            code = data[start_file:disp_end]
            rva = pe.get_rva_from_offset(start_file)
            instructions = list(md.disasm(code, rva))
            if len(instructions) != 1:
                continue
            insn = instructions[0]
            if insn.address + insn.size != rva + prefix:
                continue
            for operand in insn.operands:
                if operand.type == capstone.x86.X86_OP_MEM and operand.mem.base == capstone.x86.X86_REG_RIP:
                    destination = insn.address + insn.size + operand.mem.disp
                    if destination == target:
                        pos = bisect.bisect_right(starts, insn.address) - 1
                        begin, end = function_ranges[pos] if pos >= 0 else (0, 0)
                        if not begin <= insn.address < end:
                            begin, end = 0, 0
                        hits.append((begin, end, insn))
    unique = []
    seen = set()
    for hit in hits:
        key = (hit[0], hit[2].address)
        if key not in seen:
            seen.add(key)
            unique.append(hit)
    print(f"Target {target:#x}: {len(unique)} RIP-relative xrefs")
    for begin, end, insn in unique:
        print(f"function={begin:#x}-{end:#x} size={end - begin:#x} at={insn.address:#x}: {insn.mnemonic} {insn.op_str}")


if __name__ == "__main__":
    main()
