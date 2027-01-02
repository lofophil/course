"""What the AI roles are asked, and the checks of what they hand in. Files are relative to the folder of the day."""
import re, copy, hashlib
from collections import Counter
from core import *

FIELDS = ('politics', 'security', 'economy', 'nature', 'technology', 'health', 'society')
PARTS = ('news', 'causes', 'view', 'outlook')
CHARTS = ('time',)
LEAN = dict(strong='很可能', moderate='较可能', slight='有可能，但把握不大')
LENSES = dict(geopolitics='地缘政治：谁多了筹码，谁少了退路，下一步棋是什么', economy='经济账：谁付钱，谁受益，这笔账能撑多久', history='历史对照：和哪件往事最像，当时怎样收场，这次哪里不同',
              security='军事与安全：能力、代价和升级的门槛', law='法律与制度：规则怎样写，谁在绕开它，有没有办法追究', people='普通人的代价：谁在承受后果，声音有没有被听见', technology='技术与产业：什么被卡住，什么会被替代',
              doubt='拆解说法：各方说的和做的是否一致，数字从哪里来')


def both(x, most=None):
    return isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() and (not most or len(x[k]) <= most) for k in ('en', 'zh'))


def head(role, cfg, r, day):
    return '\n\n'.join([f'# 你的角色\n你是「{role["name"]}」（{role["id"]}），每日新闻流程 AI News 中的一名智能体。使命：{role["mission"]}',
                        '# 规则\n' + '\n'.join('- ' + x for x in cfg['rules']),
                        f'# 任务\n- 新闻日期：{date_of(day)}（统计到 {str(get(day, "collect.json", {}).get("end"))[:16]} UTC 为止的 {cfg["window_hours"]} 小时）\n{which(day)}- 当前工作目录就是当天的文件夹，所有路径相对此目录\n- 文件一律 UTF-8 JSON。字符串里的英文双引号要转义，中文引用用“”'] +
                       ([f'# Phil 对本角色的长期要求\n{n}'] if (n := settings().get('role_notes', {}).get(role['id'])) else []))


def which(day):
    """Which edition this is, and until when the one before it knew the news."""
    if not (name := label_of(day, 'zh')) or not (p := previous(day)):
        return f'- 本期：{name}\n' if name else ''
    return f'- 本期：{name}，每天早晚各一期。上一期是 {date_of(p[0])} {label_of(p[0], "zh")}，只知道 {p[1]:%Y-%m-%d %H:%M} UTC 以前的事。局势几小时就会变：写最新的情况，发现更新的报道时以它为准，不照抄上一期的说法\n'


def site(u):
    return re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', str(u))


def told(notes):
    return '\n\n# 需要处理的意见（逐条处理，其余保留，在原文件上改）\n' + '\n'.join(f'- 来自 {n["from"]}：{n["text"]}' for n in notes) if notes else ''


# ---------------------------------------------------------------- how it is said

SPOKEN = '''# 语言：像在毕业典礼上分享，用最简单的话
Phil 的要求：语气学哈佛、耶鲁这类大学毕业典礼上的演讲分享。一个人站在台上，真诚、从容，对着台下的人讲他看到了什么、想明白了什么。不是播报新闻。只学这种语气和讲法，不引用、不改写任何一篇真实的演讲，不模仿某位演讲者。
- **用最简单的口语。** 有平常的词就不用书面的词，有短的说法就不用长的。没看过新闻的人，听一遍就要听懂。
- **不翻译。** 很多新闻来自外文，中文稿和英文稿之间也有对应的内容，但两份稿子都不能从另一种语言直接翻过来。先弄懂这件事，把原文放到一边，再用这种语言从头讲一遍：句子怎么断、先说什么后说什么、用什么词，都按这种语言自己的习惯。两份稿子事实和意思一致就行，说法可以完全不同。
- 对着人说话，可以用“我”“你”“我们”（I, you, we）。
- 把每件新闻讲成一个小故事：发生了什么，为什么值得停下来想一想。前一句引出后一句，不是几条并列的消息。
- 结尾用一句大白话收住。不写要想一想才明白的警句、对仗和比喻。
- 可以问听众一个问题，再和他一起回答；把握不大就说“多半”“也有可能”。每次换一种说法，不要反复用同一句口头禅，也不要句句转折。“我觉得”（I think）在一件新闻里最多用一次，其余直接说判断，用“多半”“很可能”（probably, likely）表示把握。
- 耳朵只听一遍：换了人就重新说是谁，不用听不出指谁的“他”；月份和数量不连在一起，说“8月有13起”，不说“8月13起”。
- 数字只留最能说明问题的一两个，并说清它意味着什么。技术性的限定只要不影响结论就不说。
- 专有名词第一次出现时顺口解释一下是谁、是什么。拗口的外国人名，能用职务就用职务，例如“伊朗外长”。
- 引语用自己的话转述，最多留一句原话。
- 不说自己可能看错。“要是没有……，就是我看错了”“我也可能判断错”“那我就得重新想想”“if that doesn't happen, I'm wrong”“I could be wrong”“I'll think again”这类话一句都不要，中文英文、口播和文字卡都一样。说完判断，接着说下面看哪件事就行，例如“接下来就看哪国军队过了边境不走。”“Watch whether either army crosses and stays.”
- 真诚不等于煽情：不说教，不喊口号，不祝福，不说“未来属于你们”这类套话。涉及伤亡时语气平实。报道部分只讲事实和各方说法，感想放在评论里。'''

MANDARIN = '''# 中文怎么写：中国人平时说的普通话
- 按中国人讲事情的顺序：先说什么时候、在哪儿，再说谁干了什么，最后说结果。先说原因，再说结果。
- 一句话只说一件事，一般 10–28 个字。长句拆成几个短的小句，用逗号接着说。主语要清楚，换了人就说出来。
- 多用动词，少用抽象名词当主语。不说“压力在松动”，说“美国没那么逼它了”；不说“打击很可能又来”，说“过不了多久，多半还会再炸”。
- 不带外文腔：少用“被”，不用“对……进行……”“作为……”“当……的时候”“……之一”“其”“基于”“在……的情况下”“使得”；名词前面不堆两个以上的“的”；不把“据某某说”硬插在句子中间。
- 不用公文词和新闻腔：“据悉、旨在、予以、鉴于、截至、此举、均、亦、表示将”。也不用文言、网络流行语、方言和港台说法。
- 书面词换成平常话，意思不能变：“缴械”说“把武器交出来”，“反制”说“也加税还回去”，“违约”说“说话不算数、先动了手”，“当家”“看守”这类说法要让人一听就知道是“临时代管”。
- 连接用“其实、问题是、结果、所以、不过、后来、你想想、说白了”，不要每句都用“可”开头。“吧、呢、了”该用就用，不要堆。
- 读法对照（左边像翻译过来的，右边像中国人说的）：
  “炸弹换来一时安静，规矩才守得住。” → “炸一轮，能消停一阵子。想一直太平，还得坐下来把规矩谈好。”
  “怀疑一个理由，只用了两天；让压力停下来，恐怕要久得多。” → “这个理由站不站得住，两天就有人问了。可要让美国松手，还早着呢。”
  “停下的只是下令就能停的那部分。” → “能停的，都是一道命令就能停的。前线上，枪一直没停。”
  “有人坐上去，大国反而更拖得起。” → “反正有人先顶着，几个大国就更不着急了。”
- 写完一句问自己：跟朋友吃饭聊起这件事，我会这么说吗？不会，就重说。'''

AUSSIE = '''# 英文怎么写：澳大利亚人平时说的英语
- Write the way an Australian talks to people they know: relaxed, direct, friendly, a bit understated. Short, plain words. One idea to a sentence, mostly 8–18 words. Contractions all the way through (it's, don't, they've, that's).
- Say who did what, in that order. No stacked nouns (“refined copper import tariff hike”), no headline English (“Lai rebuts Trump”), no think-tank words (“leverage, escalation, broker a deal, signal, posture”). Say “push back”, “it gets worse”, “get them to agree”.
- No aphorisms or mirrored lines. Not “Bombs buy quiet; only rules keep it.” Say “Bombing might keep things quiet for a while. If you want it to last, someone has to agree on the rules.”
- Nothing that sounds translated. If a line follows the order of a Chinese or other foreign sentence, start it again from what happened.
- Australian spelling and words: defence, labour, centre, favour, organise, realise, program, aluminium, petrol, car maker, per cent (not percent). Never gotten, gasoline, fall for autumn, or “Monday” without “on”.
- Dates the Australian way: “the 15th of April”, “on Sunday”, “back in July last year”. Distances in kilometres or in plain words (“just off the coast of Florida”), not miles. Money in US dollars is “US dollars” the first time.
- Explain American things briefly, the way you would to someone in Brisbane: “Congress”, “the Secretary of State, who runs foreign policy”.
- Everyday turns are welcome when they fit: “a fair bit”, “have a look at”, “to be fair”, “that's the thing”, “no one's in a hurry”, “it's a big ask”. No cartoon Australian: no “G'day”, “mate”, “crikey”, “fair dinkum”, “strewth”.
- After each line ask: would someone say this over a cuppa or at a barbecue? If not, say it again.'''

LANGUAGE = '\n\n'.join((SPOKEN, MANDARIN, AUSSIE))

ORDER = dict(zh='一二三四五六七八九十', en=('first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth'))
COUNT = dict(zh=ORDER['zh'], en=('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'))
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
WEEK = dict(zh='一二三四五六日', en=('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'))


def greeting(day, cfg, n, kind):
    """The first words of every film, word for word as Phil fixed them: the channel, the date, how many stories. {lang: sentences}"""
    d = datetime.strptime(date_of(day), '%Y-%m-%d')
    nth = 'th' if 10 < d.day < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d.day % 10, 'th')
    fill = dict(zh=dict(year=d.year, month=d.month, day=d.day, week='星期' + WEEK['zh'][d.weekday()], count='两' if n == 2 else COUNT['zh'][n - 1]), en=dict(year=d.year, month=MONTHS[d.month - 1], day=f'{d.day}{nth}', week=WEEK['en'][d.weekday()], count=COUNT['en'][n - 1]))
    return {l: [t.format(channel=cfg['publishing']['youtube_channel'], **fill[l]) for t in cfg['telling']['opening'][kind][l]] for l in ('en', 'zh')}


def number(cfg, k, kind):
    """How the first sentence of story k (from 0) begins."""
    return {l: cfg['telling']['story'][kind][l].format(n=ORDER[l][k]) for l in ('en', 'zh')}


# The stories are written at the same time by different writers, and a listener hears them one after another. So each has its own way in.
WAYS = ('直接说出你的看法，再说为什么', '问听众一个他自己也会问的问题，然后马上回答', '从这件事里最小的一个细节说起，再引到看法', '先说大家最容易怎么想，再说你为什么不这么看', '说出两件放在一起很奇怪的事，再解释',
        '从一个当事人的处境说起：换作是他，会怎么选', '先说这件事里真正要紧的是哪一样东西', '从一次往事说起，再回到今天', '先说哪一点还没有定下来，再说哪一点已经很清楚', '先说接下来哪一天、哪一件事最关键，再倒回来讲道理')
DOUBTS = ('替反对的人把话说完整，再回答', '用一个听众会提出的疑问带出来', '说出对方手里最硬的一条理由，再回答', '说出对你的看法最不利的那个事实，再回答', '说“换一个人来讲，他会这样说”',
          '先承认反对的人哪里说得对', '说出听众心里多半会冒出来的那句“可是”，再回答', '拿一次结果相反的往事来提醒自己', '说“这里有一个漏洞”，再补上', '说“公平地讲”，把另一面摆出来')
STOCK = re.compile(r'我一直在想|我常常?在想|我反复在想|最有力的(?:反对|反驳|理由)|\bI (?:just |still )?keep (?:asking|coming back|thinking|wondering|returning)|\bbest (?:argument|case|point) against\b', re.I)

# Phil, 2027-01-01: no sentence in which the commentator says that they may turn out to be wrong. Only about oneself: "Trump got it wrong" is news.
UNSAY = re.compile(r'(?:我|我们|咱们|咱)(?:这回|这次|也|可能|也许|多半|就|是|真|的?判断|又|都|得|会|可){0,5}(?:看错|判断错|想错|说错|猜错|料错|弄错|错了|看走眼|想多了|说不准)|就是我[^，。！？]{0,4}错|证明我[^，。！？]{0,3}错|我[^，。！？]{0,6}(?:重新|再|得)(?:好好)?想(?:一)?想|我[^，。！？]{0,4}改(?:变)?(?:主意|看法)'
                   r"|\bI(?:['’](?:m|ve|d|ll)| am| was| will| would| might| may| could| can)?(?: have| be| well| also| just| probably)*(?: got| get)?(?: it| this| that)?(?: all)? (?:wrong|mistaken)\b|\bprove[sd]? me wrong|\bI(?:['’]ll| will|['’]d| would| might| may)?(?: have to| need to)? (?:think again|have another think|rethink|change my mind)", re.I)


def style():
    """Changes when the rules for the language change: then every script is written again."""
    return hashlib.sha1((LANGUAGE + json.dumps(config()['telling'], ensure_ascii=False, sort_keys=True) + repr((WAYS, DOUBTS, STOCK.pattern, UNSAY.pattern))).encode()).hexdigest()[:12]


JUDGED = '''- 对走势只作判断，不作预测：这是评论员根据往事和证据看出的方向，不是计算机算出来的结果。不出现概率、百分比的可能性，不说“我们预测、预计概率、forecast、we predict”。说法像“我觉得，更像是……”“照这个路子走下去，很可能……”“I think this is heading toward…”“my read is…”。把握大小用语气表达（很可能、多半、也有可能），并说清为什么。'''

AMERICAN = re.compile(r"\b(?:gotten|gasoline|colors?|defense|centers?|favors?|neighbors?|honor|labor|percent|aluminum|programme|(?:organ|real|recogn|critic|apolog|priorit)iz(?:e|es|ed|ing)|miles|G'day|mate|crikey|fair dinkum)\b")  # lower case only, so that names such as the Labor Party stay
STIFF = re.compile(r'使得|对此表示|被认为是|在[^，。]{2,12}的情况下|进行(?:了)?(?:打击|谈判|讨论|调查|攻击|投票|反制)|换言之|据悉|旨在|予以|鉴于|截至目前|值得注意的是|综上所述|与此同时|该国|该机构|此举|有鉴于此|不容忽视')
GUESS = re.compile(r'概率|几率|我们(?:的)?预[测计]|本频道预[测计]|[一二三四五六七八九]成(?:的)?(?:可能|把握)|百分之[^，。]{1,6}(?:的)?(?:可能|把握)|\d+\s*%\s*(?:的)?(?:可能|把握|机会)|\bprobabilit|\bour forecast|\b(?:we|I) (?:forecast|predict)|\bpercent (?:chance|likely|likelihood)|\d+\s*%\s*(?:chance|likely|likelihood)|\bodds of\b', re.I)


def tone(shots, judged):
    """What the program can hear itself: stiff words, a sentence without a breath, and a judgement dressed up as a calculation."""
    out = []
    for w, s in shots:
        text = [*(s.get('zh') or []), *(s.get('en') or []), *((s.get('head') or {}).values())] + [t for v in s.get('visuals') or [] if v.get('type') == 'card' for x in [v.get('title') or {}, *(v.get('lines') or [])] for t in (x.get('zh'), x.get('en')) if t]
        if bad := sorted({m[0] for t in s.get('zh') or [] for m in STIFF.finditer(t)}):
            out.append(f'{w}：“{"、".join(bad)}”是书面语，换成平时说的话')
        if bad := sorted({m[0] for t in [*(s.get('en') or []), *(x.get('en') for v in s.get('visuals') or [] if v.get('type') == 'card' for x in [v.get('title') or {}, *(v.get('lines') or [])]), (s.get('head') or {}).get('en')] for m in AMERICAN.finditer(str(t or ''))}):
            out.append(f'{w}：英文按澳大利亚的写法和说法，不用“{"、".join(bad)}”')
        if bad := sorted({m[0] for t in text for m in UNSAY.finditer(str(t))}):
            out.append(f'{w}：“{"、".join(bad)}”是说自己可能看错，Phil 不要这种话。删掉，只说判断，或说接下来看哪件事')
        if judged(s) and (bad := sorted({m[0] for t in text for m in GUESS.finditer(str(t))})):
            out.append(f'{w}：不要出现预测的数据或说法（{"、".join(bad)}），改成对走势的判断')
        if any('value' in x for v in s.get('visuals') or [] if v.get('type') == 'card' for x in v.get('lines') or []):
            out.append(f'{w}：card 不写 value，画面上不出现概率')
    return out


# ---------------------------------------------------------------- N8

def coverage(day):
    """What the search brought, short enough to be read: the media by continent and the most talked-about posts."""
    c, items, names = get(day, 'collect.json'), get(day, 'items.json'), sources()['countries']
    more, _ = __import__('collect').read_pages(day)
    out = [f'# 检索结果：{c["outlets"]} 家媒体，{c["items"]} 条', '各洲有新闻的媒体：' + '，'.join(f'{k} {n}' for k, n in c['continents'].items()), '没有读到的平台：' + ('、'.join(x['platform'] for x in c['social'] if not x['ok']) or '无')]
    for k in c['continents']:
        rows = [x for x in items if x['continent'] == k]
        step = max(len(rows) // 45, 1)
        out += [f'\n## {k}', *(f'- [{names[x["country"]]["en"]}] {x["title"][:110]}' for x in rows[::step][:45])]
    posts = [p for p in get(day, 'social.json', []) + more if p.get('text')]
    crowd = [p for p in posts if not p.get('voice')]
    out += ['\n## 社交媒体', *(f'- [{p["platform"]}] {p["text"][:120]}' for p in crowd[::max(len(crowd) // 90, 1)][:90])]
    said = [p for p in posts if p.get('voice')]
    for who, title in (('voice', '新闻大V（只是线索和观点）'), ('politician', '政治人物（当事一方的说法）'), ('business', '世界500强企业和CEO（企业一方的说法）')):
        rows = [p for p in said if p.get('who', 'voice') == who]
        out += [f'\n## {title}', *(f'- [{p["voice"]} · {p["platform"]}] {p["text"][:130]}' for p in rows[::max(len(rows) // 110, 1)][:110])]
    out += ['\n## 各国官方发布和世界500强企业发布（最前面是编号）', *__import__('official').digest(get(day, 'official.json', []), names)]
    (folder(day) / 'coverage.md').write_text('\n'.join(out), encoding='utf-8')


def collect(day, cfg):
    coverage(day)
    return f'''# 本步骤：检查今天的检索有没有漏
程序已经读完六大洲的媒体、Phil 登录的社交媒体、各平台的新闻大V和主要政治人物，各国政府、军队、央行、统计和卫生机构的官方发布，以及世界500强企业和 CEO 的发布，结果摘要在 coverage.md（只列出一部分）。找出可能影响世界、但在里面看不到或只有一两条的事，把它们补上。
- 先看哪个洲、哪个领域（政治、安全、经济、自然灾害、公共卫生、科技）明显偏少，再看社交媒体上在谈、媒体标题里却没有的大事。
- 再看两类线索：官方发布里有没有影响大、媒体却很少报道的决定、军事行动、经济数据或疫情；新闻大V和政治人物有没有同时在谈一件媒体标题里看不到的事。大V的话不是事实，要找到媒体或官方来源才能补。
- 从官方发布中挑出最值得总编辑和分析评论员看的 5–15 条，写进 official，只写编号和理由。例行的会见、贺电、招聘和宣传稿不挑。企业发布只挑影响行业、就业、供应链、价格、安全或国际关系的，例如大规模裁员、停产、并购、召回、网络攻击、重大投资和换帅；产品广告、获奖、促销和公益宣传不挑。今天没有官方发布就写空列表。
- 联网看两三个通讯社或国际媒体的今日要闻来对照。确定漏掉一件大事，就找 3–5 家不同媒体在过去 24 小时内的报道，逐个打开，写下原标题、网址和发布时间。程序会再打开核对，对不上的不收。
- 体育、娱乐和名人不写。已经有三家以上媒体报道的不用补。
- 没有漏就写空列表，不要凑数。最多 {cfg["limits"]["extra_searches"]} 件事。
写到 more.json：
{{"summary":"一句话：今天的检索覆盖得怎样，哪里薄弱","found":[{{"event":"事情的简短名称","title":"报道的原标题","url":"https://…","outlet":"媒体名","country":"两位国家代码，例如 FR","time":"带时区的发布时间，例如 2027-01-02T03:20:00Z","lang":"en"}}],"official":[{{"id":"官方发布的编号","why":"为什么重要，一句话"}}]}}'''


def collect_problems(day, cfg):
    d, known = get(day, 'more.json'), sources()['countries']
    if not isinstance(d, dict) or not str(d.get('summary') or '').strip() or not isinstance(d.get('found'), list):
        return ['more.json 要有 summary 和 found']
    ids = {x['id'] for x in get(day, 'official.json', [])}
    if not isinstance(d.get('official', []), list) or not all(isinstance(x, dict) and x.get('id') in ids and str(x.get('why') or '').strip() for x in d.get('official', [])) or len(d.get('official', [])) > 20:
        return ['official 最多 15 条，每条要有 coverage.md 中已有的编号 id 和 why']
    out = [f'第 {n} 条要有 event、title、https 开头的 url、outlet、country（两位代码）、time 和 lang' for n, x in enumerate(d['found'], 1)
           if not all(str(x.get(k) or '').strip() for k in ('event', 'title', 'outlet', 'time', 'lang')) or not re.match(r'https?://[^\s<>"]+$', str(x.get('url'))) or x.get('country') not in known]
    if len({x.get('event') for x in d['found']}) > cfg['limits']['extra_searches'] or len(d['found']) > 40:
        out.append(f'最多 {cfg["limits"]["extra_searches"]} 件事，每件 3–5 条')
    return out[:12]


# ---------------------------------------------------------------- N9

def cluster(day, cfg):
    brief(day)
    return '''# 本步骤：整理聚类，看清热度走势
程序按内容相近把今天的报道归成了候选事件，并数出每个候选过去 24 小时的热度走势，都在 candidates.md。程序只看文字相近，会把一件事拆成几个，也会把几件事混在一起。请你整理：
- 说的是同一件事的候选合并成一条 story。只是同一地区或同一话题、但不是同一件事的，不合并，写进 related。
- 一个候选里混了几件不同的事，或者根本不是新闻（节庆、汇总、广告），写进 mixed。
- 每个候选只能出现一次：在某条 story 的 candidates 里，或者在 mixed 里。全部候选都要有去处。
- trend 按 candidates.md 中的走势写：rising、steady 或 falling。why 说明这股热度从哪里来：是新进展，还是只在重复旧消息；近几个小时是不是社交媒体先热起来。
写到 clusters.json：
{"stories":[{"id":"s1","candidates":["c01","c05"],"name":{"en":"","zh":""},"trend":"rising","why":"一句话","related":["s4"]}],"mixed":[{"candidate":"c09","why":"一句话"}]}
按影响范围排序。'''


def cluster_problems(day, cfg):
    d, known = get(day, 'clusters.json'), [c['id'] for c in get(day, 'candidates.json')]
    if not isinstance(d, dict) or not isinstance(d.get('stories'), list) or not isinstance(d.get('mixed'), list):
        return ['clusters.json 要有 stories 和 mixed']
    used = [c for s in d['stories'] for c in s.get('candidates') or []] + [m.get('candidate') for m in d['mixed']]
    out = [f'第 {n} 条 story 要有 candidates、name（en 和 zh）、trend、why' for n, s in enumerate(d['stories'], 1) if not s.get('candidates') or not both(s.get('name')) or s.get('trend') not in ('rising', 'steady', 'falling') or not str(s.get('why') or '').strip()]
    if twice := sorted({str(c) for c in used if used.count(c) > 1}):
        out.append('重复出现：' + '、'.join(twice))
    if lost := [c for c in known if c not in used]:
        out.append('没有去处：' + '、'.join(lost))
    if odd := sorted({str(c) for c in used if c not in known}):
        out.append('没有这个候选：' + '、'.join(odd))
    return out


def network(day, cfg, e, notes):
    i = e['id']
    return f'''# 本步骤：画出一件大事的来龙去脉 —— {i} {e["title"]["zh"]}
程序会按 OmniDeck 的 Through time 图，把它从左到右画成网络：以前发生了什么，引出了什么，今天走到哪一步，最后一列是我们判断的走向。图在视频的评论部分出现，要让观众一眼看出推理为什么成立。你只决定图里有什么，大小、粗细、颜色和位置由程序计算。
只用 analysis/{i}.json 中已经核查过的内容，不加新的事实。写到 networks/{i}.json：
{{"id":"{i}",
"events":[{{"id":"n1","when":"YYYY、YYYY-MM 或 YYYY-MM-DD","title":{{"en":"不超过 32 字符","zh":"不超过 12 字"}},"rests_on":["P1"]}}],
"things":[{{"id":"t1","kind":"person|organization|place|topic","name":{{"en":"不超过 24 字符","zh":"不超过 8 字"}}}}],
"links":[{{"from":"n1","to":"n2","label":{{"en":"不超过 14 字符","zh":"不超过 5 字"}},"rests_on":["P1","E2"]}}],
"next":{{"title":{{"en":"判断的走向，不超过 40 字符","zh":"不超过 16 字"}},"from":["n5","n6"],"rests_on":["S4"]}},
"reading":{{"en":"看图时该说的一句话","zh":""}}}}
- events 5–8 个，按时间排开：至少 2 个来自 precedents（P），至少 1 个是这次的事（F 或 E）。一个节点只写一个动作，例如“美国连炸 13 晚”，不写评价。日期用 analysis 中写明的，只知道月份就写到月份。
- things 2–4 个：反复起作用的人物、机构、地点或因素，也就是把几件事串起来的那个东西。只和一个事件有关的不要放。
- links 6–12 条，方向是从因到果，或从先到后。每条都要能由 rests_on 中的 F、P、E 支持；只是先后、没有证据表明因果的，label 写“几天后”这类时间词，不写“导致”。
- 要突出推理的骨架：如果规律是“每次甲之后都会乙”，就让每一次的甲和乙都出现在图上，观众自己能看出来。
- next 的 title 是评论的走向判断，和 view.outlook 一致，不写概率；from 写最能说明它的 2–3 个节点。
- 每个节点至少有一条线。全图不超过 12 个节点，太多就看不清。''' + told(notes)


def network_problems(day, cfg, e):
    d, a, out = get(day, f'networks/{e["id"]}.json'), get(day, f'analysis/{e["id"]}.json'), []
    if not isinstance(d, dict) or not all(isinstance(d.get(k), list) for k in ('events', 'things', 'links')) or not isinstance(d.get('next'), dict):
        return [f'networks/{e["id"]}.json 要有 events、things、links、next']
    v = a.get('view') or {}
    known = {f'{k}{n}' for k, rows in (('F', a.get('facts')), ('P', v.get('precedents')), ('E', v.get('evidence')), ('S', v.get('reasoning'))) for n in range(1, len(rows or []) + 1)}
    refs = lambda x: isinstance(x.get('rests_on'), list) and x['rests_on'] and {str(r) for r in x['rests_on']} <= known
    ids = [x.get('id') for x in d['events'] + d['things']]
    if not 5 <= len(d['events']) <= 8 or not 2 <= len(d['things']) <= 4 or len(set(ids)) != len(ids):
        out.append('events 要有 5–8 个，things 要有 2–4 个，id 不能重复')
    for x in d['events']:
        if not both(x.get('title')) or len(x['title']['en']) > 40 or len(x['title']['zh']) > 15 or not re.fullmatch(r'\d{4}(-\d\d){0,2}', str(x.get('when'))) or str(x['when']) > day or not refs(x):
            out.append(f'events {x.get("id")}：when 要是不晚于今天的日期，title 要短（英文 32 字符、中文 12 字以内），rests_on 要写已有的 F、P、E 编号')
    if len({str(x.get('when')) for x in d['events']}) < 3:
        out.append('events 至少要有 3 个不同的时间，才看得出先后')
    kinds = [{str(r)[0] for r in x.get('rests_on') or []} for x in d['events']]
    if sum('P' in k for k in kinds) < 2 or not any(k & {'F', 'E'} for k in kinds):
        out.append('events 至少 2 个来自 P（往事），至少 1 个来自 F 或 E（这次的事）')
    for x in d['things']:
        if not both(x.get('name'), 30) or x.get('kind') not in ('person', 'organization', 'place', 'topic'):
            out.append(f'things {x.get("id")}：要有 kind 和简短的 name')
    for x in d['links']:
        if x.get('from') not in ids or x.get('to') not in ids or x.get('from') == x.get('to') or not refs(x) or x.get('label') and (not both(x['label']) or len(x['label']['en']) > 18 or len(x['label']['zh']) > 7):
            out.append(f'links {x.get("from")} → {x.get("to")}：两端要是已有的节点，label 要短，rests_on 要写已有的编号')
    if not 5 <= len(d['links']) <= 14:
        out.append('links 要有 6–12 条')
    n = d['next']
    if not both(n.get('title')) or len(n['title']['en']) > 50 or len(n['title']['zh']) > 20 or not isinstance(n.get('from'), list) or not 1 <= len(n['from']) <= 3 or not set(n['from']) <= set(ids) or not refs(n) or any(GUESS.search(t) for t in n['title'].values()):
        out.append('next 要有简短的 title（不写概率）、from（1–3 个节点）和 rests_on')
    if lone := [i for i in ids if not any(i in (l.get('from'), l.get('to')) for l in d['links'])]:
        out.append('没有连线的节点：' + '、'.join(map(str, lone)))
    if not both(d.get('reading')):
        out.append('reading 要有 en 和 zh')
    return out[:12]


# ---------------------------------------------------------------- N10

def footage(day, cfg, events, found=None, notes=()):
    """The words for the search of real pictures. found: what the first search brought for the events that still have too little."""
    ask = '\n'.join(f'- {e["id"]} {e["title"]["en"]}（{e["place"]["en"]}）：{e["summary"]["en"]}' + (f'\n  上一次用的词：{"、".join(e["footage"])}；只找到：{"；".join(found[e["id"]]) or "没有"}' if found else '') for e in events)
    return f'''# 本步骤：为大事选找素材的检索词
程序会用这些词在维基共享资源（Wikimedia Commons）找可以使用的真实视频和照片。{"第一次检索找到的太少，请换一批词。" if found else ""}
{ask}
写到 {"footage-2.json" if found else "footage.json"}：{{"{events[0]["id"]}":["…"]}}，每件大事一项，各 8–10 个英文检索词，最好用的在前。
- 每个词 1–3 个单词。素材库按文件名和说明匹配，词越短越容易找到。
- 先想观众该看到什么，再想摄影者会怎样给文件起名：当事人的姓名、地点、建筑、机构、船型、机型、武器型号、设备、常见场面（oil tanker、press briefing、flood rescue）。
- 前一半写和这件事直接有关的人和地点，后一半写能说明背景和往事的东西。
- 不写抽象概念（crisis、tension、economy），不写整句标题。{"不要重复上次用过的词，换成更宽的地点、上级机构、同类设备或当事国的城市。" if found else ""}''' + told(notes)


def footage_problems(day, events, name):
    d = get(day, name)
    if not isinstance(d, dict):
        return [f'{name} 要是一个对象']
    return [f'{e["id"]} 要有 6–10 个检索词，每个 1–4 个英文单词' for e in events if not isinstance(d.get(e['id']), list) or not 6 <= len(d[e['id']]) <= 10 or not all(isinstance(w, str) and re.fullmatch(r"[\w .'’&()/-]{2,50}", w) and len(w.split()) <= 4 for w in d[e['id']])]


# ---------------------------------------------------------------- N1

def brief(day):
    """The candidates as a short text; the full record stays in candidates.json."""
    out, names = [], sources()['countries']
    for c in get(day, 'candidates.json'):
        out.append(f'## {c["id"]} · {c["outlets"]} 家媒体，{c["countries"]} 国，洲 {"/".join(c["continents"])}，{c["reports"]} 条' + (f'（上一期之后新增 {c["fresh"]} 条）' if 'fresh' in c else '') + f'，走势 {(c.get("trend") or {}).get("state", "steady")}（近 6 小时 {(c.get("trend") or {}).get("last6", 0)} 条，前 6 小时 {(c.get("trend") or {}).get("before6", 0)} 条），社交 {"、".join(c["social"]) or "无"}，相近 {"、".join(c["close"]) or "无"}' + (f'。【检索员补充：{c["added"]}】' if c.get('added') else ''))
        out += [f'- [{names[s["country"]]["en"]} · {s["outlet"]}] {s["title"]} — {s["text"][:130]}' for s in c['samples'][:7]]
        out += [f'- （官方发布）[{names[s["country"]]["en"] if s["country"] in names else "International"} · {s["body"]}] {s["title"]}' for s in c.get('official') or []]
    rows = {x['id']: x for x in get(day, 'official.json', [])}
    if picked := [(rows[x['id']], x['why']) for x in (get(day, 'more.json', {}) or {}).get('official') or [] if x['id'] in rows]:
        out += ['\n## 检索员挑出的重要官方发布（不一定已经有候选）', *(f'- [{names[r["country"]]["en"] if r["country"] in names else "International"} · {r["body"]}] {r["title"]} — {why}' for r, why in picked)]
    (folder(day) / 'candidates.md').write_text('\n'.join(out), encoding='utf-8')


AGAIN = '''每天有两期，听众不想在同一天听两遍同样的话：
- 优先选上一期之后才发生的事。候选后面写着“上一期之后新增”多少条，样本也把最新的排在前面。
- 上一期讲过的事，只有之后出现了实质变化（新的决定、新的行动、数字大变、局势反转）才再选。这时 title 写新的变化，summary 第一句写明从上一期到现在变了什么。
- 只有新增报道、没有新变化的，不再选，在 left_out 写明“上一期已讲，没有新变化”。宁可少几件，也不重复。
'''


def select(day, cfg, notes):
    low, high = cfg['events']
    old = [f'- {date_of(d)}{label_of(d, "zh")}：' + '；'.join(e['title']['zh'] for e in ev['events']) for d in issues(day)[::-1][:5 if edition(day) else 3] if (ev := get(d, 'events.json'))]
    return f'''# 本步骤：选大事
读 clusters.json 和 candidates.md。clusters.json 是网络分析员整理好的事件（stories）和它们的热度走势，candidates.md 是每个候选的报道样本，按报道范围排序。选出 {low}–{high} 件影响世界的大事，写到 events.json。
- 看影响，不看热度：影响多少国家和人口、持续多久、能不能逆转。体育、娱乐、名人和节日内容不选，除非影响到政治、经济或公共安全。
- 每件大事的 candidates 照抄对应 story 的 candidates；你认为分得不对可以调整。mixed 中的候选一般不选。
- 候选下面的“官方发布”是政府、军队、央行或国际组织自己发的。正式的决定和数据比传闻更重要；但它是一方的说法，不增加报道它的媒体数。
- 标有【检索员补充】的候选报道少，是因为媒体没有注意到，不代表不重要。逐个判断影响：选它，或者在 left_out 写明为什么不选。疫情、核安全、饥荒和大规模伤亡要特别留意。
- 走势是参考：正在升温的事优先看有没有新进展，已经回落的事看影响是否还在扩大。
- 尽量覆盖不同的洲和领域，但不为了平衡而选小事。
- place 是事发地最准确的经纬度，地图会推近到这里。countries 写直接有关国家的两位代码，事发国在前。
- actors 是 2–6 个主要国家、机构或公众人物，kind 写 person、organization 或 place（国家写 place），also 写其他语言或简称中的常见写法，程序用它们在报道中计数。
- footage 写 4–6 个英文检索词作备用，写人物、地点和拍得到的东西，每个 1–3 个词；素材研究员会另外选词。
- search 是在社交媒体上检索用的短语。
''' + ('最近几天选过的（同一件事有重大进展才再选，并写明新在哪里）：\n' + '\n'.join(old) + '\n' + (AGAIN if edition(day) else '') if old else '') + f'''
格式：
{{"events":[{{"id":"e1","candidates":["c01","c02"],"title":{{"en":"不超过 60 字符","zh":"不超过 22 字"}},"summary":{{"en":"两句话","zh":"两句话"}},"why":{{"en":"为什么影响世界，一句话","zh":""}},"category":"{'|'.join(FIELDS)}","impact":{{"scope":1到5,"duration":1到5,"irreversible":1到5}},"place":{{"en":"Havana, Cuba","zh":"古巴哈瓦那","lat":23.1,"lon":-82.4,"countries":["CU","US"]}},"actors":[{{"en":"United States","zh":"美国","kind":"place","also":["US","EE.UU.","USA"]}}],"footage":["Havana skyline"],"search":{{"en":"Cuba strikes","zh":"古巴 空袭"}}}}],
"left_out":[{{"candidate":"c05","why":"没有选的主要候选和原因，一句话"}}]}}
events 按重要程度排序，id 依次为 e1、e2……''' + told(notes)


def select_problems(day, cfg):
    d, known, out = get(day, 'events.json'), {c['id'] for c in get(day, 'candidates.json')}, []
    ev = d.get('events') if isinstance(d, dict) else None
    if not isinstance(ev, list) or not cfg['events'][0] <= len(ev) <= cfg['events'][1]:
        return [f'events.json 要有 {cfg["events"][0]}–{cfg["events"][1]} 件大事']
    used, codes = [], sources()['countries']
    told_ = {c for e in ev for c in e.get('candidates') or []} | {x.get('candidate') for x in d.get('left_out') or [] if isinstance(x, dict) and str(x.get('why') or '').strip()}
    if quiet := [f'{c["id"]}（{c["added"]}）' for c in get(day, 'candidates.json') if c.get('added') and c['id'] not in told_]:
        out.append('检索员补充的候选没有交代，选它或在 left_out 写明原因：' + '、'.join(quiet))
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
    put(day, f'reports/{e["id"]}.json', dict(event=e, counted={k: m[k] for k in ('reports', 'outlets', 'countries', 'continents', 'languages', 'trend', 'influence', 'social')}, first=m['first'], reports=m['links'], official=m.get('official') or [], voices=m.get('voices') or [], posts=m['posts']))


def analyse(day, cfg, e, notes):
    facts_file(day, e)
    lens = options()['lens']
    chosen = f'（Phil 指定用 {lens}）' if lens in LENSES else ''
    return f'''# 本步骤：分析一件大事 —— {e["id"]} {e["title"]["zh"]}
先读 reports/{e["id"]}.json：各国媒体的报道、链接和程序算出的数字。再联网打开其中几篇主要报道，并查背景资料。至少核对来自两个不同国家的来源。社交媒体帖子（posts）只反映舆论，不能当作事实来源。
official 是政府、军队、央行、统计机构或国际组织自己的发布：涉及决定、法令、经济数据、疫情和军事行动时，先打开官方原文核对数字和日期，没有列出的就到官方网站上找。官方说的是它那一方的话：战果、伤亡、责任和动机要写明“某方称”，只有官方一方的说法不能写成 confirmed；争议各方都有官方发布时两边都看。
official 中 kind=company 是世界500强企业自己的发布，voices 中 who=business 是企业或它的 CEO 的账号：只证明企业这样说过。业绩、市场份额、产品效果和事故责任要写明“公司称”，并找监管文件、对手、工会或独立媒体核对；不写成投资建议。CEO 的姓名和职务以当天的报道为准。
voices 中 who=politician 是政治人物本人的账号：它能证明此人这样说过，用来写清各方立场，但所说的内容只是当事一方的说法，职务以当天的报道为准。who=voice 是新闻大V（记者、评论员、分析者）的说法：可以用来发现线索、找不同的解读和最有力的反对意见。采用谁的观点就写明是谁，并自己找证据；他们的话不能单独作为事实来源。
把结果写到 analysis/{e["id"]}.json：
{{"id":"{e["id"]}",
"facts":[{{"en":"一个可核对的事实，写明日期和数字","zh":"","sources":["https://…"],"status":"confirmed|single|disputed"}}],
"disputes":[{{"en":"各方说法不一致的地方，谁说了什么","zh":""}}],
"background":{{"en":"3–4 句","zh":""}},
"causes":{{"direct":[{{"en":"","zh":"","sources":["https://…"]}}],"deep":[{{"en":"","zh":"","sources":["https://…"]}}]}},
"effects":[{{"field":"{'|'.join(FIELDS)}","en":"已经出现或很可能出现的影响","zh":""}}],
"forecasts":[{{"field":"{'|'.join(FIELDS)}","until":"YYYY-MM-DD","leaning":"strong|moderate|slight","en":"对走势的判断，一句话，到时候能看出对错","zh":"","basis":{{"en":"依据：往事、事实、各方的动机，怎样推出来的","zh":""}},"signals":{{"en":"接下来观察什么","zh":""}},"against":{{"en":"什么情况会推翻它","zh":""}},"from":["S3"]}}],
"view":{{"lens":"{'|'.join(LENSES)}","claim":{{"en":"我们的观点，一句话，明确、可以被反驳","zh":""}},"evidence":[{{"en":"支持它的事实、数据或先例，并说明它怎样证明观点","zh":"","sources":["https://…"]}}],
 "precedents":[{{"when":"YYYY 或 YYYY-MM 或 YYYY-MM-DD","en":"过往的新闻或事实：当时发生了什么，后来结果怎样","zh":"","alike":{{"en":"和这次相同的关键条件","zh":""}},"differs":{{"en":"和这次不同的地方，会怎样改变结果","zh":""}},"sources":["https://…"]}}],
 "reasoning":[{{"en":"推理的一步：因为……，所以……","zh":"","rests_on":["F1","P1","E2","S1"]}}],
 "counter":{{"en":"最有力的反对意见，站在对方的角度写","zh":""}},"answer":{{"en":"为什么仍然这样判断，或者观点要打什么折扣","zh":""}},"outlook":{{"en":"据此判断事情会怎样发展，看哪一个转折点","zh":""}},"confidence":"low|medium|high"}}}}
- facts 4–8 条，按重要程度排列。status：confirmed = 两家以上独立媒体；single = 只有一家；disputed = 有争议。
- direct 是触发原因，deep 是长期结构性原因，各 1–3 条。区分“先后发生”和“因果”，不确定就写“可能”。
- forecasts 2–4 条，是对走势的判断，不是计算机的预测：到期日从一周到一年，领域要不同，按这件事的性质写政治格局、经济、安全或自然环境会往哪个方向走。leaning 是把握的大小，只在内部使用。任何文字里都不写概率、百分比的可能性，也不写“我们预测”；用“很可能”“多半”“也有可能”，并说清为什么。不写投资建议。
- view 是评论，不是摘要。先从下面的视角中试两三个，选出最能解释这件事的一个{chosen}：
{chr(10).join('  - ' + k + ' ' + v for k, v in LENSES.items())}
  写法像优秀的时事评论节目：从一个具体的问题切入，摆出数字和各方的动机，得出明确的判断。读者看完要知道你认为“真正的原因或后果是什么”，不要写“有待观察”“各有道理”。evidence 2–4 条，合计至少两家不同网站，要能证明观点，不是重复新闻。
  评论不能只列观点和数据，必须有下面两部分：
  · precedents 2–4 条：过往的新闻或事实，用来作论据。可以是同一件事更早的阶段，也可以是条件相近的历史事件。都要早于这件大事，写明日期、当时的经过和结果，并联网核对。选条件可比的，不选名气大的；也要找结果相反的先例，有就写进 precedents 或 counter，不能只挑对自己有利的。
  · reasoning 3–6 步：用证据的逻辑关系推出未来走向。每一步写清“因为什么，所以什么”，rests_on 写明它依靠哪几条：F = facts，P = precedents，E = evidence，S = 前面的步骤，编号从 1 开始。要写出中间的机制（谁会因此怎样做、为什么），不能从往事直接跳到结论。至少用到一条 P 和一条 F 或 E，最后一步得出事件的走向。
  forecasts 每条的 from 写明它由 reasoning 的哪一步得出，basis 说明把握从哪里来：几次往事中结果怎样，这次的不同之处让它更像还是更不像。往事太少就直说，不要写得过于肯定。outlook 用一两句话概括这条推理的结论，要和 forecasts 一致。
  不模仿某位真实评论员本人，不照搬别人的原话；观点来自别人时写明是谁。
- 中文和英文内容一致，各自自然通顺，不逐字翻译。view 和 forecasts 用平实的话写，像在跟人讲道理，不写公文。''' + told(notes)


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
        if not both(x) or not all(both(x.get(k)) for k in ('basis', 'signals', 'against')) or x.get('field') not in FIELDS or x.get('leaning') not in LEAN or not DATE.fullmatch(str(x.get('until'))) or x['until'] <= day:
            out.append(f'forecasts 第 {n} 条不完整，或到期日不在今天之后，或 leaning 不是 strong、moderate、slight')
    said = [t for x in [*p, *(x.get(k) or {} for x in p for k in ('basis', 'signals', 'against')), *((a.get('view') or {}).get(k) or {} for k in ('claim', 'answer', 'outlook')), *((a.get('view') or {}).get('reasoning') or [])] if isinstance(x, dict) for t in (x.get('en'), x.get('zh')) if t]
    if bad := sorted({m[0] for t in said for m in GUESS.finditer(str(t))}):
        out.append(f'评论和走势判断中不要出现预测的数据或说法（{"、".join(bad)}），改成“很可能”“多半”这类判断，并说清理由')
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
- forecasts 是对走势的判断：依据是否成立，把握（leaning）和措辞是否过头，到时候能否看出对错；有没有写成概率或计算出来的预测；有没有投资建议或对个人的指控。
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
- 自带大字幕或醒目台标的画面，它们会和我们的字幕、标签叠在一起
- 合影里有与这件事无关的知名人物：观众会以为他是当事一方。说商船时也不配军舰
- 政府、军方或政党剪辑的宣传短片（夹有口号大字、配乐或片头），它替一方说话。改用同一场合没有字幕的讲话或现场画面
'''


PROOF = '''- 每句话都能在 analysis/ 中找到依据，数字和日期一致。对走势只作判断，用“很可能”“多半”这类话，没有说成定论，也没有出现概率或“我们预测”。
- 争议内容写出了各方说法。报道部分语气中立；评论部分要让观众听得出这是本频道的观点，不要求它中立。
- 稿子是讲给人听的，故意写得口语、省去了次要的限定。这不是错误。只有会让观众得出错误结论的省略才算 major。提修改意见时给出顺口的改法，不要让句子变长、变得像公文。
- 有没有读起来不通顺、不像人说话的句子。有就写明是哪一句，算 minor；整段都像念公文是 major。
- 中英文的事实和意思一致。两份稿子是各自重新讲的，说法、顺序和详略不同不算问题，不要求逐句对应。
- 频道介绍、日期、件数，以及每件新闻第一句开头的“今天分享的第几件新闻”（Our first story …），是 Phil 的固定要求，不提意见。演讲式的“我”“你”和发问也是要求的语气，不算不中立；但报道部分的事实仍要准确。
'''


def proof(day, cfg, e):
    return f'''# 本步骤：核查一件大事的脚本和画面 —— {e["id"]} {e["title"]["zh"]}
核查 parts/{e["id"]}.json，对照 analysis/{e["id"]}.json、networks/{e["id"]}.json 和 picks/{e["id"]}.json。
''' + PROOF + f'''- 有 view 镜头，说清了观点、过往事实、推理和反对意见。只有观点和数据，没有往事及其结果，或没有说明怎样由证据推出走向，是 major。short 部分只讲新闻本身，没有分析和评论。
- 打开 networks/{e["id"]}-zh.png（画面里的来龙去脉图）：节点和连线能不能由 analysis 支持，有没有把先后画成因果；台词提到图的地方，说的和图上的一致。图上有错是 major，event 写 {e["id"]}，detail 以“图：”开头。没有媒体数量、报道条数这类统计。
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
    """Words and characters that the narrator says in at most 14 minutes: about 160 words or 280 characters a minute."""
    return 500 + 60 * n, min(2000, 1050 + 140 * n), 1100 + 110 * n, min(3700, 2100 + 260 * n)


FRAME = dict(en=200, zh=370)  # what opening, connection and closing take of it
SHORT = dict(en=365, zh=600)  # all stories of the short film together, without its opening


def share(n, k):
    """The length of event k of n: (least, most) English words and Chinese characters, for the full film and the short one. The first three get more."""
    w = [1.3 if n > 5 and i < 3 else 1 for i in range(n)]
    _, en, _, zh = full_length(n)
    a, b = (en - FRAME['en']) * w[k] / sum(w), (zh - FRAME['zh']) * w[k] / sum(w)
    return dict(full=(round(a * .65), round(a), round(b * .65), round(b)), short=(round(SHORT['en'] / n * .7), round(SHORT['en'] / n), round(SHORT['zh'] / n * .7), round(SHORT['zh'] / n)))


def place(day, e):
    ids = [x['id'] for x in get(day, 'events.json')['events']]
    return len(ids), ids.index(e['id'])


def script(day, cfg, e, notes):
    n, k = place(day, e)
    f, s, i, a, b = share(n, k)['full'], share(n, k)['short'], e['id'], number(cfg, k, 'full'), number(cfg, k, 'short')
    return f'''# 本步骤：写一件大事的稿子 —— {i} {e["title"]["zh"]}（今天第 {k + 1} 件，共 {n} 件）
依据 analysis/{i}.json（已核查）、networks/{i}.json（来龙去脉图）和 picks/{i}.json（影像编辑挑好的真实画面），写 parts/{i}.json。同一份稿子用于英文和中文视频：画面相同，配音和文字各用各的语言。其他大事、片头和片尾由别人写，不要寒暄。

中文和英文各讲各的，不要先写一种再翻成另一种。之后会有中文语言编辑和澳洲英语编辑各自再顺一遍，但你交出去的稿子就要是自然的口语。

''' + LANGUAGE + f'''

# 结构
**full**：完整版，英文合计 {f[0]}–{f[1]} 个单词，中文合计 {f[2]}–{f[3]} 个字，程序会检查。字数有限，宁可少说一件事，也要把留下的说清楚。依次是：
- news：出了什么事，1–2 个镜头，第一个画面用地图。**第一句是固定的开头**：中文必须以“{a["zh"]}”开始，英文必须以“{a["en"]}”开始，接着在同一句里说清这件新闻具体是什么，例如“{a["zh"]}是古巴：美国的情报部门，没有找到总统说的那些导弹。”“{a["en"]} takes us to Cuba, where …”。程序会检查
- causes：为什么会这样，1–2 个镜头
- view：评论，2–3 个镜头，约占一半。先亮明看法（用“我觉得”“在我看来”、“I think”“My read is”，让人听得出这是评论）；再讲一两件过往的事：什么时候、当时怎样、后来怎样、跟这次哪里不同；用证据之间的道理把它们连起来；最后说出最有力的反对意见，并回应。不能只摆观点和数字
- outlook：照这个道理，事情更可能往哪走，为什么，接下来看哪一件事，1 个镜头。不说“要是……就是我看错了”
- 今天的几件新闻由不同的人同时写，听的人一件接一件地听。为了不重样，你这一件这样开口：评论用“{WAYS[k % 10]}”的方式开始；反对意见用“{DOUBTS[k % 10]}”的方式带出来。这是讲法，不是要照念的句子。不用“我一直在想”“最有力的反对意见”“I keep coming back to”“the best argument against me”这几句套话，程序会退回。
''' + JUDGED + f'''
- 不说有多少家媒体、多少条报道，也不放这类图表。
- 来龙去脉图：view 或 outlook 中至少一个镜头用 {{"type":"chart","event":"{i}","chart":"time"}}，放在讲往事和道理的那几句上，单独占一个镜头或占这个镜头的大部分时间。图从左到右逐列出现，台词也按这个顺序讲，让人边看边听懂，例如“你看这条线：七月炸了十三晚，几天后船又被打；九月再来一次，还是一样。”networks 里的 reading 可以参考。图上的走向和台词要一致。
**short**：只讲新闻本身，不含分析和评论，1 个镜头（最多 2 个），英文合计 {s[0]}–{s[1]} 个单词，中文合计 {s[2]}–{s[3]} 个字。第一句中文以“{b["zh"]}”开始，英文以“{b["en"]}”开始，接着直接说出了什么事。part 都写 news。
**每个镜头**：en 和 zh 各是句子数组，句数相同，1–4 句；英文每句不超过 24 个单词，中文每句不超过 40 个字（字幕一次显示一句）。
**画面 visuals**：每个镜头 1–3 个，按先后对应各句，数量不超过句数（剪辑师会定每个画面从哪一句开始）。种类：
- {{"type":"map","event":"{i}"}}：程序绘制的地图，从世界推近到事发地
- {{"type":"clip","asset":"{i}a03","from":12.5}}：真实视频，只能用 picks 中的片段，from 在它的 from 和 to 之间，后面至少留 4 秒
- {{"type":"image","asset":"{i}a07"}}：picks 中的照片或卫星图
- {{"type":"chart","event":"{i}","chart":"time"}}：来龙去脉图，full 中用 1–2 次，short 不用
- {{"type":"card","title":{{"en":"","zh":""}},"lines":[{{"en":"不超过 60 字符","zh":"不超过 26 字"}}]}}：要点，最多 4 行，只写事实、数字和各方说法
真实素材优先于 card。picks 不是空的，full 和 short 就都要用到。同一素材在 full 中最多用 2 次。fresh=false 的素材程序会标“资料画面”。竖屏 short 会自动裁切，避免只靠画面边缘的内容。
格式：
{{"full":[{{"id":"{i}f1","event":"{i}","part":"{'|'.join(PARTS)}","head":{{"en":"屏幕标题，不超过 48 字符","zh":"不超过 18 字"}},"en":["…"],"zh":["…"],"visuals":[…]}}],"short":[{{"id":"{i}s1","event":"{i}","part":"news",…}}]}}
写完从头到尾念一遍，改掉不顺口、不像在台上分享的地方。

''' + PICTURES + told(notes)


def lengths(shots):
    return sum(len(x.split()) for s in shots for x in s.get('en') or []), sum(len(re.sub(r'\s', '', x)) for s in shots for x in s.get('zh') or [])


def shot_problems(s, w):
    out, en, zh = [], s.get('en'), s.get('zh')
    if not both(s.get('head')):
        out.append(f'{w}：head 要有 en 和 zh')
    if not isinstance(en, list) or not isinstance(zh, list) or len(en) != len(zh) or not 1 <= len(en) <= 4 or not all(isinstance(x, str) and x.strip() for x in en + zh):
        return out + [f'{w}：en 和 zh 要是句数相同的数组，1–4 句']
    if any(len(x.split()) > 28 for x in en) or any(len(x) > 48 for x in zh):
        out.append(f'{w}：有句子太长，一口气念不完。英文最多 28 个单词，中文最多 48 字，拆成两句')
    return out


def card_ok(x):
    return x.get('type') == 'card' and both(x.get('title')) and 1 <= len(x.get('lines') or []) <= 4 and all(both(l) for l in x['lines'])


def script_problems(day, cfg, e, f=None):
    i, out, used = e['id'], [], {}
    f = f or get(day, f'parts/{i}.json')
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
                if t in ('map', 'chart') and x.get('event') == i and (t == 'map' or x.get('chart') in CHARTS and kind == 'full') or card_ok(x):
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
        for l, t in number(cfg, k, kind).items():
            if not str((f[kind][0].get(l) or [''])[0]).startswith(t):
                out.append(f'{kind} 第 1 个镜头：{l} 的第一句必须以“{t}”开始，接着说清这件新闻具体是什么')
    for l, mark in (('zh', r'我|你|咱'), ('en', r"\b(?:I|you|we|us|our|your|my)\b")):
        if not any(re.search(mark, re.sub(r'^Our', '', x), re.I if l == 'en' else 0) for s in f['full'] for x in s.get(l) or []):
            out.append(f'full 的 {l} 没有一句是对着听众说的（我、你、我们），听起来像播报')
    for l, x in (('zh', '我觉得'), ('en', 'I think')):
        if (c := sum(t.count(x) for s in f['full'] for t in s.get(l) or [])) > 1:
            out.append(f'full 里“{x}”用了 {c} 次，最多 1 次，其余直接说判断')
    for kind in ('full', 'short'):
        for m, s in enumerate(f[kind], 1):
            if bad := sorted({x[0] for t in [*(s.get('zh') or []), *(s.get('en') or []), *(s.get('head') or {}).values()] for x in STOCK.finditer(str(t))}):
                out.append(f'{kind} 第 {m} 个镜头：“{"、".join(bad)}”是每件新闻都在用的套话，换一种说法')
    parts = [s.get('part') for s in f['full']]
    out += [f'full 缺少 {p}' for p in PARTS if p not in parts]
    if not any(x.get('chart') == 'time' for s in f['full'] if s.get('part') in ('view', 'outlook') for x in s.get('visuals') or []):
        out.append('view 或 outlook 中要有一个镜头用来龙去脉图（chart 为 time）')
    out += tone([(f'{kind} 第 {m} 个镜头', s) for kind in ('full', 'short') for m, s in enumerate(f[kind], 1)], lambda s: s.get('part') in ('view', 'outlook'))
    if [PARTS.index(p) for p in parts if p in PARTS] != sorted(PARTS.index(p) for p in parts if p in PARTS):
        out.append('full 的顺序要是 ' + '、'.join(PARTS))
    out += [f'素材 {x} 在 full 中用了 {used["full"].count(x)} 次，最多 2 次' for x in set(used.get('full', [])) if used['full'].count(x) > 2]
    return out[:20]


# ---------------------------------------------------------------- N13 Mandarin, N14 Australian English

EDITORS = dict(zh=('中文', MANDARIN), en=('英文', AUSSIE))


def shots_in(f, k):
    """The shots of a story, or of the frame (k: all)."""
    return [dict(f[x], id=x, part=x) for x in ('open', 'links', 'close')] if k == 'all' else [s for kind in ('full', 'short') for s in f.get(kind) or []]


def lines(f, k, lang):
    """One language of a script and nothing of the other, so that its editor cannot translate."""
    cards = lambda s: [v for v in s.get('visuals') or [] if v.get('type') == 'card']
    return dict(shots=[dict(id=s['id'], part=s['part'], head=s['head'][lang], say=list(s.get(lang) or []), cards=[dict(title=(v.get('title') or {}).get(lang) or '', lines=[x.get(lang) or '' for x in v.get('lines') or []]) for v in cards(s)],
                            pictures='、'.join(dict(map='地图', clip='视频', image='照片', chart='来龙去脉图', card='文字卡').get(v.get('type'), '') for v in s.get('visuals') or [])) for s in shots_in(f, k)])


def relined(f, k, lang, new):
    """The script with this language put in."""
    f, rows = copy.deepcopy(f), {s['id']: s for s in new['shots']}
    for i, s in [(x, f[x]) for x in ('open', 'links', 'close')] if k == 'all' else [(s['id'], s) for kind in ('full', 'short') for s in f[kind]]:
        s['head'][lang] = rows[i]['head']
        if s.get(lang):
            s[lang] = list(rows[i]['say'])
        for v, c in zip([v for v in s.get('visuals') or [] if v.get('type') == 'card'], rows[i]['cards']):
            v['title'][lang] = c['title']
            for x, t in zip(v['lines'], c['lines']):
                x[lang] = t
    return f


def language(day, cfg, k, lang, e=None, notes=()):
    name, guide = EDITORS[lang]
    path, much = f'langs/{k}-{lang}.json', ''
    if e:
        n, at = place(day, e)
        a, b, c, d = share(n, at)['full']
        a2, b2, c2, d2 = share(n, at)['short']
        first = [number(cfg, at, kind)[lang] for kind in ('full', 'short')]
        much = (f'- 长度：full（id 含 f）合计 {c}–{d} 个字，short（id 含 s）合计 {c2}–{d2} 个字。' if lang == 'zh' else f'- 长度：full（id 含 f）合计 {a}–{b} 个单词，short（id 含 s）合计 {a2}–{b2} 个单词。') + f'\n- full 的第一句必须以“{first[0]}”开始，short 的第一句必须以“{first[1]}”开始，这是 Phil 的固定要求，一个字都不改。后面接得上、说得顺就行。\n'
        much += '- “I reckon” 整件新闻最多用一次。\n' if lang == 'en' and at % 3 == 0 else '- 不用 “I reckon”，别的新闻会用。\n' if lang == 'en' else ''
    return f'''# 本步骤：{name}语言校正 —— {path}
{path} 里只有这一段稿子的{name}：say 是口播（字幕同文），head 是屏幕标题，cards 是文字卡上的字，pictures 是画面种类。编导已经定好讲哪些事实、配什么画面。你负责让它听起来像一个{"中国人在用普通话" if lang == "zh" else "澳大利亚人在用平时的英语"}讲给大家听。

做法：
1. 先从头读一遍，弄懂这件事。不清楚的地方看 {"analysis/" + k + ".json" if e else "events.json"}。
2. 把原来的句子放到一边，一个镜头一个镜头地用{name}重新讲。不要看另一种语言的稿子，也不要在原句上换几个词了事。原来就很自然的句子可以留下。
3. 写完从头到尾在心里念两遍。第一遍听顺不顺，第二遍听哪里还像翻译、像书面语、像新闻播报，改掉。
直接改 {path}，格式不变。

''' + SPOKEN + '\n\n' + guide + f'''

# 不能动的
- 镜头、每个镜头 say 的句数、cards 的张数和行数都不变，因为画面是按句子对的。一“句”里可以有两三个短小的句子；意思可以在同一个镜头的几句之间挪动。来龙去脉图那个镜头，仍按原来的先后讲。
- 事实、数字、日期、人名、谁说的，都不能变，不加新内容，不加新数字。“很可能”不能改成肯定，“据某某说”不能变成事实；一方的说法要听得出是谁说的。
- 每句中文不超过 40 个字，英文不超过 24 个单词。head 中文不超过 18 字、英文不超过 48 字符；文字卡每行中文不超过 26 字、英文不超过 60 字符。
''' + much + JUDGED + told(notes)


def figures(x):
    """Every number that is said or shown."""
    return {lang: Counter(n for t in _texts(x, lang) for n in re.findall(r'\d+(?:[.,]\d+)*', t)) for lang in ('en', 'zh')}


def _texts(x, lang):
    return [t for s in x for t in [*(s.get(lang) or []), (s.get('head') or {}).get(lang) or '', *((l.get(lang) or '') for v in s.get('visuals') or [] if v.get('type') == 'card' for l in [v.get('title') or {}, *(v.get('lines') or [])])]]


def language_problems(day, k, lang, draft, check):
    """The words may change, the film may not. check: what the whole script has to keep to, with this language put in."""
    new, was = get(day, f'langs/{k}-{lang}.json'), lines(draft, k, lang)
    bones = lambda d: [(s['id'], len(s['say']), [len(c['lines']) for c in s['cards']]) for s in d['shots']]
    try:
        if bones(new) != bones(was):
            return ['镜头、句数或文字卡的行数被改动了，只能改文字']
        words = [t for s in new['shots'] for t in [s['head'], *s['say'], *(x for c in s['cards'] for x in [c['title'], *c['lines']])]]
        if not all(isinstance(t, str) for t in words):
            return ['每一句都要是文字']
        f = relined(draft, k, lang, new)
    except (TypeError, KeyError, AttributeError):
        return [f'langs/{k}-{lang}.json 的格式变了，保持原来的 shots、id、head、say 和 cards']
    more = sorted(set(figures(shots_in(f, k))[lang]) - set(figures(shots_in(draft, k))[lang]))
    return ([f'多出了原来没有的数字：{"、".join(more)}'] if more else []) + check(f)


def respell(day, unsure):
    rows = '\n'.join(f'{n}. [{u["lang"]}] 原文：{u["text"]}\n   机器听到：{u["heard"]}' for n, u in enumerate(unsure, 1))
    return f'''# 本步骤：处理可能读错的配音
下面这些句子已经配好音，机器听写出来和原文不同。多半是人名、地名或缩写。逐句判断：
{rows}

写到 respell.json：{{"lines":[{{"n":1,"verdict":"fine|say","say":"给声音程序念的写法"}}]}}，每句一项。
- fine：只是听写程序不认识这个名字，念得应该没错。
- say：很可能真的念错或念糊了。写出换一种拼法、但听起来就是原文的句子：难念的英文名按读音拆写（Araghchi 写 Arahk-chee），缩写按字母分开，中文多音字换成同音字，数字写成念法。字幕仍用原文，所以 say 只管听起来对，不能改变意思，不能增减内容。'''


def respell_problems(day, unsure):
    d = get(day, 'respell.json')
    if not isinstance(d, dict) or not isinstance(d.get('lines'), list) or sorted(x.get('n') for x in d['lines'] if isinstance(x.get('n'), int)) != list(range(1, len(unsure) + 1)):
        return ['respell.json 的 lines 要每句一项，n 从 1 开始']
    return [f'第 {x["n"]} 句：verdict 要是 fine 或 say；say 的长度要和原文相近' for x in d['lines'] if x.get('verdict') not in ('fine', 'say') or x['verdict'] == 'say' and not 0.6 * len(unsure[x['n'] - 1]['text']) <= len(str(x.get('say') or '')) <= 1.7 * len(unsure[x['n'] - 1]['text']) + 12]


# ---------------------------------------------------------------- N12

def edited(film):
    return [(kind, s) for kind in ('full', 'short') for s in film[kind] if 1 < len(s['visuals']) <= len(s['en'])]


def edit_film(day, cfg, notes=()):
    film = get(day, 'film.json')
    shows = {}
    for e in get(day, 'events.json')['events']:
        for p in (get(day, f'picks/{e["id"]}.json') or {}).get('picks') or []:
            shows.setdefault(p['asset'], []).append(f'{p["from"]:.0f}–{p["to"]:.0f} 秒 {p["shows"]}')
    def seen(v):
        return dict(map='地图', card='文字卡：' + ((v.get('title') or {}).get('zh') or ''), chart='来龙去脉图' if v.get('chart') == 'time' else '网络图').get(v['type']) or f'{v["asset"]}{f" 从 {v.get("from")} 秒" if v["type"] == "clip" else ""}：' + '；'.join(shows.get(v['asset'], []))
    lines = []
    for kind, s in edited(film):
        lines += [f'\n## {s["id"]}（{len(s["en"])} 句，{len(s["visuals"])} 个画面）', *(f'第 {n} 句：{z}' for n, z in enumerate(s['zh'], 1)), *(f'画面 {n}：{seen(v)}' for n, v in enumerate(s['visuals'], 1))]
    (folder(day) / 'edit-brief.md').write_text('\n'.join(lines), encoding='utf-8')
    return '''# 本步骤：剪辑 —— 定每个画面从哪一句开始
读 edit-brief.md：每个有几个画面的镜头，列出它的句子和画面。画面要和正在说的那句话对上，不能平均分配时间。为每个镜头决定画面的先后和各自从第几句开始，写到 edit.json：
{"shots":[{"id":"e1f1","order":[1,2],"starts":[1,3]}]}
- order 是画面编号的先后，每个画面用一次。starts 与 order 一一对应，第一个必须是 1，后面依次变大，不超过句数。
- 说到人物时出现这个人，说到地点时出现地图或当地画面，说到数字时出现文字卡。
- 今天发生的事不能配以前的灾难或冲突画面；资料画面配讲背景和往事的句子。
- 来龙去脉图要给足时间：它是一列一列出现的，至少占两句，放在讲往事和道理的句子上。
- 每个镜头都要写。''' + told(notes)


def edit_problems(day):
    d, want = get(day, 'edit.json'), {s['id']: s for _, s in edited(get(day, 'film.json'))}
    if not isinstance(d, dict) or not isinstance(d.get('shots'), list):
        return ['edit.json 要有 shots']
    got = {x.get('id'): x for x in d['shots']}
    out = ['缺少镜头：' + '、'.join(sorted(set(want) - set(got)))] if set(want) - set(got) else []
    for i, s in want.items():
        x = got.get(i)
        if x and not (sorted(x.get('order') or []) == list(range(1, len(s['visuals']) + 1)) and isinstance(x.get('starts'), list) and len(x['starts']) == len(s['visuals']) and x['starts'][0] == 1 and all(isinstance(q, int) for q in x['starts']) and all(a < b for a, b in zip(x['starts'], x['starts'][1:])) and x['starts'][-1] <= len(s['en'])):
            out.append(f'{i}：order 要用到每个画面一次，starts 从 1 开始依次变大，不超过 {len(s["en"])}')
    return out[:15]


# ---------------------------------------------------------------- N6

POSTS = '''- 标题不超过 90 字符，说清最重要的事，不夸张。简介 2–4 句，像在跟朋友介绍这期讲什么；full 的简介说明含评论。不写媒体数量，不写概率，不说“预测”。频道名写 {channel}。来源、素材署名和 AI 说明由程序自动加上，不用写。tags 3–8 个。short 的 text 不超过 260 字符，含 2–4 个话题标签
'''


def frame(day, cfg, notes):
    n = len(get(day, 'events.json')['events'])
    return f'''# 本步骤：写开头、联系、结尾和发布文字
各件大事的稿子由编导同时在写，你不用等。依据 events.json、analysis/（已核查）和 metrics.json 的 network，写 frame.json：
- open：频道介绍、日期和“今天分享 {n} 件新闻”由程序按固定的话写在最前面，说完就直接开始第一件新闻，中间不加任何话。你只写 head：今天这一期的标题
- links：这几件事怎样连在一起，谁夹在中间，依据 metrics.json 的 network，说出观众自己不容易看到的那层关系。不念影响力的数字。英文 35–70 个单词，中文 65–140 个字。画面必须有 {{"type":"chart","chart":"clusters"}}：连在一起的事放在同一块，一块一块出现，台词按 network.groups 的顺序讲
- close：接下来最该盯住什么，你怎么看。不说自己可能看错。最后一句谢谢听众，并说{'今晚再见（see you this evening）' if edition(day) == 'am' else '明天早上再见（see you tomorrow morning）' if edition(day) else '明天再见'}。英文 30–65 个单词，中文 50–120 个字。画面用 card
- 每个镜头 en 和 zh 是句数相同的数组，1–4 句，英文每句不超过 24 个单词，中文每句不超过 40 个字。card：{{"type":"card","title":{{"en":"","zh":""}},"lines":[{{"en":"不超过 60 字符","zh":"不超过 26 字"}}]}}，最多 4 行
''' + JUDGED + f'''
- posts：full 和 short 各有 en、zh 的标题和简介
''' + POSTS.format(channel=cfg["publishing"]["youtube_channel"]) + f'''格式：
{{"open":{{"head":{{"en":"不超过 48 字符","zh":"不超过 18 字"}}}},"links":{{…}},"close":{{…}},
"posts":{{"full":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}},"short":{{"en":{{"title":"","text":"","tags":[]}},"zh":{{…}}}}}}}}

''' + LANGUAGE + told(notes)


def frame_problems(day, cfg, f=None):
    f, out, ev = f or get(day, 'frame.json'), [], [e['id'] for e in get(day, 'events.json')['events']]
    if not isinstance(f, dict) or not all(isinstance(f.get(k), dict) for k in ('open', 'links', 'close')):
        return ['frame.json 要有 open、links、close 和 posts']
    if not both(f['open'].get('head')) or f['open'].get('zh') or f['open'].get('en'):
        out.append('open 只写 head（en 和 zh）；频道介绍、日期和件数由程序写，后面不加话')
    for k, (words, chars) in dict(links=(80, 155), close=(75, 135)).items():
        s = f[k]
        out += shot_problems(s, k)
        a, b = lengths([s])
        if a > words or b > chars:
            out.append(f'{k} 太长：英文 {a} 个单词，中文 {b} 字')
        v = s.get('visuals') or []
        if not 1 <= len(v) <= 3 or not all(card_ok(x) or x.get('type') == 'map' and x.get('event') in ev or x.get('type') == 'chart' and x.get('chart') == 'clusters' for x in v):
            out.append(f'{k}：画面只能用 map、clusters 图或 card，1–3 个')
    if not any(x.get('chart') == 'clusters' for x in f['links'].get('visuals') or []):
        out.append('links 要用 clusters 图')
    return (out + tone([(k, f[k]) for k in ('open', 'links', 'close')], lambda s: True) + posts_problems(f.get('posts')))[:20]


def posts_problems(p):
    out, p = [], p if isinstance(p, dict) else {}
    for k in ('full', 'short'):
        for l in ('en', 'zh'):
            x = (p.get(k) or {}).get(l) or {}
            if not 5 <= len(str(x.get('title') or '')) <= 95 or not str(x.get('text') or '').strip() or not isinstance(x.get('tags'), list) or re.search(r'[<>]', str(x.get('title')) + str(x.get('text'))):
                out.append(f'posts.{k}.{l}：要有 title（最多 95 字符）、text、tags，不能含尖括号')
            elif k == 'short' and len(x['text']) > 300:
                out.append(f'posts.short.{l}：text 最多 300 字符')
            elif bad := sorted({m[0] for m in GUESS.finditer(x['title'] + x['text'])}):
                out.append(f'posts.{k}.{l}：不要出现 {"、".join(bad)}')
    return out


def posts(day, cfg, notes=()):
    return '''# 本步骤：发布前定稿 —— 标题、简介和标签
视频的稿子已经全部定稿（film.json），frame.json 里的 posts 是稿子写完以前拟的。对照定稿改好四份发布文字，写到 posts.json：
{"full":{"en":{"title":"","text":"","tags":[]},"zh":{…}},"short":{"en":{…},"zh":{…}}}
- 标题和简介只写视频里真的讲了的内容，事实和定稿一致；没有问题的保持原样。
- 中文标题和简介像中国人平时说的话，英文像澳大利亚人平时说的话，用最简单的词，互相不是翻译。英文用澳大利亚拼写。
- 标题让人一看就知道是什么事，值得点开，但不夸大，不把看法写成事实。
''' + POSTS.format(channel=cfg['publishing']['youtube_channel']) + told(notes)


def assemble(day):
    """The parts that were written side by side become one film."""
    f, parts = get(day, 'frame.json'), [get(day, f'parts/{e["id"]}.json') for e in get(day, 'events.json')['events']]
    own = lambda k: dict(f[k], id=k, event=None, part=k)
    n, cfg = len(parts), config()
    a, b = greeting(day, cfg, n, 'full'), greeting(day, cfg, n, 'short')
    list_ = [dict(type='agenda', title=dict(en=f'Today: {COUNT["en"][n - 1]} stories', zh=f'今天分享{COUNT["zh"][n - 1]}件新闻'), lines=[p['full'][0]['head'] for p in parts])]
    first = dict(own('open'), visuals=list_, **a)
    brief = dict(first, id='hello', **b)
    put(day, 'film.json', dict(full=[first, *(s for p in parts for s in p['full']), own('links'), own('close')], short=[brief, *(s for p in parts for s in p['short'])], posts=f['posts']))


# ---------------------------------------------------------------- N7

def screen(day, cfg):
    return f'''# 本步骤：审片
4 个视频已经合成。review/ 中有每个视频的截图（full-en-1.jpg 等，每个画面一张，左下角是镜头编号和秒数）和台词（full-en.txt 等，每行：开始秒数、镜头编号、大事、标题、台词）。用 Read 打开全部截图，对照台词逐个镜头看。
- 画面和正在说的内容是否相符，有没有误导；“拍摄于”“资料画面”的标注是否合理
- 标题、字幕、来源标注是否看得清，有没有互相遮挡、出框、乱码、错误换行
- 有没有黑屏、空白、明显变形、夹带宣传口号或别家台标大字的画面
- 地图地点、网络图的节点和连线是否和台词一致，图上的字是否看得清
- check.json 是程序量出的长度、响度和黑屏结果，发现异常就去看对应的画面
- 听起来像不像一个人在毕业典礼上真诚地分享（开场的频道介绍、日期、件数和每件新闻的“第几件”是固定要求，不提意见）：把 full-zh.txt 和 full-en.txt 从头念一遍，不通顺的句子写成 minor；中文有翻译腔、不像中国人平时说的话，或英文不像澳大利亚人平时说的话，也写出来并给出改法，整段像念公文写成 major
截图是缩小的，文字小属于正常；只有确实出错才提。
issues 的 event 写大事编号，片头、联系和片尾写 all；where 写视频名、秒数和镜头编号。
''' + PICTURES + '\n' + VERDICT.format(path='verdicts/screen.json')
