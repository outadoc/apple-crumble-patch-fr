# Contributing

How the project is organized, how to work on the translation, and how to
release it. The plugin and tools are language-agnostic: see
[Translating into another language](#translating-into-another-language).

## Layout

- `language.toml` — everything specific to this translation (language id
  and name, mod name and GUID, typography lint). Read by the tools and the
  plugin build.
- `src/` — the plugin (`<mod name>.dll`).
- `po/` — the translation, gettext `.po` files (`msgctxt` = game key).
  `po/static.po` holds text set directly in scenes, with no game key
  (`msgctxt` = hash of the English text).
- `tools/` — extraction and build scripts (run with [uv](https://docs.astral.sh/uv/)).
- `en/` — English text extracted from your own install. Git-ignored.
- `lang/` — game CSVs and `language.txt` generated from `po/`, shipped
  next to the DLL. Git-ignored.
- `package/` — files shipped in the release zip (player README, changelog,
  icon). `dist/` holds the built zips (git-ignored).
- `STYLE.md` — French style guide: tone, tu/vous, terminology.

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

# 4. Lint and build lang/
uv run tools/build.py

# 5. Build the plugin and copy it with lang/ into the game's BepInEx/plugins
cd src && dotnet build -c Release -p:Deploy=true -p:GameDir="$GAME"

# 6. Release zip (Thunderstore layout) -> dist/
uv run tools/package.py
```

After a game update, keep the old `en/keys.tsv`, re-extract, and run
`python3 tools/diff_keys.py old-keys.tsv en/keys.tsv` to see moved,
changed, removed and added keys.

Set `LogMissingKeys = true` in
`BepInEx/config/fr.applecrumble.translation.cfg` to log every key shown
in game without a translation. `LogStaticText = true` does the
same for static scene text (`po/static.po`): it logs the key and object
path of each text swapped, left untranslated, or overwritten by the
game's code after a swap.

## Making a release

Releases are zips attached to GitHub Releases (never committed).

1. Set the new version in `src/Plugin.cs` (`Version = "X.Y.Z"`) and add a
   `## X.Y.Z` entry at the top of `package/CHANGELOG.md`.
2. Build and package:
   ```sh
   uv run tools/build.py
   (cd src && dotnet build -c Release)
   uv run tools/package.py          # -> dist/AppleCrumbleFR-X.Y.Z.zip
   ```
3. Test the zip in game (extract its `BepInEx` folder into a clean install).
4. Commit, tag and publish:
   ```sh
   git commit -am "Release X.Y.Z"
   git tag vX.Y.Z && git push --follow-tags
   gh release create vX.Y.Z dist/AppleCrumbleFR-X.Y.Z.zip \
     --title "X.Y.Z" --notes "<paste the CHANGELOG entry>"
   ```

## Scan tools

Diagnostics, rerun after a game update. Each writes its details (which
contain game text) to `en/` and prints only counts or masked text.

```sh
# Every TMP text component: font, LocalizableTMPText key, static text
uv run tools/scan_text.py --game "$GAME"      # -> en/text_components.tsv

# Coverage of language.toml `characters` in each TMP font asset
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

`images/review.tsv` records, per texture with text, whether it would be
worth translating (decided by eye; names and kinds only, no game text).
Images are not translated for now: these tools are kept for later.

`tools/acunity.py` holds the shared raw-data readers (the build has no
type trees for game scripts). `tools/aclanguage.py` reads `language.toml`.

## Robustness to game updates

- **Missing text falls back to English.** Changed or removed keys never
  show a wrong translation.
- **Patches fail per feature** (`src/Feature.cs`): language, missing-key
  logger, static text. If an update breaks one, the log says which and
  the others keep working. Errors inside a hook turn its feature off
  instead of reaching the game's code.
- **Changed English stays reviewable:** `update_po.py` keeps the old
  translation as fuzzy, with the previous English. Static texts are keyed
  by a hash of their English, so a changed one gets a new key; its
  translation is carried over from the obsolete entry at the same scene
  and object path.

## Translating into another language

1. Fork, then edit `language.toml`: language id and menu name, plural
   forms, the characters you need, a new mod name and GUID (so it can be
   installed next to this one), and the `[lint]` typography rules.
2. Delete `po/` and run steps 1–2 of the workflow to get empty `.po`
   files.
3. Run `tools/scan_fonts.py`: characters the game fonts lack must go into
   `FORBIDDEN` in `tools/build.py` (the current list is French). Fonts
   can't be added yet.
4. Rewrite `package/README.md` and `package/CHANGELOG.md`, and the
   translation rules below and `STYLE.md`.

## Translation rules for French (enforced by `tools/build.py`)

Terminology, tone and register are in [STYLE.md](STYLE.md).

- Keep tags exactly: `%interact`, `<yellow>…</yellow>`, `<newLine>`,
  `<bulletPoint>`, and any other `<…>` tag.
- No line breaks; use `<newLine>`.
- The fonts lack `œ Œ Ÿ` and U+202F: write `oe`/`OE`, and use U+00A0
  (no-break space) before `: ; ! ?` and inside `« »`.
- Keep a leading `_` (Jess's inner monologue) if the English has one.
- Use the typographic apostrophe `’` (warning only).
- Entries marked `ASCII only` (puzzle words in the PixelifySans font):
  plain ASCII, no accents, straight `'`.
