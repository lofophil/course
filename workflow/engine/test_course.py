"""Offline tests for AI Course: fake agents, voices, pictures and films are small, well-formed files; nothing is sent anywhere.
The real programs are tested by test_course_real.py.

Run:  C:\\ProgramData\\miniconda3\\python.exe -I -B 08_AI_Course/engine/test_course.py"""
import sys, os, re, json, time, threading, unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]
import test_pipeline as tp  # temporary root, no network, no real agents
from test_pipeline import common, cli, fake_file
import flow, course, course_ui, publisher, gitsync, pipeline
import course_media as media
import course_gen as gen
import youtube
from course import FLOW
flow.TICK = 0.02
cli.toolbox = lambda: {'python': sys.executable, 'bash': None}
media.available = lambda cfg: {v['id']: None if v['id'] != 'fable' else '没有安装' for v in cfg['voices']}
MP4 = b'\x00\x00\x00\x18ftypmp42'
SAY = 'This sentence explains one idea of the lesson, and every single word of it is read aloud.'
CAST = [dict(id='maya', name='Maya', role='主讲', sex='女', age=38, look='深色头发', voice='heart'), dict(id='ben', name='Ben', role='农场主', sex='男', age=45, look='灰色短发', voice='michael')]
IDS = ['maya', 'ben']
LOOK = dict(style='Natural cinematic colours, soft contrast, 35 mm lens.', people={c: dict(look='A person of about 40 with brown hair.', wear='a plain dark green cotton shirt.') for c in IDS}, sets={k: dict(prompt='A small bright office with a wooden desk and a large window on the left.') for k in ('office', 'field')})
SCENE = 'from stage import *\nfrom theme import *\n' + '\n'.join(f'class S{n:02d}(Shot):\n    def play_shot(self):\n        self.play(FadeIn(Text("{n}", font=FONT)))\n' for n in range(1, 13)) + '# ' + '说明' * 60


def goals(ep):
    return [dict(id=f'O{int(ep[2:]) * 2 - 1}', text='能解释'), dict(id=f'O{int(ep[2:]) * 2}', text='能计算')]


def script(ep, shots=12, title='NDVI', **more):
    def shot(n):  # talk, talk, action, teaching board
        if n % 4 == 0:
            return dict(id=f's{n:02d}', kind='board', who='maya', say=[SAY, SAY, {'pause': 1}], show='曲线出现', text=['NDVI'])
        return dict(dict(id=f's{n:02d}', kind='scene' if n % 4 == 3 else 'talk', who=IDS[n % 2], set='office', say=[SAY], show='说话'), **(dict(people=IDS) if n % 4 == 3 else {}))
    s = [shot(n) for n in range(1, shots + 1)]
    return dict(dict(id=ep, title=title, lexicon={}, chapters=[c for c in (dict(title='Problem', shots=s[:2]), dict(title='Idea', shots=s[2:4]), dict(title='Summary', shots=s[4:])) if c['shots']]), **more)


def board(script_, **more):
    return dict(id=script_['id'], shots=[dict(dict(id=s['id'], size='medium shot', frame='maya sits at the desk in the centre of the picture and looks at the camera, calm.', motion='She nods slowly. Static camera.'), **more.get(s['id'], {})) for s in media.live(script_)])


class Agent:
    """Writes what the prompt asks for. say[step, job] = list of things to do differently, one per call."""
    def __init__(self, eps=2, **k):
        self.calls, self.say, self.prompts, self.now, self.peak, self.pairs = [], {}, {}, set(), 0, set()
        self.lock, self.wait, self.plan, self.eps, self.extra = threading.Lock(), 0.03, {}, eps, {}
        self.__dict__.update(k)

    def __call__(self, provider, prompt, cwd, network=False, timeout=0, log=None, model=None, read=None):
        if read:
            self.calls.append(('talk', provider, 'talk'))
            return dict(text='结论。\n## 修改意见清单\n1. 改', seconds=0.1)
        run, kind, sid = re.findall(r'写到 10_Quality_Control/([^/]+)/(steps|verdicts|diagnosis)/([\w-]+)\.json', prompt)[-1]
        job = 'check' if '# 复核：' in prompt else 'answer' if '# 读取 Phil' in prompt else 'diagnosis' if kind == 'diagnosis' else 'make'
        with self.lock:
            self.calls.append((sid, provider, job))
            self.prompts.setdefault((sid, job), []).append(prompt)
            self.pairs |= {frozenset((sid, x)) for x in self.now}
            self.now.add(sid)
            self.peak = max(self.peak, len(self.now))
            todo = self.say.get((sid, job)) or []
            do = todo.pop(0) if todo else {}
        try:
            time.sleep(do.get('sleep', self.wait))
            if do.get('raise'):
                raise do['raise']
            if do.get('refill'):  # the quota is back while the other platform works
                with common.edit_run(run) as s:
                    s['limited'], s['limited_until'] = {}, {}
            return self.write(run, kind, sid, prompt, Path(cwd), do)
        finally:
            with self.lock:
                self.now.discard(sid)

    def write(self, run, kind, sid, prompt, cwd, do):
        out = cwd / '10_Quality_Control' / run / kind / f'{sid}.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        if '## 必须产出' in prompt and not do.get('nothing'):
            for line in prompt.split('## 必须产出')[1].split('\n\n')[0].strip().splitlines():
                rel, k, extra = re.match(r'- (\S+)（(\w+)(?:；(.*))?）$', line).groups()
                self.one(cwd / rel, rel, k, extra or '', run, sid, do, cwd)
        say = dict(steps=dict(status='done', summary=sid + ' 完成', open_issues=[]), verdicts=dict(verdict='pass', score=8, summary='可以', issues=[]),
                   diagnosis=dict(root_cause='原因', restart_step=None, fix_instructions='改', needs_phil=False))[kind]
        out.write_text(json.dumps({**say, **do.get('report', {})}, ensure_ascii=False), encoding='utf-8')
        return dict(text='好', seconds=0.1, usage=dict(model='m'))

    def one(self, p, rel, k, extra, run, sid, do, cwd):
        p.parent.mkdir(parents=True, exist_ok=True)
        name, ep = p.name, sid.split('-')[-1]
        J = lambda d: p.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
        if name in do.get('files', {}):
            v = do['files'][name]
            return p.write_text(v, encoding='utf-8') if isinstance(v, str) else J(v)
        have = [f'ep{n:02d}' for n in range(1, self.eps + 1)]
        live = [e['id'] for e in common.load_run(run).get('episodes') or []]
        if name == 'plan.json':
            J({**dict(title='植被指数', title_en='Vegetation Indices', audience='Students', prerequisites=['can use a computer'], story='一位农场主遇到问题', cast=CAST, episodes=[dict(id=e, title=f'第{e}集', title_en='Part', minutes=2, objectives=goals(e), outline=['a'], link='') for e in have], non_goals=[], decisions=[]), **self.plan})
        elif name == 'theme.py':
            p.write_text("from manim import *\nBACKGROUND = '#102030'\n" + '# 配色\n' * 60, encoding='utf-8')
        elif rel.endswith('scenes/sample.py') or '/scenes/' in rel:
            p.write_text(SCENE + do.get('scene', ''), encoding='utf-8')
        elif name == 'look.json':
            J({**LOOK, **do.get('look', {})})
        elif '/shots/' in rel:
            J(board(common.read_json(cwd / f'09_Documents/{run}/episodes/{name}'), **do.get('board', {})))
        elif name == 'sample.json':
            J(script('sample', 4))
        elif '/episodes/' in rel:
            J(do.get('script') or script(ep))
        elif name.endswith('.questions.json'):
            J(dict(questions=[dict(id=f'Q{n}', objective=goals(ep)[n % 2]['id'], type='short', question='Why?') for n in (1, 2, 3)]))
        elif name.endswith('.answers.json'):
            J(dict(answers=[dict(id=f'Q{n}', answer='因为', why='理由', shot='s02') for n in (1, 2, 3)]))
        elif '/learner/' in rel:
            J(dict(answers=[{'id': f'Q{n}', 'answer': '因为', 'from': '00:10'} for n in (1, 2, 3)], confusing=[dict(time='00:20', detail='太快')], summary='讲了指数'))
        elif name.endswith('.grades.json'):
            J(do.get('grades') or [dict(id=f'Q{n}', correct=True, note='') for n in (1, 2, 3)])
        elif name == 'sources.json':
            J([dict(id='S1', title='教材', url='https://example.org', kind='教材', license='', used='ep01')])
        elif name == 'shorts.json':
            J([{'episode': e, 'from': 's02', 'to': 's04', 'title': 'One number for plants'} for e in live])
        elif rel.endswith('publish/posts.json'):
            J(dict(items=[dict(key=e, youtube=dict(title='Vegetation index ' + e, description='Learn it. AI-generated people and voices.', tags=['NDVI']), shorts=dict(title='One number', text='Full episode on this channel. AI-generated people and voices'), **{k: {f: 'AI-generated people and voices'} for k, f in (('x', 'text'), ('facebook', 'text'), ('instagram', 'caption'), ('tiktok', 'caption'))}) for e in live]))
        elif name == 'manifest.json':
            J({**dict(slug='vegetation-indices', title='植被指数', title_en='Vegetation Indices', title_zh='植被指数', summary_en='Learn the index.', summary_zh='学会植被指数。', category_en='Vegetation', category_zh='植被'), **do.get('man', {})})
        elif name == 'index.html':
            zh = '/zh/' in rel
            p.write_text(f'<html><p>AI 制作</p><a href="{"../../../courses/vegetation-indices/" if zh else ""}handout.pdf">讲义</a>\n<!-- VIDEOS -->\n{"<p>内容</p>" * 260}{do.get("site", "")}</html>', encoding='utf-8')
        elif k == 'md':
            n = int(m.group(1)) if (m := re.search(r'至少 (\d+)', extra)) else 50
            p.write_text('# 植被指数 AI\n\n' + '说明。' * (n // 3 + 20) + (do.get('md', '') if name != 'readme.md' else ''), encoding='utf-8')
        else:
            fake_file(p, k, 1)


class Studio:
    """Stands in for voice, renderer and browser. fail[episode] = list of problems, one per rendering."""
    def __init__(self):
        self.fail, self.voiced, self.filmed, self.speed, self.shorts, self.broken, self.drawn, self.busy, self.cards = {}, [], [], 1.0, [], None, [], 0, 0

    def environment(self, cfg, work):
        return [dict(id='voice', name='配音', ok=True, required=True, detail='有')]

    def crew(self, work, stop, note):
        outer = self

        class Crew:  # one at a time, like the real card
            def __enter__(self):
                outer.busy += 1
                outer.cards = max(outer.cards, outer.busy)
                return self

            def __exit__(self, *_):
                outer.busy -= 1
        return Crew()

    def cast(self, root, run, look, crew, note):
        w = media.places(root, run)
        for d, names in (('cast', look['people']), ('sets', look['sets'])):
            for n in names:
                w[d].mkdir(parents=True, exist_ok=True)
                (w[d] / f'{n}.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'0' * 64)
        return []

    def keys(self, root, run, ep, cfg, crew, stop, note):
        p = media.paths(root, run, ep)
        p['keys'].mkdir(parents=True, exist_ok=True)
        for x in common.read_json(p['board'])['shots']:
            f, mark = p['keys'] / f'{x["id"]}.png', media.fingerprint([x['frame'], x.get('take', 1)])
            if not f.is_file() or mark.encode() not in f.read_bytes():
                self.drawn.append((ep, x['id']))
                f.write_bytes(b'\x89PNG\r\n\x1a\n' + mark.encode())
        return []

    def voice(self, root, run, ep, voices, rate, fps=25, stop=None, note=None):
        p = media.paths(root, run, ep)
        data = common.read_json(p['script'])
        mark = media.fingerprint([[x['say'] for x in media.shots_of(data)], data.get('lexicon') or {}, [voices[x['who']]['id'] for x in media.shots_of(data)], rate, self.speed])
        old = common.read_json(p['timing']) or {}
        if old.get('mark') == mark:
            return old
        self.voiced.append((ep, voices['maya']['id'], rate))
        t = media.guessed(data)
        at = 0
        for s in t['shots']:
            src = next(x for x in media.shots_of(data) if x['id'] == s['id'])
            s.update(start=round(at, 3), seconds=round(s['seconds'] * self.speed, 3), kind=src['kind'], who=src['who'])
            at += s['seconds']
        heads, n = [], 0
        for c in data['chapters']:
            heads.append(dict(title=c['title'], start=t['shots'][n]['start']))
            n += len(c['shots'])
        t.update(mark=mark, seconds=round(at, 2), chapters=heads, rate=rate)
        for k, d in (('voice', b'RIFF\x24\x00\x00\x00WAVEfmt ' + os.urandom(16)), ('srt', media.srt(t).encode())):
            p[k].parent.mkdir(parents=True, exist_ok=True)
            p[k].write_bytes(d)
        common.write_json(p['timing'], t)
        return t

    def samples(self, root, run, cfg, stop, note):
        names = ['bella', 'heart']
        for n in names:
            f = root / f'06_Audio/{run}/voices/{n}.wav'
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b'RIFF\x24\x00\x00\x00WAVEfmt ' + b'0' * 32)
        return names

    def film(self, root, run, ep, cfg, crew, stop, note):
        if self.broken:
            raise media.Failed(self.broken)
        p = media.paths(root, run, ep)
        t = common.read_json(p['timing'])
        mark = media.fingerprint(p['code'] / 'scenes' / f'{ep}.py', p['board'], t['mark'])
        old = common.read_json(p['report']) or {}
        if old.get('mark') == mark:
            return [], old
        self.filmed.append(ep)
        time.sleep(0.02)
        if self.fail.get(ep):
            return [self.fail[ep].pop(0)], {}
        p['film'].parent.mkdir(parents=True, exist_ok=True)
        p['film'].write_bytes(MP4 + os.urandom(16))
        p['frames'].mkdir(parents=True, exist_ok=True)
        for n in ('s01-1.jpg', 'sheet-01.jpg'):
            (p['frames'] / n).write_bytes(b'\xff\xd8\xff' + os.urandom(8))
        r = dict(mark=mark, film=common.sha(p['film']), seconds=t['seconds'], loudness=-16.0, bytes=28, shots=len(t['shots']), width=1920, height=1080, chapters=t['chapters'])
        common.write_json(p['report'], r)
        return [], r

    def short(self, root, run, spec, cfg, stop, note):
        self.shorts.append(spec['episode'])
        f = root / f'07_Videos/{run}/shorts/{spec["episode"]}.mp4'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(MP4 + b's' + os.urandom(8))

    def pdf(self, root, run, title, stop, note):
        f = root / f'09_Documents/{run}/course/handout.pdf'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b'%PDF-1.4\n' + b'0' * 2048)
        return f


class Tube:
    """YouTube as far as this program uses it. refuse: reason of the next refusals; cut: connections that break in the middle."""
    def __init__(self):
        self.refuse, self.cut, self.videos, self.got, self.meta = 'quotaExceeded', 0, {}, b'', None

    def __call__(self, method, url, headers, data):
        ok = lambda o, code=200, **h: (code, h, json.dumps(o).encode())
        if url.startswith('https://oauth2.googleapis.com/token'):
            assert b'refresh_token=r' in data
            return ok(dict(access_token='a'))
        if '/channels?' in url:
            return ok(dict(items=[dict(id='UC1', snippet=dict(title='OzAtlas'))]))
        if 'uploadType=resumable' in url:
            if self.refuse:
                return ok(dict(error=dict(code=403, message='x', errors=[dict(reason=self.refuse)])), 403)
            self.meta, self.got, self.total = json.loads(data), b'', int(headers['X-Upload-Content-Length'])
            return 200, dict(location='https://www.googleapis.com/upload/youtube/v3/videos?upload_id=1'), b''
        if 'upload_id=1' in url:
            if headers['Content-Range'].startswith('bytes */'):
                return 308, (dict(range=f'bytes=0-{len(self.got) - 1}') if self.got else {}), b''
            if self.cut:
                self.cut -= 1
                self.got = data[:5]
                raise ConnectionError('cut')
            assert int(re.match(r'bytes (\d+)-', headers['Content-Range']).group(1)) == len(self.got)
            self.got += data
            if len(self.got) < self.total:
                return 308, dict(range=f'bytes=0-{len(self.got) - 1}'), b''
            v = f'v{len(self.videos) + 1}'
            self.videos[v] = self.meta
            return ok(dict(id=v))
        if '/videos?' in url:
            return ok(dict(items=[dict(id=k, status=dict(v['status'], uploadStatus='processed'), statistics=dict(viewCount='7')) for k, v in self.videos.items()]))
        raise AssertionError(url)


class CourseTest(unittest.TestCase):
    def setUp(self):
        common.save_settings(dict(role_provider={}, role_cross={}, claude=True, codex=True, switch=True, role_notes={}, research_repo='phil/research'))
        for r in FLOW.all():
            common.run_path(r['id']).unlink()
        t = self.studio = Studio()
        for k, f in dict(environment_check=t.environment, make_voice=t.voice, voice_samples=t.samples, make_film=t.film, make_short=t.short, make_pdf=t.pdf, make_cast=t.cast, make_keys=t.keys, crew=t.crew).items():
            setattr(course.Engine, k, staticmethod(f))

    def new(self, agent=None, h1=True, **extra):
        a = agent or Agent()
        rid = FLOW.new_run('做一套植被指数课程')['id']
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H1', common.load_run(rid).get('error'))
        if h1:
            FLOW.approve(rid, 'H1', **extra)
        return rid, a

    def full(self, agent=None, **extra):
        rid, a = self.new(agent, **extra)
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2', common.load_run(rid).get('error'))
        return rid, a

    def steps(self, rid):
        return {k: v['status'] for k, v in common.load_run(rid)['steps'].items()}

    def made(self, a, job='make'):
        return [c[0] for c in a.calls if c[2] == job]

    def test_whole_course_in_parallel(self):
        rid, a = self.new(Agent(wait=0.3), h1=False)
        s = common.load_run(rid)
        self.assertEqual((s['title'], [e['id'] for e in s['episodes']]), ('植被指数', ['ep01', 'ep02']))
        self.assertEqual(self.made(a), ['plan', 'look'])
        FLOW.approve(rid, 'H1', voices=dict(maya='bella'), rate='slow')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2', common.load_run(rid).get('error'))
        self.assertEqual(len(a.calls), 4 + 6 * 2)  # as promised in the design
        self.assertTrue({frozenset((f'script-ep01', 'script-ep02')), frozenset(('visual-ep01', 'visual-ep02'))} <= a.pairs)
        self.assertLessEqual(a.peak, 3)
        self.assertEqual({v[1:] for v in self.studio.voiced if v[0] != 'sample'}, {('bella', 'slow')})
        self.assertEqual((self.studio.cards, common.load_run(rid)['voices']), (1, dict(maya='bella', ben='michael')))
        by = {c[0]: c[1] for c in a.calls}
        self.assertEqual((by['proof-ep01'], by['keycheck-ep01'], by['check-ep02'], by['script-ep01']), ('codex', 'codex', 'codex', 'claude'))
        self.assertIn('craft/shot-craft.md', a.prompts['visual-ep01', 'make'][0])
        self.assertIn('maya：Maya，38 岁', a.prompts['script-ep01', 'make'][0])
        root = common.ROOT / common.load_run(rid)['project']
        man = common.read_json(root / f'08_Results/{rid}/candidate/manifest.json')
        have = {f['path'].split(rid + '/')[-1] for f in man['files']}
        self.assertTrue({'episodes/ep01.mp4', 'shorts/ep02.mp4', 'course/handout.pdf', 'subtitles/ep01.srt', 'publish/site/handout.pdf', 'launch/posts.json', 'course/github/README.md', 'course/github/subtitles/ep02.srt', 'course/github/code/scenes/ep01.py', 'cast/maya.png', 'keys/ep02/s01.png'} <= have, have)
        posts = common.read_json(root / f'09_Documents/{rid}/launch/posts.json')['items']
        self.assertIn('\n\n0:00 Problem\n', posts[0]['youtube']['description'])
        s = common.load_run(rid)
        FLOW.approve(rid, 'H2')
        self.assertEqual(common.load_run(rid)['status'], 'ACCEPTED')
        self.assertTrue((common.product_dir(s) / f'10_Quality_Control/{rid}/summary.md').is_file())
        self.assertTrue((common.product_dir(s) / f'07_Videos/{rid}/episodes/ep02.mp4').is_file())

    def test_only_the_first_episodes(self):
        rid, a = self.full(Agent(eps=3), count=1)
        self.assertEqual(len(a.calls), 4 + 6)
        self.assertNotIn('script-ep02', common.load_run(rid)['steps'])
        self.assertIn('只做前 1 集', a.prompts['script-ep01', 'make'][0])
        for bad in (0, 4):
            r2, _ = self.new(Agent(eps=3), h1=False)
            with self.assertRaises(ValueError):
                FLOW.approve(r2, 'H1', count=bad or -1)

    def test_h1_refuses_a_wrong_voice(self):
        rid, a = self.new(h1=False)
        for v in ('fable', 'heart', 'nobody'):  # missing, already Maya's, unknown
            with self.assertRaises(ValueError):
                FLOW.approve(rid, 'H1', voices=dict(ben=v))
        with self.assertRaises(ValueError):
            FLOW.approve(rid, 'H1', rate='turbo')
        self.assertEqual(self.steps(rid)['H1'], 'waiting')

    def test_bad_plans(self):
        cfg, a = course.config(), Agent()
        good = dict(cast=CAST, episodes=[dict(id='ep01', title='a', title_en='a', minutes=5, objectives=goals('ep01'))], decisions=[])
        self.assertEqual(course.plan_problems(good, cfg), [])
        for change, word in ((dict(cast=[]), 'cast'), (dict(cast=[dict(CAST[0], age=16)]), '21 岁'), (dict(cast=[dict(CAST[1], voice='fable')]), 'voice'), (dict(cast=[dict(CAST[1], voice='heart')]), '性别'), (dict(cast=[CAST[0], dict(CAST[0], id='eve')]), '不能重复'), (dict(episodes=[]), 'episodes'), (dict(episodes=good['episodes'] + [dict(good['episodes'][0], id='ep03')]), 'ep02'),
                             (dict(episodes=good['episodes'] + [dict(good['episodes'][0], id='ep02')]), '不能重复'), (dict(episodes=[dict(good['episodes'][0], minutes=60)]), 'minutes'), (dict(decisions=[dict(id='D1')]), 'decisions')):
            self.assertIn(word, ' '.join(course.plan_problems(dict(good, **change), cfg)))

    def test_plan_changed_before_h1_changes_the_steps(self):
        rid, a = self.new(h1=False)
        a.eps = 3
        FLOW.reject(rid, 'H1', '多做一集', 'plan')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H1')
        self.assertIn('check-ep03', common.load_run(rid)['steps'])

    def test_bad_board_goes_back_to_the_director_only(self):
        self.studio.fail['ep01'] = ['s03（00:20 开始）2.0 秒：文字「甲」和「乙」重叠']
        a = Agent()
        a.say['visual-ep01', 'make'] = [{}, dict(scene='# 改过')]
        rid, a = self.full(a)
        made = self.made(a)
        self.assertEqual((made.count('visual-ep01'), made.count('visual-ep02'), made.count('script-ep01')), (2, 1, 1))
        again = a.prompts['visual-ep01', 'make'][1]
        self.assertIn('「甲」和「乙」重叠', again)
        self.assertIn('在原文件上改', again)
        self.assertEqual([c[1] for c in a.calls if c[0] == 'visual-ep01'], ['claude', 'codex'])

    def test_picture_that_never_works_is_diagnosed(self):
        self.studio.fail['ep01'] = ['重叠'] * 9
        a = Agent(eps=1)
        a.say['film-ep01', 'diagnosis'] = [dict(report=dict(restart_step='visual-ep01')), dict(report=dict(needs_phil=True, phil_question='换个画法？'))]
        rid, a = self.new(a)
        self.assertEqual(FLOW.run(rid, a), 'BLOCKED')
        self.assertLessEqual(self.made(a).count('visual-ep01'), 9)
        self.assertIn('film-ep01', self.made(a, 'diagnosis'))

    def test_program_trouble_waits_for_phil_and_other_episodes_go_on(self):
        rid, a = self.new()
        self.studio.broken = '磁盘已满'
        self.assertEqual(FLOW.run(rid, a), 'BLOCKED')
        self.assertIn('磁盘已满', common.load_run(rid)['error'])
        self.studio.broken = None
        for ep in ('ep01', 'ep02'):
            if self.steps(rid)[f'film-{ep}'] == 'blocked':
                FLOW.retry(rid, f'film-{ep}')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        self.assertEqual(self.made(a).count('visual-ep01'), 1)

    def test_length_that_differs_goes_back_to_the_author(self):
        a = Agent(eps=1)
        self.studio.speed = 1.9
        a.say['script-ep01', 'make'] = [{}, dict(script=script('ep01', 8))]
        rid, a = self.new(a)
        FLOW.run(rid, a)
        self.assertEqual(self.made(a)[:6], ['plan', 'look', 'research', 'script-ep01', 'proof-ep01', 'script-ep01'])
        self.assertIn('相差太多', a.prompts['script-ep01', 'make'][1])

    def test_learner_and_reviewer_send_one_episode_back(self):
        a = Agent()
        a.say['check-ep02', 'make'] = [dict(report=dict(verdict='revise', issues=[dict(severity='major', step='visual-ep02', detail='01:10 曲线画反了')]), grades=[dict(id='Q1', correct=False, note='视频没讲清'), dict(id='Q2', correct=True), dict(id='Q3', correct=True)])]
        a.say['visual-ep02', 'make'] = [{}, dict(scene='# 改正曲线')]
        rid, a = self.full(a)
        made = self.made(a)
        self.assertEqual([made.count(x) for x in ('visual-ep02', 'learn-ep02', 'check-ep02', 'script-ep02', 'check-ep01', 'publish')], [2, 2, 2, 1, 1, 1])
        self.assertIn('画反了', a.prompts['visual-ep02', 'make'][1])

    def test_bad_first_picture_is_stopped_before_the_film(self):
        a = Agent(eps=1)
        a.say['keycheck-ep01', 'make'] = [dict(report=dict(verdict='revise', issues=[dict(severity='major', step='visual-ep01', detail='s02 多了一只手，描述不变，take 加 1')]))]
        a.say['visual-ep01', 'make'] = [{}, dict(board=dict(s02=dict(take=2)))]
        rid, a = self.full(a)
        self.assertEqual([x for x in self.studio.drawn if x[0] == 'ep01'].count(('ep01', 's02')), 2)
        self.assertEqual([x for x in self.studio.drawn if x[0] == 'ep01'].count(('ep01', 's01')), 1)
        self.assertEqual(self.studio.filmed.count('ep01'), 1)
        self.assertIn('多了一只手', a.prompts['visual-ep01', 'make'][1])

    def test_real_people_and_minors_are_refused(self):
        self.assertEqual(media.look_problems(LOOK, IDS), [])
        for change, word in ((dict(people=dict(LOOK['people'], ben=dict(look='A man who looks like a famous actor from films.', wear='a plain dark green cotton shirt.'))), '虚构'),
                             (dict(people=dict(LOOK['people'], ben=dict(look='A boy with short brown hair and freckles.', wear='a plain dark green cotton shirt.'))), '成年'), (dict(people=dict(maya=LOOK['people']['maya'])), 'ben'), (dict(sets={}), '1–8'), (dict(style='很好看的电影风格' * 10), '英文')):
            self.assertIn(word, ' '.join(media.look_problems(dict(LOOK, **change), IDS)))
        s = script('ep01')
        self.assertEqual(media.boards_problems(board(s), 'ep01', s), [])
        for change, word in ((dict(s01=dict(size='selfie')), 'size'), (dict(s02=dict(frame='kurz')), 'frame'), (dict(s02=dict(motion='The naked man walks slowly to the left.')), 'motion')):
            self.assertIn(word, ' '.join(media.boards_problems(board(s, **change), 'ep01', s)))
        self.assertIn('按顺序', ' '.join(media.boards_problems(dict(board(s), shots=[]), 'ep01', s)))

    def test_the_learner_is_told_nothing_he_should_not_know(self):
        rid, a = self.full(Agent(eps=1))
        p = a.prompts['learn-ep01', 'make'][0]
        self.assertNotIn('能解释', p)  # objectives
        self.assertNotIn('answers.json', p.split('## 可用输入')[1])
        self.assertIn('can use a computer', p)
        self.assertNotIn('learn-ep01', [c['id'] for c in FLOW.redo_choices(common.load_run(rid))])

    def test_other_voice_and_reading_need_no_model(self):
        rid, a = self.full()
        before, voices = len(a.calls), len(self.studio.voiced)
        self.assertEqual(FLOW.sound(rid, words={'lesson': 'less on'}, ep='ep01'), 1)
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        self.assertEqual([v[0] for v in self.studio.voiced[voices:]], ['ep01'])
        self.assertEqual(len(a.calls), before, a.calls[before:])
        self.assertEqual(FLOW.sound(rid, voices=dict(maya='bella'), rate='fast'), 2)
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        self.assertEqual({v for v in self.studio.voiced[-2:]}, {('ep01', 'bella', 'fast'), ('ep02', 'bella', 'fast')})
        self.assertEqual(len(a.calls), before, a.calls[before:])
        s = common.load_run(rid)
        self.assertEqual(course.script_of(s, 'ep01')['lexicon'], {'lesson': 'less on'})
        for bad in (dict(words={'nowhere': 'x'}), dict(voices=dict(maya='bella'), rate='fast'), dict(voices=dict(maya='fable'))):
            with self.assertRaises(ValueError):
                FLOW.sound(rid, **bad)
        FLOW.approve(rid, 'H2')  # the candidate list belongs to the new sound
        with self.assertRaises(ValueError):
            FLOW.sound(rid, voices=dict(maya='heart'))

    def test_changed_script_names_the_changed_shots(self):
        rid, a = self.full(Agent(eps=1))
        new = script('ep01')
        new['chapters'][1]['shots'][0]['say'][0] = 'This is another sentence with about the same length, and its meaning is a little clearer now.'
        a.say['script-ep01', 'make'] = [dict(script=new)]
        a.say['visual-ep01', 'make'] = [dict(scene='# 新')]
        FLOW.reject(rid, 'H2', '第一集第三个镜头讲得不清楚', 'script-ep01')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        p = a.prompts['visual-ep01', 'make'][-1]
        self.assertIn('有变化的镜头：s03；', p)

    def test_weak_exercises_are_refused(self):
        a = Agent(eps=1)
        q = lambda **k: dict(id='Q1', objective='O1', type='short', question='?', **k)
        a.say['script-ep01', 'make'] = [{'files': {'ep01.questions.json': dict(questions=[q(), q(), q(answer='x')])}}]
        rid, a = self.full(a)
        p = a.prompts['script-ep01', 'make'][1]
        for word in ('不重复的 id', 'O2 没有练习', '不能有答案'):
            self.assertIn(word, p)

    def test_evidence_is_never_assumed(self):
        rid, a = self.full(Agent(eps=1))
        s = common.load_run(rid)
        self.assertEqual(course.evidence(s)['count'], {'pass': 2, 'fail': 0, 'unverified': 0})
        f = common.ROOT / s['project'] / f'10_Quality_Control/{rid}/check/ep01.grades.json'
        f.write_text(json.dumps([dict(id='Q1', correct=False)]), encoding='utf-8')
        self.assertEqual(course.evidence(s)['count'], {'pass': 0, 'fail': 1, 'unverified': 1})
        self.assertIn('不代表真实学生', course.summary_text(s, course.evidence(s)))

    def test_private_content_never_gets_through(self):
        a = Agent(eps=1)
        a.say['publish', 'make'] = [dict(site='<p>C:\\Users\\Someone\\x</p>'), dict(site='<a href="missing.png">x</a>'), dict(md='\n见 10_Quality_Control/x\n')]
        rid, a = self.full(a)
        text = '\n'.join(a.prompts['publish', 'make'])
        self.assertEqual(self.made(a).count('publish'), 4)
        for word in ('index.html 含有不能公开的内容', '链接的文件不存在', '讲义或文案 含有不能公开的内容'):
            self.assertIn(word, text)

    def test_the_name_of_the_channel(self):
        self.assertEqual(common.registry()['publishing']['course']['youtube_channel'], 'PL&RS')
        for bad in ('Watch it on the YouTube channel OzAtlas.', 'YouTube channel **OzAtlas**', 'the OzAtlas YouTube channel', '视频在 YouTube 频道 OzAtlas', 'OzAtlas 的 YouTube 频道'):
            self.assertTrue(course.WRONG_CHANNEL.search(bad), bad)
        for good in ('Watch it on the YouTube channel PL&RS. Handout on OzAtlas.', 'https://ozatlas.github.io/courses/x/ on YouTube', 'OzAtlas courses · YouTube channel PL&amp;RS'):
            self.assertIsNone(course.WRONG_CHANNEL.search(good), good)
        a = Agent(eps=1)
        a.say['publish', 'make'] = [dict(md='Watch on the YouTube channel OzAtlas.', site='<p>视频在 YouTube 频道 OzAtlas</p>')]
        rid, a = self.full(a)
        self.assertEqual(self.made(a).count('publish'), 2)
        self.assertIn('频道名是 PL&RS', a.prompts['publish', 'make'][1])
        self.assertIn('频道 PL&RS', a.prompts['publish', 'make'][0])

    def test_posts(self):
        a = Agent(eps=1)
        bad = dict(items=[dict(key='ep01', youtube=dict(title='x' * 120, description='nothing said'), x=dict(text='AI ' + 'long ' * 90), facebook={}, instagram=dict(caption='AI'), tiktok=dict(caption='AI'))])
        a.say['publish', 'make'] = [dict(files={'posts.json': bad})]
        rid, a = self.full(a)
        p = a.prompts['publish', 'make'][1]
        for word in ('没有注明由 AI 制作', 'x.text 要有', 'facebook.text 要有', '标题需 1–100'):
            self.assertIn(word, p)

    def social(self, **q):
        return dict(dict(channels=['youtube', 'x', 'website'], profile='prof', accounts={}), **q)

    def test_publishing_rehearsal(self):
        rid, a = self.full()
        v = publisher.preview(common.load_run(rid))
        self.assertEqual({k: x['problem'] for k, x in v.items()}, dict.fromkeys(v))
        self.assertEqual((v['youtube']['posts'][1]['file'].split('/')[-2:], v['x']['posts'][0]['file'].split('/')[-2:]), (['episodes', 'ep02.mp4'], ['shorts', 'ep01.mp4']))
        self.assertEqual((v['github']['repo'], v['github']['prefix'], {'README.md', 'handout.pdf', 'exercises/ep01.questions.json'} <= {f['dest'] for f in v['github']['files']}), ('lofophil/course', 'courses/vegetation-indices/', True))
        self.assertIn('handout.pdf', [f['dest'] for f in v['website']['files']])
        self.assertEqual((v['website']['card']['category_en'], v['website']['card']['category_zh']), ('Vegetation', '植被'))
        FLOW.approve(rid, 'H2', publish=self.social())
        plan = common.load_run(rid)['publish']
        both = [p['when'] for p in publisher.selection(common.load_run(rid) | dict(publish=None), self.social(together=True))['channels']['x']['posts']]
        self.assertEqual(both, [plan['channels']['x']['posts'][0]['when']] * 2)
        for c in ('youtube', 'x'):
            t = [datetime.fromisoformat(p['when'].replace('Z', '+00:00')).astimezone().replace(tzinfo=None) for p in plan['channels'][c]['posts']]
            self.assertEqual([(x.hour, x.minute) for x in t], [(9, 0)] * 2)
            self.assertEqual((t[1].date() - t[0].date()).days, 1)
            self.assertTrue(timedelta(minutes=19) < t[0] - datetime.now() < timedelta(hours=25.5))
        with common.edit_run(rid) as s:  # the first episode missed its morning
            for c in ('youtube', 'x'):
                s['publish']['channels'][c]['posts'][0]['when'] = '2020-01-01T00:00:00Z'
        course_ui.handle(dict(cmd='publishAgain', id=rid))
        later = common.load_run(rid)['publish']['channels']
        self.assertEqual([p['when'] for p in later['x']['posts']], [p['when'] for p in plan['channels']['x']['posts']])
        self.assertEqual(({c['state'] for c in plan['channels'].values()}, list(plan['channels'])), ({'PENDING'}, ['youtube', 'website', 'x']))
        self.assertEqual(set(course.publish(rid).values()), {'DRYRUN'})

    def test_nothing_is_published_without_a_tick(self):
        rid, a = self.full(Agent(eps=1))
        FLOW.approve(rid, 'H2')
        self.assertIsNone(common.load_run(rid).get('publish'))
        with self.assertRaises(ValueError):
            course.publish(rid)

    def test_real_publishing_calls_and_revision(self):
        import test_publisher
        remote = test_publisher.Remote()
        old, publisher.TRANSPORT = publisher.TRANSPORT, remote
        bound, publisher.keys.secret = publisher.keys.secret, lambda k: 'test-' + k
        os.environ.pop('AIWF_PUBLISH_DRYRUN')
        try:
            rid, a = self.full(Agent(eps=1))
            tube = Tube()
            sent, youtube.SEND, youtube.WAIT = (youtube.SEND, youtube.WAIT), tube, lambda n: None
            account, publisher.keys.secret = publisher.keys.secret, lambda k: json.dumps(dict(id='c', secret='s', refresh='r', channel=dict(id='UC1', title='OzAtlas'))) if k == 'youtube' else 'test-' + k
            FLOW.approve(rid, 'H2', publish=self.social(channels=['youtube', 'website', 'github', 'tiktok'], tiktok_privacy='SELF_ONLY'))
            self.assertEqual(course.publish(rid), dict(youtube='FAILED', github='ONLINE', website='FAILED', tiktok='SCHEDULED'))  # the quota of the day is used up
            self.assertIn('配额', common.load_run(rid)['publish']['channels']['youtube']['error'])
            self.assertIn('视频尚未发布成功', common.load_run(rid)['publish']['channels']['website']['error'])
            tube.refuse, tube.cut = None, 1
            self.assertEqual(course.publish(rid), dict(youtube='SCHEDULED', github='ONLINE', website='SUBMITTED', tiktok='SCHEDULED'), common.load_run(rid)['publish'])
            self.assertEqual((len(tube.videos), tube.videos['v1']['status']['privacyStatus'], tube.videos['v1']['status']['containsSyntheticMedia']), (1, 'private', True))
            self.assertEqual(tube.got, (common.product_dir(common.load_run(rid)) / f'07_Videos/{rid}/episodes/ep01.mp4').read_bytes())  # complete although the connection broke
            pages = remote.files['ozatlas/ozatlas.github.io']
            for page in ('courses/vegetation-indices/index.html', 'zh/courses/vegetation-indices/index.html'):
                self.assertIn(b'https://www.youtube.com/watch?v=v1', pages[page])
                self.assertNotIn(b'VIDEOS', pages[page])
            self.assertIn('courses/vegetation-indices/subtitles/ep01.srt', remote.files['lofophil/course'])
            self.assertEqual([(p['platforms'], p['scheduledAt'][-1]) for p in remote.posts.values()], [(['tiktok'], 'Z')])
            publisher.sync_metrics('course')
            self.assertEqual(common.load_run(rid)['publish']['channels']['youtube']['state'], 'SCHEDULED')
            tube.videos['v1']['status']['privacyStatus'] = 'public'
            publisher.sync_metrics('course')
            self.assertEqual((common.load_run(rid)['publish']['channels']['youtube']['state'], common.load_run(rid)['publish']['metrics'][-1]['youtube_views']), ('ONLINE', 7))
            FLOW.revise(rid, '网页写错了一个词', 'publish')
            a.say['publish', 'make'] = [dict(site='<p>更正</p>')]
            self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
            self.assertIn('slug 必须写 vegetation-indices', a.prompts['publish', 'make'][-1])
            self.assertTrue(publisher.preview(common.load_run(rid))['website']['replaces'])
            self.assertIn('已经发布过', publisher.preview(common.load_run(rid))['youtube']['problem'])
            FLOW.approve(rid, 'H2', publish=dict(channels=['website']))
            self.assertEqual(course.publish(rid)['website'], 'SUBMITTED', common.load_run(rid)['publish'])
            self.assertIn(b'watch?v=v1', remote.files['ozatlas/ozatlas.github.io']['courses/vegetation-indices/index.html'])
            front = gitsync.build_course()
            self.assertIn(b'courses/vegetation-indices/', front['README.md'])
            self.assertIn(b'vegetation-indices', gitsync.build_courses()['courses/index.html'])
            self.assertNotIn(b'vegetation-indices', b''.join(gitsync.build_products().values()))
        finally:
            os.environ['AIWF_PUBLISH_DRYRUN'] = '1'
            publisher.TRANSPORT, publisher.keys.secret = old, bound
            youtube.SEND, youtube.WAIT = sent

    def test_publish_now(self):
        import test_publisher
        remote, tube = test_publisher.Remote(), Tube()
        tube.refuse, patched, puts = None, [], []

        def social(method, url, body, data, headers):
            if method == 'PATCH' and '/posts/' in url:
                patched.append((url.rsplit('/', 1)[1], body))
                return 200, json.dumps(dict(id='x', updated=[{}])).encode()
            return remote(method, url, body, data, headers)

        def google(method, url, headers, data):
            if method == 'PUT' and url.endswith('/videos?part=status'):
                b = json.loads(data)
                puts.append(b)
                tube.videos[b['id']]['status'] = b['status']
                return 200, {}, json.dumps(b).encode()
            return tube(method, url, headers, data)
        account = dict(id='c', secret='s', refresh='r', channel=dict(id='UC1', title='OzAtlas'))
        old, sent = (publisher.TRANSPORT, publisher.keys.secret), (youtube.SEND, youtube.WAIT)
        publisher.TRANSPORT, youtube.SEND, youtube.WAIT = social, google, lambda n: None
        publisher.keys.secret = lambda k: json.dumps(account) if k == 'youtube' else 'test-' + k
        os.environ.pop('AIWF_PUBLISH_DRYRUN')
        try:
            rid, a = self.full()
            FLOW.approve(rid, 'H2', publish=self.social())
            course.publish(rid)
            page = 'courses/vegetation-indices/index.html'
            self.assertIn(b'(from ', remote.files['ozatlas/ozatlas.github.io'][page])
            before = common.load_run(rid)['publish']
            with self.assertRaisesRegex(ValueError, '重新绑定'):  # signed in before the permission was asked for
                course_ui.handle(dict(cmd='publishNow', id=rid))
            self.assertEqual((common.load_run(rid)['publish'], patched, puts), (before, [], []))
            account['scopes'] = list(youtube.SCOPES)
            self.assertTrue(course_ui.handle(dict(cmd='publishNow', id=rid))['ok'])
            course.publish_now(rid)
            plan, late = common.load_run(rid)['publish'], publisher.soon(6)
            self.assertEqual([(b['id'], b['status']['privacyStatus'], b['status']['containsSyntheticMedia'], 'publishAt' in b['status']) for b in puts], [('v1', 'public', True, False), ('v2', 'public', True, False)])
            self.assertEqual((len(tube.videos), len(remote.posts), len(patched)), (2, 2, 2))  # nothing was uploaded twice
            self.assertTrue(all(set(b) == {'scheduledAt'} and b['scheduledAt'] < late for _, b in patched))
            self.assertTrue(all(p['now'] and p['when'] < late for c in ('youtube', 'x') for p in plan['channels'][c]['posts']))
            self.assertNotIn(b'(from ', remote.files['ozatlas/ozatlas.github.io'][page])
            self.assertEqual((plan['channels']['website']['state'], plan['channels']['website'].get('error')), ('SUBMITTED', None))
            # YouTube Shorts were forgotten: they go through Socialync, once, also for a course whose texts are older than this channel
            path = common.ROOT / common.load_run(rid)['project'] / f'09_Documents/{rid}/launch/posts.json'
            texts = common.read_json(path)
            for i in texts['items']:
                i.pop('shorts')
                i['tiktok']['caption'] = 'Watch it on the YouTube channel OzAtlas. AI-generated people and voices.'
            common.write_json(path, texts)
            self.assertIn('shorts', course_ui.handle(dict(cmd='run', id=rid))['missed'])
            course_ui.handle(dict(cmd='addChannel', id=rid, channel='shorts'))
            course.publish(rid)
            sent_ = [p for p in remote.posts.values() if p['platforms'] == ['youtube']]
            self.assertEqual([(p['title'], p['caption']) for p in sent_], [('One number for plants', 'Watch it on this channel. AI-generated people and voices.')] * 2)
            self.assertTrue(all(p['scheduledAt'] < publisher.soon(6) for p in sent_))
            self.assertEqual((common.load_run(rid)['publish']['channels']['shorts']['state'], len(tube.videos)), ('SCHEDULED', 2))
            self.assertNotIn('shorts', publisher.missed(common.load_run(rid)))
            with self.assertRaisesRegex(ValueError, '不能补发'):
                publisher.add_channel(rid, 'shorts')
            # the time has come: the page shows what the platforms say
            word = ['pending']
            publisher.TRANSPORT = lambda method, url, *a: (200, json.dumps(dict(kind='scheduled', status=word[0], error=dict(message='账号需要重连'))).encode()) if method == 'GET' and '/posts/' in url else social(method, url, *a) if '//ozatlas' not in url else (200, b'')
            self.assertEqual(publisher.due(common.load_run(rid)), ['youtube', 'website'])  # the short videos have some minutes left
            with common.edit_run(rid) as s:
                for p in s['publish']['channels']['x']['posts']:
                    p['when'] = publisher.soon(-1)
            (course.COURSE_RUNS / f'{rid}.checking').unlink(missing_ok=True)
            asked, spawn = [], FLOW.spawn
            FLOW.spawn = lambda *x: asked.append(x)
            try:
                for _ in range(3):  # the page asks every few seconds, the platforms are asked once a minute
                    course_ui.handle(dict(cmd='run', id=rid))
            finally:
                FLOW.spawn = spawn
            self.assertEqual(asked, [('refresh', rid)])
            import gitsync
            listed, trigger = [], gitsync.trigger
            gitsync.trigger = listed.append
            self.addCleanup(setattr, gitsync, 'trigger', trigger)
            course.refresh(rid)
            self.assertEqual(listed, ['lists'])  # the videos went online: the website shows them now
            course.refresh(rid)
            self.assertEqual(listed, ['lists'])
            for w, state, text in (('pending', 'SCHEDULED', '正在发出'), ('failed', 'SCHEDULED', '没有发出'), ('success', 'ONLINE', '已发布')):
                word[0] = w
                publisher.refresh(rid, every=0)
                c = common.load_run(rid)['publish']['channels']
                self.assertEqual((c['x']['state'], c['x']['posts'][0]['status'], '账号需要重连' in (c['x']['error'] or '')), (state, text, w == 'failed'))
            self.assertEqual((c['youtube']['state'], c['website']['state'], publisher.due(common.load_run(rid))), ('ONLINE', 'ONLINE', []))
            with self.assertRaisesRegex(ValueError, '没有等待发布'):
                course.publish_now(rid)
        finally:
            os.environ['AIWF_PUBLISH_DRYRUN'] = '1'
            publisher.TRANSPORT, publisher.keys.secret = old
            youtube.SEND, youtube.WAIT = sent

    def test_publish_now_when_youtube_refuses_or_nothing_was_sent(self):
        import test_publisher
        remote, tube = test_publisher.Remote(), Tube()
        google = lambda m, url, h, d: (403, {}, json.dumps(dict(error=dict(errors=[dict(reason='forbidden')]))).encode()) if m == 'PUT' and url.endswith('part=status') else tube(m, url, h, d)
        account = dict(id='c', secret='s', refresh='r', scopes=list(youtube.SCOPES), channel=dict(id='UC1', title='OzAtlas'))
        old, sent = (publisher.TRANSPORT, publisher.keys.secret), (youtube.SEND, youtube.WAIT)
        publisher.TRANSPORT, youtube.SEND, youtube.WAIT = remote, google, lambda n: None
        publisher.keys.secret = lambda k: json.dumps(account) if k == 'youtube' else 'test-' + k
        os.environ.pop('AIWF_PUBLISH_DRYRUN')
        try:
            rid, a = self.full(Agent(eps=1))
            FLOW.approve(rid, 'H2', publish=self.social(channels=['youtube', 'x']))
            course.publish(rid)  # the quota is used up: YouTube failed, the short video waits
            tube.refuse = None
            when = common.load_run(rid)['publish']['channels']['x']['posts'][0]['when']
            course.publish(rid)
            course.publish_now(rid)
            c = common.load_run(rid)['publish']['channels']
            self.assertIn('YouTube 拒绝', c['youtube']['error'])
            self.assertEqual((c['x']['posts'][0]['when'], '保留原来的时间' in c['x']['error']), (when, True))
            self.assertFalse(any(m == 'PATCH' and 'socialync' in u for m, u, *_ in remote.log))
            rid, a = self.full(Agent(eps=1))
            FLOW.approve(rid, 'H2', publish=self.social(channels=['youtube', 'x']))
            course.publish_now(rid)  # pressed before anything was uploaded
            self.assertEqual((tube.meta['status']['privacyStatus'], 'publishAt' in tube.meta['status']), ('public', False))
            c = common.load_run(rid)['publish']['channels']
            self.assertEqual((c['youtube']['state'], c['x']['state'], c['x']['posts'][0]['when'] < publisher.soon(6)), ('SCHEDULED', 'SCHEDULED', True))
        finally:
            os.environ['AIWF_PUBLISH_DRYRUN'] = '1'
            publisher.TRANSPORT, publisher.keys.secret = old
            youtube.SEND, youtube.WAIT = sent

    def test_quota_changes_platform_and_continues(self):
        a = Agent(eps=1)
        a.say['script-ep01', 'make'] = [{'raise': cli.Limit('用尽', datetime.now().astimezone() + timedelta(hours=3))}, dict(refill=True)]
        rid, a = self.full(a)
        who = [c[1] for c in a.calls if c[0] == 'script-ep01']
        self.assertEqual(who, ['claude', 'codex'])
        self.assertEqual([c[1] for c in a.calls if c[0] == 'proof-ep01'], ['claude'])  # Codex work is judged by Claude Code

    def test_pause_and_restart(self):
        a = Agent(eps=1, wait=0.1)
        rid, a = self.new(a)
        t = threading.Thread(target=FLOW.run, args=(rid, a))
        t.start()
        time.sleep(0.25)
        FLOW.pause(rid)
        t.join(20)
        self.assertEqual(common.load_run(rid)['status'], 'PAUSED')
        FLOW.resume(rid)
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        self.assertEqual(self.made(a).count('research'), 1)

    def test_window(self):
        rid, a = self.new(h1=False)
        d = course_ui.handle(dict(cmd='run', id=rid))
        self.assertEqual(([v['id'] for v in d['voices']], d['people']['cast'][0]['voice'], len(d['plan']['episodes']), d['can_tune']), ([v['id'] for v in course.config()['voices'] if v['id'] != 'fable'], 'heart', 2, False))
        self.assertTrue(d['sample']['video'].startswith('file:///') and d['voices'][0]['sample'].startswith('file:///') and d['people']['cast'][1]['picture'].startswith('file:///'))
        course_ui.handle(dict(cmd='approve', id=rid, gate='H1', voices=dict(maya='heart', ben='george'), rate='normal', count=1))
        FLOW.run(rid, a)
        d = course_ui.handle(dict(cmd='run', id=rid))
        self.assertEqual((len(d['films']), d['films'][0]['short'].startswith('file:'), d['evidence']['count']['pass'], d['can_tune']), (1, True, 2, True))
        self.assertEqual(set(d['preview']), {'youtube', 'shorts', 'x', 'facebook', 'instagram', 'tiktok', 'website', 'github'})
        json.dumps(d)
        st = course_ui.handle(dict(cmd='state'))
        self.assertEqual((st['runs'][0]['episodes'], len(st['roles'])), (1, 6))
        course_ui.handle(dict(cmd='sound', id=rid, words={'lesson': 'less on'}))
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2')
        course_ui.handle(dict(cmd='rolePick', role='C2', key='role_provider', value='codex'))
        self.assertEqual(common.settings()['role_provider']['C2'], 'codex')
        for bad in (dict(cmd='rolePick', role='R1', key='role_provider', value='codex'), dict(cmd='rolePick', role='C5', key='role_cross', value='off'), dict(cmd='nothing')):
            with self.assertRaises(ValueError):
                course_ui.handle(bad)

    def test_discussion_and_remarks(self):
        rid, a = self.new(h1=False)
        FLOW.discuss(rid, '为什么分两集？')
        self.assertEqual(FLOW.answer(rid, a), 'claude')
        self.assertEqual(common.load_run(rid)['discussion'][-1]['proposal'], '1. 改')
        FLOW.approve(rid, 'H1')
        FLOW.comment(rid, '例子都用澳大利亚的')
        FLOW.run(rid, a)
        self.assertIn('例子都用澳大利亚的', a.prompts['script-ep02', 'make'][0])

    def test_old_engine_and_lists(self):
        rid, a = self.full(Agent(eps=1))
        self.assertNotIn(rid, [r['id'] for r in common.list_runs()])
        self.assertIn(rid, [r['id'] for r in common.list_runs(True)])
        self.assertTrue(all(not r['id'].startswith('E') for r in common.list_runs()))

    def test_config(self):
        self.assertTrue(course.validate())
        cfg = course.config()
        self.assertEqual([r['id'] for r in cfg['roles']], ['C1', 'C2', 'C3', 'C4', 'C5', 'C6'])
        text = json.dumps(cfg, ensure_ascii=False)
        self.assertNotIn('Paperclip', text)
        self.assertNotIn('n8n', text)

    def test_script_rules(self):
        limits = course.config()['limits']
        check = lambda d, ep='ep01', **k: ' '.join(media.episode_problems(d, ep, IDS, limits, **k))
        good = script('ep01')
        self.assertEqual(check(good, minutes=2, sets=['office']), '')

        def bad(word, f, **k):
            d = json.loads(json.dumps(good))
            f(d)
            self.assertIn(word, check(d, **k))
        shot = lambda d, n=1: media.shots_of(d)[n - 1]
        bad('id', lambda d: d.update(id='ep02'))
        bad('连续编号', lambda d: shot(d).update(id='s05'))
        bad('没有台词', lambda d: shot(d).update(say=[{'pause': 2}]))
        bad('停顿', lambda d: shot(d)['say'].append({'pause': 20}))
        bad('太长', lambda d: shot(d, 4)['say'].append('very long ' * 20))
        bad('念不出来', lambda d: shot(d)['say'].append('Please open https://x.org now.'))
        bad('要用英文', lambda d: shot(d)['say'].append('这是中文。'))
        bad('show', lambda d: shot(d).update(show=''))
        bad('lexicon', lambda d: d.update(lexicon=['a']))
        bad('分钟', lambda d: None, minutes=9)
        bad('kind', lambda d: shot(d).update(kind='song'))
        bad('who', lambda d: shot(d).update(who='nobody'))
        bad('set', lambda d: shot(d).update(set='moon'), sets=['office'])
        bad('people', lambda d: shot(d, 3).update(people=['maya', 'ben', 'maya']))
        bad('拆成几个', lambda d: shot(d)['say'].append(SAY))
        bad('不要用教学画面开场', lambda d: shot(d).update(kind='board'))
        bad('最多 45%', lambda d: [x.update(kind='board') for x in media.shots_of(d)[1:]])

    def test_graphs_and_pieces(self):
        self.assertEqual([gen.pieces(x) for x in (1, 3.24, 3.3, 6.12, 6.2)], [[33], [81], [81, 33], [81, 81], [81, 81, 33]])
        for tenths in range(5, 200):
            made = gen.pieces(tenths / 10)
            pictures = made[0] + sum(x - gen.OVERLAP for x in made[1:])
            need = tenths * gen.FPS / 10
            self.assertTrue(need <= pictures <= max(need + 26, 33), (tenths, made))
            self.assertTrue(all(x % 4 == 1 and 33 <= x <= 81 for x in made))
        for n in (1, 3):
            g = gen.graph_move('p', 'a.png', 'a.wav', [81] * n, 832, 480, 5, 'v')
            self.assertEqual(sum(x['class_type'] == 'WanInfiniteTalkToVideo' for x in g.values()), n)
            for x in g.values():  # every connection leads to a node that exists
                self.assertTrue(all(v[0] in g for v in x['inputs'].values() if isinstance(v, list)))
        self.assertEqual(sorted(k for k in gen.graph_edit('p', ['a', 'b', 'c'], 1280, 720, 1, 'e')['yes']['inputs'] if k.startswith('image')), ['image1', 'image2', 'image3'])
        self.assertEqual(media.seed_of('a', 1), media.seed_of('a', 1))
        self.assertNotEqual(media.seed_of('a', 1), media.seed_of('a', 2))

    def test_youtube_goes_nowhere_else(self):
        for url in ('http://www.googleapis.com/x', 'https://www.googleapis.com.evil.org/x', 'https://a@www.googleapis.com/x'):
            with self.assertRaises(ValueError):
                youtube.send('GET', url)
        with self.assertRaises(RuntimeError):  # a test folder never reaches the real account
            youtube.send('GET', youtube.API + 'channels')

    def test_sign_in_checks_the_answer(self):
        import urllib.request
        from urllib.parse import urlsplit, parse_qs
        old, seen = youtube.SEND, {}

        def google(method, url, headers, data):
            if 'token' in url:
                seen.update(parse_qs(data.decode()))
                return 200, {}, json.dumps(dict(access_token='a', refresh_token='r', scope=' '.join(youtube.SCOPES))).encode()
            return 200, {}, json.dumps(dict(items=[dict(id='UC1', snippet=dict(title='OzAtlas'))])).encode()

        def browser(url):
            q = parse_qs(urlsplit(url).query)
            seen['asked'] = q

            def go():
                for state in ('wrong', q['state'][0]):
                    try:
                        urllib.request.urlopen(f'{q["redirect_uri"][0]}/?state={state}&code={"bad" if state == "wrong" else "good"}', timeout=5).read()
                    except OSError:
                        pass
            threading.Thread(target=go).start()
        youtube.SEND = google
        try:
            a = youtube.sign_in('1-a.apps.googleusercontent.com', 's', browser, 10)
        finally:
            youtube.SEND = old
        self.assertEqual((a['refresh'], a['channel']['title'], seen['code'], seen['asked']['code_challenge_method']), ('r', 'OzAtlas', ['good'], ['S256']))
        self.assertTrue(len(json.dumps(a)) < 1200)

    def stuck(self, a, sid, **answer):
        """The work step is sent back by Phil, changes nothing twice and waits for him."""
        a.say[sid, 'diagnosis'] = [dict(report=dict(needs_phil=True, phil_question='没有变化，怎样继续？'))]
        a.say[sid, 'answer'] = [dict(report=answer)]

    def test_phil_accepts_a_step_as_it_is(self):
        rid, a = self.full(Agent(eps=1))
        self.stuck(a, 'visual-ep01', accept_as_is=True)
        FLOW.reject(rid, 'H2', '只改时间表，画面保持不变', 'visual-ep01')
        self.assertEqual(FLOW.run(rid, a), 'BLOCKED')
        n = self.made(a).count('visual-ep01')
        FLOW.decide(rid, 'visual-ep01', '按现状接受，直接合成')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2', common.load_run(rid).get('error'))
        self.assertEqual(self.made(a).count('visual-ep01'), n)  # not made again
        s = common.load_run(rid)
        self.assertNotIn('visual-ep01', s['feedback'])
        self.assertTrue(any(i['step'] == 'visual-ep01' and '完全相同' in i['detail'] for i in s['open_issues']))
        self.assertIn('accept_as_is', a.prompts['visual-ep01', 'answer'][0])
        self.assertNotIn('accept_as_is', a.prompts['visual-ep01', 'diagnosis'][0])

    def test_nothing_to_change_needs_a_reason(self):
        rid, a = self.full(Agent(eps=1))
        n = self.made(a).count('visual-ep01')
        a.say['visual-ep01', 'make'] = [{}, dict(report=dict(no_change='只需要改配音步骤的时间表'))]
        FLOW.reject(rid, 'H2', '改时间表，画面不动', 'visual-ep01')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2', common.load_run(rid).get('error'))
        self.assertEqual(self.made(a).count('visual-ep01'), n + 2)  # the first one gave no reason and was refused
        self.assertIn('no_change', a.prompts['visual-ep01', 'make'][-1])
        self.assertTrue(any('没有改动：只需要改配音' in i['detail'] for i in common.load_run(rid)['open_issues']))

    def test_answer_can_run_a_program_step_again(self):
        a = Agent(eps=1)
        rid, a = self.new(a)
        self.studio.broken = '时间表是旧的'
        self.assertEqual(FLOW.run(rid, a), 'BLOCKED')
        sid = next(k for k, v in self.steps(rid).items() if v == 'blocked')
        self.studio.broken, made = None, self.made(a)
        a.say[sid, 'answer'] = [dict(report=dict(restart_step='voice-ep01'))]
        FLOW.decide(rid, sid, '重新执行配音和合成')
        self.assertEqual(FLOW.run(rid, a), 'WAITING_H2', common.load_run(rid).get('error'))
        self.assertIn('voice-ep01', a.prompts[sid, 'answer'][0])
        self.assertEqual(self.made(a).count('visual-ep01'), max(made.count('visual-ep01'), 1))

    def test_kind_of_a_shot_changes_without_new_voices(self):
        import numpy as np
        root, spoke = common.ROOT / 'voice_test', []
        p, voices = media.paths(root, 'E-1', 'ep01'), {c: dict(id=c) for c in IDS}
        def speak(items, rate, work, stop):
            spoke.append(len(items))
            for _, path, _ in items:
                media.save_wav(path, np.full(media.RATE // 2, 0.3, 'float32'))
        real, media.speak = media.speak, speak
        try:
            data = script('ep01')
            p['script'].parent.mkdir(parents=True, exist_ok=True)
            common.write_json(p['script'], data)
            first = media.make_voice(root, 'E-1', 'ep01', voices, 'normal')
            sound = p['voice'].read_bytes()
            shot = media.shots_of(data)[2]
            self.assertEqual((shot['id'], shot['kind'], first['shots'][2]['kind']), ('s03', 'scene', 'scene'))
            shot['kind'] = 'board'
            common.write_json(p['script'], data)
            media.make_voice(root, 'E-1', 'ep01', voices, 'normal')
        finally:
            media.speak = real
        new = common.read_json(p['timing'])
        self.assertEqual([x['kind'] for x in new['shots']], [x['kind'] for x in media.shots_of(data)])
        self.assertEqual((len(spoke), p['voice'].read_bytes() == sound), (1, True))  # nothing was read aloud again
        self.assertEqual([(x['start'], x['lines']) for x in new['shots']], [(x['start'], x['lines']) for x in first['shots']])

    def test_subtitles_and_reading(self):
        parts = media.cues('健康的叶子吸收红光，却把大部分近红外光反射回去，所以两种光的差别越大，植物通常就越茂密。')
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(media.size_of(x) <= 31 for x in parts), parts)
        self.assertEqual(''.join(parts), '健康的叶子吸收红光，却把大部分近红外光反射回去，所以两种光的差别越大，植物通常就越茂密。')
        en = media.cues('Healthy leaves absorb red light but reflect most of the near infrared light that reaches them during the day.')
        self.assertTrue(len(en) > 1 and all(not re.search(r'\w-?$', x) or x.split()[-1] in 'Healthy leaves absorb red light but reflect most of the near infrared light that reaches them during the day.'.split() for x in en[:-1]), en)
        self.assertEqual(media.spoken('NDVI 和 NDVIre', {'NDVI': 'N D V I', 'NDVIre': '红边指数'}).split(), ['N', 'D', 'V', 'I', '和', '红边指数'])
        times = media.cue_times([1.0, 9.0, '健康的叶子吸收红光，却把大部分近红外光反射回去，所以两种光的差别越大，植物越茂密。'])
        self.assertEqual((times[0][0], round(times[-1][1], 6)), (1.0, 9.0))
        self.assertTrue(all(a[1] == b[0] for a, b in zip(times, times[1:])))


if __name__ == '__main__':
    unittest.main(verbosity=1)
