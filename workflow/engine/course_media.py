"""AI Course · the programs of this computer: voices, subtitles, people and places (course_gen.py), teaching boards, film, checks,
short videos, handout PDF.

The script of an episode is the only source. The voices are made first; every other file takes its times from timing.json.
A result whose inputs did not change is kept, so a correction in one shot does not make everything again.

    python course_media.py script  <run> <ep01|sample>                # what the programs say about a script, and its length
    python course_media.py boards  <run> <ep01|sample>                # what the programs say about the storyboard
    python course_media.py preview <run> <ep01|sample> [s03 s04 …]    # small, quick rendering of the teaching boards, with the same checks"""
import sys, os, re, ast, json, time, math, wave, html, shutil, hashlib, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]
import agent_cli as cli
import course_gen as gen
from common import now, sha, write_json, read_json

NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
EDGE = Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
FONT, BOLD = r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\msyhbd.ttc'
RATE = 24000
SAMPLE = (12, 45)  # seconds of the sample, estimated from its text
LEAD, GAP, TAIL = 0.25, 0.28, 0.35  # silence before, between and after the sentences of a shot
KINDS = dict(talk='人物说话', scene='人物动作', board='教学画面')
CLEAN = {'manim', 'numpy', 'math', 'random', 'colorsys', 'itertools', 'functools', 'collections', 'dataclasses', 'typing', 'textwrap', 'string', 'datetime', 'fractions', 'decimal', 'statistics', 'stage', 'theme', '__future__'}
BANNED = {'open', 'exec', 'eval', 'compile', '__import__', 'globals', 'input', 'breakpoint'}


class Failed(cli.Paused):
    """A program could not do its work; the text says why."""


def tools():
    t = cli.toolbox()
    return {k: t.get(k) for k in ('python', 'python_media', 'ffmpeg', 'ffprobe')}


def execute(cmd, cwd, minutes, stop=lambda: False, check=True, log=None):
    """Run one program to its end; its own process tree is ended when the step is stopped or the time is over."""
    env = dict(cli._env(), OMP_NUM_THREADS='2', PYTHONIOENCODING='utf-8')
    log = Path(log) if log else Path(cwd) / f'out-{hashlib.md5(repr(cmd).encode()).hexdigest()[:12]}.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with open(log, 'wb') as out:
        p = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        why = None
        while p.poll() is None and not why:
            why = 'stopped' if stop() else 'timeout' if time.monotonic() - start > minutes * 60 else None
            try:
                p.wait(0.2 if time.monotonic() - start < 5 else 0.6)
            except subprocess.TimeoutExpired:
                pass
        if why and p.poll() is None:
            cli._kill(p)
            p.wait(20)
    text = log.read_bytes().decode('utf-8', 'replace').replace('\r', '')
    if why == 'stopped':
        raise cli.Swapped()
    if why:
        raise Failed(f'超过 {minutes} 分钟未完成，已停止')
    if check and p.returncode:
        raise Failed(text.strip()[-1800:] or f'退出码 {p.returncode}')
    return text


def many(jobs, size):
    """Run callables side by side; the first problem is raised after all have ended."""
    with ThreadPoolExecutor(max(1, size)) as pool:
        waiting = [pool.submit(j) for j in jobs]
    return [w.result() for w in waiting]


def replace(tmp, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(40):  # a player may still hold the old file for a moment
        try:
            return os.replace(tmp, target)
        except PermissionError:
            time.sleep(0.25)
    raise Failed(f'{target.name} 正被其他程序占用，请关闭播放器后重试')


def fingerprint(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update((sha(p) if isinstance(p, Path) else json.dumps(p, ensure_ascii=False, sort_keys=True)).encode() + b'\n')
    return h.hexdigest()


# ---------------------------------------------------------------- the script of an episode

def shots_of(data):
    return [x for c in data.get('chapters') or [] for x in c.get('shots') or []]


def live(data):
    """Shots with people, made by the video model."""
    return [s for s in shots_of(data) if s.get('kind') != 'board']


def sentences(shot):
    return [x for x in shot['say'] if isinstance(x, str)]


def size_of(text):
    """Width of a text in Chinese characters."""
    return sum(1 if ord(c) > 0x2e7f else 0.52 for c in text)


def words(text):
    return len(re.findall(r"[A-Za-z0-9][\w'.%-]*", text))


def shot_guess(s):
    return LEAD + TAIL + sum(float(x['pause']) if isinstance(x, dict) else words(x) / 2.4 + GAP for x in s['say'])


def guess_seconds(data):
    return sum(map(shot_guess, shots_of(data)))


def episode_problems(data, ep, cast, limits, minutes=None, seconds=None, sets=None):
    """What would stop the programs later, said to the author now. cast: ids of the characters; sets: ids of the places, when they
    exist already; minutes: planned length; seconds: (least, most)."""
    out = []
    if not isinstance(data, dict) or data.get('id') != ep:
        return [f'id 必须是 {ep}']
    chapters = data.get('chapters')
    if not isinstance(chapters, list) or not chapters or not all(isinstance(c, dict) and str(c.get('title') or '').strip() and isinstance(c.get('shots'), list) and c['shots'] for c in chapters):
        return ['chapters 每项要有 title 和至少一个镜头']
    lex = data.get('lexicon') or {}
    if not isinstance(lex, dict) or not all(isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip() for k, v in lex.items()):
        return ['lexicon 要写成 {"写法":"读法"}']
    foreign = lambda x: re.search(r'[\u3040-\u30ff\u3400-\u9fff]', str(x))
    if any(foreign(x) for x in (data.get('title'), *(c['title'] for c in chapters), *lex.values())):
        out.append('标题、章节名和读音要用英文')
    for n, s in enumerate(shots_of(data), 1):
        if not isinstance(s, dict) or s.get('id') != f's{n:02d}':
            return out + [f'第 {n} 个镜头的 id 应为 s{n:02d}，全集连续编号']
        sid, kind = s['id'], s.get('kind')
        if kind not in KINDS:
            return out + [f'{sid} 的 kind 只能是 ' + '、'.join(KINDS)]
        if s.get('who') not in cast:
            out.append(f'{sid} 的 who 要写一个说话人的编号：' + '、'.join(cast))
        say = s.get('say')
        if not isinstance(say, list) or not any(isinstance(x, str) for x in say):
            return out + [f'{sid} 没有台词或旁白 say']
        for x in say:
            if isinstance(x, dict):
                if set(x) != {'pause'} or not isinstance(x['pause'], (int, float)) or not 0.3 <= x['pause'] <= 8:
                    return out + [f'{sid} 的停顿要写成 {{"pause":秒}}，0.3–8 秒']
            elif not isinstance(x, str) or not x.strip():
                return out + [f'{sid} 有空的台词']
            else:
                if foreign(x):
                    out.append(f'{sid} 的台词要用英文：{x[:30]}')
                if words(x) > 32:
                    out.append(f'{sid} 的一句太长（{words(x)} 词，最多 32）：{x[:40]}…')
                if re.search(r'[<>{}\\]|https?:', x):
                    out.append(f'{sid} 的台词含有念不出来的符号：{x[:40]}')
        if not str(s.get('show') or '').strip():
            out.append(f'{sid} 没有写画面 show')
        if any(foreign(x) for x in s.get('text') or []):
            out.append(f'{sid} 的屏幕文字要用英文')
        if kind != 'board':
            if not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', str(s.get('set') or '')) or sets is not None and s['set'] not in sets:
                out.append(f'{sid} 的 set 要写一个场景编号' + ('：' + '、'.join(sets) if sets else '（小写英文）'))
            people = s.get('people') if kind == 'scene' else [s.get('who')]
            if not isinstance(people, list) or len(people) > 2 or not set(people) <= set(cast):
                out.append(f'{sid} 的 people 写画面里的人物编号，0–2 个')
            if shot_guess(s) > limits['live_seconds']:
                out.append(f'{sid} 估计 {shot_guess(s):.0f} 秒，有人物的镜头最多 {limits["live_seconds"]} 秒，请拆成几个镜头')
    guess, shots = guess_seconds(data), shots_of(data)
    if shots[0]['kind'] == 'board':
        out.append('第一个镜头要有人物，不要用教学画面开场')
    if (share := sum(shot_guess(s) for s in shots if s['kind'] == 'board') / guess) > limits['board_share'] and ep != 'sample':
        out.append(f'教学画面约占 {share:.0%}，最多 {limits["board_share"]:.0%}，请让人物来讲或演示')
    if minutes and not 0.6 * minutes * 60 <= guess <= 1.5 * minutes * 60:
        out.append(f'按词数估计约 {guess / 60:.1f} 分钟，方案是 {minutes:g} 分钟，请调整到相差三分之一以内')
    if seconds and not seconds[0] <= guess <= seconds[1]:
        out.append(f'按词数估计约 {guess:.0f} 秒，应在 {seconds[0]}–{seconds[1]} 秒之间')
    return out[:12]


def spoken(text, lexicon):
    if not lexicon:
        return text
    keys = sorted(lexicon, key=len, reverse=True)
    return re.sub('|'.join(re.escape(k) for k in keys), lambda m: f' {lexicon[m.group(0)]} ' if re.match(r'[A-Za-z]', lexicon[m.group(0)]) else lexicon[m.group(0)], text)


def cues(text, most=26):
    """Pieces of a sentence that fit on one subtitle line, cut at punctuation if possible."""
    parts, line = re.findall(r'[^，。！？；：、,!?;:]+[，。！？；：、,!?;:]*(?:[”’」）)"]*\s*)|.+', text), ''
    out = []
    for p in parts:
        if line and size_of(line + p) > most:
            out.append(line)
            line = ''
        line += p
        while size_of(line) > most * 1.15:  # no punctuation in it: cut between words or characters
            cut = next(i for i in range(1, len(line) + 1) if size_of(line[:i]) > most) - 1
            back = line.rfind(' ', 0, cut + 1)
            if back > cut * 0.5 or re.match(r'\w', line[cut:cut + 1]) and ord(line[cut]) < 128 and back > 0:
                cut = back + 1
            out.append(line[:cut])
            line = line[cut:]
    out.append(line)
    if len(out) > 1 and size_of(out[-1]) < 4 and size_of(out[-2] + out[-1]) <= most * 1.3:
        out[-2:] = [out[-2] + out[-1]]
    return [t for x in out if (t := x.strip())]


def cue_times(line):
    """[(start, end, text)] for one spoken sentence [start, end, text]."""
    a, b, text = line
    parts = cues(text)
    total, at, out = sum(map(size_of, parts)) or 1, a, []
    for p in parts:
        end = at + (b - a) * size_of(p) / total
        out.append((at, end, re.sub(r'[，。、；,;]+$', '', p) or p))
        at = end
    return out


# ---------------------------------------------------------------- voice and subtitles

def voice_file(voice):
    """The file of a voice: downloaded with the film studio, or already in the model folder of this computer."""
    places = [gen.STUDIO / f'voices/{voice["voice"]}.pt', *(Path.home() / '.cache/huggingface/hub/models--hexgrad--Kokoro-82M/snapshots').glob(f'*/voices/{voice["voice"]}.pt')]
    return next((p for p in places if p.is_file()), None)


def available(cfg):
    """Voices that really exist on this computer: {id: None or the reason why not}."""
    exe = tools()['python_media']
    if not exe or not (Path(exe).parent / 'Lib/site-packages/kokoro').is_dir():
        return {v['id']: '缺少配音程序 Kokoro' for v in cfg['voices']}
    return {v['id']: None if voice_file(v) else '声音文件还没有下载' for v in cfg['voices']}


def speak(items, rate, work, stop):
    """items: [(text, wav path, voice)]"""
    work.mkdir(parents=True, exist_ok=True)
    job = work / 'speak.json'
    write_json(job, dict(rate=rate, items=[dict(text=t, path=str(p), voice=str(voice_file(v))) for t, p, v in items]))
    try:
        execute([tools()['python_media'], '-I', '-B', '-X', 'utf8', HERE / 'speak.py', job], work, 30, stop, log=work / 'speak.log')
    except Failed as e:
        raise Failed(f'配音程序出错：{e}') from None


def load_wav(path):
    import numpy as np
    with wave.open(str(path)) as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
            raise Failed('配音格式不对')
        return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype('float32') / 32768


def trimmed(x):
    """Without the silence that speech programs add at both ends."""
    import numpy as np
    loud = np.flatnonzero(np.abs(x) > 0.008)
    if not len(loud):
        raise Failed('有一句配音是空的')
    pad = int(0.04 * RATE)
    return x[max(loud[0] - pad, 0):loud[-1] + pad]


def save_wav(path, x):
    import numpy as np
    tmp = path.with_suffix('.tmp')
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(tmp), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    replace(tmp, path)


def stamp(t, comma=','):
    ms = round(t * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{comma}{ms % 1000:03d}'


def clock(t):
    return f'{int(t) // 60:02d}:{int(t) % 60:02d}'


def srt(timing):
    rows = [(s['start'] + a, s['start'] + b, t) for s in timing['shots'] for line in s['lines'] for a, b, t in cue_times(line)]
    return ''.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n\n' for i, (a, b, t) in enumerate(rows, 1))


def paths(root, run, ep):
    sample = ep == 'sample'
    return dict(script=root / f'09_Documents/{run}/episodes/{ep}.json', timing=root / f'06_Audio/{run}/{ep}/timing.json', voice=root / f'06_Audio/{run}/{ep}/voice.wav',
                srt=root / f'07_Videos/{run}/subtitles/{ep}.srt', film=root / (f'07_Videos/{run}/sample/sample.mp4' if sample else f'07_Videos/{run}/episodes/{ep}.mp4'),
                frames=root / f'05_Images/{run}/frames/{ep}', keys=root / f'05_Images/{run}/keys/{ep}', board=root / f'09_Documents/{run}/shots/{ep}.json', assets=root / f'05_Images/{run}/assets', code=root / f'04_Code/{run}', work=root / f'12_Logs/{run}/media/{ep}', report=root / f'10_Quality_Control/{run}/film/{ep}.json')


def make_voice(root, run, ep, voices, rate, fps=25, stop=lambda: False, note=lambda t: None):
    """The voices of all characters in one track, with times and subtitles. voices: {character: voice}"""
    import numpy as np
    p = paths(root, run, ep)
    data = read_json(p['script'])
    say, lex = [s['say'] for s in shots_of(data)], data.get('lexicon') or {}
    who = [voices[s['who']] for s in shots_of(data)]
    mark = fingerprint([say, lex, who, rate, fps, [c['title'] for c in data['chapters']], [len(c['shots']) for c in data['chapters']], 'v2'])
    old = read_json(p['timing']) or {}
    if old.get('mark') == mark and p['voice'].is_file() and p['srt'].is_file():  # the sound stays, but a shot may have become a teaching board
        new = dict(old, voices={c: v['id'] for c, v in voices.items()}, shots=[dict(x, id=s['id'], kind=s['kind'], who=s['who']) for x, s in zip(old['shots'], shots_of(data))])
        if new != old:
            write_json(p['timing'], new)
        return new
    note(f'{len({v["id"] for v in who})} 个声音正在朗读 {sum(isinstance(x, str) for s in say for x in s)} 句')
    work = p['work'] / 'voice'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    items = [(spoken(x, lex), work / f'{n:02d}-{k:02d}.wav', who[n]) for n, s in enumerate(say) for k, x in enumerate(s) if isinstance(x, str)]
    speak(items, rate, work, stop)
    quiet = lambda sec: np.zeros(int(sec * RATE), 'float32')
    frame, sound, shots, at = RATE // fps, [], [], 0.0
    for n, s in enumerate(shots_of(data)):
        parts, lines, t = [quiet(LEAD)], [], LEAD
        for k, x in enumerate(s['say']):
            if isinstance(x, dict):
                parts.append(quiet(x['pause']))
                t += x['pause']
                continue
            if lines:
                parts.append(quiet(GAP))
                t += GAP
            y = trimmed(load_wav(work / f'{n:02d}-{k:02d}.wav'))
            lines.append([round(t, 3), round(t + len(y) / RATE, 3), x])
            parts.append(y)
            t += len(y) / RATE
        x = np.concatenate(parts + [quiet(TAIL)])
        x = np.concatenate([x, np.zeros(-len(x) % frame, 'float32')])  # whole pictures, so sound and picture never drift apart
        shots.append(dict(id=s['id'], kind=s['kind'], who=s['who'], start=round(at, 4), seconds=round(len(x) / RATE, 4), lines=lines))
        sound.append(x)
        at += len(x) / RATE
    first, heads = 0, []
    for c in data['chapters']:
        heads.append(dict(title=c['title'], start=shots[first]['start']))
        first += len(c['shots'])
    timing = dict(mark=mark, voices={c: v['id'] for c, v in voices.items()}, rate=rate, fps=fps, seconds=round(at, 3), chapters=heads, shots=shots)
    save_wav(p['voice'], np.concatenate(sound))
    p['srt'].parent.mkdir(parents=True, exist_ok=True)
    p['srt'].write_text(srt(timing), encoding='utf-8')
    write_json(p['timing'], timing)
    shutil.rmtree(work, ignore_errors=True)
    return timing


def voice_samples(root, run, cfg, stop, note):
    """The first sentences of the sample, read by every voice, so that Phil can choose by ear."""
    data = read_json(paths(root, run, 'sample')['script'])
    text = ' '.join(spoken(x, data.get('lexicon')) for x in [x for s in shots_of(data) for x in sentences(s)][:2])
    folder, why = root / f'06_Audio/{run}/voices', available(cfg)
    folder.mkdir(parents=True, exist_ok=True)
    have = [v for v in cfg['voices'] if not why[v['id']]]
    todo = [v for v in have if not (folder / f'{v["id"]}.wav').is_file() or not (folder / f'{v["id"]}.txt').is_file() or (folder / f'{v["id"]}.txt').read_text(encoding='utf-8') != text]
    if todo:
        note(f'试听声音 {len(todo)} 个')
        work = paths(root, run, 'sample')['work'] / 'voices'
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        speak([(text, work / f'{v["id"]}.wav', v) for v in todo], 'normal', work, stop)
        for v in todo:
            save_wav(folder / f'{v["id"]}.wav', trimmed(load_wav(work / f'{v["id"]}.wav')))
            (folder / f'{v["id"]}.txt').write_text(text, encoding='utf-8')
    for f in folder.iterdir():
        if f.stem not in {v['id'] for v in have}:
            f.unlink()
    return [v['id'] for v in have]


# ---------------------------------------------------------------- people, places and the storyboard

SIZES = {  # what the picture model is told: it takes a bare name of a shot too loosely
    'close-up': 'a close-up: the face fills most of the height of the picture, cut at the collar',
    'medium close-up': 'a medium close-up: the camera is near, head and chest fill the picture, the top of the head is just below the upper edge',
    'medium shot': 'a medium shot: the people are seen from the waist up and fill most of the height of the picture',
    'wide shot': 'a wide shot: the whole bodies and the place around them are seen',
    'over-the-shoulder': 'an over-the-shoulder shot: the camera looks past the blurred shoulder of one person at the face of the other',
    'insert': 'an insert: a near view of the object or the hands, no face'}
NEVER = re.compile(r'\b(nude|naked|topless|lingerie|sexy|erotic|child|children|kids?|teen\w*|toddlers?|bab(?:y|ies)|boys?|girls?|celebrit\w+|famous|looks? like|resembl\w+)\b', re.I)


def described(name, text, least, most):
    """What is wrong with a picture description."""
    text = str(text or '').strip()
    if not least <= len(text) <= most:
        return [f'{name} 要有 {least}–{most} 个字符（现在 {len(text)}）']
    if re.search(r'[\u3400-\u9fff]', text):
        return [f'{name} 要用英文写']
    if m := NEVER.search(text):
        return [f'{name} 不能写「{m.group(0)}」：只用虚构的成年人物，不模仿真人，不写裸露']
    return []


def look_problems(look, cast):
    """look.json: the style of the series, how every character looks, and the places."""
    if not isinstance(look, dict) or not isinstance(look.get('people'), dict) or not isinstance(look.get('sets'), dict):
        return ['要有 style、people 和 sets']
    out = described('style', look.get('style'), 30, 400)
    if set(look['people']) != set(cast):
        out.append('people 要正好包含这些人物：' + '、'.join(cast))
    for c, x in look['people'].items():
        for k in ('look', 'wear'):
            out += described(f'{c} 的 {k}', x.get(k) if isinstance(x, dict) else '', 20, 500)
    if not 1 <= len(look['sets']) <= 8:
        out.append('sets 要有 1–8 个场景')
    for k, x in look['sets'].items():
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', k):
            out.append(f'场景编号 {k} 只能用小写英文、数字和连字符')
        out += described(f'场景 {k} 的 prompt', x.get('prompt') if isinstance(x, dict) else '', 40, 700)
    return out[:12]


def boards_problems(data, ep, script):
    """The storyboard: one entry for every shot with people."""
    want = [s['id'] for s in live(script)]
    if not isinstance(data, dict) or data.get('id') != ep or not isinstance(data.get('shots'), list) or [x.get('id') if isinstance(x, dict) else None for x in data['shots']] != want:
        return [f'id 要写 {ep}，shots 按顺序包含每个有人物的镜头：' + '、'.join(want)]
    out = []
    for x in data['shots']:
        if x.get('size') not in SIZES:
            out.append(f'{x["id"]} 的 size 只能是 ' + '、'.join(SIZES))
        if not isinstance(x.get('take', 1), int) or not 1 <= x.get('take', 1) <= 99:
            out.append(f'{x["id"]} 的 take 是 1–99 的整数')
        out += described(f'{x["id"]} 的 frame', x.get('frame'), 60, 900) + described(f'{x["id"]} 的 motion', x.get('motion'), 20, 600)
    return out[:12]


def places(root, run):
    return dict(look=root / f'09_Documents/{run}/look/look.json', cast=root / f'05_Images/{run}/cast', sets=root / f'05_Images/{run}/sets')


def seed_of(*parts):
    """The same description always gives the same picture; another take gives another one."""
    return int(hashlib.sha256('|'.join(map(str, parts)).encode()).hexdigest()[:12], 16)


def kept(target, mark):
    side = read_json(target.with_suffix('.json')) or {}
    return target.is_file() and side.get('mark') == mark and side.get('file') == sha(target)


def keep(target, mark, **more):
    write_json(target.with_suffix('.json'), dict(more, mark=mark, file=sha(target)))


def is_blank(path):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGB')).std(axis=(0, 1)).max() < 3


def make_cast(root, run, look, crew, note=lambda t: None):
    """A picture of every character and of every empty place. All later pictures refer to them, so faces and rooms stay the same."""
    p, todo = places(root, run), []
    for c, x in look['people'].items():
        todo.append((p['cast'] / f'{c}.png', f'Photorealistic studio portrait photograph of one fictional adult person. {x["look"]} Wearing {x["wear"]} Seen from the waist up, facing the camera, relaxed friendly expression, mouth closed, hands not visible, plain light grey background, soft even light, natural skin texture. One person only, no logos, no text.', 896, 1152, f'人物 {c}'))
    for k, x in look['sets'].items():
        todo.append((p['sets'] / f'{k}.png', f'Photorealistic film still of an empty location without any people. {x["prompt"]} {look["style"]} Eye level, clear foreground where a person could stand, realistic proportions. No people, no logos, no brand names, no readable text.', 1280, 720, f'场景 {k}'))
    for target, prompt, w, h, name in todo:
        take = int((look['people'].get(target.stem) or look['sets'].get(target.stem) or {}).get('take') or 1)
        mark = fingerprint([prompt, w, h, take, gen.VERSION])
        if not kept(target, mark):
            note('生成' + name)
            crew.studio().picture(prompt, target, w, h, seed_of(prompt, take))
            keep(target, mark, prompt=prompt)
    names = {t.name for t, *_ in todo}
    for f in [f for d in (p['cast'], p['sets']) if d.is_dir() for f in d.iterdir()]:
        if f.with_suffix('.png').name not in names:
            f.unlink()  # a character or place that no longer exists
    return [f'{name}是空白图片' for t, _, _, _, name in todo if is_blank(t)]


def make_keys(root, run, ep, cfg, crew, stop=lambda: False, note=lambda t: None):
    """The first picture of every shot with people, and sheets to look at. Returns problems for the director."""
    p, q = paths(root, run, ep), places(root, run)
    script, look, plan = read_json(p['script']), read_json(q['look']), read_json(p['board'])
    shots, folder, todo = {s['id']: s for s in live(script)}, p['keys'], []
    for x in plan['shots']:
        s = shots[x['id']]
        people = s['people'] if s['kind'] == 'scene' else [s['who']]
        refs = [q['cast'] / f'{c}.png' for c in people] + [q['sets'] / f'{s["set"]}.png']
        who = ' '.join(f'Picture {n} shows {c}.' for n, c in enumerate(people, 1))
        same = f' Keep the face, hair, age, body and clothes of {" and ".join(people)} exactly as in the pictures.' if people else ''
        only = {0: 'No people.', 1: f'{people[0]} is the only person.' if people else '', 2: f'Exactly two people: {" and ".join(people)}.'}[len(people)]
        if x['size'] == 'over-the-shoulder' and len(people) == 1:
            only = f'{people[0]} is the only person whose face is seen.'
        prompt = f'{who} Picture {len(refs)} shows the location. Create one photorealistic film still, {SIZES[x["size"]]}. {x["frame"].strip()}{same} {only} It is the same location with the same furniture and light as in the picture, only the camera is placed for this shot; do not add or double any furniture. {look["style"]} No subtitles, no captions, no readable text, no logos, no brand marks, no watermark.'.strip()
        todo.append((folder / f'{x["id"]}.png', prompt, refs, x.get('take', 1)))
    for n, (target, prompt, refs, take) in enumerate(todo, 1):
        mark = fingerprint([prompt, take, gen.VERSION], *refs)
        if not kept(target, mark):
            if stop():
                raise cli.Swapped()
            note(f'生成首帧 {n}/{len(todo)}')
            crew.studio().edit(prompt, refs, target, 1280, 720, seed_of(prompt, take))
            keep(target, mark, prompt=prompt)
    names = {t.stem for t, *_ in todo}
    for f in folder.glob('*') if folder.is_dir() else []:
        if f.stem not in names:
            f.unlink()
    key_sheets(folder, [t for t, *_ in todo], shots)
    return [f'{t.stem} 的首帧是空白图片' for t, *_ in todo if is_blank(t)]


def key_sheets(folder, pictures, shots):
    """Six first pictures on a page, with the shot and what is said in it."""
    from PIL import Image, ImageDraw
    for i in range(0, len(pictures), 6):
        part = pictures[i:i + 6]
        sheet = Image.new('RGB', (1920, 600 * math.ceil(len(part) / 3)), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        for k, f in enumerate(part):
            x, y, s = k % 3 * 640, k // 3 * 600, shots[f.stem]
            sheet.paste(Image.open(f).convert('RGB').resize((640, 360)), (x, y))
            for n, row in enumerate([f'{f.stem} · {s["kind"]} · {s["set"]}'] + wrap(' '.join(sentences(s)), font(20), 610)[:6]):
                d.text((x + 10, y + 368 + n * 30), row, font=font(20), fill=(0, 0, 0))
        sheet.save(folder / f'sheet-{i // 6 + 1:02d}.jpg', quality=90)


def make_move(root, run, ep, s, x, cfg, crew, target, mark):
    """One shot with people: the first picture moves for exactly as long as its sound."""
    import numpy as np
    p, video = paths(root, run, ep), cfg['video']
    folder = target.parent
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    sound = load_wav(p['voice'])[round(s['start'] * RATE):round((s['start'] + s['seconds']) * RATE)]
    talk = s['kind'] == 'talk'
    save_wav(folder / 'sound.wav', np.concatenate([sound if talk else np.zeros_like(sound), np.zeros(RATE * 4, 'float32')]))  # some silence, because the last piece is always complete
    action = 'The person speaks to the listener with natural lip movements, small head movements and calm gestures.' if talk else 'Nobody speaks, mouths stay closed.'
    crew.studio().move(f'{x["motion"].strip()} {action} Realistic live-action film, natural movement, stable faces and hands, steady camera.', p['keys'] / f'{s["id"]}.png', folder / 'sound.wav', s['seconds'], folder / 'made.mp4',
                       video['live_width'], video['live_height'], seed_of(x['motion'], x.get('take', 1)), 1.0 if talk else 0.0)
    W, H, fps = video['width'], video['height'], video['fps']
    execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-i', folder / 'made.mp4', '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.5:5:5:0,fps={fps},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={round(s["seconds"] * fps)},setpts=PTS-STARTPTS',
             '-an', *H264[:-4], '-g', '25', '-threads', '8', '-r', str(fps), target], folder, 10, crew.stop, log=folder / 'fit.log')
    write_json(folder / 'mark.json', dict(mark=mark))


# ---------------------------------------------------------------- rendering of teaching boards

def scene_problems(path, shots=None):
    """Scene files only draw. This finds mistakes and unwanted habits; it is no protection against a hostile program."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8-sig'))
    except (SyntaxError, ValueError, OSError) as e:
        return [f'{Path(path).name} 不是有效的 Python：{e}']
    out, classes = [], {}
    for n in ast.walk(tree):
        names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ''] if isinstance(n, ast.ImportFrom) else []
        out += [f'{Path(path).name} 第 {n.lineno} 行：动画代码不能导入 {m}' for m in names if m.split('.')[0] not in CLEAN]
        if isinstance(n, ast.Name) and n.id in BANNED:
            out.append(f'{Path(path).name} 第 {n.lineno} 行：动画代码不能使用 {n.id}，读取图片请用 asset()')
        if isinstance(n, ast.Name) and n.id in ('MathTex', 'Tex', 'SingleStringMathTex', 'BulletedList', 'Title'):
            out.append(f'{Path(path).name} 第 {n.lineno} 行：本机没有 LaTeX，{n.id} 不能用，请用 Text')
        if isinstance(n, ast.Attribute) and n.attr.startswith('__') and n.attr not in ('__init__', '__name__', '__class__'):
            out.append(f'{Path(path).name} 第 {n.lineno} 行：不能使用 {n.attr}')
    for n in tree.body:
        if isinstance(n, ast.ClassDef):
            classes[n.name] = {f.name for f in n.body if isinstance(f, ast.FunctionDef)}
    if shots is not None:
        if missing := [s.upper() for s in shots if s.upper() not in classes]:
            out.append(f'{Path(path).name} 缺少镜头 {"、".join(missing[:12])}')
        out += [f'{Path(path).name} 的 {c} 不要改写 construct，请写 play_shot()' for c in classes if re.fullmatch(r'S\d+', c) and 'construct' in classes[c]]
    return out[:15]


def install_stage(code):
    code.mkdir(parents=True, exist_ok=True)
    target, text = code / 'stage.py', (HERE / 'stage.py').read_bytes()
    if not target.is_file() or target.read_bytes() != text:
        target.write_bytes(text)


def background(code):
    m = re.search(r'''(?m)^BACKGROUND\s*=\s*(?:ManimColor\()?["'](#[0-9A-Fa-f]{6})["']''', (code / 'theme.py').read_text(encoding='utf-8-sig'))
    return m.group(1) if m else None


def render(root, run, ep, timing, video, out, limits, shots=None, stop=lambda: False, note=lambda t: None):
    """Render shots side by side. Returns {shot: [problems]}."""
    p = paths(root, run, ep)
    install_stage(p['code'])
    chosen = [s for s in timing['shots'] if not shots or s['id'] in shots]
    reports = out / 'reports'
    shutil.rmtree(reports, ignore_errors=True)
    reports.mkdir(parents=True)
    p['assets'].mkdir(parents=True, exist_ok=True)
    job = out / 'job.json'
    write_json(job, dict(module=ep, out=str(out), reports=str(reports), assets=str(p['assets']), width=video['width'], height=video['height'], fps=video['fps'], shots={s['id']: dict(seconds=s['seconds'], lines=s['lines']) for s in timing['shots']}))
    ready, found = [], {}

    def one(s):
        def run_it():
            if stop():
                raise cli.Swapped()
            try:
                execute([tools()['python_media'], '-I', '-B', '-X', 'utf8', HERE / 'render_shot.py', job, s['id'], p['code']], out, limits['shot_minutes'], stop, log=out / f'{s["id"]}.log')
                r = read_json(reports / f'{s["id"]}.json') or {}
                found[s['id']] = list(r.get('problems') or [])
                if r.get('still', 0) > video['still_seconds']:
                    found[s['id']].append(f'画面连续 {r["still"]:.0f} 秒没有变化（最多 {video["still_seconds"]} 秒）')
            except Failed as e:
                found[s['id']] = [f'渲染失败：{e}']
            ready.append(s['id'])
            note(f'渲染镜头 {len(ready)}/{len(chosen)}')
        return run_it
    note(f'渲染镜头 0/{len(chosen)}')
    many([one(s) for s in chosen], limits['processes'])
    return {s['id']: found[s['id']] for s in chosen}


def told(found, timing):
    start = {s['id']: s['start'] for s in timing['shots']}
    return [f'{k}（{clock(start[k])} 开始）{x}' for k, xs in found.items() for x in xs[:6]]


# ---------------------------------------------------------------- pictures with text

def font(size, bold=False):
    from PIL import ImageFont
    return ImageFont.truetype(BOLD if bold else FONT, size)


def wrap(text, f, width):
    out = ['']
    for piece in re.findall(r'[A-Za-z0-9][\w\'.%/+-]*\s*|.', text):
        if out[-1] and f.getlength((out[-1] + piece).rstrip()) > width:
            out.append('')
        out[-1] += piece if out[-1] else piece.lstrip()
    return [x.strip() for x in out if x.strip()]


def label(path, text, size, width, bold=False, box=True, colour=(255, 255, 255)):
    """Transparent PNG with centred text; returns its size."""
    from PIL import Image, ImageDraw
    f = font(size, bold)
    lines = wrap(text, f, width - size)
    high = round(size * 1.38)
    w, h = round(max(f.getlength(x) for x in lines) + size), high * len(lines) + round(size * .35)
    w, h = w + w % 2, h + h % 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=round(size * .25), fill=(8, 12, 20, 175))
    for i, x in enumerate(lines):
        d.text((w / 2, round(size * .17) + high * (i + .5)), x, font=f, fill=(*colour, 255), anchor='mm')
    im.save(path)
    return w, h


# ---------------------------------------------------------------- film

def loudness(path, stop, work):
    """Integrated loudness and true peak, measured by FFmpeg."""
    text = execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], work, 10, stop, log=work / 'loud.log')
    return {k: float(v) for k, v in json.loads(text[text.rindex('{'):text.rindex('}') + 1]).items() if re.fullmatch(r'-?[\d.]+', str(v))}


def loud_filter(m, level):
    return f'loudnorm=I={level}:TP=-1.5:LRA=11:measured_I={m["input_i"]}:measured_TP={m["input_tp"]}:measured_LRA={m["input_lra"]}:measured_thresh={m["input_thresh"]}:offset={m["target_offset"]}:linear=true,aresample=48000'


H264 = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '50', '-threads', '8']


def join(segments, sound, target, work, level, stop, title=''):
    """Segments of the same format and one sound track become one MP4."""
    (work / 'list.txt').write_text(''.join(f"file '{s.name}'\n" for s in segments), encoding='utf-8')
    tmp = work / 'joined.mp4'
    execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-i', sound, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', loud_filter(loudness(sound, stop, work), level),
             '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-metadata', 'title=' + title, '-metadata', 'comment=AI-generated people, voices and pictures', '-movflags', '+faststart', '-shortest', tmp], segments[0].parent if segments else work, 20, stop, log=work / 'join.log')
    replace(tmp, target)


def probe(path):
    out = subprocess.run([tools()['ffprobe'], '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], capture_output=True, timeout=60, creationflags=NO_WINDOW)
    data = json.loads(out.stdout or b'{}')
    return next((s for s in data.get('streams', []) if s['codec_type'] == 'video'), {}), next((s for s in data.get('streams', []) if s['codec_type'] == 'audio'), {}), float((data.get('format') or {}).get('duration') or 0)


def film_problems(path, width, height, fps, seconds, level, stop, work):
    """Read the finished file again, as a player would."""
    v, a, length = probe(path)
    out = []
    if (v.get('codec_name'), v.get('width'), v.get('height'), v.get('pix_fmt')) != ('h264', width, height, 'yuv420p'):
        out.append(f'画面格式不对：{v.get("codec_name")} {v.get("width")}×{v.get("height")} {v.get("pix_fmt")}')
    if v.get('r_frame_rate') != f'{fps}/1':
        out.append(f'帧率不对：{v.get("r_frame_rate")}')
    if a.get('codec_name') != 'aac':
        out.append('没有 AAC 声音')
    if abs(length - seconds) > 0.35 or abs(float(v.get('duration') or 0) - float(a.get('duration') or 0)) > 0.35:
        out.append(f'长度不对：文件 {length:.1f} 秒，画面 {float(v.get("duration") or 0):.1f} 秒，声音 {float(a.get("duration") or 0):.1f} 秒，应为 {seconds:.1f} 秒')
    bad = execute([tools()['ffmpeg'], '-v', 'error', '-i', path, '-f', 'null', '-'], work, 20, stop, check=False, log=work / 'decode.log').strip()
    if bad:
        out.append('不能完整解码：' + bad[:300])
    m = loudness(path, stop, work)
    if abs(m['input_i'] - level) > 1.5 or m['input_tp'] > -0.5:
        out.append(f'响度 {m["input_i"]:.1f} LUFS、峰值 {m["input_tp"]:.1f} dB，超出范围')
    return out, dict(seconds=round(length, 2), loudness=m['input_i'], peak=m['input_tp'], width=v.get('width'), height=v.get('height'), fps=fps, bytes=Path(path).stat().st_size)


def frames(film, timing, folder, work, stop, most=126):
    """One picture at the end of every sentence, and sheets of nine with their times. Returns blank ones."""
    import numpy as np
    from PIL import Image, ImageDraw
    todo = [(s['start'] + b - 0.12, s['id'], n) for s in timing['shots'] for n, (a, b, t) in enumerate(s['lines'], 1)]
    if len(todo) > most:
        step = len(todo) / most
        todo = [todo[int(i * step)] for i in range(most)]
    tmp = work / 'frames'
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    names = [f'{s}-{n}.jpg' for t, s, n in todo]  # no time in the name: a link from the handout stays valid with another voice
    many([lambda t=t, n=n: execute([tools()['ffmpeg'], '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', film, '-frames:v', '1', '-vf', 'scale=960:-2', '-q:v', '3', tmp / n], tmp, 3, stop, log=work / 'grab' / (n + '.log')) for (t, _, _), n in zip(todo, names)], 8)
    blank = []
    for i in range(0, len(names), 9):
        sheet = Image.new('RGB', (1920, 1080))
        d = ImageDraw.Draw(sheet)
        for k, n in enumerate(names[i:i + 9]):
            im = Image.open(tmp / n).convert('RGB')
            if np.asarray(im)[:round(im.height * .84)].std(axis=(0, 1)).max() < 1.2:
                blank.append(f'{clock(todo[i + k][0])}（{todo[i + k][1]} 第 {todo[i + k][2]} 句）画面是空的')
            x, y = k % 3 * 640, k // 3 * 360
            sheet.paste(im.resize((640, 360)), (x, y))
            d.rectangle((x, y, x + 150, y + 26), fill=(0, 0, 0))
            d.text((x + 6, y + 2), f'{clock(todo[i + k][0])}  {todo[i + k][1]}-{todo[i + k][2]}', font=font(17), fill=(255, 220, 90))
        sheet.save(tmp / f'sheet-{i // 9 + 1:02d}.jpg', quality=88)
    shutil.rmtree(folder, ignore_errors=True)
    folder.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(tmp), str(folder))
    return blank


def shot_marks(root, run, ep, cfg, timing):
    """What every shot depends on. Only shots whose mark changed are made again."""
    p, video, plan = paths(root, run, ep), cfg['video'], {x['id']: x for x in (read_json(paths(root, run, ep)['board']) or {}).get('shots') or []}
    used = sorted(f for f in p['assets'].rglob('*') if f.is_file()) if p['assets'].is_dir() else []
    mine = [[f.relative_to(p['assets']).as_posix(), sha(f)] for f in used if f.relative_to(p['assets']).parts[0] in (ep, 'sample', 'shared') or len(f.relative_to(p['assets']).parts) == 1]
    size, voice, out = [video[k] for k in ('width', 'height', 'fps')], load_wav(p['voice']), {}
    for s in timing['shots']:
        if s['kind'] == 'board':
            out[s['id']] = fingerprint(p['code'] / 'theme.py', p['code'] / 'scenes' / f'{ep}.py', HERE / 'stage.py', size, mine, s['id'], s['seconds'], s['lines'], 'v2')
        else:
            sound = voice[round(s['start'] * RATE):round((s['start'] + s['seconds']) * RATE)]
            out[s['id']] = fingerprint(p['keys'] / f'{s["id"]}.png', [plan[s['id']]['motion'], plan[s['id']].get('take', 1)], size, [video['live_width'], video['live_height']], s['kind'], s['seconds'],
                                       hashlib.sha256(sound.tobytes()).hexdigest() if s['kind'] == 'talk' else '', gen.VERSION)
    return out


def make_film(root, run, ep, cfg, crew, stop=lambda: False, note=lambda t: None):
    """Teaching boards, moving people, subtitles and sound become the film, which is checked. Returns (problems for the director, report)."""
    p, video, limits = paths(root, run, ep), cfg['video'], cfg['limits']
    timing, scene, theme = read_json(p['timing']), p['code'] / 'scenes' / f'{ep}.py', p['code'] / 'theme.py'
    boards = [s['id'] for s in timing['shots'] if s['kind'] == 'board']
    if bad := scene_problems(theme) + scene_problems(scene, boards):
        return bad, {}
    marks = shot_marks(root, run, ep, cfg, timing)
    mark = fingerprint(timing['mark'], marks, video, 'v2')
    old = read_json(p['report']) or {}
    if old.get('mark') == mark and p['film'].is_file() and p['frames'].is_dir() and old.get('film') == sha(p['film']):
        return [], old
    raw = p['work'] / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    for d in raw.iterdir():
        if d.is_dir() and d.name not in marks and d.name != 'reports':
            shutil.rmtree(d)
    fresh = lambda sid: (raw / sid / 'shot.mp4').is_file() and (read_json(raw / sid / 'mark.json') or {}).get('mark') == marks[sid]
    if todo := [b for b in boards if not fresh(b)]:  # quick and cheap, so before the people
        for b in todo:
            shutil.rmtree(raw / b, ignore_errors=True)
        found = render(root, run, ep, timing, video, raw, limits, shots=todo, stop=stop, note=note)
        for b in todo:
            if not found[b]:
                shutil.rmtree(raw / b / 'media', ignore_errors=True)
                write_json(raw / b / 'mark.json', dict(mark=marks[b]))
        if bad := told(found, timing):
            return bad, {}
    plan, todo = {x['id']: x for x in (read_json(p['board']) or {}).get('shots') or []}, [s for s in timing['shots'] if s['kind'] != 'board' and not fresh(s['id'])]
    left, begin = sum(s['seconds'] for s in todo), time.monotonic()
    total = left
    for n, s in enumerate(todo, 1):
        if stop():
            raise cli.Swapped()
        spent = time.monotonic() - begin
        rest = left * (spent / (total - left) if n > 1 else video['live_pace'])
        note(f'生成人物镜头 {n}/{len(todo)}，约还需 {rest / 60:.0f} 分钟')
        make_move(root, run, ep, s, plan[s['id']], cfg, crew, raw / s['id'] / 'shot.mp4', marks[s['id']])
        left -= s['seconds']
    crew.close()  # the card is free while the film is put together
    note('加字幕，合成声音')
    work = p['work'] / 'film'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    fps, ready = video['fps'], []
    hint = label(work / 'ai.png', video['ai_label'], 26, 900)

    def segment(s):
        def run_it():
            rows = [c for line in s['lines'] for c in cue_times(line)]
            inputs, chain, last = [], [f'[0:v]fps={fps},tpad=stop_mode=clone:stop_duration=3[v0]'], 'v0'
            for i, (a, b, text) in enumerate(rows, 1):
                png = work / f'{s["id"]}-{i}.png'
                w, h = label(png, text, 42, video['width'] - 160)
                inputs += ['-i', png]
                chain.append(f"[{last}][{i}:v]overlay={(video['width'] - w) // 2}:{video['height'] - 44 - h}:enable='between(t,{a:.3f},{b - .001:.3f})'[v{i}]")
                last = f'v{i}'
            if s is timing['shots'][0]:
                inputs += ['-i', work / 'ai.png']
                chain.append(f"[{last}][{len(rows) + 1}:v]overlay={video['width'] - 40 - hint[0]}:36:enable='lt(t,{video['ai_label_seconds']})'[ai]")
                last = 'ai'
            chain.append(f'[{last}]trim=end_frame={round(s["seconds"] * fps)},setpts=PTS-STARTPTS[out]')
            target = work / f'{s["id"]}.mp4'
            execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-i', raw / s['id'] / 'shot.mp4', *inputs, '-filter_complex', ';'.join(chain), '-map', '[out]', '-an', *H264, '-r', str(fps), target], work, 20, stop, log=work / f'{s["id"]}.log')
            ready.append(1)
            note(f'加字幕 {len(ready)}/{len(timing["shots"])}')
            return target
        return run_it
    segments = many([segment(s) for s in timing['shots']], 4)
    title = (read_json(p['script']) or {}).get('title') or ep
    join(segments, p['voice'], p['film'], work, video['loudness'], stop, title)
    note('检查成片')
    bad, facts = film_problems(p['film'], video['width'], video['height'], fps, timing['seconds'], video['loudness'], stop, work)
    if bad:
        raise Failed('；'.join(bad))  # made by this program, so nothing the director could repair
    if blank := frames(p['film'], timing, p['frames'], work, stop):
        return blank[:10], {}
    people = sum(s['seconds'] for s in timing['shots'] if s['kind'] != 'board')
    report = dict(facts, mark=mark, film=sha(p['film']), time=now(), title=title, shots=len(timing['shots']), people=round(people / timing['seconds'], 2), chapters=timing['chapters'])
    write_json(p['report'], report)
    shutil.rmtree(work, ignore_errors=True)
    return [], report


def preview(root, run, ep, cfg, shots=()):
    """For the director, the teaching boards only: small and quick, with pictures to look at. Writes only to 12_Logs."""
    p = paths(root, run, ep)
    data = read_json(p['script'])
    if not data:
        raise Failed(f'没有剧本 {p["script"].relative_to(root)}')
    ids = [s['id'] for s in shots_of(data) if s['kind'] == 'board']
    if wrong := [s for s in shots if s not in ids]:
        raise Failed('不是教学画面镜头：' + '、'.join(wrong))
    if not ids:
        raise Failed('这一集没有教学画面镜头，不需要预览')
    code = p['code']
    bad = scene_problems(code / 'theme.py') + scene_problems(code / 'scenes' / f'{ep}.py', shots or ids)
    if bad:
        return bad, None
    timing = read_json(p['timing'])
    says = [sentences(s) for s in shots_of(data)]
    if not timing or [[l[2] for l in s['lines']] for s in timing['shots']] != says:
        timing = guessed(data)  # the boards of the sample are drawn before its voices exist
    out = root / f'12_Logs/{run}/preview/{ep}'
    out.mkdir(parents=True, exist_ok=True)
    small = dict(cfg['video'], width=960, height=540, fps=15)
    found = render(root, run, ep, timing, small, out, dict(cfg['limits'], processes=max(2, cfg['limits']['processes'] // 2)), shots=list(shots) or ids)
    pictures = []
    for s in timing['shots']:
        film = out / s['id'] / 'shot.mp4'
        if s['id'] in found and film.is_file():
            pictures.append(strip(film, s, out / f'{s["id"]}.jpg'))
    return told(found, timing), pictures


def guessed(data):
    shots, at = [], 0.0
    for s in shots_of(data):
        t, lines = LEAD, []
        for x in s['say']:
            if isinstance(x, dict):
                t += x['pause']
                continue
            sec = words(x) / 2.4
            lines.append([round(t, 3), round(t + sec, 3), x])
            t += sec + GAP
        sec = math.ceil((t + TAIL) * 25) / 25
        shots.append(dict(id=s['id'], kind=s['kind'], who=s['who'], start=round(at, 3), seconds=round(sec, 4), lines=lines))
        at += sec
    return dict(shots=shots, seconds=at)


def strip(film, s, target):
    """The end of every sentence of one shot side by side, with the sentence under it."""
    from PIL import Image, ImageDraw
    cells, work = [], film.parent
    for n, (a, b, text) in enumerate(s['lines'], 1):
        f = work / f'{n}.png'
        execute([tools()['ffmpeg'], '-v', 'error', '-y', '-ss', f'{max(min(b, s["seconds"]) - 0.12, 0):.3f}', '-i', film, '-frames:v', '1', f], work, 2, log=work / 'grab.log')
        if f.is_file():
            cells.append((n, a, b, text, Image.open(f).convert('RGB')))
    cols = min(2, len(cells)) or 1
    sheet = Image.new('RGB', (960 * cols, 600 * math.ceil(len(cells) / cols)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, (n, a, b, text, im) in enumerate(cells):
        x, y = i % cols * 960, i // cols * 600
        sheet.paste(im, (x, y))
        d.text((x + 10, y + 546), f'第 {n} 句 {a:.1f}–{b:.1f} 秒：{text[:38]}', font=font(24), fill=(0, 0, 0))
    sheet.save(target, quality=88)
    return target


# ---------------------------------------------------------------- short videos

def short_problems(spec, timings, limit):
    """timings: {episode: timing}. One short per episode, made of neighbouring shots."""
    if not isinstance(spec, list) or [x.get('episode') if isinstance(x, dict) else None for x in spec] != list(timings):
        return ['每集一项，顺序为 ' + '、'.join(timings)]
    out = []
    for x in spec:
        ids = [s['id'] for s in timings[x['episode']]['shots']]
        if x.get('from') not in ids or x.get('to') not in ids or ids.index(x['from']) > ids.index(x['to']):
            out.append(f'{x["episode"]} 的 from 和 to 不是有效的镜头')
            continue
        sec = sum(s['seconds'] for s in timings[x['episode']]['shots'][ids.index(x['from']):ids.index(x['to']) + 1])
        if not limit[0] <= sec <= limit[1]:
            out.append(f'{x["episode"]} 的 {x["from"]}–{x["to"]} 共 {sec:.0f} 秒，应为 {limit[0]}–{limit[1]} 秒')
        if not 4 <= len(str(x.get('title') or '')) <= 48:
            out.append(f'{x["episode"]} 的短视频标题要 4–48 个英文字符')
    return out


def make_short(root, run, spec, cfg, stop, note):
    ep, video = spec['episode'], cfg['video']
    p, W, H, fps = paths(root, run, ep), video['short_width'], video['short_height'], video['fps']
    timing, target = read_json(p['timing']), root / f'07_Videos/{run}/shorts/{ep}.mp4'
    ids = [s['id'] for s in timing['shots']]
    part = timing['shots'][ids.index(spec['from']):ids.index(spec['to']) + 1]
    film = (read_json(p['report']) or {}).get('mark')
    mark, side = fingerprint(spec, film, video, 'v2'), target.with_suffix('.json')
    old = read_json(side) or {}
    if old.get('mark') == mark and target.is_file() and old.get('film') == sha(target):
        return []
    note(f'短视频 {ep}')
    raw, work = p['work'] / 'raw', p['work'] / 'short'
    if not all((raw / s['id'] / 'shot.mp4').is_file() for s in part):
        raise Failed(f'{ep} 的镜头文件已不在，请从「合成」重新执行')
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    colour = (background(p['code']) or '#101826').replace('#', '0x')
    top, inner = 430, W  # a square in the middle: close to the faces, and wide enough for a teaching board
    title = work / 'title.png'
    tw, th = label(title, spec['title'], 72, W - 90, bold=True, box=False)
    hint = label(work / 'ai.png', video['ai_label'], 30, W - 60)

    def segment(s):
        def run_it():
            rows = [c for line in s['lines'] for c in cue_times(line)]
            inputs = ['-i', raw / s['id'] / 'shot.mp4', '-i', title]
            fit = f'scale={W}:-2' if s['kind'] == 'board' else f'crop=ih:ih,scale={W}:{W}'
            chain = [f'[0:v]fps={fps},tpad=stop_mode=clone:stop_duration=3,{fit},pad={W}:{H}:0:{top}+({inner}-ih)/2:color={colour}[a]', f'[a][1:v]overlay={(W - tw) // 2}:{max(top - 50 - th, 40)}[v1]']
            for i, (a, b, text) in enumerate(rows, 2):
                png = work / f'{s["id"]}-{i}.png'
                w, h = label(png, text, 58, W - 80, bold=True)
                inputs += ['-i', png]
                chain.append(f"[v{i - 1}][{i}:v]overlay={(W - w) // 2}:{top + inner + 40}:enable='between(t,{a:.3f},{b - .001:.3f})'[v{i}]")
            last = f'v{len(rows) + 1}'
            if s is part[0]:
                inputs += ['-i', work / 'ai.png']
                chain.append(f"[{last}][{len(rows) + 2}:v]overlay={(W - hint[0]) // 2}:{H - 110}:enable='lt(t,{video['ai_label_seconds']})'[ai]")
                last = 'ai'
            chain.append(f'[{last}]trim=end_frame={round(s["seconds"] * fps)},setpts=PTS-STARTPTS[out]')
            out = work / f'{s["id"]}.mp4'
            execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', *inputs, '-filter_complex', ';'.join(chain), '-map', '[out]', '-an', *H264, '-r', str(fps), out], work, 15, stop, log=work / f'{s["id"]}.log')
            return out
        return run_it
    segments = many([segment(s) for s in part], 4)
    sound = load_wav(p['voice'])[round(part[0]['start'] * RATE):round((part[-1]['start'] + part[-1]['seconds']) * RATE)]
    save_wav(work / 'sound.wav', sound)
    seconds = sum(s['seconds'] for s in part)
    join(segments, work / 'sound.wav', target, work, video['loudness'], stop, spec['title'])
    bad, facts = film_problems(target, W, H, fps, seconds, video['loudness'], stop, work)
    if bad:
        raise Failed(f'短视频 {ep}：' + '；'.join(bad))
    write_json(side, dict(facts, mark=mark, film=sha(target), **{'from': spec['from'], 'to': spec['to'], 'title': spec['title']}))
    shutil.rmtree(work, ignore_errors=True)
    return []


# ---------------------------------------------------------------- handout

CSS = '''@page{size:A4;margin:18mm 17mm}body{font:11pt/1.65 "Microsoft YaHei UI","Segoe UI",sans-serif;color:#17212b}h1{font-size:21pt;line-height:1.3;margin:0 0 6mm}h2{font-size:15pt;margin:9mm 0 3mm;border-bottom:1px solid #cfd6de;padding-bottom:1mm;break-after:avoid}
h3{font-size:12.5pt;margin:6mm 0 2mm;break-after:avoid}img{display:block;max-width:100%;max-height:95mm;margin:3mm auto}table{border-collapse:collapse;width:100%;font-size:10pt}td,th{border:1px solid #cfd6de;padding:4px 7px;text-align:left}
pre{background:#f3f6f9;border:1px solid #dfe4ea;padding:8px 10px;white-space:pre-wrap;font:9.5pt/1.5 Consolas,"Microsoft YaHei UI",monospace;break-inside:avoid}code{font-family:Consolas,"Microsoft YaHei UI",monospace}blockquote{margin:3mm 0;padding:1mm 4mm;border-left:3px solid #c65a11;color:#445}a{color:#1b4f9c}'''


def handout_images(root, run):
    base = root / f'09_Documents/{run}/publish'
    text = (base / 'handout.md').read_text(encoding='utf-8-sig')
    return [(ref, (base / ref).resolve()) for ref in re.findall(r'!\[[^\]]*\]\(([^)\s]+)', text)]


def handout_problems(root, run):
    allowed = (root / f'05_Images/{run}').resolve()
    return [f'handout.md 的插图不存在或不在 05_Images/{run} 中：{ref}' for ref, p in handout_images(root, run) if re.match(r'[a-z]+:', ref) or not p.is_file() or not p.is_relative_to(allowed)][:8]


def make_pdf(root, run, title, stop, note):
    note('讲义 PDF')
    from markdown_it import MarkdownIt
    base, work, target = root / f'09_Documents/{run}/publish', root / f'12_Logs/{run}/media/handout', root / f'09_Documents/{run}/course/handout.pdf'
    text = (base / 'handout.md').read_text(encoding='utf-8-sig')
    pics = [[ref, sha(p)] for ref, p in handout_images(root, run)]
    mark, side = fingerprint(text, pics, CSS), work / 'mark.json'
    if target.is_file() and read_json(side) == dict(mark=mark, pdf=sha(target)):
        return target
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    body = MarkdownIt('commonmark', {'html': False}).enable('table').render(text)
    page = work / 'handout.html'
    page.write_text(f'<!doctype html><html><head><meta charset="utf-8"><base href="{base.as_uri()}/"><title>{html.escape(title)}</title><style>{CSS}</style></head><body>{body}</body></html>', encoding='utf-8')
    pdf = work / 'handout.pdf'
    execute([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions', '--disable-background-networking', '--disable-sync', f'--user-data-dir={work / "browser"}', '--no-pdf-header-footer', f'--print-to-pdf={pdf}', page.as_uri()], work, 3, stop, check=False, log=work / 'edge.log')
    for _ in range(50):  # the browser hands the work to another process
        if pdf.is_file() and pdf.stat().st_size > 1024 and b'%%EOF' in pdf.read_bytes()[-64:]:
            break
        time.sleep(0.2)
    else:
        raise Failed('Edge 没有生成讲义 PDF')
    replace(pdf, target)
    shutil.rmtree(work / 'browser', ignore_errors=True)
    write_json(side, dict(mark=mark, pdf=sha(target)))
    return target


# ---------------------------------------------------------------- environment

def environment_check(cfg, work):
    """Really try what a course needs, before any model is called."""
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    out, why = [], available(cfg)

    def test(key, name, need, job):
        try:
            detail, ok = job(), True
        except Exception as e:
            detail, ok = str(e)[:400] or type(e).__name__, False
        out.append(dict(id=key, name=name, ok=ok, required=need, detail=detail))

    def voices():
        have = [v for v in cfg['voices'] if not why[v['id']]]
        if len(have) < 2:
            raise ValueError('可用的英文声音不到 2 个')
        speak([('One, two, three.', work / 'a.wav', have[0])], 'normal', work, lambda: False)
        trimmed(load_wav(work / 'a.wav'))
        return f'{len(have)} 个英文声音可用：' + '、'.join(v['name'] for v in have)

    def people():
        with gen.Studio(work / 'studio') as studio:
            studio.check()
        return '人物和场景可以在本机生成'

    def manim():
        run, root = 'R', work / 'try'
        p = paths(root, run, 'sample')
        for f, t in ((p['code'] / 'theme.py', "BACKGROUND = '#102030'\n"), (p['code'] / 'scenes/sample.py', "from stage import *\nfrom theme import *\nclass S01(Shot):\n    def play_shot(self):\n        self.play(Write(Text('Hello', font=FONT)), run_time=0.4)\n")):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(t, encoding='utf-8')
        found = render(root, run, 'sample', dict(shots=[dict(id='s01', start=0, seconds=0.6, lines=[[0, 0.5, 'Hello']])]), dict(cfg['video'], width=640, height=360, fps=15), work / 'out', dict(cfg['limits'], shot_minutes=3))
        if found['s01']:
            raise ValueError('；'.join(found['s01']))
        text = execute([tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-i', work / 'out/s01/shot.mp4', *H264, work / 'b.mp4'], work, 2)
        if not (work / 'b.mp4').is_file():
            raise ValueError(text[-300:])
        return 'Manim 能渲染，FFmpeg 能编码 H.264'

    def edge():
        if not EDGE.is_file():
            raise ValueError('没有找到 Microsoft Edge，不能生成讲义 PDF')
        return '讲义 PDF 可以生成'

    def disk():
        free = shutil.disk_usage(work).free / 1e9
        if free < 20:
            raise ValueError(f'磁盘只剩 {free:.0f} GB，至少需要 20 GB')
        return f'剩余 {free:.0f} GB'
    test('voice', '配音', True, voices)
    test('people', '真人画面', True, people)
    test('render', '教学画面和视频', True, manim)
    test('pdf', '讲义 PDF', True, edge)
    test('disk', '磁盘空间', True, disk)
    shutil.rmtree(work, ignore_errors=True)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:2] not in (['preview'], ['script'], ['boards']) or len(sys.argv) < 4:
        raise SystemExit(__doc__)
    from common import ROOT, load_run, course
    s, cfg, ep = load_run(sys.argv[2]), course(), sys.argv[3]
    root = ROOT / s['project']
    plan, p = read_json(root / f'00_Requirements/{s["id"]}/plan.json') or {}, paths(root, s['id'], ep)
    if sys.argv[1] in ('script', 'boards'):
        try:
            data, board, look = read_json(p['script']), read_json(p['board']), read_json(places(root, s['id'])['look'])
        except ValueError as e:
            raise SystemExit(f'不是有效的 JSON：{e}')
        if not data:
            raise SystemExit('没有这份剧本')
        minutes = next((e.get('minutes') for e in plan.get('episodes') or [] if e.get('id') == ep), None)
        cast = [c['id'] for c in plan.get('cast') or []]
        bad = episode_problems(data, ep, cast, cfg['limits'], minutes, SAMPLE if ep == 'sample' else None, (look or {}).get('sets'))
        if sys.argv[1] == 'boards' and not bad:
            bad = look_problems(look, cast) + boards_problems(board, ep, data)
        people = sum(map(shot_guess, live(data))) if not bad else 0
        print('\n'.join('- ' + x for x in bad) if bad else f'没有问题，估计 {clock(guess_seconds(data))}，{len(shots_of(data))} 个镜头，其中有人物的 {clock(people)}。')
        raise SystemExit(1 if bad else 0)
    try:
        bad, pictures = preview(root, s['id'], ep, cfg, [x.lower() for x in sys.argv[4:]])
    except Failed as e:
        raise SystemExit(f'不能预览：{e}')
    print('发现的问题：\n' + '\n'.join('- ' + x for x in bad) if bad else '程序检查没有发现问题。')
    if pictures:
        print('请逐张打开核对：\n' + '\n'.join(p.relative_to(root).as_posix() for p in pictures))
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
