"""Zip the release package (Thunderstore layout, also used for GitHub Releases).

    uv run tools/package.py            # -> dist/AppleCrumbleFR-<version>.zip

Run tools/build.py and the Release plugin build first. The version comes
from `Plugin.Version` in src/Plugin.cs. Ships only the plugin DLL, the
generated French CSVs and the files in package/: no game files.
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "package"
DLL = ROOT / "src/bin/Release/AppleCrumbleFR.dll"
FR = ROOT / "fr"
PLUGIN_DIR = "BepInEx/plugins/AppleCrumbleFR"

# The game has no Thunderstore community yet (checked 2026-12-28). Fix the
# dependency string once one exists and lists its BepInExPack.
DEPENDENCIES = ["BepInEx-BepInExPack-5.4.2100"]


def fail(msg: str) -> None:
    sys.exit(f"error: {msg}")


def version() -> str:
    src = (ROOT / "src/Plugin.cs").read_text(encoding="utf-8")
    m = re.search(r'Version\s*=\s*"(\d+\.\d+\.\d+)"', src)
    if not m:
        fail("no semver Version in src/Plugin.cs")
    return m.group(1)


def main() -> None:
    ver = version()
    if not DLL.is_file():
        fail(f"{DLL.relative_to(ROOT)} missing: build the plugin in Release")
    if not (FR / "ui.csv").is_file():
        fail("fr/ui.csv missing: run tools/build.py")
    if (PKG / "CHANGELOG.md").is_file() and f"## {ver}" not in (PKG / "CHANGELOG.md").read_text(encoding="utf-8"):
        print(f"warning: no '## {ver}' section in package/CHANGELOG.md")
    if not (PKG / "icon.png").is_file():
        print("warning: package/icon.png missing (Thunderstore needs a 256x256 PNG)")

    manifest = {
        "name": "AppleCrumbleFR",
        "version_number": ver,
        "website_url": "",
        "description": "Unofficial French translation (traduction française non officielle).",
        "dependencies": DEPENDENCIES,
    }
    out = ROOT / "dist" / f"AppleCrumbleFR-{ver}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for name in ("README.md", "CHANGELOG.md", "icon.png"):
            if (PKG / name).is_file():
                z.write(PKG / name, name)
        z.write(DLL, f"{PLUGIN_DIR}/{DLL.name}")
        files = sorted(p for p in FR.rglob("*") if p.is_file())
        for p in files:
            z.write(p, f"{PLUGIN_DIR}/fr/{p.relative_to(FR).as_posix()}")
    print(f"{out.relative_to(ROOT)}: plugin + {len(files)} data files")


if __name__ == "__main__":
    main()
