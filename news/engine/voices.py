"""Well-known journalists and commentators, and the main politicians of all countries, on social media (config/voices.json). What is public without an account (YouTube, Bluesky,
Telegram) is read every day for all of them. Platforms that need a sign-in are read through OmniDeck, a few people a day in turn, so that Phil's
accounts behave like a person who reads. Nobody is followed, liked or answered. What a
journalist says is a lead or an opinion, what a politician says is the word of one side; neither is a fact by itself."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from lxml import html as page_of
from collect import fetch, parse, plain, moment, _json, AGENT
from core import *

HOURS = 36
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
PROFILE = dict(x='https://x.com/{}', truthsocial='https://truthsocial.com/@{}')   # read through OmniDeck; a TikTok profile shows no words, only numbers of views


def people():
    """Journalists and politicians of config/voices.json, and who leads the largest companies (firms.py)."""
    import firms
    rows = renewed('people', (read_json(HERE.parent / 'config/voices.json', {}) or {}).get('people', []))
    had = {(s, str(p[s]).lower()) for p in rows for s in firms.ACCOUNTS if p.get(s)}
    return rows + [p for p in firms.people() if not any((s, str(p.get(s)).lower()) in had for s in firms.ACCOUNTS)]


def youtube(h):
    return [(f'{t}. {s}', u, w) for t, s, u, w in parse(fetch('https://www.youtube.com/feeds/videos.xml?channel_id=' + h))]


def bluesky(h):
    rows = [x['post'] for x in _json('https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?filter=posts_no_replies&limit=20&actor=' + h)['feed'] if not x.get('reason')]
    return [(r['record'].get('text') or '', f'https://bsky.app/profile/{h}/post/{r["uri"].rsplit("/", 1)[-1]}', moment(r['record'].get('createdAt'))) for r in rows]


def telegram(h):
    root, out = page_of.fromstring(fetch('https://t.me/s/' + h, headers={**AGENT, 'Accept': 'text/html,*/*'})), []
    for m in root.xpath('//div[contains(@class,"tgme_widget_message ")]'):
        text, when = m.xpath('.//div[contains(@class,"tgme_widget_message_text")]'), m.xpath('.//time/@datetime')
        if text and when:
            out.append((text[-1].text_content(), 'https://t.me/' + (m.get('data-post') or h), moment(when[-1])))
    return out


PUBLIC = dict(youtube=('YouTube', youtube), bluesky=('Bluesky', bluesky), telegram=('Telegram', telegram))


def public(end):
    """([post], report) of everybody who can be read without an account."""
    jobs = [(p, k) for p in people() for k in PUBLIC if p.get(k)]

    def one(job):
        p, k = job
        for n in (1, 2):
            try:
                return p, k, PUBLIC[k][1](p[k]), ''
            except Exception as e:
                why = type(e).__name__
        return p, k, [], why
    posts, report = [], []
    with ThreadPoolExecutor(8) as pool:
        for p, k, rows, why in pool.map(one, jobs):
            new = [(plain(t, 400), u, w) for t, u, w in rows if w and end - timedelta(hours=HOURS) <= w <= end + timedelta(minutes=30)]
            new = [x for x in new if len(x[0]) >= 15][:10]
            posts += [dict(platform=PUBLIC[k][0], text=t, url=u, heat=0, voice=p['name'], who=p['group'], country=p['country'], time=w.isoformat()) for t, u, w in new]
            newest = max((w for *_, w in rows if w), default=None)
            report.append(dict(key=f"{p.get('key')}:{k}", newest=newest and min(newest, end).date().isoformat(), name=p['name'], platform=PUBLIC[k][0], ok=bool(rows), items=len(new), why=why))
    return posts, report


def quiet(day):
    """The accounts that were found abandoned (no own post for a month): left out for two months, so that others get their turn."""
    d, out = date.fromisoformat(date_of(day)), set()
    for k, x in (read_json(HOME / 'voices-seen.json', {}) or {}).items():
        read = date.fromisoformat(x['read'])
        if (d - read).days < 60 and (not x['last'] or (read - date.fromisoformat(x['last'])).days > 30):
            out.add(k)
    return out


def remember(rows):
    memo = HOME / 'voices-seen.json'
    write_json(memo, {**(read_json(memo, {}) or {}), **{r['account']: dict(read=r['read'], last=r['last']) for r in rows if r.get('account')}})


def turn(day, site, group, many):
    """Whose pages are opened on a platform on this day: everybody gets a turn, and every day brings different parts of the world."""
    still = quiet(day)
    rows = [p for p in people() if p.get(site) and p['group'] == group and f'{site}:{p[site]}'.lower() not in still]
    def some(rows, many):
        n = date.fromisoformat(date_of(day)).toordinal() * many % max(len(rows), 1)
        return [(rows + rows)[n + i] for i in range(min(many, len(rows)))]
    if group != 'business':
        return some(rows, many)
    chiefs = some([p for p in rows if p['name'] != p['company']], many // 2)   # half of them the people themselves, who say more than an advertising account
    return chiefs + some([p for p in rows if p['name'] == p['company']], many - len(chiefs))


def firm(name):
    import firms
    return firms.short(name).lower()


def label(p):
    return dict(politician='政要：', business='企业：').get(p['group'], '大V：') + p['name']


def pages(day, site, events=()):
    """Without events: those whose turn it is. With events: the politicians, then the journalists, of the countries that the events are about."""
    if site not in PROFILE:
        return []
    plan = (config().get('voices_a_day') or {}).get(site) or {}
    if events:
        lands = list(dict.fromkeys(c for e in events for c in e['place']['countries']))
        still = quiet(day)
        told = ' '.join(str(t) for e in events for t in (*(e.get('title') or {}).values(), *(e.get('search') or {}).values())).lower()
        named = [p for p in people() if p.get(site) and p['group'] == 'business' and re.search(r'\b' + re.escape(firm(p['company'])) + r'\b', told)][:2]   # the companies that the events are about
        rows = sorted((p for p in people() if p.get(site) and p['group'] != 'business' and p['country'] in lands and f'{site}:{p[site]}'.lower() not in still), key=lambda p: (p['group'] != 'politician', not p.get('role')))
        rows, mark = [[p for p in rows if p['country'] == c] for c in lands], 'p'   # one of every country, then a second one
        rows = (named + [r[n] for n in range(3) for r in rows if len(r) > n])[:plan.get('events', 0)]
    else:
        rows, mark = [p for g in ('politician', 'voice', 'business') for p in turn(day, site, g, plan.get(g, 0))], 'v'
    return [dict(file=f'{site}--{mark}{n}.json', what=label(p), url=PROFILE[site].format(p[site])) for n, p in enumerate(rows, 1)]


AGO = re.compile(r'(\d{1,2})\s*(s|m|h|d|秒|分钟|分|小时|天)(?:前| ago)?$')
DATE = re.compile(r'(?:([A-Z][a-z]{2}) (\d{1,2})(?:, (\d{4}))?|(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日)$')
ENDS = re.compile(r'(You might like|Who to follow|What’s happening|Suggested Groups|Suggested accounts|你可能会喜欢|推荐关注|有什么新鲜事)$')
LABEL = re.compile(r'(Translated from .{3,20}|Show original|Replying to|翻译自.{2,10}|显示原文)$')
COUNT = re.compile(r'[\d.,:]+\s*[KMBkmb万亿]?$|[·•\u200b\s]*$|Show more$|显示更多$|Media$|Video$|Pinned$|已置顶$|.* (?:reposted|ReTruthed)$|.*(?:已转帖|转发了)$|Quote$|引用$', re.I)


def written(line, now):
    """When a post was written, from what a page says: 5h, Dec 31, 12月31日."""
    if m := AGO.match(line):
        unit = {'s': 'seconds', '秒': 'seconds', 'm': 'minutes', '分': 'minutes', '分钟': 'minutes', 'h': 'hours', '小时': 'hours', 'd': 'days', '天': 'days'}[m[2]]
        return now - timedelta(**{unit: int(m[1])})
    if m := DATE.match(line):
        month = MONTHS.index(m[1]) + 1 if m[1] in MONTHS else int(m[5] or 0)
        try:
            at = datetime(int(m[3] or m[4] or now.year), month, int(m[2] or m[6]), 12, tzinfo=timezone.utc)
        except ValueError:
            return None
        return at if m[3] or m[4] or at <= now + timedelta(days=1) else at.replace(year=at.year - 1)


def said(page, now, hours=48):
    """Only what this person wrote in these hours: not what they passed on or quoted, and nothing from the edges of the page.
    → (posts as (text, time), when the newest post of this person was written, or None)"""
    own, out, now_by, at, text, seen = str(page.get('url') or '').rstrip('/').split('/')[-1].lstrip('@').lower(), [], None, None, [], None

    def close():
        if now_by == own and at and at >= now - timedelta(hours=hours) and len(t := ' '.join(text)) >= 15:
            out.append((t[:600], at))

    lines = [x.strip() for x in str(page.get('text') or '').splitlines()]
    lines = [x for x in lines if x and x not in '·•\u200b']
    for n, l in enumerate(lines):
        when = written(lines[n + 1], now) if l.startswith('@') and n + 1 < len(lines) else None
        if when:  # name, @handle, time: here a post begins; the name above belongs to it
            if at and text:
                text.pop()
            close()
            now_by, at, text = l[1:].lower(), when, []
            seen = max(seen or when, when) if now_by == own else seen
        elif ENDS.match(l):  # a box of the platform, often between two posts: nothing counts until the next post begins
            close()
            at, text = None, []
        elif at and l != lines[n - 1] and not (lines[n - 1].startswith('@') and written(l, now)) and (not COUNT.match(l) or n + 1 < len(lines) and lines[n + 1].startswith('@')):
            if not LABEL.match(l):
                text.append(l)
    close()
    return list(dict.fromkeys(out)), seen

