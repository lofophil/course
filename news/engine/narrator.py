"""The narrators: a man who speaks Mandarin for Chinese and a man with a deep voice for English, made by a computer and never changed by
the program. Each language has its own, because a voice carries its accent along.

The samples in voices/narrator/ were spoken by the open Kokoro models (no real person's recording): narrator-zh is zm_009 of v1.1-zh as it is,
narrator-en is am_michael lowered by a tenth. Qwen3-TTS then speaks with them. A whole shot is spoken in one go, as people talk; pauses longer than the settings allow are
shortened, and every sentence is found again by listening, for the subtitles."""
import subprocess, time, wave
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import numpy as np
from core import *

CLONE, HEAR = VOICES / 'clone', VOICES / 'hear'
PY, MODEL = CLONE / 'env/Scripts/python.exe', CLONE / 'model'
NEED_MB, RATE, SIDES = 7000, 24000, dict(zh='中文', en='英文')


def sample_file(lang):
    return VOICES / config()['voice'][lang]['file']


def reference(lang):
    """The sample of the narrator of this language. If it is missing or another file, the work stops: the voice never changes by itself."""
    v, p = config()['voice'][lang], sample_file(lang)
    if not PY.is_file() or not (MODEL / 'revision.txt').is_file():
        raise ValueError('配音程序没有装好，已停下，没有改用其他声音')
    if not p.is_file() or sha(p) != v['sha256']:
        raise ValueError(f'{SIDES[lang]}固定男声的声音样板不见了或被改动，已停下，没有改用其他声音')
    return dict(path=str(p), text=v['text'], lang=lang, key=v['sha256'][:12])


def read(p):
    with wave.open(str(p)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype('float32') / 32768


def write(p, a):
    tmp = Path(str(p) + '.tmp')
    with wave.open(str(tmp), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
    os.replace(tmp, p)


# ---------------------------------------------------------------- without holes

def still(a, least=0.06):
    """The quiet places, in samples: [(from, to)]."""
    n = RATE // 100
    level = 20 * np.log10(np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-6)
    quiet = np.concatenate([[False], level < np.percentile(level, 85) - 30, [False]])
    edge = np.flatnonzero(quiet[1:] != quiet[:-1])
    return [(s * n, e * n) for s, e in zip(edge[::2], edge[1::2]) if (e - s) * n >= least * RATE]


def flow(raw, out, most):
    """The same words without silence around them and without a pause longer than `most` seconds, always equally loud."""
    a = read(raw)
    quiet, keep, at, soft = still(a), [], 0, RATE // 200
    edge = int(0.03 * RATE)
    for s, e in quiet:
        if s == 0:
            at = max(e - edge, 0)
        elif e >= len(a) // (RATE // 100) * (RATE // 100):
            a = a[:s + edge]
        elif e - s > most * RATE:
            half = int(most * RATE / 2)
            keep.append(a[at:s + half])
            at = e - half
    keep.append(a[at:])
    parts = []
    for k, p in enumerate(keep):
        p = p.copy()
        ramp = np.linspace(0, 1, min(soft, len(p)))
        p[:len(ramp)] *= ramp
        p[len(p) - len(ramp):] *= ramp[::-1]
        parts.append(p)
    a = np.concatenate(parts)
    loud = np.abs(a) > 0.02
    level = np.sqrt((a[loud] ** 2).mean()) if loud.any() else 1
    a = a * (0.13 / level)
    peak = np.abs(a).max()
    write(out, a * min(1, 0.95 / peak) if peak else a)


# ---------------------------------------------------------------- listening

def listening():
    return (HEAR / 'revision.txt').is_file()


def hear(files, lang, work):
    """{file: dict(text, words=[[from, to, word], ...])}"""
    if not files:
        return {}
    gpu = free_mb() > 5000
    many = 1 if gpu else min(6, -(-len(files) // 8))  # several at once are not faster on the graphics card
    groups = [files[k::many] for k in range(many)]

    def one(n):
        job, out = Path(work) / f'hear-{lang}-{n}.json', Path(work) / f'heard-{lang}-{n}.json'
        for card in ([True, False] if gpu else [False]):  # the graphics libraries sometimes end without a word; then the processor does it
            write_json(job, dict(model=str(HEAR), lang=lang, files=groups[n], out=str(out), cuda=str(CLONE / 'env/Lib/site-packages/torch/lib') if card else None))
            r = subprocess.run([str(MEDIA_PY), '-I', '-B', '-X', 'utf8', str(HERE / 'hear.py'), str(job)], capture_output=True, timeout=3000, creationflags=NO_WINDOW)
            if not r.returncode:
                break
        else:
            raise RuntimeError(f'语音识别没有完成（{r.returncode}）：' + r.stderr.decode('utf-8', 'replace')[-300:])
        found = read_json(out)
        job.unlink()
        out.unlink()
        return found
    with ThreadPoolExecutor(6) as pool:
        return {k: v for part in pool.map(one, range(len(groups))) for k, v in part.items()}


def sounds(text, lang):
    """How a text sounds, so that numbers written differently and words of the same sound are equal."""
    if lang == 'en':
        return re.sub(r'[^a-z]', '', re.sub(r'per ?cent|dollars', '', text.lower()))
    if str(VOICES / 'lib') not in sys.path:
        sys.path.insert(0, str(VOICES / 'lib'))
    import cn2an
    from pypinyin import lazy_pinyin
    text = re.sub(r'[A-Z]{2,}', lambda m: ' '.join(m[0]), text)  # "CNN" and "C N N" are said alike
    text = re.sub(r'(\d),(?=\d{3})', r'\1', text)
    text = re.sub(r'(\d{4})(?=年)', lambda m: ''.join('零一二三四五六七八九'[int(c)] for c in m[1]), text)
    text = re.sub(r'(\d+(?:\.\d+)?)%', lambda m: '百分之' + cn2an.an2cn(m[1]), text)
    text = re.sub(r'\d+(?:\.\d+)?', lambda m: cn2an.an2cn(m[0]) if len(m[0]) < 14 else '', text)
    return ' '.join(re.findall(r'[a-z]+', ' '.join(lazy_pinyin(text)).lower()))


def alike(text, heard, lang):
    a, b = sounds(text, lang), sounds(heard, lang)
    if lang == 'zh':
        a, b = a.split(), b.split()
    return SequenceMatcher(None, a, b, autojunk=False).ratio() if a else 1


def sentences(texts, heard, lang, a):
    """Where each sentence of a passage begins and ends, and what was heard of it: [dict(a, b, heard, alike)], in seconds."""
    units = (lambda t: list(sounds(t, 'en'))) if lang == 'en' else (lambda t: sounds(t, 'zh').split())
    long = len(a) / RATE
    told = [(u, n) for n, t in enumerate(texts) for u in units(t)]
    said = []  # every sound with its time
    words = heard.get('words') or []
    for k, (s, e, w) in enumerate(words):
        if re.fullmatch(r'\s*\d{4}\s*', w) and k + 1 < len(words) and words[k + 1][2].lstrip().startswith('年'):
            us = sounds(w.strip() + '年', 'zh').split()[:-1]
        else:
            us = units(w)
        said += [(u, s + (e - s) * i / len(us), s + (e - s) * (i + 1) / len(us)) for i, u in enumerate(us)]
    match = {}
    for m in SequenceMatcher(None, [u for u, _ in told], [u for u, _, _ in said], autojunk=False).get_matching_blocks():
        if m.size > (2 if lang == 'en' else 0):
            match.update({m.a + i: m.b + i for i in range(m.size)})
    quiet, cuts, last = [(s / RATE, e / RATE) for s, e in still(a)], [], 0.0
    for n in range(len(texts) - 1):
        edge = next((i for i, (_, k) in enumerate(told) if k > n), len(told))
        before, after = [i for i in match if i < edge], [i for i in match if i >= edge]
        l, r = max(before, default=None), min(after, default=None)
        t1 = said[match[l]][2] if l is not None else last
        t2 = said[match[r]][1] if r is not None else long
        gap = (r if r is not None else len(told)) - (l if l is not None else -1)
        guess = t1 + (t2 - t1) * ((edge - (l if l is not None else -1) - 0.5) / max(gap, 1))
        near = [(s, e) for s, e in quiet if t1 - 0.4 <= (s + e) / 2 <= t2 + 0.4 and s > last]
        s, e = max(near, key=lambda q: (q[1] - q[0]) - 0.35 * abs((q[0] + q[1]) / 2 - guess)) if near else (guess, guess)
        s, e = max(s, last + 0.05), max(e, last + 0.05)
        cuts.append((s, e))
        last = e
    out, begin = [], 0.0
    for n, t in enumerate(texts):
        end, nxt = cuts[n] if n < len(cuts) else (long, long)
        part = ('' if lang == 'zh' else ' ').join(w.strip() for s, e, w in words if begin - 0.05 <= (s + e) / 2 < nxt)
        out.append(dict(a=round(begin, 3), b=round(max(end, begin + 0.05), 3), heard=part, alike=round(alike(t, part, lang), 2)))
        begin = nxt
    return out


# ---------------------------------------------------------------- speaking

def free_mb():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        return int(r.stdout.split()[0])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0


def speak(items, lang, work, note=lambda t: None, stop=lambda: False, seed=20):
    """Waits for the graphics card (AI Course uses it too), then speaks in one process. items: [{text, path}]"""
    if not items:
        return
    ref, begin = reference(lang), time.time()
    while free_mb() < NEED_MB:
        if stop():
            raise InterruptedError()
        note(f'等显卡空出来（AI Course 或其他程序正在使用），已等 {int((time.time() - begin) / 60)} 分钟')
        time.sleep(30)
    note(f'配音（{SIDES[lang]}，{len(items)} 段）')
    job = Path(work) / f'speak-{lang}.json'
    write_json(job, dict(model=str(MODEL), ref=ref, lang=lang, items=sorted(items, key=lambda x: len(x['text'])), seed=seed))  # equally long ones together are faster
    r = subprocess.run([str(PY), '-I', '-B', '-X', 'utf8', str(HERE / 'clone.py'), str(job)], capture_output=True, timeout=7200, creationflags=NO_WINDOW)
    if r.returncode:
        raise RuntimeError('配音没有完成：' + r.stderr.decode('utf-8', 'replace')[-500:])


def audition(lang, text):
    """A short trial for the window."""
    raw, out = HOME / 'days' / f'voice-test-{lang}.raw.wav', HOME / 'days' / f'voice-test-{lang}.wav'
    out.parent.mkdir(exist_ok=True)
    speak([dict(text=text, path=str(raw))], lang, out.parent)
    flow(raw, out, config()['voice']['pause'])
    raw.unlink()
    (out.parent / f'speak-{lang}.json').unlink(missing_ok=True)
    return out
