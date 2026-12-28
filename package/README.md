# Apple Crumble — traduction française

Unofficial fan translation of [Apple Crumble](https://store.steampowered.com/search/?term=Apple%20Crumble)
into French. Not affiliated with or endorsed by Happy Broccoli Games. All
credit for the game goes to them.

*Traduction française non officielle, réalisée par des fans.*

## Install

1. Install [BepInEx 5](https://github.com/BepInEx/BepInEx/releases)
   (5.4.23 or later) in the game folder:
   - **Windows:** `BepInEx_win_x64` zip, extract next to `Apple Crumble.exe`.
   - **Linux (native):** `BepInEx_linux_x64` zip. In `run_bepinex.sh`, set
     `executable_name="Apple Crumble"`, then set the Steam launch option to
     `./run_bepinex.sh %command%`.
   - **Linux (Proton) / Steam Deck:** the Windows zip, and the Steam
     launch option `WINEDLLOVERRIDES="winhttp=n,b" %command%`.
2. Copy the `BepInEx` folder from this archive into the game folder.
3. Start the game, then pick **Français** in Settings > Language.

The game stays in English until you pick French. Voices stay in English,
with French subtitles. Anything not translated yet shows in English.

## Uninstall

Delete `BepInEx/plugins/AppleCrumbleFR`.
