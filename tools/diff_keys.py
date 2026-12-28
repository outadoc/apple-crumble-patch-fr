"""Compare two keys.tsv files written by tools/extract.py (e.g. before and
after a game update) and report added, removed and changed keys.

    cp en/keys.tsv keys-1.0.11.tsv      # before updating the game
    uv run tools/extract.py --game ...  # after the update
    python3 tools/diff_keys.py keys-1.0.11.tsv en/keys.tsv

Removed keys whose text reappears under a new key are reported as "moved"
(typically a line inserted earlier in the same conversation, which shifts
every following index).
"""

import argparse
import csv
import sys
from pathlib import Path


def load(path: Path) -> dict[str, tuple[str, str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        return {(r["kind"] + ":" + r["key"]): (r["kind"], r["source"], r["text"]) for r in rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old", type=Path)
    ap.add_argument("new", type=Path)
    args = ap.parse_args()
    old, new = load(args.old), load(args.new)

    old_by_text: dict[tuple[str, str, str], list[str]] = {}
    for k, v in old.items():
        old_by_text.setdefault(v, []).append(k)

    moved, changed, added, consumed = [], [], [], set()
    for k, v in sorted(new.items()):
        if k in old and old[k][2] == v[2]:
            continue
        # Same text in the same conversation under another key: an index shift.
        sources = [o for o in old_by_text.get(v, []) if o != k and o not in consumed]
        if sources:
            moved.append((sources[0], k))
            consumed.add(sources[0])
        elif k in old:
            changed.append(k)
        else:
            added.append(k)
    removed = sorted(k for k in old if k not in new and k not in consumed)

    for k, t in moved:
        print(f"moved    {k} -> {t}")
    for k in changed:
        print(f"changed  {k}: {old[k][2]!r} -> {new[k][2]!r}")
    for k in removed:
        print(f"removed  {k}: {old[k][2]!r}")
    for k in added:
        print(f"added    {k}: {new[k][2]!r}")
    print(f"\n{len(moved)} moved, {len(changed)} changed, {len(removed)} removed, {len(added)} added",
          file=sys.stderr)


if __name__ == "__main__":
    main()
