#!/usr/bin/env python3
"""Build the end-user ZIP without local logs, settings, or analysis artifacts."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dll", type=Path, help="Patched wickedmod.dll")
    parser.add_argument("launcher", type=Path, help="Trusted WickedLauncher.exe")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    support = root / "支持一下吧，拜托拜托Thanks♪(･ω･)ﾉ.png"
    files = {
        args.dll: "wickedmod.dll",
        args.launcher: "WickedLauncher.exe",
        root / "data" / "cn_items.json": "cn_items.json",
        root / "data" / "mod_settings.json": "mod_settings.json",
        root / "data" / "使用说明.txt": "使用说明.txt",
        support: support.name,
    }
    items = json.loads((root / "data" / "cn_items.json").read_text(encoding="utf-8"))["items"]
    if len(items) != 329 or "Equipment_Horns6" not in items:
        raise ValueError("Expected the validated 329-item database")
    settings = (root / "data" / "mod_settings.json").read_text(encoding="utf-8")
    if "self_test" in settings or '"lock_energy": 1' in settings:
        raise ValueError("Package settings must not contain self-test or personal lock state")
    if not support.is_file():
        raise FileNotFoundError(support)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, arcname in files.items():
            archive.write(path, arcname)
        archive.write(args.launcher, "启动游戏（带修改器）.exe")
    with zipfile.ZipFile(args.output) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"ZIP CRC validation failed: {bad}")
        names = archive.namelist()
        if len(names) != 7 or len(names) != len(set(names)):
            raise ValueError(f"Unexpected package contents: {names}")
        if any("log" in name.lower() or ".new" in name.lower() for name in names):
            raise ValueError("Log or temporary update file leaked into package")
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"Package: {args.output}")
    print(f"Files: {len(names)}")
    print(f"Size: {args.output.stat().st_size} bytes")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
