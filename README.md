# Apple Crumble — traduction française (unofficial)

Unofficial fan translation of Apple Crumble into French, as a BepInEx 5
plugin that uses the game's own (unused) localization system. Not
affiliated with or endorsed by Happy Broccoli Games.

Everything is translated: menus, journal, items, all dialogue and choices,
credits. Voices stay in English with French subtitles; text inside images
and key names stay in English.

## Install (players)

1. Install [BepInEx 5](https://github.com/BepInEx/BepInEx/releases)
   (5.4.23 or later, **not** BepInEx 6) in the game folder (Steam: right-click
   the game > Manage > Browse local files):
   - **Windows:** extract `BepInEx_win_x64_*.zip` next to `Apple Crumble.exe`.
   - **Linux (native):** extract `BepInEx_linux_x64_*.zip`. In
     `run_bepinex.sh`, set `executable_name="Apple Crumble"`, then set the
     Steam launch option to `./run_bepinex.sh %command%`.
   - **Linux (Proton) / Steam Deck:** extract the Windows zip, and set the
     Steam launch option to `WINEDLLOVERRIDES="winhttp=n,b" %command%`.
2. Start the game once and quit, so BepInEx creates its folders.
3. Download `AppleCrumbleFR-<version>.zip` from the
   [Releases](../../releases) page. Copy its `BepInEx` folder into the game
   folder, merging with the existing one. You should end up with
   `BepInEx/plugins/AppleCrumbleFR/AppleCrumbleFR.dll`.
4. Start the game and pick **Français** in Settings > Language.

To update, delete `BepInEx/plugins/AppleCrumbleFR` and repeat step 3. To
uninstall, delete that folder.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the project layout, the
translation workflow and rules, and how to make a release. The French
style guide is [STYLE.md](STYLE.md).
