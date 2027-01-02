"""AI Joke · voices, subtitles on the full-screen vertical picture, the finished film and its measurements."""
import difflib, shutil
from core import *
import course_media as media
import voices


def pitch(x, step=0.01):
    """Cycles per second of a voice every `step` seconds, None where it has no tone."""
    import numpy as np
    out, n = [], round(.05 * media.RATE)
    for i in range(0, max(len(x) - n, 1), round(step * media.RATE)):
        y = x[i:i + n] - x[i:i + n].mean()
        a = np.correlate(y, y, 'full')[len(y) - 1:]
        k = 65 + int(np.argmax(a[65:200])) if len(a) > 200 else 65
        out.append(media.RATE / k if np.abs(y).max() > .02 and a[k] > .4 * a[0] else None)
    return out


def rising(x, tones, seconds=0.5):
    """The last part of a sentence rises by this many semitones, so that it sounds like a question: the voice model lets short
    questions fall. Single cycles of the voice are laid closer together; length and colour of the voice stay (TD-PSOLA)."""
    import numpy as np
    rate, f0 = media.RATE, pitch(x)
    last = max((i for i, f in enumerate(f0) if f), default=0) * .01 + .025
    if not any(f0):
        return x
    f = np.interp(np.arange(len(f0)), [i for i, y in enumerate(f0) if y], [y for y in f0 if y])
    period = lambda t: rate / f[min(max(round((t / rate - .025) / .01), 0), len(f) - 1)]
    marks, t = [], int(np.argmax(x[:round(period(0))]))
    while t < len(x):
        marks.append(t)
        a, b = t + round(.8 * period(t)), t + round(1.2 * period(t))
        if b >= len(x):
            break
        t = a + int(np.argmax(x[a:b]))
    marks, out, weight = np.array(marks), np.zeros(len(x) + rate), np.zeros(len(x) + rate)
    begin, t = (last - seconds) * rate, float(marks[0])
    while t < len(x):
        m = marks[np.argmin(np.abs(marks - t))]
        n = round(period(m))
        a, b = max(m - n, 0), min(m + n, len(x))
        w = np.hanning(2 * n + 1)[a - m + n:b - m + n]
        at = round(t) - (m - a)
        if at >= 0:
            out[at:at + b - a] += x[a:b] * w
            weight[at:at + b - a] += w
        up = min(max((t - begin) / (seconds * rate), 0), 1) ** 1.5 * tones
        t += n / 2 ** (up / 12)
    return (out / np.maximum(weight, .6))[:len(x)].astype('float32')


TEMPO = dict(slow=.88, normal=1.0, fast=1.12)


def lines_of(script):
    """Every sentence: (name, person, item), item = {text, zh, read, rate, rise}."""
    return [(f'{s["id"]}-{k}', s['who'], x if isinstance(x, dict) else dict(text=x)) for s in media.shots_of(script) for k, x in enumerate(s['say']) if not (isinstance(x, dict) and 'pause' in x)]


def spoken(script, day, takes=None, stop=lambda: False, ready=lambda: None):
    """{name: wav}: every sentence in the voice of its person. What was spoken before is used again, so a correction changes only its
    own sentence, and every other shot keeps its length. takes: {name: n} when a sentence has to be spoken another time.
    ready() waits for the graphics card; it is called only when something new is to be said."""
    store, known, out, todo = day / 'work/lines', config('voices')['samples'], {}, {}
    store.mkdir(parents=True, exist_ok=True)
    for name, who, x in lines_of(script):
        lang, text = ('zh' if x.get('zh') else 'en'), x.get('read') or x.get('zh') or x['text']
        take = (takes or {}).get(name, 0)
        wav = store / f'{media.fingerprint([text, lang, known[voices.of(who)]["sha256"], take])}.wav'
        out[name] = wav
        if not wav.is_file():
            todo.setdefault(take, {})[wav] = (text, lang, who, wav)
    if todo:
        ready()
        for take, rows in sorted(todo.items()):
            voices.speak(list(rows.values()), day / 'work/say', stop, 20 + 10 * take)
    return out


def paced(y, rate, work):
    """Faster or slower without changing the voice."""
    if TEMPO.get(rate, 1) == 1:
        return y
    a, b = work / 'pace-in.wav', work / 'pace-out.wav'
    media.save_wav(a, y)
    media.execute([media.tools()['ffmpeg'], '-v', 'error', '-y', '-i', a, '-af', f'atempo={TEMPO[rate]}', '-ar', str(media.RATE), '-ac', '1', '-c:a', 'pcm_s16le', b], work, 2, log=work / 'pace.log')
    return media.load_wav(b)


def voice(script, day, takes=None, stop=lambda: False, ready=lambda: None):
    """One track with the pauses of the script, and the time of every sentence: voice.wav, timing.json."""
    import numpy as np
    c, shots, fps, work = config()['voice'], media.shots_of(script), config()['video']['fps'], day / 'work/voice'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    files = spoken(script, day, takes, stop, ready)
    quiet = lambda sec: np.zeros(round(sec * media.RATE), 'float32')
    frame, sound, rows, at = media.RATE // fps, [], [], 0.0
    for n, s in enumerate(shots):
        t = c['lead'] if n else c['opening']
        parts, lines, zh, spoke = [quiet(t)], [], {}, False
        for k, x in enumerate(s['say']):
            silent = isinstance(x, dict) and 'pause' in x
            gap = x['pause'] if silent else c['gap'] if spoke else 0
            if gap:
                parts.append(quiet(gap))
                t += gap
            spoke = not silent
            if spoke:
                x = x if isinstance(x, dict) else dict(text=x)
                y = paced(media.trimmed(media.load_wav(files[f'{s["id"]}-{k}'])), x.get('rate'), work)
                y = rising(y, x['rise']) if x.get('rise') else y
                if x.get('zh'):
                    zh[str(len(lines))] = x['zh']
                lines.append([round(t, 3), round(t + len(y) / media.RATE, 3), x['text']])
                parts.append(y)
                t += len(y) / media.RATE
        y = np.concatenate(parts + [quiet(c['tail'])])
        y = np.concatenate([y, np.zeros(-len(y) % frame, 'float32')])  # whole pictures
        rows.append(dict(id=s['id'], kind='talk', who=s['who'], start=round(at, 4), seconds=round(len(y) / media.RATE, 4), lines=lines, zh=zh))
        sound.append(y)
        at += len(y) / media.RATE
    media.save_wav(day / 'voice.wav', np.concatenate(sound))
    write_json(day / 'timing.json', dict(fps=fps, seconds=round(at, 3), shots=rows))
    return read_json(day / 'timing.json')


def fit(text, size, width, stroke, most=2):
    """(font, lines): one line, or two balanced ones; lines is None when it is too long for that."""
    from PIL import ImageFont
    f = ImageFont.truetype(config()['subtitle']['font'], size)
    words = text.split()
    ways = [[text]] + [[' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words)) if most > 1]
    fits = [w for w in ways if max(f.getlength(x) for x in w) <= width - 2 * stroke]
    return f, None if not fits else fits[0] if len(fits[0]) == 1 else min(fits, key=lambda w: abs(f.getlength(w[0]) - f.getlength(w[1])))


def label(path, text, size, width, stroke, most=2, zh=None):
    """Transparent PNG: white letters with a dark edge, at most two balanced lines; what was said in Mandarin stands above its
    translation, smaller and in warm yellow. Returns its size."""
    from PIL import Image, ImageDraw, ImageFont
    f, lines = fit(text, size, width, stroke, most)
    if not lines:
        raise media.Failed(f'字幕放不进两行：{text}')
    high = round(size * 1.18)
    top, g = 0, None
    if zh:
        c = config()['subtitle']
        g = ImageFont.truetype(c['font_zh'], min(c['size_zh'], int((width - 2 * stroke) / max(media.size_of(zh), 1))))
        top = round(g.size * 1.35)
    w, h = round(max([f.getlength(x) for x in lines] + ([g.getlength(zh)] if g else []))) + 2 * stroke + 4, high * len(lines) + 2 * stroke + top
    w, h = w + w % 2, h + h % 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if g:
        d.text((w / 2, stroke + top * .46), zh, font=g, fill=(255, 226, 140, 255), stroke_width=stroke - 1, stroke_fill=(12, 14, 20, 235), anchor='mm')
    for i, x in enumerate(lines):
        d.text((w / 2, stroke + top + high * (i + .5)), x, font=f, fill=(255, 255, 255, 255), stroke_width=stroke, stroke_fill=(12, 14, 20, 235), anchor='mm')
    im.save(path)
    return w, h


def cut(line, parts):
    """[(start, end, text)] of a sentence that appears in parts, each as long as it takes to say it."""
    a, b, text = line
    total, at, out = sum(len(p) for p in parts), a, []
    for p in parts:
        out.append((at, at + (b - a) * len(p) / total, p))
        at = out[-1][1]
    return out


def compose(day, target, note=print):
    """Shots, subtitles and sound become the film."""
    v, sub, ai, timing = config()['video'], config()['subtitle'], config()['ai_label'], read_json(day / 'timing.json')
    cuts = {(x['shot'], x['line']): x['parts'] for x in (read_json(day / 'edit.json') or {}).get('cuts') or []}  # by the film editor
    work = day / 'work/film'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    def segment(n, s):
        def run():
            inputs, chain, last = [], [f'[0:v]fps={v["fps"]}[v0]'], 'v0'
            zh = {k: (s.get('zh') or {}).get(str(k)) for k in range(len(s['lines']))}
            pictures = [[tuple(line)] if zh[k] else cut(line, cuts[s['id'], k]) if (s['id'], k) in cuts else (media.cue_times(line) if media.size_of(line[2]) > sub['most'] * .52 * 2 else [tuple(line)]) for k, line in enumerate(s['lines'])]
            todo = []
            for k, (a, b, text) in ((k, c) for k, p in enumerate(pictures) for c in p):
                png = work / f'{s["id"]}-{len(todo)}.png'
                w, h = label(png, text, sub['size'], sub['width'], sub['stroke'], zh=zh[k])
                todo.append((png, (v['width'] - w) // 2, (sub['top'] + sub['bottom'] - h) // 2, a, b))
            if not n:
                w, h = label(work / 'ai.png', ai['text'], ai['size'], v['width'] - 120, 2, 1)
                todo.append((work / 'ai.png', (v['width'] - w) // 2, ai['top'], 0, min(ai['seconds'], s['seconds'])))
            elif s['start'] < ai['seconds']:
                w, h = label(work / f'ai-{n}.png', ai['text'], ai['size'], v['width'] - 120, 2, 1)
                todo.append((work / f'ai-{n}.png', (v['width'] - w) // 2, ai['top'], 0, ai['seconds'] - s['start']))
            for i, (png, x, y, a, b) in enumerate(todo, 1):
                inputs += ['-i', png]
                chain.append(f"[{last}][{i}:v]overlay={x}:{y}:enable='between(t,{a:.3f},{b - .001:.3f})'[v{i}]")
                last = f'v{i}'
            chain.append(f'[{last}]trim=end_frame={round(s["seconds"] * v["fps"])},setpts=PTS-STARTPTS[out]')
            out = work / f'{s["id"]}.mp4'
            media.execute([media.tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-i', day / f'shots/{s["id"]}/shot.mp4', *inputs, '-filter_complex', ';'.join(chain), '-map', '[out]', '-an', *media.H264, '-r', str(v['fps']), out], work, 10, log=work / f'{s["id"]}.log')
            return out
        return run
    parts = media.many([segment(n, s) for n, s in enumerate(timing['shots'])], 4)
    media.join(parts, day / 'voice.wav', target, work, v['loudness'], lambda: False, (read_json(day / 'script.json') or {}).get('title', ''))


def unheard(wav, timing, work):
    """Sentences that the listening program understands differently, English and Mandarin each in its own way. [{shot, line, text, heard, alike}]"""
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    small = work / 'small.wav'
    media.execute([media.tools()['ffmpeg'], '-v', 'error', '-y', '-i', wav, '-vn', '-ac', '1', '-ar', str(media.RATE), '-c:a', 'pcm_s16le', small], work, 3, log=work / 'wav.log')
    sound, files = media.load_wav(small), dict(en={}, zh={})
    for s in timing['shots']:
        for k, (a, b, text) in enumerate(s['lines']):
            zh, p = (s.get('zh') or {}).get(str(k)), work / f'{s["id"]}-{k}.wav'
            part = sound[max(round((s['start'] + a - .12) * media.RATE), 0):round((s['start'] + b + .12) * media.RATE)]
            media.save_wav(p, part)
            files['zh' if zh else 'en'][str(p)] = (s['id'], k, text, zh or text)
    return [x for lang, rows in files.items() if rows for x in misheard(voices.hear(list(rows), lang, work), rows, lang)]


def misheard(heard, rows, lang):
    """One or two words are hard to hear alone, so less is asked of them."""
    out = []
    for p, (shot, k, text, told) in rows.items():
        got = heard[p]['text']
        short = len(voices.plain(told, lang).split()) < 3 if lang == 'en' else len(voices.plain(told, lang)) < 3
        if (score := voices.alike(told, got, lang)) < (.4 if short else .62):
            out.append(dict(shot=shot, line=k, text=told, heard=got, alike=round(score, 2)))
    return sorted(out, key=lambda x: x['shot'])


def frozen(text, timing):
    """Shots that stand still for 0.8 seconds while something is said; a pause of the script may be still."""
    out = []
    for a, d in zip(re.findall(r'freeze_start: ([\d.]+)', text), re.findall(r'freeze_duration: ([\d.]+)', text)):
        a, b = float(a), float(a) + float(d)
        for s in timing['shots']:
            if sum(max(0, min(b, s['start'] + y) - max(a, s['start'] + x)) for x, y, _ in s['lines']) > .3 and s['id'] not in out:
                out.append(s['id'])
    return out


def measure(day, film):
    """Reads the finished film as a player would, and listens to it. Returns (problems, facts, shots that stand still)."""
    v, timing, work = config()['video'], read_json(day / 'timing.json'), day / 'work/measure'
    work.mkdir(parents=True, exist_ok=True)
    look = lambda: media.execute([media.tools()['ffmpeg'], '-hide_banner', '-nostats', '-i', film, '-vf', 'blackdetect=d=0.1:pix_th=0.08,crop=iw:ih*0.5:0:ih*0.1,freezedetect=n=0.002:d=0.8', '-an', '-f', 'null', '-'], work, 5, log=work / 'still.log')
    text, lost, (bad, facts) = media.many([look, lambda: unheard(film, timing, work / 'hear'), lambda: media.film_problems(film, v['width'], v['height'], v['fps'], timing['seconds'], v['loudness'], lambda: False, work)], 3)
    if not v['seconds'][0] <= facts['seconds'] <= v['seconds'][1]:
        bad.append(f'时长 {facts["seconds"]} 秒，应为 {v["seconds"][0]}–{v["seconds"][1]} 秒')
    bad += ['黑屏 ' + x for x in re.findall(r'black_start:\S+ black_end:\S+', text)]
    before = {(u['shot'], u['text']) for u in unheard(day / 'voice.wav', timing, work / 'voice')} if lost else set()
    bad += [f'{u["shot"]} 字幕「{u["text"]}」在成片里听成「{u["heard"]}」' for u in lost if (u['shot'], u['text']) not in before]  # what was doubtful in the voice itself is known already
    return bad, facts, frozen(text, timing)


def sheets(day, film, folder):
    """The beginning, middle and end of every shot, nine on a page, with number and time. film None: from the single shots, before they are joined."""
    from PIL import Image, ImageDraw
    timing, work = read_json(day / 'timing.json'), day / 'work/frames'
    shutil.rmtree(work, ignore_errors=True), shutil.rmtree(folder, ignore_errors=True)
    work.mkdir(parents=True), folder.mkdir(parents=True)
    todo = [(s['id'], n, (s['start'] if film else 0) + t) for s in timing['shots'] for n, t in enumerate((.06, s['seconds'] / 2, s['seconds'] - .1))]
    media.many([lambda k=k, n=n, t=t: media.execute([media.tools()['ffmpeg'], '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', film or day / f'shots/{k}/shot.mp4', '-frames:v', '1', '-vf', 'scale=480:-2', '-q:v', '3', work / f'{k}-{n}.jpg'], work, 2, log=work / f'{k}-{n}.log') for k, n, t in todo], 6)
    for i in range(0, len(todo), 9):
        part = todo[i:i + 9]
        sheet = Image.new('RGB', (1440, 880 * ((len(part) + 2) // 3)), 'white')
        for j, (k, n, t) in enumerate(part):
            sheet.paste(Image.open(work / f'{k}-{n}.jpg').convert('RGB').resize((480, 853)), (j % 3 * 480, j // 3 * 880 + 27))
            ImageDraw.Draw(sheet).text((j % 3 * 480 + 8, j // 3 * 880 + 3), f'{k}  {t:.1f} s', font=media.font(18), fill='black')
        sheet.save(folder / f'sheet-{i // 9 + 1:02d}.jpg', quality=88)
