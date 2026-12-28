# /// script
# requires-python = ">=3.11"
# ///
"""Find string literals in decompiled game code that may reach the screen.

    ilspycmd -p -o /tmp/ac-src "<game>/Apple Crumble_Data/Managed/Assembly-CSharp.dll"
    uv run tools/scan_code.py /tmp/ac-src

Writes en/code_strings.tsv (file, line, method, kind, code) and prints the
hits with every string literal masked to its shape (letters -> a,
digits -> 9), so the summary shows structure, not game text.

Kinds:
  text      literal assigned to .text / passed to SetText
  key       literal UI key (GetLocalisedText / .Key =): checked against EnglishUI
  compare   literal with a space compared with ==, e.g. against English option text
  sentence  any other literal with 2+ words (logs, attributes, editor code excluded)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acdialogue  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LITERAL = r'\$?@?"(?:[^"\\]|\\.)*"'
PATTERNS = [
    ("text", re.compile(r"(\.text\s*\+?=|SetText\()[^;]*" + LITERAL)),
    ("key", re.compile(r'(GetLocalisedText\(|\.Key\s*=\s*)"((?:[^"\\]|\\.)*)"')),
    ("compare", re.compile(r'[!=]=\s*"[^"]* [^"]*"|"[^"]* [^"]*"\s*[!=]=')),
    ("sentence", re.compile(r'"(?=[^"]*[A-Za-z]{2,} [A-Za-z])[^"]{4,}"')),
]
IGNORE = re.compile(
    r"Debug(Service)?\.Log|Log(Error|Warning)|throw |Exception\(|\[(Tooltip|Header|ContextMenu|MenuItem|TextArea)"
    r"|AddComponentMenu|CreateAssetMenu|EditorGUI|GUILayout|Gizmos|PlaySound|GameObject\.Find|SetFloat|SetInt"
    r"|Shader\.|Animator|SetTrigger|SetBool|CheckBool|SetActionMap"
)
METHOD = re.compile(r"^\s*(public|private|protected|internal)[^;=]*\(")


def mask(code: str) -> str:
    def shape(m: re.Match) -> str:
        return re.sub(r"[0-9]", "9", re.sub(r"[A-Za-z]", "a", m.group(0)))
    return re.sub(r'"(?:[^"\\]|\\.)*"', shape, code)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path, help="decompiled Assembly-CSharp (ilspycmd -p output)")
    ap.add_argument("--out", type=Path, default=ROOT / "en" / "code_strings.tsv")
    args = ap.parse_args()

    ui_src = ROOT / "en" / "raw" / "EnglishUI.txt"
    ui = {k for k, _ in acdialogue.parse_ui(ui_src.read_text(encoding="utf-8"))} if ui_src.exists() else None

    hits = []
    for path in sorted(args.src.rglob("*.cs")):
        if any(p.startswith("Microsoft") for p in path.parts) or path.name.startswith("AssemblyInfo"):
            continue
        method = ""
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if METHOD.match(line):
                method = line.strip()
            if IGNORE.search(line):
                continue
            for kind, pat in PATTERNS:
                m = pat.search(line)
                if not m:
                    continue
                if kind == "text" and not re.search(r'"(?:[^"\\]|\\.)+"', line):
                    break  # only empty literals: clearing a text box
                if kind == "key":
                    key = m.group(2)
                    if ui is None or not key or key in ui:
                        break
                    kind = "key-prefix" if key.endswith(".") else "key-missing"
                hits.append((str(path.relative_to(args.src)), n, method, kind, line.strip()))
                break

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        f.write("file\tline\tmethod\tkind\tcode\n")
        for h in hits:
            f.write("\t".join(str(x).replace("\t", " ") for x in h) + "\n")

    for file, n, method, kind, code in hits:
        print(f"{kind:12} {file}:{n}  {mask(code)}")
    print(f"{len(hits)} hit(s) -> {args.out}")


if __name__ == "__main__":
    main()
