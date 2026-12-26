# -*- coding: utf-8 -*-
import json, importlib.util, os, re, sys

WORK = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(WORK, "deepseek.instr_input.json")
OUTPUT = os.path.join(WORK, "deepseek.instr.json")

def load_part(name):
    path = os.path.join(WORK, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PART

def has_chinese(s):
    return any('\u4e00' <= c <= '\u9fff' for c in s)

def has_english(s):
    return bool(re.search(r'[A-Za-z]', s))

def en_words(s):
    return len(re.findall(r"[A-Za-z0-9]+(?:['\-][A-Za-z0-9]+)*", s))

def main():
    data = json.load(open(INPUT, encoding="utf-8"))
    items = data["items"]
    nonph = [it for it in items if not it.get("placeholder")]
    expected_uids = [it["uid"] for it in nonph]

    merged = {}
    dups = []
    total_part = 0
    for i in range(1, 8):
        part = load_part(f"_ds_part{i}.py")
        total_part += len(part)
        for uid, zh, en in part:
            if uid in merged:
                dups.append(uid)
            merged[uid] = (zh, en)

    problems = []
    if dups:
        problems.append(f"duplicate uids in parts: {dups}")

    missing = [u for u in expected_uids if u not in merged]
    extra = [u for u in merged if u not in set(expected_uids)]
    if missing:
        problems.append(f"missing uids ({len(missing)}): {missing}")
    if extra:
        problems.append(f"extra uids ({len(extra)}): {extra}")

    # length / language checks
    zh_over, en_over, zh_nocn, en_noen = [], [], [], []
    for uid, (zh, en) in merged.items():
        if len(zh) > 60:
            zh_over.append((uid, len(zh)))
        if en_words(en) > 30:
            en_over.append((uid, en_words(en)))
        if not has_chinese(zh):
            zh_nocn.append(uid)
        if not has_english(en):
            en_noen.append(uid)
    if zh_over: problems.append(f"zh>60 chars: {zh_over}")
    if en_over: problems.append(f"en>30 words: {en_over}")
    if zh_nocn: problems.append(f"zh_instr no Chinese: {zh_nocn}")
    if en_noen: problems.append(f"en_instr no English: {en_noen}")

    print(f"input total={len(items)} placeholder={len(items)-len(nonph)} non-placeholder={len(nonph)}")
    print(f"part entries total={total_part} unique={len(merged)}")

    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        # still write what we can in correct order for inspection, but flag
    # Build output strictly in input order, non-placeholder only
    out_items = []
    for it in nonph:
        uid = it["uid"]
        if uid not in merged:
            continue
        zh, en = merged[uid]
        out_items.append({"uid": uid, "zh_instr": zh, "en_instr": en})

    out = {"character": data["character"], "items": out_items}
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # Re-validate the written file
    chk = json.load(open(OUTPUT, encoding="utf-8"))
    chk_uids = [x["uid"] for x in chk["items"]]
    ok_order = chk_uids == expected_uids
    ok_set = set(chk_uids) == set(expected_uids)
    print(f"written items={len(chk['items'])} order_match={ok_order} set_match={ok_set} count_ok={len(chk['items'])==612}")
    if problems or not ok_order or not ok_set or len(chk['items'])!=612:
        print("RESULT: FAIL")
        sys.exit(1)
    print("RESULT: PASS")

if __name__ == "__main__":
    main()