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
DAY = re.compile(r'\d{4}-\d{2}-\d{2}')
NO_WINDOW = 0x08000000


def config():
    return json.loads((HERE.parent / 'config/news.json').read_text(encoding='utf-8'))


def sources():
    return json.loads((HERE.parent / 'config/sources.json').read_text(encoding='utf-8'))


def options():
    """What Phil chose in the window."""
    return {**dict(voice_en='af_heart', voice_zh='zf_001', my_voice=True, off=[], channels=['youtube', 'website', 'tiktok', 'instagram', 'facebook'], profile='', accounts={}, tiktok_privacy='PUBLIC_TO_EVERYONE', repo_sync=True, review_topics=True, omnideck=True, lens='auto', schedule=dict(on=False, start='07:00', publish='19:00', mode='manual')), **(read_json(HOME / 'options.json', {}) or {})}


def save_options(**change):
    with file_lock(HOME / 'options.lock'):
        write_json(HOME / 'options.json', {**options(), **change})


def folder(day):
    if not DAY.fullmatch(str(day or '')):
        raise ValueError('日期无效')
    return DAYS / day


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
