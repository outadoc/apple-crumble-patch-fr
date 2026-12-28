# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["UnityPy==1.25.4"]
# ///
"""Dump every Texture2D from a local install, to look for text in images.

    uv run tools/extract_images.py --game "/path/to/Apple Crumble"

Writes en/textures/<asset file>/<name>__<path id>.png and
en/textures/index.tsv (git-ignored: game art is never committed). Prints
counts only. Then run tools/scan_images.py to flag textures with words.

Textures that are clearly not color art (normal, mask, roughness maps,
lightmaps...) are listed in the index but not written, see NON_COLOR.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acunity  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NON_COLOR = re.compile(
    r"(^|[_\- ])(n|nrm|normal|normals|normalmap|mask|masks|rough|roughness|metal|metallic|"
    r"ao|occlusion|height|disp|displacement|spec|specular|smoothness|orm|mra)($|[_\- \d])"
    r"|^lightmap-|^reflectionprobe-|^fontatlas|sdf",
    re.IGNORECASE,
)
MIN_SIZE = 32  # smaller textures can't hold readable text
COLUMNS = ["file", "path_id", "name", "width", "height", "format", "written", "png"]


def safe(name: str) -> str:
    return re.sub(r"[^\w.\-]+", "_", name)[:80] or "unnamed"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, type=Path, help="Apple Crumble install directory")
    ap.add_argument("--out", type=Path, default=ROOT / "en" / "textures")
    args = ap.parse_args()

    data = acunity.data_dir(args.game)
    rows, skipped, errors = [], Counter(), 0
    for path in acunity.content_files(data):
        env = acunity.load(path)
        for obj in env.objects:
            if obj.assets_file.name != path.name or obj.type.name != "Texture2D":
                continue
            tex = obj.read()
            name = tex.m_Name or ""
            row = {"file": path.name, "path_id": str(obj.path_id), "name": name,
                   "width": str(tex.m_Width), "height": str(tex.m_Height),
                   "format": str(getattr(tex.m_TextureFormat, "name", tex.m_TextureFormat)),
                   "written": "", "png": ""}
            if max(tex.m_Width, tex.m_Height) < MIN_SIZE:
                row["written"] = "small"
            elif NON_COLOR.search(name):
                row["written"] = "non-color"
            else:
                png = args.out / path.name / f"{safe(name)}__{obj.path_id}.png"
                try:
                    png.parent.mkdir(parents=True, exist_ok=True)
                    tex.image.save(png)
                    row["written"], row["png"] = "yes", str(png.relative_to(args.out))
                except Exception as e:  # unsupported format, missing .resS...
                    row["written"] = f"error: {type(e).__name__}"
                    errors += 1
            skipped[row["written"].split(":")[0]] += 1
            rows.append(row)

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "index.tsv").open("w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for r in rows:
            f.write("\t".join(r[c].replace("\t", " ") for c in COLUMNS) + "\n")
    print(f"{len(rows)} textures: " + ", ".join(f"{k}={v}" for k, v in sorted(skipped.items())))
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
