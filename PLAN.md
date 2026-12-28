# Apple Crumble — French localization plan

Goal: an unofficial French translation for Apple Crumble, released as a
BepInEx mod on Thunderstore. It must be redistributable (no game files
shipped), survive game updates, and let players switch language in the
settings menu.

## Findings

- **Engine:** Unity 6000.3.6f1 running on **Mono** (not IL2CPP). Game
  version 1.0.11 (`BundleVersion.txt`). The C# code in
  `Assembly-CSharp.dll` can be decompiled and patched with Harmony.
- **The game already has a localization system; only English ships.**
  - `LocalizationService.LoadAvailableLanguages()` reads
    `MainService.Instance.LanguageService.Languages` (`List<LanguageData>`).
  - `LanguageData` = `NameKey`, `Identifier`, `UI` (TextAsset, CSV),
    `DialogueFiles` (List<TextAsset>, CSV), `LocalizableSprites` (List<Sprite>).
  - `AvailableLanguages` starts as `["English"]`.
    `SettingsMenuLanguageButton` builds its list from it, so a new language
    shows up in the menu by itself.
  - English UI is `MainService.EnglishUI` (`Key = Value` format, 648
    lines). Other languages use CSV (`key,text` or `key,"text"` with `""`
    for an escaped quote). Lines starting with `//` are comments.
  - Dialogue lookup key: `{conversationId}_{CHA}_{NN}` (first 3 letters of
    the character ID, upper-cased; zero-padded index), unless the line sets
    `VoiceLineOverride`. A leading `act` is upper-cased to `ACT`. See
    `BaseDialogue.GetVOLine`.
  - Choice options: `{conversationId}_{sectionId}_option_{n}` (n starts at 1).
  - If a key is missing, the game falls back to English. Partial
    translations are safe.
  - Images: `LocalizableSprite` / `LocalizableImage` pick the sprite from
    `LanguageData.LocalizableSprites` whose name contains their `key`.
  - Inline tags to keep in translations: `%interact`, `<yellow>…</yellow>`,
    `<newLine>`, `<bulletPoint>`, plus TMP / Febucci TextAnimator tags.
- **Source text:**
  - 230 conversation TextAssets loaded with `Resources.LoadAll("Conversations")`
    (~100 KB, ~10 are `dialogue_test_*` / debug files), in a custom
    script format (`Mom >:( 300 = Don't touch that!`).
  - `EnglishUI` lives in `sharedassets2.assets`.
  - Also present: `DialogueService.OutputTextLineFile()`, a developer tool
    that dumps cutscene lines (never called).
- **Gaps:**
  - `LocalizationService.GetLocalFont` always returns the `Roman` font
    group, so there is no per-language font switch.
  - Some strings are hard-coded in C# (e.g. `"I have some evidence."`).
  - `SettingsService` reads `Application.systemLanguage` but always uses
    English.
  - **Fonts (checked offline by scanning `m_CharacterTable` in
    `resources.assets`):** all static SDF fonts (AbrilFatface, Forum,
    GochiHand, IndieFlower, LiberationSans, OpenSans, Raleway) cover
    Latin-1: every French accent, « » ’ ‘ “ ” … – — and U+00A0. Missing:
    `œ Œ Ÿ` and U+202F (narrow NBSP). **PixelifySans is ASCII only**, but
    it is used only by 5 `Text (TMP)` objects in `level10`. TMP default
    font is LiberationSans SDF; its "Fallback" asset is dynamic
    (LiberationSans TTF ships, 350 KB).
  - **No `LocalizableSprite` / `LocalizableImage` instance exists** in any
    scene or in `resources.assets`. The built-in sprite path is unused, so
    any text in images needs texture replacement.
  - `ReadTextFile` calls `line.Substring(0, 2)` on every non-empty line:
    a 1-character line in a CSV throws.
  - 420 `LocalizableTMPText` components: Dialogue 107, Title 83,
    Letter 18, Forum 9, AbrilFatFace 2, PixelifySans 1 (unique keys).
  - The shipped `LanguageService.Languages` list is **empty** (checked at
    runtime by the test plugin).
  - **The language row is hidden:** `Canvases/SettingsCanvas/SettingsMenu/
    GeneralMenu/LanguageButton` (in `level2`) is an inactive GameObject. It
    is still in the menu's `VerticalListMenu.buttons` list; navigation skips
    inactive buttons, so `SetActive(true)` is enough.
  - Settings are loaded (`SaveService.Setup`) right after
    `LoadAvailableLanguages` in `MainService.Start`, so a language added in
    a postfix there survives restarts (saved by `NameKey`).
  - Dialogue line index (`NN` in the key) is a per-conversation counter
    starting at **1**, counting every speech line in file order across
    sections (`DialogueService.ConvertFile`).
  - **PixelifySans text is a word-picker puzzle** (`PasswordButton`, 5 in
    `level10`): each button cycles its `LocalizableTMPText` (empty key in
    the scene) through a `wordKeys` list of UI keys. The answer is checked
    **by index** (`PasswordMenu.correctIndicies`), so the words can be
    translated safely. 25 ASCII-only UI keys. Another `PasswordButton`
    puzzle (regular font) uses 10 digit keys and 12 keys that aren't in
    `EnglishUI`.
  - **Static scene text** (`tools/scan_text.py`): of 714 TMP components,
    387 are localized; 278 with letters have no `LocalizableTMPText` (or
    have `ignoreLocalisation`), so they never go through localization:
    **131 unique texts**. By object path: the **credits** (~110, same
    prefab in `Scene_Services` = `level2` and `Scene_MainMenu` =
    `level4`), the key-rebinding menu (22), the cutscene box (6), a few
    in-world texts (money labels in `Intro_Hallway`, attic security panel,
    sheep password screen, dream forest prompts, Millie's monitor) and
    debug canvases (console, FPS, demo: skipped). Handwriting fonts
    (GochiHand / IndieFlower). Some may be placeholders overwritten by
    code at runtime.
  - The opening scenes (`Intro_Car/Outside/Hallway` = `level6`–`8`) have
    21 handwritten TMP texts, 19 already localized through UI keys.
  - **Extraction audit (2026-12-28)**, sources of on-screen text:
    `EnglishUI` (all of it), conversations, static TMP text, and keyboard
    key names. Nothing else: no asset bundles (StreamingAssets holds only
    FMOD banks and debug saves); ScriptableObjects store UI keys only
    (`nameKey`, `nameKey + ".Desc"`, `QuestionKey`); speaker names are UI
    keys (`DialogueCharacter.Id`); the 28 `KeybindText` components have
    no override strings. A key missing from both tables shows **blank**
    (`GetLocalisedText` returns null), not the key.
  - **Key names** come from Unity's input system at runtime
    (`KeybindDisplay.GetKeyDisplayString` in
    `AllTheBees.InputSystemPlus.dll`, not in `Assembly-CSharp`): English
    "Escape", "Left Arrow"… in `%interact` prompts, `KeybindText` labels
    and the rebind menu. Space and mouse buttons are icons; letters
    follow the keyboard layout. Default named keys (in
    `globalgamemanagers.assets`): tab, escape, shift, ctrl, arrows.
  - 9 `LocalizableTMPText` keys set in scenes are missing from
    `EnglishUI` (also broken in English, so not ours to fix).
  - **Hard-coded strings** (`tools/scan_code.py`): nothing in English
    reaches the screen on PC. Only formatting: `%` suffixes (French wants
    `42 %` with U+00A0), `(x/y)` counters, `"???"` name labels. The
    dialogue option exclamation icon compares the *English* `OptionText`
    (`DialogueOptionButton.Setup`), so it still works with French
    options. Literal UI keys are all in `EnglishUI`, except 2 prefixes
    completed at runtime (MSAA, texture quality).

## Approach

A **BepInEx 5** plugin (HarmonyX) adds a `Français` `LanguageData` at
runtime, built from files shipped with the mod. No game assets are
modified or redistributed.

Thunderstore package layout:

```
manifest.json
icon.png              # 256x256
README.md
CHANGELOG.md
BepInEx/plugins/AppleCrumbleFR/
  AppleCrumbleFR.dll
  lang/language.txt   # id= and name=, from language.toml
  lang/ui.csv
  lang/dialogue/*.csv
  lang/static.csv
  lang/textures/*.png # planned, see step 3
```

## Steps

### 0. Feasibility check (half a day)

- [x] Install BepInEx 5.4.23.x (Linux native: `run_bepinex.sh` as the Steam
      launch option). Confirm the chainloader starts under Unity 6.
      Fallback: BepInEx 6 (Unity Mono build).
      Done: BepInEx 5.4.23.6 linux_x64, `executable_name="Apple Crumble"`
      in `run_bepinex.sh`. Log shows "Detected Unity version:
      v6000.3.6f1" and "Chainloader startup complete".
- [x] Check whether Apple Crumble has a Thunderstore community. If not,
      ask Thunderstore to add one, and publish on GitHub/Nexus meanwhile.
      Checked 2026-12-28: **no community** (none of the 409 in the
      Thunderstore API matches). Next: request one (Thunderstore Discord),
      ship on GitHub Releases first.
- [x] Test plugin (`src/`, build with `mise exec dotnet@8.0.428 --
      dotnet build -c Release -p:Deploy=true` in `src/`):
  - [x] add a dummy `Français` language;
  - [x] check that it shows in the settings menu (needed re-enabling the
        hidden language row, see Findings);
  - [x] UI keys `Settings.Settings`, `Settings.Language` translated;
  - [x] dialogue: intro lines `ACT0_cutscene_intro_01_GRA_01/_02`,
        `_JES_03` show in French (key format and 1-based index confirmed);
  - [x] `LogMissingKeys` config works (logs each missing key once);
  - ~~render French glyphs in every `FontType`~~ done offline, see
    Findings. `level10` PixelifySans text: puzzle words, see Findings.
  - [ ] Check in game that U+00A0 doesn't break layout.
- [x] Commit the BepInEx install to git so it can be rolled back (a
      local git repo in the game folder; see README, Development setup).

### 1. Extraction and tooling (offline, not shipped)

All in `tools/`, run with `uv run` (see README).

- [x] Script (UnityPy) that reads `EnglishUI` and all conversations from
      the player's own install: `tools/extract.py`. Conversations come
      from the `ResourceManager` container (`conversations/actN/…`).
      Output in `en/` (git-ignored).
- [x] Port the conversation parser (`DialogueService.ConvertFile`):
      `tools/acdialogue.py`. Line keys checked in game.
- [x] Export gettext `.pot` files: `en/pot/ui.pot` and
      `en/pot/dialogue/act0…4.pot`, msgctxt = key, speaker / emotion /
      section as comments. Results for 1.0.11: 431 UI strings, 213
      conversations, 1224 lines, 51 options, 7 shared keys (voice
      overrides, same text). Skipped: the 12 files at the root of
      `conversations/` (tests, camera, trailers). `export_actN` are
      MonoBehaviours, not loaded by the game. `$SHOW_OPTIONS` lines are
      directives, not shown, so excluded.
- [x] `tools/update_po.py`: create/merge `po/` from the templates
      (changed English → fuzzy with previous msgid, removed → obsolete).
- [x] Build step `.po` → game CSV: `tools/build.py`. Quotes every field,
      escapes `"`, skips untranslated/fuzzy. Lint errors: `œ Œ Ÿ`,
      U+202F, line breaks, < 2 chars, tag mismatch, `_` mismatch.
      Warnings: plain space before `: ; ! ? »`, straight `'`. `lang/` is
      generated (git-ignored).
- [x] Key diff tool: `tools/diff_keys.py old.tsv new.tsv` on
      `en/keys.tsv`. Detects index shifts as "moved".
- [ ] Later: make `update_po.py` apply "moved" keys automatically.
- [x] `extract.py` tags puzzle words with extracted comments
      (`Puzzle word`, `ASCII only`); `build.py` rejects non-ASCII text in
      `ASCII only` entries.
- [x] Scan tools, all printing counts or masked text only (details in
      git-ignored `en/`): `scan_text.py` (TMP components, fonts, keys,
      static text), `scan_fonts.py` (glyph coverage), `scan_code.py`
      (literals in decompiled code). Shared readers in `acunity.py`.
- The repo commits `po/` with English msgids (usual for fan
  translations, decided 2026-12-28). Raw English sources (`en/`) stay
  local. The Thunderstore package only ships the generated French CSVs.

### 2. Plugin

- [x] Postfix `LocalizationService.LoadAvailableLanguages` (done in the
      test plugin): builds `LanguageData { NameKey = "Français",
      Identifier = "fr" }` from `lang/ui.csv` and `lang/dialogue/*.csv` as
      runtime `TextAsset`s, adds it to `AvailableLanguages`,
      `_languageData` and `LanguageService.Languages`, and re-enables the
      language row.
- ~~Load sprites for `LocalizableSprite` / `LocalizableImage`~~: no
  instance exists in the game, see step 3 for images.
- [x] `Français` menu label: the plugin adds the key to the English and
      current UI tables; `build.py` writes it into `ui.csv`.
- [x] Fonts: only PixelifySans needs work. **Decided: no font work.**
      Its 25 puzzle words are translated in plain ASCII, enforced by the
      `build.py` lint (see Findings).
- [x] Hard-coded English strings: none on PC (see Findings).
- [ ] Optional: `%` typography (`42 %` with U+00A0) in the 5 percentage
      labels, by postfixing their setters. Low priority.
- **Decided: key names stay English** (see Findings), low value. If
  wanted later: postfix `KeybindDisplay.GetKeyDisplayString`, map the
  binding's control path to a French name.
- [ ] **Static scene text** (see Findings). **Decided: translate.**
  - [x] Extraction: `extract.py` writes `en/pot/static.pot` (125 texts
        after skipping debug canvases), msgctxt = `static.` + first 10 hex
        of SHA-1 of the exact English text; comments give scene + object
        path, font, credits / ASCII-only / duplicate notes. `build.py`
        writes `lang/static.csv` (line breaks allowed, escaped as `\n`).
        A changed English text gets a new key (old one goes obsolete, not
        fuzzy).
  - [x] Plugin (`src/StaticText.cs`): postfixes on TMP `OnEnable`
        (UGUI and world), the `text` setter, `SetText(string[, bool])` and
        `LoadLanguage`. Skips components with a non-ignored
        `LocalizableTMPText` (same rule as `scan_text.py`) and input
        fields. Keeps the English per component (weak table) to restore it
        when switching back; forgets it once code writes another text.
        Config `LogStaticText` logs key + object path (never the text) for
        swapped / untranslated / overwritten-by-code.
  - [x] Test in game with a few translated entries (2026-12-28, 15
        entries: credits titles + rebind "Settings"): credits show in
        French, 55 swaps, all features patched. Switching back to
        English restores all 55.
  - [ ] Check in game which ones code overwrites anyway (rebind menu,
        cutscene box look like placeholders): `LogStaticText` reports
        them as "overwritten". So far: `static.c7f73bb54d` is a
        placeholder on the 11 rebind buttons and the sensitivity row (code
        sets the action name). Cutscene box not checked yet.
- [x] **Survive game updates** (2026-12-28): each patch group is a
      `Feature` (`src/Feature.cs`) applied on its own; a failing patch or
      hook exception disables that feature only, never throws into game
      code. `update_po.py` carries changed static texts over as fuzzy by
      object path, and keeps `previous_msgid` across merges (polib
      dropped it).
- [x] **Language-agnostic** (2026-12-28), so the mod can be forked for
      other languages: all language specifics in `language.toml` (read by
      the tools; the csproj generates `ModInfo` GUID / title / DLL name;
      the plugin reads `lang/language.txt` at runtime). Data folder
      renamed `fr/` → `lang/`. Still French-specific: `FORBIDDEN` in
      `build.py` (font gaps), `package/` texts, README translation rules.
- **Decided: don't default to French.** The game stays in English until
  the player picks French in the settings, even on a French system.
- [x] Config: `LogMissingKeys` (prints keys not found in `fr`) to track
      coverage.

### 3. Translation

- [x] First full pass (2026-12-28): all dialogue (acts 0–4), static text and
      UI translated; `build.py` lint clean. Not translated on purpose: the
      25 `MillieLock.*` single letters (identical in French, and 1-character
      lines fail the lint). Needs an in-game proofreading pass (see QA),
      especially the notification fragments joined to item names
      (`Menu.Notify.*`, `Notify.Polaroid.Received`).
- [x] Style guide (`STYLE.md`): tu/vous per character pair, Jess's inner-monologue
      style (lines starting with `_`), names unchanged, typography
      (U+00A0 non-breaking space before `: ; ! ?` and inside « », never
      U+202F; ’ apostrophe; write `oe`/`OE` instead of `œ`/`Œ`, which
      the fonts lack).
- [x] Build step lint: reject `œ Œ Ÿ`, U+202F and 1-character lines
      (done in `tools/build.py`, step 1).
- [ ] Check length in fixed-width UI (buttons, settings rows, journal).
- [x] **Images with text: inventory done** (2026-12-28).
      `tools/extract_images.py` dumps all 744 `Texture2D` (717 written,
      the rest tiny / non-color / half-float data) to `en/textures/`;
      `tools/scan_images.py` OCRs them (RapidOCR) → 69 flagged; then a
      visual pass over all 717. Result in `images/review.tsv` (names and
      kinds only): **14 A** (story text: documents, phone screens,
      handwritten notes and labels, inscription, recipe, some item
      icons), **31 B** (signs, posters, book covers, packaging, plaques,
      buntings), 22 C (brands, names, logos, too small: keep). One A/B
      name appears in two scenes with the same image, so keying by
      texture name works.
- [ ] Images: **decided: A only** (14 textures; B and C stay English).
      Per image: redraw a French PNG from the original (`lang/textures/<name>.png`,
      same size), and a plugin patch that swaps textures by name on scene
      load (`Texture2D.LoadImage` into the existing texture, or replace
      material / sprite references). Hard cases: buntings (one letter per
      flag), long documents, item icons (also check where icons are
      shown, they may be `Sprite`s cut from an atlas).
- [ ] Voice acting stays English, with French subtitles.

### 4. QA

- [ ] Play through using the debug saves in `StreamingAssets/Saves`
      (act0 … act4 checkpoints).
- [ ] Every menu, the journal, achievements, credits, every dialogue
      option (including the `ExtraOptions*` conversations).
- [ ] `%interact` prompts on keyboard and gamepad.
- [ ] Switch language mid-game, then save and reload.
- [ ] Turn on `LogMissingKeys` and fix every hit.

### 5. Release

- [ ] GitHub repo: plugin source, `.po` files, build scripts. No game
      files.
- [ ] GitHub Actions: build DLL → generate CSVs → zip Thunderstore package.
      Blocker: the plugin references game DLLs that can't be committed.
      Options: stub/publicized reference assemblies, or build locally and
      only upload in CI.
- [x] Package: `tools/package.py` → `dist/AppleCrumbleFR-<version>.zip`
      (version from `Plugin.Version`, generated `manifest.json`, files from
      `package/`). Left: `icon.png` (256x256), `website_url` (once the repo
      is public), the BepInExPack dependency string (placeholder until a
      community exists).
- [x] Player README (`package/README.md`):
  install for native Linux, Proton and Windows, credit to Happy Broccoli
  Games, "unofficial fan translation" disclaimer.
- [ ] Contact the developer. The language system is already in the game,
      so they might ship the translation officially.

## Risks

| Risk | Mitigation |
| --- | --- |
| ~~Fonts lack French characters~~ | Checked: fine except œ (use oe) and PixelifySans (ASCII-only translation) |
| BepInEx 5 incompatible with Unity 6 | BepInEx 6 Mono build |
| Game update shifts dialogue keys | Key diff tool, `LogMissingKeys`, English fallback |
| No Thunderstore community for the game | Request one, or publish on GitHub/Nexus |
| Text in textures (no `Localizable*` image components exist) | Texture replacement patch keyed by texture name |

## Local artifacts (temporary, outside the repo)

Recreate the decompiled source with the command in README, Scan tools.


- `/tmp/ac-src` — decompiled `Assembly-CSharp` (ilspycmd)
- `/tmp/ac-dump/TextAsset` — dumped `EnglishUI` and conversation files
- `/tmp/ac-tools` — .NET ilspycmd, UnityPy venv
- `/tmp/ac-scripts` — one-off UnityPy debug scripts (the useful ones are
  now `tools/scan_*.py`)

## Working rule

No spoilers: tools and notes never print game text. Details go to the
git-ignored `en/` folder; summaries show counts, key shapes and code
locations only.
