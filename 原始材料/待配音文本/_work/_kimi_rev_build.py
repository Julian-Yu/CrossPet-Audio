# -*- coding: utf-8 -*-
import json, re, io, os

BASE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(BASE, "Kimi.qwen_rev_input.json")
OUT = os.path.join(BASE, "Kimi.qwen_rev.json")

with io.open(INP, encoding="utf-8") as f:
    data = json.load(f)

# B set: delete laugh tag, instruction must not mention 笑
B = {
    "Kimi#27": "用中文认真保证在听，明亮热切，句尾拖长显亲昵。",
    "Kimi#35": "用中文愉快地把写字比作写谱，句尾拖长，满是创作兴致。",
    "Kimi#77": "用中文开心地为对方画封面，明亮热切，句尾拖长。",
    "Kimi#81": "用中文打包整理时的轻快自语，叠词干脆，句尾拖长甜软。",
    "Kimi#117": "用中文和好后的温柔叮嘱，音量偏轻，句尾上扬，不责备。",
    "Kimi#128": "用中文完工后轻快报告，后半商量语气小小抗议，明亮不真恼。",
    "Kimi#144": "用中文享受晚风的舒服感叹，轻柔拖长，惬意放松。",
    "Kimi#159": "用中文轻快的端午祝福，句尾拖长，温柔明亮。",
    "Kimi#162": "用中文温柔邀请赏月，轻柔梦幻，句尾上扬满含期待。",
}

# A set: keep tag in place, instruction adds count+adjective constraint
A = {
    "Kimi#1": "用中文俏皮地登台亮相，音调上扬，末尾一声不好意思地轻笑。",
    "Kimi#2": "用中文献宝似地展示手工月亮，兴奋急切，末尾一声灿烂地大笑。",
    "Kimi#4": "用中文话多地自曝饭量，改口处稍顿，末尾一声不好意思地轻笑。",
    "Kimi#8": "用中文神秘兮兮地爆料小秘密，先卖关子再压低得意地说，末尾一声促狭地轻笑。",
    "Kimi#10": "用中文理直气壮地讨价还价，前半干脆，后半得意上扬，一声俏皮地大笑。",
    "Kimi#11": "用中文溜走后暗自庆幸，先压低窃喜再明亮欢快，末尾一声窃喜地大笑。",
    "Kimi#16": "用中文越说越兴奋的奇想，音调逐句上扬，末尾一声畅快地大笑。",
    "Kimi#18": "用中文像正式谢幕般明快宣布，字字清晰，末尾一声灿烂地大笑。",
    "Kimi#21": "用中文热切询问想听的曲子，句尾上扬拖长，一声期待地轻笑。",
    "Kimi#24": "用中文指挥乐团开演，预备处拉长蓄力，起字短促有力，一声兴奋地大笑。",
    "Kimi#26": "用中文热切催对方继续说，叠词轻快音调上扬，一声鼓励地大笑。",
    "Kimi#33": "用中文看谱恍然大悟，先轻呼再明快说出，末尾一声了然地轻笑。",
    "Kimi#38": "用中文演出开始前的短促欢呼，音调高有爆发力，一声兴奋地大笑。",
    "Kimi#43": "用中文自问自答的小波折，问句上扬，稍顿后轻快否认再鼓劲，一声俏皮地轻笑。",
    "Kimi#44": "用中文邀请对方合奏，明亮热切，句尾拖长撒娇，一声软软地轻笑。",
    "Kimi#45": "用中文像指挥分派声部般兴奋宣布，重音清晰，末尾一声兴奋地大笑。",
    "Kimi#47": "用中文演出完成的雀跃欢呼，音调高，一声灿烂地大笑，句尾拖长。",
    "Kimi#48": "用中文成功后的连声欢呼，叠句越说越兴奋，末尾一声畅快地大笑。",
    "Kimi#49": "用中文得意地求夸奖，明亮上扬，末尾一声期待肯定地轻笑。",
    "Kimi#50": "用中文郑重又开心地行礼收场，句尾拖长上扬，一声满足地大笑。",
    "Kimi#51": "用中文自豪地宣布大功告成，重音落在数量对比，末尾一声自豪地大笑。",
    "Kimi#52": "用中文俏皮地讨掌声，句尾拖长上扬，一声撒娇地轻笑。",
    "Kimi#59": "用中文被摸头后撒娇讨更多，嘿嘿后一声软软地轻笑，后半耳语般放软拖长。",
    "Kimi#60": "用中文被摸头时明亮地抗议，不真恼，句尾拖长，一声欢快地大笑。",
    "Kimi#61": "用中文被夸后开心到要加演，前半欢呼，一声灿烂地大笑，后半热切承诺。",
    "Kimi#70": "用中文哼唱送出旋律，抒情小夜曲风，连贯绵长起音平稳，句尾一声甜甜地轻笑。",
    "Kimi#73": "用中文拉伸后舒服的长叹，嗯字拖长，后半短促上扬，一声满足地轻笑。",
    "Kimi#85": "用中文把选择权交给对方，明亮顺从，句尾拖长撒娇，一声软软地轻笑。",
    "Kimi#88": "用中文把更新比作新曲子的欢呼，两个短句铿锵上扬，一声欢快地大笑。",
    "Kimi#89": "用中文明亮不舍地道别，预告回月亮，句尾拖长，一声温柔地轻笑。",
    "Kimi#90": "用中文收好琴后的干脆道别，句尾拖长上扬，一声欢快地大笑。",
    "Kimi#94": "用中文忙到双手没空的俏皮抱怨，句尾拖长，一声俏皮地轻笑，不真恼。",
    "Kimi#116": "用中文宣布原谅的释然欢快，句尾拖长上扬，一声灿烂地大笑。",
    "Kimi#118": "用中文和好的开心宣布，音调上扬，末尾一声雀跃地大笑。",
    "Kimi#122": "用中文俏皮地拒催，句尾拖长上扬，一声促狭地轻笑，明亮不冷。",
    "Kimi#125": "用中文忙到飞起还诉苦，句尾拖长，一声俏皮地大笑，不真恼。",
    "Kimi#127": "用中文夸张喊手不够用的俏皮抱怨，音调上扬，一声夸张地大笑。",
    "Kimi#137": "用中文清晨元气问候并提议晨曲，明亮欢快，一声清亮地大笑。",
    "Kimi#138": "用中文早安打气，热切上扬句尾拖长，一声鼓励地轻笑。",
    "Kimi#140": "用中文宣布开饭的欢快短句，句尾拖长上扬，一声欢快地大笑。",
    "Kimi#141": "用中文下午问候并关心犯困，先轻快再急切提议，一声关切地轻笑。",
    "Kimi#143": "用中文晚上见到月亮的开心问候，明亮上扬，一声惊喜地大笑。",
    "Kimi#149": "用中文俏皮讨糖，句尾拖长上扬，一声促狭地轻笑。",
    "Kimi#150": "用中文节日祝福加望月惊喜，明亮兴奋，末尾一声惊喜地大笑。",
    "Kimi#151": "用中文圣诞祝福并献曲，欢快热切句尾拖长，一声灿烂地大笑。",
    "Kimi#152": "用中文简单欢快的圣诞祝福，音调上扬，一声温暖地大笑。",
    "Kimi#153": "用中文新年祝福加热切约定，明亮上扬句尾拖长，一声热切地大笑。",
    "Kimi#154": "用中文倒数结束的欢呼干杯，短促爆发音调高，一声兴奋地大笑。",
    "Kimi#155": "用中文拜年并献喜庆曲子，欢快热切句尾拖长，一声喜庆地大笑。",
    "Kimi#156": "用中文简短热烈的新春祝福，音调上扬，一声灿烂地大笑。",
    "Kimi#157": "用中文元宵祝福加赏灯赏月惊喜，明亮梦幻，一声惊喜地大笑。",
    "Kimi#158": "用中文热切邀请一起看灯，句尾上扬，一声期待地轻笑。",
    "Kimi#161": "用中文中秋自称主场的得意欢呼，明亮上扬句尾拖长，一声得意地大笑。",
    "Kimi#163": "用中文国庆祝福加出游询问，欢快热切，问句上扬，一声欢快地大笑。",
    "Kimi#164": "用中文假期出发的兴奋宣布，短促有力，一声兴奋地大笑，带冲劲。",
}

def units(s):
    n = 0
    for ch in s:
        n += 2 if ord(ch) > 0x2E7F else 1  # CJK & fullwidth count 2
    return n

def strip_laugh(t):
    t = t.replace("[giggles]", "").replace("[laughing]", "")
    t = re.sub(r" {2,}", " ", t)          # collapse doubled spaces
    t = re.sub(r" +([，。！？～…、])", r"\1", t)  # space before CJK punct
    t = re.sub(r"([，。！？～…、]) +", r"\1", t)
    return t.strip()

items = []
errs = []
na = nb = 0
for it in data["items"]:
    uid = it["uid"]
    if uid in B:
        nb += 1
        instr = B[uid]
        tts = strip_laugh(it["tts_text"])
        if re.search(r"笑", instr):
            errs.append((uid, "B instr mentions 笑"))
        if "[giggles]" in tts or "[laughing]" in tts:
            errs.append((uid, "B tag残留"))
    elif uid in A:
        na += 1
        instr = A[uid]
        tts = it["tts_text"]  # verbatim
    else:
        errs.append((uid, "no decision"))
        continue
    if not instr.startswith("用中文"):
        errs.append((uid, "not start 用中文"))
    u = units(instr)
    if u > 100:
        errs.append((uid, "instr too long %d" % u))
    items.append({"uid": uid, "tts_text": tts, "instruction": instr})

out = {"character": "Kimi", "items": items}
with io.open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")

print("total input:", len(data["items"]))
print("output items:", len(items), "A:", na, "B:", nb)
print("max instr units:", max(units(i["instruction"]) for i in items))
print("errors:", errs if errs else "none")