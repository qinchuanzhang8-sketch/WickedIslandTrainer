import argparse
import re
from pathlib import Path

import capstone
import pefile


def function_range(pe, rva):
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        if entry.struct.BeginAddress == rva:
            return entry.struct.BeginAddress, entry.struct.EndAddress
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        if entry.struct.BeginAddress <= rva < entry.struct.EndAddress:
            return entry.struct.BeginAddress, entry.struct.EndAddress
    raise ValueError(f"No runtime function contains {rva:#x}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("old_binary", type=Path)
    parser.add_argument("new_binary", type=Path)
    parser.add_argument("old_rva", type=lambda value: int(value, 0))
    parser.add_argument("--instructions", type=int, default=18)
    args = parser.parse_args()

    old_pe = pefile.PE(str(args.old_binary), fast_load=False)
    new_pe = pefile.PE(str(args.new_binary), fast_load=False)
    begin, end = function_range(old_pe, args.old_rva)
    old_code = old_pe.get_data(begin, end - begin)
    print(f"Old function: {begin:#x}-{end:#x} ({end - begin:#x} bytes)")

    new_data = args.new_binary.read_bytes()
    for length in (64, 48, 32, 24, 16):
        needle = old_code[:length]
        matches = []
        start = 0
        while True:
            offset = new_data.find(needle, start)
            if offset < 0:
                break
            matches.append(new_pe.get_rva_from_offset(offset))
            start = offset + 1
        print(f"Exact first {length} bytes: {len(matches)} matches", [hex(x) for x in matches[:20]])
        if len(matches) == 1:
            break

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    instructions = list(md.disasm(old_code, begin))[:args.instructions]
    signature = bytearray()
    mask = bytearray()
    print("Signature instructions:")
    for insn in instructions:
        raw = insn.bytes
        wildcard = [False] * len(raw)
        rip_relative = any(op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP for op in insn.operands)
        direct_branch = insn.group(capstone.CS_GRP_CALL) or insn.group(capstone.CS_GRP_JUMP)
        if rip_relative or direct_branch:
            for index in range(insn.disp_offset, insn.disp_offset + insn.disp_size):
                wildcard[index] = True
        if direct_branch:
            for index in range(insn.imm_offset, insn.imm_offset + insn.imm_size):
                wildcard[index] = True
        signature.extend(raw)
        mask.extend(wildcard)
        print(f"  {insn.address:#x}: {insn.mnemonic} {insn.op_str} | {raw.hex()}")
    consumed = sum(insn.size for insn in instructions)
    signature = signature[:consumed]
    mask = mask[:consumed]
    regex = b"".join(b"." if wild else re.escape(bytes([byte])) for byte, wild in zip(signature, mask))
    text = next(section for section in new_pe.sections if section.Name.startswith(b".text"))
    text_data = new_data[text.PointerToRawData:text.PointerToRawData + text.SizeOfRawData]
    matches = [text.VirtualAddress + match.start() for match in re.finditer(regex, text_data)]
    print(f"Masked {len(signature)}-byte signature: {len(matches)} matches", [hex(x) for x in matches[:50]])


if __name__ == "__main__":
    main()
