# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["UnityPy==1.25.4", "TypeTreeGeneratorAPI==0.0.10"]
# ///
"""Inventory every TextMeshPro component in scenes and asset files.

    uv run tools/scan_text.py --game "/path/to/Apple Crumble"

Writes en/text_components.tsv (git-ignored; contains game text) and
prints counts only. For each TMP component: its font, whether it has a
LocalizableTMPText (key, font type, ignoreLocalisation) and its serialized
text. Use it to find:

- static text: TMP with letters but no LocalizableTMPText, which never
  goes through the localization system (needs a text patch);
- localized text drawn in an ASCII-only font;
- keys missing from EnglishUI.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acdialogue  # noqa: E402
import acunity  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TMP_CLASSES = {"TextMeshProUGUI", "TextMeshPro"}
COLUMNS = ["file", "game_object", "path", "component", "font", "localizable", "font_type", "key", "has_letters", "text"]


def font_names(data: Path) -> dict[tuple[str, int], str]:
    """(asset file, path id) -> TMP_FontAsset name, across all .assets files."""
    out = {}
    for path in sorted(data.glob("*.assets")):
        if path.name.startswith("globalgamemanagers"):
            continue
        env = acunity.load(path, *acunity.managers(data))
        for obj in env.objects:
            if obj.assets_file.name == path.name and obj.type.name == "MonoBehaviour" \
                    and acunity.class_name(obj) == "TMP_FontAsset":
                out[(path.name, obj.path_id)] = obj.read(check_read=False).m_Name
    return out


def scan_file(path: Path, data: Path, fonts: dict, generator) -> list[dict]:
    env = acunity.load(path, *acunity.managers(data))
    tmps, locs = [], {}
    for obj in env.objects:
        if obj.assets_file.name != path.name or obj.type.name != "MonoBehaviour":
            continue
        cls = acunity.class_name(obj)
        if cls in TMP_CLASSES:
            tmps.append((obj, cls))
        elif cls == "LocalizableTMPText":
            raw = obj.get_raw_data()
            locs[acunity.game_object_id(raw)] = acunity.read_localizable_tmp_text(raw)
    paths = acunity.hierarchy_paths(env, path.name)
    env.typetree_generator = generator  # only after class_name() lookups
    rows = []
    for obj, cls in tmps:
        tree = obj.read_typetree()
        go = tree["m_GameObject"]["m_PathID"]
        text = tree.get("m_text", "") or ""
        font = fonts.get(acunity.pptr_target(obj, tree["m_fontAsset"]), "?")
        loc = locs.get(go)
        if loc is None:
            state, font_type, key = "none", "", ""
        else:
            ft, key, ignore = loc
            state = "ignored" if ignore else "yes"
            font_type = acunity.FONT_TYPES[ft] if 0 <= ft < len(acunity.FONT_TYPES) else str(ft)
        rows.append({
            "file": path.name, "game_object": str(go), "path": paths.get(go, ""),
            "component": cls, "font": font,
            "localizable": state, "font_type": font_type, "key": key,
            "has_letters": "1" if re.search(r"[A-Za-z]{2}", re.sub(r"<[^>]*>", "", text)) else "0",
            "text": text,
        })
    return rows


def tsv_field(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "")


def scan_all(game: Path) -> list[dict]:
    """Rows for every TMP component in the game (raw text, unescaped)."""
    data = acunity.data_dir(game)
    fonts = font_names(data)
    generator = acunity.typetree_generator(data)
    rows = []
    for path in acunity.content_files(data):
        rows += scan_file(path, data, fonts, generator)
    return rows


def is_static(row: dict) -> bool:
    """Text with letters that never goes through the localization system."""
    return row["localizable"] != "yes" and row["has_letters"] == "1"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, type=Path, help="Apple Crumble install directory")
    ap.add_argument("--out", type=Path, default=ROOT / "en" / "text_components.tsv")
    args = ap.parse_args()

    rows = scan_all(args.game)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for r in rows:
            f.write("\t".join(tsv_field(r[c]) for c in COLUMNS) + "\n")

    # Counts only: never print game text.
    print(f"{len(rows)} TMP components -> {args.out}")
    by_state = Counter(r["localizable"] for r in rows)
    print("localizable: " + ", ".join(f"{k}={v}" for k, v in sorted(by_state.items())))
    static = [r for r in rows if is_static(r)]
    print(f"static text with letters (not localized): {len(static)} in "
          + ", ".join(f"{f}={n}" for f, n in sorted(Counter(r['file'] for r in static).items())))
    print("static text by font: " + ", ".join(f"{f}={n}" for f, n in Counter(r["font"] for r in static).most_common()))
    loc = [r for r in rows if r["localizable"] == "yes"]
    print("localized by font type: " + ", ".join(f"{f}={n}" for f, n in Counter(r["font_type"] for r in loc).most_common()))
    print(f"localized with empty key (set at runtime): {sum(1 for r in loc if not r['key'])}")
    ui_src = ROOT / "en" / "raw" / "EnglishUI.txt"
    if ui_src.exists():
        ui = {k for k, _ in acdialogue.parse_ui(ui_src.read_text(encoding="utf-8"))}
        missing = {r["key"] for r in loc if r["key"] and r["key"] not in ui}
        print(f"localized keys missing from EnglishUI: {len(missing)} unique")


if __name__ == "__main__":
    main()
