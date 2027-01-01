"""Step 1: reads the feeds of the news media, the public pages of social media, and what Phil had read in the window.

Only what publishers offer to news readers (RSS, Atom) and open interfaces are asked. Nothing here signs in anywhere."""
import re, html, json, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import requests
from lxml import etree
from core import *

AGENT = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36', 'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml, */*'}
MOST = 8_000_000


def fetch(url, timeout=20, headers=None, **more):
    with requests.get(url, headers=headers or AGENT, timeout=(8, timeout), stream=True, **more) as r:
        r.raise_for_status()
        out, end = b'', time.monotonic() + timeout
        for part in r.iter_content(1 << 16):
            out += part
            if len(out) > MOST or time.monotonic() > end:
                raise ValueError('回答太大或太慢')
        return out


def plain(text, most=400):
    text = html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(text or '')))
    return re.sub(r'\s+', ' ', text).strip()[:most]


def moment(text):
    text = (text or '').strip()
    if not text:
        return None
    for read in (lambda t: datetime.fromisoformat(t.replace('Z', '+00:00')), parsedate_to_datetime):
        try:
            d = read(text)
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
        except (ValueError, TypeError, IndexError, OverflowError):
            continue
    return None


def parse(data):
    """[(title, summary, link, time)] of an RSS or Atom feed. Broken XML is read as far as possible; entities are never loaded from elsewhere."""
    root = etree.fromstring(data.lstrip(), etree.XMLParser(recover=True, resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False))
    if root is None:
        return []
    out, name = [], lambda e: etree.QName(e).localname.lower() if isinstance(e.tag, str) else ''
    for item in root.iter():
        if name(item) not in ('item', 'entry'):
            continue
        got = {}
        for e in item:
            n = name(e)
            if n == 'link' and not (e.text or '').strip() and e.get('rel', 'alternate') == 'alternate':
                got.setdefault('link', e.get('href') or '')
            elif n in ('title', 'link', 'description', 'summary', 'pubdate', 'published', 'updated', 'date') and n not in got:
                got[n] = ''.join(e.itertext())
        when = next((t for k in ('pubdate', 'published', 'date', 'updated') if (t := moment(got.get(k)))), None)
        if title := plain(got.get('title'), 300):
            out.append((title, plain(got.get('description') or got.get('summary')), (got.get('link') or '').strip(), when))
    return out


def patient(one, todo, threads, stop=None):
    """[(source, rows, why)]. So many connections at once make some fail that are in order: those are asked again, slowly, before anybody is called broken."""
    with ThreadPoolExecutor(threads) as pool:
        answers = list(pool.map(one, todo))
    lame = [n for n, a in enumerate(answers) if a[2] in ('ConnectionError', 'ConnectTimeout', 'ReadTimeout', 'ChunkedEncodingError', 'SSLError')]
    if lame and (stop is None or time.monotonic() < stop):
        with ThreadPoolExecutor(10) as pool:
            for n, a in zip(lame, pool.map(lambda n: one(todo[n]), lame)):
                answers[n] = a if a[2] != '时间不够' else answers[n]
    return answers


def media(start, end, off=()):
    src, report = sources(), []

    def one(o):
        try:
            rows = parse(fetch(o['feed']))
        except Exception as e:
            return o, None, type(e).__name__
        return o, rows, ''
    items, seen = [], set()
    todo = [o for o in src['outlets'] if f'{o["country"]}/{o["name"]}' not in off]
    for o, rows, why in patient(one, todo, 48):
        kept = 0
        for title, text, link, when in rows or []:
            if not when or not start <= when <= end or not link.startswith('http'):
                continue
            key = hashlib.sha1(f'{o["name"]}|{title}'.encode()).hexdigest()[:12]
            if key in seen:
                continue
            seen.add(key)
            kept += 1
            items.append(dict(id=key, title=title, text=text, url=link, time=when.isoformat(), outlet=o['name'], country=o['country'], continent=src['countries'][o['country']]['continent'], lang=o['lang'], kind=o['kind'], world=o['world']))
        newest = max((w for *_, w in rows or [] if w), default=None)
        report.append(dict(key=o.get('key'), newest=newest and min(newest, end).date().isoformat(), outlet=o['name'], country=o['country'], continent=src['countries'][o['country']]['continent'], ok=bool(rows), items=kept, why=why or ('' if rows else '没有条目')))
    return items, report


# ---------------------------------------------------------------- social media without an account

def _json(url, **more):
    return json.loads(fetch(url, headers={**AGENT, 'Accept': 'application/json'}, **more))


def bluesky():
    d = _json('https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics?limit=25')
    return [dict(text=f'{t.get("displayName") or t["topic"]}. {t.get("description") or ""}', heat=25 - n) for n, t in enumerate(d.get('topics') or [])]


def mastodon():
    out = []
    for t in _json('https://mastodon.social/api/v1/trends/links?limit=20'):
        out.append(dict(text=f'{t["title"]}. {t.get("description") or ""}'[:400], url=t['url'], heat=sum(int(h['uses']) for h in t.get('history', [])[:2])))
    for t in _json('https://mastodon.social/api/v1/trends/statuses?limit=20'):
        out.append(dict(text=plain(t.get('content')), url=t.get('url'), heat=t.get('reblogs_count', 0) + t.get('favourites_count', 0)))
    return out


def hackernews():
    return [dict(text=h['title'], url=h.get('url'), heat=h.get('points') or 0) for h in _json('https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40')['hits'] if h.get('title')]


def bilibili():
    return [dict(text=v['title'], url='https://www.bilibili.com/video/' + v['bvid'], heat=v['stat']['view']) for v in _json('https://api.bilibili.com/x/web-interface/popular?ps=50&pn=1')['data']['list']]


def reddit():
    return [dict(text=title, url=link, heat=0) for title, _, link, _ in parse(fetch('https://www.reddit.com/r/worldnews/hot/.rss?limit=50'))]


def gtrends(geo):
    root, out = etree.fromstring(fetch('https://trends.google.com/trending/rss?geo=' + geo), etree.XMLParser(recover=True, resolve_entities=False, no_network=True)), []
    for item in root.iter('item'):
        kids = {}
        for e in item.iter():
            if isinstance(e.tag, str):
                kids.setdefault(etree.QName(e).localname, []).append((e.text or '').strip())
        heat = int(re.sub(r'\D', '', (kids.get('approx_traffic') or ['0'])[0]) or 0)
        out.append(dict(text=f'{kids["title"][0]}. ' + '. '.join(kids.get('news_item_title', [])[:2]), heat=heat, geo=geo))
    return out


def social(cfg):
    jobs = dict(Bluesky=bluesky, Mastodon=mastodon, Reddit=reddit, **{'Hacker News': hackernews, 'Bilibili': bilibili}, **{f'Google Trends {g}': (lambda g=g: gtrends(g)) for g in cfg['gtrends']})
    posts, report = [], []

    def one(name):
        try:
            return name, jobs[name](), ''
        except Exception as e:
            return name, [], type(e).__name__
    with ThreadPoolExecutor(10) as pool:
        for name, rows, why in pool.map(one, jobs):
            platform = name.split(' Trends')[0] + (' Trends' if 'Trends' in name else '')
            posts += [dict(r, platform=platform) for r in rows if r.get('text')]
            report.append(dict(platform=name, items=len(rows), ok=bool(rows), why=why or ('' if rows else '没有内容')))
    return posts, report


JUNK = re.compile(r'^(log ?in|sign ?up|home|explore|settings|follow(ing)?|repl(y|ies)|likes?|share|登录|注册|首页|关注|推荐|[\d.,万亿KMk% ·:/-]+)$', re.I)


def read_pages(day):
    """The words of the pages that Phil had read in the window with his own sign-ins: one text per platform and question."""
    import upkeep, voices
    posts, report = [], []
    whose = {f'{s}:{p[s]}'.lower(): f"{p['key']}:{s}" for p in voices.people() for s in voices.PROFILE if p.get(s)}
    names = {p['site']: p['name'] for p in config()['platforms']}
    for f in sorted((folder(day) / 'social').glob('*.json')):
        d = read_json(f, {}) or {}
        lines = list(dict.fromkeys(x for l in str(d.get('text') or '').splitlines() if 12 <= len(x := l.strip()) <= 600 or 5 <= len(x) and re.search(r'[\u4e00-\u9fff]{5}', x)))
        lines = [l for l in lines if not JUNK.match(l)][:150]
        who = dict(voice=d['what'].split('：')[1], who={'政要': 'politician', '企业': 'business'}.get(d['what'][:2], 'voice')) if re.match('大V：|政要：|企业：', str(d.get('what'))) else {}
        if str(d.get('what')).startswith('账号组：'):   # the newest posts of many people on one page
            now_, asked, all_ = moment(d.get('time')) or datetime.now(timezone.utc), voices.members(d.get('url')), voices.accounts(d.get('site'))
            own, seen = voices.posts_of(d, now_, {k.split(':', 1)[1] for k in asked})
            count = {}
            for by, *_ in own:
                count[f"{d.get('site')}:{by}"] = count.get(f"{d.get('site')}:{by}", 0) + 1
            shown = len(str(d.get('text'))) > 200 and not voices.SHUT.search(str(d.get('text')))
            posts += [dict(platform=names.get(d.get('site'), d.get('site')), text=t, heat=0, url=f'https://x.com/{by}', time=at.isoformat(), voice=p['name'], who=p['group']) for by, t, at in own if (p := all_.get(f"{d.get('site')}:{by}"))]
            report.append(dict(platform=names.get(d.get('site'), d.get('site')), items=len(own), ok=shown, why='' if shown else '平台没有给出结果', signed=True, what=d.get('what'), **(dict(group=asked, day=date_of(day), seen={f"{d.get('site')}:{h}": w.date().isoformat() for h, w in seen.items()}, seen_posts=count) if shown else {})))
            continue
        if who:  # the page of one person: only their own words of the last two days
            account = f"{d.get('site')}:" + str(d.get('url')).rstrip('/').split('/')[-1].lstrip('@').lower()
            own, seen = voices.said(d, moment(d.get('time')) or datetime.now(timezone.utc))
            posts += [dict(platform=names.get(d.get('site'), d.get('site')), text=t, heat=0, url=d.get('url'), time=at.isoformat(), **who) for t, at in own]
            report.append(dict(platform=names.get(d.get('site'), d.get('site')), items=len(own), ok=bool(seen), why='' if seen else '没有读到本人的帖子', signed=True, what=d.get('what'), key=whose.get(account), gone=not seen and bool(upkeep.GONE.search(str(d.get('text')))),
                               **(dict(opened=account, day=date_of(day)) if len(str(d.get('text'))) > 200 and not voices.SHUT.search(str(d.get('text')) + str(d.get('url'))) else {}),
                               **(dict(account=account, read=date_of(day), last=seen and seen.date().isoformat()) if account.split(':', 1)[1] in str(d.get('text')).lower() else {})))
            continue
        posts += [dict(platform=names.get(d.get('site'), d.get('site')), text=l[:400], heat=0, url=d.get('url')) for l in lines]
        gate = 'captcha' in str(d.get('url')).lower()  # only Phil answers such a question
        if gate:
            posts, lines = posts[:len(posts) - len(lines)], []
        report.append(dict(platform=names.get(d.get('site'), d.get('site')), items=len(lines), ok=bool(lines), why='' if lines else '平台要求人工验证，请在 OmniDeck 里打开一次' if gate else '页面上没有可读的内容，可能需要登录', signed=True, what=d.get('what')))
    return posts, report


def signed_in(day, events=()):
    """The platforms where Phil is signed in, through OmniDeck. The day goes on without them when that fails, and says so."""
    if not options()['omnideck']:
        return ''
    import omnideck
    try:
        rows = omnideck.read(day, events)
    except Exception as e:
        return str(e) or type(e).__name__
    if rows and not any(r['pages'] for r in rows):
        return 'OmniDeck 的登录这次打不开，没有读到社交媒体'
    return '' if rows else 'OmniDeck 里没有找到登录的账号'


def again(day, found):
    """The reports that the search editor (N8) found on the web for what the feeds missed. Each is opened by the program: it counts only when
    its page answers, tells what its title says, and is of these hours."""
    c, items, src = get(day, 'collect.json'), get(day, 'items.json'), sources()['countries']
    seen, start, end = {x['url'] for x in items}, utc(c['start']), utc(c['end']) + timedelta(minutes=60)

    def one(r):
        when = moment(r['time'])
        if r['url'] in seen or not when or not start <= when <= end:
            return None
        try:
            page = plain(fetch(r['url'], timeout=25, headers={**AGENT, 'Accept': 'text/html,*/*'}).decode('utf-8', 'ignore'), MOST).lower()
        except Exception:
            return None
        words = {w for w in re.findall(r'\w{4,}', r['title'].lower())} or {r['title'].lower()}
        if sum(w in page for w in words) < 0.6 * len(words):
            return None
        return dict(id=hashlib.sha1(r['url'].encode()).hexdigest()[:12], title=plain(r['title'], 300), text='', url=r['url'], time=when.isoformat(), outlet=plain(r['outlet'], 80), country=r['country'], continent=src[r['country']]['continent'], lang=r['lang'], kind='search', world=False, event=r['event'])
    with ThreadPoolExecutor(10) as pool:
        rows = list(pool.map(one, found))
    new = list({x['url']: x for x in rows if x}.values())
    put(day, 'items.json', items + new)
    events = list(dict.fromkeys(r['event'] for r in found))
    put(day, 'collect.json', dict(c, items=len(items) + len(new), again=[dict(q=e, items=sum(bool(x) for r, x in zip(found, rows) if r['event'] == e)) for e in events]))
    return len(new)


def run(day, note=lambda t: None):
    import official, upkeep, voices
    cfg, end = config(), datetime.now(timezone.utc)
    start = end - timedelta(hours=cfg['window_hours'])
    note('同时读取六大洲的新闻媒体、社交媒体、新闻大V和主要政治人物')
    with ThreadPoolExecutor(4) as pool:
        famous = pool.submit(voices.public, end)
        papers, public, own = pool.submit(media, start, end + timedelta(minutes=30), options()['off']), pool.submit(social, cfg), pool.submit(signed_in, day)
        (items, feeds), (posts, places) = papers.result(), public.result()
        note('读取各国政府、军队、央行和统计机构的官方发布，以及世界500强企业的新闻页')
        try:
            releases, bodies = official.read(start, end)  # after the media, so that the connection is not overloaded
        except Exception as e:
            releases, bodies = [], [dict(body='全部', country='', kind='', ok=False, items=0, why=type(e).__name__)]
        try:
            said, people = famous.result()
        except Exception as e:
            said, people = [], [dict(name='全部', platform='', ok=False, items=0, why=type(e).__name__)]
        trouble = own.result()
    posts = posts + said
    mine, pages = read_pages(day)
    voices.remember(pages)
    places = places + pages
    upkeep.record(date_of(day), feeds, bodies, people, pages)  # what answered today; the repair comes after the films
    if len(items) < 200:
        raise ValueError(f'只读到 {len(items)} 条新闻，请检查网络后重试')
    put(day, 'items.json', items)
    put(day, 'social.json', posts)
    put(day, 'official.json', releases)
    per = {c: sum(f['items'] > 0 for f in feeds if f['continent'] == c) for c in CONT}
    answered = {c: sum(f['ok'] for f in feeds if f['continent'] == c) for c in CONT}
    out = dict(start=start.isoformat(), end=end.isoformat(), items=len(items), outlets=sum(f['items'] > 0 for f in feeds), asked=len(feeds), answered=sum(f['ok'] for f in feeds), continents=per, continents_answered=answered,
               low=[c for c in CONT if answered[c] < cfg['min_outlets_per_continent']], social=places, omnideck=trouble,
               official=dict(asked=len(bodies), answered=sum(b['ok'] for b in bodies), countries=len({b['country'] for b in bodies if b['ok'] and b['kind'] != 'company'} - {'INT'}), items=len(releases), companies=sum(b['ok'] for b in bodies if b['kind'] == 'company'), company_items=sum(r['kind'] == 'company' for r in releases), failed=[b for b in bodies if not b['ok']]),
               voices=dict(asked=len({p['name'] for p in people}), posts=len(said), read=sorted({p['name'] for p in people if p['ok']} | {p['voice'] for p in mine if p.get('voice')}), failed=[p for p in people if not p['ok']]), failed=[f for f in feeds if not f['ok']])
    put(day, 'collect.json', out)
    return f'{out["outlets"]} 家媒体的 {len(items)} 条新闻，{len(posts) + len(mine)} 条社交媒体内容（{len({p["platform"] for p in mine})} 个登录的平台），{len(out["voices"]["read"])} 位新闻大V、政治人物和企业领导人，{out["official"]["countries"]} 个国家的 {len(releases) - out["official"]["company_items"]} 条官方发布，{out["official"]["companies"]} 家世界500强企业的 {out["official"]["company_items"]} 条发布' + (f'；{trouble}' if trouble else '') + (f'；{"、".join(out["low"])} 读到的媒体少于 10 家' if out['low'] else '')
