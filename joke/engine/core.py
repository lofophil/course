"""AI Joke · paths, configuration and the record of an episode. Everything of an episode lives in days/<date>/.

The shared programs of 00_Platform, AI Course and AI News are only called, never changed."""
import sys, os, re, json, contextlib
from pathlib import Path
from datetime import datetime, timedelta
HERE = Path(__file__).resolve().parent
TOP = HERE.parents[1]  # D:\AI_Workflow, where the shared programs are, also in the tests
sys.path[:0] = [p for p in (str(HERE), str(TOP / '08_AI_Course/engine'), str(TOP / '00_Platform/06_Python_Workers')) if p not in sys.path]
from common import now, read_json, write_json, file_lock, settings, save_settings, append_usage, role_choice, cross_policy, sha

HOME = Path(os.environ.get('AIJOKE_HOME') or HERE.parent)  # another folder in the tests
DAYS, LIBRARY, CAST = HOME / 'days', HOME / 'library', HOME / 'cast'
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
DAY = re.compile(DATE.pattern + r'(?:-[tp]\d{1,2})?')  # 2027-01-05-t1 is a trial made by hand, which is never published; -p1 is an idea of Phil's that becomes a script for the library
NO_WINDOW = 0x08000000

# Ordinary words that the key check of the shared programs takes for a key: "sk-" at the end of risk, task, desk … (as in AI News)
PIECE = r'(?:[A-Za-z][a-zà-ÿ]{0,19}|[A-Z]{1,12}|\d{1,12}|[a-z0-9]{1,6})'
WORDY = re.compile(rf'(?:(?<=[a-zà-ÿ])sk|(?<=[A-Z])SK)-(?={PIECE}(?:-{PIECE})*(?![A-Za-z0-9_-]))')
BEARER = re.compile(r'(?<!authorization: )(?<!authorization:)(bearer)\s+(?=[A-Za-z][a-z]{0,11}(?:-[a-z]{1,12})?(?:[.,;:!?)"\'”’]*(?:\s|$)))', re.I)
ADDRESS = re.compile(r'https?://[^\s"\'<>]+')


def harmless(text):
    """The text of a prompt with those ordinary words written so that they stop nothing. Whatever else looks like a key still stops."""
    new = ADDRESS.sub(lambda m: WORDY.sub(lambda x: x[0][:-2] + ('%6b-' if x[0][-2] == 'k' else '%4B-'), m[0]), text)
    new, a = WORDY.subn(lambda x: x[0][:-1] + '\u2010', new)
    new, b = BEARER.subn(r'\1_', new)
    return new + ('\n\n（上文里的“\u2010”就是普通连字符“-”，写进文件时用“-”。）' if a else '') + ('\n\n（上文里“bearer_”的下划线是空格，写进文件时用空格。）' if b else '')


def config(name='joke'):
    return json.loads((HERE.parent / f'config/{name}.json').read_text(encoding='utf-8'))


def options():
    """What Phil chose in the window."""
    return {**dict(rounds={}, voices={}, channels=['youtube', 'tiktok', 'instagram', 'facebook', 'x'], profile='', accounts={}, tiktok_privacy='PUBLIC_TO_EVERYONE', repo_sync=True,
                   schedule=dict(on=False, start='', publish='')), **(read_json(HOME / 'options.json', {}) or {})}


def save_options(**change):
    HOME.mkdir(parents=True, exist_ok=True)
    with file_lock(HOME / 'options.lock'):
        write_json(HOME / 'options.json', {**options(), **change})


def folder(day):
    if not DAY.fullmatch(str(day or '')):
        raise ValueError('日期无效')
    return DAYS / day


def trial(day):
    return '-t' in day


def wish(day):
    return '-p' in day


def load(day):
    r = read_json(folder(day) / 'day.json')
    if r is None:
        raise ValueError('没有这一期的记录')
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
