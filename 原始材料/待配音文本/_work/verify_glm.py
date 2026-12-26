# -*- coding: utf-8 -*-
import json, re, sys

base = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work"
src = json.load(open(base + r"\glm.input.json", encoding="utf-8"))
out = json.load(open(base + r"\glm.tagged.json", encoding="utf-8"))

errs = []
if out.get("character") != "GLM":
    errs.append("character != GLM")
if len(out["items"]) != 140:
    errs.append("item count = %d" % len(out["items"]))
if [i["uid"] for i in src["items"]] != [i["uid"] for i in out["items"]]:
    errs.append("uid sequence mismatch")

ZH = set("笑 轻笑 咯咯笑 哭声 抽泣 呜咽 呻吟 哀号 叹气 惊呼 吸气 呼气 喘息 耳语 喊叫 惨叫 唱歌 哼歌 结巴 停顿 清嗓 咳嗽 吸鼻子 咂嘴 啧嘴 打哈欠 打喷嚏 打嗝 打饱嗝 吞咽 干呕 闷哼 冷笑 哼鼻子".split())
EN = set(["laughs","chuckles","giggles","crying","sobs","whimpers","groans","moans","sighs","gasps","inhales","exhales","breathing heavily","whispers","shouts","screams","singing","humming","stutters","pause","clears throat","coughs","sniffs","smacks lips","clicks tongue","yawns","sneezes","hiccups","burps","gulps","gags","grunts","scoffs","snorts"])

zh_tag = re.compile(r"\[([^\[\]]+)\]")
en_tag = re.compile(r"\(([^()]+)\)")
zh_strip = re.compile(r"\[[^\[\]]+\] ?")
en_strip = re.compile(r"\([^()]+\) ?")

def strip_tags(s, lang):
    return (zh_strip if lang == "zh" else en_strip).sub("", s)

for a, b in zip(src["items"], out["items"]):
    uid = a["uid"]
    for lang in ("zh", "en"):
        if lang not in a:
            if lang in b:
                errs.append(uid + ": extra " + lang)
            continue
        if lang not in b:
            errs.append(uid + ": missing " + lang)
            continue
        orig, tagged = a[lang], b[lang]
        pat = zh_tag if lang == "zh" else en_tag
        wl = ZH if lang == "zh" else EN
        tags = pat.findall(tagged)
        if len(tags) > 2:
            errs.append(uid + " " + lang + ": >2 tags")
        for t in tags:
            if t not in wl:
                errs.append(uid + " " + lang + ": non-whitelist tag " + t)
        # wrong-format tags check
        if lang == "zh" and en_tag.search(tagged):
            errs.append(uid + ": en-format tag in zh")
        if lang == "en" and zh_tag.search(tagged):
            errs.append(uid + ": zh-format tag in en")
        restored = strip_tags(tagged, lang)
        # normalize spaces introduced around inserted tags
        restored = re.sub(r" +", " ", restored).strip()
        expect = orig
        if uid == "glm-0064" and lang == "zh":
            expect = expect.replace("♪ ", "").replace("♪", "")
        if uid == "glm-0061":
            expect = expect.replace("zZ", "")
        expect = re.sub(r" +", " ", expect).strip()
        if restored != expect:
            errs.append(uid + " " + lang + ": text changed\n  orig=" + repr(expect) + "\n  got =" + repr(restored))
        # wave dash preservation
        for w in ("~", "～"):
            if orig.count(w) != tagged.count(w):
                errs.append(uid + " " + lang + ": wave dash count changed")
        # decorative symbols must be gone
        for ch in "✦♪♫":
            if ch in tagged:
                errs.append(uid + " " + lang + ": decorative symbol remains " + ch)

if errs:
    print("FAIL")
    for e in errs:
        print(e)
    sys.exit(1)
print("OK: json valid, items=140, uid order/set identical, tags whitelist-compliant, <=2 per line, text verbatim (tags/symbol conversions aside), ~ preserved")