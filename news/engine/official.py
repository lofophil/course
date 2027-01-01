"""What governments, armed forces, central banks, statistics offices, ministries and international bodies publish themselves.

The list is config/official.json. A body with a feed is read like a newspaper. Of a body without one the news page is read: a link that was not
there before is new. The first look at a page only learns what is already there. Nothing signs in anywhere. A release is the word of that
side: it is kept apart from the media, so it never counts as one of the outlets that tell an event."""
import re, hashlib, time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from urllib.parse import urljoin, urlparse
from lxml import html as page_of
from collect import fetch, parse, plain, AGENT, patient
from core import *

KINDS = dict(world='国际组织', government='政府和首脑', defence='国防和军队', foreign='外交', finance='财政和经济', bank='中央银行', statistics='统计', interior='内政', health='卫生', society='社会', company='世界500强企业')
DULL = re.compile(r'tender|vacanc|procurement|recruit|career|quotation|expression of interest|licitaci|licitaç|appel d.offres|avis de march|ausschreibung|cookie|privacy|sitemap|contact us|read more|accessib|招标|招聘|采购', re.I)
HOURS = 48    # many releases carry only a date
MANY = 30     # so many new links at once: the page was rebuilt


def bodies():
    """Governments and international bodies, and the news pages of the largest companies (firms.py)."""
    import firms
    return renewed('official', (read_json(HERE.parent / 'config/official.json', {}) or {}).get('bodies', [])) + [dict(c, kind='company') for c in firms.companies() if c.get('feed') or c.get('page')]


def site_of(host):
    return '.'.join(host.lower().split(':')[0].split('.')[-3:])


def links(url, data):
    """[(title, link)] of a page: the links of the same site whose words are long enough to be a headline."""
    try:
        root = page_of.fromstring(data)
    except (ValueError, etree_error):
        return []
    out, own = {}, site_of(urlparse(url).netloc)
    for a in root.iter('a'):
        try:
            to = urljoin(url, (a.get('href') or '').strip()).split('#')[0]
            host = urlparse(to).netloc
        except ValueError:
            continue
        text = plain(a.text_content() or a.get('title') or '', 300)
        if to.startswith('http') and site_of(host) == own and (len(text) >= 28 or len(re.findall(r'[\u3040-\u9fff\uac00-\ud7af]', text)) >= 10) and not DULL.search(text):
            out.setdefault(to, text)
    return [(t, u) for u, t in out.items()]


from lxml.etree import LxmlError as etree_error  # noqa: E402


def read(start, end, limit=240):
    """(releases, report). Runs for at most `limit` seconds; what was not reached is reported."""
    todo, countries, stop = bodies(), sources()['countries'], time.monotonic() + limit
    memo, since = HOME / 'official-seen.json', end - timedelta(hours=HOURS)
    seen = read_json(memo, {}) or {}

    def one(b):
        if time.monotonic() > stop:
            return b, None, '时间不够'
        try:
            if b.get('feed'):
                return b, [(t, s, u, w) for t, s, u, w in parse(fetch(b['feed'], timeout=15)) if u.startswith('http')], ''
            return b, links(b['page'], fetch(b['page'], timeout=15, headers={**AGENT, 'Accept': 'text/html,*/*'})), ''
        except Exception as e:
            return b, None, type(e).__name__
    out, report, had = [], [], set()
    for b, rows, why in patient(one, todo, 32, stop):
        new = []
        if rows and b.get('feed'):
            new = [(t, s, u, w.isoformat()) for t, s, u, w in rows if w and since <= w <= end + timedelta(minutes=30) and not DULL.search(t)]
        elif rows:
            old, first = seen.get(b['page']) or {}, b['page'] not in seen
            keys = {hashlib.sha1(u.encode()).hexdigest()[:10]: (t, u) for t, u in rows}
            fresh = [k for k in keys if k not in old]
            quiet = first or len(fresh) > MANY
            old = {**old, **{k: '' if quiet else end.isoformat() for k in fresh}}
            seen[b['page']] = dict(list(old.items())[-900:])
            new = [(keys[k][0], '', keys[k][1], old[k]) for k in keys if old[k] and utc(old[k]) >= end - timedelta(hours=24)]
        kept = 0
        for title, text, url, when in new[:15]:
            key = hashlib.sha1(url.encode()).hexdigest()[:12]
            if key not in had:
                had.add(key)
                kept += 1
                out.append(dict(id=key, title=title, text=text[:300], url=url, time=when, body=b['name'], country=b['country'], continent=countries[b['country']]['continent'] if b['country'] in countries else '', kind=b['kind'], dated=bool(b.get('feed'))))
        newest = max((w for *_, w in rows or [] if w), default=None) if b.get('feed') else max((utc(w) for w in (seen.get(b['page']) or {}).values() if w), default=None)
        report.append(dict(key=b.get('key'), newest=newest and min(newest, end).date().isoformat(), body=b['name'], country=b['country'], kind=b['kind'], ok=bool(rows), items=kept, why=why or ('' if rows else '没有内容')))
    write_json(memo, seen)
    return out, report


def digest(rows, names, each=4, most=420):
    """The releases as a short text, by field; of every body only the newest few."""
    out, count, n = [], {}, 0
    for k, title in KINDS.items():
        part = []
        for r in sorted((r for r in rows if r['kind'] == k), key=lambda r: r['time'], reverse=True):
            count[r['body'], r['country']] = count.get((r['body'], r['country']), 0) + 1
            if count[r['body'], r['country']] <= each and len(part) < most // 4 and n < most:
                part.append(f'- {r["id"]} [{names[r["country"]]["en"] if r["country"] in names else "International"} · {r["body"][:50]}] {r["title"][:120]}')
                n += 1
        out += [f'\n### {title}', *part] if part else []
    return out
