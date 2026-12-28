"""Port of Apple Crumble's conversation parser (DialogueService.ConvertFile)
and of the localization key rules (BaseDialogue.GetVOLine,
LocalizationService.GetLocalisedDialogue / GetLocalisedOption).

Only what matters for localization is kept: which strings are shown and
which key the game looks them up with.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

EMOTIONS = {
    ":D": "Happy",
    ":(": "Sad",
    ">:)": "Angry",
    ">:(": "Angry",
    ":O": "Surprised",
    ":)": "Normal",
}

# Same split as the game: Regex.Split(text, "\n|\r|\r\n")
_LINE_SPLIT = re.compile(r"\n|\r|\r\n")


@dataclass
class Entry:
    key: str
    text: str
    kind: str  # "line" or "option"
    conversation: str
    section: str
    source_line: int  # 1-based line in the conversation file
    speaker: str = ""
    emotion: str = ""
    command: str = ""  # [command] preceding the line, if any
    voice_override: bool = False


@dataclass
class Conversation:
    id: str
    type: str = "Normal"
    entries: list[Entry] = field(default_factory=list)


def line_key(conversation_id: str, character_id: str, index: int, override: str) -> str:
    """BaseDialogue.GetVOLine, then the 'act' -> 'ACT' fix-up of GetLocalisedDialogue."""
    if override != "":
        key = override
    else:
        cha = character_id[: min(3, len(character_id))].upper()
        num = str(index) if index > 9 else "0" + str(index)
        key = f"{conversation_id}_{cha}_{num}"
    if key.startswith("act"):
        key = "ACT" + key[3:]
    return key


def option_key(conversation_id: str, section_id: str, option_index: int) -> str:
    """LocalizationService.GetLocalisedOption. option_index is 0-based (Index + 1 in game)."""
    return f"{conversation_id}_{section_id}_option_{option_index + 1}"


def parse(conversation_id: str, data: str) -> Conversation:
    conv = Conversation(conversation_id)
    in_section = False
    section = None
    command = ""
    line_index = 0  # num  (speech line counter, whole file)
    option_index = -1  # num2 (end-check counter, reset by { } and speech lines)

    for lineno, raw in enumerate(_LINE_SPLIT.split(data), start=1):
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        if text.startswith(("start-section", "ONE-SHOT", "TWO-SHOT", "THREE-SHOT", "NO-SHOT")):
            continue
        # EXTRA-OPTIONS does not `continue` in the game; it falls through.
        if text.startswith("CUTSCENE"):
            conv.type = "Cutscene"
            continue
        if text.startswith("SPEECH"):
            conv.type = "SpeechBubble"
            continue
        if text.startswith("MONOLOGUE"):
            conv.type = "Monologue"
            continue

        if not in_section:
            if text.startswith("section"):
                in_section = True
                section = text.split(" ")[1]
            continue

        if text.startswith("{"):
            option_index = -1
            continue
        if text.startswith("}"):
            in_section = False
            option_index = -1
            section = None
            continue
        if text.startswith("["):
            command = text.strip("[]")
            continue
        if text.startswith("end-check"):
            option_index += 1
            parts = text.split(" = ")
            if len(parts) > 1 and parts[1] != "":
                conv.entries.append(Entry(
                    key=option_key(conversation_id, section, option_index),
                    text=parts[1],
                    kind="option",
                    conversation=conversation_id,
                    section=section,
                    source_line=lineno,
                ))
            continue

        # Speech line: "Character [emotion[!] [n]] = text [= override]"
        option_index = -1
        parts = text.split(" = ")
        head = parts[0].split(" ")
        character_id = head[0]
        line_index += 1
        emotion = "Normal"
        if len(head) > 1:
            emotion = EMOTIONS.get(head[1].rstrip("!"), "Normal")
        if len(parts) < 2:
            raise ValueError(f"{conversation_id}:{lineno}: speech line without ' = ': {text!r}")
        override = parts[2] if len(parts) > 2 else ""
        conv.entries.append(Entry(
            key=line_key(conversation_id, character_id, line_index, override),
            text=parts[1],
            kind="line",
            conversation=conversation_id,
            section=section,
            source_line=lineno,
            speaker=character_id,
            emotion=emotion,
            command=command,
            voice_override=override != "",
        ))
        command = ""
    return conv


def parse_ui(data: str) -> list[tuple[str, str]]:
    """LocalizationService.ReadTextFile(csv: false) for EnglishUI ('Key = Value')."""
    out: dict[str, str] = {}
    for raw in _LINE_SPLIT.split(data):
        if raw == "" or raw == "," or raw[:2] == "//":
            continue
        parts = [p for p in raw.split(" = ", 1) if p != ""]
        if len(parts) > 1 and parts[0] not in out:
            value = parts[1]
            if value[0] == '"':
                value = value[1:-1].replace('""', '"')
            out[parts[0]] = value
    return list(out.items())
