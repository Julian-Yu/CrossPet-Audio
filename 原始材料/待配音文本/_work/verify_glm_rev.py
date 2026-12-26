# -*- coding: utf-8 -*-
import json, re, sys

base = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work"
src = json.load(open(base + r"\GLM.qwen_rev_input.json", encoding="utf-8"))
out = json.load(open(base + r"\GLM.qwen_rev.json", encoding="utf-8"))

errs = []
if out.get("character") != "GLM":
    errs.append("character != GLM")

src_map = {i["uid"]: i for i in src["items"]}
uids = [i["uid"] for i in out["items"]]
if len(set(uids)) != len(uids):
    errs.append("duplicate uid in output")
if uids != [i["uid"] for i in src["items"] if i["uid"] in set(uids)]:
    errs.append("uid order mismatch vs input")
for u in uids:
    if u not in src_map:
        errs.append("unknown uid " + u)

laugh_strip = re.compile(r" ?\[(?:giggles|laughing)\] ?")
tag_pat = re.compile(r"\[[^\[\]]+\]")

def units(s):
    n = 0
    for ch in s:
        n += 2 if "\u4e00" <= ch <= "\u9fff" else 1
    return n

def plain(s):
    # spaces are not words: ignore them so tag-adjacent space cleanup is allowed
    return re.sub(r"\s+", "", tag_pat.sub("", s))

A, B, kept_ins = [], [], []
for it in out["items"]:
    uid = it["uid"]
    if uid not in src_map:
        continue
    s = src_map[uid]
    if set(it.keys()) != {"uid", "tts_text", "instruction"}:
        errs.append(uid + ": wrong keys " + str(sorted(it.keys())))
    ins, txt = it["instruction"], it["tts_text"]
    # instruction basics
    if not ins.startswith("用中文"):
        errs.append(uid + ": instruction not starting with 用中文")
    u = units(ins)
    if u > 100:
        errs.append(uid + ": instruction too long %d" % u)
    # verbatim check: plain text (all tags removed) must equal input plain text
    if plain(txt) != plain(s["tts_text"]):
        errs.append(uid + ": text changed\n  in =" + repr(plain(s["tts_text"])) + "\n  out=" + repr(plain(txt)))
    for w in ("～", "~", "……", "…"):
        if s["tts_text"].count(w) != txt.count(w):
            errs.append(uid + ": punctuation %r count changed" % w)
    # non-laugh tags must be preserved exactly (content + order)
    keep_in = [t for t in tag_pat.findall(s["tts_text"]) if t not in ("[giggles]", "[laughing]")]
    keep_out = [t for t in tag_pat.findall(txt) if t not in ("[giggles]", "[laughing]")]
    if keep_in != keep_out:
        errs.append(uid + ": non-laugh tags changed %s -> %s" % (keep_in, keep_out))
    if txt == s["tts_text"]:
        A.append(uid)
        if "[giggles]" not in txt and "[laughing]" not in txt:
            errs.append(uid + ": A but no laugh tag kept")
        if not re.search(r"[一两三]声.{1,6}地轻笑", ins):
            errs.append(uid + ": A instruction lacks 个数+形容词 constraint: " + ins)
        if ins == s["instruction"]:
            errs.append(uid + ": A instruction unchanged")
    else:
        B.append(uid)
        expect = laugh_strip.sub("", s["tts_text"])
        expect = re.sub(r"  +", " ", expect).strip()
        if txt != expect:
            errs.append(uid + ": B text != tag-stripped input\n  expect=" + repr(expect) + "\n  got   =" + repr(txt))
        if "笑" in ins:
            errs.append(uid + ": B instruction contains 笑: " + ins)
        if "[giggles]" in txt or "[laughing]" in txt:
            errs.append(uid + ": B still has laugh tag")
        if txt != txt.strip() or "  " in txt:
            errs.append(uid + ": B leftover/double space")
        if ins == s["instruction"]:
            kept_ins.append(uid)

missing = [i["uid"] for i in src["items"] if i["uid"] not in set(uids)]
if missing:
    errs.append("input items not listed (must be unchanged): " + ",".join(missing))

print("input items=%d, output items=%d, A=%d, B=%d" % (len(src["items"]), len(out["items"]), len(A), len(B)))
print("A uids: " + ", ".join(A))
print("max instruction units=%d" % max(units(i["instruction"]) for i in out["items"]))
if errs:
    print("FAIL")
    for e in errs:
        print(e)
    sys.exit(1)
print("OK: valid JSON, uid set/order, verbatim text, laugh tags only removed, non-laugh tags intact, B no 笑, A constrained, <=100 units, 用中文 prefix")