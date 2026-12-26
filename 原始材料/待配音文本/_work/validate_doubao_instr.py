# -*- coding: utf-8 -*-
"""Validate doubao.instr.json: parse, uid alignment/order, language, length, no line repetition."""
import json, os, re, sys

WORK = os.path.dirname(os.path.abspath(__file__))
inp = json.load(open(os.path.join(WORK, 'doubao.instr_input.json'), encoding='utf-8'))
out = json.load(open(os.path.join(WORK, 'doubao.instr.json'), encoding='utf-8'))

errs = []
assert out['character'] == '豆包', out['character']
src = [it for it in inp['items'] if not it.get('placeholder')]
if len(out['items']) != 175: errs.append(f"count {len(out['items'])} != 175")
if [i['uid'] for i in out['items']] != [i['uid'] for i in src]:
    errs.append('uid order/set mismatch')

CJK = re.compile(r'[\u4e00-\u9fff]')
def clean(t):
    t = re.sub(r'\[[^\]]*\]', '', t)          # zh tags
    t = re.sub(r'\([a-z][a-z ]*\)', '', t)    # en tags
    t = re.sub(r'[～~♪♫✦:3]', '', t)
    return t

def ngrams(s, n):
    s = re.sub(r'[\s\W_]+', '', s.lower())
    return {s[i:i+n] for i in range(len(s)-n+1)}

zh_max = en_max = 0
for o, s in zip(out['items'], src):
    u = o['uid']; zh, en = o['zh_instr'], o['en_instr']
    if set(o) != {'uid', 'zh_instr', 'en_instr'}: errs.append(f'{u}: keys {set(o)}')
    if not zh or not en: errs.append(f'{u}: empty')
    # language
    if not CJK.search(zh): errs.append(f'{u}: zh_instr no Chinese')
    if re.search(r'[A-Za-z]{2,}', zh): errs.append(f'{u}: zh_instr has latin words')
    if CJK.search(en): errs.append(f'{u}: en_instr has Chinese')
    if not re.search(r'[A-Za-z]', en): errs.append(f'{u}: en_instr no English')
    # length
    zl = len(zh); ew = len(en.split())
    zh_max = max(zh_max, zl); en_max = max(en_max, ew)
    if zl > 60: errs.append(f'{u}: zh len {zl} > 60')
    if ew > 30: errs.append(f'{u}: en words {ew} > 30')
    # 1-2 sentences
    zs = len(re.findall(r'[。！？!?]', zh))
    es = len(re.findall(r'[.!?]', en))
    if zs > 2: errs.append(f'{u}: zh {zs} sentences')
    if es > 2: errs.append(f'{u}: en {es} sentences')
    # no tags / stage directions inside instructions
    if re.search(r'[\[\]（）()]', zh + en): errs.append(f'{u}: brackets in instr')
    # no verbatim line repetition: flag long contiguous overlaps (quoted phrases),
    # not shared single topic words. en>=10 chars, zh>=7 chars.
    for lang, instr, line, n in (('zh', zh, clean(s['zh_tts']), 7),
                                 ('en', en, clean(s['en_tts']), 10)):
        ov = ngrams(instr, n) & ngrams(line, n)
        if ov: errs.append(f'{u}: {lang} repeats line phrase {sorted(ov)}')

print('items:', len(out['items']))
print('max zh chars:', zh_max, '| max en words:', en_max)
if errs:
    print('FAIL', len(errs))
    for e in errs: print(' -', e)
    sys.exit(1)
print('ALL CHECKS PASSED')