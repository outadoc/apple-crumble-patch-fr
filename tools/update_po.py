# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["polib==1.2.0"]
# ///
"""Create or update the French .po files from the templates in en/pot/.

    uv run tools/update_po.py

New strings are added untranslated, removed strings become obsolete (#~),
and strings whose English text changed are kept but marked fuzzy.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pot", type=Path, default=ROOT / "en" / "pot")
    ap.add_argument("--po", type=Path, default=ROOT / "po")
    args = ap.parse_args()

    pots = sorted(args.pot.rglob("*.pot"))
    if not pots:
        raise SystemExit(f"No .pot files in {args.pot}. Run tools/extract.py first.")

    for pot_path in pots:
        rel = pot_path.relative_to(args.pot).with_suffix(".po")
        po_path = args.po / rel
        po_path.parent.mkdir(parents=True, exist_ok=True)
        pot = polib.pofile(str(pot_path), wrapwidth=0)

        if po_path.exists():
            po = polib.pofile(str(po_path), wrapwidth=0)
            before = {e.msgctxt: e.msgid for e in po if not e.obsolete}
            po.merge(pot)
            # polib.merge matches on (msgctxt, msgid); a changed English text
            # loses its translation. Recover it from the old entry as fuzzy.
            changed = 0
            obsolete = {e.msgctxt: e for e in po if e.obsolete}
            for e in list(po):
                if e.obsolete or e.msgstr or e.msgctxt not in obsolete:
                    continue
                old = obsolete.pop(e.msgctxt)
                if old.msgstr and before.get(e.msgctxt) != e.msgid:
                    e.msgstr = old.msgstr
                    e.previous_msgid = old.msgid
                    e.flags.append("fuzzy")
                    po.remove(old)
                    changed += 1
            status = f"updated, {changed} changed source string(s) marked fuzzy"
        else:
            po = polib.POFile(wrapwidth=0)
            po.metadata = dict(pot.metadata)
            po.metadata.update({"Language": "fr", "Plural-Forms": "nplurals=2; plural=(n > 1);"})
            for e in pot:
                po.append(polib.POEntry(msgctxt=e.msgctxt, msgid=e.msgid, msgstr="",
                                        comment=e.comment, occurrences=e.occurrences))
            status = "created"

        po.save(str(po_path))
        done = sum(1 for e in po if e.translated() and not e.obsolete)
        total = sum(1 for e in po if not e.obsolete)
        print(f"{rel}: {status} ({done}/{total} translated)")


if __name__ == "__main__":
    main()
