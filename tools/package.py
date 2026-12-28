"""Zip the release package (Thunderstore layout, also used for GitHub Releases).

    uv run tools/package.py            # -> dist/<mod name>-<version>.zip

Run tools/build.py and the Release plugin build first. The version comes
from `Plugin.Version` in src/Plugin.cs. Ships only the plugin DLL, the
generated CSVs (lang/) and the files in package/: no game files. Names
and description come from language.toml.
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

import aclanguage as lang

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "package"
DLL = ROOT / f"src/bin/Release/{lang.MOD_NAME}.dll"
DATA = lang.DATA_DIR
PLUGIN_DIR = f"BepInEx/plugins/{lang.MOD_NAME}"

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
    if not (DATA / lang.INFO_FILE).is_file():
        fail(f"lang/{lang.INFO_FILE} missing: run tools/build.py")
    if (PKG / "CHANGELOG.md").is_file() and f"## {ver}" not in (PKG / "CHANGELOG.md").read_text(encoding="utf-8"):
        print(f"warning: no '## {ver}' section in package/CHANGELOG.md")
    if not (PKG / "icon.png").is_file():
        print("warning: package/icon.png missing (Thunderstore needs a 256x256 PNG)")

    manifest = {
        "name": lang.MOD_NAME,
        "version_number": ver,
        "website_url": "https://github.com/outadoc/apple-crumble-patch-fr",
        "description": lang.MOD_DESCRIPTION,
        "dependencies": DEPENDENCIES,
    }
    out = ROOT / "dist" / f"{lang.MOD_NAME}-{ver}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for name in ("README.md", "CHANGELOG.md", "icon.png"):
            if (PKG / name).is_file():
                z.write(PKG / name, name)
        z.write(DLL, f"{PLUGIN_DIR}/{DLL.name}")
        files = sorted(p for p in DATA.rglob("*") if p.is_file())
        for p in files:
            z.write(p, f"{PLUGIN_DIR}/lang/{p.relative_to(DATA).as_posix()}")
    print(f"{out.relative_to(ROOT)}: plugin + {len(files)} data files")


if __name__ == "__main__":
    main()
