"""AI Joke · people of the series in full-screen vertical pictures: portraits, the empty place, first pictures, moving shots.

The models and ComfyUI are those of AI Course (course_gen.py); they are only called. Nothing is made while AI News needs the
graphics card, and no other program is ever closed: this one waits."""
import time, shutil
from core import *
import agent_cli as cli
import course_gen as gen
import course_media as media

NEWS = TOP / '10_AI_News'
BASE = 'Head-and-shoulders framing from the chest up, close to the camera: the face takes about one third of the height of the picture; no table, no arms, no legs visible'
SIZES = {'medium close-up': 'The camera distance is the same as in picture 1', 'close-up': 'The camera is slightly closer than in picture 1, but both shoulders and the blurred location on both sides stay visible'}


def news_needs(before, t=None):
    """Why AI News needs the graphics card now or within `before` minutes, or None."""
    t = t or datetime.now()
    for d in sorted((NEWS / 'days').glob('*/day.json'))[-6:]:
        r = read_json(d) or {}
        if r.get('status') in ('QUEUED', 'RUNNING', 'PAUSED') and datetime.fromisoformat(r['updated']).replace(tzinfo=None) > t - timedelta(minutes=10):  # it writes every 20 seconds while it is at work, also in a pause for quota
            return f'AI News {d.parent.name} 正在制作'
    plan = (read_json(NEWS / 'options.json') or {}).get('schedule') or {}
    if plan.get('on'):
        for end, x in (('', plan), ('-pm', plan.get('second') or {})):
            if x.get('start'):
                begin = datetime.combine(t.date(), datetime.strptime(x['start'], '%H:%M').time())
                there = (NEWS / 'days' / f'{t:%Y-%m-%d}{end}/day.json').is_file()
                if begin - timedelta(minutes=before) <= t < begin or begin <= t < begin + timedelta(minutes=30) and not there:
                    return f'AI News {x["start"]} 开始'


class Card:
    """with Card(work, note) as card: card.do(lambda studio: studio.picture(…)). Waits when the card is busy, and tries again after AI News."""

    def __init__(self, work, note=print, halt=lambda: False):
        self.halt = halt  # Phil wants a pause
        self.work, self.note, self.studio, self.cfg, self.waited = Path(work), note, None, config()['card'], 0

    def why(self):
        return news_needs(self.cfg['before_news_minutes'])

    def wait(self):
        said, begin = None, time.monotonic()
        while True:
            used, total = gen.memory()
            why = self.why() or (f'显卡只剩 {(total - used) / 1000:.0f} GB' if total - used < self.cfg['free_mb'] else None)
            if not why:
                break
            if why != said:
                self.note('等待显卡：' + why)
                said = why
            for _ in range(20):
                if self.halt():
                    raise cli.Swapped()
                time.sleep(1)
        self.waited += time.monotonic() - begin

    def rest(self, why, seconds=60):
        self.note(f'等待显卡：{why}')
        for _ in range(seconds):
            if self.halt():
                raise cli.Swapped()
            time.sleep(1)
        self.waited += seconds

    def do(self, job):
        short = 0
        while True:
            if not self.studio:
                self.wait()
                self.studio = gen.Studio(self.work, lambda: self.halt() or bool(self.why()), self.note)
                try:
                    self.studio.__enter__()
                except cli.Swapped:
                    self.studio = None
                    if self.halt():
                        raise
                    continue
                except gen.Broken as e:  # another program was quicker: wait for it
                    self.studio = None
                    if not re.search('显存|端口', str(e)):
                        raise
                    self.rest('显卡刚被其他程序占用')
                    continue
            try:
                return job(self.studio)
            except gen.Broken as e:
                self.close()
                short += 1
                if not re.search('out of memory|allocation', str(e), re.I) or short > 3:
                    raise
                self.rest('显存不够')
            except cli.Swapped:  # AI News comes: give the card back and do this job again afterwards
                self.close()
                if self.halt():
                    raise

    def close(self):
        if self.studio:
            self.studio.__exit__(None, None, None)
            self.studio = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def he(text, who):
    """The prompts are written for a woman; for him the small words change."""
    if not config('series')['people'][who]['he']:
        return text
    return re.sub(r'\b(She|she|Her|her)\b', lambda m: dict(She='He', she='he', Her='His', her='his')[m[0]], text)


def portrait(card, who, target, take=1):
    x = config('series')['people'][who]
    prompt = (f'Photorealistic studio portrait photograph of one fictional person. {x["look"]} Wearing {x["wear"]} Seen from the waist up, facing the camera, relaxed, calm friendly expression, mouth closed, '
              'hands not visible, plain light grey background, soft even light, natural skin texture, a real everyday person, not a model. One person only, no logos, no text.')
    return make(card, target, [prompt, 896, 1152, take], [], lambda s, n: s.picture(prompt, target, 896, 1152, media.seed_of(prompt, take + 100 * n)), 1)


# Only the place. The style of the series speaks of faces and skin, and even the words "no people" bring somebody into the picture.
LOCATION = 'Photorealistic location photograph for a film, architecture and landscape only, quiet and still, full-frame camera, 35mm lens, bright natural Australian daylight.'


def place(card, name, target, take=1):
    c = config('series')
    prompt = f'{LOCATION} {c["sets"][name]["prompt"]} No logos, no brand names, no readable text.'
    return make(card, target, [prompt, 768, 1344, take], [], lambda s, n: s.picture(prompt, target, 768, 1344, media.seed_of(prompt, take + 100 * n)), 0)


def row(target):
    """The portraits of the whole family side by side: one reference picture for the shots that show all four."""
    from PIL import Image
    people_, size = list(config('series')['people']), (640, 823)
    im = Image.new('RGB', (size[0] * len(people_), size[1]), 'white')
    for n, w in enumerate(people_):
        im.paste(Image.open(CAST / f'{w}.png').convert('RGB').resize(size), (n * size[0], 0))
    target.parent.mkdir(parents=True, exist_ok=True)
    im.save(target)


WHERE = ('first', 'second', 'third', 'fourth')


def family(card, setting, text, take, target, sheet):
    """All four in one picture, in the order of the portraits; any other order mixes up glasses, ages and clothes."""
    c, v = config('series'), config()['video']
    each = '; '.join(f'{WHERE[n]} from the left {x["look"].split(" with ")[0].replace("A Chinese", "the Chinese", 1)} in {x["wear"].split(";")[0]}' for n, x in enumerate(c['people'].values()))
    prompt = (f'Picture 1 shows portraits of the four members of one family side by side. Picture 2 shows the location. Create one photorealistic vertical film still of exactly these four people together in the location of picture 2, close together, facing the camera, in the same order as in picture 1: {each}. '
              f'Only the first one, the father, wears glasses. Their heads are in the middle of the picture, all four faces completely visible and not near the edges. {text.strip().rstrip(".")}. All mouths are closed. Keep every face, age, hair and clothes exactly as in picture 1. '
              f'The location of picture 2 stays recognisable behind and around them: {c["sets"][setting]["prompt"]} {c["style"]} No other people, no subtitles, no readable text, no logos, no watermark.')
    refs = [sheet, CAST / f'{setting}.png']
    return make(card, target, [prompt, v['key_width'], v['key_height'], take], refs, lambda s, n: s.edit(prompt, refs, target, v['key_width'], v['key_height'], media.seed_of(prompt, take + 100 * n)), 4)


def faces(picture):
    """How many faces a picture shows."""
    import subprocess
    p = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'faces.ps1'), str(Path(picture).resolve())], capture_output=True, text=True, timeout=120, creationflags=NO_WINDOW)
    if p.returncode or not p.stdout.strip().isdigit():
        raise media.Failed('不能检查图片里有几个人：' + (p.stderr or p.stdout).strip()[-300:])
    return int(p.stdout)


def make(card, target, parts, files, job, most=None):
    """Keeps what did not change. A picture with more people than it may show is thrown away at once and made again with another seed;
    after four it stops. Returns the seconds of work, 0 when nothing was made."""
    target = Path(target)
    mark = media.fingerprint(parts, gen.VERSION, *files)
    if media.kept(target, mark):
        return 0
    card.do(lambda s: None)  # the start of the program and waiting are not work on this picture
    begin = time.monotonic()
    for n in range(4):
        target.unlink(missing_ok=True)
        card.do(lambda s: job(s, n))
        try:
            if most is None or faces(target) <= most:
                break
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        target.unlink()
    else:
        raise media.Failed(f'{target.stem}：画了 4 次都有多余的人，没有使用')
    media.keep(target, mark, parts=parts, seconds=round(time.monotonic() - begin, 1))
    return time.monotonic() - begin


FRAME = ('The eyes are one third from the top of the picture, a little space above the hair, the head in the middle and never near an edge. '
         'No hands in the picture, no objects in front of her. Behind her is the same PLACE with THINGS, softly blurred. She is the only person: no shoulder, head or shadow of anybody else anywhere.')  # never "empty": the model then takes the furniture away


def things(setting):
    return 'its furniture, windows and lamps' if config('series')['sets'][setting]['group'] == 'home' else 'everything that stands there'


def mirrored(source, target):
    """The picture as seen in a mirror. The picture model turns every head to the left whatever it is told, so somebody who looks to the
    right is made looking left and then mirrored. Her window is then on the other side too, as it is for two people who face each other."""
    from PIL import Image, ImageOps
    side, mark = target.with_suffix('.json'), dict(mirror_of=sha(source))
    if not target.is_file() or read_json(side) != mark:
        ImageOps.mirror(Image.open(source)).save(target)
        write_json(side, mark)


def base(card, who, setting, target):
    """This person sitting in this place: every first picture of the episode is derived from it, so clothes, hair, light and room stay the same."""
    c, v, x = config('series'), config()['video'], config('series')['people'][who]
    refs = [CAST / f'{who}.png', CAST / f'{setting}.png']
    prompt = he(f'Picture 1 shows one person. Picture 2 shows the location. Create one photorealistic vertical film still. {BASE}. She is in this location, chest and face turned to the camera, looking straight into the lens, with {x["neutral"]}. {FRAME} '
              f'Keep the face, hair, age and clothes exactly as in picture 1, whatever the place: fully dressed, wearing {x["wear"].strip().rstrip(".")}. The location of picture 2 is behind, softly out of focus. {c["style"]} No subtitles, no readable text, no logos, no watermark.', who).replace('PLACE', setting.replace('-', ' ')).replace('THINGS', things(setting))
    return make(card, target, [prompt, v['key_width'], v['key_height']], refs, lambda s, n: s.edit(prompt, refs, target, v['key_width'], v['key_height'], media.seed_of(prompt, 1 + 100 * n)), 1)


def key(card, who, size, text, take, source, target, setting):
    """The first picture of a shot: the base picture with another expression, direction of view or distance."""
    v, refs = config()['video'], [source, CAST / f'{who}.png']
    prompt = he(f'Picture 1 is a film still; picture 2 is a portrait of the same person. Make the next shot of the same scene. {SIZES[size]}. {text} {FRAME} '
              f'Keep the face, hair, age and clothes, the room and the light exactly as in picture 1. Photorealistic, natural skin texture. No subtitles, no readable text, no logos, no watermark.', who).replace('PLACE', setting.replace('-', ' ')).replace('THINGS', things(setting))
    return make(card, target, [prompt, v['key_width'], v['key_height'], take], refs, lambda s, n: s.edit(prompt, refs, target, v['key_width'], v['key_height'], media.seed_of(prompt, take + 100 * n)), 1)


# Words that turn the head without inviting a second person into the picture. Always to the left: see mirrored().
END = ' The left edge of the picture shows only the blurred PLACE.'
TURN = ('Turn her head and shoulders 50 degrees to the left. Three-quarter profile: the nose points to the left, the far cheek is narrow. '
        'Both eyes look along the nose to the left edge of the picture. There is no eye contact with the viewer.' + END)  # right with all of 6 seeds
STAY = 'Her head stays turned to the left exactly as far as in picture 1, and her gaze still goes to the left edge of the picture, not to the viewer.' + END

SMOOTH = ' The expression is subtle and natural, made with the eyes and the mouth; the skin of the forehead stays as smooth as in picture 1.'  # else father gets deep folds


def keys(card, root, note=print):
    """The first pictures of all shots. Returns how many were made."""
    script, board, people_, made = read_json(root / 'script.json'), read_json(root / 'board.json'), config('series')['people'], 0
    plan, sides = board['shots'], board['sides']
    for who in people_:
        if not (CAST / f'{who}.png').is_file():
            raise media.Failed(f'没有 {who} 的定妆图')
    rows = [s for c in script['chapters'] for s in c['shots']]
    setting = script['scene']
    if not ((CAST / f'{setting}.png').is_file() and (CAST / f'{setting}.json').is_file()):  # made once, then always the same
        note(f'生成场景「{config("series")["sets"][setting]["zh"]}」')
        made += place(card, setting, CAST / f'{setting}.png') > 0
    looks = {x['id']: x['look'] for x in plan}
    (root / 'keys/left').mkdir(parents=True, exist_ok=True)
    folder = lambda who: root / ('keys/left' if sides[who] == 'right' else 'keys')  # made here; mirrored into keys/ afterwards

    def show(who, name):
        if sides[who] == 'right':
            mirrored(folder(who) / f'{name}.png', root / f'keys/{name}.png')

    for who in people_:  # the reviewers compare with these
        shutil.copyfile(CAST / f'{who}.png', root / f'keys/cast-{who}.png')
    for who in dict.fromkeys(s['who'] for s in rows if s['who'] != 'family'):
        note(f'生成 {people_[who]["call"]} 的基准图')
        made += base(card, who, setting, folder(who) / f'base-{who}.png') > 0
        show(who, f'base-{who}')
        if any(looks[s['id']] == 'other' for s in rows if s['who'] == who):
            made += key(card, who, 'medium close-up', TURN + f' She has {people_[who]["neutral"]}.', 1, folder(who) / f'base-{who}.png', folder(who) / f'facing-{who}.png', setting) > 0
            show(who, f'facing-{who}')
    for n, (s, x) in enumerate(zip(rows, plan), 1):
        note(f'生成首帧 {n}/{len(rows)}')
        if s['who'] == 'family':
            row(root / 'keys/family.png') if not (root / 'keys/family.png').is_file() else None
            made += family(card, setting, x['face'], x.get('take', 1), root / f'keys/{s["id"]}.png', root / 'keys/family.png') > 0
            continue
        who, other = s['who'], x['look'] == 'other'
        text = ((STAY if x.get('take', 1) == 1 else TURN) if other else 'She looks straight into the camera lens.') + ' Her expression changes: ' + x['face'].strip().rstrip('.') + '.' + SMOOTH
        made += key(card, who, x['size'], text, x.get('take', 1), folder(who) / f'{"facing" if other else "base"}-{who}.png', folder(who) / f'{s["id"]}.png', setting) > 0
        show(who, s['id'])
    names = {s['id'] for s in rows}
    for f in [*(root / 'keys').glob('s*.*'), *(root / 'keys/left').glob('s*.*')]:
        if f.stem not in names:
            f.unlink()
    return made


def moves(card, root, retake=None, note=print):
    """All shots that are not there yet. Returns (how many were made, seconds of work)."""
    script, plan, timing = read_json(root / 'script.json'), {x['id']: x for x in read_json(root / 'board.json')['shots']}, {x['id']: x for x in read_json(root / 'timing.json')['shots']}
    sound, made, spent, film = media.load_wav(root / 'voice.wav'), 0, 0.0, 0.0
    rows = [s['id'] for c in script['chapters'] for s in c['shots']]
    for n, k in enumerate(rows, 1):
        left = sum(timing[x]['seconds'] for x in rows[n - 1:])
        note(f'生成真人镜头 {n}/{len(rows)}' + (f'，最多还需 {left * spent / film / 60:.0f} 分钟' if film else ''))
        sec = move(card, dict(plan[k], silent=not timing[k]['lines'], move_take=plan[k].get('take', 1) + 100 * (retake or {}).get(k, 0)), timing[k], root / f'keys/{k}.png', sound, root / f'shots/{k}')
        if sec:
            made, spent, film = made + 1, spent + sec, film + timing[k]['seconds']
    for d in (root / 'shots').iterdir():
        if d.is_dir() and d.name not in rows:
            shutil.rmtree(d)
    return made, spent


def move(card, shot, row, picture, sound, folder, size=None):
    """The first picture speaks for exactly as long as its sound. Writes shot.mp4 in full-screen vertical size."""
    import numpy as np
    v = config()['video']
    w, h = size or (v['live_width'], v['live_height'])
    target = folder / 'shot.mp4'
    cut = sound[round(row['start'] * media.RATE):round((row['start'] + row['seconds']) * media.RATE)]
    folder.mkdir(parents=True, exist_ok=True)
    media.save_wav(folder / 'sound.wav', np.concatenate([cut, np.zeros(media.RATE * 4, 'float32')]))  # the last piece is always complete
    acts = ('Nobody speaks: all mouths stay closed, everybody blinks and breathes naturally.' if shot.get('size') == 'family' else 'There is no speech: the mouth stays closed, with natural blinking and breathing.' if shot.get('silent')
            else 'The person speaks with natural lip movements that fit the words and small head movements; in pauses the mouth is closed.')
    prompt = (f'{shot["motion"]} {acts} Hands stay out of the picture. '
              'Realistic live-action film, natural movement, stable face, steady camera.')
    made, W, H, fps = folder / 'made.mp4', v['width'], v['height'], v['fps']

    def job(s, n):
        s.move(prompt, picture, folder / 'sound.wav', row['seconds'], made, w, h, media.seed_of(shot['motion'], shot.get('move_take', 1)))
        media.execute([media.tools()['ffmpeg'], '-hide_banner', '-nostats', '-y', '-i', made, '-vf',
                       f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.5:5:5:0,fps={fps},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={round(row["seconds"] * fps)},setpts=PTS-STARTPTS',
                       '-an', *media.H264[:-4], '-g', '25', '-threads', '8', '-r', str(fps), target], folder, 10, log=folder / 'fit.log')
    return make(card, target, [prompt, w, h, shot.get('move_take', 1), row['seconds'], W, H, fps], [Path(picture), folder / 'sound.wav'], job)
