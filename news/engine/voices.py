"""Well-known journalists and commentators, and the main politicians of all countries, on social media (config/voices.json). What is public without an account (YouTube, Bluesky,
Telegram) is read every day for all of them. Platforms that need a sign-in are read through OmniDeck: on X one
search shows the newest posts of about 24 people, so everybody is read every day with few pages; elsewhere everybody within five days. Nobody is followed,
liked or answered. When a platform objects, the reading stops for that day and the news is made from the rest. What a
journalist says is a lead or an opinion, what a politician says is the word of one side; neither is a fact by itself."""
import re, math, hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote, unquote
from lxml import html as page_of
from collect import fetch, parse, plain, moment, _json, AGENT
from core import *

HOURS = 36
LOUD = 6        # posts on one page
MANY = 470      # letters in one search of X, which takes 512
SEARCH = dict(x='https://x.com/search?f=live&q=')
SHUT = re.compile(r'rate limit exceeded|unusual (?:login )?activity|something went wrong\. try reloading|出错了。请尝试重新加载|captcha', re.I)   # the platform showed no page; the same words as in app/OmniDeckReader.cs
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
    """The accounts that were found abandoned (no own post for a month): left out for two months, so that the others are read sooner."""
    d, out = date.fromisoformat(date_of(day)), set()
    for k, x in (read_json(HOME / 'voices-seen.json', {}) or {}).items():
        read = x.get('read') and date.fromisoformat(x['read'])
        if read and (d - read).days < 60 and (not x['last'] or (read - date.fromisoformat(x['last'])).days > 30):
            out.add(k)
    return out


def remember(rows):
    """When each account was asked for, and what its newest own post was. A page that the platform did not show does not count: it comes first the next day."""
    memo = HOME / 'voices-seen.json'
    seen = read_json(memo, {}) or {}
    for r in rows:
        for k in r.get('group') or ():   # one search page for many accounts
            seen[k] = {**seen.get(k, {}), 'tried': r['day'], **(dict(read=r['day'], last=r['seen'][k], posts=r['seen_posts'].get(k, 1)) if k in r['seen'] else {})}
        if r.get('opened'):
            seen[r['opened']] = {**seen.get(r['opened'], {}), 'looked': r['day']}
        if r.get('account'):
            seen[r['account']] = {**seen.get(r['account'], {}), 'read': r['read'], 'last': r['last']}
    write_json(memo, seen)


def accounts(site):
    return {f'{site}:{p[site]}'.lower(): p for p in people() if p.get(site)}


def chance(k):
    return hashlib.sha1(k.encode()).hexdigest()   # always the same order, with all countries and groups mixed


def groups(day, site):
    """All accounts of a platform that can search for many at once, in groups that fit into one search: everybody is read every day with few pages.
    The groups that were not read on the last day come first."""
    seen, out, size = read_json(HOME / 'voices-seen.json', {}) or {}, [[]], 0
    loud = lambda k: (seen.get(k) or {}).get('posts', 0) >= LOUD   # those who write very much share their own pages, so that they do not hide the others
    for k in sorted(accounts(site), key=lambda k: (loud(k), chance(k))):
        n = len(k) - len(site) + 8   # " OR from:" and the name
        if size + n > MANY:
            out.append([])
            size = 0
        out[-1].append(k)
        size += n
    return sorted(filter(None, out), key=lambda g: min((seen.get(k) or {}).get('tried') or '' for k in g))


def turn(day, site):
    """Whose own page is opened on this day. Where a search reads everybody (x), only a few pages of those who have not been seen for the longest time,
    to learn whether the account still lives; elsewhere everybody within config.voices.round_days (Phil, 2027-01-01: five days)."""
    still, today, seen, plan = quiet(day), date_of(day), read_json(HOME / 'voices-seen.json', {}) or {}, config()['voices']
    def age(k):
        x = seen.get(k) or {}
        return x.get('looked') != today, max(x.get('looked') or '', x.get('read') or ''), chance(k)   # the same day asked again: the same ones
    rows = accounts(site)
    due = sorted((k for k in rows if k not in still or seen[k].get('looked') == today), key=age)
    return [rows[k] for k in due[:plan['checks'] if site in SEARCH else math.ceil(len(due) / plan['round_days'])]]


def firm(name):
    import firms
    return firms.short(name).lower()


def label(p):
    return dict(politician='政要：', business='企业：').get(p['group'], '大V：') + p['name']


def together(site, mark, keys_):
    """One search page with the newest posts of many accounts."""
    return dict(file=f'{site}--{mark}.json', what=f'账号组：{len(keys_)} 人', scrolls=10, url=SEARCH[site] + quote('(' + ' OR '.join('from:' + k.split(':', 1)[1] for k in keys_) + ') -filter:replies'))


def members(url):
    """The accounts that such a page was asked for."""
    return list(dict.fromkeys('x:' + h.lower() for h in re.findall(r'from:(\w+)', unquote(str(url)))))


def pages(day, site, events=()):
    """Without events: those whose turn it is. With events: the politicians, then the journalists, of the countries that the events are about."""
    if site not in PROFILE:
        return []
    if events:
        lands = list(dict.fromkeys(c for e in events for c in e['place']['countries']))
        still = quiet(day)
        told = ' '.join(str(t) for e in events for t in (*(e.get('title') or {}).values(), *(e.get('search') or {}).values())).lower()
        named = [p for p in people() if p.get(site) and p['group'] == 'business' and re.search(r'\b' + re.escape(firm(p['company'])) + r'\b', told)][:2]   # the companies that the events are about
        rows = sorted((p for p in people() if p.get(site) and p['group'] != 'business' and p['country'] in lands and f'{site}:{p[site]}'.lower() not in still), key=lambda p: (p['group'] != 'politician', not p.get('role')))
        rows, mark = [[p for p in rows if p['country'] == c] for c in lands], 'p'   # one of every country, then a second one
        rows = (named + [r[n] for n in range(9) for r in rows if len(r) > n])[:config()['voices']['events']]
        if site in SEARCH:
            keys_, size = [], 0
            for p in rows:
                size += len(p[site]) + 9
                keys_ += [f'{site}:{p[site]}'.lower()] if size <= MANY else []
            return [together(site, 'p1', keys_)] if keys_ else []
    else:
        rows, mark = turn(day, site), 'v'
    many = [together(site, f'g{n}', g) for n, g in enumerate(groups(day, site), 1)] if site in SEARCH else []
    return many + [dict(file=f'{site}--{mark}{n}.json', what=label(p), url=PROFILE[site].format(p[site])) for n, p in enumerate(rows, 1)]


AGO = re.compile(r'(\d{1,2})\s*(s|m|h|d|秒|分钟|分|小时|天)(?:前| ago)?$')
DATE = re.compile(r'(?:([A-Z][a-z]{2}) (\d{1,2})(?:, (\d{4}))?|(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日)$')
ENDS = re.compile(r'(=== AI NEWS ===|You might like|Who to follow|What’s happening|Suggested Groups|Suggested accounts|你可能会喜欢|推荐关注|有什么新鲜事)$')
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
    own = str(page.get('url') or '').rstrip('/').split('/')[-1].lstrip('@').lower()
    out, seen = posts_of(page, now, {own}, hours)
    return [(t, at) for _, t, at in out], seen.get(own)


def posts_of(page, now, names, hours=48):
    """The same for a page with the posts of many people → ([(account name, text, time)], {account name: time of the newest post})."""
    out, now_by, at, text, seen = [], None, None, [], {}

    def close():
        if now_by in names and at and at >= now - timedelta(hours=hours) and len(t := ' '.join(text)) >= 15:
            out.append((now_by, t[:600], at))

    lines = [x.strip() for x in str(page.get('text') or '').splitlines()]
    lines = [x for x in lines if x and x not in '·•\u200b']
    for n, l in enumerate(lines):
        when = written(lines[n + 1], now) if l.startswith('@') and n + 1 < len(lines) else None
        if when:  # name, @handle, time: here a post begins; the name above belongs to it
            if at and text:
                text.pop()
            close()
            now_by, at, text = l[1:].lower(), when, []
            if now_by in names:
                seen[now_by] = max(seen.get(now_by) or when, when)
        elif ENDS.match(l):  # a box of the platform, often between two posts: nothing counts until the next post begins
            close()
            at, text = None, []
        elif at and l != lines[n - 1] and not (lines[n - 1].startswith('@') and written(l, now)) and (not COUNT.match(l) or n + 1 < len(lines) and lines[n + 1].startswith('@')):
            if not LABEL.match(l):
                text.append(l)
    close()
    once = {}
    for by, t, at in out:
        once.setdefault((by, t), (by, t, at))
    return list(once.values()), seen   # taken several times on the way down: once is enough

