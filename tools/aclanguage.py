"""Settings of this translation, from language.toml at the repo root."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_conf = tomllib.loads((ROOT / "language.toml").read_text(encoding="utf-8"))

ID: str = _conf["language"]["id"]
NAME: str = _conf["language"]["name"]
ENGLISH_NAME: str = _conf["language"]["english_name"]
PLURAL_FORMS: str = _conf["language"]["plural_forms"]
CHARACTERS: str = _conf["language"].get("characters", "")

MOD_NAME: str = _conf["mod"]["name"]
MOD_DESCRIPTION: str = _conf["mod"]["description"]

LINT_NBSP_BEFORE: str = _conf["lint"].get("nbsp_before", "")
LINT_NBSP_AFTER: str = _conf["lint"].get("nbsp_after", "")
LINT_CURLY_APOSTROPHE: bool = _conf["lint"].get("curly_apostrophe", False)

# tools/build.py output, copied next to the plugin DLL (see src/*.csproj).
DATA_DIR = ROOT / "lang"
# Written by tools/build.py into DATA_DIR, read by the plugin at startup.
INFO_FILE = "language.txt"
