# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["UnityPy==1.25.4", "TypeTreeGeneratorAPI==0.0.10", "polib==1.2.0"]
# ///
"""Extract Apple Crumble's English text from a local install and write
gettext templates.

    uv run tools/extract.py --game "/path/to/Apple Crumble"

Output (under --out, default en/, which is git-ignored: English text is
never committed):

    raw/EnglishUI.txt                   UI source as shipped
    raw/conversations/actN/<id>.txt     conversation sources as shipped
    pot/ui.pot                          UI strings, msgctxt = UI key
    pot/dialogue/actN.pot               dialogue lines and choice options,
                                        msgctxt = lookup key
    pot/static.pot                      text set in scenes without a
                                        localization key, msgctxt =
                                        static.<hash of the English text>
    keys.tsv                            every key + source, for update diffs
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import polib
import UnityPy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acdialogue  # noqa: E402
import acunity  # noqa: E402
import scan_text  # noqa: E402

UI_ASSET = "sharedassets2.assets"
UI_NAME = "EnglishUI"
# Speech values the game treats as directives, never displayed (BaseDialogue).
NOT_DISPLAYED = {"$SHOW_OPTIONS"}
# Extracted comment that tools/build.py turns into a lint error on non-ASCII text.
ASCII_ONLY_COMMENT = "ASCII only: PixelifySans font has no accents (write e, not é)"
PUZZLE_COMMENT = "Puzzle word (PasswordButton): keep consistent with any in-game clue"
# Debug / demo-build canvases: static text there is never shown to players.
STATIC_SKIP = ("Canvases/ConsoleCommandsCanvas/", "Canvases/FPSCanvas/", "Canvases/DemoCanvas/")
CREDITS_COMMENT = "Credits: leave names untranslated (English is kept), translate role and section titles"
STATIC_COMMENT = ("Static text: no localization key in the game. The plugin swaps it "
                  "when the on-screen text equals the English exactly. Line breaks allowed.")


def static_key(text: str) -> str:
    """Stable key for a static text. Changes if the English changes."""
    return "static." + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def build_static_pot(game: Path, version: str, ui: dict[str, str], dialogue: dict[str, str]) -> polib.POFile:
    """One entry per unique static text, with where it appears and in which font."""
    scenes = acunity.scene_names(acunity.data_dir(game))
    by_text: dict[str, list[dict]] = defaultdict(list)
    for row in scan_text.scan_all(game):
        if scan_text.is_static(row) and not row["path"].startswith(STATIC_SKIP):
            by_text[row["text"]].append(row)

    def where(r: dict) -> str:
        return f"{scenes.get(r['file'], r['file'])}: {r['path']}"

    pot = new_pot(version)
    for text, rows in sorted(by_text.items(), key=lambda kv: sorted(where(r) for r in kv[1])[0]):
        comments = [STATIC_COMMENT]
        comments += [f"Where: {w}" for w in sorted({where(r) for r in rows})]
        if any("/CreditsCanvas/" in f"/{r['path']}" for r in rows):
            comments.append(CREDITS_COMMENT)
        comments.append("Font: " + ", ".join(sorted({r["font"] for r in rows})))
        if any(r["localizable"] == "ignored" for r in rows):
            comments.append("LocalizableTMPText has ignoreLocalisation set")
        if any(r["font"].startswith("PixelifySans") for r in rows):
            comments.append(ASCII_ONLY_COMMENT)
        same = [k for k, v in ui.items() if v == text] + [k for k, v in dialogue.items() if v == text]
        if same:
            comments.append("Same English as: " + ", ".join(sorted(same)[:3]))
        pot.append(polib.POEntry(msgctxt=static_key(text), msgid=text, msgstr="", comment="\n".join(comments)))
    return pot


def load_conversations(data_dir: Path) -> list[tuple[str, str, str]]:
    """Return (folder, id, text) for every conversation under Resources/Conversations/actN."""
    ggm = UnityPy.load(str(data_dir / "globalgamemanagers"))
    ggm_file = next(iter(ggm.files.values()))
    externals = [e.path for e in ggm_file.externals]

    wanted: dict[str, dict[int, str]] = defaultdict(dict)  # asset file -> path_id -> resource path
    for obj in ggm.objects:
        if obj.type.name != "ResourceManager":
            continue
        for path, ptr in obj.read_typetree()["m_Container"]:
            if not path.startswith("conversations/"):
                continue
            asset_file = externals[ptr["m_FileID"] - 1]
            wanted[asset_file][ptr["m_PathID"]] = path

    out = []
    for asset_file, ids in wanted.items():
        env = UnityPy.load(str(data_dir / asset_file))
        for obj in env.objects:
            if obj.path_id not in ids or obj.type.name != "TextAsset":
                continue
            ta = obj.read()
            folder = ids[obj.path_id].split("/")[1] if ids[obj.path_id].count("/") == 2 else ""
            out.append((folder, ta.m_Name, _text(ta)))
    return out


def load_english_ui(data_dir: Path) -> str:
    env = UnityPy.load(str(data_dir / UI_ASSET))
    for obj in env.objects:
        if obj.type.name == "TextAsset":
            ta = obj.read()
            if ta.m_Name == UI_NAME:
                return _text(ta)
    raise SystemExit(f"{UI_NAME} not found in {UI_ASSET}")


def load_puzzle_words(data_dir: Path) -> dict[str, bool]:
    """UI keys shown by PasswordButton word pickers -> True if drawn in an ASCII-only font.

    PasswordButton cycles its LocalizableTMPText through `wordKeys` (UI keys).
    The puzzle answer is checked by index, so the words can be translated,
    but the PixelifySans font has no accented glyphs.

    Raw parse: in PasswordButton, `wordKeys` (List<string>) directly follows
    the `text` PPtr (BaseButton's fields can't be skipped reliably).
    """
    words: dict[str, bool] = {}
    for level in acunity.levels(data_dir):
        env = acunity.load(level, *acunity.managers(data_dir))
        buttons, font_types = [], {}
        for obj in env.objects:
            if obj.assets_file.name != level.name or obj.type.name != "MonoBehaviour":
                continue
            cls = acunity.class_name(obj)
            if cls == "PasswordButton":
                buttons.append(obj)
            elif cls == "LocalizableTMPText":
                font_types[obj.path_id] = acunity.read_localizable_tmp_text(obj.get_raw_data())[0]
        for obj in buttons:
            raw = obj.get_raw_data()
            hits = [(raw.find(struct.pack("<iq", 0, pid)), pid) for pid in font_types]
            hits = [(off, pid) for off, pid in hits if off >= 0]
            if len(hits) != 1:
                raise SystemExit(f"{level.name}: PasswordButton {obj.path_id}: expected 1 text PPtr, found {len(hits)}")
            off, pid = hits[0]
            off += 12
            count = struct.unpack_from("<i", raw, off)[0]
            off += 4
            for _ in range(count):
                key = acunity.read_string(raw, off)
                off = acunity.skip_string(raw, off)
                words[key] = words.get(key, False) or font_types[pid] in acunity.ASCII_ONLY_FONT_TYPES
    return words


def _text(ta) -> str:
    script = ta.m_Script
    if isinstance(script, (bytes, bytearray)):
        return script.decode("utf-8-sig")
    return script.encode("utf-8", "surrogateescape").decode("utf-8-sig")


def new_pot(game_version: str) -> polib.POFile:
    pot = polib.POFile(wrapwidth=0)
    pot.metadata = {
        "Project-Id-Version": f"Apple Crumble {game_version}",
        "POT-Creation-Date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M+0000"),
        "MIME-Version": "1.0",
        "Content-Type": "text/plain; charset=UTF-8",
        "Content-Transfer-Encoding": "8bit",
    }
    return pot


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, type=Path, help="Apple Crumble install directory")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "en")
    args = ap.parse_args()

    data_dir = args.game / "Apple Crumble_Data"
    version = (args.game / "BundleVersion.txt").read_text().strip()
    out: Path = args.out
    (out / "raw" / "conversations").mkdir(parents=True, exist_ok=True)
    (out / "pot" / "dialogue").mkdir(parents=True, exist_ok=True)
    keys_tsv = ["kind\tkey\tsource\ttext"]

    # --- UI ---
    ui_text = load_english_ui(data_dir)
    (out / "raw" / f"{UI_NAME}.txt").write_text(ui_text, encoding="utf-8")
    ui_pot = new_pot(version)
    puzzle_words = load_puzzle_words(data_dir)
    for key, value in acdialogue.parse_ui(ui_text):
        comments = []
        if key in puzzle_words:
            comments.append(PUZZLE_COMMENT)
            if puzzle_words[key]:
                comments.append(ASCII_ONLY_COMMENT)
        ui_pot.append(polib.POEntry(msgctxt=key, msgid=value, msgstr="", comment="\n".join(comments)))
        keys_tsv.append(f"ui\t{key}\t{UI_NAME}\t{value}")
    ui_pot.save(str(out / "pot" / "ui.pot"))

    # --- Dialogue ---
    conversations = load_conversations(data_dir)
    skipped = []
    pots: dict[str, polib.POFile] = {}
    seen: dict[str, polib.POEntry] = {}
    n_lines = n_options = n_dupes = 0
    conflicts = []

    for folder, conv_id, text in sorted(conversations):
        if not folder:  # root of Conversations/: test, camera and trailer files
            skipped.append(conv_id)
            continue
        (out / "raw" / "conversations" / folder).mkdir(exist_ok=True)
        (out / "raw" / "conversations" / folder / f"{conv_id}.txt").write_text(text, encoding="utf-8")

        conv = acdialogue.parse(conv_id, text)
        pot = pots.setdefault(folder, new_pot(version))
        for e in conv.entries:
            if e.text in NOT_DISPLAYED:
                continue
            ref = f"{folder}/{conv_id}.txt:{e.source_line}"
            if e.key in seen:
                prev = seen[e.key]
                if prev.msgid != e.text:
                    conflicts.append(f"{e.key}: {prev.msgid!r} vs {e.text!r} ({ref})")
                prev.occurrences.append((ref, ""))
                n_dupes += 1
                continue
            comments = [f"{conv.type}, section {e.section}"]
            if e.kind == "line":
                comments.insert(0, f"{e.speaker} ({e.emotion})")
                if e.text.startswith("_"):
                    comments.append("Inner monologue (leading '_')")
                if e.voice_override:
                    comments.append("Voice line override, key shared with another conversation")
                n_lines += 1
            else:
                comments.insert(0, "Choice option")
                n_options += 1
            entry = polib.POEntry(
                msgctxt=e.key, msgid=e.text, msgstr="",
                comment="\n".join(comments), occurrences=[(ref, "")],
            )
            pot.append(entry)
            seen[e.key] = entry
            keys_tsv.append(f"{e.kind}\t{e.key}\t{folder}/{conv_id}\t{e.text}")

    for folder, pot in pots.items():
        pot.save(str(out / "pot" / "dialogue" / f"{folder}.pot"))

    # --- Static scene text ---
    static_pot = build_static_pot(args.game, version, {e.msgctxt: e.msgid for e in ui_pot},
                                  {k: e.msgid for k, e in seen.items()})
    static_pot.save(str(out / "pot" / "static.pot"))
    for e in static_pot:
        keys_tsv.append(f"static\t{e.msgctxt}\tscene\t{scan_text.tsv_field(e.msgid)}")
    (out / "keys.tsv").write_text("\n".join(keys_tsv) + "\n", encoding="utf-8")

    print(f"Game version {version}")
    print(f"UI: {len(ui_pot)} strings ({len(puzzle_words)} puzzle words, "
          f"{sum(puzzle_words.values())} ASCII-only, {len(set(puzzle_words) - {e.msgctxt for e in ui_pot})} not in UI)")
    print(f"Dialogue: {len(conversations) - len(skipped)} conversations, "
          f"{n_lines} lines, {n_options} options, {n_dupes} duplicate keys merged")
    print(f"Static: {len(static_pot)} unique texts")
    print(f"Skipped (test/trailer): {', '.join(skipped)}")
    for c in conflicts:
        print(f"WARNING key conflict: {c}")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
