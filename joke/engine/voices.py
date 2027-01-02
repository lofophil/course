"""AI Joke · the four fixed voices of the family, in English and Mandarin, and the program that listens to them.

The samples in cast/voices/ were spoken by the open Kokoro models that are already on this computer: no recording of a real person.
Qwen3-TTS of AI News then speaks with them. The model and its environment are only called."""
import difflib, unicodedata
from core import *
import course_media as media

NEWS = TOP / '10_AI_News/voices'
PY, MODEL, HEAR = NEWS / 'clone/env/Scripts/python.exe', NEWS / 'clone/model', NEWS / 'hear'
SAMPLES = CAST / 'voices'

SAME = dict(mei='may', mum='mom', mummy='mommy')  # one sound, two ways to write it


def refs():
    """Every sample with its text. A sample that is missing or was changed stops the work: a voice never changes by itself."""
    if not PY.is_file() or not (MODEL / 'revision.txt').is_file():
        raise media.Failed('AI News 的配音程序没有装好，已停下，没有改用其他声音')
    out = {}
    for name, v in config('voices')['samples'].items():
        p = SAMPLES / v['file']
        if not p.is_file() or sha(p) != v['sha256']:
            raise media.Failed(f'{name} 的固定声音样本不见了或被改动，已停下')
        out[name] = dict(path=str(p), text=v['text'])
    return out


def of(who):
    """The voice of a person: the one that Phil chose among the candidates, or the one it began with."""
    mine = options()['voices'].get(who)
    return mine if mine in config('voices')['choices'].get(who, []) else config('series')['people'][who]['voice']


def speak(items, work, stop=lambda: False, seed=20):
    """items: [(text, lang, person, wav path)]. Needs about 7 GB of the graphics card; the caller waits for it."""
    if not items:
        return
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    job = work / 'say.json'
    write_json(job, dict(model=str(MODEL), refs=refs(), seed=seed, items=[dict(text=t, lang=l, ref=of(w), path=str(p)) for t, l, w, p in items]))
    try:
        media.execute([PY, '-I', '-B', '-X', 'utf8', HERE / 'say.py', job], work, 20, stop, log=work / 'say.log')
    except media.Failed as e:
        raise media.Failed(f'配音程序出错：{e}') from None


def hear(files, lang, work):
    """{file: {text, words}} by the listening program of AI News, on the processor."""
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    job, out = work / f'hear-{lang}.json', work / f'heard-{lang}.json'
    write_json(job, dict(model=str(HEAR), lang=lang, files=[str(f) for f in files], out=str(out), cuda=None))
    media.execute([media.tools()['python_media'], '-I', '-B', '-X', 'utf8', TOP / '10_AI_News/engine/hear.py', job], work, 10, log=work / f'hear-{lang}.log')
    return read_json(out)


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()


def spelled(n):
    """24 as it is spoken; the listening program writes figures."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10 - 2] + (' ' + ONES[n % 10] if n % 10 else '')
    k, name = (100, 'hundred') if n < 1000 else (1000, 'thousand')
    return f'{spelled(n // k)} {name}' + (' ' + spelled(n % k) if n % k else '')


def plain(text, lang):
    text = unicodedata.normalize('NFKC', text)
    return ''.join(c for c in text if '\u4e00' <= c <= '\u9fff' or c.isalnum()) if lang == 'zh' else ' '.join(spelled(int(w)) if w.isdecimal() and len(w) < 6 else SAME.get(w, w) for w in re.findall(r"[a-z0-9']+", text.lower()))


def alike(told, heard, lang):
    """0–1. For Mandarin by sound, because the listening program often writes another character of the same sound."""
    a, b = plain(told, lang), plain(heard, lang)
    if lang == 'zh':
        a, b = sounds(a), sounds(b)
    return difflib.SequenceMatcher(None, a, b).ratio()


def sounds(text):
    """Syllables without tones, from the library that AI News uses."""
    if str(NEWS / 'lib') not in sys.path:
        sys.path.append(str(NEWS / 'lib'))
    try:
        from pypinyin import lazy_pinyin
    except ImportError:
        return list(text)
    return lazy_pinyin(text)
