"""AI Course · standalone workflow for course videos. Scheduling, reviews, quota and Phil's decisions come from the shared
flow.py; this file says what the steps mean for a course and runs the local programs (course_media.py).

    python course.py new "<what you need>" [--project 03_Education/…]
    python course.py run|status|pause|resume|publish RUN_ID
    python course.py kick                                           # start what is waiting; also continues after a restart
    python course.py daily                                          # daily job: the above, and what is online"""
import sys, os, re, json, time, shutil, argparse, hashlib, threading
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]  # python -I adds no folders
from common import ROOT, COURSE_RUNS, course as config, course_steps, now, safe, sha, write_json, read_json, load_run, edit_run, path_of, product_dir, registry
import checks
import flow
import course_media as media
import course_gen as gen
import pipeline as base
from flow import cli, event, label, say, fresh, FINAL  # noqa: F401 (used by the window and the tests)

MEDIA = HERE / 'course_media.py'
ASKED = ('kind', 'who', 'set', 'people', 'say', 'show', 'text')  # what the director is asked for in a shot
SOCIAL = ('youtube', 'shorts', 'x', 'facebook', 'instagram', 'tiktok')
RENDER = threading.Semaphore(1)  # one episode at a time uses the graphics card and the rendering processes; the others wait for it
CRAFT = dict(script=('dialogue-craft',), look=('dialogue-craft', 'sheet-prompt-guide', 'keyframe-craft', 'video-prompt-guide'), visual=('shot-craft', 'keyframe-craft', 'blocking-playbooks', 'video-prompt-guide', 'performance-action-timing'),
             keycheck=('generated-media',), check=('generated-media',))
LEAK = re.compile(r'[A-Za-z]:[\\/]+(?:Users|AI_Workflow|ProgramData)[\\/]|(?<![\w/])(?:12_Logs|10_Quality_Control|00_Requirements)/|[\w.+-]+@(?!users\.noreply)[\w-]+\.(?:com|org|net|edu|au|cn)\b', re.I)


def read(s, rel):
    """A JSON file of this run, or None when it is missing or broken (then its own check says so)."""
    try:
        return read_json(ROOT / s['project'] / rel.replace('{run}', s['id']))
    except ValueError:
        return None


def plan_of(s):
    p = read(s, '00_Requirements/{run}/plan.json')
    return p if isinstance(p, dict) else {}


def episodes(s):
    """What the plan says about the episodes that are made in this run."""
    chosen = {e['id'] for e in s.get('episodes') or []}
    return [e for e in plan_of(s).get('episodes') or [] if e['id'] in chosen]


def lesson(s, ep):
    return next((e for e in plan_of(s).get('episodes') or [] if e.get('id') == ep), {})


def script_of(s, ep):
    d = read(s, f'09_Documents/{{run}}/episodes/{ep}.json')
    return d if isinstance(d, dict) else {}


def listed(d, key=None):
    d = d.get(key) if key and isinstance(d, dict) else d
    return [x for x in d if isinstance(x, dict)] if isinstance(d, list) else []


def cast_of(s):
    return [c for c in plan_of(s).get('cast') or [] if isinstance(c, dict)]


def voices_of(s, cfg=None):
    """{character: voice}: what Phil chose, otherwise what the plan recommends."""
    have, out = {v['id']: v for v in (cfg or config())['voices']}, {}
    for c in cast_of(s):
        wanted = (s.get('voices') or {}).get(c['id']) or c.get('voice')
        if wanted not in have:
            raise cli.Paused(f'没有声音「{wanted}」，请在界面重新选择')
        out[c['id']] = have[wanted]
    return out


def timing_of(s, ep):
    return read(s, f'06_Audio/{{run}}/{ep}/timing.json') or {}


def plan_problems(p, cfg):
    """What plan.json must contain so that nobody has to guess later."""
    out, limits = [], cfg['limits']
    voices, why, cast = {v['id']: v for v in cfg['voices']}, media.available(cfg), p.get('cast')
    if not isinstance(cast, list) or not 1 <= len(cast) <= 3 or not all(isinstance(c, dict) and re.fullmatch('[a-z]{2,15}', str(c.get('id'))) for c in cast):
        return ['cast 要有 1–3 个人物，id 只用小写英文字母（2–15 个）']
    for c in cast:
        if not str(c.get('name') or '').strip() or not str(c.get('role') or '').strip() or not str(c.get('look') or '').strip() or not isinstance(c.get('age'), int) or not 21 <= c['age'] <= 90:
            out.append(f'人物 {c["id"]} 要有 name、role、look 和 age（21 岁以上）')
        v = voices.get(c.get('voice'))
        if not v or why[v['id']] or v['sex'] != c.get('sex'):
            out.append(f'人物 {c["id"]} 的 voice 要写一个可用、性别一致的声音 id')
    if len({c['id'] for c in cast}) < len(cast) or len({c.get('voice') for c in cast}) < len(cast):
        out.append('人物编号和声音都不能重复')
    eps = p.get('episodes')
    if not isinstance(eps, list) or not 1 <= len(eps) <= limits['episodes'] or [e.get('id') if isinstance(e, dict) else None for e in eps] != [f'ep{n:02d}' for n in range(1, len(eps) + 1)]:
        return out + [f'episodes 要有 1–{limits["episodes"]} 集，id 依次为 ep01、ep02…']
    goals = []
    for e in eps:
        if not str(e.get('title') or '').strip() or not str(e.get('title_en') or '').strip():
            out.append(f'{e["id"]} 缺少 title 或 title_en')
        if not isinstance(e.get('minutes'), (int, float)) or not 1 <= e['minutes'] <= limits['minutes']:
            out.append(f'{e["id"]} 的 minutes 应为 1–{limits["minutes"]}')
        o = e.get('objectives')
        if not isinstance(o, list) or not 1 <= len(o) <= 4 or not all(isinstance(x, dict) and re.fullmatch(r'O\d+', str(x.get('id'))) and str(x.get('text') or '').strip() for x in o):
            out.append(f'{e["id"]} 要有 1–4 个学习目标，每个含 id（O1…）和 text')
        else:
            goals += [x['id'] for x in o]
    if len(set(goals)) != len(goals):
        out.append('学习目标的编号在全课程中不能重复')
    for d in p.get('decisions') if isinstance(p.get('decisions'), list) else [None]:
        opts = d.get('options') if isinstance(d, dict) else None
        if not isinstance(opts, list) or len(opts) < 2 or not d.get('id') or not d.get('question') or not all(isinstance(o, dict) and o.get('id') and o.get('text') for o in opts) or d.get('recommend') not in [o['id'] for o in opts]:
            out.append('decisions 每项要有 id、question、至少两个 options（id、text）和其中一个作为 recommend')
            break
    return out


# ---------------------------------------------------------------- evidence

def evidence(s):
    """Every learning objective with the questions that test it and what the learner knew after watching. Nothing is assumed."""
    out, count = [], dict(**{'pass': 0}, fail=0, unverified=0)
    for e in episodes(s):
        ep = e['id']
        qs = listed(read(s, f'09_Documents/{{run}}/exercises/{ep}.questions.json'), 'questions')
        answers = {str(a.get('id')): a for a in listed(read(s, f'09_Documents/{{run}}/exercises/{ep}.answers.json'), 'answers')}
        learner = read(s, f'10_Quality_Control/{{run}}/learner/{ep}.json') or {}
        said = {str(a.get('id')): a for a in listed(learner, 'answers')}
        grades = {str(g.get('id')): g for g in listed(read(s, f'10_Quality_Control/{{run}}/check/{ep}.grades.json'))}
        film = read(s, f'10_Quality_Control/{{run}}/film/{ep}.json') or {}
        goals = []
        for o in e['objectives']:
            rows = []
            for q in [q for q in qs if q.get('objective') == o['id']]:
                g = grades.get(str(q['id']))
                rows.append(dict(id=q['id'], question=str(q.get('question') or ''), options=q.get('options') or [], right=str(answers.get(str(q['id']), {}).get('answer', '')), why=str(answers.get(str(q['id']), {}).get('why', '')), said=str(said.get(str(q['id']), {}).get('answer', '')),
                                 at=str(said.get(str(q['id']), {}).get('from', '')), ok=g.get('correct') if g else None, note=str((g or {}).get('note') or '')))
            state = 'fail' if any(r['ok'] is False for r in rows) else 'pass' if rows and all(r['ok'] for r in rows) else 'unverified'
            count[state] += 1
            goals.append(dict(id=o['id'], text=o['text'], state=state, questions=rows))
        out.append(dict(id=ep, title=script_of(s, ep).get('title') or e['title'], seconds=film.get('seconds'), loudness=film.get('loudness'), chapters=film.get('chapters') or [], objectives=goals, confusing=listed(learner, 'confusing')[:20], summary=str(learner.get('summary') or '')[:1200]))
    return dict(count=count, episodes=out)


def summary_text(s, e):
    word = {'pass': '答对', 'fail': '答错', 'unverified': '未验证'}
    lines = [f'# {plan_of(s).get("title") or s["id"]}：证据', '', f'学习目标：答对 {e["count"]["pass"]} 项，答错 {e["count"]["fail"]} 项，未验证 {e["count"]["unverified"]} 项。', '',
             '“答对”表示 AI 试学员只看画面和字幕后答对了对应的练习，不代表真实学生的学习效果。读音、语气和口型没有经过 AI 检查。', '']
    for x in e['episodes']:
        lines += [f'## {x["id"]} {x["title"]}', '', f'时长 {media.clock(x["seconds"])}，响度 {x["loudness"]:.1f} LUFS。' if x['seconds'] else '没有成片。', '', '| 学习目标 | 结果 | 练习 |', '|---|---|---|']
        lines += [f'| {o["id"]} {o["text"]} | {word[o["state"]]} | ' + '；'.join(f'{q["id"]} {"对" if q["ok"] else "未评分" if q["ok"] is None else "错"}' for q in o['questions']) + ' |' for o in x['objectives']]
        lines += [''] + [f'- {c.get("time", "")} {c.get("detail", "")}' for c in x['confusing']] + ([''] if x['confusing'] else [])
    if s['open_issues']:
        lines += ['## 遗留问题', ''] + [f'- [{i.get("severity")}] {i["detail"]}' for i in s['open_issues']]
    return '\n'.join(lines) + '\n'


def write_summary(s, extra=None):
    e = evidence(s)
    folder = ROOT / s['project'] / f'10_Quality_Control/{s["id"]}'
    for f in [folder] + ([extra / f'10_Quality_Control/{s["id"]}'] if extra else []):
        f.mkdir(parents=True, exist_ok=True)
        write_json(f / 'summary.json', dict(e, time=now()))
        (f / 'summary.md').write_text(summary_text(s, e), encoding='utf-8')
    return e


# ---------------------------------------------------------------- publishing texts

def ai_note(text):
    """Every platform is told that this was made by AI."""
    return bool(re.search(r'(?<![A-Za-z])AI(?![A-Za-z])', text))


WRONG_CHANNEL = re.compile(r'YouTube\s+channel\W{0,6}OzAtlas|OzAtlas(?:[\'’]s)?\s+(?:YouTube\s+)?channel|(?:YouTube\s*)?频道\W{0,6}OzAtlas|OzAtlas\s*的\s*(?:YouTube\s*)?频道', re.I)


def channel_problems(folder):
    """The videos are on Phil's channel PL&RS. OzAtlas is the website, nobody finds a channel of that name."""
    name = registry()['publishing']['course']['youtube_channel']
    return [f'{f.name} 把 OzAtlas 写成了 YouTube 频道名，频道名是 {name}' for f in sorted(folder.rglob('*')) if f.is_file() and f.suffix in ('.md', '.json', '.html') and WRONG_CHANNEL.search(f.read_text(encoding='utf-8', errors='ignore'))]


def posts_problems(s):
    items, want = listed(read(s, '09_Documents/{run}/publish/posts.json'), 'items'), [e['id'] for e in s['episodes']]
    if [i.get('key') for i in items] != want:
        return ['posts.json 每集一项，key 依次为 ' + '、'.join(want)]
    out = []
    for i in items:
        for ch, field, most in (('youtube', 'description', 4000), ('shorts', 'text', 2000), ('x', 'text', 270), ('facebook', 'text', 3000), ('instagram', 'caption', 2000), ('tiktok', 'caption', 2000)):
            text = str((i.get(ch) or {}).get(field) or '') if isinstance(i.get(ch), dict) else ''
            if not text.strip() or len(text) > most:
                out.append(f'{i["key"]} 的 {ch}.{field} 要有 1–{most} 字符（现在 {len(text)}）')
            elif not ai_note(text):
                out.append(f'{i["key"]} 的 {ch}.{field} 没有注明由 AI 制作')
        for ch, word in (('youtube', 'YouTube'), ('shorts', 'YouTube Shorts')):
            title = str((i.get(ch) or {}).get('title') or '') if isinstance(i.get(ch), dict) else ''
            if not 1 <= len(title) <= 100 or re.search('[<>]', title):
                out.append(f'{i["key"]} 的 {word} 标题需 1–100 字符，不含尖括号')
        tags = (i.get('youtube') or {}).get('tags') if isinstance(i.get('youtube'), dict) else None
        if tags is not None and (not isinstance(tags, list) or not all(isinstance(x, str) and x.strip() and not re.search('[<>,]', x) for x in tags) or sum(len(x) + 3 for x in tags) > 450):
            out.append(f'{i["key"]} 的 YouTube tags 是英文关键词数组，合计不超过 400 字符')
        if re.search('[<>]', str((i.get('youtube') or {}).get('description') if isinstance(i.get('youtube'), dict) else '')):
            out.append(f'{i["key"]} 的 YouTube 简介不能含尖括号')
        if any(re.search(r'[\u3400-\u9fff]', str(v)) for k, v in i.items() if k != 'key'):
            out.append(f'{i["key"]} 的文案要用英文')
    return out[:10]


def chapter_text(timing):
    """Chapter list for YouTube: it needs at least three chapters of ten seconds, the first at 0:00."""
    heads = timing.get('chapters') or []
    ends = [c['start'] for c in heads[1:]] + [timing.get('seconds', 0)]
    if len(heads) < 3 or any(b - c['start'] < 10 for c, b in zip(heads, ends)):
        return ''
    return '\n'.join(f'{int(c["start"]) // 60}:{int(c["start"]) % 60:02d} {c["title"]}' for c in heads)


def leaks(files):
    """Personal paths, internal folders and addresses that must not become public."""
    import publisher
    out = []
    for f in files:
        if f.suffix.lower() in publisher.TEXT and f.stat().st_size < 5_000_000:
            text = f.read_text(encoding='utf-8', errors='ignore')
            if m := LEAK.search(text) or publisher.SECRET.search(text):
                out.append(f'{f.name} 含有不能公开的内容（本机路径、内部文件夹、邮箱或密钥），位置附近：{text[max(m.start() - 20, 0):m.start()]!r}')
    return out


def install_craft(folder):
    """The reference texts of the film craft, where the models may read them."""
    folder.mkdir(parents=True, exist_ok=True)
    for f in (HERE.parent / 'skills').glob('*.md'):
        if f.name != 'README.md' and (not (folder / f.name).is_file() or (folder / f.name).read_bytes() != f.read_bytes()):
            shutil.copyfile(f, folder / f.name)


def course_files(s, pdf):
    """What the repository of the courses receives: everything a teacher could reuse, except the films."""
    root, run = ROOT / s['project'], s['id']
    docs, target = root / f'09_Documents/{run}', root / f'09_Documents/{run}/course/github'
    shutil.rmtree(target, ignore_errors=True)
    todo = [(docs / 'publish/readme.md', 'README.md'), (pdf, 'handout.pdf'), (docs / 'research/sources.json', 'sources.json'), (root / f'04_Code/{run}/stage.py', 'code/stage.py'), (root / f'04_Code/{run}/theme.py', 'code/theme.py'), (docs / 'look/look.json', 'shots/look.json')]
    for e in s['episodes']:
        ep = e['id']
        todo += [(docs / f'episodes/{ep}.json', f'scripts/{ep}.json'), (docs / f'shots/{ep}.json', f'shots/{ep}.json'), (root / f'04_Code/{run}/scenes/{ep}.py', f'code/scenes/{ep}.py'), (root / f'07_Videos/{run}/subtitles/{ep}.srt', f'subtitles/{ep}.srt')]
        todo += [(docs / f'exercises/{ep}.{k}.json', f'exercises/{ep}.{k}.json') for k in ('questions', 'answers')]
        figures = root / f'04_Code/{run}/figures/{ep}'
        todo += [(f, f'code/figures/{ep}/{f.relative_to(figures).as_posix()}') for f in sorted(figures.rglob('*.py'))] if figures.is_dir() else []
    for src, dest in todo:
        if src.is_file():
            (target / dest).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target / dest)
    return target


class Course(flow.Flow):
    name, kind, line, runs, script, product_word = 'AI Course', 'course', 'E', COURSE_RUNS, HERE / 'course.py', '课程'

    def cfg(self):
        return config()

    def list_steps(self, s, cfg=None):
        return course_steps(s, cfg)

    def redo_choices(self, s):
        return [c for c in super().redo_choices(s) if not c['id'].startswith('learn')]  # a learner who is told what to answer proves nothing

    def tools(self):
        return super().tools() + '\n- 本机没有 LaTeX。渲染、配音、剪辑和 PDF 由本机程序完成，你不用自己调用'

    def prompt_extra(self, s, step):
        run, root, part = s['id'], ROOT / s['project'], step.get('part')
        sid = step['id'].removesuffix(f'-{part}') if part else step['id']
        cfg, p, out = self.cfg(), plan_of(s), []
        tool = f'python -I -B -X utf8 "{MEDIA.as_posix()}"'
        if sid == 'plan':
            why = media.available(cfg)
            out.append('## 可用的声音\n' + '\n'.join(f'- {v["id"]}：{v["name"]}，{v["sex"]}' for v in cfg['voices'] if not why[v['id']]) + '\nPhil 会在 H1 试听全部声音后决定每个人物用哪一个，不用写进 decisions。')
        if sid in CRAFT:
            folder = root / f'12_Logs/{run}/craft'
            install_craft(folder)
            out.append('## 写法参考\n先读这些文件（来自 GitHub 的短剧制作方法，只借鉴写法；里面的编号规则、文件名和竖屏要求不适用，与任务不一致时以任务为准）：\n' + '\n'.join(f'- 12_Logs/{run}/craft/{n}.md' for n in CRAFT[sid]))
        if sid in ('look', 'script', 'visual') and cast_of(s):
            out.append('## 人物\n' + '\n'.join(f'- {c["id"]}：{c.get("name")}，{c.get("age")} 岁，{c.get("role")}；{c.get("look")}' for c in cast_of(s)) + f'\n故事：{p.get("story")}')
        if len(s.get('episodes') or []) < len(p.get('episodes') or []) and sid not in ('plan', 'look'):
            out.append(f'- Phil 决定这次只做前 {len(s["episodes"])} 集（{"、".join(e["id"] for e in s["episodes"])}），其余的以后再做，不要为它们写内容，也不要在视频里许诺下一集何时出现。')
        if part and sid in ('script', 'visual', 'proof', 'keycheck', 'check', 'learn'):
            e = lesson(s, part)
            text = f'## 这一集\n{part}《{e.get("title")}》，方案约 {e.get("minutes"):g} 分钟'
            if sid == 'learn':  # what a student knows before the lesson, and nothing more
                text += f'\n你是谁：{p.get("audience")}\n已具备的基础：' + ('、'.join(map(str, p.get('prerequisites') or [])) or '无')
            else:
                text += '\n学习目标：\n' + '\n'.join(f'- {o["id"]} {o["text"]}' for o in e.get('objectives') or [])
            out.append(text)
        if sid in ('look', 'script'):
            out.append(f'写好剧本后检查格式和时长：\n{tool} script {run} {part or "sample"}')
        if sid in ('look', 'visual'):
            ep = part or 'sample'
            out.append(f'''## 检查分镜
{tool} boards {run} {ep}
## 教学画面怎么写
只有 board 镜头用代码画；talk 和 scene 由程序按分镜生成，不写类。
先读 04_Code/{run}/stage.py（由程序放入，不要修改），里面写明了全部用法和检查规则。要点：
- 每个 board 镜头一个类，类名是大写的镜头编号（s03 → S03），继承 Shot，只写 play_shot(self)；文件开头写 from stage import * 和 from theme import *。
- self.at(2) 等到第 2 句开始；run_time=self.left(2) 让动画持续到第 2 句结束；不写绝对秒数。镜头结束前的画面会保持到配音结束。屏幕文字用英文。
- 画面 14.2 × 8 单位，中心为原点。文字的下边缘不能低于 BOTTOM_EDGE（−2.95），下面是字幕。字号至少 20，正文建议 32 以上。
- 文字用 Text(…, font=FONT)，代码用 Text(…, font=MONO)。没有 LaTeX：不能用 MathTex、Tex，公式用 Text 拼出来，坐标轴的数字用 numbers()。
- 图片用 ImageMobject(asset("{ep}/文件名.png"))。画面代码不能读写其他文件，也不能导入 os、requests 等。
- 不要让画面连续 {cfg["video"]["still_seconds"]} 秒不变；不要让两段文字重叠；离开的内容要 FadeOut。
预览（低分辨率，检查规则与正式渲染相同）：
{tool} preview {run} {ep} [s03 s04 …]
不写镜头就渲染全部 board 镜头。镜头多时每次最多 8 个，并把命令的时限设为 10 分钟。它会列出问题和截图的位置；截图在 12_Logs/{run}/preview/{ep}/，用 Read 逐张打开。''')
        if sid == 'visual' and (done := read(s, f'12_Logs/{{run}}/media/{part}/animated.json')) and (root / f'04_Code/{run}/scenes/{part}.py').is_file():
            here = {x['id']: {k: x.get(k) for k in ASKED} for x in media.shots_of(script_of(s, part))}
            changed = [k for k in here if done.get(k) != here[k]]
            out.append('## 已有的分镜和画面\n这一集已经做过一版，在原文件上改，不要重写。' + (f'剧本之后有变化的镜头：{"、".join(changed)}；其余镜头的剧本没有变，除非下面的意见提到，否则保持不动，因为改动一个字就会重新生成那个镜头。' if changed else '剧本没有变化，只按下面的意见修改，没有提到的镜头一个字都不要动。') + (f'剧本中已删除的镜头：{"、".join(k for k in done if k not in here)}。' if set(done) - set(here) else ''))
        if sid == 'check':
            f = read(s, f'10_Quality_Control/{{run}}/film/{part}.json') or {}
            out.append(f'- 程序已检查：{f.get("width")}×{f.get("height")}、{media.clock(f.get("seconds") or 0)}、响度、完整解码、教学画面的文字出界和重叠、画面空白，不用重复。真人镜头占 {f.get("people") or 0:.0%}。')
        if sid == 'publish':
            import publisher
            pub = publisher.registry()['publishing']
            base_url = pub['site'] + pub['site_paths']['E']
            rows = []
            for e in s['episodes']:
                t = timing_of(s, e['id'])
                rows.append(f'- {e["id"]}（{media.clock(t.get("seconds") or 0)}）：' + '，'.join(f'{x["id"]} {x["seconds"]:.0f}' for x in t.get('shots') or []))
            slug = next((c['prefix'].rstrip('/').split('/')[-1] for c in publisher.online(s).values() if c.get('prefix')), None)
            taken = sorted({m['slug'] for r in self.all() if r['id'] != s['id'] and isinstance(m := read(r, '09_Documents/{run}/publish/manifest.json'), dict) and m.get('slug')})
            out.append('## 各镜头的秒数（选短视频用）\n' + '\n'.join(rows))
            out.append(f'## 发布位置\n- 网站：{base_url}<slug>/（英文）和 {pub["site"]}zh/{pub["site_paths"]["E"]}<slug>/（中文）' + (f'\n- 这门课已经发布过，slug 必须写 {slug}' if slug else '') + (f'\n- 其他课程已用的 slug：{"、".join(taken)}' if taken and not slug else ''))
        return out

    # ------------------------------------------------ H1, H2 and what Phil hears

    def pick_voices(self, s, voices, rate):
        cfg, cast = self.cfg(), cast_of(s)
        have, why = {v['id']: v for v in cfg['voices']}, media.available(cfg)
        chosen = {c['id']: (voices or {}).get(c['id']) or (s.get('voices') or {}).get(c['id']) or c.get('voice') for c in cast}
        for v in chosen.values():
            if v not in have or why[v]:
                raise ValueError('这个声音不能用' + (f'：{why[v]}' if v in have else ''))
        if len(set(chosen.values())) < len(chosen):
            raise ValueError('两个人物不能用同一个声音')
        if rate not in cfg['rates']:
            raise ValueError('请选择语速')
        s['voices'], s['rate'] = chosen, rate
        return '，'.join(f'{c.get("name")} 用 {have[chosen[c["id"]]]["name"]}' for c in cast) + f'，语速{cfg["rates"][rate]}'

    def at_h1(self, s, extra):
        p = plan_of(s)
        chosen = self.pick_voices(s, extra.get('voices'), extra.get('rate') or 'normal')
        n = int(extra.get('count') or len(p['episodes']))
        if not 1 <= n <= len(p['episodes']):
            raise ValueError('请选择做几集')
        self.set_episodes(s, p['episodes'][:n])
        event(s, f'Phil 选择的声音：{chosen}；制作 {n} 集', 'H1')
        return None

    def set_episodes(self, s, eps):
        s['episodes'] = [dict(id=e['id'], title=str(e.get('title') or '')) for e in eps]
        steps = self.by_id(s)
        for sid in list(s['steps']):
            if sid not in steps:
                s['steps'].pop(sid)
        for sid in steps:
            s['steps'].setdefault(sid, fresh())

    def at_h2(self, s):
        write_summary(s, extra=product_dir(s))

    def sound(self, run_id, voices=None, rate=None, words=None, ep=None):
        """Phil listened: another voice for a character, another speed, or how to read some words. No AI call is needed; shots whose sound changed are made again."""
        if load_run(run_id)['status'] in FINAL:
            raise ValueError('课程已结束，请先点「修订」')
        pairs = {str(k).strip(): str(v).strip() for k, v in (words or {}).items() if str(k).strip() and str(v).strip()}
        if any(len(k) > 40 or len(v) > 80 for k, v in pairs.items()):
            raise ValueError('读音表每一项不要超过 40 字')
        with edit_run(run_id) as s:
            if s['gates'].get('H1', {}).get('state') != 'approved':
                raise ValueError('批准方案后才能调整')
            eps = [e['id'] for e in s['episodes'] if not ep or e['id'] == ep]
            ready = [e for e in eps if s['steps'].get(f'voice-{e}', {}).get('status') in ('done', 'running', 'blocked')]
            if pairs:
                hit = []
                for e in ready:
                    data = script_of(s, e)
                    said = ''.join(x for shot in media.shots_of(data) for x in media.sentences(shot))
                    mine = {k: v for k, v in pairs.items() if k in said}
                    if mine:
                        data['lexicon'] = {**(data.get('lexicon') or {}), **mine}
                        write_json(ROOT / s['project'] / f'09_Documents/{run_id}/episodes/{e}.json', data)
                        hit.append(e)
                if not hit:
                    raise ValueError('已配音的剧本中没有这些字，请按字幕上的写法填写')
                ready, what = hit, '读音：' + '，'.join(f'{k} 读作 {v}' for k, v in pairs.items())
            else:
                before = s.get('voices'), s.get('rate')
                what = '声音改为 ' + self.pick_voices(s, voices, rate or s.get('rate') or 'normal')
                if before == (s['voices'], s['rate']):
                    raise ValueError('声音和语速没有变化')
            base.record_decision(s, '试听', 'comment', what)
            self.reset(s, [f'voice-{e}' for e in ready])
            s.update(status='QUEUED', error=None, paused=False)
            event(s, f'Phil 试听后调整，重新配音 {len(ready)} 集：{what}')
        self.wake(run_id)
        return len(ready)


class Engine(flow.Engine):
    # ------------------------------------------------ checks

    def output_problems(self, s, step, o, path):
        root, run, ep, kind = ROOT / s['project'], s['id'], step.get('part') or 'sample', o.get('check')
        if kind is None or checks.check_file(path, o):
            return []
        name, plan = path.name, plan_of(s)
        script = script_of(s, ep)
        shots = [x['id'] for x in media.shots_of(script) if isinstance(x, dict) and x.get('id')] if isinstance(script.get('chapters'), list) else []
        if kind == 'plan':
            return ['plan.json：' + x for x in plan_problems(plan, self.cfg)]
        if kind == 'look':
            return ['look.json：' + x for x in media.look_problems(read_json(path), [c['id'] for c in cast_of(s)])]
        if kind == 'boards':
            return [f'{name}：{x}' for x in media.boards_problems(read_json(path), ep, script)] if shots else []
        if kind == 'theme':
            media.install_stage(root / f'04_Code/{run}')
            return media.scene_problems(path) + ([] if media.background(path.parent) else ['theme.py 要有一行 BACKGROUND = "#十六进制颜色"'])
        if kind == 'scenes':
            return media.scene_problems(path, [x['id'] for x in media.shots_of(script) if x.get('kind') == 'board'] if shots else None)
        if kind == 'episode':
            e = lesson(s, ep)
            return [f'{name}：{x}' for x in media.episode_problems(read_json(path), ep, [c['id'] for c in cast_of(s)], self.cfg['limits'], e.get('minutes'), media.SAMPLE if ep == 'sample' else None, (read(s, '09_Documents/{run}/look/look.json') or {}).get('sets'))]
        questions = listed(read(s, f'09_Documents/{{run}}/exercises/{ep}.questions.json'), 'questions')
        ids = [str(q.get('id')) for q in questions]
        if kind == 'questions':
            goals, out = [x['id'] for x in lesson(s, ep).get('objectives') or []], []
            if not 3 <= len(questions) <= 8 or len(set(ids)) != len(ids) or not all(q.get('id') and str(q.get('question') or '').strip() for q in questions):
                out.append(f'{name}：要有 3–8 题，每题含不重复的 id 和 question')
            if missing := [g for g in goals if g not in [q.get('objective') for q in questions]]:
                out.append(f'{name}：学习目标 {"、".join(missing)} 没有练习')
            if wrong := [q.get('id') for q in questions if q.get('objective') not in goals]:
                out.append(f'{name}：{"、".join(map(str, wrong))} 的 objective 不是本集的学习目标')
            if any(k in q for q in questions for k in ('answer', 'why')):
                out.append(f'{name}：题目文件里不能有答案')
            return out + [f'{name}：{q["id"]} 是选择题，要有 options' for q in questions if q.get('type') == 'choice' and len(q.get('options') or []) < 2]
        if kind == 'answers':
            a = listed(read_json(path), 'answers')
            if [str(x.get('id')) for x in a] != ids:
                return [f'{name}：每题一项，顺序和编号与题目相同']
            return [f'{name}：{x["id"]} 要有 answer、why 和有效的镜头编号 shot' for x in a if not str(x.get('answer', '')).strip() or not str(x.get('why') or '').strip() or x.get('shot') not in shots]
        if kind == 'learner':
            a = listed(read_json(path), 'answers')
            return [] if sorted(str(x.get('id')) for x in a) == sorted(ids) and all(str(x.get('answer', '')).strip() for x in a) else [f'{name}：每道题都要有 id 和 answer，不会就写 I don’t know']
        if kind == 'grades':
            g = listed(read_json(path))
            return [] if sorted(str(x.get('id')) for x in g) == sorted(ids) and all(isinstance(x.get('correct'), bool) for x in g) else [f'{name}：每道题一项，含 id 和 correct（true 或 false）']
        if kind == 'handout':
            return media.handout_problems(root, run)
        if kind == 'shorts':
            return ['shorts.json：' + x for x in media.short_problems(read_json(path), {e['id']: timing_of(s, e['id']) for e in s['episodes']}, self.cfg['limits']['short_seconds'])]
        if kind == 'posts':
            return posts_problems(s) + channel_problems(path.parent)
        if kind == 'card':
            import publisher
            m = read_json(path)
            try:
                publisher.need(re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', str(m.get('slug'))), 'manifest.json 的 slug 只能用小写英文、数字和连字符，3–60 字符')
                publisher._card(m, 'E')
            except ValueError as e:
                return [str(e)]
        return []

    def basis(self, s, step):
        """Work of the models does not depend on how the voice sounds. Another voice, speed or reading of a word gives new
        times, but the storyboard, the test and the texts stay valid; the programs check the new film themselves."""
        part = step.get('part')
        if (step['id'].removesuffix(f'-{part}') if part else step['id']) not in ('visual', 'keycheck', 'learn', 'check', 'publish'):
            return super().basis(s, step)
        steps, h, root = self.steps(s), hashlib.sha256(), ROOT / s['project']

        def add(rel):
            p = root / rel
            h.update(f'{rel}|{sha(p) if p.is_file() else "-"}\n'.encode())
        for d in flow.requires(step):
            ep = steps[d].get('part')
            kind = d.removesuffix(f'-{ep}') if ep else d
            if kind == 'voice':
                continue
            if kind == 'film' or kind == 'script':
                data = script_of(s, ep)
                h.update(json.dumps([[c.get('title'), c.get('shots')] for c in data.get('chapters') or []], ensure_ascii=False, sort_keys=True).encode())
                add(f'09_Documents/{s["id"]}/exercises/{ep}.questions.json')
            if kind == 'script':
                add(f'09_Documents/{s["id"]}/exercises/{ep}.answers.json')
            elif kind == 'film':
                add(f'04_Code/{s["id"]}/scenes/{ep}.py')
                add(f'04_Code/{s["id"]}/theme.py')
                add(f'09_Documents/{s["id"]}/shots/{ep}.json')
                keys = root / f'05_Images/{s["id"]}/keys/{ep}'
                for f in sorted(keys.glob('*.png')) if keys.is_dir() else []:
                    add(f.relative_to(root).as_posix())
                assets = root / f'05_Images/{s["id"]}/assets'
                for f in self.tree(assets) if assets.is_dir() else []:
                    add(f.relative_to(root).as_posix())
            else:
                for o in steps[d]['outputs']:
                    p = root / path_of(o['path'], s['id'])
                    for f in self.tree(p) if p.is_dir() else [p]:
                        add(f.relative_to(root).as_posix())
        return h.hexdigest()

    def finished(self, s, step, res):
        sid, part = step['id'], step.get('part')
        if sid == 'plan' and s['gates'].get('H1', {}).get('state') != 'approved':
            p = plan_of(s)
            s['title'] = p.get('title')
            self.flow.set_episodes(s, p['episodes'])
        if part and sid.startswith('visual'):
            write_json(ROOT / s['project'] / f'12_Logs/{s["id"]}/media/{part}/animated.json', {x['id']: {k: x.get(k) for k in ASKED} for x in media.shots_of(script_of(s, part))})
        if step['kind'] in ('auto', 'package'):
            s['rounds'].pop(sid, None)

    def fault(self, s, step, res, text):
        """The voice, the rendering or the packaging found something: back to whoever can repair it, a few times."""
        r, target = s['steps'][step['id']], res.get('owner')
        if not target or target not in self.steps(s):
            return False
        n, limit = s['rounds'].get(step['id'], 0), self.cfg['limits']['build_rounds']
        if n >= limit:
            r.update(status='pending', job='diagnosis')
            event(s, f'{step["title"]} {n + 1} 次未通过，由 {self.cfg["judge"]} 诊断：{text[:300]}', step['id'])
            return True
        say(s, target, step['title'], text)
        event(s, f'{step["title"]} 未通过，退回「{self.steps(s)[target]["title"]}」：{text[:300]}', step['id'])
        self.flow.reset(s, [target])
        s['rounds'][step['id']] = n + 1
        self.flow.other_next(s, target)
        return True

    # ------------------------------------------------ programs

    def note(self, step, token):
        def write(text):
            with edit_run(self.id) as s:
                if (r := s['steps'].get(step['id'])) and r.get('token') == token:
                    r['doing'] = str(text)[:300]
        return write

    def local(self, s, step, token, stop):
        start = time.monotonic()
        out = getattr(self, 'do_' + (step.get('auto') or 'package'))(s, step, stop, self.note(step, token))
        res = dict(dict(outputs=[], problems=[], summary=''), **out)
        if not res['problems']:
            files, bad = self.files(s, step)
            res.update(outputs=files, problems=bad)
        res['seconds'] = round(time.monotonic() - start, 1)
        return res

    environment_check, make_voice, voice_samples = staticmethod(media.environment_check), staticmethod(media.make_voice), staticmethod(media.voice_samples)
    make_film, make_short, make_pdf = staticmethod(media.make_film), staticmethod(media.make_short), staticmethod(media.make_pdf)
    make_cast, make_keys, crew = staticmethod(media.make_cast), staticmethod(media.make_keys), staticmethod(gen.Crew)

    def alone(self, s, ep, stop, note, job):
        """job(crew) with the graphics card and the rendering processes for itself."""
        note('等待其他集完成')
        while not RENDER.acquire(timeout=1):
            if stop():
                raise cli.Swapped()
        try:
            with self.crew(ROOT / s['project'] / f'12_Logs/{s["id"]}/media/{ep}/studio', stop, note) as crew:
                return job(crew)
        finally:
            RENDER.release()

    def do_env(self, s, step, stop, note):
        root = ROOT / s['project']
        media.install_stage(root / f'04_Code/{s["id"]}')
        install_craft(root / f'12_Logs/{s["id"]}/craft')
        found = self.environment_check(self.cfg, root / f'12_Logs/{s["id"]}/environment')
        write_json(root / f'10_Quality_Control/{s["id"]}/environment.json', dict(time=now(), results=found))
        return dict(problems=[f'{x["name"]}：{x["detail"]}' for x in found if not x['ok'] and x['required']], summary='；'.join(x['detail'] for x in found if x['ok'])[:300])

    def do_sample(self, s, step, stop, note):
        """Characters, places, voices and a short real film, so that Phil decides by looking and listening."""
        root, run, fps = ROOT / s['project'], s['id'], self.cfg['video']['fps']
        t = self.make_voice(root, run, 'sample', voices_of(s, self.cfg), 'normal', fps, stop, note)
        names = self.voice_samples(root, run, self.cfg, stop, note)

        def job(crew):
            bad = self.make_cast(root, run, read(s, '09_Documents/{run}/look/look.json'), crew, note)
            return bad or self.make_keys(root, run, 'sample', self.cfg, crew, stop, note) or self.make_film(root, run, 'sample', self.cfg, crew, stop, note)[0]
        bad = self.alone(s, 'sample', stop, note, job)
        return dict(problems=bad, owner='look', summary=f'样片 {media.clock(t["seconds"])}，{len(cast_of(s))} 个人物，{len(names)} 种声音可以试听')

    def do_voice(self, s, step, stop, note):
        ep, root = step['part'], ROOT / s['project']
        t = self.make_voice(root, s['id'], ep, voices_of(s, self.cfg), s.get('rate') or 'normal', self.cfg['video']['fps'], stop, note)
        want, most, bad = lesson(s, ep).get('minutes'), self.cfg['limits']['live_seconds'] * 1.35, []
        if want and not 0.55 * want <= t['seconds'] / 60 <= 1.6 * want:
            bad.append(f'实际配音 {media.clock(t["seconds"])}，方案是 {want:g} 分钟，相差太多。请增减内容，不要用停顿凑时间')
        bad += [f'{x["id"]} 实际 {x["seconds"]:.1f} 秒，有人物的镜头最多约 {most:.0f} 秒，请拆成两个镜头' for x in t['shots'] if x.get('kind') != 'board' and x['seconds'] > most]
        if bad:
            return dict(problems=bad, owner=f'script-{ep}')
        return dict(summary=f'{len({x.get("who") for x in t["shots"]})} 个声音，{media.clock(t["seconds"])}，{sum(len(x["lines"]) for x in t["shots"])} 句')

    def do_keys(self, s, step, stop, note):
        ep, root = step['part'], ROOT / s['project']
        bad = self.alone(s, ep, stop, note, lambda crew: self.make_keys(root, s['id'], ep, self.cfg, crew, stop, note))
        return dict(problems=bad, owner=f'visual-{ep}') if bad else dict(summary=f'{len(media.live(script_of(s, ep)))} 个首帧')

    def do_film(self, s, step, stop, note):
        ep, root = step['part'], ROOT / s['project']
        bad, r = self.alone(s, ep, stop, note, lambda crew: self.make_film(root, s['id'], ep, self.cfg, crew, stop, note))
        return dict(problems=bad, owner=f'visual-{ep}') if bad else dict(summary=f'{media.clock(r["seconds"])}，{r["shots"]} 个镜头，真人画面 {r.get("people") or 0:.0%}，{r["bytes"] / 1e6:.0f} MB，响度 {r["loudness"]:.1f} LUFS，完整解码通过')

    def do_package(self, s, step, stop, note):
        """Everything that is delivered, exactly as it would become public, with the evidence for every objective."""
        import publisher
        root, run, eps = ROOT / s['project'], s['id'], [e['id'] for e in s['episodes']]
        back = lambda bad: dict(problems=bad[:15], owner='publish')
        for ep in eps:
            r = read(s, f'10_Quality_Control/{{run}}/film/{ep}.json') or {}
            film = root / f'07_Videos/{run}/episodes/{ep}.mp4'
            if not film.is_file() or r.get('film') != sha(film):
                raise cli.Paused(f'{ep} 的视频在检查后被改动或删除，请从「合成」重做这一集')
        shorts = read(s, '09_Documents/{run}/publish/shorts.json')
        bad = media.short_problems(shorts, {ep: timing_of(s, ep) for ep in eps}, self.cfg['limits']['short_seconds'])
        if bad:
            return back(['shorts.json：' + x for x in bad])
        folder = root / f'07_Videos/{run}/shorts'
        for f in folder.glob('*') if folder.is_dir() else []:
            if f.stem not in eps:
                f.unlink()  # an episode that is no longer part of the course
        for x in shorts:
            self.make_short(root, run, x, self.cfg, stop, note)
        title = plan_of(s).get('title') or run
        pdf = self.make_pdf(root, run, title, stop, note)
        publish = root / f'09_Documents/{run}/publish'
        shutil.copy2(pdf, publish / 'site/handout.pdf')
        shared = course_files(s, pdf)
        items = []
        for i in listed(read(s, '09_Documents/{run}/publish/posts.json'), 'items'):
            times = chapter_text(timing_of(s, i['key']))
            y = dict(i['youtube'], description=i['youtube']['description'].rstrip() + (f'\n\n{times}' if times else ''))
            items.append(dict(i, youtube=y, videos=dict(youtube=f'07_Videos/{run}/episodes/{i["key"]}.mp4', short=f'07_Videos/{run}/shorts/{i["key"]}.mp4')))
        write_json(root / f'09_Documents/{run}/launch/posts.json', dict(items=items))
        note('检查公开内容')
        public = [f for f in publish.rglob('*') if f.is_file() and f.suffix in ('.html', '.css', '.js')] + [root / f'09_Documents/{run}/launch/posts.json']
        bad = [x for x in leaks([f for f in public if f.name != 'posts.json'] + [f for f in shared.rglob('*') if f.is_file()])]
        words = root / f'12_Logs/{run}/media/public.txt'
        words.parent.mkdir(parents=True, exist_ok=True)
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', (publish / 'handout.md').read_text(encoding='utf-8-sig')) + json.dumps([{k: v for k, v in i.items() if k != 'videos'} for i in items], ensure_ascii=False)
        words.write_text(text, encoding='utf-8')
        bad += [x.replace('public.txt', '讲义或文案') for x in leaks([words])]
        for f in ('site/index.html', 'site/zh/index.html'):
            t = (publish / f).read_text(encoding='utf-8', errors='ignore')
            bad += [f'{f} 没有注明由 AI 制作'] if not ai_note(t) else []
            bad += [f'{f} 没有讲义 handout.pdf 的链接'] if 'handout.pdf' not in t else []
            bad += [f'{f} 要有且只有一行 <!-- VIDEOS -->'] if t.count('<!-- VIDEOS -->') != 1 else []
        bad += ['readme.md 没有注明由 AI 制作'] if not ai_note((publish / 'readme.md').read_text(encoding='utf-8')) else []
        bad += publisher.site_problems(s)
        if bad:
            return back(bad)
        note('核对学习目标的证据')
        e = write_summary(s)
        keep, seen = [f'07_Videos/{run}/episodes', f'07_Videos/{run}/shorts', f'07_Videos/{run}/subtitles', f'09_Documents/{run}/course', f'09_Documents/{run}/publish', f'09_Documents/{run}/launch', f'09_Documents/{run}/research', f'09_Documents/{run}/episodes', f'09_Documents/{run}/exercises', f'09_Documents/{run}/look', f'09_Documents/{run}/shots', f'05_Images/{run}/cast', f'05_Images/{run}/sets', f'05_Images/{run}/keys',
                      f'06_Audio/{run}', f'04_Code/{run}', f'05_Images/{run}/assets', f'00_Requirements/{run}', *[f'10_Quality_Control/{run}/{n}' for n in ('proof', 'keys', 'learner', 'check', 'film')]], []
        for rel in keep:
            p = safe(root / rel)
            seen += [checks._entry(f) for f in (sorted(x for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts) if p.is_dir() else [])]
        write_json(root / f'08_Results/{run}/candidate/manifest.json', dict(run=run, time=now(), title=title, files=seen))
        c, total = e['count'], sum(x['seconds'] or 0 for x in e['episodes'])
        return dict(summary=f'{len(eps)} 集共 {media.clock(total)}；学习目标：答对 {c["pass"]} 项，答错 {c["fail"]} 项，未验证 {c["unverified"]} 项')


Course.engine = Engine
FLOW = Course()
steps_of = FLOW.by_id


# ---------------------------------------------------------------- starting points

def publish(run_id):
    import publisher
    return publisher.publish_run(run_id)


def publish_now(run_id):
    import publisher
    return publisher.publish_now(run_id)


def refresh(run_id):
    import publisher, gitsync
    seen = lambda: [(ch, p['key']) for ch in ('youtube', 'shorts') for p in (((load_run(run_id).get('publish') or {}).get('channels') or {}).get(ch) or {}).get('posts') or [] if p.get('seen')]
    web = lambda: (((load_run(run_id).get('publish') or {}).get('channels') or {}).get('website') or {}).get('state')
    before = seen(), web()
    out = publisher.refresh(run_id)
    if (seen(), web()) != before:
        gitsync.trigger('lists')  # the course page of the website shows them now
    return out


def daily():
    import publisher
    out = dict(started=FLOW.kick())
    try:
        out['metrics'] = publisher.sync_metrics('course')
    except Exception as e:
        out['metrics'] = str(e)[:200]
    return out  # the course list on the website is part of the one daily sync (gitsync.py)


def validate():
    eps = [dict(id=f'ep{n:02d}', title='') for n in (1, 2, 3)]
    return FLOW.validate(({}, dict(episodes=eps[:1]), dict(episodes=eps)))


def main(argv=None):
    if sys.stdout is None:  # pythonw, started by the Windows task scheduler
        sys.stdout = open(os.devnull, 'w', encoding='utf-8')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='AI Course')
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('new')
    a.add_argument('direction')
    a.add_argument('--project')
    for c in ('run', 'answer', 'publish', 'publish-now', 'refresh', 'status', 'pause', 'resume'):
        sub.add_parser(c).add_argument('run_id')
    for c in ('kick', 'daily', 'validate'):
        sub.add_parser(c)
    o = ap.parse_args(argv)
    if o.cmd == 'new':
        print(FLOW.new_run(o.direction, o.project)['id'])
        FLOW.kick()
    elif o.cmd == 'status':
        s = load_run(o.run_id)
        print(s['status'], s.get('error') or '')
        for x in FLOW.by_id(s).values():
            r = s['steps'].get(x['id'], {})
            print(f'  {x["id"]:16} {r.get("status", ""):8} {r.get("provider") or "":7} {(r.get("summary") or "")[:80]}')
    elif o.cmd in ('pause', 'resume'):
        print(getattr(FLOW, o.cmd)(o.run_id)['status'])
    elif o.cmd == 'validate':
        validate()
        print('course.json OK')
    else:
        job = {'publish': publish, 'publish-now': publish_now, 'refresh': refresh, 'daily': daily, 'kick': FLOW.kick, 'run': FLOW.run, 'answer': FLOW.answer}[o.cmd]
        print(json.dumps(job(*([o.run_id] if hasattr(o, 'run_id') else [])), ensure_ascii=False, default=str))


if __name__ == '__main__':
    main()
