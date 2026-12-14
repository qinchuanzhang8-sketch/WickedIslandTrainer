import argparse
import importlib.util
import struct
from pathlib import Path

HELPER = Path(__file__).with_name("dump_dt_items.py")
spec = importlib.util.spec_from_file_location("wicked_dt_helper", HELPER)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("class_address", type=lambda value: int(value, 0))
    parser.add_argument("--pid", type=int)
    parser.add_argument("--child-offset", type=lambda value: int(value, 0), default=0x48)
    args = parser.parse_args()
    pid = args.pid or helper.find_pid("WickedIsland-Win64-Shipping.exe")
    modules = helper.find_modules(pid)
    game_base = modules["wickedisland-win64-shipping.exe"]
    name_pool = game_base + 0x9DE6180
    reader = helper.ProcessReader(pid)
    try:
        def decode_name_at(address):
            comparison_id = reader.unpack(address, "<I")
            number = reader.unpack(address + 4, "<I")
            block = comparison_id >> 16
            offset = comparison_id & 0xFFFF
            block_pointer = reader.unpack(name_pool + 0x10 + block * 8, "<Q")
            entry = block_pointer + offset * 2
            header = reader.unpack(entry, "<H")
            wide = header & 1
            length = (header >> 6) & 0x3FF
            if not 0 < length < 200:
                raise ValueError("bad name length")
            raw = reader.read(entry + 2, length * (2 if wide else 1))
            return raw.decode("utf-16le" if wide else "utf-8") + (f"_{number - 1}" if number else "")

        print(f"Class {args.class_address:#x}: {decode_name_at(args.class_address + 0x18)}")
        for field_offset in (0x28, 0x30, 0x38, 0x40, 0x48, 0x50, 0x58):
            pointer = reader.unpack(args.class_address + field_offset, "<Q")
            pointer_name = ""
            if 0x10000 <= pointer < 0x800000000000:
                try:
                    pointer_name = decode_name_at(pointer + 0x18)
                except Exception:
                    pass
            print(f"  +{field_offset:#x} = {pointer:#x} {pointer_name}")
        child = reader.unpack(args.class_address + args.child_offset, "<Q")
        print(f"ChildProperties candidate: {child:#x}")
        seen = set()
        for index in range(300):
            if not child or child in seen:
                break
            seen.add(child)
            raw = reader.read(child, 0x80)
            candidates = []
            for name_offset in (0x18, 0x20, 0x28, 0x30):
                try:
                    candidates.append((name_offset, decode_name_at(child + name_offset)))
                except Exception:
                    pass
            print(f"\nProperty {index} {child:#x}")
            print("  names:", [(hex(off), name) for off, name in candidates])
            print("  qwords:", [f"+{off:#x}={struct.unpack_from('<Q', raw, off)[0]:#x}" for off in range(0, 0x60, 8)])
            print("  dwords 0x38-0x60:", [f"+{off:#x}={struct.unpack_from('<i', raw, off)[0]}" for off in range(0x38, 0x60, 4)])
            named = [(off, name) for off, name in candidates if name != "None"]
            next_offset = named[-1][0] - 8 if named else 0x20
            if next_offset < 0:
                break
            next_property = struct.unpack_from("<Q", raw, next_offset)[0]
            if not 0x10000 <= next_property < 0x800000000000 or next_property in seen:
                break
            child = next_property
    finally:
        reader.close()


if __name__ == "__main__":
    main()
