import argparse
import importlib.util
import json
import struct
from pathlib import Path

HELPER = Path(__file__).with_name("dump_dt_items.py")
spec = importlib.util.spec_from_file_location("wicked_dt_helper", HELPER)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output_json", type=Path)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--gobjects-rva", type=lambda value: int(value, 0), default=0x9EC9CD0)
    parser.add_argument("--name-pool-rva", type=lambda value: int(value, 0), default=0x9DE6180)
    args = parser.parse_args()
    pid = args.pid or helper.find_pid("WickedIsland-Win64-Shipping.exe")
    modules = helper.find_modules(pid)
    game_base = modules["wickedisland-win64-shipping.exe"]
    gobjects = game_base + args.gobjects_rva
    name_pool = game_base + args.name_pool_rva
    reader = helper.ProcessReader(pid)
    name_blocks = {}

    def decode_fname(comparison_id, number):
        block_index = comparison_id >> 16
        offset = comparison_id & 0xFFFF
        if block_index not in name_blocks:
            block_pointer = reader.unpack(name_pool + 0x10 + block_index * 8, "<Q")
            if not block_pointer:
                return ""
            name_blocks[block_index] = reader.read(block_pointer, 0x20000)
        block = name_blocks[block_index]
        entry_offset = offset * 2
        if entry_offset + 2 > len(block):
            return ""
        header = struct.unpack_from("<H", block, entry_offset)[0]
        wide = header & 1
        length = (header >> 6) & 0x3FF
        start = entry_offset + 2
        size = length * (2 if wide else 1)
        if not length or start + size > len(block):
            return ""
        value = block[start:start + size].decode("utf-16le" if wide else "utf-8", errors="replace")
        return value + (f"_{number - 1}" if number else "")

    def read_object(address):
        raw = reader.read(address, 0x28)
        class_pointer = struct.unpack_from("<Q", raw, 0x10)[0]
        comparison_id, number = struct.unpack_from("<II", raw, 0x18)
        outer = struct.unpack_from("<Q", raw, 0x20)[0]
        return {
            "address": f"0x{address:x}",
            "name": decode_fname(comparison_id, number),
            "class_address": f"0x{class_pointer:x}",
            "outer": outer,
        }

    try:
        chunks_pointer = reader.unpack(gobjects, "<Q")
        count = reader.unpack(gobjects + 0x14, "<i")
        print(f"PID {pid}; GObjects={gobjects:#x}; chunks={chunks_pointer:#x}; count={count}")
        matches = []
        seen = 0
        for chunk_index in range((count + 0xFFFF) // 0x10000):
            chunk_pointer = reader.unpack(chunks_pointer + chunk_index * 8, "<Q")
            if not chunk_pointer:
                continue
            entries_in_chunk = min(0x10000, count - chunk_index * 0x10000)
            raw = reader.read(chunk_pointer, entries_in_chunk * 24)
            for entry_index in range(entries_in_chunk):
                object_pointer = struct.unpack_from("<Q", raw, entry_index * 24)[0]
                if not object_pointer:
                    continue
                seen += 1
                try:
                    obj = read_object(object_pointer)
                except (OSError, RuntimeError, ValueError, struct.error):
                    continue
                if any(token in obj["name"] for token in ("BP_Character_Player_C", "TryAddItemNoEvent", "Inventory", "RadialForce")):
                    class_name = ""
                    try:
                        class_name = read_object(int(obj["class_address"], 16))["name"]
                    except Exception:
                        pass
                    obj["class_name"] = class_name
                    matches.append(obj)
                    print(json.dumps({**obj, "outer": f"0x{obj['outer']:x}"}, ensure_ascii=False))
                if seen % 25000 == 0:
                    print(f"Scanned {seen}/{count}; name blocks cached={len(name_blocks)}")
        cdo = next((obj for obj in matches if obj["name"] == "Default__BP_Character_Player_C"), None)
        components = []
        if cdo:
            cdo_address = int(cdo["address"], 16)
            print(f"Player CDO found: {cdo_address:#x}; inspecting components")
            for offset in range(0x800, 0x1200, 8):
                pointer = reader.unpack(cdo_address + offset, "<Q")
                if not 0x10000 <= pointer < 0x800000000000:
                    continue
                try:
                    component = read_object(pointer)
                    component["class_name"] = read_object(int(component["class_address"], 16))["name"]
                except (OSError, RuntimeError, ValueError, struct.error):
                    continue
                row = {
                    "offset": f"0x{offset:x}",
                    "address": component["address"],
                    "name": component["name"],
                    "class_name": component["class_name"],
                    "outer": f"0x{component['outer']:x}",
                }
                components.append(row)
                print(json.dumps(row, ensure_ascii=False))
        else:
            print("Player CDO not found")
        result = {"pid": pid, "gobjects_count": count, "matches": matches, "components": components}
        for obj in result["matches"]:
            obj["outer"] = f"0x{obj['outer']:x}"
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {len(matches)} player objects and {len(components)} CDO components -> {args.output_json}")
    finally:
        reader.close()


if __name__ == "__main__":
    main()
