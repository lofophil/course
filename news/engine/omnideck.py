"""Social media through OmniDeck: the platforms where Phil is signed in there are read with those sign-ins. OmniDeck keeps no posts,
only its list of accounts and the browser folder with the sign-ins. The list is read here; the pages are opened by app/OmniDeckReader.exe
in the same browser folder. Nothing is copied out of it and nothing in OmniDeck is changed."""
import sqlite3, subprocess
from urllib.parse import quote
from core import *

HOME_OF = Path(os.environ.get('LOCALAPPDATA', '')) / 'OmniDeck'
READER = HERE.parent / 'app/OmniDeckReader.exe'


def accounts():
    """({platform: browser profile}, language of the browser). The first account of a platform counts."""
    p = HOME_OF / 'omnideck.db'
    if not p.is_file():
        return {}, None
    c = sqlite3.connect(f'file:{p.as_posix()}?mode=ro', uri=True, timeout=5)
    try:
        found = {}
        for site, profile in c.execute('SELECT site, profile FROM accounts ORDER BY id'):
            if re.fullmatch(r'acc-[0-9a-f]{16}', profile) and (HOME_OF / f'WebView2/EBWebView/WV2Profile_{profile}').is_dir():
                found.setdefault(site, profile)
        row = c.execute("SELECT value FROM settings WHERE key = 'language'").fetchone()
        return found, row[0] if row and row[0] in ('zh-CN', 'en-US') else 'zh-CN'
    finally:
        c.close()


def linked():
    """For the window: which platforms of AI News are signed in in OmniDeck, and which are not."""
    try:
        have = accounts()[0]
    except sqlite3.Error:
        have = {}
    rows = config()['platforms']
    return dict(found=bool(have), have=[p['name'] for p in rows if p['site'] in have], miss=[p['name'] for p in rows if p['site'] not in have])


def pages(p, events, day):
    """What is opened on a platform: what is popular now with the well-known journalists whose turn it is, or up to three of today's events."""
    import voices
    lang = 'zh' if p.get('zh') else 'en'
    if events:
        return [dict(file=f'{p["site"]}--{n}.json', what=e['search'][lang], url=p['search'] + quote(e['search'][lang])) for n, e in enumerate(events[:3], 1)] + voices.pages(day, p['site'], events)
    return voices.pages(day, p['site']) + [dict(file=f'{p["site"]}--0.json', what='热点' if p.get('hot') else '新闻', url=p.get('hot') or p['search'] + quote('国际新闻' if lang == 'zh' else 'world news'))]


def patience(sites):
    """Seconds to wait: the pages of one platform open one after another, ten to twenty seconds each."""
    return max(420, 120 + max(sum(12 + 2 * p.get('scrolls', 3) for p in s['pages']) for s in sites))


def read(day, events=(), timeout=None):
    """Reads once and says how it went: [{site, name, pages, words, why}]."""
    if os.environ.get('AIWF_NOSPAWN'):
        return []  # tests never touch Phil's sign-ins
    have, language = accounts()
    sites = [dict(site=p['site'], name=p['name'], profile=have[p['site']], pages=pages(p, list(events), day)) for p in config()['platforms'] if p['site'] in have]
    if not sites or not READER.is_file():
        return []
    rows = ask(day, sites, language, timeout)
    if all(not r['pages'] and OTHER in str(r['why']) for r in rows):   # OmniDeck is open and its browser still has the language from before Phil changed it
        rows = ask(day, sites, {'zh-CN': 'en-US'}.get(language, 'zh-CN'), timeout)
    return rows


OTHER = '0x8007139F'   # the browser runs with other options than these


def ask(day, sites, language, timeout=None):
    box = folder(day) / 'social'
    box.mkdir(parents=True, exist_ok=True)
    job, report = box / 'job.tmp', box / 'report.tmp'
    report.unlink(missing_ok=True)
    write_json(job, dict(folder=str(HOME_OF / 'WebView2'), language=language, out=str(box), report=str(report), sites=sites))
    p = subprocess.Popen([str(READER), str(job)], creationflags=NO_WINDOW)
    try:
        p.wait(timeout or patience(sites))
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    r = read_json(report, {}) or {}
    job.unlink(missing_ok=True), report.unlink(missing_ok=True)
    if r.get('problem') or not r:
        raise ValueError('OmniDeck 的登录没有读成：' + (r.get('problem') or '超过时间'))
    return r['sites']
