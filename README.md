# Apple Crumble — traduction française (unofficial)

BepInEx 5 plugin that adds French to Apple Crumble, using the game's own
(unused) localization system.

## Layout

- `src/` — the plugin (`AppleCrumbleFR.dll`).
- `po/` — the translation, gettext `.po` files (`msgctxt` = game key).
- `tools/` — extraction and build scripts (run with [uv](https://docs.astral.sh/uv/)).
- `en/` — English text extracted from your own install. Git-ignored.
- `fr/` — game CSVs generated from `po/`. Git-ignored.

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
```

After a game update, keep the old `en/keys.tsv`, re-extract, and run
`python3 tools/diff_keys.py old-keys.tsv en/keys.tsv` to see moved,
changed, removed and added keys.

Set `LogMissingKeys = true` in
`BepInEx/config/fr.applecrumble.translation.cfg` to log every key shown
in game without a French translation.

## Translation rules (enforced by `tools/build.py`)

- Keep tags exactly: `%interact`, `<yellow>…</yellow>`, `<newLine>`,
  `<bulletPoint>`, and any other `<…>` tag.
- No line breaks; use `<newLine>`.
- The fonts lack `œ Œ Ÿ` and U+202F: write `oe`/`OE`, and use U+00A0
  (no-break space) before `: ; ! ?` and inside `« »`.
- Keep a leading `_` (Jess's inner monologue) if the English has one.
- Use the typographic apostrophe `’` (warning only).
