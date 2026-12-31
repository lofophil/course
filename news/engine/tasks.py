"""What the four AI roles are asked, and the checks of what they hand in. Files are relative to the folder of the day."""
import re
from core import *

FIELDS = ('politics', 'security', 'economy', 'nature', 'technology', 'health', 'society')
PARTS = ('open', 'news', 'sources', 'causes', 'forecast', 'close')
CHARTS = ('trend', 'sources', 'network')


def both(x, most=None):
    return isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() and (not most or len(x[k]) <= most) for k in ('en', 'zh'))


def head(role, cfg, r, day):
    return '\n\n'.join([f'# 你的角色\n你是「{role["name"]}」（{role["id"]}），每日新闻流程 AI News 中的一名智能体。使命：{role["mission"]}',
                        '# 规则\n' + '\n'.join('- ' + x for x in cfg['rules']),
                        f'# 任务\n- 新闻日期：{day}（统计到 {str(get(day, "collect.json", {}).get("end"))[:16]} UTC 为止的 {cfg["window_hours"]} 小时）\n- 当前工作目录就是当天的文件夹，所有路径相对此目录\n- 文件一律 UTF-8 JSON。字符串里的英文双引号要转义，中文引用用“”'] +
                       ([f'# Phil 对本角色的长期要求\n{n}'] if (n := settings().get('role_notes', {}).get(role['id'])) else []))


def told(notes):
    return '\n\n# 需要处理的意见（逐条处理，其余保留，在原文件上改）\n' + '\n'.join(f'- 来自 {n["from"]}：{n["text"]}' for n in notes) if notes else ''


# ---------------------------------------------------------------- N1

def brief(day):
    """The candidates as a short text; the full record stays in candidates.json."""
    out, names = [], sources()['countries']
    for c in get(day, 'candidates.json'):
        out.append(f'## {c["id"]} · {c["outlets"]} 家媒体，{c["countries"]} 国，洲 {"/".join(c["continents"])}，{c["reports"]} 条，近 6 小时增速 {c["speed"]}，社交 {"、".join(c["social"]) or "无"}，相近 {"、".join(c["close"]) or "无"}')
        out += [f'- [{names[s["country"]]["en"]} · {s["outlet"]}] {s["title"]} — {s["text"][:130]}' for s in c['samples'][:7]]
    (folder(day) / 'candidates.md').write_text('\n'.join(out), encoding='utf-8')


def select(day, cfg, notes):
    brief(day)
    low, high = cfg['events']
    old = [f'- {d}：' + '；'.join(e['title']['zh'] for e in ev['events']) for d in sorted((p.name for p in DAYS.iterdir() if p.is_dir() and p.name < day), reverse=True)[:3] if (ev := get(d, 'events.json'))]
    return f'''# 本步骤：选大事
读 candidates.md。它是程序从各国媒体的报道中归出的候选事件，按报道范围排序。选出 {low}–{high} 件影响世界的大事，写到 events.json。
- 看影响，不看热度：影响多少国家和人口、持续多久、能不能逆转。体育、娱乐、名人和节日内容不选，除非影响到政治、经济或公共安全。
- 同一件事的几个候选合并成一件，写进 candidates。内容混杂的候选不选。
- 尽量覆盖不同的洲和领域，但不为了平衡而选小事。
- place 是事发地最准确的经纬度，地图会推近到这里。countries 写直接有关国家的两位代码，事发国在前。
- actors 是 2–6 个主要国家、机构或公众人物，also 写其他语言或简称中的常见写法，程序用它们在报道中计数。
- footage 写 6–10 个英文检索词，用来在维基共享资源找真实的视频和照片，每个 1–3 个词，不写抽象概念。前一半是名称：地点、机构、设施、公众人物。后一半是拍得到的东西和场面，例如 F-35A、oil tanker、Patriot missile、BYD、UNIFIL、Kyiv attack、Houthi、migrants rescue。词越短越容易找到。
- search 是在社交媒体上检索用的短语。
''' + ('最近几天选过的（同一件事有重大进展才再选，并写明新在哪里）：\n' + '\n'.join(old) + '\n' if old else '') + f'''
格式：
{{"events":[{{"id":"e1","candidates":["c01","c02"],"title":{{"en":"不超过 60 字符","zh":"不超过 22 字"}},"summary":{{"en":"两句话","zh":"两句话"}},"why":{{"en":"为什么影响世界，一句话","zh":""}},"category":"{'|'.join(FIELDS)}","impact":{{"scope":1到5,"duration":1到5,"irreversible":1到5}},"place":{{"en":"Havana, Cuba","zh":"古巴哈瓦那","lat":23.1,"lon":-82.4,"countries":["CU","US"]}},"actors":[{{"en":"United States","zh":"美国","also":["US","EE.UU.","USA"]}}],"footage":["Havana skyline"],"search":{{"en":"Cuba strikes","zh":"古巴 空袭"}}}}],
"left_out":[{{"candidate":"c05","why":"没有选的主要候选和原因，一句话"}}]}}
events 按重要程度排序，id 依次为 e1、e2……''' + told(notes)


def select_problems(day, cfg):
    d, known, out = get(day, 'events.json'), {c['id'] for c in get(day, 'candidates.json')}, []
    ev = d.get('events') if isinstance(d, dict) else None
    if not isinstance(ev, list) or not cfg['events'][0] <= len(ev) <= cfg['events'][1]:
        return [f'events.json 要有 {cfg["events"][0]}–{cfg["events"][1]} 件大事']
    used, codes = [], sources()['countries']
    for n, e in enumerate(ev, 1):
        w = f'第 {n} 件'
        if e.get('id') != f'e{n}':
            out.append(f'{w}：id 要是 e{n}')
        if not e.get('candidates') or not set(e['candidates']) <= known:
            out.append(f'{w}：candidates 无效')
        used += e.get('candidates') or []
        if not both(e.get('title'), 90) or not both(e.get('summary')) or not both(e.get('why')):
            out.append(f'{w}：title、summary、why 都要有 en 和 zh')
        p = e.get('place') or {}
        if not both(p) or not all(isinstance(p.get(k), (int, float)) for k in ('lat', 'lon')) or not (-90 <= p['lat'] <= 90 and -180 <= p['lon'] <= 180):
            out.append(f'{w}：place 要有 en、zh、lat、lon')
        if not p.get('countries') or not set(p['countries']) <= set(codes):
            out.append(f'{w}：place.countries 要是两位国家代码')
        if not 1 <= len(e.get('actors') or []) <= 8 or not all(both(a) for a in e['actors']):
            out.append(f'{w}：actors 每项要有 en 和 zh')
        if e.get('category') not in FIELDS or not e.get('footage') or not both(e.get('search')):
            out.append(f'{w}：category、footage、search 不完整')
    if len(used) != len(set(used)):
        out.append('同一个候选不能属于两件大事')
    return out


# ---------------------------------------------------------------- N2

def facts_file(day, e):
    """The reports of one event with their links, for the analyst and the checker."""
    m = next(x for x in get(day, 'metrics.json')['events'] if x['id'] == e['id'])
    put(day, f'reports/{e["id"]}.json', dict(event=e, counted={k: m[k] for k in ('reports', 'outlets', 'countries', 'continents', 'languages', 'trend', 'influence', 'social')}, first=m['first'], reports=m['links'], posts=m['posts']))


def analyse(day, cfg, e, notes):
    facts_file(day, e)
    return f'''# 本步骤：分析一件大事 —— {e["id"]} {e["title"]["zh"]}
先读 reports/{e["id"]}.json：各国媒体的报道、链接和程序算出的数字。再联网打开其中几篇主要报道，并查背景资料。至少核对来自两个不同国家的来源。社交媒体帖子（posts）只反映舆论，不能当作事实来源。
把结果写到 analysis/{e["id"]}.json：
{{"id":"{e["id"]}",
"facts":[{{"en":"一个可核对的事实，写明日期和数字","zh":"","sources":["https://…"],"status":"confirmed|single|disputed"}}],
"disputes":[{{"en":"各方说法不一致的地方，谁说了什么","zh":""}}],
"background":{{"en":"3–4 句","zh":""}},
"causes":{{"direct":[{{"en":"","zh":"","sources":["https://…"]}}],"deep":[{{"en":"","zh":"","sources":["https://…"]}}]}},
"effects":[{{"field":"{'|'.join(FIELDS)}","en":"已经出现或很可能出现的影响","zh":""}}],
"forecasts":[{{"field":"{'|'.join(FIELDS)}","until":"YYYY-MM-DD","probability":5到95,"en":"到期时能判断对错的一句话","zh":"","basis":{{"en":"依据：历史先例、数据、各方的动机","zh":""}},"signals":{{"en":"接下来观察什么","zh":""}},"against":{{"en":"什么情况会推翻它","zh":""}}}}]}}
- facts 4–8 条，按重要程度排列。status：confirmed = 两家以上独立媒体；single = 只有一家；disputed = 有争议。
- direct 是触发原因，deep 是长期结构性原因，各 1–3 条。区分“先后发生”和“因果”，不确定就写“可能”。
- forecasts 2–4 条，到期日从一周到一年，领域要不同：按这件事的性质写政治格局、经济、安全或自然环境的走向。概率要符合先例，不要都写 60–70。不写投资建议。
- 中文和英文内容一致，各自自然通顺，不逐字翻译。''' + told(notes)


def analyse_problems(day, cfg, e):
    a, out = get(day, f'analysis/{e["id"]}.json'), []
    if not isinstance(a, dict):
        return [f'没有 analysis/{e["id"]}.json']
    link = lambda x: isinstance(x.get('sources'), list) and x['sources'] and all(re.match(r'https?://\S+$', str(u)) for u in x['sources'])
    f = a.get('facts') or []
    if not 3 <= len(f) <= 10 or not all(both(x) and link(x) and x.get('status') in ('confirmed', 'single', 'disputed') for x in f):
        out.append('facts 要有 4–8 条，每条含 en、zh、sources（链接）、status')
    if wrong := [n for n, x in enumerate(f, 1) if x.get('status') == 'confirmed' and len({re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', u) for u in x.get('sources') or []}) < 2]:
        out.append(f'facts 第 {"、".join(map(str, wrong))} 条写了 confirmed，但没有两家不同网站的来源')
    if not both(a.get('background')):
        out.append('background 要有 en 和 zh')
    c = a.get('causes') or {}
    if any(not c.get(k) or not all(both(x) and link(x) for x in c[k]) for k in ('direct', 'deep')):
        out.append('causes.direct 和 causes.deep 每条要有 en、zh、sources')
    if not a.get('effects') or not all(both(x) and x.get('field') in FIELDS for x in a['effects']):
        out.append('effects 每条要有 field、en、zh')
    p = a.get('forecasts') or []
    if not 2 <= len(p) <= 4:
        out.append('forecasts 要有 2–4 条')
    for n, x in enumerate(p, 1):
        if not both(x) or not all(both(x.get(k)) for k in ('basis', 'signals', 'against')) or x.get('field') not in FIELDS or not isinstance(x.get('probability'), (int, float)) or not 5 <= x['probability'] <= 95 or not DAY.fullmatch(str(x.get('until'))) or x['until'] <= day:
            out.append(f'forecasts 第 {n} 条不完整，或到期日不在今天之后，或概率不在 5–95')
    return out


# ---------------------------------------------------------------- N3

VERDICT = '''写到 {path}：
{{"verdict":"pass 或 revise","summary":"一句话结论","issues":[{{"event":"e1","severity":"blocker|major|minor","where":"哪个文件的哪一条","detail":"问题和修改要求"}}],"checked":["实际打开过的链接或文件"]}}
事实错误、来源不支持、偏袒、画面不属实是 major；会误导公众或伤害当事人的是 blocker；措辞是 minor。只有存在 blocker 或 major 时才判 revise。不修改被核查的文件。'''


def verify(day, cfg, only=None):
    ids = [e['id'] for e in get(day, 'events.json')['events'] if not only or e['id'] in only]
    return f'''# 本步骤：核查分析
核查 {"、".join(f"analysis/{i}.json" for i in ids)}，对照 reports/ 中同名的报道，并联网抽查。
- 每件事至少打开 2 个来源，核对最重要的事实、日期和数字，看来源是否真的支持。
- status 是否属实；有争议的地方有没有写出双方说法。
- 原因是否把先后当成因果。
- 预测到期时能否判断对错；依据是否成立；概率是否过高或过低；有没有投资建议或对个人的指控。
- 中英文内容是否一致。
''' + VERDICT.format(path='verdicts/analysis.json')


PICTURES = '''# 画面标准
这是用真实影像合成的新闻视频，不是文字幻灯片。开放许可的素材大多不是当天拍的，程序会在画面上醒目地标出“资料画面”和拍摄年月，观众看得到。
可以用（和正在说的内容对得上即可，不需要是当天拍的）：
- 句子提到的人物：其本人的公开活动或肖像
- 句子提到的地点、机构、建筑、港口、船型、武器型号、技术设备
- 句子提到的往事，或同一场冲突中更早的画面，配背景、前因后果的句子
不能用：
- 无关的人、地点或活动；把没有被指控的人或国家和坏事放在一起
- 内容像今天这件事的旧事件画面（爆炸、遇难者、上岸、记者会直播）配在“今天发生”的句子上。它可以配背景句
- 别处的灾难或战争；自带“LIVE”“BREAKING”字样的画面
- 政府、军方或政党剪辑的宣传短片（夹有口号大字、配乐或片头），它替一方说话。改用同一场合没有字幕的讲话或现场画面
'''


def proof(day, cfg):
    return f'''# 本步骤：核查脚本和画面
核查 film.json，对照 events.json、analysis/、metrics.json 和 assets.json。
- 每句话都能在 analysis/ 或 metrics.json 中找到依据，数字和日期一致；预测带概率或“可能”，没有说成定论。
- 争议内容写出了各方说法，语气中立。
- 用 Read 打开 thumbs/ 中脚本用到的素材缩略图，按下面的画面标准检查。只有违反“不能用”的才提意见，并说明换成哪个现有素材；不要仅仅因为素材拍得早就要求换成文字卡。
- 口语化的概括只要不改变意思就可以，不必要求每句写全所有限定条件；会让观众得出错误结论的才算 major。
- 中英文内容一致。short 部分只讲新闻本身，没有分析和预测。
- posts 的标题没有夸大，简介没有编造。
issues 的 event 写对应的大事编号，整体问题写 all。
''' + PICTURES + '\n' + VERDICT.format(path='verdicts/film.json')


def verdict_problems(day, name):
    v = get(day, f'verdicts/{name}.json')
    if not isinstance(v, dict) or v.get('verdict') not in ('pass', 'revise') or not isinstance(v.get('issues'), list):
        return [f'verdicts/{name}.json 要有 verdict（pass 或 revise）和 issues']
    if v['verdict'] == 'revise' and not any(i.get('severity') in ('blocker', 'major') for i in v['issues']):
        return ['判 revise 时至少要有一个 blocker 或 major 问题']
    return []


# ---------------------------------------------------------------- N4

def full_length(n):
    """Words and characters that Phil's voice reads in at most 14 minutes: about 137 words or 288 characters a minute, plus pauses."""
    return 500 + 60 * n, 1000 + 80 * n, 1100 + 110 * n, 2100 + 160 * n


def script(day, cfg, notes):
    v, ev = cfg['video'], get(day, 'events.json')['events']
    return f'''# 本步骤：写新闻视频脚本
依据 events.json、analysis/（已核查）、metrics.json（程序算出的数字）和 assets.json（可用的真实素材），写 film.json。它同时用于英文和中文视频：画面相同，配音和文字各用各的语言。
素材的缩略图在 thumbs/，选用之前用 Read 打开看，确认内容相符。真实视频优先于照片：每件大事只要有相符的视频，就至少用一段。视频的缩略图是 assets.json 中 seen 那一秒的画面，其他时间的画面没有人看过，所以 from 要写在 seen 之前 0–6 秒。

**full**：完整版，新闻加分析，{v["full_minutes"][0]}–{v["full_minutes"][1]} 分钟，英文合计 {full_length(len(ev))[0]}–{full_length(len(ev))[1]} 个单词，中文合计 {full_length(len(ev))[2]}–{full_length(len(ev))[3]} 个字，程序会检查。
- 第一个镜头 part=open：一句话说今天最重要的事，再说共有几件。最后一个镜头 part=close：提醒接下来观察什么，并说明预测是概率、不是定论。
- 每件大事依次有：news（发生了什么，1–3 个镜头，第一个用地图）、sources（媒体怎样报道：用 metrics.json 的数字说明热度走势、各洲关注度或各方说法，1 个镜头，配图表）、causes（前因后果，1–2 个镜头）、forecast（走向和概率，1 个镜头，配 card）。最重要的 2–3 件写得详细，其余简短，可以省去 sources。
- 至少有一个镜头用 network 图表，说明几件大事和主要角色怎样连在一起、谁处在中心。
**short**：只讲新闻本身，不含分析和预测，每件大事 1–2 个镜头。总长 {v["short_seconds"][0]}–{v["short_seconds"][1]} 秒：英文合计 290–350 个单词，中文合计 480–620 个字。第一句直接说新闻，不寒暄。
**每个镜头**：en 和 zh 各是句子数组，句数相同，1–4 句；一句一个意思，英文每句不超过 26 个单词，中文每句不超过 45 个字（字幕一次显示一句）。数字按正常写法。第一次出现的机构写全称。
**画面 visuals**：每个镜头 1–3 个，平均分配时间。种类：
- {{"type":"map","event":"e1"}}：程序绘制的地图，从世界推近到事发地
- {{"type":"clip","asset":"a03","from":0}}：真实视频，from 是起始秒，剩余长度至少 4 秒
- {{"type":"image","asset":"a07"}}：真实照片或卫星图
- {{"type":"chart","event":"e1","chart":"trend 或 sources 或 network"}}
- {{"type":"card","title":{{"en":"","zh":""}},"lines":[{{"en":"不超过 60 字符","zh":"不超过 26 字","value":35}}]}}：要点或预测，最多 4 行，value 是概率，没有就省略
用真实素材优先于 card。full 中至少七成的大事、short 中至少一半的大事要有真实视频或照片。card 只用于预测、数字和各方说法。同一素材整片最多用 2 次。asset 的 fresh=false 表示不是近期拍摄，只能配背景说明，程序会标“资料画面”。竖屏 short 会自动裁切，避免只靠画面边缘的内容。一个镜头的多个画面按先后平均分到各句，把画面放在它对应的那句话上。
**posts**：full 和 short 各有 en、zh 的标题和简介。标题不超过 90 字符，说清最重要的事，不夸张。简介 2–4 句；频道名写 {cfg["publishing"]["youtube_channel"]}。来源、素材署名和 AI 说明由程序自动加上，不用写。tags 3–8 个。short 的 text 不超过 260 字符，含 2–4 个话题标签。
格式：
{{"full":[{{"id":"f01","event":null,"part":"{'|'.join(PARTS)}","head":{{"en":"屏幕标题，不超过 48 字符","zh":"不超过 18 字"}},"en":["…"],"zh":["…"],"visuals":[…]}}],"short":[{{"id":"s01",…}}],
"posts":{{"full":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}},"short":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}}}}}}
写完用 Read 重新检查一遍。

''' + PICTURES + told(notes)


def script_problems(day, cfg):
    f, out = get(day, 'film.json'), []
    if not isinstance(f, dict) or not all(isinstance(f.get(k), list) and f[k] for k in ('full', 'short')):
        return ['film.json 要有 full 和 short 两组镜头']
    ev, assets, used = [e['id'] for e in get(day, 'events.json')['events']], {a['id']: a for a in get(day, 'assets.json', [])}, {}
    for kind in ('full', 'short'):
        if len({s.get('id') for s in f[kind]}) != len(f[kind]):
            out.append(f'{kind}：镜头 id 重复')
        for s in f[kind]:
            w = f'{kind} {s.get("id")}'
            if s.get('event') not in (None, *ev) or s.get('part') not in PARTS or not both(s.get('head')):
                out.append(f'{w}：event、part 或 head 无效')
            en, zh = s.get('en'), s.get('zh')
            if not isinstance(en, list) or not isinstance(zh, list) or len(en) != len(zh) or not 1 <= len(en) <= 4 or not all(isinstance(x, str) and x.strip() for x in en + zh):
                out.append(f'{w}：en 和 zh 要是句数相同的数组，1–4 句')
                continue
            if any(len(x.split()) > 32 for x in en) or any(len(x) > 60 for x in zh):
                out.append(f'{w}：有句子太长，英文最多 32 个单词，中文最多 60 字')
            if not 1 <= len(s.get('visuals') or []) <= 3:
                out.append(f'{w}：visuals 要有 1–3 个')
            for x in s.get('visuals') or []:
                t, a = x.get('type'), assets.get(x.get('asset'))
                if t == 'map' and x.get('event') in ev or t == 'chart' and x.get('chart') in CHARTS and (x.get('event') in ev or x['chart'] == 'network'):
                    continue
                if t == 'card' and both(x.get('title')) and 1 <= len(x.get('lines') or []) <= 4 and all(both(l) for l in x['lines']):
                    continue
                if t in ('clip', 'image') and a and a['kind'] == ('video' if t == 'clip' else 'image'):
                    if kind == 'full':
                        used[a['id']] = used.get(a['id'], 0) + 1
                    if t == 'clip' and a.get('seen') and not a['seen'] - 8 <= float(x.get('from') or 0) <= a['seen'] + 1:
                        out.append(f'{w}：{a["id"]} 只看过第 {a["seen"]} 秒的画面，from 要在它之前 0–6 秒')
                    if t == 'clip' and not 0 <= float(x.get('from') or 0) <= a['seconds'] - 3:
                        out.append(f'{w}：{a["id"]} 从 {x.get("from")} 秒开始，剩余不足 3 秒（全长 {a["seconds"]:.0f} 秒）')
                    continue
                out.append(f'{w}：画面无效 {json.dumps(x, ensure_ascii=False)[:120]}')
    full = {(s.get('event'), s.get('part')) for s in f['full']}
    out += [f'full：{e} 缺少 {p}' for e in ev for p in ('news', 'causes', 'forecast') if (e, p) not in full]
    out += [f'short：缺少 {e}' for e in ev if e not in {s.get('event') for s in f['short']}]
    out += [f'short {s["id"]}：只讲新闻本身，不能有 {s["part"]}' for s in f['short'] if s.get('part') in ('sources', 'causes', 'forecast')]
    out += [f'素材 {k} 用了 {n} 次，最多 2 次' for k, n in used.items() if n > 2]
    for kind, share in (('full', 0.7), ('short', 0.5)):
        real = {s.get('event') for s in f[kind] for x in s.get('visuals') or [] if x.get('type') in ('clip', 'image')} - {None}
        able = {a['event'] for a in assets.values() if a.get('event')} & set(ev)
        if len(real) < share * len(able):
            out.append(f'{kind}：只有 {len(real)} 件大事用了真实视频或照片，至少要 {-int(-share * len(able) // 1)} 件')
    if not any(x.get('chart') == 'network' for s in f['full'] for x in s.get('visuals') or []):
        out.append('full：至少一个镜头用 network 图表')
    words = sum(len(x.split()) for s in f['short'] for x in s.get('en') or [])
    chars = sum(len(re.sub(r'\s', '', x)) for s in f['short'] for x in s.get('zh') or [])
    if not 230 <= words <= 365 or not 380 <= chars <= 720:
        out.append(f'short 的长度不对：英文 {words} 个单词（要 290–350），中文 {chars} 字（要 480–620）')
    words = sum(len(x.split()) for s in f['full'] for x in s.get('en') or [])
    chars = sum(len(re.sub(r'\s', '', x)) for s in f['full'] for x in s.get('zh') or [])
    a, b, c, d = full_length(len(ev))
    if not a <= words <= b + 50 or not c <= chars <= d + 250:
        out.append(f'full 的长度不对：英文 {words} 个单词（要 {a}–{b}），中文 {chars} 字（要 {c}–{d}）')
    p = f.get('posts') or {}
    for k in ('full', 'short'):
        for l in ('en', 'zh'):
            x = (p.get(k) or {}).get(l) or {}
            if not 5 <= len(str(x.get('title') or '')) <= 95 or not str(x.get('text') or '').strip() or not isinstance(x.get('tags'), list) or re.search(r'[<>]', str(x.get('title')) + str(x.get('text'))):
                out.append(f'posts.{k}.{l}：要有 title（最多 95 字符）、text、tags，不能含尖括号')
            elif k == 'short' and len(x['text']) > 300:
                out.append(f'posts.short.{l}：text 最多 300 字符')
    return out[:25]
