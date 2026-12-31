"""What the seven AI roles are asked, and the checks of what they hand in. Files are relative to the folder of the day."""
import re
from core import *

FIELDS = ('politics', 'security', 'economy', 'nature', 'technology', 'health', 'society')
PARTS = ('news', 'sources', 'causes', 'view', 'forecast')
CHARTS = ('trend', 'sources')
LENSES = dict(geopolitics='地缘政治：谁多了筹码，谁少了退路，下一步棋是什么', economy='经济账：谁付钱，谁受益，这笔账能撑多久', history='历史对照：和哪件往事最像，当时怎样收场，这次哪里不同',
              security='军事与安全：能力、代价和升级的门槛', law='法律与制度：规则怎样写，谁在绕开它，有没有办法追究', people='普通人的代价：谁在承受后果，声音有没有被听见', technology='技术与产业：什么被卡住，什么会被替代',
              doubt='拆解说法：各方说的和做的是否一致，数字从哪里来')


def both(x, most=None):
    return isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() and (not most or len(x[k]) <= most) for k in ('en', 'zh'))


def head(role, cfg, r, day):
    return '\n\n'.join([f'# 你的角色\n你是「{role["name"]}」（{role["id"]}），每日新闻流程 AI News 中的一名智能体。使命：{role["mission"]}',
                        '# 规则\n' + '\n'.join('- ' + x for x in cfg['rules']),
                        f'# 任务\n- 新闻日期：{day}（统计到 {str(get(day, "collect.json", {}).get("end"))[:16]} UTC 为止的 {cfg["window_hours"]} 小时）\n- 当前工作目录就是当天的文件夹，所有路径相对此目录\n- 文件一律 UTF-8 JSON。字符串里的英文双引号要转义，中文引用用“”'] +
                       ([f'# Phil 对本角色的长期要求\n{n}'] if (n := settings().get('role_notes', {}).get(role['id'])) else []))


def site(u):
    return re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', str(u))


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
    lens = options()['lens']
    chosen = f'（Phil 指定用 {lens}）' if lens in LENSES else ''
    return f'''# 本步骤：分析一件大事 —— {e["id"]} {e["title"]["zh"]}
先读 reports/{e["id"]}.json：各国媒体的报道、链接和程序算出的数字。再联网打开其中几篇主要报道，并查背景资料。至少核对来自两个不同国家的来源。社交媒体帖子（posts）只反映舆论，不能当作事实来源。
把结果写到 analysis/{e["id"]}.json：
{{"id":"{e["id"]}",
"facts":[{{"en":"一个可核对的事实，写明日期和数字","zh":"","sources":["https://…"],"status":"confirmed|single|disputed"}}],
"disputes":[{{"en":"各方说法不一致的地方，谁说了什么","zh":""}}],
"background":{{"en":"3–4 句","zh":""}},
"causes":{{"direct":[{{"en":"","zh":"","sources":["https://…"]}}],"deep":[{{"en":"","zh":"","sources":["https://…"]}}]}},
"effects":[{{"field":"{'|'.join(FIELDS)}","en":"已经出现或很可能出现的影响","zh":""}}],
"forecasts":[{{"field":"{'|'.join(FIELDS)}","until":"YYYY-MM-DD","probability":5到95,"en":"到期时能判断对错的一句话","zh":"","basis":{{"en":"依据：历史先例、数据、各方的动机","zh":""}},"signals":{{"en":"接下来观察什么","zh":""}},"against":{{"en":"什么情况会推翻它","zh":""}},"from":["S3"]}}],
"view":{{"lens":"{'|'.join(LENSES)}","claim":{{"en":"我们的观点，一句话，明确、可以被反驳","zh":""}},"evidence":[{{"en":"支持它的事实、数据或先例，并说明它怎样证明观点","zh":"","sources":["https://…"]}}],
 "precedents":[{{"when":"YYYY 或 YYYY-MM 或 YYYY-MM-DD","en":"过往的新闻或事实：当时发生了什么，后来结果怎样","zh":"","alike":{{"en":"和这次相同的关键条件","zh":""}},"differs":{{"en":"和这次不同的地方，会怎样改变结果","zh":""}},"sources":["https://…"]}}],
 "reasoning":[{{"en":"推理的一步：因为……，所以……","zh":"","rests_on":["F1","P1","E2","S1"]}}],
 "counter":{{"en":"最有力的反对意见，站在对方的角度写","zh":""}},"answer":{{"en":"为什么仍然这样判断，或者观点要打什么折扣","zh":""}},"outlook":{{"en":"据此判断事情会怎样发展，看哪一个转折点","zh":""}},"confidence":"low|medium|high"}}}}
- facts 4–8 条，按重要程度排列。status：confirmed = 两家以上独立媒体；single = 只有一家；disputed = 有争议。
- direct 是触发原因，deep 是长期结构性原因，各 1–3 条。区分“先后发生”和“因果”，不确定就写“可能”。
- forecasts 2–4 条，到期日从一周到一年，领域要不同：按这件事的性质写政治格局、经济、安全或自然环境的走向。概率要符合先例，不要都写 60–70。不写投资建议。
- view 是评论，不是摘要。先从下面的视角中试两三个，选出最能解释这件事的一个{chosen}：
{chr(10).join('  - ' + k + ' ' + v for k, v in LENSES.items())}
  写法像优秀的时事评论节目：从一个具体的问题切入，摆出数字和各方的动机，得出明确的判断。读者看完要知道你认为“真正的原因或后果是什么”，不要写“有待观察”“各有道理”。evidence 2–4 条，合计至少两家不同网站，要能证明观点，不是重复新闻。
  评论不能只列观点和数据，必须有下面两部分：
  · precedents 2–4 条：过往的新闻或事实，用来作论据。可以是同一件事更早的阶段，也可以是条件相近的历史事件。都要早于这件大事，写明日期、当时的经过和结果，并联网核对。选条件可比的，不选名气大的；也要找结果相反的先例，有就写进 precedents 或 counter，不能只挑对自己有利的。
  · reasoning 3–6 步：用证据的逻辑关系推出未来走向。每一步写清“因为什么，所以什么”，rests_on 写明它依靠哪几条：F = facts，P = precedents，E = evidence，S = 前面的步骤，编号从 1 开始。要写出中间的机制（谁会因此怎样做、为什么），不能从往事直接跳到结论。至少用到一条 P 和一条 F 或 E，最后一步得出事件的走向。
  forecasts 每条的 from 写明它由 reasoning 的哪一步得出，basis 说明概率怎样定：先例中有几次是这个结果，这次的不同之处把概率调高还是调低。先例太少就说明，概率不要写得过于肯定。outlook 用一两句话概括这条推理的结论，要和 forecasts 一致。
  不模仿某位真实评论员本人，不照搬别人的原话；观点来自别人时写明是谁。
- 中文和英文内容一致，各自自然通顺，不逐字翻译。''' + told(notes)


def analyse_problems(day, cfg, e):
    a, out = get(day, f'analysis/{e["id"]}.json'), []
    if not isinstance(a, dict):
        return [f'没有 analysis/{e["id"]}.json']
    link = lambda x: isinstance(x.get('sources'), list) and x['sources'] and all(re.match(r'https?://\S+$', str(u)) for u in x['sources'])
    f = a.get('facts') or []
    if not 3 <= len(f) <= 10 or not all(both(x) and link(x) and x.get('status') in ('confirmed', 'single', 'disputed') for x in f):
        out.append('facts 要有 4–8 条，每条含 en、zh、sources（链接）、status')
    if wrong := [n for n, x in enumerate(f, 1) if x.get('status') == 'confirmed' and len({site(u) for u in x.get('sources') or []}) < 2]:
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
    v = a.get('view') or {}
    if not all(both(v.get(k)) for k in ('claim', 'counter', 'answer', 'outlook')) or v.get('lens') not in LENSES or v.get('confidence') not in ('low', 'medium', 'high'):
        out.append('view 要有 lens、claim、evidence、counter、answer、outlook、confidence')
    proof_ = v.get('evidence') or []
    if not 2 <= len(proof_) <= 5 or not all(both(x) and link(x) for x in proof_) or len({site(u) for x in proof_ for u in x.get('sources') or []}) < 2:
        out.append('view.evidence 要有 2–4 条，每条含 en、zh、sources（链接），合计至少两家不同网站')
    return out + argued(day, cfg, a)


def argued(day, cfg, a):
    """Phil's rule for the commentary: past news or facts as grounds, and a chain of steps from the evidence to what comes next."""
    v, out, (p1, p2), (s1, s2) = a.get('view') or {}, [], cfg['commentary']['precedents'], cfg['commentary']['steps']
    past, steps = v.get('precedents') or [], v.get('reasoning') or []
    link = lambda x: isinstance(x.get('sources'), list) and x['sources'] and all(re.match(r'https?://\S+$', str(u)) for u in x['sources'])
    if not p1 <= len(past) <= p2 or not all(both(x) and both(x.get('alike')) and both(x.get('differs')) and link(x) for x in past):
        out.append(f'view.precedents 要有 {p1}–{p2} 条过往的新闻或事实，每条含 when、en、zh、alike、differs、sources（链接）')
    if late := [n for n, x in enumerate(past, 1) if not re.fullmatch(r'\d{4}(-\d\d){0,2}', str(x.get('when'))) or not str(x['when']) < day[:len(str(x['when']))] and str(x['when']) != day[:7]]:
        out.append(f'view.precedents 第 {"、".join(map(str, late))} 条的 when 不是 YYYY、YYYY-MM 或 YYYY-MM-DD，或者不早于今天')
    known = {f'{k}{n}' for k, rows in (('F', a.get('facts')), ('P', past), ('E', v.get('evidence'))) for n in range(1, len(rows or []) + 1)}
    if not s1 <= len(steps) <= s2 or not all(both(x) for x in steps):
        out.append(f'view.reasoning 要有 {s1}–{s2} 步，每步含 en、zh、rests_on')
    used = set()
    for n, x in enumerate(steps, 1):
        on = x.get('rests_on') if isinstance(x.get('rests_on'), list) else []
        if not on or not {str(o) for o in on} <= known | {f'S{m}' for m in range(1, n)}:
            out.append(f'view.reasoning 第 {n} 步的 rests_on 要写已有的 F、P、E 编号，或前面的 S 编号')
        used |= {str(o) for o in on}
    if steps and not (any(u[0] == 'P' for u in used if u) and any(u[0] in 'FE' for u in used if u)):
        out.append('view.reasoning 至少要用到一条 P（往事）和一条 F 或 E（这次的事实或证据）')
    if lost := [n for n, x in enumerate(a.get('forecasts') or [], 1) if not isinstance(x.get('from'), list) or not x['from'] or not {str(o) for o in x['from']} <= {f'S{m}' for m in range(1, len(steps) + 1)}]:
        out.append(f'forecasts 第 {"、".join(map(str, lost))} 条的 from 要写明来自 reasoning 的哪一步，例如 ["S3"]')
    return out


# ---------------------------------------------------------------- N3

VERDICT = '''写到 {path}：
{{"verdict":"pass 或 revise","summary":"一句话结论","issues":[{{"event":"e1","severity":"blocker|major|minor","where":"哪个文件的哪一条","detail":"问题和修改要求"}}],"checked":["实际打开过的链接或文件"]}}
事实错误、来源不支持、偏袒、画面不属实是 major；会误导公众或伤害当事人的是 blocker；措辞是 minor。只有存在 blocker 或 major 时才判 revise。不修改被核查的文件。'''


def verify(day, cfg, e):
    return f'''# 本步骤：核查一件大事的分析和评论 —— {e["id"]} {e["title"]["zh"]}
核查 analysis/{e["id"]}.json，对照 reports/{e["id"]}.json，并联网抽查。
- 至少打开 2 个来源，核对最重要的事实、日期和数字，看来源是否真的支持。
- status 是否属实；有争议的地方有没有写出双方说法。
- 原因是否把先后当成因果。
- 预测到期时能否判断对错；依据是否成立；概率是否过高或过低；有没有投资建议或对个人的指控。
- view 是评论，允许有鲜明的观点，不要因为你不同意就退回。只查：证据是否真实、来源是否支持、证据能不能推出观点、有没有遗漏足以推翻它的事实、反对意见写得是否公允、走势判断和 forecasts 是否矛盾、有没有替某一方宣传。
- view.precedents：至少打开一条往事的来源，核对日期、经过和结果。往事是否真的可比，不同之处有没有说清，有没有漏掉结果相反的重要先例。往事不实或明显不可比是 major。
- view.reasoning：逐步检查。每一步能不能由 rests_on 中的内容得出，有没有跳步、循环论证，或把先后当成因果；每条预测是否真的由 from 写的那一步得出。推理断开、预测与推理无关是 major。
- 中英文内容是否一致。
''' + VERDICT.format(path=f'verdicts/analysis-{e["id"]}.json')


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


PROOF = '''- 每句话都能在 analysis/ 或 metrics.json 中找到依据，数字和日期一致；预测带概率或“可能”，没有说成定论。
- 争议内容写出了各方说法。报道部分语气中立；评论部分要让观众听得出这是本频道的观点，不要求它中立。
- 口语化的概括只要不改变意思就可以，不必要求每句写全所有限定条件；会让观众得出错误结论的才算 major。
- 中英文内容一致。
'''


def proof(day, cfg, e):
    return f'''# 本步骤：核查一件大事的脚本和画面 —— {e["id"]} {e["title"]["zh"]}
核查 parts/{e["id"]}.json，对照 analysis/{e["id"]}.json、metrics.json 和 picks/{e["id"]}.json。
''' + PROOF + f'''- 有 view 镜头，说清了观点、过往事实、推理和反对意见。只有观点和数据，没有往事及其结果，或没有说明怎样由证据推出走向，是 major。short 部分只讲新闻本身，没有分析、评论和预测。
- 用 Read 打开脚本用到的素材（strips/ 或 thumbs/ 中同名的图），按下面的画面标准检查。只有违反“不能用”的才提意见，并说明换成 picks 中哪一个；不要仅仅因为素材拍得早就要求换成文字卡。
''' + PICTURES + '\n' + VERDICT.format(path=f'verdicts/script-{e["id"]}.json')


def proof_frame(day, cfg):
    return '''# 本步骤：核查开头、联系、结尾和发布文字
核查 frame.json，对照 events.json、analysis/ 和 metrics.json。
''' + PROOF + '''- posts 的标题没有夸大，不把观点写成事实；简介没有编造。
issues 的 event 一律写 all。
''' + VERDICT.format(path='verdicts/script-frame.json')


def recheck(prompt, maker, path):
    """Cross-validation: the other platform goes over finished work and repairs it in place."""
    return f'''# 交叉验证
另一个 AI 平台（{dict(claude='Claude Code', codex='Codex')[maker]}）已经按下面的任务写好了 {path}。请你独立复核：对照任务逐条检查事实、逻辑和格式，需要时打开来源或图片。发现错误就直接在 {path} 上改正；没有错误就保持原样，不要为了改而改。

# 原来的任务
{prompt}'''


def verdict_problems(day, name):
    v = get(day, f'verdicts/{name}.json')
    if not isinstance(v, dict) or v.get('verdict') not in ('pass', 'revise') or not isinstance(v.get('issues'), list):
        return [f'verdicts/{name}.json 要有 verdict（pass 或 revise）和 issues']
    if v['verdict'] == 'revise' and not any(i.get('severity') in ('blocker', 'major') for i in v['issues']):
        return ['判 revise 时至少要有一个 blocker 或 major 问题']
    return []


# ---------------------------------------------------------------- N4

def pick(day, cfg, e, notes):
    a = get(day, f'analysis/{e["id"]}.json')
    return f'''# 本步骤：为一件大事挑选真实画面 —— {e["id"]} {e["title"]["zh"]}
{e["summary"]["zh"]}
assets/{e["id"]}.json 是找到的素材。视频有 strip=true 的，用 Read 打开 strips/<id>.jpg：整段视频按时间排列的小图，左上角是秒数。照片和没有 strip 的视频看 thumbs/<id>.jpg，视频的这张图是 seen 那一秒。逐个看过再选。
写到 picks/{e["id"]}.json：
{{"id":"{e["id"]}","picks":[{{"asset":"{e["id"]}a01","from":12.0,"to":24.0,"shows":"画面里看得到什么，一句话","use":"news|background|both","fits":"适合配哪类句子"}}],"note":"还缺什么画面，一句话"}}
- 最多 8 个，按好用的程度排序。视频写 from 和 to（秒），这一段要连续、清楚、至少 5 秒；没有 strip 的视频只能选 seen 前后 8 秒以内。照片的 from 和 to 写 0。
- 真实视频优先，近期的（fresh）优先。同一段视频可以选两个不同的片段。
- use=news 只给确实拍到这件事、或当事人和地点本身的画面；其他写 background。
- 没有合适的就写空列表，不要凑数。
''' + PICTURES + told(notes)


def pick_problems(day, cfg, e):
    p, assets, out = get(day, f'picks/{e["id"]}.json'), {a['id']: a for a in get(day, f'assets/{e["id"]}.json', [])}, []
    if not isinstance(p, dict) or not isinstance(p.get('picks'), list) or len(p['picks']) > 8:
        return [f'picks/{e["id"]}.json 要有 picks，最多 8 个']
    for n, x in enumerate(p['picks'], 1):
        a = assets.get(x.get('asset'))
        if not a or x.get('use') not in ('news', 'background', 'both') or not str(x.get('shows') or '').strip():
            out.append(f'第 {n} 个：asset、use 或 shows 无效')
        elif a['kind'] == 'video':
            b, c = float(x.get('from') or 0), float(x.get('to') or 0)
            if not (0 <= b and c - b >= 4 and c <= a['seconds'] + 0.5):
                out.append(f'第 {n} 个：{a["id"]} 的 from、to 无效，至少 5 秒，全长 {a["seconds"]:.0f} 秒')
            elif not a.get('strip') and a.get('seen') is not None and not (b >= a['seen'] - 9 and c <= a['seen'] + 9):
                out.append(f'第 {n} 个：{a["id"]} 只看过第 {a["seen"]} 秒，只能选前后 8 秒以内')
    return out


# ---------------------------------------------------------------- N5

def full_length(n):
    """Words and characters that Phil's voice reads in at most 14 minutes: about 137 words or 288 characters a minute, plus pauses."""
    return 500 + 60 * n, min(1800, 1000 + 130 * n), 1100 + 110 * n, min(3700, 2100 + 260 * n)


FRAME = dict(en=170, zh=330)  # what opening, connection and closing take of it


def share(n, k):
    """The length of event k of n: (least, most) English words and Chinese characters, for the full film and the short one. The first three get more."""
    w = [1.3 if n > 5 and i < 3 else 1 for i in range(n)]
    _, en, _, zh = full_length(n)
    a, b = (en - FRAME['en']) * w[k] / sum(w), (zh - FRAME['zh']) * w[k] / sum(w)
    return dict(full=(round(a * .65), round(a), round(b * .65), round(b)), short=(round(345 / n * .7), round(345 / n), round(600 / n * .7), round(600 / n)))


def place(day, e):
    ids = [x['id'] for x in get(day, 'events.json')['events']]
    return len(ids), ids.index(e['id'])


def script(day, cfg, e, notes):
    n, k = place(day, e)
    f, s, i = share(n, k)['full'], share(n, k)['short'], e['id']
    return f'''# 本步骤：写一件大事的新闻脚本 —— {i} {e["title"]["zh"]}（今天第 {k + 1} 件，共 {n} 件）
依据 analysis/{i}.json（已核查）、metrics.json 中 id 为 {i} 的数字和 picks/{i}.json（影像编辑挑好的真实画面），写 parts/{i}.json。同一份脚本用于英文和中文视频：画面相同，配音和文字各用各的语言。其他大事、片头和片尾由别人写，不要寒暄，不要提“第几件”。

**full**：完整版，英文合计 {f[0]}–{f[1]} 个单词，中文合计 {f[2]}–{f[3]} 个字，程序会检查。依次是：
- news：发生了什么，1–2 个镜头，第一个画面用地图
- sources：媒体怎样报道，用 metrics.json 的数字说明热度、各洲关注度，配图表。{"0–1 个镜头" if k < 3 else "这件事省略这一段"}
- causes：前因后果，1–2 个镜头
- view：评论，2–3 个镜头。用 analysis 的 view：先亮明观点（英文用 “Our view:”，中文用“我们认为”一类的说法，让观众知道这是评论）；接着讲一两件过往的新闻或事实（precedents），说出年月、当时的经过和结果，以及这次的不同；再按 reasoning 用“因为……所以……”把证据连起来，推出接下来的走向；最后说出最有力的反对意见和回应。不能只报观点和数字。要像评论员说话，不像念报告。view 和 forecast 合计约占 full 的一半，字数不够时先压缩 sources 和 causes
- forecast：接着 view 的推理说出走势：为什么会这样发展、概率多少、接下来看什么，1 个镜头，配 card
**short**：只讲新闻本身，不含分析、评论和预测，1 个镜头（最多 2 个），英文合计 {s[0]}–{s[1]} 个单词，中文合计 {s[2]}–{s[3]} 个字。第一句直接说新闻。part 都写 news。
**每个镜头**：en 和 zh 各是句子数组，句数相同，1–4 句；一句一个意思，英文每句不超过 26 个单词，中文每句不超过 45 个字（字幕一次显示一句）。第一次出现的机构写全称。
**画面 visuals**：每个镜头 1–3 个，平均分配时间，按先后对应各句。种类：
- {{"type":"map","event":"{i}"}}：程序绘制的地图，从世界推近到事发地
- {{"type":"clip","asset":"{i}a03","from":12.5}}：真实视频，只能用 picks 中的片段，from 在它的 from 和 to 之间，后面至少留 4 秒
- {{"type":"image","asset":"{i}a07"}}：picks 中的照片或卫星图
- {{"type":"chart","event":"{i}","chart":"trend 或 sources"}}
- {{"type":"card","title":{{"en":"","zh":""}},"lines":[{{"en":"不超过 60 字符","zh":"不超过 26 字","value":35}}]}}：要点或预测，最多 4 行，value 是概率，没有就省略
真实素材优先于 card。picks 不是空的，full 和 short 就都要用到。card 只用于观点、预测、数字和各方说法。同一素材在 full 中最多用 2 次。fresh=false 的素材程序会标“资料画面”。竖屏 short 会自动裁切，避免只靠画面边缘的内容。
格式：
{{"full":[{{"id":"{i}f1","event":"{i}","part":"{'|'.join(PARTS)}","head":{{"en":"屏幕标题，不超过 48 字符","zh":"不超过 18 字"}},"en":["…"],"zh":["…"],"visuals":[…]}}],"short":[{{"id":"{i}s1","event":"{i}","part":"news",…}}]}}
写完用 Read 重新检查一遍。

''' + PICTURES + told(notes)


def lengths(shots):
    return sum(len(x.split()) for s in shots for x in s.get('en') or []), sum(len(re.sub(r'\s', '', x)) for s in shots for x in s.get('zh') or [])


def shot_problems(s, w):
    out, en, zh = [], s.get('en'), s.get('zh')
    if not both(s.get('head')):
        out.append(f'{w}：head 要有 en 和 zh')
    if not isinstance(en, list) or not isinstance(zh, list) or len(en) != len(zh) or not 1 <= len(en) <= 4 or not all(isinstance(x, str) and x.strip() for x in en + zh):
        return out + [f'{w}：en 和 zh 要是句数相同的数组，1–4 句']
    if any(len(x.split()) > 32 for x in en) or any(len(x) > 60 for x in zh):
        out.append(f'{w}：有句子太长，英文最多 32 个单词，中文最多 60 字')
    return out


def card_ok(x):
    return x.get('type') == 'card' and both(x.get('title')) and 1 <= len(x.get('lines') or []) <= 4 and all(both(l) for l in x['lines'])


def script_problems(day, cfg, e):
    i, out, used = e['id'], [], {}
    f = get(day, f'parts/{i}.json')
    if not isinstance(f, dict) or not all(isinstance(f.get(k), list) and f[k] for k in ('full', 'short')):
        return [f'parts/{i}.json 要有 full 和 short 两组镜头']
    assets, picks = {a['id']: a for a in get(day, f'assets/{i}.json', []) or []}, (get(day, f'picks/{i}.json') or {}).get('picks') or []
    n, k = place(day, e)
    for kind in ('full', 'short'):
        for m, s in enumerate(f[kind], 1):
            w = f'{kind} 第 {m} 个镜头'
            if s.get('id') != f'{i}{kind[0]}{m}' or s.get('event') != i or s.get('part') not in (PARTS if kind == 'full' else ('news',)):
                out.append(f'{w}：id 要是 {i}{kind[0]}{m}，event 要是 {i}，part 要有效' + ('（short 只能是 news）' if kind == 'short' else ''))
            out += shot_problems(s, w)
            if not 1 <= len(s.get('visuals') or []) <= 3:
                out.append(f'{w}：visuals 要有 1–3 个')
            for x in s.get('visuals') or []:
                t, a = x.get('type'), assets.get(x.get('asset'))
                mine = [p for p in picks if p['asset'] == x.get('asset')]
                if t in ('map', 'chart') and x.get('event') == i and (t == 'map' or x.get('chart') in CHARTS) or card_ok(x):
                    continue
                if t in ('clip', 'image') and a and mine and a['kind'] == ('video' if t == 'clip' else 'image'):
                    used.setdefault(kind, []).append(a['id'])
                    if t == 'clip' and not any(p['from'] - 0.5 <= float(x.get('from') or 0) <= p['to'] - 3 for p in mine):
                        out.append(f'{w}：{a["id"]} 的 from 要在 ' + '、'.join(f'{p["from"]}–{p["to"] - 4:.1f}' for p in mine) + ' 秒之间')
                    continue
                out.append(f'{w}：画面无效，或不在 picks 中 {json.dumps(x, ensure_ascii=False)[:120]}')
        a, b, c, d = share(n, k)[kind]
        words, chars = lengths(f[kind])
        if not a * .93 <= words <= b * 1.05 or not c * .93 <= chars <= d * 1.05:
            out.append(f'{kind} 的长度不对：英文 {words} 个单词（要 {a}–{b}），中文 {chars} 字（要 {c}–{d}）')
        if picks and not used.get(kind):
            out.append(f'{kind} 没有用到 picks 中的真实画面')
    parts = [s.get('part') for s in f['full']]
    out += [f'full 缺少 {p}' for p in ('news', 'causes', 'view', 'forecast') if p not in parts]
    if [PARTS.index(p) for p in parts if p in PARTS] != sorted(PARTS.index(p) for p in parts if p in PARTS):
        out.append('full 的顺序要是 ' + '、'.join(PARTS))
    out += [f'素材 {x} 在 full 中用了 {used["full"].count(x)} 次，最多 2 次' for x in set(used.get('full', [])) if used['full'].count(x) > 2]
    return out[:20]


# ---------------------------------------------------------------- N6

def frame(day, cfg, notes):
    n = len(get(day, 'events.json')['events'])
    return f'''# 本步骤：写开头、联系、结尾和发布文字
各件大事的脚本由编导同时在写，你不用等。依据 events.json、analysis/（已核查）和 metrics.json，写 frame.json：
- open：一句话说今天最重要的事，再说今天有 {n} 件大事。英文 20–45 个单词，中文 40–90 个字。画面用第一件大事的地图 {{"type":"map","event":"…"}}
- links：几件大事和主要角色怎样连在一起，谁处在中心，依据 metrics.json 的 network。英文 35–70 个单词，中文 65–140 个字。画面必须有 {{"type":"chart","chart":"network"}}
- close：接下来最该观察什么，说明评论是本频道的观点，预测是概率、不是定论。英文 25–55 个单词，中文 45–100 个字。画面用 card
- 每个镜头 en 和 zh 是句数相同的数组，1–4 句，英文每句不超过 26 个单词，中文每句不超过 45 个字。card：{{"type":"card","title":{{"en":"","zh":""}},"lines":[{{"en":"不超过 60 字符","zh":"不超过 26 字"}}]}}，最多 4 行
- posts：full 和 short 各有 en、zh 的标题和简介。标题不超过 90 字符，说清最重要的事，不夸张。简介 2–4 句，full 的简介说明含评论；频道名写 {cfg["publishing"]["youtube_channel"]}。来源、素材署名和 AI 说明由程序自动加上，不用写。tags 3–8 个。short 的 text 不超过 260 字符，含 2–4 个话题标签
格式：
{{"open":{{"head":{{"en":"不超过 48 字符","zh":"不超过 18 字"}},"en":["…"],"zh":["…"],"visuals":[…]}},"links":{{…}},"close":{{…}},
"posts":{{"full":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}},"short":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}}}}}}''' + told(notes)


def frame_problems(day, cfg):
    f, out, ev = get(day, 'frame.json'), [], [e['id'] for e in get(day, 'events.json')['events']]
    if not isinstance(f, dict) or not all(isinstance(f.get(k), dict) for k in ('open', 'links', 'close')):
        return ['frame.json 要有 open、links、close 和 posts']
    for k, (words, chars) in dict(open=(50, 100), links=(80, 155), close=(62, 112)).items():
        s = f[k]
        out += shot_problems(s, k)
        a, b = lengths([s])
        if a > words or b > chars:
            out.append(f'{k} 太长：英文 {a} 个单词，中文 {b} 字')
        v = s.get('visuals') or []
        if not 1 <= len(v) <= 3 or not all(card_ok(x) or x.get('type') == 'map' and x.get('event') in ev or x.get('type') == 'chart' and x.get('chart') == 'network' for x in v):
            out.append(f'{k}：画面只能用 map、network 图表或 card，1–3 个')
    if not any(x.get('chart') == 'network' for x in f['links'].get('visuals') or []):
        out.append('links 要用 network 图表')
    p = f.get('posts') or {}
    for k in ('full', 'short'):
        for l in ('en', 'zh'):
            x = (p.get(k) or {}).get(l) or {}
            if not 5 <= len(str(x.get('title') or '')) <= 95 or not str(x.get('text') or '').strip() or not isinstance(x.get('tags'), list) or re.search(r'[<>]', str(x.get('title')) + str(x.get('text'))):
                out.append(f'posts.{k}.{l}：要有 title（最多 95 字符）、text、tags，不能含尖括号')
            elif k == 'short' and len(x['text']) > 300:
                out.append(f'posts.short.{l}：text 最多 300 字符')
    return out[:20]


def assemble(day):
    """The parts that were written side by side become one film."""
    f, parts = get(day, 'frame.json'), [get(day, f'parts/{e["id"]}.json') for e in get(day, 'events.json')['events']]
    own = lambda k: dict(f[k], id=k, event=None, part=k)
    put(day, 'film.json', dict(full=[own('open'), *(s for p in parts for s in p['full']), own('links'), own('close')], short=[s for p in parts for s in p['short']], posts=f['posts']))


# ---------------------------------------------------------------- N7

def screen(day, cfg):
    return f'''# 本步骤：审片
4 个视频已经合成。review/ 中有每个视频的截图（full-en-1.jpg 等，每个画面一张，左下角是镜头编号和秒数）和台词（full-en.txt 等，每行：开始秒数、镜头编号、大事、标题、台词）。用 Read 打开全部截图，对照台词逐个镜头看。
- 画面和正在说的内容是否相符，有没有误导；“拍摄于”“资料画面”的标注是否合理
- 标题、字幕、来源标注是否看得清，有没有互相遮挡、出框、乱码、错误换行
- 有没有黑屏、空白、明显变形、夹带宣传口号或别家台标大字的画面
- 地图地点、图表数字是否和台词一致
截图是缩小的，文字小属于正常；只有确实出错才提。
issues 的 event 写大事编号，片头、联系和片尾写 all；where 写视频名、秒数和镜头编号。
''' + PICTURES + '\n' + VERDICT.format(path='verdicts/screen.json')
