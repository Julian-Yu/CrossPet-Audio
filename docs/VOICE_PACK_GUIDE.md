# 多语言与自定义音色包指南

本指南说明如何在不覆盖默认中文语音的前提下，为 `CrossPet-Audio` 挂载多语言（例如日语）或社区制作的自定义音色包，并统一试音与验收标准。

## 目录结构与命名规范

自定义音色包放在插件的 `assets/packs/<pack-id>/` 目录下，文件名沿用原插件规则：

```text
plugins/
└─ crosspet-audio/
   ├─ plugin.js
   ├─ _index.json
   └─ assets/
      ├─ gpt_happy_0_zh.wav                  # 默认中文语音（保持不变）
      └─ packs/
         └─ ja-community/                    # 自定义音色包目录名（仅限字母、数字、.、_、-）
            ├─ gpt_happy_0_ja.wav
            ├─ gpt_listening_0_ja.wav
            └─ gemini_happy_0_ja.wav
```

### 插件查找优先级

在 CrossPet 设置页调整以下选项（默认保持原版中文行为）：

- **配音语言（`audioLang`）**：`zh`（默认中文）、`ja`（日语）、`auto`（跟随宿主界面语言；中文界面选 `zh`，日语界面选 `ja`）。
- **自定义音色包（`voicePack`）**：填写 `<pack-id>`（例如 `ja-community`）。插件会拒绝包含 `..`、斜杠或非法字符的目录名，防止路径越界。
- **缺句回退（`fallbackToZh`）**：默认开启。按以下顺序查找音频：
  1. `assets/packs/<voicePack>/<folder>_<pose>_<idx>_<lang>.wav`
  2. `assets/<folder>_<pose>_<idx>_<lang>.wav`
  3. 当 `<lang>` 不是 `zh` 且开启回退时：先查 `assets/packs/<voicePack>/<folder>_<pose>_<idx>_zh.wav`，再查 `assets/<folder>_<pose>_<idx>_zh.wav`。

## 社区调音与听感验收要点

提交或迭代角色配音时，建议优先覆盖以下几个代表动作，并附简短听感笔记（闭眼能否认出角色、情绪是否贴合气泡、句尾和停顿是否自然）：

| 角色 | 气质基线 | 重点试听场景 | 常见问题 |
|---|---|---|---|
| **GPT（白龙）** | 沉稳、知性、克制，偶尔流露温柔 | 接话（`listening`）、任务完成（`happy`）、道别（`bye`）、额度不足/刷新 | 句尾过于平淡或生硬；长句停顿不自然 |
| **Gemini（紫猫）** | 灵动、反应快，能自然切换到软声撒娇 | 接话（`listening`）、确认、收尾（`bye`）、问候、额度告急 | 音色偏薄或变形；情绪太夸张与气泡不符 |

可用 [tools/audition-template.html](../tools/audition-template.html) 直接在本地选择音色包文件夹，离线试听并测试动作开关、导出逐句听感笔记。

## 合规与隐私红线

由于本仓库采用 **MIT License** 开源，向本仓库提交公开音色包或音频示例前，请务必确认：

1. **合法授权**：音源必须为本人录制、明确允许开源再分发（含 MIT 许可兼容）的素材，或来自服务协议允许相应分发的合规合成模型。**严禁上传**从网上扒取且未获授权的参考录音、声纹文件、`.voice` 音色包或基于未授权音源克隆的音频。
2. **AI 生成标识**：由 TTS 模型生成的音频须在说明文档中显著标注「AI 生成」及所用模型名称。
3. **无个人敏感信息**：不要在音色包配置或 PR 中包含本机绝对路径（如含用户名目录）、API 密钥或私人聊天记录。
