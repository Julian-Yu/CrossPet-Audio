from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent

ZH = [
    "笑", "轻笑", "咯咯笑", "哭声", "抽泣", "呜咽", "呻吟", "哀号", "叹气", "惊呼",
    "吸气", "呼气", "喘息", "耳语", "喊叫", "惨叫", "唱歌", "哼歌", "结巴", "停顿",
    "清嗓", "咳嗽", "吸鼻子", "咂嘴", "啧嘴", "打哈欠", "打喷嚏", "打嗝", "打饱嗝", "吞咽",
    "干呕", "闷哼", "冷笑", "哼鼻子",
]
EN = [
    "laughs", "chuckles", "giggles", "crying", "sobs", "whimpers", "groans", "moans", "sighs",
    "gasps", "inhales", "exhales", "breathing heavily", "whispers", "shouts", "screams", "singing",
    "humming", "stutters", "pause", "clears throat", "coughs", "sniffs", "smacks lips",
    "clicks tongue", "yawns", "sneezes", "hiccups", "burps", "gulps", "gags", "grunts", "scoffs", "snorts",
]
ZH_SET, EN_SET = set(ZH), set(EN)
SQUARE_RE = re.compile(r"\[([^\[\]\r\n]{1,80})\]")
PAREN_RE = re.compile(r"\(([^()\r\n]{1,80})\)")
TTS_LINE_RE = re.compile(r'^\s*"tts_text"\s*:\s*("(?:\\.|[^"\\])*")\s*,?\s*$')


def tags(text: str) -> list[dict]:
    found = []
    for match in SQUARE_RE.finditer(text):
        found.append({"raw": match.group(0), "name": match.group(1), "style": "zh", "start": match.start()})
    for match in PAREN_RE.finditer(text):
        found.append({"raw": match.group(0), "name": match.group(1), "style": "en", "start": match.start()})
    return sorted(found, key=lambda item: item["start"])


def line_map(path: Path) -> list[tuple[int, str]]:
    result = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        match = TTS_LINE_RE.match(line)
        if match:
            result.append((number, json.loads(match.group(1))))
    return result


def walk_strings(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_strings(child, f"{path}[{index}]")
    elif isinstance(value, str):
        yield path, value


def main():
    all_json = sorted(ROOT.rglob("*.json"))
    parse_errors = []
    parsed = {}
    for path in all_json:
        try:
            parsed[path] = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            parse_errors.append({"file": str(path.relative_to(ROOT)), "error": str(exc)})

    production_paths = sorted(
        path for path in parsed
        if path.name == "lines.json" and path.parent.parent == ROOT and path.parent.name != "_work"
    )
    rows = []
    missing_line_maps = []
    for path in production_paths:
        data = parsed[path]
        lines = line_map(path)
        entries = data.get("entries", [])
        tts_entries = [entry for entry in entries if isinstance(entry, dict) and isinstance(entry.get("tts_text"), str)]
        if len(lines) != len(tts_entries):
            missing_line_maps.append({"file": str(path.relative_to(ROOT)), "json_entries": len(tts_entries), "line_entries": len(lines)})
        for index, entry in enumerate(tts_entries):
            number = lines[index][0] if index < len(lines) else None
            if index < len(lines) and lines[index][1] != entry["tts_text"]:
                missing_line_maps.append({"file": str(path.relative_to(ROOT)), "entry": entry.get("id"), "error": "line value mismatch"})
            found = tags(entry["tts_text"])
            rows.append({
                "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                "line": number,
                "folder": data.get("folder", path.parent.name),
                "character": data.get("character", ""),
                "id": entry.get("id", ""),
                "action": entry.get("action", ""),
                "idx": entry.get("idx", ""),
                "lang": entry.get("lang", ""),
                "original": entry.get("original", ""),
                "tts_text": entry["tts_text"],
                "tags": "|".join(tag["raw"] for tag in found),
                "tag_count": len(found),
            })

    fields = ["file", "line", "folder", "character", "id", "action", "idx", "lang", "original", "tts_text", "tags", "tag_count"]
    with (OUT / "production_entries.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

    # Full tag-legality scan over every string in every JSON, including work artifacts.
    generic = []
    for path, data in parsed.items():
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        for json_path, text in walk_strings(data):
            for tag in tags(text):
                allowed = tag["name"] in (ZH_SET if tag["style"] == "zh" else EN_SET)
                if not allowed:
                    generic.append({"file": rel, "json_path": json_path, "text": text, **tag})

    production_issues = []
    for row in rows:
        for tag in tags(row["tts_text"]):
            allowed = tag["name"] in (ZH_SET if tag["style"] == "zh" else EN_SET)
            if not allowed:
                production_issues.append({**row, "issue": "清单外标签", **tag})
            elif row["lang"] == "zh" and tag["style"] == "en":
                production_issues.append({**row, "issue": "中文条目用了圆括号英文标签", **tag})
            elif row["lang"] == "en" and tag["style"] == "zh":
                production_issues.append({**row, "issue": "英文条目用了方括号中文标签", **tag})

    by_character = defaultdict(Counter)
    by_file = defaultdict(Counter)
    for row in rows:
        for tag in tags(row["tts_text"]):
            by_character[row["character"]][tag["raw"]] += 1
            by_file[row["file"]][tag["raw"]] += 1

    summary = {
        "json_files_total": len(all_json),
        "json_files_parsed": len(parsed),
        "parse_errors": parse_errors,
        "production_files": len(production_paths),
        "production_entries": len(rows),
        "production_entries_zh": sum(row["lang"] == "zh" for row in rows),
        "production_entries_en": sum(row["lang"] == "en" for row in rows),
        "production_entries_without_tags": sum(not row["tags"] for row in rows),
        "line_map_issues": missing_line_maps,
        "production_tag_issues": production_issues,
        "all_json_unlisted_parenthetical_or_square_tokens": generic,
        "files": [
            {
                "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                "character": parsed[path].get("character"),
                "entries": sum(1 for row in rows if row["file"] == str(path.relative_to(ROOT)).replace("\\", "/")),
                "without_tags": sum(1 for row in rows if row["file"] == str(path.relative_to(ROOT)).replace("\\", "/") and not row["tags"]),
            }
            for path in production_paths
        ],
        "tag_counts_by_character": {key: dict(value.most_common()) for key, value in sorted(by_character.items())},
        "tag_counts_by_file": {key: dict(value.most_common()) for key, value in sorted(by_file.items())},
    }
    (OUT / "scan_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "json_files_total": len(all_json),
        "parse_errors": len(parse_errors),
        "production_files": len(production_paths),
        "production_entries": len(rows),
        "zh": summary["production_entries_zh"],
        "en": summary["production_entries_en"],
        "without_tags": summary["production_entries_without_tags"],
        "production_tag_issues": len(production_issues),
        "all_json_unlisted_tokens": len(generic),
        "line_map_issues": len(missing_line_maps),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
