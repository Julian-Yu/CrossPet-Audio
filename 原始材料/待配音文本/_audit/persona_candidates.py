from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent

ZH = ["笑", "轻笑", "咯咯笑", "哭声", "抽泣", "呜咽", "呻吟", "哀号", "叹气", "惊呼", "吸气", "呼气", "喘息", "耳语", "喊叫", "惨叫", "唱歌", "哼歌", "结巴", "停顿", "清嗓", "咳嗽", "吸鼻子", "咂嘴", "啧嘴", "打哈欠", "打喷嚏", "打嗝", "打饱嗝", "吞咽", "干呕", "闷哼", "冷笑", "哼鼻子"]
EN = ["laughs", "chuckles", "giggles", "crying", "sobs", "whimpers", "groans", "moans", "sighs", "gasps", "inhales", "exhales", "breathing heavily", "whispers", "shouts", "screams", "singing", "humming", "stutters", "pause", "clears throat", "coughs", "sniffs", "smacks lips", "clicks tongue", "yawns", "sneezes", "hiccups", "burps", "gulps", "gags", "grunts", "scoffs", "snorts"]
EN_TO_ZH = dict(zip(EN, ZH))
ZH_SET = set(ZH)
SQUARE_RE = re.compile(r"\[([^\[\]\r\n]{1,80})\]")
PAREN_RE = re.compile(r"\(([^()\r\n]{1,80})\)")
COMMON = {
    "Claude": {"停顿", "结巴", "耳语", "轻笑", "叹气", "闷哼"},
    "DeepSeek": {"停顿", "惊呼", "喊叫", "打哈欠", "哼鼻子", "吞咽", "轻笑", "吸气"},
    "GPT": {"停顿", "耳语", "叹气"},
    "Gemini": {"停顿", "轻笑", "咯咯笑", "惊呼", "哼鼻子", "呼气", "耳语"},
    "GLM": {"轻笑", "停顿", "耳语", "哼鼻子"},
    "Qwen": {"停顿", "轻笑", "耳语", "叹气"},
    "Grok": {"冷笑", "轻笑", "停顿", "啧嘴", "哼鼻子", "叹气", "耳语"},
    "Doubao": {"轻笑", "咯咯笑", "停顿", "结巴", "耳语", "惊呼"},
    "MiniMax": {"喊叫", "笑", "轻笑", "停顿", "惊呼", "耳语", "叹气", "结巴"},
    "Kimi": {"笑", "轻笑", "哼歌", "停顿", "结巴", "耳语", "吸鼻子", "惊呼"},
}
NORMALIZE = {"豆包": "Doubao"}


def canonical_tags(text):
    result = []
    for match in SQUARE_RE.finditer(text):
        if match.group(1) in ZH_SET:
            result.append(match.group(1))
    for match in PAREN_RE.finditer(text):
        if match.group(1) in EN_TO_ZH:
            result.append(EN_TO_ZH[match.group(1)])
    return result


def write_tsv(name, rows, fields):
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    with (OUT / "production_entries.tsv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    for row in rows:
        row["character"] = NORMALIZE.get(row["character"], row["character"])
        row["canonical_tags"] = canonical_tags(row["tts_text"])

    uncommon = []
    uncommon_counts = defaultdict(Counter)
    for row in rows:
        tags = row["canonical_tags"]
        unusual = sorted(set(tags) - COMMON[row["character"]])
        if unusual:
            uncommon_counts[row["character"]].update(unusual)
            uncommon.append({**row, "uncommon_tags": "|".join(unusual)})

    no_tags = [row for row in rows if not row["canonical_tags"]]

    pairs = defaultdict(list)
    for row in rows:
        base_id = row["id"].removesuffix(":en")
        pairs[(row["file"], base_id)].append(row)
    pair_mismatches = []
    pair_rows = []
    for (file, base_id), members in sorted(pairs.items()):
        if len(members) != 2:
            continue
        zh = next((row for row in members if row["lang"] == "zh"), None)
        en = next((row for row in members if row["lang"] == "en"), None)
        if not zh or not en:
            continue
        zh_tags = zh["canonical_tags"]
        en_tags = en["canonical_tags"]
        pair_rows.append((zh, en))
        if Counter(zh_tags) != Counter(en_tags):
            pair_mismatches.append({
                "file": file,
                "base_id": base_id,
                "zh_line": zh["line"],
                "zh_original": zh["original"],
                "zh_tts_text": zh["tts_text"],
                "zh_tags": "|".join(zh_tags),
                "en_line": en["line"],
                "en_original": en["original"],
                "en_tts_text": en["tts_text"],
                "en_tags": "|".join(en_tags),
                "missing_in_zh": "|".join((Counter(en_tags) - Counter(zh_tags)).elements()),
                "missing_in_en": "|".join((Counter(zh_tags) - Counter(en_tags)).elements()),
            })

    fields = ["file", "line", "folder", "character", "id", "action", "idx", "lang", "original", "tts_text", "tags"]
    write_tsv("uncommon_tags.tsv", uncommon, fields + ["uncommon_tags"])
    write_tsv("no_tags.tsv", no_tags, fields)
    write_tsv("pair_mismatches.tsv", pair_mismatches, ["file", "base_id", "zh_line", "zh_original", "zh_tts_text", "zh_tags", "en_line", "en_original", "en_tts_text", "en_tags", "missing_in_zh", "missing_in_en"])

    # Chinese-side compact corpus for semantic review, one row per unique voiced line.
    zh_rows = [row for row in rows if row["lang"] == "zh"]
    write_tsv("zh_entries.tsv", zh_rows, fields + ["canonical_tags"])

    summary = {
        "uncommon_rows": len(uncommon),
        "uncommon_counts": {role: dict(counts.most_common()) for role, counts in sorted(uncommon_counts.items())},
        "no_tag_rows": len(no_tags),
        "no_tag_rows_by_character": dict(Counter(row["character"] for row in no_tags).most_common()),
        "paired_lines": len(pair_rows),
        "pair_mismatches": len(pair_mismatches),
        "pair_mismatch_files": dict(Counter(row["file"] for row in pair_mismatches).most_common()),
    }
    (OUT / "persona_candidate_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
