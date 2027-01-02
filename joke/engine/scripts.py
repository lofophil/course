"""AI Joke · the library of scripts: what may be used, what was used, what has happened in the family so far, and whether something
is too much like what was there before.

    library/<id>.json: {id, status: ready | used | dropped, day, script, scores, source, next: Phil wants it for the next episode}"""
import difflib
from core import *

STATUS = dict(ready='备用', used='已用', dropped='不用')
MINE = '你的点子'
CHINESE = re.compile(r'[\u3400-\u9fff]')
KEYS = ('kind', 'twist_kind', 'scene')  # what must change from one episode to the next
FIXED = ('lead', 'point_id', 'kind', 'twist_kind', 'scene', 'thread')  # what a writer may not change


def entries(*status):
    rows = [x for p in sorted(LIBRARY.glob('*.json')) if isinstance(x := read_json(p), dict) and x.get('script')] if LIBRARY.is_dir() else []
    return [x for x in rows if not status or x['status'] in status]


def entry(sid):
    if not re.fullmatch(r'[A-Za-z0-9-]{3,40}', str(sid or '')):
        raise ValueError('剧本编号无效')
    x = read_json(LIBRARY / f'{sid}.json')
    if not x:
        raise ValueError(f'剧本库里没有 {sid}')
    return x


def keep(sid, script, source, scores=None, status='ready', day=None):
    LIBRARY.mkdir(parents=True, exist_ok=True)
    write_json(LIBRARY / f'{sid}.json', dict(id=sid, status=status, day=day, source=source, added=now(), scores=scores, script=script))


def mark(sid, status, day=None):
    if status not in STATUS:
        raise ValueError('没有这种状态')
    with file_lock(LIBRARY / 'library.lock'):
        write_json(LIBRARY / f'{sid}.json', dict({k: v for k, v in entry(sid).items() if k != 'next'}, status=status, day=day))


def queued():
    """The script that Phil wants for the next episode, or None."""
    return next((x for x in entries('ready') if x.get('next')), None)


def queue(sid=None):
    """Only one script at a time is the next; without a number there is none."""
    with file_lock(LIBRARY / 'library.lock'):
        for x in entries():
            if bool(x.get('next')) != (x['id'] == sid):
                write_json(LIBRARY / f'{x["id"]}.json', dict({k: v for k, v in x.items() if k != 'next'}, **(dict(next=True) if x['id'] == sid else {})))


def origin(x):
    """Where a script came from, in a word or two for the window."""
    source = str(x.get('source') or '')
    return MINE if source.startswith(MINE) else '自动检索' if DATE.match(source) else '开发时写的'


def recent(day, n=None):
    """The last episodes before this one, newest first."""
    n = config()['episode']['rest'] if n is None else n
    return sorted((x for x in entries('used') if x.get('day') and x['day'][:10] <= day[:10] and x['day'] != day), key=lambda x: x['day'], reverse=True)[:n]


def number(day):
    """Which episode of the series this is."""
    return len(recent(day, 9999)) + 1


def lead_for(day):
    """Whoever has led least often of late; all four take turns."""
    past, names = [x['script'].get('lead') for x in recent(day, 8)], list(config('series')['people'])
    return min(names, key=lambda w: (past.count(w), -past.index(w) if w in past else -99))


def story(day, n=12):
    """What the viewers know: the last episodes, oldest first, and where every running story stands."""
    lines = config('series')['threads']
    last = [x for x in reversed(recent(day, 9999))]
    row = lambda k, x: f'第 {k} 集（{x["day"]}）：{x["script"].get("recap", "")}' + (f' 以后要记住：{x["script"]["change"]}' if x['script'].get('change') not in (None, '', '无') else '')
    told = [row(k, x) for k, x in enumerate(last, 1)]
    state = {k: [x['script']['change'] for x in last if x['script'].get('thread') == k and x['script'].get('change') not in (None, '', '无')] for k in lines}
    return dict(episodes=told[-n:], threads={k: dict(name=t['zh'], start=t['start'], goal=t['goal'], so_far=state[k][-4:] or ['还没有开始，观众还不知道']) for k, t in lines.items()})


def outdated(x):
    """A script of the library whose story has been overtaken: it moves a running story that has moved on since it was written."""
    s = x['script']
    later = [e for e in entries('used') if e['id'] != x['id'] and str(e.get('day') or '') >= str(x.get('added') or '')[:10] and e['script'].get('thread') == s.get('thread') and e['script'].get('change') not in (None, '', '无')]
    return bool(s.get('thread') and later)


def shots(script):
    return [s for c in script['chapters'] for s in c['shots']]


def spoken(y):
    return isinstance(y, str) or isinstance(y, dict) and 'text' in y


def said(shot):
    """The sentences of a shot as their English subtitles, without pauses."""
    return [x if isinstance(x, str) else x['text'] for x in shot['say'] if spoken(x)]


def silent(shot):
    return not any(spoken(y) for y in shot['say'])


def words(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower().replace('’', "'"))


def length(script):
    """Seconds, estimated from the words; the real voices are measured when Phil has chosen."""
    c, e, s = config()['voice'], config('voices')['pace'], 0.0
    for n, shot in enumerate(shots(script)):
        s += (c['lead'] if n else c['opening']) + c['tail']
        before = False
        for y in shot['say']:
            if not spoken(y):
                s += y['pause']
                before = False
                continue
            s += c['gap'] if before else 0
            before = True
            zh = isinstance(y, dict) and y.get('zh')
            k = e['zh'] * len(CHINESE.findall(y['zh'])) if zh else e['en'] * sum(map(len, words(y if isinstance(y, str) else y['text'])))
            s += e['start_zh' if zh else 'start'] + k / dict(slow=.88, fast=1.12).get(y.get('rate') if isinstance(y, dict) else None, 1)
    return round(s, 1)


def rested(script, day):
    """What the last episodes had: the same kind of joke, twist or place twice in a row, or a point of language that was used before."""
    out, last = [], [] if wish(day) else recent(day, config()['episode']['rest'])  # what is written for the library waits for its day
    for k, name, n in (('kind', '笑点类型', 2), ('twist_kind', '反转方式', 2), ('scene', '场景', 1)):
        for x in last[:n]:
            if script.get(k) and script[k] == x['script'].get(k):
                out.append(f'{name}「{script[k]}」在 {x["day"]} 刚用过')
    return out + [f'语言点「{script["point_id"]}」在 {x["day"]} 用过' for x in recent(day, 9999) if script.get('point_id') and script['point_id'] == x['script'].get('point_id')]


def alike(a, b):
    """Why two scripts are too much alike, or None. The same subject is allowed; lines, course and point are not."""
    la, lb = [' '.join(words(t)) for s in shots(a) for t in said(s)], [' '.join(words(t)) for s in shots(b) for t in said(s)]
    long = lambda rows: {x for x in rows if len(x.split()) >= 4}
    near = [x for x in long(la) if any(x == y or difflib.SequenceMatcher(None, x, y).ratio() > .88 for y in long(lb))]
    if len(near) >= 2:
        return '有几句台词相同：' + '；'.join(near[:3])
    grams = lambda rows: {tuple(w[i:i + 4]) for w in [' '.join(rows).split()] for i in range(len(w) - 3)}
    ga, gb = grams(la), grams(lb)
    if ga and gb and len(ga & gb) / min(len(ga), len(gb)) > .15:
        return '大段台词相似'
    if a.get('point_id') and a.get('point_id') == b.get('point_id'):
        return f'语言点（{a["point_id"]}）相同'


def repeats(script, others=(), own=None):
    """Compared with every script in the library, whatever became of it, and with the others of the day. own: scripts, or days,
    whose earlier versions do not count."""
    own = [own] if isinstance(own, str) else [o for o in own or () if o]
    rows = [(f'剧本库 {x["id"]}', x['script']) for x in entries() if x['id'] not in own and not any(x['id'].startswith(o + '-i') for o in own)] + list(others)
    return [f'和{name}雷同：{why}' for name, x in rows if (why := alike(script, x))]


def fault(y):
    """What is wrong with one item of `say`, or None."""
    if isinstance(y, str):
        return None if words(y) and not CHINESE.search(y) else '英文句子写法不对，中文台词要写成 {"zh": "中文", "text": "英文字幕"}'
    if not isinstance(y, dict):
        return '只能是句子或停顿'
    if set(y) == {'pause'}:
        a, b = config()['episode']['pause']
        return None if isinstance(y['pause'], (int, float)) and a <= y['pause'] <= b else f'停顿要在 {a}–{b} 秒之间'
    if not isinstance(y.get('text'), str) or not words(y['text']) or CHINESE.search(y['text']):
        return 'text 是英文字幕'
    if not set(y) <= {'text', 'zh', 'read', 'rate', 'rise'} or y.get('rate') not in (None, 'slow', 'normal', 'fast') or not isinstance(y.get('rise', 0), (int, float)) or not 0 <= y.get('rise', 0) <= 9:
        return '只能有 text、zh、read、rate（slow、normal、fast）和 rise（0–9）'
    if 'zh' in y and (not isinstance(y['zh'], str) or not CHINESE.search(y['zh']) or len(CHINESE.findall(y['zh'])) > config()['episode']['characters_per_shot']):
        return f'zh 是这句中文台词，最多 {config()["episode"]["characters_per_shot"]} 个字'


def problems(x, day, want=None, others=(), own=None):
    """Everything a program can see in a script. want: the idea it was written for."""
    import film
    s, e, c = config('series'), config()['episode'], config()['subtitle']
    if not isinstance(x, dict) or not isinstance(x.get('chapters'), list) or len(x['chapters']) != 1 or not isinstance(x['chapters'][0].get('shots'), list):
        return ['剧本要有 chapters，里面只有一个元素，它的 shots 是镜头列表']
    out = [f'缺少 {k}' for k in ('title', 'lead', 'point', 'point_id', 'kind', 'scene', 'story', 'twist', 'twist_kind', 'why_funny', 'recap', 'change') if not str(x.get(k) or '').strip()]
    rows = x['chapters'][0]['shots']
    if not e['shots'][0] <= len(rows) <= e['shots'][1]:
        out.append(f'要有 {e["shots"][0]}–{e["shots"][1]} 个镜头，现在 {len(rows)} 个')
    for k, allowed in (('lead', s['people']), ('scene', s['sets']), ('kind', s['kinds']), ('twist_kind', s['twists'])):
        if x.get(k) not in allowed:
            out.append(f'{k} 只能是 ' + '、'.join(allowed))
    if x.get('thread') not in (None, '', *s['threads']):
        out.append('thread 写一条剧情线的编号，没有推进就写空：' + '、'.join(s['threads']))
    if x.get('point_id') and not re.fullmatch(r'[a-z][a-z0-9-]{2,40}', str(x['point_id'])):
        out.append('point_id 用小写英文和连字符')
    if CHINESE.search(str(x.get('title') or '')):
        out.append('title 要用英文')
    for k in FIXED:
        if want and (x.get(k) or '') != (want.get(k) or ''):
            out.append(f'{k} 要和点子一致：{want.get(k) or "空"}')
    for n, r in enumerate(rows, 1):
        name = f's{n:02d}'
        if not isinstance(r, dict) or r.get('id') != name:
            out.append(f'第 {n} 个镜头的 id 要写 {name}')
            continue
        if not isinstance(r.get('say'), list) or not r['say']:
            out.append(f'{name} 的 say 是列表：英文句子、{{"zh": "中文台词", "text": "英文字幕"}} 和 {{"pause": 秒}}')
            continue
        if r.get('who') != 'family' and r.get('who') not in s['people']:
            out.append(f'{name} 的 who 只能写一个人：' + '、'.join(s['people']) + '；全家同框的无声镜头写 family')
        if r.get('kind') != 'talk' or r.get('set') != x.get('scene'):
            out.append(f'{name} 的 kind 写 talk，set 和 scene 相同')
        if not str(r.get('acting') or '').strip() or not str(r.get('zh') or '').strip():
            out.append(f'{name} 要有 acting（中文，表演）和 zh（台词或反应的中文意思）')
        if bad := next((b for y in r['say'] if (b := fault(y))), None):
            out.append(f'{name}：{bad}')
            continue
        line = ' '.join(said(r))
        out += [f'{name} 的「{t[:30]}…」放不进两行字幕，拆成两个字符串' for t in said(r) if not film.fit(t, c['size'], c['width'], c['stroke'])[1]]
        if re.search(r'[*\[\]()<>#_]', line):
            out.append(f'{name} 的台词里有不能念的符号')
        if len(words(line)) > e['words_per_shot']:
            out.append(f'{name} 有 {len(words(line))} 个词，最多 {e["words_per_shot"]} 个')
        if silent(r):
            a, b = e['silent']
            if not a <= sum(y['pause'] for y in r['say']) <= b:
                out.append(f'{name} 是无声反应，停顿合计 {a}–{b} 秒')
        elif r.get('who') == 'family':
            out.append(f'{name} 全家同框时不能有台词')
    if out:
        return out[:14]
    talk = [r for r in rows if not silent(r)]
    if silent(rows[0]):
        out.append('第一个镜头要有台词')
    if len({r['who'] for r in talk}) < e['speakers']:
        out.append(f'至少要有 {e["speakers"]} 个家人说话')
    if x['lead'] not in {r['who'] for r in talk}:
        out.append(f'主角 {x["lead"]} 要说话')
    if (n := len(rows) - len(talk)) > e['silent_most']:
        out.append(f'无声镜头有 {n} 个，最多 {e["silent_most"]} 个')
    if (n := sum(r['who'] == 'family' for r in rows)) > e['family_most']:
        out.append(f'全家同框有 {n} 个，最多 {e["family_most"]} 个')
    return out + rested(x, day) + repeats(x, others, own)
