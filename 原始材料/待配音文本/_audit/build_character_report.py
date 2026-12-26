from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent

with (OUT / "character_consistency.tsv").open(encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
summary = json.loads((OUT / "character_consistency_summary.json").read_text(encoding="utf-8"))

assert len(rows) == 46
assert summary["entries"] == 4919
assert len(summary["folder_character_mismatches"]) == 4
for key in [
    "unknown_characters", "voice_character_mismatches", "folder_field_mismatches", "source_mismatches", "duplicate_ids",
]:
    assert not summary[key], (key, summary[key])
for key in ["entry_id_prefix_errors", "audio_path_errors", "language_errors"]:
    assert summary[key] == 0, (key, summary[key])

special = {
    "egg-deepseek": {
        "evidence": "“来比比成绩”体现 GLM 的学霸语境；“鲸鱼的作业，看一眼就好”把鲸鱼/DeepSeek 当作被观察对象，而非说话者。",
        "locations": "`egg-deepseek/lines.json:3-4`、`:12`、`:117`",
        "verdict": "GLM 到 DeepSeek 主题彩蛋中学习/参考；GLM 音色正确",
    },
    "egg-glm": {
        "evidence": "“GLM 不在吧？”把 GLM 称为第三方；扒饭、吞咽、饭碗等是 DeepSeek 的标志性表达，改价签是潜入 GLM 场景后的捣乱行为。",
        "locations": "`egg-glm/lines.json:3-4`、`:12`、`:96-97`、`:201`",
        "verdict": "DeepSeek 到 GLM 主题彩蛋中捣乱；DeepSeek 音色正确",
    },
    "egg-grok": {
        "evidence": "“我现在是 Grok”和“Grok？！你怎么回来了！”明确是扮演者与被扮演者对话；王冠是借来的 Grok 道具。",
        "locations": "`egg-grok/lines.json:3-4`、`:12`、`:117`、`:201`",
        "verdict": "DeepSeek 扮演 Grok；DeepSeek 音色正确",
    },
    "egg-qwen": {
        "evidence": "“活交给千问啦”“谢谢千问的奶茶”把 Qwen 称为帮忙的第三方；睡觉、偷懒和白米饭符合 DeepSeek。",
        "locations": "`egg-qwen/lines.json:3-4`、`:34`、`:54`、`:96`、`:159`",
        "verdict": "DeepSeek 在 Qwen 主题彩蛋中偷懒；DeepSeek 音色正确",
    },
}


def code(value):
    return f"`{value}`"


report = f"""# 审查报告 4：文件夹与 JSON 角色一致性

## 一、结论

- 本次重新扫描当前工作区 **46 个正式 `lines.json`、{summary['entries']:,} 条条目**。
- **未发现已确认的张冠李戴**：所有 JSON 的 `character` 均属于规定的 10 个角色，且 **`voice_id` 与 `character` 46/46 全部匹配**。
- 文件夹命名角色与 JSON 实际角色一致的有 **42 个**；另有 **4 个跨角色彩蛋目录**。这 4 个目录经台词和音色复核，均不是误配，但应列入白名单，防止后续程序仅凭文件夹名重新分配角色或音色。
- `doubao`、`egg-doubao`、`egg-doubao-ribbon` 使用 `character: "豆包"`，归一化为 §1 的 **Doubao** 后，音色映射正确，属于中英文别名差异，不是角色错误。

## 二、审查口径

1. 从文件夹名提取“命名主题角色”：普通皮肤取首个连字符前的角色名；`egg-*` 目录去掉 `egg-` 后取彩蛋主题角色。
2. 将 JSON 的 `character` 视为实际发声角色，并对照《角色与breeze音色对照》§1 校验其 `voice_id`。
3. 同时检查实际目录名与 `folder`、`source`、条目 ID 前缀、音频输出路径是否一致，并检查角色名、语言值和条目 ID 是否异常或重复。
4. 对“命名主题角色 ≠ `character`”的目录逐条阅读全部台词，判断是跨角色扮演还是复制错角色。

**关键原则：彩蛋文件夹名可以表示“主题/被扮演角色”，不能单独作为实际音色的依据。**

## 三、4 个跨角色彩蛋目录复核

| 文件夹 | 命名主题角色 | JSON 实际角色 | 音色核验 | 台词证据与判定 |
|---|---|---|---|---|
"""
for folder in ["egg-deepseek", "egg-glm", "egg-grok", "egg-qwen"]:
    row = next(item for item in rows if item["folder"] == folder)
    item = special[folder]
    report += f"| {code(folder)} | {row['folder_role']} | {row['character']} | `voice_id` 与 {row['character']} 匹配；{item['locations']} | {item['evidence']}**结论：{item['verdict']}。** |\n"

report += """
### 为什么不能把这 4 个 `character` 直接改成文件夹角色

- `egg-grok` 若改成 `Grok`，就会把“DeepSeek 扮演 Grok”错误变成真正的 Grok 发声，并需要改用 Grok 音色，反而破坏当前彩蛋逻辑。
- `egg-glm` 若改成 `GLM`，会与“GLM 不在吧？”以及扒饭、饭碗等 DeepSeek 语境冲突。
- 因此，**不能仅凭文件夹名批量覆盖 `character` 或 `voice_id`**。如产品规范要求目录必须表示实际角色，应另行设计“实际角色 + 彩蛋主题”的目录命名，并同步迁移 `source`、条目 ID 和音频路径，而不是只改一个字段。

## 四、结构与映射检查结果

| 检查项 | 结果 |
|---|---|
| 实际目录名 = JSON `folder` | 46/46 通过 |
| `source` = `characters/<目录>/character.json` | 46/46 通过 |
| JSON `character` 属于规定角色 | 46/46 通过 |
| `voice_id` 与 JSON `character` 匹配 | 46/46 通过 |
| 条目 ID 前缀 = 实际目录名 | 全部通过，0 处异常 |
| 音频路径目录 = 实际目录名 | 全部通过，0 处异常 |
| `lang` 为 `zh` 或 `en` | 全部通过，0 处异常 |
| 跨文件条目 ID 重复 | 0 个 |
| `gpt-astra/lines.json` | 元数据一致，但 `entries` 为 0，无台词可做内容复核 |

## 五、46 个文件逐项清单

“命名一致”表示文件夹命名角色与实际发声角色一致；“跨角色彩蛋”表示两者不同，但已确认台词与音色逻辑成立。

| JSON 文件 | 命名主题角色 | JSON `character` | 音色与 `character` | 条目数 | 判定 |
|---|---|---|---|---:|---|
"""
for row in rows:
    character = row["character_raw"]
    if row["character_raw"] == "豆包":
        character = "豆包（= Doubao）"
        verdict = "命名一致（别名）"
    elif row["folder_matches_character"] == "True":
        verdict = "命名一致"
    else:
        verdict = "跨角色彩蛋（已核）"
    voice_result = "匹配" if row["voice_matches_character"] == "True" else "不匹配"
    report += f"| {code(row['file'])} | {row['folder_role']} | {character} | {voice_result} | {row['entries']} | {verdict} |\n"

report += """
## 六、杜绝后续错配的硬性建议

1. **音色只从 `character` 推导**：每次生成或修改 JSON 后，强制校验 `voice_id == VOICE_MAP[normalize(character)]`；禁止仅凭 `folder` 选择音色。
2. **固定跨角色白名单**：将 `egg-deepseek → GLM`、`egg-glm → DeepSeek`、`egg-grok → DeepSeek`、`egg-qwen → DeepSeek` 写入校验规则。白名单之外再出现“文件夹角色 ≠ character”时直接阻止配音。
3. **统一别名**：校验前把 `豆包` 归一化为 `Doubao`；是否统一 JSON 展示名称可另行决定，不影响当前音色正确性。
4. **建议显式记录彩蛋主题**：后续可为跨角色文件增加 `theme_role` 字段，分别保存实际发声角色与彩蛋主题，减少人工误读；新增字段前应确认下游兼容性。
5. **不要批量改目录或角色字段**：当前未发现需要立即修正的角色/音色错配。任何目录重命名都必须同步处理 `folder`、`source`、条目 ID 与音频路径。

**最终判定：当前 46 个文件中，实际角色与音色映射全部正确；4 个名称不同项均有明确跨角色彩蛋依据，按白名单保护即可。**
"""

path = ROOT / "审查报告4_文件夹与角色一致性.md"
path.write_text(report, encoding="utf-8")

# 交付前复核报告规模、特殊目录及源数据快照。
text = path.read_text(encoding="utf-8")
assert text.count("跨角色彩蛋（已核）") == 4
for folder in special:
    assert f"`{folder}/lines.json`" in text
assert "| `gpt-astra/lines.json` | GPT | GPT | 匹配 | 0 | 命名一致 |" in text
print(json.dumps({
    "report": str(path),
    "files": len(rows),
    "entries": summary["entries"],
    "confirmed_role_voice_mismatches": 0,
    "cross_character_egg_folders": list(special),
    "matrix_rows": len(rows),
    "validation": "passed",
}, ensure_ascii=False, indent=2))
