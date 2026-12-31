"""Phil's own voice: looks at the recordings in 我的声音/, prepares the best piece of each language and speaks with it.

Recordings and everything made from them stay on this computer."""
import subprocess, hashlib, time, wave
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import numpy as np
from core import *

BOX = HOME / '我的声音'
SIDES = dict(zh='中文', en='英文')
KINDS = {'.wav', '.m4a', '.mp3', '.flac', '.aac', '.ogg', '.opus', '.wma'}
CLONE, HEAR = VOICES / 'clone', VOICES / 'hear'
PY, MODEL = CLONE / 'env/Scripts/python.exe', CLONE / 'model'
NEED_MB, SHORT, LONG = 7000, 5, 20  # free graphics memory; seconds of a usable piece


def installed():
    return PY.is_file() and (MODEL / 'revision.txt').is_file()


def files(lang):
    d = BOX / SIDES[lang]
    return sorted(p for p in d.iterdir() if p.suffix.lower() in KINDS and p.is_file() and not p.is_symlink()) if d.is_dir() else []


def words(p):
    """What is said in the recording, as Phil wrote it in the text file of the same name."""
    t = p.with_suffix('.txt')
    if not t.is_file():
        return ''
    raw = t.read_bytes()[:20000]
    for code in ('utf-16',) if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else ('utf-8-sig', 'gb18030'):
        try:
            return ' '.join(raw.decode(code).split())
        except UnicodeError:
            continue
    return ''


def sound(p, clean=False):
    """clean: without the rumble and most of the steady noise of the room, which the model would imitate."""
    r = subprocess.run([str(FFMPEG), '-v', 'error', '-nostdin', '-i', str(p), '-vn', *(['-af', 'highpass=f=70,afftdn=nr=14:nf=-42:tn=1'] if clean else []), '-ac', '1', '-ar', '24000', '-f', 's16le', '-t', '3600', '-'], capture_output=True, timeout=300, creationflags=NO_WINDOW)
    if r.returncode or len(r.stdout) < 24000:
        raise ValueError('读不出声音')
    return np.frombuffer(r.stdout, '<i2').astype('float32') / 32768


def quality(a):
    """Remarks Phil can act on, and the level of every 20 ms."""
    n = len(a) // 480
    level = 20 * np.log10(np.sqrt((a[:n * 480].reshape(n, 480) ** 2).mean(1)) + 1e-6)
    speech, floor = np.percentile(level, 85), np.percentile(level, 8)
    out = []
    if (np.abs(a) > 0.985).mean() > 0.0005:
        out.append('有爆音，离麦克风远一点')
    if speech < -38:
        out.append('声音太小')
    if speech - floor < 16:
        out.append('背景声音偏大，或句子之间没有停顿')
    return out, level


def pieces(a, level):
    """The recording cut at its pauses into parts of at most LONG seconds."""
    if len(a) <= (LONG + 5) * 24000:
        return [(0, len(a))]
    floor, speech = np.percentile(level, 8), np.percentile(level, 85)
    quiet = np.convolve(level, np.ones(5) / 5, 'same') < floor + 0.4 * (speech - floor)  # measured against the noise of this room
    stops, k = [0], 0
    while k < len(quiet):
        if quiet[k]:
            j = k
            while j < len(quiet) and quiet[j]:
                j += 1
            if j - k >= 12:
                stops.append((k + j) // 2 * 480)
            k = j
        k += 1
    stops.append(len(a))
    out, begin = [], 0
    for s, e in zip(stops, stops[1:]):
        if e - stops[begin] > LONG * 24000 or e == stops[-1]:
            end = s if e - stops[begin] > LONG * 24000 else e
            if (end - stops[begin]) / 24000 >= SHORT:
                out.append((stops[begin], end))
            begin = stops.index(s)
    return out or [(0, LONG * 24000)]


def look(lang):
    """Every recording with its length and remarks, kept until the file changes."""
    cache, out, change = read_json(HOME / 'voice.json', {}) or {}, [], False
    for p in files(lang):
        s = p.stat()
        key = f'{lang}/{p.name}'
        mark = f'{s.st_size}-{s.st_mtime_ns}'
        if (cache.get(key) or {}).get('mark') != mark:
            try:
                a = sound(p)
                notes, _ = quality(a)
                cache[key] = dict(mark=mark, seconds=round(len(a) / 24000, 1), notes=notes + ([f'短于 {SHORT} 秒，用不上'] if len(a) < SHORT * 24000 else []))
            except (ValueError, OSError, subprocess.TimeoutExpired) as e:
                cache[key] = dict(mark=mark, seconds=0, notes=[str(e) if isinstance(e, ValueError) else '读不出声音'])
            change = True
        out.append(dict(name=p.name, text=words(p), **{k: cache[key][k] for k in ('seconds', 'notes')}))
    if change:
        write_json(HOME / 'voice.json', cache)
    return out


def usable(lang):
    return [x for x in look(lang) if x['seconds'] >= SHORT]


def ready():
    """{language to speak: language of the recording used}, empty without recordings."""
    if not installed():
        return {}
    have = [l for l in SIDES if usable(l)]
    return {l: l if l in have else have[0] for l in SIDES} if have else {}


def reference(side):
    """The clearest piece of the recordings of a language, as {path, text, lang}. A text is only given if it belongs to exactly this piece."""
    best = None
    for x in usable(side):
        p = BOX / SIDES[side] / x['name']
        a = sound(p, clean=True)
        _, level = quality(sound(p))
        parts = pieces(a, level)
        whole = len(parts) == 1 and parts[0] == (0, len(a))
        for s, e in parts:
            part = level[s // 480:max(e // 480, s // 480 + 1)]
            score = min(np.percentile(part, 85) - np.percentile(part, 8), 45) - 6 * len(x['notes']) + (12 if whole and x['text'] else 0) + min((e - s) / 24000, 15) * 0.6
            if best is None or score > best[0]:
                best = score, a[s:e], x['text'] if whole else ''
    _, a, text = best
    a = a / max(np.abs(a).max(), 1e-3) * 0.85
    key = hashlib.sha1(a.tobytes() + text.encode()).hexdigest()[:12]
    d = CLONE / 'ref'
    d.mkdir(parents=True, exist_ok=True)
    out = d / f'{side}-{key}.wav'
    if not out.is_file():
        with wave.open(str(out), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(24000)
            f.writeframes((a * 32767).astype('<i2').tobytes())
    memo = out.with_suffix('.json')
    if not text:
        text = (read_json(memo, {}) or {}).get('text') or ''
        if not text and listening():
            text = hear([str(out)], side, d)[str(out)]
            write_json(memo, dict(text=text))
    return dict(path=str(out), text=text, lang=side, key=hashlib.sha1(f'{key}|{text}'.encode()).hexdigest()[:12])


def listening():
    return (HEAR / 'revision.txt').is_file()


def hear(files, lang, work):
    """{file: what is said in it}"""
    if not files:
        return {}
    try:
        gpu = free_mb() > 3000
    except Exception:
        gpu = False
    size = len(files) if gpu else max(8, -(-len(files) // 6))
    groups = [files[k:k + size] for k in range(0, len(files), size)]

    def one(n):
        job, out = Path(work) / f'hear-{lang}-{n}.json', Path(work) / f'heard-{lang}-{n}.json'
        write_json(job, dict(model=str(HEAR), lang=lang, files=groups[n], out=str(out), cuda=str(CLONE / 'env/Lib/site-packages/torch/lib') if gpu else None))
        r = subprocess.run([str(MEDIA_PY), '-I', '-B', '-X', 'utf8', str(HERE / 'hear.py'), str(job)], capture_output=True, timeout=3000, creationflags=NO_WINDOW)
        if r.returncode:
            raise RuntimeError('语音识别没有完成：' + r.stderr.decode('utf-8', 'replace')[-300:])
        found = read_json(out)
        job.unlink()
        out.unlink()
        return found
    with ThreadPoolExecutor(6) as pool:
        return {k: v for part in pool.map(one, range(len(groups))) for k, v in part.items()}


def sounds(text, lang):
    """How a text sounds, so that numbers written differently and words of the same sound are equal."""
    if lang == 'en':
        return re.sub(r'[^a-z]', '', re.sub(r'percent|dollars', '', text.lower()))
    if str(VOICES / 'lib') not in sys.path:
        sys.path.insert(0, str(VOICES / 'lib'))
    import cn2an
    from pypinyin import lazy_pinyin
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


def free_mb():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        return int(r.stdout.split()[0])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0


def speak(items, lang, ref, work, note=lambda t: None, stop=lambda: False, seed=20):
    """Waits for the graphics card (AI Course uses it too), then speaks in one process."""
    if not items:
        return
    begin = time.time()
    while free_mb() < NEED_MB:
        if stop():
            raise InterruptedError()
        note(f'等显卡空出来（AI Course 或其他程序正在使用），已等 {int((time.time() - begin) / 60)} 分钟')
        time.sleep(30)
    note(f'用你的声音配音（{SIDES[lang]}，{len(items)} 句）')
    job = Path(work) / f'mine-{lang}.json'
    write_json(job, dict(model=str(MODEL), ref=ref, lang=lang, items=items, seed=seed))
    r = subprocess.run([str(PY), '-I', '-B', '-X', 'utf8', str(HERE / 'clone.py'), str(job)], capture_output=True, timeout=7200, creationflags=NO_WINDOW)
    if r.returncode:
        raise RuntimeError('用你的声音配音没有完成：' + r.stderr.decode('utf-8', 'replace')[-500:])


def sample(lang, text):
    """A short trial for the window."""
    use = ready()
    if not use:
        raise ValueError('还没有可用的录音' if installed() else '声音克隆还没有装好')
    out = HOME / 'days' / f'voice-test-{lang}.wav'
    out.parent.mkdir(exist_ok=True)
    speak([dict(text=text, path=str(out))], lang, reference(use[lang]), out.parent)
    return out
