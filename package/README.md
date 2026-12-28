# Apple Crumble — traduction française

Unofficial fan translation of [Apple Crumble](https://store.steampowered.com/search/?term=Apple%20Crumble)
into French. Not affiliated with or endorsed by Happy Broccoli Games. All
credit for the game goes to them.

*Traduction française non officielle, réalisée par des fans.*

## Install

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
3. Copy the `BepInEx` folder from this archive into the game folder,
   merging with the existing one. You should end up with
   `BepInEx/plugins/AppleCrumbleFR/AppleCrumbleFR.dll`.
4. Start the game and pick **Français** in Settings > Language.

The game stays in English until you pick French. Voices stay in English,
with French subtitles. Text drawn inside images (signs, documents, notes)
and key names ("Escape", "Left Arrow"…) also stay in English.

To update, delete `BepInEx/plugins/AppleCrumbleFR` and copy the new
version.

## Uninstall

Delete `BepInEx/plugins/AppleCrumbleFR`.
