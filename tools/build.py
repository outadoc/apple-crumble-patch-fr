# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["polib==1.2.0"]
# ///
"""Build the game CSVs (fr/) from the French .po files (po/), with lint.

    uv run tools/build.py          # writes fr/ui.csv, fr/dialogue/actN.csv
    uv run tools/build.py --check  # lint only

Only translated, non-fuzzy entries are written; the game falls back to
English for everything else. Any lint error aborts the build.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent
LANGUAGE_NAME = "Français"

# Characters the game fonts lack (see LOCALIZATION_PLAN.md, Findings > Fonts).
FORBIDDEN = {
    "œ": "write 'oe'",
    "Œ": "write 'OE'",
    "Ÿ": "write 'Y'",
    " ": "use U+00A0 (no-break space), not U+202F",
}
# Markup that must survive translation unchanged (same count as in English).
TAG_RE = re.compile(r"%interact|</?[A-Za-z][^<>]*>")
NBSP_BEFORE = re.compile(r" ([:;!?»])|(«) ")
# Set by tools/extract.py on keys drawn in an ASCII-only font (PixelifySans).
ASCII_ONLY_MARK = "ASCII only:"


def lint(entry: polib.POEntry, where: str) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    src, dst = entry.msgid, entry.msgstr
    for ch, fix in FORBIDDEN.items():
        if ch in dst:
            errors.append(f"contains {ch!r} ({fix})")
    ascii_only = ASCII_ONLY_MARK in (entry.comment or "")
    if ascii_only and not dst.isascii():
        errors.append("non-ASCII character in an ASCII-only (PixelifySans) string: drop accents, use ' not ’")
    if "\n" in dst or "\r" in dst:
        errors.append("contains a line break (use <newLine>)")
    if len(dst) < 2:
        errors.append("is shorter than 2 characters (the game's parser would crash)")
    if Counter(TAG_RE.findall(src)) != Counter(TAG_RE.findall(dst)):
        errors.append(f"tags differ: {sorted(TAG_RE.findall(src))} -> {sorted(TAG_RE.findall(dst))}")
    if src.startswith("_") != dst.startswith("_"):
        errors.append("leading '_' (inner monologue marker) must match the English")
    if NBSP_BEFORE.search(dst):
        warnings.append("regular space before : ; ! ? » or after « (use U+00A0)")
    if "'" in dst and not ascii_only:
        warnings.append("straight apostrophe ' (use ’)")
    return [f"{where}: {e}" for e in errors], [f"{where}: {w}" for w in warnings]


def csv_line(key: str, text: str) -> str:
    if "," in key:
        raise ValueError(f"key contains a comma: {key}")
    return f'{key},"{text.replace(chr(34), chr(34) * 2)}"'


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--po", type=Path, default=ROOT / "po")
    ap.add_argument("--out", type=Path, default=ROOT / "fr")
    ap.add_argument("--check", action="store_true", help="lint only, write nothing")
    ap.add_argument("--quiet-warnings", action="store_true")
    args = ap.parse_args()

    errors, warnings, outputs = [], [], {}
    stats = []
    for po_path in sorted(args.po.rglob("*.po")):
        rel = po_path.relative_to(args.po)
        po = polib.pofile(str(po_path))
        lines = [f"// Generated from po/{rel} by tools/build.py, do not edit"]
        if rel == Path("ui.po"):
            # Menu label for the language itself, plus English's own label.
            lines += [csv_line(LANGUAGE_NAME, LANGUAGE_NAME), csv_line("English", "English")]
        n = 0
        for e in po:
            if e.obsolete or "fuzzy" in e.flags or not e.msgstr:
                continue
            if not e.msgctxt:
                errors.append(f"{rel}:{e.linenum}: entry without msgctxt (key)")
                continue
            err, warn = lint(e, f"{rel}:{e.linenum} [{e.msgctxt}]")
            errors += err
            warnings += warn
            lines.append(csv_line(e.msgctxt, e.msgstr))
            n += 1
        total = sum(1 for e in po if not e.obsolete)
        stats.append(f"{rel}: {n}/{total}")
        out_rel = Path("ui.csv") if rel == Path("ui.po") else Path("dialogue") / rel.relative_to("dialogue").with_suffix(".csv")
        outputs[out_rel] = "\n".join(lines) + "\n"

    if not args.quiet_warnings:
        for w in warnings:
            print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    print("Translated: " + ", ".join(stats))
    if errors:
        raise SystemExit(f"{len(errors)} lint error(s), nothing written.")
    if args.check:
        return

    # fr/ is fully generated: remove stale CSVs first.
    for old in args.out.rglob("*.csv"):
        old.unlink()
    for rel, content in outputs.items():
        (args.out / rel).parent.mkdir(parents=True, exist_ok=True)
        (args.out / rel).write_text(content, encoding="utf-8")
    print(f"Wrote {len(outputs)} file(s) to {args.out}")


if __name__ == "__main__":
    main()
