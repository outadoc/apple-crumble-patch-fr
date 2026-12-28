# Fantrad française pour Apple Crumble

Traduction française non officielle d’Apple Crumble sous forme de plugin BepInEx 5
qui utilise le système de localisation intégré au jeu. Ce projet n’est pas affilié à 
Happy Broccoli Games.

- Traduit : menus, journal, objets, tous les dialogues et choix, crédits. 
- Non-traduit : les voix, et le texte dans les images.

## Installation

1. Installez [BepInEx 5](https://github.com/BepInEx/BepInEx/releases)
   (5.4.23 ou plus récent, **pas** BepInEx 6) dans le dossier du jeu
   (Steam : clic droit sur le jeu > Gérer > Parcourir les fichiers locaux) :
   - **Windows :** extrayez `BepInEx_win_x64_*.zip` à côté de
     `Apple Crumble.exe`.
   - **Linux (natif) :** extrayez `BepInEx_linux_x64_*.zip`. Dans
     `run_bepinex.sh`, mettez `executable_name="Apple Crumble"`, puis
     réglez les options de lancement Steam sur `./run_bepinex.sh %command%`.
   - **Linux (Proton) / Steam Deck :** extrayez le zip Windows, et réglez
     les options de lancement Steam sur
     `WINEDLLOVERRIDES="winhttp=n,b" %command%`.
2. Lancez le jeu une fois puis quittez-le, pour que BepInEx crée ses
   dossiers.
3. Copiez le dossier `BepInEx` de cette archive dans le dossier du jeu,
   en le fusionnant avec celui qui existe déjà. Vous devez obtenir
   `BepInEx/plugins/AppleCrumbleFR/AppleCrumbleFR.dll`.
4. Lancez le jeu et choisissez **Français** dans Paramètres > Langue.

Pour mettre à jour, supprimez `BepInEx/plugins/AppleCrumbleFR` et copiez
la nouvelle version (dernières versions : [Releases](https://github.com/outadoc/apple-crumble-patch-fr/releases)). Pour désinstaller, supprimez ce dossier.

## Utilisation de l’IA

Cette traduction, ainsi que le plugin et les outils, ont été réalisés avec
l’aide d’un modèle d’IA. Le texte français a été rédigé par l’IA, puis
relu et corrigé à la main, et vérifié en jeu.

## Contribuer

Voir [CONTRIBUTING.md](https://github.com/outadoc/apple-crumble-patch-fr/blob/HEAD/CONTRIBUTING.md) pour l’organisation du projet, le
processus et les règles de traduction, et la publication d’une nouvelle
version. Le guide de style est dans [STYLE.md](https://github.com/outadoc/apple-crumble-patch-fr/blob/HEAD/STYLE.md).
