# -*- coding: utf-8 -*-
import json, re, sys

base = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work"
with open(base + r"\kimi.input.json", encoding="utf-8") as f:
    src = json.load(f)
with open(base + r"\kimi.tagged.json", encoding="utf-8") as f:
    out = json.load(f)

errors = []

# 1. structure / count / uid order
if out.get("character") != "Kimi":
    errors.append("character mismatch")
if len(out["items"]) != 165:
    errors.append("item count != 165: %d" % len(out["items"]))
if len(src["items"]) != len(out["items"]):
    errors.append("count differs from input")
for a, b in zip(src["items"], out["items"]):
    if a["uid"] != b["uid"]:
        errors.append("uid order mismatch: %s vs %s" % (a["uid"], b["uid"]))
if {i["uid"] for i in src["items"]} != {i["uid"] for i in out["items"]}:
    errors.append("uid set mismatch")

ZH_TAGS = set("笑 轻笑 咯咯笑 哭声 抽泣 呜咽 呻吟 哀号 叹气 惊呼 吸气 呼气 喘息 耳语 喊叫 惨叫 唱歌 哼歌 结巴 停顿 清嗓 咳嗽 吸鼻子 咂嘴 啧嘴 打哈欠 打喷嚏 打嗝 打饱嗝 吞咽 干呕 闷哼 冷笑 哼鼻子".split())
EN_TAGS = set(["laughs","chuckles","giggles","crying","sobs","whimpers","groans","moans","sighs","gasps","inhales","exhales","breathing heavily","whispers","shouts","screams","singing","humming","stutters","pause","clears throat","coughs","sniffs","smacks lips","clicks tongue","yawns","sneezes","hiccups","burps","gulps","gags","grunts","scoffs","snorts"])
# "(probably)" in kimi-0001 en is original dialogue text, not a tag
EN_TEXT_PARENS = {"probably"}

def norm(s):
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"\([^)]*\)", "", s)
    s = s.replace("\u266a", "").replace("\u266b", "").replace("\u2726", "")
    s = re.sub(r"\s+", "", s)
    return s

tag_count_total = 0
plain_count = 0
for a, b in zip(src["items"], out["items"]):
    uid = a["uid"]
    for lang in ("zh", "en"):
        if lang not in a:
            if lang in b:
                errors.append("%s: extra %s field" % (uid, lang))
            continue
        if lang not in b:
            errors.append("%s: missing %s field" % (uid, lang))
            continue
        orig, tagged = a[lang], b[lang]
        # verbatim preservation (tags stripped, music symbols removed, whitespace ignored)
        if norm(orig) != norm(tagged):
            errors.append("%s %s: text altered\n  orig=%r\n  tag =%r" % (uid, lang, orig, tagged))
        # leftover decorative symbols / emoji
        for ch in tagged:
            if ch in "\u266a\u266b\u2726" or 0x1F000 <= ord(ch) <= 0x1FAFF or 0x2600 <= ord(ch) <= 0x27BF:
                errors.append("%s %s: leftover symbol %r" % (uid, lang, ch))
        # tag format + whitelist + count
        if lang == "zh":
            tags = re.findall(r"\[([^\]]*)\]", tagged)
            if re.search(r"\((?![^)]*\))", tagged) and re.findall(r"\(([a-z ]+)\)", tagged):
                pass
            for t in tags:
                if t not in ZH_TAGS:
                    errors.append("%s zh: non-whitelist tag [%s]" % (uid, t))
            if re.findall(r"\((laughs|chuckles|giggles|gasps|sniffs|humming|pause|whispers|stutters|sighs|yawns|snorts|exhales)\)", tagged):
                errors.append("%s zh: english-format tag found" % uid)
        else:
            tags = [t for t in re.findall(r"\(([^)]*)\)", tagged) if t not in EN_TEXT_PARENS]
            for t in tags:
                if t not in EN_TAGS:
                    errors.append("%s en: non-whitelist tag (%s)" % (uid, t))
            if re.findall(r"\[[^\]]*\]", tagged):
                errors.append("%s en: chinese-format tag found" % uid)
        n = len(tags)
        tag_count_total += n
        if n > 2:
            errors.append("%s %s: %d tags (>2)" % (uid, lang, n))
    if not re.search(r"\[[^\]]*\]", b.get("zh", "")):
        plain_count += 1

# wave dashes preserved
for a, b in zip(src["items"], out["items"]):
    for lang in ("zh", "en"):
        if lang in a:
            for w in ("~", "\uff5e"):
                if a[lang].count(w) != b[lang].count(w):
                    errors.append("%s %s: wave dash count changed" % (a["uid"], lang))

# runtime variables preserved (none expected, but check)
for a, b in zip(src["items"], out["items"]):
    for lang in ("zh", "en"):
        if lang in a:
            if re.findall(r"\{[a-z]+\}", a[lang]) != re.findall(r"\{[a-z]+\}", b[lang]):
                errors.append("%s %s: runtime variable changed" % (a["uid"], lang))

print("items:", len(out["items"]))
print("total tags inserted:", tag_count_total)
print("zh lines without tags:", plain_count)
if errors:
    print("ERRORS (%d):" % len(errors))
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("ALL CHECKS PASSED")