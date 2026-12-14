#!/usr/bin/env python3
"""Apply a validated WickedIslandTrainer compatibility profile to the v1.1.0 DLL."""

import argparse
import hashlib
import json
import struct
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def replace_exact(data, old, new, expected, label):
    count = data.count(old)
    if count != expected:
        raise ValueError(f"{label}: expected {expected} patch sites, found {count}")
    if len(old) != len(new):
        raise ValueError(f"{label}: replacement changes the binary size")
    print(f"{label}: patch {count} site(s)")
    return data.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Compatibility profile JSON")
    parser.add_argument("source_dll", type=Path, help="Unmodified v1.1.0 wickedmod.dll")
    parser.add_argument("output_dll", type=Path, help="Destination for the patched DLL")
    parser.add_argument("--game", type=Path, help="Optional new game executable to verify by SHA-256")
    args = parser.parse_args()

    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    source = args.source_dll.read_bytes()
    actual_source_hash = sha256(source)
    if actual_source_hash != profile["source_dll_sha256"]:
        raise ValueError(
            f"Source DLL hash mismatch: expected {profile['source_dll_sha256']}, got {actual_source_hash}"
        )
    if args.game:
        actual_game_hash = sha256(args.game.read_bytes())
        if actual_game_hash != profile["game_sha256"]:
            raise ValueError(
                f"Game hash mismatch: expected {profile['game_sha256']}, got {actual_game_hash}"
            )
        print(f"Game SHA-256 verified: {actual_game_hash}")

    patched = source
    for patch in profile["patches"]:
        old_rva = int(patch["old_rva"], 0)
        new_rva = int(patch["new_rva"], 0)
        if not 0 <= old_rva <= 0xFFFFFFFF or not 0 <= new_rva <= 0xFFFFFFFF:
            raise ValueError(f"{patch['name']}: RVA does not fit in 32 bits")
        patched = replace_exact(
            patched,
            struct.pack("<I", old_rva),
            struct.pack("<I", new_rva),
            patch["expected_sites"],
            f"{patch['name']} {old_rva:#x} -> {new_rva:#x}",
        )

    for patch in profile.get("code_patches", []):
        patched = replace_exact(
            patched,
            bytes.fromhex(patch["old_hex"]),
            bytes.fromhex(patch["new_hex"]),
            patch["expected_sites"],
            patch["name"],
        )

    trainer_version = profile["trainer_version"].encode("ascii")
    patched = replace_exact(patched, b"1.1.0", trainer_version, 2, "UI version")
    patched = replace_exact(patched, b"1.0.0", trainer_version, 1, "Log version")

    if len(patched) != len(source):
        raise AssertionError("Patched DLL size changed")
    if patched == source:
        raise AssertionError("Patch did not change the DLL")
    args.output_dll.parent.mkdir(parents=True, exist_ok=True)
    args.output_dll.write_bytes(patched)
    print(f"Trainer version: {profile['trainer_version']}")
    print(f"Game version: {profile['game_version']}")
    print(f"Output: {args.output_dll}")
    print(f"Output SHA-256: {sha256(patched)}")


if __name__ == "__main__":
    main()
