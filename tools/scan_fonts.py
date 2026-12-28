# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["UnityPy==1.25.4"]
# ///
"""Check which of the translation's characters (language.toml) each TMP font asset can render.

    uv run tools/scan_fonts.py --game "/path/to/Apple Crumble"

Reads each TMP_FontAsset's character table from raw data (no type trees in
the build): the longest run of 16-byte records (elementType=1, unicode,
glyphIndex, scale=1.0). Static atlases only; a dynamic font can add glyphs
at runtime from its source TTF, if that ships.
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acunity  # noqa: E402
import aclanguage as lang  # noqa: E402


def character_table(raw: bytes) -> set[int]:
    best: list[int] = []
    for align in range(4):
        i, run = align, []
        while i + 16 <= len(raw):
            kind, code, glyph, scale = struct.unpack_from("<IIIf", raw, i)
            if kind == 1 and scale == 1.0 and 0 < code < 0x110000 and glyph < 100000:
                run.append(code)
                i += 16
            else:
                if len(run) > len(best):
                    best = run
                run = []
                i += 4
        if len(run) > len(best):
            best = run
    return set(best)


def show(ch: str) -> str:
    return f"U+{ord(ch):04X}" if ch in "  " else ch


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, type=Path, help="Apple Crumble install directory")
    args = ap.parse_args()

    data = acunity.data_dir(args.game)
    for path in sorted(data.glob("*.assets")):
        if path.name.startswith("globalgamemanagers"):
            continue
        env = acunity.load(path, *acunity.managers(data))
        for obj in env.objects:
            if obj.assets_file.name != path.name or obj.type.name != "MonoBehaviour" \
                    or acunity.class_name(obj) != "TMP_FontAsset":
                continue
            chars = character_table(obj.get_raw_data())
            name = obj.read(check_read=False).m_Name
            if not chars:
                print(f"{path.name}: {name}: no static character table (dynamic?)")
                continue
            ascii_only = max(chars) < 0x80
            missing = [show(c) for c in lang.CHARACTERS if ord(c) not in chars]
            print(f"{path.name}: {name}: {len(chars)} chars{' (ASCII only)' if ascii_only else ''}, "
                  f"missing: {' '.join(missing) if missing else 'none'}")


if __name__ == "__main__":
    main()
