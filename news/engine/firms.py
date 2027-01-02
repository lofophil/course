"""The world's 500 largest companies: who leads them and where they publish their news (config/companies.json).

The list of names is the public Fortune Global 500. Website, chief executive and accounts come from Wikidata, the news page is looked for on
the company's own site. What a company says is the word of that company: it is kept with the official releases and never counts as an outlet.
Once a month refresh() looks at everything again, so that a new chief executive, a new news page or a new list gets in by itself; what changed is
laid over the list by core.renewed(). Wikidata is asked slowly, as it wants."""
import re, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urljoin
import requests
from lxml import html as page_of
from collect import fetch, AGENT
from core import *

INDEX = 'https://www.fortunechina.com/'   # its front page leads to the newest list, which comes out every July
LAND = dict(zip('美国 中国 日本 德国 法国 英国 韩国 瑞士 荷兰 加拿大 印度 巴西 西班牙 意大利 澳大利亚 新加坡 俄罗斯 墨西哥 瑞典 爱尔兰 丹麦 泰国 马来西亚 比利时 挪威 阿拉伯联合酋长国 波兰 印度尼西亚 奥地利 捷克 卡塔尔 葡萄牙 土耳其 卢森堡 沙特阿拉伯 越南 芬兰 以色列 智利 阿根廷 南非 匈牙利 科威特 哥伦比亚 菲律宾 新西兰'.split(),
                'US CN JP DE FR GB KR CH NL CA IN BR ES IT AU SG RU MX SE IE DK TH MY BE NO AE PL ID AT CZ QA PT TR LU SA VN FI IL CL AR ZA HU KW CO PH NZ'.split()))
COUNTRY = dict(US='Q30', CN='Q148', JP='Q17', DE='Q183', FR='Q142', GB='Q145', KR='Q884', CH='Q39', NL='Q55', CA='Q16', IN='Q668', BR='Q155', ES='Q29', IT='Q38', AU='Q408', SG='Q334', RU='Q159', MX='Q96', SE='Q34', IE='Q27',
               DK='Q35', TH='Q869', MY='Q833', BE='Q31', NO='Q20', AE='Q878', PL='Q36', ID='Q252', AT='Q40', CZ='Q213', QA='Q846', PT='Q45', TR='Q43', LU='Q32', SA='Q851', VN='Q881', FI='Q33', IL='Q801', CL='Q298', AR='Q414', ZA='Q258',
               HU='Q28', KW='Q817', CO='Q739', PH='Q928', NZ='Q664')
FIRM = re.compile(r'\b(GROUP|HOLDINGS?|CORPORATION|CORP|CO|INC|LTD|LIMITED|COMPANY|COS|PLC|SA|AG|NV|SE)\b\.?|[.,]', re.I)
MONTH = 30


def listed():
    return read_json(HERE.parent / 'config/companies.json', {}) or {}


def companies():
    """All of them, with what changed since; `ceo` is who leads it now."""
    return renewed('company', listed().get('companies', []))


def short(s):
    return ' '.join(FIRM.sub(' ', s).split())


def ranking(known=''):
    """(year, [{zh, en, country}]) of the newest public list; ('', []) when it is the one that is known."""
    page = page_of.fromstring(fetch(INDEX, timeout=30, headers={**AGENT, 'Accept': 'text/html,*/*'}).decode('utf-8', 'ignore'))
    found = [(m[1], urljoin(INDEX, a.get('href'))) for a in page.iter('a') if a.get('href') and (m := re.search(r'(20\d\d)年\s*财富世界500强', ' '.join(a.text_content().split())))]
    year, url = max(found, default=('', ''))
    if not year or year <= str(known):
        return '', []
    rows = []
    for tr in page_of.fromstring(fetch(url, timeout=30, headers={**AGENT, 'Accept': 'text/html,*/*'}).decode('utf-8', 'ignore')).iter('tr'):
        c = [' '.join(x.text_content().split()) for x in tr]
        if len(c) >= 5 and c[0].isdigit() and (m := re.match(r'(.*?)\s*[（(]\s*([A-Z0-9À-Ý].*)[)）]$', c[1])) and c[4] in LAND:
            rows.append(dict(zh=m[1], en=m[2], country=LAND[c[4]]))
    return (year, rows) if len(rows) >= 480 else ('', [])


def search(text, lang):
    """Items of Wikidata with that name."""
    import upkeep
    for again in (1, 2, 3):
        try:
            r = requests.get(upkeep.API, params=dict(action='wbsearchentities', search=text, language=lang, uselang='en', limit=7, type='item', format='json'), headers=upkeep.agent(), timeout=15)
            if r.ok:
                return [x['id'] for x in r.json().get('search', [])]
        except Exception:
            pass
        threading.Event().wait(6 * again)
    return []


def pick(row, ids, data):
    """Which of these items is that company: a business of that country with its own website; the one that most is known about."""
    import upkeep
    best, names = (0, None), {short(row['en']).lower(), row['en'].lower(), row['zh'].lower()}
    for i in ids:
        e = data.get(i) or {}
        ids_of = lambda p: {v['id'] for v in upkeep.live(e, p) if isinstance(v, dict) and 'id' in v}
        size = sum(bool(upkeep.live(e, p)) for p in ('P2139', 'P1128', 'P169', 'P414', 'P249', 'P946', 'P2295', 'P1278', 'P3320', 'P488', 'P452', 'P2403'))
        if size < 2 or not upkeep.live(e, 'P856') or 'Q5' in ids_of('P31') or upkeep.live(e, 'P576'):
            continue
        land = COUNTRY[row['country']] in ids_of('P17') or row['country'] == 'CN' and ids_of('P17') & {'Q8646', 'Q865'}
        called = {v['value'].lower() for v in (e.get('labels') or {}).values()} | {x['value'].lower() for v in (e.get('aliases') or {}).values() for x in v}
        called |= {short(x).lower() for x in called}
        points = size + 6 * bool(names & called) + 8 * bool(land) + min(len(e.get('claims') or {}), 60) / 10
        if land and points > best[0]:
            best = points, i
    return best[1]


def leader(e):
    """The id of who leads the company now, as Wikidata has it: the newest one when several stand there."""
    rows = [s for s in (e.get('claims') or {}).get('P169', []) if s['rank'] != 'deprecated' and 'datavalue' in s['mainsnak'] and not {'P582', 'P1366'} & set(s.get('qualifiers') or {})]
    def since(s):
        q = (s.get('qualifiers') or {}).get('P580') or [{}]
        return (s['rank'] == 'preferred', str(((q[0].get('datavalue') or {}).get('value') or {}).get('time') or ''))
    return max(rows, key=since)['mainsnak']['datavalue']['value']['id'] if rows else None


def accounts(e):
    import upkeep
    return {s: v[0] for s, prop in upkeep.PROPS.items() if (v := [x for x in upkeep.live(e, prop) if isinstance(x, str) and re.fullmatch(r'[\w.\-@]{2,80}', x)])}


def person(i, e, day):
    import upkeep
    name = upkeep.title_of(e)
    return dict(name=name, wikidata=i, checked=day, **accounts(e)) if name and not upkeep.live(e, 'P570') else None


def people():
    """Chief executives with a public account; of a company without a readable news page, its own account. One side's words, like a politician's."""
    out = []
    for c in companies():
        ceo = c.get('ceo') or {}
        if any(ceo.get(s) for s in ACCOUNTS):
            out.append(dict({s: ceo[s] for s in ACCOUNTS if ceo.get(s)}, key='p:' + str(ceo.get('wikidata') or ceo['name']), name=ceo['name'], about=f'{c["name"]} 的 CEO', company=c['name'], country=c['country'], group='business'))
        if c.get('x') and not (c.get('feed') or c.get('page')):
            out.append(dict(key=c['key'], name=c['name'], about='企业官方账号', company=c['name'], country=c['country'], group='business', x=c['x']))
    return out


ACCOUNTS = ('x', 'youtube', 'bluesky', 'telegram')


def usual(home):
    """Where companies usually keep their news, when the front page does not show a way there."""
    import official, upkeep
    d = upkeep.site(home)
    for u in [f'https://{x}.{d}/rss/news-releases.xml' for x in ('investors', 'investor', 'ir')] + [f'https://{x}.{d}/news-releases?pagetemplate=rss' for x in ('newsroom', 'news')]:
        if upkeep.feed_at(u, {d}, 150):
            return dict(feed=u)
    best = (5, None)
    for u in [f'https://{x}.{d}/' for x in ('newsroom', 'news', 'press', 'media')] + [f'https://www.{d}/{x}' for x in ('newsroom', 'news', 'en/news', 'en/newsroom', 'media', 'press-releases')]:
        try:
            end, data = upkeep.look(u, 8)
            n = len(official.links(end, data)) if upkeep.site(end) == d and upkeep.PRESS.search(end) else 0
        except Exception:
            continue
        if n > best[0]:
            best = n, end
            if n >= 12:
                break
    return dict(page=best[1]) if best[1] else None


def newsrooms(rows):
    """{key: {feed} or {page}} of companies, found on their own sites. A site that refuses programs is left alone."""
    import upkeep

    def one(c):
        try:
            return c['key'], upkeep.addresses([c['home']], {upkeep.site(c['home'])}, 150, True)[0] or usual(c['home'])
        except Exception:
            return c['key'], None
    with ThreadPoolExecutor(16) as pool:
        return {k: got for k, got in pool.map(one, rows) if got}


CHIEF = re.compile(r'\bCEO\b|chief executive|group chief|managing director|\bpresident\b', re.I)


def chief(told):
    """Who the English Wikipedia names as chief executive: the name before a bracket or a comma that says so."""
    rows = re.findall(r"([^()•,;']{4,60}?)[\s•]*(?:\(([^()]{2,90})\)|,\s*([^,()•]{2,60}))", told)
    for want in (re.compile(r'\bCEO\b|chief executive', re.I), CHIEF):
        for name, a, b in rows:
            name = re.sub(r'^.*\b(?:plainlist|unbulleted list|ubl|nowrap)\b', '', name, flags=re.I).strip(' -–:')
            if want.search(a or b) and not re.search(r'former|founder$|vice|deputy|division|\bof\b', a or b, re.I) and re.fullmatch(r"[^\W\d_][\w.\-’' ]{3,45}", name) and ' ' in name and not CHIEF.search(name):
                return name
    return ''


def flat(t):
    """Wiki text as plain words, with a dot where a new person may begin."""
    t = re.sub(r'<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->', '', t, flags=re.S)
    t = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', re.sub(r'\{\{\s*(?:small|nowrap|nobr|nobold|lang\|\w+)\s*\|([^{}]*)\}\}', r'\1', t, flags=re.I))
    return ' '.join(re.sub(r'</?small>|</?big>', '', re.sub(r"<br ?/?>|[\[\]{}|*]|<(?!/?small|/?big)[^>]+>", ' • ', t)).replace('&nbsp;', ' ').split())


def key_people(data):
    """{id: the lines about its leaders in the English Wikipedia}: a second witness, usually quicker than Wikidata."""
    import upkeep
    titles, out = {e['sitelinks']['enwiki']['title']: i for i, e in data.items() if (e.get('sitelinks') or {}).get('enwiki')}, {}
    for n in range(0, len(titles), 40):
        try:
            d = requests.get('https://en.wikipedia.org/w/api.php', params=dict(action='query', prop='revisions', rvprop='content', rvslots='main', rvsection=0, titles='|'.join(list(titles)[n:n + 40]), format='json', formatversion=2), headers=upkeep.agent(), timeout=40).json()['query']
        except Exception:
            continue
        for p in d.get('pages', []):
            text = ((p.get('revisions') or [{}])[0].get('slots') or {}).get('main', {}).get('content', '')
            if p['title'] in titles and (m := re.search(r'\|\s*key_people\s*=(.*?)(?=\n\s*\|\s*[\w ]+=|\n\}\})', text, re.S)):
                out[titles[p['title']]] = flat(m[1])[:900]
    return out


def entry(row, i, e, leaders, day):
    """A company as it stands in the list."""
    import upkeep
    site = next(v for v in upkeep.live(e, 'P856') if isinstance(v, str))
    who = leader(e)
    return {k: v for k, v in dict(name=upkeep.title_of(e) or row['en'], zh=row['zh'], listed=row['en'], country=row['country'], wikidata=i, home=site, x=accounts(e).get('x'), ceo=who and leaders.get(who) and person(who, leaders[who], day)).items() if v}


def refresh(u, h, day, say, failed=3):
    """Once a month: the newest list, who leads each company, accounts and news pages. A new chief executive counts when two looks some days apart
    agree. Returns nothing for the search of lost addresses; whom only the search editor can settle stands in u['firms']['ask']."""
    import upkeep
    f, d = u.setdefault('firms', {}), date.fromisoformat(day[:10])
    due = (d - date.fromisoformat(f.get('checked') or listed().get('checked') or '2000-01-01')).days >= MONTH
    if not listed() or not due and not any(k.startswith(('ceo:', 'name:')) for k in u['pending']):
        return []
    say('核对世界500强企业的名单、CEO 和新闻页')
    if due:
        follow(u, f, day)
    rows = companies_of(u)
    data = upkeep.wikidata([c['wikidata'] for c in rows if c.get('wikidata')], 'claims|labels|sitelinks')
    if len(data) < len(rows) // 2:
        return []   # no connection: tomorrow again
    new = {leader(e) for e in data.values()} - {(c.get('ceo') or {}).get('wikidata') for c in rows} - {None}
    whole = upkeep.wikidata(sorted({(c.get('ceo') or {}).get('wikidata') for c in rows} - {None} | new)) if due else upkeep.wikidata(sorted(new))
    told = key_people(data) if due else {}
    wait = {c['wikidata']: c['key'] for c in rows if 'name:' + c['key'] in u['pending'] and c.get('wikidata')}
    again_ = {} if due else {wait[i]: t for i, t in key_people({i: data[i] for i in wait if i in data}).items()}   # the second look
    for k in [k for k, p in u['pending'].items() if k.startswith(('ceo:', 'name:')) and (not p['value'] or (d - date.fromisoformat(p['first'][:10])).days > 10)]:
        del u['pending'][k]   # never confirmed
    ask = []
    for c in rows:
        k, e, ceo = c['key'], data.get(c.get('wikidata')) or {}, dict(c.get('ceo') or {})
        now_ = leader(e)
        named = chief(told.get(c.get('wikidata'), '')) if due else (u['pending'].get('name:' + k) or {}).get('value')
        if named and (due or k in again_) and upkeep.same_name(named, ceo.get('name') or '') is False:   # Wikipedia names somebody else
            if upkeep.sure(u, 'name:' + k, named if due else chief(again_[k]), day):
                who = dict(name=named, checked=day, by='Wikipedia', **({'seen': now_} if now_ else {}), **found(named, c['name'], c.get('wikidata')))
                upkeep.log(u, f'{c["name"]} 的 CEO ' + (f'由 {ceo["name"]} 换成 {named}' if ceo else f'是 {named}') + '（维基百科）', 'office')
                ceo = who
                u['change'].setdefault(k, {})['ceo'] = ceo
            u['pending'].pop('ceo:' + k, None)
        elif now_ and not named and now_ not in (ceo.get('wikidata'), ceo.get('seen')) and whole.get(now_):   # `seen`: what Wikidata said when the search editor knew better
            if upkeep.sure(u, 'ceo:' + k, now_, day) and (p := person(now_, whole[now_], day)):
                upkeep.log(u, f'{c["name"]} 的 CEO 换成 {p["name"]}' + (f'（之前是 {ceo["name"]}）' if ceo else ''), 'office')
                ceo = p
                u['change'].setdefault(k, {})['ceo'] = ceo
        else:
            u['pending'].pop('ceo:' + k, None)
        if due:
            if (w := whole.get(ceo.get('wikidata'))) and 'ceo:' + k not in u['pending']:
                fresh = {s: v for s, v in accounts(w).items() if (h.get(f'p:{ceo["wikidata"]}:{s}') or dict(bad=0))['bad'] < failed}
                if fresh != {s: ceo[s] for s in ACCOUNTS if ceo.get(s)}:
                    ceo = {**{a: b for a, b in ceo.items() if a not in ACCOUNTS}, **fresh}
                    u['change'].setdefault(k, {})['ceo'] = ceo
            if 'name:' + k not in u['pending'] and (doubtful(ceo, told.get(c.get('wikidata'), '')) or newer(e, now_, ceo, d)) or w and upkeep.live(w, 'P570'):
                ask.append(k)
    if due:
        for k, got in newsrooms([c for c in rows if c.get('home') and not (c.get('feed') or c.get('page'))]).items():
            u['change'].setdefault(k, {}).update(got)
            upkeep.log(u, f'{next(c["name"] for c in rows if c["key"] == k)} 找到了新闻页：{got.get("feed") or got.get("page")}')
        f.update(checked=day, ask=ask)
    return []


def newer(e, who, ceo, d):
    """Whether Wikidata names somebody else who began within about a year: then the two do not agree and somebody has to look."""
    when = next((((s.get('qualifiers') or {}).get('P580') or [{}])[0] for s in (e.get('claims') or {}).get('P169', []) if who and s['mainsnak'].get('datavalue', {}).get('value', {}).get('id') == who), {})
    year = re.match(r'\+(\d{4})', str(((when.get('datavalue') or {}).get('value') or {}).get('time') or ''))
    return bool(year) and who not in (ceo.get('wikidata'), ceo.get('seen')) and d.year - int(year[1]) <= 1


def doubtful(ceo, told):
    """Whether the search editor has to look: nobody is known, or Wikipedia does not name this person among the leaders."""
    last = re.findall(r'\w{3,}', plain_letters(ceo.get('name') or ''))
    return not last or not told or not any(w in plain_letters(told) for w in last[-1:])


def plain_letters(s):
    import unicodedata
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()


def companies_of(u):
    """Like companies(), but from the record that is being written."""
    write_json(HOME / 'sources-update.json', u)
    return companies()


def follow(u, f, day):
    """A new yearly list: who came in and who left."""
    import upkeep
    try:
        year, rows = ranking(f.get('list') or listed().get('list'))
    except Exception:
        year, rows = '', []
    if not year:
        if day[5:] > '08-31' and (f.get('list') or listed().get('list') or '') < day[:4]:
            upkeep.log(u, f'没有找到 {day[:4]} 年的世界500强榜单，继续用原来的名单，下个月再找', 'rest')
        return
    old = {c['key']: c for c in upkeep.every_company(u)}
    by = {short(c['listed']).lower(): k for k, c in old.items()} | {c['zh']: k for k, c in old.items()}
    stay, came = set(), []
    for r in rows:
        k = by.get(short(r['en']).lower()) or by.get(r['zh'])
        stay.add(k) if k else came.append(r)
    for r in came[:120]:
        ids = list(dict.fromkeys(search(short(r['en']), 'en') + search(r['zh'], 'zh')))
        data = upkeep.wikidata(ids, 'claims|labels|aliases')
        if i := pick(r, ids, data):
            if 'c:' + i in old:
                stay.add('c:' + i)
                continue
            who = leader(data[i])
            f.setdefault('added', []).append(entry(r, i, data[i], upkeep.wikidata([who]) if who else {}, day))
            stay.add('c:' + i)
            upkeep.log(u, f'新进入世界500强：{r["zh"]}')
    for k in stay:
        if (u['rest'].get(k) or {}).get('why') == LEFT:
            del u['rest'][k]
    for k in set(old) - stay:
        u['rest'][k] = dict(since=day, why=LEFT, final=True)
        upkeep.log(u, f'{old[k]["zh"]} 不在 {year} 年的世界500强里，停读', 'rest')
    f['list'] = year


LEFT = '不再是世界500强'


# ---------------------------------------------------------------- what only a search on the web can settle (N8)

def prompt(rows):
    return f'''# 本步骤：查清大企业现在由谁领导
firms-ask.json 里有 {len(rows)} 家世界500强企业。known 是名单里的 CEO，可能已经换人，也可能是空的。请联网逐家查清现在在任的首席执行官。
- 没有 CEO 这个职位的企业，写实际负责日常经营的最高领导，例如中国国有企业的董事长、日本企业的社长，在 title 写明职务。
- 已经宣布换人、但还没有上任的，写现在在任的人。
- evidence 是能证明他现在在任的网页：优先用企业自己的领导团队页面，其次用近期的通讯社或财经媒体报道。页面上要能同时看到这个人的名字和企业的名字。程序会打开核对，对不上的不收。
- name 写英文或拼音的常用写法，evidence 页面上用别的文字时，把那种写法写进 local。
- 拿不准就把 key 写进 none，不要猜。
写到 firms-found.json：
{{"ceo":[{{"key":"原样照抄","name":"","local":"","title":"CEO","evidence":"https://…"}}],"none":["没有查清的 key"]}}'''


def problems(day, rows):
    d, keys_ = get(day, 'firms-found.json'), {r['key'] for r in rows}
    if not isinstance(d, dict) or not isinstance(d.get('ceo'), list) or not isinstance(d.get('none'), list):
        return ['firms-found.json 要有 ceo 和 none 两个列表']
    out = [f'ceo 第 {n} 条要有 key（照抄）、name、title、evidence' for n, x in enumerate(d['ceo'], 1)
           if not isinstance(x, dict) or x.get('key') not in keys_ or not 2 <= len(str(x.get('name') or '').strip()) <= 60 or not str(x.get('title') or '').strip() or not re.match(r'https?://', str(x.get('evidence')))]
    if lost := keys_ - {x.get('key') for x in d['ceo'] if isinstance(x, dict)} - set(map(str, d['none'])):
        out.append('没有交代：' + '、'.join(sorted(lost)[:8]))
    return out[:12]


def found(name, company, item):
    """{wikidata, accounts} of a person: only one who is described as belonging to that company."""
    import upkeep
    for i, e in upkeep.wikidata(search(name, 'en')[:4]).items():
        about = ((e.get('descriptions') or {}).get('en') or {}).get('value', '').lower()
        works = {v['id'] for v in upkeep.live(e, 'P108') if isinstance(v, dict) and 'id' in v}
        if item in works or (short(company).lower().split() or ['\0'])[0] in about:
            return dict(wikidata=i, **accounts(e))
    return {}


def accept(rows, d, day):
    """{key: ceo} for every answer whose page shows both the person and the company."""
    import upkeep
    known = {r['key']: r for r in rows}

    def one(x):
        r, name = known[x['key']], ' '.join(str(x['name']).split())
        try:
            text = upkeep.look(x['evidence'])[1].decode('utf-8', 'ignore')
        except Exception:
            return None
        flat, local = plain_letters(text), str(x.get('local') or '').strip()
        who = local and local in text or all(w in flat for w in re.findall(r'\w{2,}', plain_letters(name)) or ['\0'])
        firm = r['zh'] in text or any(w in flat for w in re.findall(r'\w{3,}', plain_letters(short(r['company'])))[:1]) or r.get('home') and upkeep.site(x['evidence']) == upkeep.site(r['home'])
        return (x['key'], dict(name=name, title=str(x['title'])[:40], checked=day, by='N8', evidence=x['evidence'], **({'seen': r['seen']} if r.get('seen') else {}))) if who and firm else None
    with ThreadPoolExecutor(8) as pool:
        out = dict(filter(None, pool.map(one, d['ceo'])))
    for k, c in out.items():   # the same person in Wikidata, for the public accounts
        if (known[k].get('known') or {}).get('name') == c['name']:
            out[k] = {**known[k]['known'], **c}
            continue
        c.update(found(c['name'], known[k]['company'], known[k].get('wikidata')))
    return out


def questions(u, most=25):
    """The next companies for the search editor."""
    rows = {c['key']: c for c in companies_of(u)}
    return [dict(key=k, company=c['name'], zh=c['zh'], country=c['country'], home=c.get('home'), wikidata=c.get('wikidata'), known=c.get('ceo'), seen=(c.get('ceo') or {}).get('wikidata') or (c.get('ceo') or {}).get('seen')) for k in (u.get('firms') or {}).get('ask', []) if (c := rows.get(k))][:most]
