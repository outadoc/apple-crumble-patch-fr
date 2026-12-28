# Apple Crumble — traduction française (unofficial)

BepInEx 5 plugin that adds French to Apple Crumble, using the game's own
(unused) localization system.

## Layout

- `src/` — the plugin (`AppleCrumbleFR.dll`).
- `po/` — the translation, gettext `.po` files (`msgctxt` = game key).
  `po/static.po` holds text set directly in scenes, with no game key
  (`msgctxt` = hash of the English text).
- `tools/` — extraction and build scripts (run with [uv](https://docs.astral.sh/uv/)).
- `en/` — English text extracted from your own install. Git-ignored.
- `fr/` — game CSVs generated from `po/`. Git-ignored.
- `package/` — files shipped in the release zip (player README, changelog,
  icon). `dist/` holds the built zips (git-ignored).
- `PLAN.md` — the localization plan: findings about the game, decisions,
  progress.

## Development setup

- Install [BepInEx 5.4.23.x](https://github.com/BepInEx/BepInEx/releases)
  in the game folder. Tested with 5.4.23.6 `linux_x64` on the native
  Linux build.
- In `run_bepinex.sh`, set `executable_name="Apple Crumble"`, then set
  the Steam launch option to `./run_bepinex.sh %command%`. On Proton or
  Windows, use the `win_x64` build instead (Proton also needs
  `WINEDLLOVERRIDES="winhttp=n,b" %command%`).
- Optional: make the game folder a git repo (ignore `BepInEx/cache/`,
  `BepInEx/LogOutput.log`, `BepInEx/plugins/AppleCrumbleFR/` and
  `BepInEx/config/fr.applecrumble.translation.cfg`) so the BepInEx
  install can be rolled back.
- .NET 8 SDK to build the plugin (e.g. `mise exec dotnet@8.0.428 --
  dotnet build ...`), [uv](https://docs.astral.sh/uv/) for the tools,
  `ilspycmd` to decompile the game for `tools/scan_code.py`.

## Workflow

```sh
GAME="/path/to/Apple Crumble"

# 1. Extract English text and templates from the installed game -> en/
uv run tools/extract.py --game "$GAME"

# 2. Create / update po/ from the templates (new strings, fuzzy, obsolete)
uv run tools/update_po.py

# 3. Translate po/**/*.po (Poedit, Lokalize, a text editor...)

# 4. Lint and build fr/*.csv
uv run tools/build.py

# 5. Build the plugin and copy it with fr/ into the game's BepInEx/plugins
cd src && dotnet build -c Release -p:Deploy=true -p:GameDir="$GAME"

# 6. Release zip (Thunderstore layout) -> dist/
python3 tools/package.py
```

After a game update, keep the old `en/keys.tsv`, re-extract, and run
`python3 tools/diff_keys.py old-keys.tsv en/keys.tsv` to see moved,
changed, removed and added keys.

Set `LogMissingKeys = true` in
`BepInEx/config/fr.applecrumble.translation.cfg` to log every key shown
in game without a French translation.

## Scan tools

Diagnostics, rerun after a game update. Each writes its details (which
contain game text) to `en/` and prints only counts or masked text.

```sh
# Every TMP text component: font, LocalizableTMPText key, static text
uv run tools/scan_text.py --game "$GAME"      # -> en/text_components.tsv

# French glyph coverage of each TMP font asset
uv run tools/scan_fonts.py --game "$GAME"

# String literals in game code that may reach the screen
ilspycmd -p -o /tmp/ac-src "$GAME/Apple Crumble_Data/Managed/Assembly-CSharp.dll"
uv run tools/scan_code.py /tmp/ac-src         # -> en/code_strings.tsv
# Key names and prompts live in the input assembly, check it too
ilspycmd -p -o /tmp/ac-src-input "$GAME/Apple Crumble_Data/Managed/AllTheBees.InputSystemPlus.dll"

# Images: dump all textures, OCR them to flag text (slow, ~15 min)
uv run tools/extract_images.py --game "$GAME"  # -> en/textures/
uv run tools/scan_images.py                    # -> en/textures/ocr.tsv
```

`images/review.tsv` records, per texture with text, whether to translate
it (decided by eye; names and kinds only, no game text).

`tools/acunity.py` holds the shared raw-data readers (the build has no
type trees for game scripts).

## Translation rules (enforced by `tools/build.py`)

- Keep tags exactly: `%interact`, `<yellow>…</yellow>`, `<newLine>`,
  `<bulletPoint>`, and any other `<…>` tag.
- No line breaks; use `<newLine>`.
- The fonts lack `œ Œ Ÿ` and U+202F: write `oe`/`OE`, and use U+00A0
  (no-break space) before `: ; ! ?` and inside `« »`.
- Keep a leading `_` (Jess's inner monologue) if the English has one.
- Use the typographic apostrophe `’` (warning only).
- Entries marked `ASCII only` (puzzle words in the PixelifySans font):
  plain ASCII, no accents, straight `'`.
