import argparse
import importlib.util
import json
from pathlib import Path

HELPER = Path(__file__).with_name("dump_dt_items.py")
spec = importlib.util.spec_from_file_location("wicked_dt_helper", HELPER)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output_json", type=Path)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--name-pool-rva", type=lambda value: int(value, 0), default=0x9DE6180)
    args = parser.parse_args()
    pid = args.pid or helper.find_pid("WickedIsland-Win64-Shipping.exe")
    modules = helper.find_modules(pid)
    game_base = modules["wickedisland-win64-shipping.exe"]
    mod_base = modules["wickedmod.dll"]
    name_pool = game_base + args.name_pool_rva
    reader = helper.ProcessReader(pid)
    try:
        def decode_address_name(object_address):
            comparison_id = reader.unpack(object_address + 0x18, "<I")
            number = reader.unpack(object_address + 0x1C, "<I")
            block = comparison_id >> 16
            offset = comparison_id & 0xFFFF
            block_pointer = reader.unpack(name_pool + 0x10 + block * 8, "<Q")
            entry = block_pointer + offset * 2
            header = reader.unpack(entry, "<H")
            wide = header & 1
            length = (header >> 6) & 0x3FF
            if length > 1000:
                raise ValueError(f"Invalid FName length {length}")
            raw = reader.read(entry + 2, length * (2 if wide else 1))
            value = raw.decode("utf-16le" if wide else "utf-8", errors="replace")
            return value + (f"_{number - 1}" if number else "")

        player = reader.unpack(mod_base + 0x10BC70, "<Q")
        current_inventory = reader.unpack(mod_base + 0x10BC78, "<Q")
        print(f"PID: {pid}; player: {player:#x}; current inventory: {current_inventory:#x}")
        if not player:
            raise RuntimeError("Player pointer is null; load a save and wait for the trainer to detect it")
        rows = []
        for offset in range(0x800, 0x1200, 8):
            pointer = reader.unpack(player + offset, "<Q")
            if not 0x10000 <= pointer < 0x800000000000:
                continue
            try:
                outer = reader.unpack(pointer + 0x20, "<Q")
                name = decode_address_name(pointer)
                class_pointer = reader.unpack(pointer + 0x10, "<Q")
                class_name = decode_address_name(class_pointer) if class_pointer else ""
            except (OSError, RuntimeError, ValueError):
                continue
            if outer == player or "nventory" in name or "nventory" in class_name or "RadialForce" in name:
                row = {
                    "offset": f"0x{offset:x}",
                    "address": f"0x{pointer:x}",
                    "name": name,
                    "class_name": class_name,
                    "outer_is_player": outer == player,
                }
                rows.append(row)
                print(json.dumps(row, ensure_ascii=False))
        result = {
            "pid": pid,
            "player": f"0x{player:x}",
            "current_inventory": f"0x{current_inventory:x}",
            "components": rows,
        }
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Components written: {len(rows)} -> {args.output_json}")
    finally:
        reader.close()


if __name__ == "__main__":
    main()
