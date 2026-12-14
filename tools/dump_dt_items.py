import argparse
import ctypes
import json
import struct
from ctypes import wintypes
from pathlib import Path

TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.ReadProcessMemory.restype = wintypes.BOOL


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", wintypes.WCHAR * 256),
        ("szExePath", wintypes.WCHAR * 260),
    ]


kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL
kernel32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32FirstW.restype = wintypes.BOOL
kernel32.Module32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32NextW.restype = wintypes.BOOL


def close_handle(handle):
    if handle and handle != INVALID_HANDLE_VALUE:
        kernel32.CloseHandle(handle)


def find_pid(exe_name):
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() == exe_name.lower():
                return entry.th32ProcessID
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        close_handle(snapshot)
    raise RuntimeError(f"Process not found: {exe_name}")


def find_modules(pid):
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snapshot == INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())
    modules = {}
    try:
        entry = MODULEENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = kernel32.Module32FirstW(snapshot, ctypes.byref(entry))
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error(), f"Module32FirstW failed; structure size={entry.dwSize}")
        while ok:
            modules[entry.szModule.lower()] = ctypes.cast(entry.modBaseAddr, ctypes.c_void_p).value
            ok = kernel32.Module32NextW(snapshot, ctypes.byref(entry))
    finally:
        close_handle(snapshot)
    return modules


class ProcessReader:
    def __init__(self, pid):
        self.handle = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        close_handle(self.handle)

    def read(self, address, size):
        buffer = ctypes.create_string_buffer(size)
        read_size = ctypes.c_size_t()
        if not kernel32.ReadProcessMemory(self.handle, address, buffer, size, ctypes.byref(read_size)):
            raise ctypes.WinError(ctypes.get_last_error(), f"ReadProcessMemory failed at {address:#x} ({size} bytes)")
        if read_size.value != size:
            raise RuntimeError(f"Short read at {address:#x}: {read_size.value}/{size}")
        return buffer.raw

    def unpack(self, address, fmt):
        return struct.unpack(fmt, self.read(address, struct.calcsize(fmt)))[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("known_json", type=Path)
    parser.add_argument("output_json", type=Path)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--mod-dt-rva", type=lambda value: int(value, 0), default=0x10BC50)
    parser.add_argument("--name-pool-rva", type=lambda value: int(value, 0), default=0x9DE6180)
    args = parser.parse_args()

    pid = args.pid or find_pid("WickedIsland-Win64-Shipping.exe")
    modules = find_modules(pid)
    game_base = modules["wickedisland-win64-shipping.exe"]
    mod_base = modules["wickedmod.dll"]
    reader = ProcessReader(pid)
    try:
        dt_items = reader.unpack(mod_base + args.mod_dt_rva, "<Q")
        if not dt_items:
            raise RuntimeError("DT_Items pointer is null; wait until the trainer reports that its item DB is built")
        name_pool = game_base + args.name_pool_rva
        rows_data = reader.unpack(dt_items + 0x30, "<Q")
        row_num = reader.unpack(dt_items + 0x38, "<i")
        bits_num = reader.unpack(dt_items + 0x58, "<i")
        bits_pointer = reader.unpack(dt_items + 0x50, "<Q")
        bits_address = bits_pointer or (dt_items + 0x40)
        print(f"PID: {pid}")
        print(f"Game base: {game_base:#x}; trainer base: {mod_base:#x}")
        print(f"DT_Items: {dt_items:#x}; rows data: {rows_data:#x}; sparse count: {row_num}; bit count: {bits_num}")

        def decode_fname(comparison_id, number):
            block = comparison_id >> 16
            offset = comparison_id & 0xFFFF
            block_pointer = reader.unpack(name_pool + 0x10 + block * 8, "<Q")
            entry = block_pointer + offset * 2
            header = reader.unpack(entry, "<H")
            wide = header & 1
            length = (header >> 6) & 0x3FF
            raw = reader.read(entry + 2, length * (2 if wide else 1))
            value = raw.decode("utf-16le" if wide else "utf-8", errors="replace")
            if number:
                value += f"_{number - 1}"
            return value

        rows = []
        for index in range(row_num):
            bits = reader.unpack(bits_address + (index // 32) * 4, "<I")
            if not bits & (1 << (index % 32)):
                continue
            element = rows_data + index * 24
            comparison_id = reader.unpack(element, "<I")
            number = reader.unpack(element + 4, "<I")
            row_pointer = reader.unpack(element + 8, "<Q")
            item_id = decode_fname(comparison_id, number)
            rows.append({"id": item_id, "index": index, "row_address": f"0x{row_pointer:x}"})

        known = set(json.loads(args.known_json.read_text(encoding="utf-8"))["items"])
        result = {
            "pid": pid,
            "dt_items": f"0x{dt_items:x}",
            "row_count": len(rows),
            "rows": rows,
            "new_without_translation": [row for row in rows if row["id"] not in known],
            "stale_translations": sorted(known - {row["id"] for row in rows}),
        }
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Rows exported: {len(rows)} -> {args.output_json}")
        print("New without translation:")
        for row in result["new_without_translation"]:
            address = int(row["row_address"], 16)
            row["row_preview_hex"] = reader.read(address, 256).hex()
            candidates = {}
            for field_offset in (0x10, 0x20, 0x30, 0x38):
                pointer = reader.unpack(address + field_offset, "<Q")
                if 0x10000 <= pointer < 0x800000000000:
                    try:
                        candidate = {
                            "address": f"0x{pointer:x}",
                            "preview_hex": reader.read(pointer, 256).hex(),
                        }
                        text_pointer = reader.unpack(pointer + 0x20, "<Q")
                        text_num = reader.unpack(pointer + 0x28, "<i")
                        if text_pointer and 0 < text_num < 10000:
                            candidate["text"] = reader.read(text_pointer, text_num * 2).decode("utf-16le").rstrip("\x00")
                        candidates[f"0x{field_offset:x}"] = candidate
                    except OSError:
                        pass
            row["text_candidates"] = candidates
            print(json.dumps(row, ensure_ascii=False))
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Stale translations: {result['stale_translations']}")
    finally:
        reader.close()


if __name__ == "__main__":
    main()
