"""Read-only baseline verification for two known SMT I PlayStation discs."""
import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = json.loads((ROOT / "targets.json").read_text(encoding="utf8"))


def default_disc_dir():
    location = os.environ.get("SMT_DISC_DIR", "").strip()
    config = ROOT / ".disc-dir"
    if not location and config.is_file():
        location = config.read_text(encoding="utf-8-sig").strip()
    return ROOT / Path(location).expanduser() if location else ROOT / "orig"


DEFAULT = default_disc_dir()
RAW, BLOCK = 2352, 2048


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload(image, lba, size):
    # Both known images use Mode 2 Form 1 for the two selected files.
    start = lba * RAW + 24
    return b"".join(image[i:i + BLOCK] for i in
                    range(start, start + RAW * (size // BLOCK), RAW))


def load(root, key):
    wanted = TARGETS[key]
    paths = [root] if root.is_file() else root.rglob("*.[bB][iI][nN]")
    for path in paths:
        if path.stat().st_size != RAW * 56311:
            continue
        image = path.read_bytes()
        if digest(image) != wanted["disc"]:
            continue
        # Fixed extents are safe only after the full-disc hash matches.
        exe = payload(image, 24, 688128)
        data = payload(image, 360, 33153024)
        for name, content in (("SLPS_031.70", exe), ("DATA.BIN", data)):
            if digest(content) != wanted[name]:
                raise ValueError(f"{key} {name} hash mismatch")
        entry, _, base, size = struct.unpack_from("<4I", exe, 16)
        if exe[:8] != b"PS-X EXE" or size != len(exe) - BLOCK or not base <= entry < base + size:
            raise ValueError("Invalid executable header")
        print(f"PASS  {key} ({wanted['role']})  {path.name}")
        print(f"      Disc, SLPS_031.70 and DATA.BIN verified. Load {base:#010x}, entry {entry:#010x}")
        return exe, data
    raise ValueError(f"No exact {key} image under {root}. Check the folder and disc version.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=DEFAULT, help="Disc folder or English BIN")
    parser.add_argument("--compare", action="store_true", help="Also verify the Japanese reference")
    args = parser.parse_args()
    en, data = load(args.root, "en-v1.1")
    if args.compare:
        jp, ref = load(args.root, "jp")
        changed = sum(a != b for a, b in zip(en, jp))
        sectors = sum(data[i:i+BLOCK] != ref[i:i+BLOCK] for i in range(0, len(data), BLOCK))
        print(f"SLPS_031.70   {changed:,} of {len(en):,} bytes differ")
        print(f"DATA.BIN      {sectors:,} of {len(data)//BLOCK:,} logical sectors differ")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as err:
        sys.exit(str(err))
