"""Shared UnityPy helpers for the Apple Crumble scan tools.

The build has no type trees for game MonoBehaviours, so most readers here
parse raw object data using field orders taken from the decompiled source.
"""

from __future__ import annotations

import struct
from pathlib import Path

import UnityPy

UNITY_VERSION = "6000.3.6f1"
# FontType enum (FontType.cs), index = serialized value.
FONT_TYPES = ["Title", "Dialogue", "UIRegular", "Letter", "AbrilFatFace", "Forum", "PixelifySans"]
# FontType values whose font has ASCII glyphs only.
ASCII_ONLY_FONT_TYPES = {FONT_TYPES.index("PixelifySans")}


def data_dir(game: Path) -> Path:
    return game / "Apple Crumble_Data"


def managers(data: Path) -> list[str]:
    """Files holding the MonoScripts, needed to resolve MonoBehaviour class names."""
    return [str(data / "globalgamemanagers"), str(data / "globalgamemanagers.assets")]


def levels(data: Path) -> list[Path]:
    return sorted((p for p in data.glob("level*") if p.name[5:].isdigit()), key=lambda p: int(p.name[5:]))


def content_files(data: Path) -> list[Path]:
    """Scenes and asset files that can hold game objects."""
    assets = sorted(p for p in data.glob("*.assets") if not p.name.startswith("globalgamemanagers"))
    return levels(data) + assets


def load(*paths: Path | str) -> UnityPy.Environment:
    return UnityPy.load(*map(str, paths))


def scene_names(data: Path) -> dict[str, str]:
    """levelN file name -> scene name (e.g. 'level2' -> 'Scene_Services'), from BuildSettings."""
    env = load(data / "globalgamemanagers")
    for obj in env.objects:
        if obj.type.name == "BuildSettings":
            scenes = obj.read_typetree().get("scenes", [])
            return {f"level{i}": Path(s).stem for i, s in enumerate(scenes)}
    return {}


def hierarchy_paths(env: UnityPy.Environment, file_name: str) -> dict[int, str]:
    """GameObject path id -> 'Root/Child/Object' for every GameObject in `file_name`.

    Read before attaching a typetree generator (built-in classes only).
    """
    names, parent_tr, tr_go = {}, {}, {}
    for obj in env.objects:
        if obj.assets_file.name != file_name:
            continue
        if obj.type.name == "GameObject":
            names[obj.path_id] = obj.read().m_Name
        elif obj.type.name in ("Transform", "RectTransform"):
            t = obj.read()
            go = t.m_GameObject.path_id
            tr_go[obj.path_id] = go
            parent_tr[go] = t.m_Father.path_id
    paths = {}
    for go in names:
        parts, cur, seen = [], go, set()
        while cur in names and cur not in seen:
            seen.add(cur)
            parts.append(names[cur])
            cur = tr_go.get(parent_tr.get(cur, 0))
        paths[go] = "/".join(reversed(parts))
    return paths


def class_name(obj) -> str | None:
    """Script class of a MonoBehaviour, or None if it can't be resolved.

    Must be called before setting env.typetree_generator: with a generator
    attached, m_Script lookups fail.
    """
    try:
        return obj.read(check_read=False).m_Script.read().m_ClassName
    except Exception:
        return None


def skip_string(raw: bytes, off: int) -> int:
    """Offset after a serialized (length-prefixed, 4-aligned) string at `off`."""
    n = struct.unpack_from("<i", raw, off)[0]
    return (off + 4 + n + 3) & ~3


def read_string(raw: bytes, off: int) -> str:
    n = struct.unpack_from("<i", raw, off)[0]
    return raw[off + 4:off + 4 + n].decode("utf-8")


# MonoBehaviour base: m_GameObject PPtr (12), m_Enabled (1, aligned to 4), m_Script PPtr (12), then m_Name.
MB_NAME_OFFSET = 12 + 4 + 12


def game_object_id(raw: bytes) -> int:
    return struct.unpack_from("<iq", raw, 0)[1]


def read_localizable_tmp_text(raw: bytes) -> tuple[int, str, bool]:
    """LocalizableTMPText fields: (fontType, _key, ignoreLocalisation)."""
    off = skip_string(raw, MB_NAME_OFFSET)
    font_type = struct.unpack_from("<i", raw, off)[0]
    off += 4
    key = read_string(raw, off)
    ignore = bool(raw[skip_string(raw, off)])
    return font_type, key, ignore


def pptr_target(obj, pptr: dict) -> tuple[str, int]:
    """(asset file name, path id) a typetree PPtr dict points to, seen from `obj`."""
    fid = pptr["m_FileID"]
    name = obj.assets_file.name if fid == 0 else obj.assets_file.externals[fid - 1].path.split("/")[-1]
    return name, pptr["m_PathID"]


def typetree_generator(data: Path):
    """Generator for type trees of non-game assemblies (TextMeshPro).

    It mis-reads some game classes (e.g. BaseButton.Actions from AllTheBees),
    so only use it for Unity/TMP components.
    """
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

    gen = TypeTreeGenerator(UNITY_VERSION)
    gen.load_local_dll_folder(str(data / "Managed"))
    return gen
