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
    with ThreadPoolExecutor(48) as pool:
        for o, rows, why in pool.map(one, todo):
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
            report.append(dict(outlet=o['name'], country=o['country'], continent=src['countries'][o['country']]['continent'], ok=bool(rows), items=kept, why=why or ('' if rows else '没有条目')))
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
    posts, report = [], []
    names = {p['site']: p['name'] for p in config()['platforms']}
    for f in sorted((folder(day) / 'social').glob('*.json')):
        d = read_json(f, {}) or {}
        lines = list(dict.fromkeys(x for l in str(d.get('text') or '').splitlines() if 12 <= len(x := l.strip()) <= 600 or 5 <= len(x) and re.search(r'[\u4e00-\u9fff]{5}', x)))
        lines = [l for l in lines if not JUNK.match(l)][:150]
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
    return '' if rows else 'OmniDeck 里没有找到登录的账号'


def run(day, note=lambda t: None):
    cfg, end = config(), datetime.now(timezone.utc)
    start = end - timedelta(hours=cfg['window_hours'])
    note('同时读取六大洲的新闻媒体和社交媒体')
    with ThreadPoolExecutor(3) as pool:
        papers, public, own = pool.submit(media, start, end + timedelta(minutes=30), options()['off']), pool.submit(social, cfg), pool.submit(signed_in, day)
        (items, feeds), (posts, places), trouble = papers.result(), public.result(), own.result()
    mine, pages = read_pages(day)
    places = places + pages
    if len(items) < 200:
        raise ValueError(f'只读到 {len(items)} 条新闻，请检查网络后重试')
    put(day, 'items.json', items)
    put(day, 'social.json', posts)
    per = {c: sum(f['items'] > 0 for f in feeds if f['continent'] == c) for c in CONT}
    answered = {c: sum(f['ok'] for f in feeds if f['continent'] == c) for c in CONT}
    out = dict(start=start.isoformat(), end=end.isoformat(), items=len(items), outlets=sum(f['items'] > 0 for f in feeds), asked=len(feeds), answered=sum(f['ok'] for f in feeds), continents=per, continents_answered=answered,
               low=[c for c in CONT if answered[c] < cfg['min_outlets_per_continent']], social=places, omnideck=trouble, failed=[f for f in feeds if not f['ok']])
    put(day, 'collect.json', out)
    return f'{out["outlets"]} 家媒体的 {len(items)} 条新闻，{len(posts) + len(mine)} 条社交媒体内容（{len({p["platform"] for p in mine})} 个登录的平台）' + (f'；{trouble}' if trouble else '') + (f'；{"、".join(out["low"])} 读到的媒体少于 10 家' if out['low'] else '')
