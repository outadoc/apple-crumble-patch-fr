# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["polib==1.2.0"]
# ///
"""Build the game CSVs (lang/) from the translated .po files (po/), with lint.

    uv run tools/build.py          # writes lang/ui.csv, lang/dialogue/actN.csv, lang/static.csv, lang/language.txt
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

import aclanguage as lang

ROOT = Path(__file__).resolve().parent.parent

# Characters the game fonts lack, found with tools/scan_fonts.py (recheck
# for another language). PixelifySans is ASCII only: see ASCII_ONLY_MARK.
FORBIDDEN = {
    "œ": "write 'oe'",
    "Œ": "write 'OE'",
    "Ÿ": "write 'Y'",
    " ": "use U+00A0 (no-break space), not U+202F",
}
# Markup that must survive translation unchanged (same count as in English).
TAG_RE = re.compile(r"%interact|</?[A-Za-z][^<>]*>")
# Typography rules of the target language, from language.toml [lint].
_nbsp = [f" [{re.escape(lang.LINT_NBSP_BEFORE)}]"] if lang.LINT_NBSP_BEFORE else []
_nbsp += [f"[{re.escape(lang.LINT_NBSP_AFTER)}] "] if lang.LINT_NBSP_AFTER else []
NBSP_RE = re.compile("|".join(_nbsp)) if _nbsp else None
# Set by tools/extract.py on keys drawn in an ASCII-only font (PixelifySans).
ASCII_ONLY_MARK = "ASCII only:"


def lint(entry: polib.POEntry, where: str, static: bool = False) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    src, dst = entry.msgid, entry.msgstr
    for ch, fix in FORBIDDEN.items():
        if ch in dst:
            errors.append(f"contains {ch!r} ({fix})")
    ascii_only = ASCII_ONLY_MARK in (entry.comment or "")
    if ascii_only and not dst.isascii():
        errors.append("non-ASCII character in an ASCII-only (PixelifySans) string: drop accents, use ' not ’")
    if "\r" in dst or ("\n" in dst and not static):
        errors.append("contains a line break (use <newLine>)")
    if static and src.count("\n") != dst.count("\n"):
        warnings.append(f"{src.count(chr(10))} line break(s) in English, {dst.count(chr(10))} in translation")
    if len(dst) < 2:
        errors.append("is shorter than 2 characters (the game's parser would crash)")
    if Counter(TAG_RE.findall(src)) != Counter(TAG_RE.findall(dst)):
        errors.append(f"tags differ: {sorted(TAG_RE.findall(src))} -> {sorted(TAG_RE.findall(dst))}")
    if src.startswith("_") != dst.startswith("_"):
        errors.append("leading '_' (inner monologue marker) must match the English")
    if NBSP_RE and NBSP_RE.search(dst):
        warnings.append(f"regular space before {lang.LINT_NBSP_BEFORE} or after {lang.LINT_NBSP_AFTER} (use U+00A0)")
    if lang.LINT_CURLY_APOSTROPHE and "'" in dst and not ascii_only:
        warnings.append("straight apostrophe ' (use ’)")
    return [f"{where}: {e}" for e in errors], [f"{where}: {w}" for w in warnings]


def csv_line(key: str, text: str) -> str:
    if "," in key:
        raise ValueError(f"key contains a comma: {key}")
    return f'{key},"{text.replace(chr(34), chr(34) * 2)}"'


def static_line(key: str, text: str) -> str:
    """lang/static.csv line: like csv_line, with \\ and \\n escapes (read by the plugin, not the game)."""
    return csv_line(key, text.replace("\\", "\\\\").replace("\n", "\\n"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--po", type=Path, default=ROOT / "po")
    ap.add_argument("--out", type=Path, default=lang.DATA_DIR)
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
            lines += [csv_line(lang.NAME, lang.NAME), csv_line("English", "English")]
        static = rel == Path("static.po")
        n = 0
        for e in po:
            if e.obsolete or "fuzzy" in e.flags or not e.msgstr:
                continue
            if not e.msgctxt:
                errors.append(f"{rel}:{e.linenum}: entry without msgctxt (key)")
                continue
            err, warn = lint(e, f"{rel}:{e.linenum} [{e.msgctxt}]", static)
            errors += err
            warnings += warn
            lines.append((static_line if static else csv_line)(e.msgctxt, e.msgstr))
            n += 1
        total = sum(1 for e in po if not e.obsolete)
        stats.append(f"{rel}: {n}/{total}")
        out_rel = rel.with_suffix(".csv")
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

    # The output folder is fully generated: remove stale CSVs first.
    for old in args.out.rglob("*.csv"):
        old.unlink()
    for rel, content in outputs.items():
        (args.out / rel).parent.mkdir(parents=True, exist_ok=True)
        (args.out / rel).write_text(content, encoding="utf-8")
    # Language identity for the plugin (key=value, one per line).
    info = f"id={lang.ID}\nname={lang.NAME}\n"
    (args.out / lang.INFO_FILE).write_text(info, encoding="utf-8")
    print(f"Wrote {len(outputs) + 1} file(s) to {args.out}")


if __name__ == "__main__":
    main()
