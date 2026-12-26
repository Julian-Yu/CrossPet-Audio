# -*- coding: utf-8 -*-
import json, re, io, sys

SRC = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work\MiniMax.qwen_rev_input.json"
DST = r"D:\OneDrive\桌面\CrossPet工作区\CrossPet语音工作区\待配音文本\_work\MiniMax.qwen_rev.json"

with io.open(SRC, encoding="utf-8") as f:
    data = json.load(f)

# B 类：删除笑声标签（情绪已在文字里 / 安静惬意场景 / 嘿嘿哼哼双笑冗余）
B = {
    "MiniMax#1", "MiniMax#5", "MiniMax#8", "MiniMax#13", "MiniMax#29",
    "MiniMax#31", "MiniMax#39", "MiniMax#113", "MiniMax#128", "MiniMax#134",
    "MiniMax#150",
}

# 每条 instruction（A 含"个数+形容词"约束；B 绝不出现 笑/轻笑/笑意/带笑）
INSTR = {
 "MiniMax#1":  "用中文轻快献宝般分享海螺里的海风声，尾音放软拖长，语气明亮。",
 "MiniMax#4":  "用中文急促提醒别动，前半连珠炮，后半笃定，一声得意地大笑。",
 "MiniMax#5":  "用中文得意炫耀收音成果，语速偏快连说，像展示宝贝。",
 "MiniMax#8":  "用中文满足轻叹，陶醉听键盘声，语速放缓沉浸其中，语气柔软。",
 "MiniMax#12": "用中文惊喜赞叹有趣剧本，短促有劲像发现好素材，一声爽朗地大笑。",
 "MiniMax#13": "用中文轻松顺稿自语，语速平稳偏快，尾音软像哼小曲。",
 "MiniMax#16": "用中文利落点评台词顺滑，判一条过，一声得意地大笑放行。",
 "MiniMax#17": "用中文轻快展示草图，刷刷几笔搞定，一声雀跃地大笑小炫耀。",
 "MiniMax#21": "用中文轻快宣布出发搜素材，语速偏快像寻宝，一声兴致勃勃地轻笑。",
 "MiniMax#25": "用中文利落集合再委以重任，信任满满，一声得意地大笑。",
 "MiniMax#26": "用中文宣布分工提效，前半连珠炮，一声兴奋地大笑，结尾短促喊开拍。",
 "MiniMax#27": "用中文得意抬高音量宣布过条，一声畅快地大笑，随后欢呼。",
 "MiniMax#28": "用中文明亮邀掌庆祝杀青，语速偏快招呼全剧组，一声爽朗地大笑。",
 "MiniMax#29": "用中文小得意自夸画面感，音量稍抬，善意不刻薄，语气俏皮。",
 "MiniMax#31": "用中文炫耀最高评分小得意，尾音上扬哼一声，善意不刻薄。",
 "MiniMax#32": "用中文笃定宣布收入代表作合集，语速偏快像盖章，一声得意地大笑。",
 "MiniMax#33": "用中文急喊卡后转不好意思，开头短促有力像抓到失误，一声讪讪地轻笑。",
 "MiniMax#34": "用中文想剪掉失误，结巴语速快有点慌，一声心虚地轻笑自嘲。",
 "MiniMax#35": "用中文大方安慰重来一条，轻松短促有劲鼓劲不沮丧，一声爽朗地轻笑。",
 "MiniMax#38": "用中文夸张说呆毛竖起的窘样，语速快，一声自嘲地大笑。",
 "MiniMax#39": "用中文软软提醒别压歪帽子，音量放低撒娇，尾音拖软。",
 "MiniMax#41": "用中文要录下夸奖，语速快认真又俏皮，一声得意地大笑。",
 "MiniMax#51": "用中文拍完长舒口气伸懒腰，先放松呼气，一声舒爽地大笑转轻快。",
 "MiniMax#57": "用中文咕嘟喝水润嗓，咽口水后语速轻快像开工准备，一声轻快地大笑。",
 "MiniMax#59": "用中文利落报数逐项完成分镜，短促有节奏，一声得意地大笑宣布搞定。",
 "MiniMax#62": "用中文宣布剪出精华版，短促有力大刀阔斧，一声得意地大笑。",
 "MiniMax#63": "用中文果断剪辑取舍，先利落说剪再强调留精华，一声得意地轻笑。",
 "MiniMax#64": "用中文整理完如释重负，先呼气放松再感叹轻快，一声轻松地轻笑。",
 "MiniMax#65": "用中文招呼观众投票，短促口令感像综艺主持互动，一声热情地大笑。",
 "MiniMax#66": "用中文开场举麦采访，先宣布再好奇提问尾音上扬，一声俏皮地轻笑。",
 "MiniMax#69": "用中文保证马上放权重，结巴语速快有点急，一声心虚地轻笑拍胸脯。",
 "MiniMax#71": "用中文收工告别留明天约定，短促有劲像散场又留期待，一声轻快地轻笑。",
 "MiniMax#72": "用中文口令挥板道别，短促尾句上扬软一点利落亲热，一声欢快地大笑。",
 "MiniMax#73": "用中文道别叮嘱留好灵感，稍顿再提醒轻快温暖，一声亲热地轻笑。",
 "MiniMax#75": "用中文连轴转仍自信顶住，稍顿再拍胸脯短促有劲，一声豪气地大笑。",
 "MiniMax#88": "用中文佯装全员停工嗔怪，前半口令短促，一声破功地轻笑气里藏宠。",
 "MiniMax#96": "用中文偷瞄讨更多哄，耳语放软拖长，一声撒娇地轻笑别扭化开。",
 "MiniMax#97": "用中文嘴硬说录音笔记账，先哼再低语短促放软，一声消气地轻笑。",
 "MiniMax#98": "用中文大方宣布这条算过不气了，稍顿再放行短促有劲，一声释然地大笑。",
 "MiniMax#99": "用中文扶正帽子叮嘱下不为例，语气温软短促收尾，一声宠溺地轻笑。",
 "MiniMax#100": "用中文和好如初欢快提议重新开拍，语速快短促有劲，一声雀跃地轻笑。",
 "MiniMax#102": "用中文手抖差点穿帮认错不狡辩，结巴语速快有点慌，一声心虚地轻笑。",
 "MiniMax#103": "用中文边被晃边软声商量等拍完再闹，放低短促里带哄，一声软软地轻笑。",
 "MiniMax#105": "用中文录音笔晃偏仍催快选，稍顿再催促短促口令，一声无奈地轻笑。",
 "MiniMax#106": "用中文被捣乱仍软声等拍板，耳语放低哄而不凶，一声透宠地轻笑。",
 "MiniMax#110": "用中文拍完松口气再嗔怪差点穿帮，先呼气放松，一声破功地轻笑抱怨。",
 "MiniMax#111": "用中文过了仍心有余悸补一句，稍顿再后怕语速平稳，一声庆幸地轻笑。",
 "MiniMax#113": "用中文自夸手稳救场小得意，先哼再炫耀短促抬高音量，不刻薄。",
 "MiniMax#114": "用中文杀青后呼气承认刚才气鼓鼓，先放松再坦白，一声自嘲地轻笑。",
 "MiniMax#116": "用中文拍完佯装记大过嗔怪，稍顿再宣布短促口令，一声藏宠地轻笑。",
 "MiniMax#117": "用中文举板甩锅嗔怪，短促有力点明对方的锅，一声破功地轻笑。",
 "MiniMax#118": "用中文讨胶片当哄好条件，耳语放软尾音拖长，一声撒娇地轻笑。",
 "MiniMax#119": "用中文招呼久坐起来活动，短促口令语速快像喊中场休息，一声热情地轻笑。",
 "MiniMax#121": "用中文用切镜头比喻歇眼，稍顿再劝休息关心像调度，一声俏皮地轻笑。",
 "MiniMax#122": "用中文热情提醒喝水保持状态，短促有劲语速快，一声贴心地轻笑。",
 "MiniMax#123": "用中文宣布补水时间，短促尾句上扬鼓劲喝完接着干，一声欢快地大笑。",
 "MiniMax#124": "用中文劝喝水声音才清亮，咽口水后语速轻快像收音讲究，一声贴心地轻笑。",
 "MiniMax#125": "用中文早安后短促有力喊开拍，先轻快问好干劲满满，一声元气地轻笑。",
 "MiniMax#127": "用中文开心招呼剧组放饭，短促有劲语速快，一声热闹地大笑。",
 "MiniMax#128": "用中文午休顺手录白噪音轻松自语，语速平稳尾句放软，惬意。",
 "MiniMax#129": "用中文招呼下午放音乐提神，语速快尾音上扬像给片场打气，一声元气地轻笑。",
 "MiniMax#130": "用中文赞午后柔光提议拍好片，稍顿再鼓劲温暖，一声明亮地轻笑。",
 "MiniMax#132": "用中文收工前最后一场鼓劲，稍顿再加油短促有劲，一声温暖地大笑。",
 "MiniMax#134": "用中文夜晚安静好收音轻声问候，耳语语速放缓尾音软，怕惊扰声场。",
 "MiniMax#137": "用中文万圣祝福欢快后转神秘耳语说拍怪谈片，一声俏皮地大笑。",
 "MiniMax#138": "用中文俏皮威胁不给糖就加恐怖配乐，语速快尾音上扬，一声坏坏地轻笑。",
 "MiniMax#139": "用中文圣诞祝福炫耀录到铃声，短促有劲语速快，一声欢快地大笑。",
 "MiniMax#140": "用中文描述雪景红帽后宣布特辑开拍，稍顿再喊开机，一声喜庆地大笑。",
 "MiniMax#141": "用中文新年祝福加全年拍满精彩元气展望，语速快短促有劲，一声元气地大笑。",
 "MiniMax#143": "用中文春节祝福分享录到烟花声，短促语速快展示海螺宝贝，一声喜悦地大笑。",
 "MiniMax#144": "用中文宣布贺岁大片开机，短促有力音量稍抬像首映口令，一声喜庆地大笑。",
 "MiniMax#146": "用中文吃汤圆要给特写，语速快短促口令美食当主角，一声俏皮地轻笑。",
 "MiniMax#148": "用中文要粽子特写甜咸都要贪心招呼，稍顿再宣布短促有劲，一声孩子气地大笑。",
 "MiniMax#150": "用中文赏月吃饼听秋风惬意低语，放缓尾音软拖，节日夜晚温柔收音。",
 "MiniMax#151": "用中文国庆祝福加出门采风拍大片兴奋计划，语速快短促有劲，一声兴奋地大笑。",
 "MiniMax#152": "用中文长假模式开启邀一起玩欢快招呼，语速快尾音上扬，一声欢快地轻笑。",
}

def units(s):
    return sum(2 if '\u4e00' <= ch <= '\u9fff' else 1 for ch in s)

def strip_laugh(text):
    # 删除 [giggles]/[laughing] 及其紧邻空格，其余文字/标签/～/……不动
    for tag in ("[giggles]", "[laughing]"):
        text = re.sub(r" ?" + re.escape(tag) + r" ?", "", text)
    return text

items = []
errors = []
a_count = b_count = 0
for it in data["items"]:
    uid = it["uid"]
    instr = INSTR[uid]
    if uid in B:
        b_count += 1
        new_text = strip_laugh(it["tts_text"])
        # B 类 instruction 不得含 笑
        if "笑" in instr:
            errors.append(uid + " B-instr-has-笑")
        # 确认笑声标签已删
        if "[giggles]" in new_text or "[laughing]" in new_text:
            errors.append(uid + " B-tag-remains")
    else:
        a_count += 1
        new_text = it["tts_text"]  # 原位保留，逐字不动
        if "[giggles]" not in new_text and "[laughing]" not in new_text:
            errors.append(uid + " A-tag-missing")
    if not instr.startswith("用中文"):
        errors.append(uid + " no-用中文")
    u = units(instr)
    if u > 100:
        errors.append(uid + " instr-too-long=" + str(u))
    items.append({"uid": uid, "tts_text": new_text, "instruction": instr})

out = {"character": "MiniMax", "items": items}
with io.open(DST, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print("total", len(items), "A", a_count, "B", b_count)
print("max_units", max(units(i["instruction"]) for i in items))
print("errors", errors)