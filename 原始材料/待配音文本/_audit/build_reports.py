from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent

ZH = ["笑", "轻笑", "咯咯笑", "哭声", "抽泣", "呜咽", "呻吟", "哀号", "叹气", "惊呼", "吸气", "呼气", "喘息", "耳语", "喊叫", "惨叫", "唱歌", "哼歌", "结巴", "停顿", "清嗓", "咳嗽", "吸鼻子", "咂嘴", "啧嘴", "打哈欠", "打喷嚏", "打嗝", "打饱嗝", "吞咽", "干呕", "闷哼", "冷笑", "哼鼻子"]
EN = ["laughs", "chuckles", "giggles", "crying", "sobs", "whimpers", "groans", "moans", "sighs", "gasps", "inhales", "exhales", "breathing heavily", "whispers", "shouts", "screams", "singing", "humming", "stutters", "pause", "clears throat", "coughs", "sniffs", "smacks lips", "clicks tongue", "yawns", "sneezes", "hiccups", "burps", "gulps", "gags", "grunts", "scoffs", "snorts"]
EN_TO_ZH = dict(zip(EN, ZH))
SQUARE_RE = re.compile(r"\[([^\[\]\r\n]{1,80})\]")
PAREN_RE = re.compile(r"\(([^()\r\n]{1,80})\)")

with (OUT / "production_entries.tsv").open(encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
by_id = {row["id"]: row for row in rows}
assert len(by_id) == len(rows), "条目 ID 必须唯一"


def esc(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def code(value):
    return f"`{esc(value)}`"


def valid_canonical_tags(text):
    result = [m.group(1) for m in SQUARE_RE.finditer(text) if m.group(1) in ZH]
    result += [EN_TO_ZH[m.group(1)] for m in PAREN_RE.finditer(text) if m.group(1) in EN_TO_ZH]
    return result


def strip_valid_tags(text):
    text = SQUARE_RE.sub(lambda m: "" if m.group(1) in ZH else m.group(0), text)
    text = PAREN_RE.sub(lambda m: "" if m.group(1) in EN_TO_ZH else m.group(0), text)
    # 插入标签时可带一个用于分隔的空格；核验时忽略空白，只比对原文字符序列。
    return re.sub(r"\s+", "", text)


suggestions = []


def register(item_id, suggested, category, reason):
    row = by_id[item_id]
    assert suggested != row["tts_text"], f"建议未改变文本：{item_id}"
    assert strip_valid_tags(suggested) == strip_valid_tags(row["tts_text"]), f"建议不只是插标签：{item_id}\n{row['tts_text']}\n{suggested}"
    for match in SQUARE_RE.finditer(suggested):
        assert match.group(1) in ZH, f"建议含清单外方括号标签：{item_id} {match.group(0)}"
        assert row["lang"] == "zh", f"英文建议新增/保留中文标签：{item_id}"
    for match in PAREN_RE.finditer(suggested):
        assert match.group(1) in EN_TO_ZH, f"建议含非标签圆括号：{item_id} {match.group(0)}"
        assert row["lang"] == "en", f"中文建议新增/保留英文标签：{item_id}"
    suggestions.append({
        "id": item_id,
        "file": row["file"],
        "line": int(row["line"]),
        "character": row["character"],
        "lang": row["lang"],
        "original_tts_text": row["tts_text"],
        "suggested_tts_text": suggested,
        "category": category,
        "reason": reason,
    })


def replace(item_id, old, new, category, reason):
    text = by_id[item_id]["tts_text"]
    assert old in text, f"找不到待替换片段：{item_id} {old!r}"
    register(item_id, text.replace(old, new, 1), category, reason)


def append(item_id, addition, category, reason):
    register(item_id, by_id[item_id]["tts_text"] + addition, category, reason)


def prepend(item_id, addition, category, reason):
    register(item_id, addition + by_id[item_id]["tts_text"], category, reason)


A = "明确动作补标"
B = "表情与人设增强"
C = "中英文一致补标"

# 1. 英文明确写了 hums，却没有真正的 Breeze 哼歌标签。
for item_id in [
    "deepseek-gift/hum/0:en", "deepseek-gift/hum/1:en", "deepseek-knit/hum/2:en",
    "deepseek-pajamas/hum/1:en", "deepseek-winter/hum/0:en", "deepseek-winter/hum/1:en",
    "glm/hum/0:en", "gpt-onesie/hum/0:en",
]:
    replace(item_id, "*hums*", "*hums* (humming)", A, "原英文已写 *hums*，补 (humming) 与中文哼歌标签对齐")
replace("deepseek/hum/0:en", "*hums a deep-sea tune~*", "*hums a deep-sea tune~* (humming)", A, "明确哼歌动作漏标")
replace("deepseek-pajamas/hum/0:en", "*hums a lullaby~*", "*hums a lullaby~* (humming)", A, "明确哼摇篮曲动作漏标")
prepend("deepseek-hoodie/hum/1:en", "(humming) ", A, "Hum hum 与中文哼歌场景对应")
prepend("kimi/hum/2", "[哼歌] ", A, "hum 场景且台词为赠送旋律，补哼歌更贴合音乐少女人设")
prepend("kimi/hum/2:en", "(humming) ", A, "hum 场景且台词为赠送旋律，补哼歌更贴合音乐少女人设")

# 2. 明确 yawn 场景或已经写出打哈欠动作。
replace("claude-saint/yawn/0:en", "*yawns*", "*yawns* (yawns)", A, "英文已写 *yawns*，补真正动作标签")
replace("deepseek-gift/yawn/1", "昨晚打包太晚，", "昨晚打包太晚，[打哈欠] ", A, "yawn 场景且明确好困，仅耳语不足以呈现哈欠")
replace("deepseek-gift/yawn/1:en", "Stayed up wrapping gifts... ", "Stayed up wrapping gifts...(yawns) ", A, "与中文同步补哈欠")
replace("deepseek-hoodie/yawn/0", "[耳语]", "[打哈欠][耳语]", A, "yawn 场景补打哈欠")
replace("deepseek-hoodie/yawn/0:en", "(whispers)", "(yawns)(whispers)", A, "与中文同步补哈欠")
replace("deepseek-knit/yawn/1", "[耳语]", "[打哈欠][耳语]", A, "yawn 场景补打哈欠")
replace("deepseek-knit/yawn/1:en", "(whispers)", "(yawns)(whispers)", A, "与中文同步补哈欠")
append("deepseek-pajamas/delegating/1", "[打哈欠]", A, "原台词已经写出（打哈欠）但没有动作标签")
replace("deepseek-pajamas/delegating/1:en", "*yawns*", "*yawns*(yawns)", A, "原英文已经写出 *yawns* 但没有动作标签")
append("deepseek-winter/yawn/0", "[打哈欠]", A, "yawn 场景且明确冬天容易困")
append("deepseek-winter/yawn/0:en", "(yawns)", A, "与中文同步补哈欠")
replace("deepseek-winter/yawn/1:en", "*yawns*", "*yawns* (yawns)", A, "英文已写 *yawns*，与中文打哈欠标签对齐")
replace("kimi/yawn/2", "练了好久的琴，", "练了好久的琴，[打哈欠] ", A, "yawn 场景且眼睛要眯起来，补哈欠呈现困倦")
replace("kimi/yawn/2:en", "Practiced so long, ", "Practiced so long,(yawns) ", A, "与中文同步补哈欠")

# 3. 睡眠呼吸与小声动作的中英文漏标。
append("claude/sleeping/1", "[呼气]", A, "英文对应条目已有 (exhales)，中文睡眠呼气漏标")
append("claude-saint/sleeping/1", "[呼气]", A, "英文对应条目已有 (exhales)，中文睡眠呼气漏标")
replace("egg-claude-pajamas/pop/0:en", "*whispers*", "*whispers* (whispers)", A, "英文已写 *whispers*，中文也有耳语标签")
replace("egg-deepseek-star/pop/1:en", "*whispers*", "*whispers* (whispers)", A, "英文已写 *whispers*，中文也有耳语标签")

# 4. 颜文字转换与 GLM 笑意的补标。
replace("gemini-navigator/stretch/1", "[呼气]", "[呼气][轻笑]", B, ":3 已删除，除舒展呼气外还应按规则补轻笑")
replace("gemini-navigator/stretch/1:en", "(exhales)", "(exhales)(chuckles)", B, ":3 已删除，除舒展呼气外还应按规则补轻笑")
append("glm/asking/1", "[轻笑]", B, "原台词明确写（笑），仅停顿不足以表达狐笑")
append("glm/asking/1:en", "(chuckles)", B, "英文明确写 *smiles*，与中文同步补轻笑")
append("glm/fest_halloween/0", "[轻笑]", B, "原台词明确写（笑），与耳语叠加形成神秘狐笑")
append("glm/fest_halloween/0:en", "(chuckles)", B, "与中文同步补轻笑")

# 5. DeepSeek 进食与嘴馋语境的吞咽增强。
replace("deepseek/eat/1", "（扒饭）", "（扒饭）[吞咽] ", B, "正在扒饭，补吞咽比仅耳语更完整")
replace("deepseek/eat/1:en", "*shovels rice*", "*shovels rice*(gulps)", B, "正在扒饭，与中文同步补吞咽")
replace("deepseek/feast/2", "（狼吞虎咽）", "（狼吞虎咽）[吞咽] ", B, "狼吞虎咽语境补吞咽，与咂嘴形成完整进食动作")
replace("deepseek/feast/2:en", "*gobbles it up*", "*gobbles it up*(gulps)", B, "狼吞虎咽语境，与中文同步补吞咽")
replace("deepseek-gift/slack/0", "偷偷啃个饭团，", "偷偷啃个饭团，[吞咽] ", B, "偷啃饭团时补吞咽，保留后续耳语")
replace("deepseek-gift/slack/0:en", "Sneaking a rice ball...", "Sneaking a rice ball...(gulps)", B, "偷啃饭团时补吞咽，保留后续耳语")
for item_id, zh_tag, en_tag in [
    ("deepseek-hoodie/eat/1", "[轻笑]", "(chuckles)"),
    ("deepseek-pajamas/eat/1", "[轻笑]", "(chuckles)"),
    ("deepseek-winter/eat/1", "[轻笑]", "(chuckles)"),
]:
    replace(item_id, zh_tag, zh_tag + "[吞咽]", B, "吃一碗/两碗的嘴馋语境，轻笑后补吞咽更贴合 DeepSeek")
    replace(item_id + ":en", en_tag, en_tag + "(gulps)", B, "与中文同步补吞咽")

# 6. 中文已有结巴标签，英文同样有拼写结巴或相同慌乱语境，补英文动作标签。
for item_id in [
    "deepseek-gift/slack/1:en",
    "deepseek-hoodie/compact/0:en", "deepseek-hoodie/forgiven/1:en", "deepseek-hoodie/redhot/0:en", "deepseek-hoodie/surprised/1:en",
    "deepseek-knit/dizzy/0:en", "deepseek-knit/surprised/1:en", "deepseek-knit/swamped/0:en",
    "deepseek-pajamas/surprised/1:en", "deepseek-winter/oops/1:en",
    "deepseek/coaxed/1:en", "deepseek/compact/0:en", "deepseek/forgiven/1:en", "deepseek/shakeMulti/1:en", "deepseek/swamped/2:en",
    "egg-deepseek-hat/caught/0:en", "egg-glm/caught/1:en", "egg-grok/pretend/2:en", "egg-qwen/caught/1:en",
]:
    prepend(item_id, "(stutters) ", C, "中文对应条目已有结巴标签，英文补 (stutters) 保持语气一致")
replace("deepseek-knit/compact/1:en", "*squishes box* ", "*squishes box* (stutters) ", C, "中文对应条目已有结巴标签，保留英文舞台动作后补标")
replace("egg-deepseek-film/caught/1:en", "Not fake crying!(snorts) ", "Not fake crying!(snorts) (stutters) ", C, "中文“是、是”已有结巴标签，英文对应句补标")
replace("egg-grok/pretend/0:en", "@grok is this true? ", "@grok is this true? (stutters) ", C, "中文“真、真的”已有结巴标签，英文 T-totally 同步补标")
replace("egg-qwen/caught/0:en", "Hey!(gasps) ", "Hey!(gasps) (stutters) ", C, "中文“我、我没睡”已有结巴标签，英文同步补标")

# 7. 其余中英文一致性与角色节奏增强。
append("minimax/delegating/2", "[喊叫]", C, "英文 Action! 已有 (shouts)，中文“开拍！”补片场口令")
append("minimax/coaxed/1:en", "(chuckles)", C, "中文已有耳语+轻笑，英文补被哄后的轻笑")
append("minimax/workRedhot/2:en", "(chuckles)", C, "中文已有耳语+轻笑，英文补别扭中带笑的层次")

assert len(suggestions) == 75, f"建议数量异常：{len(suggestions)}"
assert len({item['id'] for item in suggestions}) == len(suggestions), "建议条目重复"
(OUT / "suggestions.json").write_text(json.dumps(suggestions, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- 报告 1：合法性 ----------
scan = json.loads((OUT / "scan_summary.json").read_text(encoding="utf-8"))
format_issues = [item for item in scan["production_tag_issues"] if item["issue"] != "清单外标签"]
assert len(format_issues) == 7
all_tag_occurrences = sum(len(valid_canonical_tags(row["tts_text"])) for row in rows)
used_zh = sorted({m.group(1) for row in rows for m in SQUARE_RE.finditer(row["tts_text"]) if m.group(1) in ZH})
used_en = sorted({m.group(1) for row in rows for m in PAREN_RE.finditer(row["tts_text"]) if m.group(1) in EN_TO_ZH})

fix_for = {
    "claude/sleeping/0": ("[呼气]", "(exhales)"),
    "claude-saint/sleeping/0": ("[呼气]", "(exhales)"),
    "deepseek-knit/sleeping/0": ("[呼气]", "(exhales)"),
}
report1 = f"""# 审查报告 1：Breeze 语气标签合法性

## 一、结论

- **标签名称均在《角色与breeze音色对照》§3 清单内：未发现清单外的实际语气标签。**
- **发现 7 处使用格式不合法**：3 处英文条目使用中文方括号标签，4 处中文条目使用英文圆括号标签。它们涉及的“呼气 / exhales、喊叫 / shouts”本身都在 §3，但标签语言与括号形式不符合 §2 的统一规则。
- 英文台词中正常使用的括号补充说明，例如 `(probably)`、`(I'm Gemini, nya.)`，在 `original` 中本来就存在，属于台词正文，**不作为语气标签，也不算清单外标签**。

## 二、范围与口径

- 扫描工作区原有 **68 个 JSON**，全部解析成功：46 个正式 `lines.json`，另有 22 个 `_work` 中间 JSON。
- 正式文件共 **4,918 条 `tts_text`**：中文 2,482 条、英文 2,436 条；`gpt-astra/lines.json` 的 `entries` 为空。
- 共识别 **{all_tag_occurrences:,} 个有效名称的标签实例**；实际用到 {len(used_zh)} 种中文标签、{len(used_en)} 种英文标签。§3 每类各提供 34 种。
- `_work` 中没有 `tts_text` 字段；对其余字符串做了补充扫描，未把 `violations.json` 中记录的历史错误重复计数。本次新生成的 `_audit` 分析产物不属于被审查的原始数据。
- 行号均为源 JSON 中 `tts_text` 字段所在的 1 起始物理行号。

## 三、必须修正的 7 处格式问题

| 条目 ID | 当前 tts_text | 建议 tts_text | 问题 | 哪个文件哪一行 |
|---|---|---|---|---|
"""
for item in format_issues:
    item_id = item["id"]
    current = item["tts_text"]
    if item_id in fix_for:
        old, new = fix_for[item_id]
        suggested = current.replace(old, new)
    else:
        suggested = current.replace("(shouts)", "[喊叫]")
    report1 += f"| {code(item_id)} | {code(current)} | {code(suggested)} | {esc(item['issue'])} | {code(item['file'] + ':' + str(item['line']))} |\n"

report1 += """
## 四、处置建议

1. 先修正上述 7 处，再进入配音；否则可能把标签当正文读出，或无法触发预期动作。
2. 不要把英文普通括号正文机械替换成方括号或删除；只有 §3 中明确列出的英文动作名才按标签处理。
3. 修改后可复用同一判定口径复扫：方括号内容必须属于中文 34 项，圆括号动作标签必须属于英文 34 项，且与条目 `lang` 一致。
"""
(ROOT / "审查报告1_语气标签合法性.md").write_text(report1, encoding="utf-8")

# ---------- 报告 2：人设匹配 ----------
claude_zh = [row for row in rows if row["character"] == "Claude" and row["lang"] == "zh"]
claude_light = sum("轻笑" in valid_canonical_tags(row["tts_text"]) for row in claude_zh)

kimi_bases = [
    "kimi/annoyed/2", "kimi/puffed/0", "kimi/puffed/1", "kimi/puffed/2", "kimi/redhot/2",
    "kimi/coaxed/0", "kimi/workPuffed/1", "kimi/workPuffed/2", "kimi/workRedhot/1",
]
gpt_bases = ["gpt/redhot/1", "gpt-onesie/redhot/0", "egg-gpt/caught/0", "egg-gpt/caught/1"]

report2 = f"""# 审查报告 2：语气标签与角色人设匹配度

## 一、总体结论

- 全部正式台词的标签风格**整体基本符合人设**，未发现大面积高声、狂笑、恶意或客服腔式的标签误用。
- 发现 **4 条建议明确修正**：Gemini 2 条颜文字转换不准确，Qwen 2 条中英文惊讶动作不对等。
- 另有 **Kimi 18 条、GPT 8 条**属于低强度的人设柔化建议，不列为硬性违规；Claude 与豆包各有需要试听确认的频率/强度风险。
- §2 的“常用”标签不是角色专属白名单。睡觉打哈欠、哼歌时加哼歌等合理情境，不因标签未列入该角色“常用”项就判错。

## 二、逐角色结果

| 角色 | 审查结论 | 主要说明 |
|---|---|---|
| Claude | 基本符合，建议抽检轻笑频率 | 停顿、结巴、耳语总体体现安静克制；中文轻笑 {claude_light}/{len(claude_zh)} 条，不能据此直接判错，但可精简纯通知句后的轻笑 |
| DeepSeek | 符合 | 惊呼、吞咽、哼鼻子、打哈欠与白米饭、炸毛、偷懒语境对应良好 |
| GPT | 基本符合 | 以停顿和无标签短句为主；4 组结巴可弱化，避免把“慌乱也藏着”演成外露慌张 |
| Gemini | 1 组需修正，其余符合 | 轻笑、哼鼻子、呼气总体符合猫式俏皮；1 组 `✦` 未按规则转为惊呼 |
| GLM | 符合 | 轻笑、停顿、耳语能表现狐笑与卖关子；明确写“（笑）”但漏轻笑的条目列入报告 3 |
| Qwen | 2 条英文建议修正 | 中文用吸气表达温和惊讶，英文却用对应“惊呼”的 gasps，建议统一为 inhales |
| Grok | 符合 | 冷笑、轻笑、啧嘴使用有反问/补刀语境，未见每句冷笑 |
| Doubao | 基本符合，1 组试听确认 | 热情、认错、黏人标注到位；`redhot/2` 的喊叫+哭声强度较高，但原台词本身强烈，不直接判错 |
| MiniMax | 符合 | 喊叫比例不高，片场口令、轻笑、惊呼符合小导演人设；4 处格式问题见报告 1 |
| Kimi | 基本符合，9 组建议柔化 | 哼鼻子用于鼓脸/哼语境可以理解，但“委屈式小声”更符合既定人设时，宜改吸鼻子或耳语 |

## 三、建议明确修正的 4 条

| 条目 ID | 当前 tts_text | 建议 tts_text | 理由 | 哪个文件哪一行 |
|---|---|---|---|---|
"""
for item_id, old, new, reason in [
    ("gemini-magician/fest_halloween/1", "[轻笑]", "[惊呼]", "original 含 ✦；§2.04 指定 ✦ 在亮眼/兴奋语境转为惊呼，而非轻笑"),
    ("gemini-magician/fest_halloween/1:en", "(chuckles)", "(gasps)", "与中文同步，将万圣节主场语境的 ✦ 转为 (gasps)"),
    ("qwen/surprised/0:en", "(gasps)", "(inhales)", "中文同条为“呀！[吸气]”；英文改为 (inhales) 更一致，也更温和"),
    ("qwen/shakeMulti/1:en", "(gasps)", "(inhales)", "中文同条为“电话都要掉了！[吸气]”；英文改为 (inhales) 更一致"),
]:
    row = by_id[item_id]
    suggested = row["tts_text"].replace(old, new, 1)
    report2 += f"| {code(item_id)} | {code(row['tts_text'])} | {code(suggested)} | {esc(reason)} | {code(row['file'] + ':' + row['line'])} |\n"

report2 += """
## 四、低强度人设柔化建议（不计硬性违规）

### 4.1 Kimi：9 组“哼鼻子 / snorts”可改为委屈式表达

人设要求“不悦也不冷，最多委屈/跑调式小声”，并给出“吸鼻子+耳语”的委屈表达。下列条目的哼鼻子并非清单错误，也能表现鼓脸，但若希望更严格贴合人设，建议将 `[哼鼻子]` / `(snorts)` 改为 `[吸鼻子]` / `(sniffs)`；不需要委屈音时可改用 `[耳语]` / `(whispers)` 或仅保留停顿。原台词文字不变。

| 条目 ID | 中文行 | 英文行 | 当前中文 tts_text |
|---|---:|---:|---|
"""
for base in kimi_bases:
    zh = by_id[base]
    en = by_id[base + ":en"]
    report2 += f"| {code(base)} | {code(zh['file'] + ':' + zh['line'])} | {code(en['file'] + ':' + en['line'])} | {code(zh['tts_text'])} |\n"

report2 += """
### 4.2 GPT：4 组“结巴 / stutters”可弱化

GPT 的设定是“很少慌乱，慌乱也藏着”。下列结巴有原文口吃或彩蛋受惊语境，因此不是硬错误；若追求更克制的姐姐系表达，建议将额外结巴标签改为 `[停顿]` / `(pause)`，或不再额外加动作标签。`original` 中已有的口吃文字仍须保留。

| 条目 ID | 中文行 | 英文行 | 当前中文 tts_text |
|---|---:|---:|---|
"""
for base in gpt_bases:
    zh = by_id[base]
    en = by_id[base + ":en"]
    report2 += f"| {code(base)} | {code(zh['file'] + ':' + zh['line'])} | {code(en['file'] + ':' + en['line'])} | {code(zh['tts_text'])} |\n"

report2 += f"""
### 4.3 仅需试听确认，不直接判错

- **Claude**：中文条目共有 {claude_light}/{len(claude_zh)} 条带轻笑。轻笑本身是常用标签，且许多条目确实有开心语境；建议优先试听“派活中～”“等你回复哦”“晚上好，我点上灯了”这类通知句，若笑声显得过密再删减。
- **Doubao**：`doubao/redhot/2` 与其英文条目使用喊叫+哭声，强度高于日常热情小妹的常见表达；但原台词“气冒烟了！！呜啊啊！！”本身强烈，遵循原台词优先，因此只建议试听，不要求机械删标。位置：`doubao/lines.json:1882`、`doubao/lines.json:1892`。

## 五、中英文标签差异的解释

全量比对发现 53 组成对标签不完全相同。差异不自动等于人设错误：停顿位置可随译文节奏变化，舞台动作也不一定要用同一种标签补偿。报告 3 只列出其中有明确动作证据、角色标志语境或一致性价值的增补项；其余差异不强行统一。
"""
(ROOT / "审查报告2_人设匹配审查.md").write_text(report2, encoding="utf-8")

# ---------- 报告 3：遗漏语气与增补建议 ----------
category_counts = Counter(item["category"] for item in suggestions)
report3 = f"""# 审查报告 3：`tts_text` 遗漏语气与增补建议

## 一、说明

- 共列出 **{len(suggestions)} 条增补建议**：{category_counts[A]} 条“{A}”、{category_counts[B]} 条“{B}”、{category_counts[C]} 条“{C}”。
- 这些是从 4,918 条正式 `tts_text` 中筛出的改进项，**不应全部理解为硬错误**。尤其是“人设增强”和“中英文一致补标”，可按试听效果取舍。
- 所有建议均已自动校验：**只插入 §3 合法标签及必要空格，不删除、翻译或改写原台词文字**；中文用方括号，英文用圆括号。
- “哪个文件哪一行”指原 `tts_text` 字段所在行，而非 `original` 或条目起始行。

"""
for category in [A, B, C]:
    report3 += f"## {category}（{category_counts[category]} 条）\n\n"
    report3 += "| 条目 ID | 原tts_text | 建议tts_text | 哪个文件哪一行 |\n|---|---|---|---|\n"
    for item in [entry for entry in suggestions if entry["category"] == category]:
        report3 += f"| {code(item['id'])} | {code(item['original_tts_text'])} | {code(item['suggested_tts_text'])} | {code(item['file'] + ':' + str(item['line']))} |\n"
    report3 += "\n"

report3 += """## 复核与使用建议

1. 先采用“明确动作补标”，再按角色试听决定是否采用其余两类。
2. 对已经写出 `*hums*`、`*yawns*`、`*whispers*` 的英文舞台动作，新增标签是补充 Breeze 可执行动作，不是重复翻译台词。
3. 若同一短句连续多个动作标签听起来拥挤，可保留最贴近人设的一个；不要为了补齐数量而牺牲自然度。
"""
(ROOT / "审查报告3_遗漏语气建议.md").write_text(report3, encoding="utf-8")

# 最终核验源文件物理行与建议表完全一致。
for item in suggestions:
    source = ROOT / item["file"]
    physical = source.read_text(encoding="utf-8-sig").splitlines()[item["line"] - 1]
    match = re.match(r'^\s*"tts_text"\s*:\s*("(?:\\.|[^"\\])*")\s*,?\s*$', physical)
    assert match, f"行号不指向 tts_text：{item['id']}"
    assert json.loads(match.group(1)) == item["original_tts_text"], f"源文本已变化：{item['id']}"

print(json.dumps({
    "reports": [
        "审查报告1_语气标签合法性.md",
        "审查报告2_人设匹配审查.md",
        "审查报告3_遗漏语气建议.md",
    ],
    "format_issues": len(format_issues),
    "unlisted_actual_tag_names": 0,
    "tag_occurrences": all_tag_occurrences,
    "used_zh_types": len(used_zh),
    "used_en_types": len(used_en),
    "suggestions": len(suggestions),
    "suggestion_categories": dict(category_counts),
    "claude_zh_light_laugh": f"{claude_light}/{len(claude_zh)}",
    "source_line_validation": "passed",
    "insertion_only_validation": "passed",
}, ensure_ascii=False, indent=2))
