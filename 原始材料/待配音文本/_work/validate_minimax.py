# -*- coding: utf-8 -*-
import json, re, sys

BASE = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work"
src = json.load(open(BASE + r"\minimax.input.json", encoding="utf-8"))
out = json.load(open(BASE + r"\minimax.tagged.json", encoding="utf-8"))

ZH_TAGS = {"笑","轻笑","咯咯笑","哭声","抽泣","呜咽","呻吟","哀号","叹气","惊呼","吸气","呼气","喘息","耳语","喊叫","惨叫","唱歌","哼歌","结巴","停顿","清嗓","咳嗽","吸鼻子","咂嘴","啧嘴","打哈欠","打喷嚏","打嗝","打饱嗝","吞咽","干呕","闷哼","冷笑","哼鼻子"}
EN_TAGS = {"laughs","chuckles","giggles","crying","sobs","whimpers","groans","moans","sighs","gasps","inhales","exhales","breathing heavily","whispers","shouts","screams","singing","humming","stutters","pause","clears throat","coughs","sniffs","smacks lips","clicks tongue","yawns","sneezes","hiccups","burps","gulps","gags","grunts","scoffs","snorts"}

errors = []
assert out.get("character") == "MiniMax", "character mismatch"
si, oi = src["items"], out["items"]
if len(oi) != 153: errors.append(f"count={len(oi)}")
if [x["uid"] for x in si] != [x["uid"] for x in oi]: errors.append("uid order/set mismatch")

zh_re = re.compile(r"\[([^\[\]]+)\]")
en_re = re.compile(r"\(([a-z][a-z ]*)\)")
norm = lambda s: re.sub(r"\s+", "", s)
emoji_re = re.compile("[\u2600-\u27BF\uD83C-\uDBFF\uDC00-\uDFFF\uFE0F\u2B00-\u2BFF]")

tag_stats = {}
for a, b in zip(si, oi):
    uid = a["uid"]
    if set(b.keys()) - {"uid","zh","en"}: errors.append(f"{uid}: extra keys")
    if ("en" in a) != ("en" in b): errors.append(f"{uid}: en presence mismatch")
    for lang in ("zh","en"):
        if lang not in a: continue
        orig, tagged = a[lang], b[lang]
        # whitelist + count check
        zt = zh_re.findall(tagged); et = en_re.findall(tagged)
        for t in zt:
            if t not in ZH_TAGS: errors.append(f"{uid}/{lang}: non-whitelist zh tag [{t}]")
        for t in et:
            if t not in EN_TAGS: errors.append(f"{uid}/{lang}: non-whitelist en tag ({t})")
        n = len(zt) + len(et)
        if n > 2: errors.append(f"{uid}/{lang}: {n} tags (>2)")
        for t in zt + et: tag_stats[t] = tag_stats.get(t, 0) + 1
        # verbatim check: strip tags, normalize whitespace
        stripped = en_re.sub("", zh_re.sub("", tagged))
        if norm(stripped) != norm(orig):
            errors.append(f"{uid}/{lang}: TEXT CHANGED\n  orig: {orig}\n  strip: {stripped}")
        # wave / brace preservation
        for ch in ("~","～","{","}"):
            if orig.count(ch) != tagged.count(ch): errors.append(f"{uid}/{lang}: '{ch}' count changed")
        if emoji_re.search(tagged): errors.append(f"{uid}/{lang}: emoji/decorative symbol present")

print("items:", len(oi))
print("uid match:", [x["uid"] for x in si] == [x["uid"] for x in oi])
print("tag usage:", dict(sorted(tag_stats.items(), key=lambda kv:-kv[1])))
if errors:
    print("ERRORS:")
    for e in errors: print(" -", e)
    sys.exit(1)
print("ALL CHECKS PASSED")