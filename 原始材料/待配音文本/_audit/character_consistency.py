from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
RULES = ROOT / "角色与breeze音色对照.md"

ROLE_BY_BASE = {
    "claude": "Claude",
    "deepseek": "DeepSeek",
    "doubao": "Doubao",
    "gemini": "Gemini",
    "glm": "GLM",
    "gpt": "GPT",
    "grok": "Grok",
    "kimi": "Kimi",
    "minimax": "MiniMax",
    "qwen": "Qwen",
}
ALIASES = {"豆包": "Doubao"}


def load_voice_map():
    result = {}
    for line in RULES.read_text(encoding="utf-8-sig").splitlines():
        match = re.match(r"\|\s*(DeepSeek|Doubao|Kimi|GPT|Grok|Gemini|GLM|Qwen|MiniMax|Claude)\s*\|\s*`([^`]+)`\s*\|", line)
        if match:
            result[match.group(1)] = match.group(2)
    assert len(result) == 10, result
    return result


def folder_role(folder):
    base = folder.removeprefix("egg-").split("-", 1)[0]
    return ROLE_BY_BASE.get(base, f"未知:{base}")


def main():
    voice_map = load_voice_map()
    paths = sorted(path for path in ROOT.glob("*/lines.json") if path.parent.name not in {"_work", "_audit"})
    results = []
    all_ids = {}
    duplicate_ids = []
    for path in paths:
        folder = path.parent.name
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        character_raw = data.get("character")
        character = ALIASES.get(character_raw, character_raw)
        expected_role = folder_role(folder)
        entries = data.get("entries", [])
        bad_entry_ids = []
        bad_audio_paths = []
        bad_lang = []
        for entry in entries:
            item_id = entry.get("id", "")
            if not item_id.startswith(folder + "/"):
                bad_entry_ids.append(item_id)
            if item_id in all_ids:
                duplicate_ids.append((item_id, all_ids[item_id], str(path.relative_to(ROOT))))
            all_ids[item_id] = str(path.relative_to(ROOT))
            audio = entry.get("file", "")
            if not audio.startswith(f"../../音频/{folder}/"):
                bad_audio_paths.append(audio)
            if entry.get("lang") not in {"zh", "en"}:
                bad_lang.append(item_id)
        result = {
            "file": f"{folder}/lines.json",
            "folder": folder,
            "folder_role": expected_role,
            "character_raw": character_raw,
            "character": character,
            "voice_id": data.get("voice_id", ""),
            "folder_matches_character": expected_role == character,
            "character_known": character in voice_map,
            "voice_matches_character": character in voice_map and data.get("voice_id") == voice_map[character],
            "voice_matches_folder_role": expected_role in voice_map and data.get("voice_id") == voice_map[expected_role],
            "folder_field_ok": data.get("folder") == folder,
            "source_ok": data.get("source") == f"characters/{folder}/character.json",
            "entries": len(entries),
            "bad_entry_ids": bad_entry_ids,
            "bad_audio_paths": bad_audio_paths,
            "bad_lang": bad_lang,
        }
        results.append(result)

    fields = [
        "file", "folder", "folder_role", "character_raw", "character", "voice_id",
        "folder_matches_character", "character_known", "voice_matches_character", "voice_matches_folder_role",
        "folder_field_ok", "source_ok", "entries", "bad_entry_ids", "bad_audio_paths", "bad_lang",
    ]
    with (OUT / "character_consistency.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "files": len(results),
        "entries": sum(row["entries"] for row in results),
        "folder_character_mismatches": [row["file"] for row in results if not row["folder_matches_character"]],
        "unknown_characters": [row["file"] for row in results if not row["character_known"]],
        "voice_character_mismatches": [row["file"] for row in results if not row["voice_matches_character"]],
        "folder_field_mismatches": [row["file"] for row in results if not row["folder_field_ok"]],
        "source_mismatches": [row["file"] for row in results if not row["source_ok"]],
        "entry_id_prefix_errors": sum(len(row["bad_entry_ids"]) for row in results),
        "audio_path_errors": sum(len(row["bad_audio_paths"]) for row in results),
        "language_errors": sum(len(row["bad_lang"]) for row in results),
        "duplicate_ids": duplicate_ids,
        "character_counts": dict(Counter(row["character"] for row in results).most_common()),
    }
    (OUT / "character_consistency_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
