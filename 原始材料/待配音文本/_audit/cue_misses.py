from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent

ZH = ["笑", "轻笑", "咯咯笑", "哭声", "抽泣", "呜咽", "呻吟", "哀号", "叹气", "惊呼", "吸气", "呼气", "喘息", "耳语", "喊叫", "惨叫", "唱歌", "哼歌", "结巴", "停顿", "清嗓", "咳嗽", "吸鼻子", "咂嘴", "啧嘴", "打哈欠", "打喷嚏", "打嗝", "打饱嗝", "吞咽", "干呕", "闷哼", "冷笑", "哼鼻子"]
EN = ["laughs", "chuckles", "giggles", "crying", "sobs", "whimpers", "groans", "moans", "sighs", "gasps", "inhales", "exhales", "breathing heavily", "whispers", "shouts", "screams", "singing", "humming", "stutters", "pause", "clears throat", "coughs", "sniffs", "smacks lips", "clicks tongue", "yawns", "sneezes", "hiccups", "burps", "gulps", "gags", "grunts", "scoffs", "snorts"]
EN_TO_ZH = dict(zip(EN, ZH))
SQUARE_RE = re.compile(r"\[([^\[\]\r\n]{1,80})\]")
PAREN_RE = re.compile(r"\(([^()\r\n]{1,80})\)")


def canonical(text):
    values = [m.group(1) for m in SQUARE_RE.finditer(text) if m.group(1) in ZH]
    values += [EN_TO_ZH[m.group(1)] for m in PAREN_RE.finditer(text) if m.group(1) in EN_TO_ZH]
    return set(values)


def main():
    with (OUT / "production_entries.tsv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    candidates = []
    for row in rows:
        row["character"] = {"豆包": "Doubao"}.get(row["character"], row["character"])
        original = row["original"]
        text = row["tts_text"]
        tags = canonical(text)
        reasons = []
        expected = set()
        if row["action"] == "yawn" or re.search(r"哈[啊—…]+|打哈欠|\*yaa?awns?\*|\byawning\b", original, re.I):
            if "打哈欠" not in tags:
                reasons.append("明确哈欠动作或 yawn 场景但未标打哈欠")
                expected.add("打哈欠")
        if row["action"] == "hum" or re.search(r"♪|♫|\*hums?[^*]*\*|哼着|哼唱|哼调|哼曲", original, re.I):
            if "哼歌" not in tags:
                reasons.append("明确哼歌动作、音符或 hum 场景但未标哼歌")
                expected.add("哼歌")
        if ":3" in original and "轻笑" not in tags:
            reasons.append(":3 已移除但未按规则补轻笑")
            expected.add("轻笑")
        if "✦" in original and "惊呼" not in tags:
            reasons.append("✦ 已移除但未按规则补惊呼")
            expected.add("惊呼")
        if re.search(r"（小声）|\*whispers?\*", original, re.I) and "耳语" not in tags:
            reasons.append("明确小声/whispers 动作但未标耳语")
            expected.add("耳语")
        if row["character"] == "Gemini" and re.search(r"呼噜|purr", original, re.I) and "呼气" not in tags:
            reasons.append("Gemini 呼噜语境未标呼气")
            expected.add("呼气")
        if row["character"] == "Grok" and "啧" in original and "啧嘴" not in tags:
            reasons.append("Grok 啧语境未标啧嘴")
            expected.add("啧嘴")
        if row["character"] == "Doubao" and "嘿嘿" in original and not ({"轻笑", "咯咯笑"} & tags):
            reasons.append("豆包嘿嘿语境未标轻笑或咯咯笑")
            expected.add("轻笑")
        if row["character"] == "GLM" and "（笑）" in original and "轻笑" not in tags:
            reasons.append("GLM 笑动作未标轻笑")
            expected.add("轻笑")
        if row["character"] == "DeepSeek" and row["action"] in {"eat", "feast"} and "吞咽" not in tags:
            reasons.append("DeepSeek 进食场景未标吞咽")
            expected.add("吞咽")
        if reasons:
            candidates.append({**row, "reasons": "；".join(reasons), "expected_tags": "|".join(sorted(expected))})

    fields = ["file", "line", "folder", "character", "id", "action", "idx", "lang", "original", "tts_text", "tags", "reasons", "expected_tags"]
    with (OUT / "cue_misses.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(candidates)
    print(f"candidates={len(candidates)}")
    print(Counter(reason for row in candidates for reason in row["reasons"].split("；")))


if __name__ == "__main__":
    main()
