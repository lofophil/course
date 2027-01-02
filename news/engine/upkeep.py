"""Keeps the lists of sources alive by itself: media, official bodies, well-known voices, politicians and the largest companies.

The lists in config/ stay as they were made. What changed since then stands in sources-update.json and is laid over them by core.renewed(),
so every change can be traced and taken back. Every day's search leaves a note of what answered (sources-health.json). After the day's films
are done, this program looks for a new address or account for whatever has failed on several days: first on the source's own site and in
Wikidata, once a week also with the help of the search editor (N8). Nothing is taken over that the program has not opened itself. A source for which nothing is found rests and is tried
again every week. Changes that nobody can check at the source (a new head of state, a death) count only when two looks some days apart agree."""
import re, threading, traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse
import requests
import firms, official, voices
from collect import AGENT, parse, plain
from core import *

HEALTH, UPDATE = HOME / 'sources-health.json', HOME / 'sources-update.json'
API = 'https://www.wikidata.org/w/api.php'
PROPS = dict(x='P2002', youtube='P2397', bluesky='P12361', telegram='P3789')
SITE = dict(x='X', youtube='YouTube', bluesky='Bluesky', telegram='Telegram', truthsocial='Truth Social', tiktok='TikTok')
OFFICE = {'P35': '国家元首', 'P6': '政府首脑'}
MINISTER = {'Q7330070': '外交事务', 'Q2518691': '防务'}
FAILED, AGAIN, REST, SURE = 3, 7, 21, 2    # days: bad before it is repaired; between two tries; bad before it rests; between two looks that must agree
STALE = dict(media=21, official=150, people=400)   # days without anything new: the address is probably an old one
GONE = re.compile(r'account (?:doesn.t exist|suspended|has been suspended|isn.t available)|this account does not exist|page isn.t available|profile (?:does not exist|not found)|此账号不存在|账号已被冻结|该账号不存在|账户不存在', re.I)
DIFFER = re.compile(r'comment|sport|podcast|video|photo|feedback|oembed|weather|lifestyle|entertain', re.I)
NOT_A_LIST = re.compile(r'subscri|contact|newsletter|handbook|accredit|kontakt|yhteystied|mailto|login|policy|/mail/|\.(?:pdf|docx?|xlsx?)', re.I)
WHY = dict(HTTPError='网站拒绝程序读取，或地址已失效', ConnectionError='连接不上', ConnectTimeout='连接超时', ReadTimeout='读取超时', SSLError='网站证书有问题')
PRESS = re.compile(r'news|press|media|releas|actualit|noticia|notícia|comunicad|communiqu|aktuell|presse|nachricht|berita|haber|новост|novost|vijest|zprav|новини|أخبار|新闻|新聞|ニュース|소식|보도', re.I)


# ---------------------------------------------------------------- the two records

def updates():
    return {**dict(change={}, rest={}, added=[], pending={}, holders={}, history=[]), **(read_json(UPDATE, {}) or {})}


def agent():
    return {'User-Agent': f'OzAtlasNews/2.0 ({options().get("contact") or "https://ozatlas.github.io/"})'}


def every_company(u):
    return [dict(c, key=key_of('company', c)) for c in firms.listed().get('companies', []) + ((u.get('firms') or {}).get('added') or [])]


def log(u, text, kind='change'):
    u['history'] = (u['history'] + [dict(time=now(), kind=kind, text=text[:300])])[-300:]


def every():
    """{key: (kind, base entry)} of everything in the lists of config/."""
    return {**{key_of('media', o): ('media', o) for o in read_json(HERE.parent / 'config/sources.json')['outlets']},
            **{key_of('official', b): ('official', b) for b in read_json(HERE.parent / 'config/official.json')['bodies']},
            **{key_of('people', p): ('people', p) for p in read_json(HERE.parent / 'config/voices.json')['people'] + updates()['added']},
            **{key_of('company', c): ('company', c) for c in every_company(updates())}}


def record(day, feeds, bodies, people, pages):
    """After every search: what answered and what did not. A day on which most of a group failed says something about the connection, not about the sources."""
    h, d = read_json(HEALTH, {}) or {}, date.fromisoformat(day[:10])

    def one(key, ok, why, newest=None, limit=None):
        x = h.setdefault(key, dict(bad=0))
        last = newest or x.get('newest')
        old = ok and limit and last and (d - date.fromisoformat(last)).days > limit
        x['newest'] = last
        if ok and not old:
            x.update(bad=0, ok=day, why='')
            x.pop('since', None)
        elif x.get('day') != day:
            x['bad'] += 1
            x.setdefault('since', day)
            x['why'] = f'{limit} 天以上没有新内容' if old else why or '没有内容'
        x['day'] = day
    groups = (('media', [r for r in feeds if r.get('key')]), ('official', [r for r in bodies if r.get('key') and r['why'] != '时间不够']), ('people', [r for r in people if r.get('key')]))
    for kind, rows in groups:
        if rows and sum(r['ok'] for r in rows) >= len(rows) * 0.5:
            for r in rows:
                one(r['key'], r['ok'], r['why'], r.get('newest'), STALE[kind])
    for r in pages:  # pages of people, read with Phil's sign-ins; a page that is merely quiet is handled by voices.quiet
        if r.get('key') and (r['ok'] or r.get('gone')):
            one(r['key'], r['ok'], '账号已注销或被封', r.get('last'))
            if r.get('gone'):
                h[r['key']]['bad'] = max(h[r['key']]['bad'], FAILED)
    write_json(HEALTH, h)


# ---------------------------------------------------------------- looking for a new address

def site(url):
    """The domain somebody had to register: news.bbc.co.uk → bbc.co.uk, mfa.gov.lv → mfa.gov.lv, www.lemonde.fr → lemonde.fr."""
    p = (urlparse(url).netloc or '').lower().split(':')[0].split('.')
    return '.'.join(p[-3:] if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com', 'gov', 'org', 'net', 'ac', 'go', 'or', 'gob', 'gouv', 'govt', 'gub', 'gv', 'mil', 'edu', 'nic', 'admin', 'public') else p[-2:])


def look(url, timeout=12):
    """(address where it ended, bytes). Unlike fetch() it says where the site sent us."""
    with requests.get(url, headers={**AGENT, 'Accept': 'text/html,application/xml,*/*'}, timeout=(8, timeout), stream=True) as r:
        r.raise_for_status()
        out = b''
        for part in r.iter_content(1 << 16):
            out += part
            if len(out) > 6_000_000:
                break
        return r.url, out


def feed_at(url, hosts, days):
    """(number of recent entries, address) when a living feed of an allowed site stands there."""
    try:
        end, data = look(url)
        when = [w for *_, w in parse(data) if w]
    except Exception:
        return None
    t = datetime.now(timezone.utc)
    fresh = [w for w in when if t - timedelta(days=days) <= w <= t + timedelta(days=1)]
    return (len(fresh), url) if site(end) in hosts and len(when) >= 3 and fresh else None


def addresses(homes, hosts, days, page_too):
    """{feed} or {page} found on the site itself, or None. Also where the site sends its visitors when that is another domain."""
    moved = None
    for home in homes:
        try:
            end, data = look(home)
        except Exception:
            continue
        if site(end) not in hosts:
            moved = end
            continue
        text = data.decode('utf-8', 'ignore')
        found = [urljoin(end, m[1].replace('&amp;', '&')) for t in re.findall(r'<link[^>]+>', text) if re.search(r'application/(?:rss|atom)\+xml', t) and (m := re.search(r'href=["\']([^"\']+)', t))]
        found += [urljoin(end, h.replace('&amp;', '&')) for h in re.findall(r'href=["\']([^"\']*(?:rss|feed|atom)[^"\']*)["\']', text, re.I) if not re.search(r'\.(?:css|js|png|svg|jpg)|facebook', h, re.I)][:8]
        root = '{0.scheme}://{0.netloc}'.format(urlparse(end))
        found += [root + x for x in ('/feed/', '/rss.xml', '/rss', '/feed.xml', '/index.xml', '/atom.xml', '/feeds/rss')]
        ok = [x for u in list(dict.fromkeys(u for u in found if not DIFFER.search(u)))[:12] if (x := feed_at(u, hosts, days))]
        if ok:
            return dict(feed=max(ok, key=lambda x: min(x[0], 15))[1]), moved   # the first of those that are about as full
        if page_too:
            if got := newsroom(end, data):
                return dict(page=got), moved
    return None, moved


def newsroom(end, data):
    """The page of a site that lists its news: the one with the most headlines that the home page does not show. A single article or a form is not one."""
    def fits(t, u):
        last = urlparse(u).path.rstrip('/').split('/')[-1]
        return len(t) <= 45 and (PRESS.search(t) or PRESS.search(urlparse(u).path)) and not NOT_A_LIST.search(t + ' ' + u) and last.count('-') < 4 and not re.search(r'\d{3}', last + urlparse(u).query) and u.rstrip('/') != end.rstrip('/')
    at_home, best = {u for _, u in official.links(end, data)}, (4, None)
    for u in list(dict.fromkeys(u for t, u in every_link(end, data) if fits(t, u)))[:8]:
        try:
            to, page = look(u)
            n = len({x for _, x in official.links(to, page)} - at_home - {u}) if site(to) == site(end) else 0
        except Exception:
            continue
        if n > best[0]:
            best = (n, u)
    return best[1]


def every_link(url, data):
    from lxml import html as page_of
    try:
        root = page_of.fromstring(data)
        return [(plain(a.text_content(), 80), urljoin(url, a.get('href').split('#')[0])) for a in root.iter('a') if a.get('href') and site(urljoin(url, a.get('href'))) == site(url)]
    except Exception:
        return []


def alive(k, handle):
    """(has posts that are not years old, name shown) of a public account. Of X nothing can be seen from here: None."""
    if k not in voices.PUBLIC:
        return None
    try:
        rows = voices.PUBLIC[k][1](handle)
        url = dict(youtube='https://www.youtube.com/feeds/videos.xml?channel_id=' + handle, bluesky='https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor=' + handle, telegram='https://t.me/s/' + handle)[k]
        text = look(url)[1].decode('utf-8', 'ignore')
        m = re.search(dict(youtube=r'<title>([^<]*)', bluesky=r'"displayName":"((?:[^"\\]|\\.)*)', telegram=r'property="og:title" content="([^"]*)')[k], text)
        since = datetime.now(timezone.utc) - timedelta(days=STALE['people'])
        return any(w and w > since for *_, w in rows), plain(m[1], 120) if m else ''
    except Exception:
        return False, ''


def same_name(a, b):
    """Whether a shown name can be that person: at least one longer word in common, without accents."""
    import unicodedata
    words = lambda t: {w for w in re.findall(r'\w{3,}', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower())}
    return bool(words(a) & words(b)) or a.strip() == b.strip()


# ---------------------------------------------------------------- Wikidata

def wikidata(ids, props='claims|labels|descriptions'):
    """{id: entity}. It answers for the public; changes there can be wrong, so callers wait for a second look."""
    h, out = agent(), {}
    for n in range(0, len(ids), 50):
        for again in (1, 2, 3):
            try:
                out.update(requests.get(API, params=dict(action='wbgetentities', ids='|'.join(ids[n:n + 50]), props=props, languages='en|mul|zh', format='json', maxlag=5), headers=h, timeout=40).json()['entities'])
                break
            except Exception:
                threading.Event().wait(4 * again)
    return out


def sparql(q):
    h = {**agent(), 'Accept': 'application/sparql-results+json'}
    for again in (1, 2, 3):
        try:
            r = requests.get('https://query.wikidata.org/sparql', params=dict(query=q), headers=h, timeout=60)
            if r.ok:
                return [{k: v['value'].split('/entity/')[-1] for k, v in x.items()} for x in r.json()['results']['bindings']]
        except Exception:
            pass
        threading.Event().wait(5 * again)
    return []


def live(e, prop):
    """The values of a property that hold today."""
    s = [s for s in (e.get('claims') or {}).get(prop, []) if s['rank'] != 'deprecated' and 'datavalue' in s['mainsnak'] and not {'P582', 'P1366'} & set(s.get('qualifiers') or {})]
    return [x['mainsnak']['datavalue']['value'] for x in ([y for y in s if y['rank'] == 'preferred'] or s)]


def title_of(e):
    return next((e['labels'][k]['value'] for k in ('en', 'mul', 'zh') if k in (e.get('labels') or {})), '')


def sure(u, key, value, day):
    """True when the same was already seen some days ago. Until then it waits."""
    p = u['pending'].get(key)
    if p and p['value'] == value:
        if (date.fromisoformat(day[:10]) - date.fromisoformat(p['first'][:10])).days >= SURE:
            del u['pending'][key]
            return True
    else:
        u['pending'][key] = dict(value=value, first=day)
    return False


# ---------------------------------------------------------------- the work

def mend(u, h, day, say, failed=FAILED, most=80):
    """New addresses for media and official bodies that have failed on several days. Returns what nobody found, for the search editor."""
    known, left, d = every(), [], date.fromisoformat(day[:10])
    due = lambda k: not h[k].get('tried') or (d - date.fromisoformat(h[k]['tried'])).days >= AGAIN
    todo = sorted((k for k, x in h.items() if x['bad'] >= failed and k in known and known[k][0] != 'people' and due(k)), key=lambda k: -h[k]['bad'])[:most]
    say(f'{len(todo)} 个媒体和官方来源需要找新地址')
    ids = {known[k][1]['wikidata'] for k in todo if known[k][1].get('wikidata')}
    own = {i: [v for v in live(e, 'P856') if isinstance(v, str)] for i, e in wikidata(sorted(ids), 'claims').items()} if ids else {}

    def one(k):
        kind, b = known[k]
        days, now_ = 30 if kind == 'media' else 150, {**b, **u['change'].get(k, {})}
        sites = own.get(b.get('wikidata'), [])
        hosts = {site(x) for x in [b['home'], b.get('feed') or b.get('page'), *sites] if x}
        if now_.get('feed') and feed_at(now_['feed'], hosts | {site(now_['feed'])}, days):
            return k, dict(feed=now_['feed']), None   # it was only a few bad days
        if now_.get('page') and '没有新内容' not in str(h[k].get('why')):
            try:
                if len(official.links(now_['page'], look(now_['page'])[1])) >= 5:
                    return k, dict(page=now_['page']), None
            except Exception:
                pass
        if now_.get('feed') != b.get('feed') and b.get('feed') and feed_at(b['feed'], hosts, days):
            return k, dict(feed=b['feed'], page=None), None   # the first address works again
        got, moved = addresses(list(dict.fromkeys([*sites, b['home'], '{0.scheme}://{0.netloc}'.format(urlparse(b['home']))])), hosts, days, kind != 'media')
        return k, got, moved
    with ThreadPoolExecutor(16) as pool:
        for k, got, moved in pool.map(one, todo):
            kind, b = known[k]
            h[k]['tried'] = day
            now_ = {**b, **u['change'].get(k, {})}
            if got and any(now_.get(f) != v for f, v in got.items()):
                u['change'][k] = dict(feed=got.get('feed'), page=got.get('page'))
                u['rest'].pop(k, None)
                h[k].update(bad=0, why='', newest=None)
                log(u, f'{b["name"]}（{b["country"]}）换了地址：{got.get("feed") or got.get("page")}')
            elif got:  # the same address answers again
                h[k].update(bad=0, why='')
                if u['rest'].pop(k, None):
                    log(u, f'{b["name"]}（{b["country"]}）恢复了，继续读取')
            else:
                left.append(dict(key=k, kind=kind, name=b['name'], country=b['country'], home=b['home'], why=h[k]['why'], **(dict(moved=moved) if moved else {})))
                if h[k]['bad'] >= REST and k not in u['rest']:
                    u['rest'][k] = dict(since=day, why=h[k]['why'])
                    log(u, f'{b["name"]}（{b["country"]}）连续 {h[k]["bad"]} 天读不到，先停读，每周再试', 'rest')
    return left


def persons(u, h, day, say, failed=FAILED):
    """Accounts that closed or moved, deaths, and who holds which office now. Returns accounts for which nothing was found."""
    left, base = [], read_json(HERE.parent / 'config/voices.json')
    say('核对大V和政治人物的账号与职务')
    people = {key_of('people', p): {**p, **u['change'].get(key_of('people', p), {})} for p in base['people'] + u['added']}
    never, d = base.get('without') or {}, date.fromisoformat(day[:10])
    ids = [p['wikidata'] for p in people.values() if p.get('wikidata')]
    data = wikidata(ids)
    bad = lambda k, site_: (h.get(f'{k}:{site_}') or dict(bad=0))['bad']
    for k, p in people.items():
        e = data.get(p.get('wikidata')) or {}
        if k in u['rest'] or not e and p.get('wikidata'):
            continue
        if live(e, 'P570'):
            if sure(u, f'dead:{k}', True, day):
                u['rest'][k] = dict(since=day, why='已去世', final=True)
                log(u, f'{p["name"]}：Wikidata 记为已去世，不再读取')
            continue
        u['pending'].pop(f'dead:{k}', None)
        mine, lost = u['change'].setdefault(k, {}), []
        for s, prop in PROPS.items():
            there = [v for v in live(e, prop) if isinstance(v, str) and re.fullmatch(r'[\w.\-@]{2,80}', v)]
            have, old = p.get(s), (mine.get('lost') or {}).get(s)
            other = next((v for v in there if v.lower() not in {str(have).lower(), str(old).lower()}), None)
            if have and bad(k, s) >= failed:
                x = h[f'{k}:{s}']
                if x.get('tried') and (d - date.fromisoformat(x['tried'])).days < AGAIN:
                    continue
                x['tried'] = day
                state = alive(s, other) if other else None
                if other and (state is None and sure(u, f'{s}:{k}', other, day) or state and state[0] and same_name(state[1], p['name'])):
                    mine[s] = other
                    x.update(bad=0, why='', newest=None)
                    log(u, f'{p["name"]} 的 {SITE[s]} 账号换成 {other}')
                else:
                    lost.append(s)
                    if x['bad'] >= max(REST // 3, failed):
                        mine[s], mine['lost'] = None, {**(mine.get('lost') or {}), s: have}
                        log(u, f'{p["name"]} 的 {SITE[s]} 账号 {have} 已读不到（{WHY.get(x["why"], x["why"])}），停用', 'rest')
            elif not have and old and (not mine.get('again') or (d - date.fromisoformat(mine['again'])).days >= AGAIN) and mine.update(again=day) is None and (alive(s, old) or [False])[0]:
                mine[s] = old
                log(u, f'{p["name"]} 的 {SITE[s]} 账号 {old} 恢复了')
            elif not have and other and s not in never.get(p.get('wikidata'), []):
                if sure(u, f'{s}:{k}', other, day) and ((state := alive(s, other)) is None or state[0] and same_name(state[1], p['name'])):
                    mine[s] = other
                    log(u, f'{p["name"]} 新增 {SITE[s]} 账号 {other}')
        if lost and not any(p.get(s) and s not in lost for s in SITE):   # nothing else of this person can be read
            left.append(dict(key=k, kind='people', name=p['name'], about=p['about'], country=p['country'], lost={s: p[s] for s in lost}, why='账号读不到'))
        if not mine:
            del u['change'][k]
    offices(u, day, people)
    return left


def offices(u, day, people):
    """Heads of state and government of all countries, foreign and defence ministers. The first look only learns who is in office; later a new name counts."""
    lands = {x['n']: x['iso'] for x in sparql('SELECT ?n ?iso WHERE {?n wdt:P297 ?iso}') if x['iso'] in sources()['countries']}
    seen = {}
    for i, e in wikidata(sorted(lands), 'claims').items():
        for prop, t in OFFICE.items():
            v = [x['id'] for x in live(e, prop) if isinstance(x, dict) and 'id' in x]
            if len(v) == 1:
                seen[f'{lands[i]}:{t}'] = v[0]
    for root, t in MINISTER.items():
        rows = sparql(f'SELECT ?q ?i ?iso ?st WHERE {{ ?q wdt:P279* wd:{root}. ?i p:P39 ?s. ?s ps:P39 ?q; pq:P580 ?st. FILTER(?st>"2021-01-01T00:00:00Z"^^xsd:dateTime) FILTER NOT EXISTS{{?s pq:P582 ?e}} FILTER NOT EXISTS{{?s pq:P1366 ?nx}} ?q (wdt:P1001|wdt:P17) ?c. ?c wdt:P297 ?iso }}')
        newest = {}
        for r in rows:
            if r['iso'] in lands.values() and r['st'] > newest.get(r['iso'], ('', ''))[0]:
                newest[r['iso']] = (r['st'], r['i'])
        seen.update({f'{c}:{t}': i for c, (_, i) in newest.items()})
    for office, who in seen.items():
        was = u['holders'].get(office)
        if not was or was == who:
            u['holders'][office] = who
            u['pending'].pop('office:' + office, None)
            continue
        if not sure(u, 'office:' + office, who, day):
            continue
        u['holders'][office] = who
        land, t = office.split(':')
        e = wikidata([who]).get(who) or {}
        name = title_of(e)
        if not name or live(e, 'P570') or 'Q5' not in [x.get('id') for x in live(e, 'P31') if isinstance(x, dict)]:
            continue
        for k, p in people.items():   # whoever had the office before
            if p['country'] == land and t in str(p.get('role')) and p.get('wikidata') != who:
                rest = '、'.join(x for x in p['role'].split('、') if x != t)
                u['change'].setdefault(k, {}).update(role=rest, about=f'前{t}' if not rest else p['about'])
                log(u, f'{p["name"]} 不再担任{names(land)}{t}', 'office')
        k = 'p:' + who
        if k in people:
            old = str(people[k].get('role') or '')
            u['change'].setdefault(k, {}).update(role='、'.join(dict.fromkeys([*filter(None, old.split('、')), t])))
            u['rest'].pop(k, None)
            log(u, f'{name} 现任{names(land)}{t}', 'office')
        else:
            found = {s: v[0] for s, prop in PROPS.items() if (v := [x for x in live(e, prop) if isinstance(x, str) and re.fullmatch(r'[\w.\-@]{2,80}', x)])}
            if found:
                u['added'].append(dict(name=name, about=((e.get('descriptions') or {}).get('en') or {}).get('value', '')[:110], role=t, group='politician', country=land, wikidata=who, since=day, **found))
            log(u, f'{names(land)}新任{t}：{name}' + ('，已加入名单' if found else '，没有公开账号'), 'office')


def names(land):
    return sources()['countries'][land]['zh']


# ---------------------------------------------------------------- what only a search on the web can find (N8)

def prompt(rows):
    return f'''# 本步骤：给失效的新闻来源找新地址
sources-lost.json 里有 {len(rows)} 个来源已经连续几天读不到，程序在它们自己的网站和 Wikidata 上也没有找到新地址。请联网逐个查清：是搬了家、改了名、换了账号，还是已经停办或注销。
- media 和 official：找出它现在的订阅源（what 写 feed），没有订阅源的官方机构可以给新闻列表页（what 写 page）。moved 是程序发现的跳转地址，可能是新网站，也可能是域名过期后被别人买走，要查证。
- people：找出本人现在还在用的公开账号。what 写 youtube（频道编号 UC…）、bluesky、telegram 或 x，value 只写账号名或编号。
- 每个结果都要有 evidence：一个能证明“新地址属于它”的网页，必须是另一个网站，页面上要能看到它的名字和新的网址或账号，例如政府网站、本人所在机构的页面、维基百科、通讯社报道。程序会打开核对，对不上的不收。
- 防冒充：名字相近的镜像站、粉丝号、内容农场都不算。拿不准就写进 none。网站只是拒绝程序读取的，不找代理或转载站，也写进 none。
- 确实停办、注销或去世的写进 closed，也要有 evidence。
写到 sources-found.json：
{{"found":[{{"key":"原样照抄","what":"feed|page|youtube|bluesky|telegram|x","value":"网址、账号名或编号","evidence":"https://…","why":"一句话"}}],"closed":[{{"key":"","evidence":"https://…","why":"一句话"}}],"none":["没有查清的 key"]}}'''


def problems(day, rows):
    d, keys_, out = get(day, 'sources-found.json'), {r['key'] for r in rows}, []
    if not isinstance(d, dict) or not all(isinstance(d.get(k), list) for k in ('found', 'closed', 'none')):
        return ['sources-found.json 要有 found、closed、none 三个列表']
    for n, x in enumerate(d['found'], 1):
        if not isinstance(x, dict) or x.get('key') not in keys_ or x.get('what') not in ('feed', 'page', 'youtube', 'bluesky', 'telegram', 'x') or not str(x.get('value') or '').strip() or not re.match(r'https?://', str(x.get('evidence'))):
            out.append(f'found 第 {n} 条要有 key（照抄）、what、value、evidence、why')
    for n, x in enumerate(d['closed'], 1):
        if not isinstance(x, dict) or x.get('key') not in keys_ or not re.match(r'https?://', str(x.get('evidence'))):
            out.append(f'closed 第 {n} 条要有 key（照抄）、evidence、why')
    if lost := keys_ - {x.get('key') for x in d['found'] + d['closed'] if isinstance(x, dict)} - set(map(str, d['none'])):
        out.append('没有交代：' + '、'.join(sorted(lost)[:8]))
    return out[:12]


def proof(url, name, token, new_site):
    """Whether a page of another site shows both the name and the new address."""
    if site(url) == new_site:
        return False
    try:
        text = look(url)[1].decode('utf-8', 'ignore').lower()
    except Exception:
        return False
    words = [w for w in re.findall(r'\w{3,}', name.lower()) if w not in ('the', 'and', 'for', 'ministry', 'news', 'of')] or [name.lower()]
    return token.lower() in text and sum(w in text for w in words) >= max(1, len(words) * 2 // 3)


def accept(u, h, day, rows, d):
    known = {r['key']: r for r in rows}
    for x in d['found']:
        r, v, k = known[x['key']], str(x['value']).strip().lstrip('@'), x['key']
        if r['kind'] == 'people':
            if x['what'] not in PROPS or not re.fullmatch(r'[\w.\-]{2,80}', v) or v.lower() == str(r['lost'].get(x['what'])).lower():
                continue
            state = alive(x['what'], v)
            home = dict(x='x.com', youtube='youtube.com', bluesky='bsky.app', telegram='t.me')[x['what']]
            if (state is None or state[0] and same_name(state[1], r['name'])) and proof(x['evidence'], r['name'], v, home):
                u['change'].setdefault(k, {})[x['what']] = v
                h.get(f'{k}:{x["what"]}', {}).update(bad=0, why='')
                log(u, f'{r["name"]} 的 {SITE[x["what"]]} 账号换成 {v}（检索员找到，依据 {x["evidence"]}）')
        elif x['what'] in ('feed', 'page') and re.match(r'https?://[^\s<>"]+$', v):
            new = site(v)
            if new != site(r['home']) and not proof(x['evidence'], r['name'], new, new):
                continue
            try:
                ok = feed_at(v, {new}, 30 if r['kind'] == 'media' else 150) if x['what'] == 'feed' else r['kind'] != 'media' and len(official.links(v, look(v)[1])) >= 5
            except Exception:
                ok = False
            if ok:
                u['change'][k] = dict(feed=v if x['what'] == 'feed' else None, page=v if x['what'] == 'page' else None)
                u['rest'].pop(k, None)
                h[k].update(bad=0, why='', newest=None)
                log(u, f'{r["name"]}（{r["country"]}）换了地址：{v}（检索员找到，依据 {x["evidence"]}）')
    for x in d['closed']:
        r = known[x['key']]
        if r['key'] not in u['rest'] and proof(x['evidence'], r['name'], r['name'].split()[0], site(r.get('home') or '')):
            u['rest'][r['key']] = dict(since=day, why=('停办或注销：' + str(x.get('why') or ''))[:160])
            log(u, f'{r["name"]}（{r["country"]}）已停办或注销：{str(x.get("why") or "")[:120]}', 'rest')


def again(u, h, day):
    """What rests is tried every week, so that it comes back by itself."""
    for k, x in u['rest'].items():
        if k in h and not x.get('final') and not k.startswith('p:'):
            h[k]['bad'] = max(h[k]['bad'], REST)


def run(day, say=lambda t: None, failed=FAILED, ai=True):
    """The whole round. Every part stands for itself: when one fails, the others still count."""
    try:
        with file_lock(HOME / 'sources.lock', timeout=5):
            return _run(day, say, failed, ai)
    except TimeoutError:
        return dict(busy=True)


def _run(day, say, failed, ai):
    u, h, left, faults = updates(), read_json(HEALTH, {}) or {}, [], []
    before = len(u['history'])
    again(u, h, day)
    for part in (mend, persons, firms.refresh):
        try:
            left += part(u, h, day, say, failed)
        except Exception as e:
            faults.append(f'{part.__name__}：{type(e).__name__}')
            if os.environ.get('AINEWS_TRACE'):
                traceback.print_exc()
        write_json(UPDATE, u), write_json(HEALTH, h)
    due = not u.get('asked') or (date.fromisoformat(day[:10]) - date.fromisoformat(u['asked'][:10])).days >= AGAIN
    if ai and due and left:
        say(f'检索员正在为 {min(len(left), 25)} 个失效来源找新地址')
        try:
            import news
            rows = sorted(left, key=lambda r: (r['kind'] != 'people', 'moved' not in r))[:25]
            put(day, 'sources-lost.json', rows)
            (folder(day) / 'sources-found.json').unlink(missing_ok=True)
            worker = news.Runner(day)
            worker.wait = not_now   # the day may be waiting for its publishing hour: its status is not to be touched
            worker.ask('collect', 'N8', prompt(rows), lambda: problems(day, rows), 'sources')
            accept(u, h, day, rows, get(day, 'sources-found.json'))
            u['asked'] = day
        except Exception as e:
            faults.append(f'检索员：{type(e).__name__}')
            if os.environ.get('AINEWS_TRACE'):
                traceback.print_exc()
    if ai and (rows := firms.questions(u)):
        say(f'检索员正在查清 {len(rows)} 家大企业现在由谁领导')
        try:
            import news
            put(day, 'firms-ask.json', rows)
            (folder(day) / 'firms-found.json').unlink(missing_ok=True)
            worker = news.Runner(day)
            worker.wait = not_now
            worker.ask('collect', 'N8', firms.prompt(rows), lambda: firms.problems(day, rows), 'firms')
            had = {r['key']: r for r in rows}
            for k, c in firms.accept(rows, get(day, 'firms-found.json'), day).items():
                u['change'].setdefault(k, {})['ceo'] = c
                u['pending'].pop('ceo:' + k, None)
                if (old := (had[k]['known'] or {}).get('name')) != c['name']:
                    log(u, f'{had[k]["company"]} 的 CEO ' + (f'由 {old} 换成 {c["name"]}' if old else f'是 {c["name"]}') + f'（检索员找到，依据 {c["evidence"]}）', 'office')
            u['firms']['ask'] = [k for k in u['firms']['ask'] if k not in had]   # the rest on the next days, 25 a day; everybody again next month
        except Exception as e:
            faults.append(f'检索员（企业）：{type(e).__name__}')
            if os.environ.get('AINEWS_TRACE'):
                traceback.print_exc()
    u.update(checked=now(), faults=faults, left=[{k: r[k] for k in ('name', 'country', 'kind', 'why')} for r in left])
    write_json(UPDATE, u), write_json(HEALTH, h)
    return dict(changed=len(u['history']) - before, left=len(left), faults=faults)


def not_now(until, step, why='额度用尽'):
    raise RuntimeError(why)   # tomorrow is soon enough


def busy():
    try:
        with file_lock(HOME / 'sources.lock', timeout=0):
            return False
    except TimeoutError:
        return True


def summary():
    """For the window."""
    u, h = updates(), read_json(HEALTH, {}) or {}
    return dict(checked=u.get('checked'), faults=u.get('faults') or [], watched=len(h), failing=sum(0 < x['bad'] for x in h.values()), rest=len(u['rest']), waiting=len(u['pending']),
                changed=sum(x['kind'] == 'change' for x in u['history']), added=len(u['added']), history=u['history'][-40:][::-1], left=[dict(x, why=WHY.get(x['why'], x['why'])) for x in (u.get('left') or [])[:40]])
