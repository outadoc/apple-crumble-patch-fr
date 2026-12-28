# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["polib==1.2.0"]
# ///
"""Create or update the translated .po files from the templates in en/pot/.

    uv run tools/update_po.py

New strings are added untranslated, removed strings become obsolete (#~),
and strings whose English text changed are kept but marked fuzzy.

Static scene text (static.po) is keyed by a hash of the English, so a
changed text gets a new key. Its translation is carried over as fuzzy from
the obsolete entry found at the same scene and object path ("Where:"
comments), when that match is unambiguous.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import polib

import aclanguage as lang

ROOT = Path(__file__).resolve().parent.parent
WHERE = "Where: "


def where(e: polib.POEntry) -> set[str]:
    return {line[len(WHERE):] for line in (e.comment or "").splitlines() if line.startswith(WHERE)}


def carry_static(po: polib.POFile, obsolete_before: set[int]) -> int:
    """Copy translations of obsolete static entries to new untranslated ones at the same place, as fuzzy.

    Only entries that went obsolete in this merge are used. A new entry takes the
    old one sharing the most locations; ties, or an old entry claimed by several
    new ones, are skipped (left for the translator).
    """
    old = [e for e in po if e.obsolete and e.msgstr and id(e) not in obsolete_before and where(e)]
    new = [e for e in po if not e.obsolete and not e.msgstr and where(e)]
    best: dict[int, polib.POEntry] = {}
    for n in new:
        scored = sorted(((len(where(n) & where(o)), i) for i, o in enumerate(old)), reverse=True)
        if scored and scored[0][0] > 0 and (len(scored) == 1 or scored[1][0] < scored[0][0]):
            best[id(n)] = old[scored[0][1]]
    claims = Counter(id(o) for o in best.values())
    carried = 0
    for n in new:
        o = best.get(id(n))
        if o is None or claims[id(o)] > 1:
            continue
        n.msgstr = o.msgstr
        n.previous_msgid = o.msgid
        n.flags.append("fuzzy")
        po.remove(o)
        carried += 1
    return carried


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
            obsolete_before = {id(e) for e in po if e.obsolete}
            # polib.merge overwrites previous_msgid with the template's (none):
            # keep it on entries that are still fuzzy.
            previous = {e.msgctxt: e.previous_msgid for e in po if not e.obsolete and e.previous_msgid}
            po.merge(pot)
            for e in po:
                if not e.obsolete and "fuzzy" in e.flags and not e.previous_msgid and e.msgctxt in previous:
                    e.previous_msgid = previous[e.msgctxt]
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
            if rel == Path("static.po"):
                # Obsolete entries keep their "Where:" comments; polib.merge
                # gives the surviving ones the template's comments.
                changed += carry_static(po, obsolete_before)
            status = f"updated, {changed} changed source string(s) marked fuzzy"
        else:
            po = polib.POFile(wrapwidth=0)
            po.metadata = dict(pot.metadata)
            po.metadata.update({"Language": lang.ID, "Plural-Forms": lang.PLURAL_FORMS})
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
