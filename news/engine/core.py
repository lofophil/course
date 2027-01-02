"""AI News · paths, configuration and the record of a day. Everything of a day lives in days/<date>/.

The shared programs of 00_Platform are only called, never changed: agent_cli (Claude Code and Codex), keys, publisher, youtube, gitsync."""
import sys, os, re, json, contextlib
from pathlib import Path
from datetime import datetime, timedelta, timezone
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]
from common import ROOT, now, read_json, write_json, file_lock, settings, save_settings, registry, append_usage, role_choice, cross_policy, CROSS, sha

HOME = Path(os.environ.get('AINEWS_HOME') or HERE.parent)  # another folder in the tests
DAYS, DATA, VOICES = HOME / 'days', HERE.parent / 'data', HERE.parent / 'voices'
MEDIA_ENV = Path(r'C:\ProgramData\miniconda3\envs\podcast-video')
MEDIA_PY, FFMPEG, FFPROBE = MEDIA_ENV / 'python.exe', MEDIA_ENV / 'Library/bin/ffmpeg.exe', MEDIA_ENV / 'Library/bin/ffprobe.exe'
CONT = ('EU', 'AF', 'AS', 'OC', 'NA', 'SA')
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
ISSUE = re.compile(DATE.pattern + r'(?:-pm)?')  # what can be published: 2027-01-03, the only edition of a day or its morning edition, and 2027-01-03-pm, its evening edition
DAY = re.compile(DATE.pattern + r'(?:-pm|-t\d{1,2})?')  # also 2027-01-01-t1: a trial run made by hand on that date, which is never published
EDITION = dict(am=dict(zh='早间版', en='Morning'), pm=dict(zh='晚间版', en='Evening'))
NO_WINDOW = 0x08000000


# Ordinary words that the key checks of the shared programs take for a key (2027-01-02, one of them stopped a whole day): "sk-" at the end of a word such as
# risk, Musk, task, desk or Maersk, or a company of the Korean SK group, and after it nothing but words and short numbers. A key has long mixed pieces.
PIECE = r'(?:[A-Za-z][a-zà-ÿ]{0,19}|[A-Z]{1,12}|\d{1,12}|[a-z0-9]{1,6})'
NUMBER = r'-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-z]{12,13}'   # the number of an article at the end of its address (Corriere della Sera), only after several words
SK = r'hynix|telecom|innovations?|group|square|networks|biopharm|biopharmaceuticals|bioscience|chemicals|ecoplant|energy|siltron|enmove|geo'
WORDY = re.compile(rf'(?:(?<=[a-zà-ÿ])sk|(?<=[A-Z])SK|(?<![A-Za-z0-9])(?:sk|SK)(?=-(?i:{SK})(?![A-Za-z0-9])))-(?={PIECE}(?:-{PIECE})*(?:(?:-{PIECE}){{3}}{NUMBER})?(?![A-Za-z0-9_-]))')
BEARER = re.compile(r'(?<!authorization: )(?<!authorization:)(?<!authorization\": \")(bearer)\s+(?=[A-Za-z][a-z]{0,11}(?:-[a-z]{1,12})?(?:[.,;:!?)"\'”’\\]*(?:\s|$)|[。，；：！？、）」])|[\u3400-\u9fff])', re.I)   # a flag bearer and ...
ADDRESS = re.compile(r'https?://[^\s"\'<>]+')


FIXED = ('voice', 'telling', 'commentary', 'rules')


def config():
    """The settings. What Phil approved and fixed (config/principles.json) counts, whatever news.json says: no update, role or
    slip changes the voices, the opening, the commentary or the rules. Only `news.py seal`, after Phil asked for a change, does."""
    cfg = json.loads((HERE.parent / 'config/news.json').read_text(encoding='utf-8'))
    return {**cfg, **{k: v for k, v in read_json(HERE.parent / 'config/principles.json', {}).get('fixed', {}).items() if k in FIXED}}


def key_of(kind, x):
    """The name under which a source keeps its record, whatever its address becomes: always made from the entry in config/."""
    return {'media': 'm:', 'official': 'o:', 'people': 'p:', 'company': 'c:'}[kind] + str(x.get('wikidata') or x['name'] if kind in ('people', 'company') else x.get('feed') or x['page'])


def renewed(kind, rows):
    """The list with what upkeep.py found out since: new addresses and accounts, new people, without what rests."""
    u, out, had = read_json(HOME / 'sources-update.json', {}) or {}, [], set()
    for x in rows + (u.get('added') or [] if kind == 'people' else (u.get('firms') or {}).get('added') or [] if kind == 'company' else []):
        k = key_of(kind, x)
        change = (u.get('change') or {}).get(k, {})
        y = {a: b for a, b in {**x, **change, 'key': k}.items() if b is not None}
        where = kind != 'people' and (y.get('feed') or y.get('page'))
        if k in (u.get('rest') or {}) or change and where and where in had:
            continue   # rests, or two entries have come to the same new address
        had.add(where)
        out.append(y)
    return out


def sources():
    d = json.loads((HERE.parent / 'config/sources.json').read_text(encoding='utf-8'))
    return dict(d, outlets=renewed('media', d['outlets']))


def options():
    """What Phil chose in the window."""
    return {**dict(off=[], channels=['youtube', 'website', 'tiktok', 'instagram', 'facebook'], profile='', accounts={}, tiktok_privacy='PUBLIC_TO_EVERYONE', repo_sync=True, review_topics=True, omnideck=True, lens='auto', schedule=dict(on=False, start='07:00', publish='19:00', mode='manual')), **(read_json(HOME / 'options.json', {}) or {})}


def save_options(**change):
    with file_lock(HOME / 'options.lock'):
        write_json(HOME / 'options.json', {**options(), **change})


def folder(day):
    if not DAY.fullmatch(str(day or '')):
        raise ValueError('日期无效')
    return DAYS / day


def date_of(day):
    return day[:10]


def trial(day):
    return '-t' in day


def edition(day):
    """'am' or 'pm' where a day has two editions (Phil, 2027-01-02), otherwise ''."""
    return 'pm' if day.endswith('-pm') else (read_json(folder(day) / 'day.json', {}) or {}).get('edition') or ''


def label_of(day, lang):
    return EDITION[e][lang] if (e := edition(day)) else ''


def rounds(plan):
    """The editions of a day as Phil set them: when each starts and when it goes out."""
    return [dict(end='', start=plan['start'], publish=plan['publish'])] + ([dict(end='-pm', **{k: plan['second'][k] for k in ('start', 'publish')})] if plan.get('second') else [])


def current(t=None):
    """The edition that belongs to this moment: from the start of the evening edition on, that one."""
    t, r = t or datetime.now(), rounds(options()['schedule'])
    return t.strftime('%Y-%m-%d') + (r[1]['end'] if len(r) > 1 and (t + timedelta(minutes=2)).strftime('%H:%M') >= r[1]['start'] else '')


def issues(below=None):
    """The names of all editions, oldest first; of a trial run those of the days before it."""
    names = sorted(p.name for p in DAYS.iterdir() if p.is_dir() and ISSUE.fullmatch(p.name)) if DAYS.is_dir() else []
    return [n for n in names if not below or n < (date_of(below) if trial(below) else below)]


def previous(day):
    """The edition before this one that chose its events, and until when it had searched: (name, time), or None."""
    for n in reversed(issues(day)):
        if (c := get(n, 'collect.json')) and get(n, 'events.json'):
            return n, utc(c['end'])


def load(day):
    r = read_json(folder(day) / 'day.json')
    if r is None:
        raise ValueError('没有这一天的记录')
    return r


@contextlib.contextmanager
def edit(day):
    p = folder(day) / 'day.json'
    with file_lock(p.with_suffix('.lock')):
        r = load(day)
        yield r
        r['updated'] = now()
        write_json(p, r)


def say(r, text):
    r['history'] = (r.get('history') or [])[-199:] + [dict(time=now(), text=str(text)[:600])]


def get(day, name, default=None):
    return read_json(folder(day) / name, default)


def put(day, name, data):
    write_json(folder(day) / name, data)


def utc(text):
    return datetime.fromisoformat(str(text).replace('Z', '+00:00')).astimezone(timezone.utc)
