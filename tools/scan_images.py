# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["rapidocr_onnxruntime==1.4.4", "Pillow"]
# ///
"""OCR the textures dumped by tools/extract_images.py to flag those with words.

    uv run tools/scan_images.py

Writes en/textures/ocr.tsv (git-ignored: contains game text): one row per
texture with the number of word-like OCR hits, mean confidence and the
recognized text. Prints counts only. OCR misses some handwriting and
reads noise as letters, so the hits are a shortlist to check by eye,
recorded in images/review.tsv.
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from PIL import Image
from rapidocr_onnxruntime import RapidOCR

ROOT = Path(__file__).resolve().parent.parent
MAX_SIDE = 2048
MIN_SCORE = 0.6
WORD = re.compile(r"[A-Za-z]{3,}")


def ocr(engine: RapidOCR, png: Path, tmp: Path) -> list[tuple[str, float]]:
    img = Image.open(png).convert("RGBA")
    # Text on transparent sprites: flatten on mid-grey so both dark and light ink show.
    bg = Image.new("RGBA", img.size, (128, 128, 128, 255))
    img = Image.alpha_composite(bg, img).convert("RGB")
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE))
    img.save(tmp)
    result, _ = engine(str(tmp))
    return [(text, float(score)) for _, text, score in (result or [])]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=ROOT / "en" / "textures")
    args = ap.parse_args()

    with (args.dir / "index.tsv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["written"] == "yes"]
    engine = RapidOCR()
    tmp = args.dir / ".ocr_tmp.png"
    out, flagged = [], 0
    for i, r in enumerate(rows, 1):
        hits = [(t, s) for t, s in ocr(engine, args.dir / r["png"], tmp) if s >= MIN_SCORE and WORD.search(t)]
        words = sum(len(WORD.findall(t)) for t, _ in hits)
        mean = sum(s for _, s in hits) / len(hits) if hits else 0.0
        flagged += words > 0
        out.append([r["png"], r["width"], r["height"], str(words), f"{mean:.2f}",
                    " | ".join(t.replace("\t", " ") for t, _ in hits)])
        if i % 100 == 0:
            print(f"{i}/{len(rows)} scanned, {flagged} with words")
    tmp.unlink(missing_ok=True)
    out.sort(key=lambda x: -int(x[3]))
    with (args.dir / "ocr.tsv").open("w", encoding="utf-8") as f:
        f.write("png\twidth\theight\twords\tscore\ttext\n")
        for row in out:
            f.write("\t".join(row) + "\n")
    print(f"{len(rows)} textures scanned, {flagged} with word-like text "
          f"({sum(1 for x in out if int(x[3]) >= 3)} with 3+ words) -> {args.dir / 'ocr.tsv'}")


if __name__ == "__main__":
    main()
