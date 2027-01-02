"""Tests without network, AI, graphics card or real accounts: python -I -B -X utf8 test_joke.py"""
import os, re, sys, json, copy, shutil, tempfile, threading, time, unittest, base64, random
from unittest import mock
from pathlib import Path
HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix='aijoke-'))
(TMP / 'root/00_Platform/07_System_Configuration').mkdir(parents=True)
shutil.copy(HERE.parents[1] / '00_Platform/07_System_Configuration/agents.json', TMP / 'root/00_Platform/07_System_Configuration/agents.json')
os.environ.update(AIWF_ROOT=str(TMP / 'root'), AIJOKE_HOME=str(TMP / 'home'), AIWF_NOSPAWN='1')
sys.path.insert(0, str(HERE))
import core, scripts, tasks, joke, people, film, joke_ui, publish, publisher, youtube, keys, voices
from datetime import datetime, timedelta, timezone
import numpy as np
from PIL import Image
DAY, cli = '2027-01-05', joke.cli
people.NEWS = TMP / 'news'  # never the real one
FIRST = json.loads((HERE.parent / 'library/YNM-001.json').read_text(encoding='utf-8'))['script']
SERIES = core.config('series')
SCENES, TWISTS, KINDS, FAMILY = list(SERIES['sets']), list(SERIES['twists']), list(SERIES['kinds']), list(SERIES['people'])
NOUN = 'apple brick cloud daisy eagle flute grape hotel igloo jelly kayak lemon mango night onion piano queen river stone tiger'.split()
N = 18  # shots of the script below
SECRETS = dict(youtube=json.dumps(dict(id='c', secret='s', refresh='r', scopes=[], channel=dict(id='UC1', title='PL&RS'))), social='social-' * 3, github='github-' * 3, research='research-' * 3)
keys.secret = lambda k: SECRETS[k] if k in SECRETS else (_ for _ in ()).throw(ValueError('尚未绑定'))  # never Phil's own
keys.bound = lambda k: k in SECRETS
youtube.WAIT = publish.PAUSE = lambda s: None


def script(n=1, k=None, **change):
    """A faultless script; another n gives other words. Shot 2 is in Mandarin, shot 6 shows the whole family without a word."""
    dice = random.Random(n)
    w = lambda: ' '.join(dice.sample(NOUN, 6)).capitalize() + '.'
    shots = [dict(id=f's{i:02d}', kind='talk', set=SCENES[n * 5 % 18], who=FAMILY[i % 4], say=[w(), dict(pause=1.1)], zh='中文', acting='表情') for i in range(1, N + 1)]
    shots[1]['say'] = [dict(zh='这个不好说。', text=w())]
    shots[5].update(who='family', say=[dict(pause=1.0)])
    return dict(dict(id=k or f'i{n}', title=f'Title number {n}', lead='dad', point=f'误会{n}', point_id=f'point-{n}', kind=KINDS[n % 14], scene=SCENES[n * 5 % 18], thread='barry' if n % 3 == 0 else '', story='故事', twist='反转', twist_kind=TWISTS[n % 11], why_funny='好笑', recap=f'第{n}件事',
                     change=f'变化{n}' if n % 3 == 0 else '无', chapters=[dict(title='One', shots=shots)]), **change)


def idea(n):
    return dict({k: script(n)[k] for k in ('id', 'lead', 'point', 'point_id', 'kind', 'scene', 'thread', 'story', 'twist', 'twist_kind')}, hook='Hi', topics=['t1'])


def board(s):
    rows = []
    for n, x in enumerate(scripts.shots(s)):
        fam = x['who'] == 'family'
        rows.append(dict(id=x['id'], size='family' if fam else ('close-up', 'medium close-up')[n % 2], look='camera' if fam or n == 2 else 'other', face='All four freeze with wide eyes and closed mouths.' if fam else 'a delighted smile with raised eyebrows',
                         motion='All four blink slowly and hold still.' if fam else 'The smile grows and there is one slow nod.', take=1))
    return dict(sides={w: SERIES['people'][w]['side'] for w in {x['who'] for x in scripts.shots(s)} - {'family'}}, shots=rows)


TREND = dict(topics=[dict(id=f't{n}', moment='a', east='b', west='c', phrases=['x'], why_now='d', risk='无', sources=['https://a.example/x']) for n in range(1, 9)])
TASTE = dict(about='随便', funny=[dict(shot='s02', why='好')], lost=[], last_line='又说了一遍', more='想', understood=True, laugh=4, share=True, scroll_away='')
POSTS = dict(youtube=dict(title='Mum says anything is fine', text='Yeah Nah, Mum, Episode 1. Who decides dinner at your place? AI-generated people and voices.', tags=['comedy', 'family', 'shorts']),
             social=dict(text='Who decides dinner at your place? More on the YouTube channel PL&RS. AI-generated people and voices #comedy #family'), question='Who decides dinner at your place?', zh='说明')
OK = dict(verdict='pass', summary='好', issues=[], searched=['a', 'b', 'c'], similar=[])


def revise(where='s03', severity='major'):
    return dict(OK, verdict='revise', issues=[dict(severity=severity, where=where, detail='不对')])


class Base(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(TMP / 'home', ignore_errors=True), shutil.rmtree(TMP / 'news', ignore_errors=True)
        (TMP / 'home/cast').mkdir(parents=True)
        for n in (*FAMILY, *SCENES):
            Image.new('RGB', (20, 30), (200, 100, 50)).save(TMP / f'home/cast/{n}.png')
            core.write_json(TMP / f'home/cast/{n}.json', {})
        core.save_settings(dict(role_cross={}, role_provider={}))
        self.pick = None
        self.calls, self.says, self.long, self.made = [], {}, 70.0, dict(key=[], move=[], voice=0)
        joke.create(DAY)

        def voice(x, where, takes=None, stop=None, ready=lambda: None):
            ready()
            self.takes = dict(takes or {})
            self.made['voice'] += 1
            rows, at = [], 0.0
            for s in scripts.shots(x):
                sec = self.long / len(scripts.shots(x))
                rows.append(dict(id=s['id'], kind='talk', who=s['who'], start=round(at, 3), seconds=sec, lines=[[.2, sec - .2, t] for t in scripts.said(s)], zh={}))
                at += sec
            core.write_json(where / 'timing.json', dict(fps=25, seconds=self.long, shots=rows))
            (where / 'voice.wav').write_bytes(b'x')
            return core.read_json(where / 'timing.json')
        put = lambda *a, **k: None
        for where, name, what in ((film, 'voice', voice), (film, 'unheard', lambda *a: []), (film, 'compose', lambda root, target, note=print: target.write_bytes(b'film')), (film, 'measure', lambda *a: ([], dict(seconds=70, width=1080, height=1920, loudness=-16.0), [])),
                                  (film, 'sheets', lambda day, f, folder: folder.mkdir(parents=True, exist_ok=True)), (people.media, 'load_wav', lambda p: None), (people, 'move', self.move), (people, 'faces', lambda p: 0), (people.gen, 'Studio', self.studio()), (people.gen, 'memory', lambda: (1000, 24000)), (time, 'sleep', lambda s, real=time.sleep: real(min(s, .01)))):
            p = mock.patch.object(where, name, what)
            p.start()
            self.addCleanup(p.stop)

    def move(self, card, shot, row, picture, sound, folder, size=None):
        mark, old = [shot['motion'], shot['move_take'], people.sha(picture)], core.read_json(folder / 'm.json')
        if mark == old:
            return 0
        card.do(lambda s: self.made['move'].append(shot['id']))
        folder.mkdir(parents=True, exist_ok=True)
        core.write_json(folder / 'm.json', mark)
        return 40.0

    def studio(test):
        class Studio:
            def __init__(self, work, stop, note):
                self.stop = stop

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def edit(self, prompt, refs, target, w, h, seed=1):
                if self.stop():
                    raise cli.Swapped()
                test.made['key'].append(Path(target).stem)
                test.assertEqual((w, h), (720, 1280))
                Path(target).parent.mkdir(parents=True, exist_ok=True)
                Image.new('RGB', (9, 16), (seed % 250, seed // 250 % 250, 9)).save(target)

            def picture(self, prompt, target, w, h, seed=1):
                self.edit(prompt, [], target, 720, 1280, seed)
        return Studio

    def answers(self, name, where):
        """What the AI hands in, by the name of the work."""
        step, _, k = name.partition('-')
        n = int(k[1]) if k[:1] == 'i' else 0
        put = lambda f, x: core.write_json(Path(where) / f, x)
        mine = self.says.get(name)
        mine = mine.pop(0) if isinstance(mine, list) and mine else None if isinstance(mine, list) else mine
        if isinstance(mine, Exception):
            raise mine
        if callable(mine):
            return mine(where)
        if step == 'research': put('trends.json', mine or TREND)
        elif step == 'ideas': put('ideas.json', mine or dict(ideas=[idea(x) for x in ([1] if core.wish(Path(where).name) else range(1, 4))]))
        elif step == 'write': put(f'scripts/{k}.json', mine or script(n))
        elif step == 'polish' and mine: put(f'scripts/{k}.json', mine)
        elif step == 'facts': put(f'verdicts/facts-{k}.json', mine or OK)
        elif step in ('taste', 'watch'): put('taste.json', mine or TASTE)
        elif step == 'rank': put('rank.json', mine or dict(order=[dict(id=x, why='好', worry='无') for x in core.load(Path(where).name)['good']]))
        elif step == 'board': put('board.json', mine or board(core.get(Path(where).name, 'script.json')))
        elif step in ('keycheck', 'screen'): put(f'verdicts/{step}.json', mine or OK)
        elif step == 'takes': put('takes.json', mine or dict(retakes=[], summary='都可以'))
        elif step == 'cut': put('edit.json', mine or dict(cuts=[]))
        elif step == 'posts': put('posts.json', mine or POSTS)

    def runner(self, day=DAY):
        def invoke(p, text, cwd, log=None, **kw):
            name = log.name.rsplit('.', 2)[0]
            self.calls.append((name, p, text, Path(cwd)))
            self.answers(name.removesuffix('-cross'), cwd)
            return dict(usage={}, seconds=1)
        return joke.Runner(day, invoke)

    def done(self, name):
        return sum(c[0] == name for c in self.calls)

    def go(self, day=DAY):
        """Runs the episode; Phil, who sits at the window, takes the script self.pick or the first one."""
        over = threading.Event()

        def phil():
            while not over.wait(.02):
                r = core.load(day)
                if r['status'] == 'REVIEW' and not r.get('choice'):
                    joke.choose(day, self.pick or r['offer']['script'])
        t = threading.Thread(target=phil)
        t.start()
        try:
            return self.runner(day).run()
        finally:
            over.set()
            t.join()

    def review(self, day=DAY):
        """Runs until Phil has to read the script, and leaves it waiting there."""
        t = threading.Thread(target=self.runner(day).run)
        t.start()
        end = time.monotonic() + 20
        while core.load(day)['status'] != 'REVIEW' and t.is_alive() and time.monotonic() < end:
            threading.Event().wait(.05)
        self.assertEqual(core.load(day)['status'], 'REVIEW', core.load(day).get('error'))
        return t

    def run_all(self, day=DAY):
        state = self.go(day)
        self.assertEqual(state, 'WAITING', core.load(day).get('error'))


class Flow(Base):
    def test_a_whole_episode(self):
        self.run_all()
        r = core.load(DAY)
        self.assertEqual({x['status'] for x in r['steps'].values()}, {'done'})
        self.assertEqual((r['choice'], len(r['good']), r['open_issues']), ('i1', 3, []))
        self.assertEqual(self.done('write-i3'), 1)
        self.assertEqual({x['id'] for x in scripts.entries('ready')}, {f'{DAY}-i{n}' for n in (2, 3)})  # the others are kept for later
        self.assertEqual(scripts.entry(f'{DAY}-i1')['status'], 'used')
        self.assertEqual(len(self.made['move']), N)
        self.assertLessEqual(r['usage']['calls'], 22)
        self.assertEqual(core.get(DAY, 'report.json')['sha256'], core.sha(core.folder(DAY) / 'film.mp4'))
        calls = len(self.calls)
        self.assertEqual(self.runner().run(), 'WAITING')  # once more: nothing is made again
        self.assertEqual((len(self.calls), len(self.made['move'])), (calls, N))

    def test_phil_chooses_and_is_never_decided_for(self):
        out, t = [], threading.Thread(target=lambda: out.append(self.runner().run()))
        t.start()
        end = time.monotonic() + 20
        while core.load(DAY)['status'] != 'REVIEW' and time.monotonic() < end:
            threading.Event().wait(.05)
        self.assertEqual(core.load(DAY)['status'], 'REVIEW')
        threading.Event().wait(.5)
        self.assertFalse(self.made['move'] or core.load(DAY).get('choice'))
        self.assertRaises(ValueError, joke.choose, DAY, 'i9')
        joke.choose(DAY, 'i3')
        t.join(30)
        self.assertEqual((out, core.get(DAY, 'script.json')['id']), (['WAITING'], 'i3'))
        self.assertRaises(ValueError, joke.choose, DAY, 'i2')  # too late without going back

    def test_reminder_after_an_hour(self):
        r = self.runner()
        r.cfg['limits']['remind_minutes'] = 0
        scripts.keep('SPARE', script(9), 'x')
        t = threading.Thread(target=lambda: self.assertRaises(joke.Stopped, r.do_choose, print))
        t.start()
        end = time.monotonic() + 10
        while not core.load(DAY).get('remind') and time.monotonic() < end:
            threading.Event().wait(.05)
        self.assertTrue(core.load(DAY)['remind'])
        self.assertIsNone(core.load(DAY).get('choice'))
        with core.edit(DAY) as x:
            x['pause'] = True
        t.join(10)

    def test_checker_sends_back_twice_then_the_script_is_dropped(self):
        self.says['facts-i1'], drafts = revise(), [script(1) for _ in range(3)]
        for n, x in enumerate(drafts):
            scripts.shots(x)[3]['say'] = [f'Now this is version {n} of it.']
        self.says['write-i1'] = drafts
        self.run_all()
        r = core.load(DAY)
        self.assertEqual((self.done('write-i1'), self.done('facts-i1'), self.done('write-i2')), (3, 3, 1))
        self.assertEqual((r['choice'], 'i1' in r['good'], r['lines']['i1']['facts']['status']), ('i2', False, 'done'))
        self.assertIn('不对', next(c[2] for c in reversed(self.calls) if c[0] == 'write-i1'))

    def test_unchanged_script_is_not_checked_again(self):
        self.says['facts-i1'] = revise()
        self.run_all()
        self.assertEqual((self.done('facts-i1'), 'i1' in core.load(DAY)['good']), (1, False))

    def test_viewer_who_does_not_understand_sends_back(self):
        self.says['taste-i2'] = [dict(TASTE, understood=False, lost=[dict(shot='s04', why='没懂')])]
        self.says['write-i2'] = [None, script(2, title='Better title')]
        changed = script(2)
        scripts.shots(changed)[3]['say'] = ['A much clearer line for everybody here.']
        self.says['write-i2'] = [script(2), changed]
        self.run_all()
        self.assertEqual((self.done('write-i2'), self.done('taste-i2')), (2, 2))
        box = next(c for c in self.calls if c[0] == 'taste-i2')
        self.assertEqual(box[3], core.folder(DAY) / 'audience/i2')  # where there is nothing else to read
        self.assertFalse(re.search('反转|这个不好说|误会2', box[2].split('# 要做的事')[1]))

    def test_all_scripts_bad_uses_the_library(self):
        for n in range(1, 4):
            self.says[f'facts-i{n}'] = revise(severity='blocker')
        self.assertEqual(self.go(), 'BLOCKED')
        self.assertIn('剧本库里也没有', core.load(DAY)['error'])
        scripts.keep('YNM-001', FIRST, 'x')
        self.run_all()
        self.assertEqual((core.load(DAY)['choice'], scripts.entry('YNM-001')['day']), ('YNM-001', DAY))

    def test_one_broken_writer_does_not_stop_the_others(self):
        self.says['write-i3'] = dict(script(3), title='')
        self.run_all()
        self.assertEqual((self.done('write-i3'), core.load(DAY)['good']), (3, ['i1', 'i2']))

    def test_length_by_the_words_sends_the_draft_back(self):
        short = script(1)
        for x in scripts.shots(short)[6:]:
            x['say'] = ['Yes.']
        self.says.update({'write-i1': short, 'polish-i1': [None, script(1)]})
        self.run_all()
        self.assertEqual((self.done('polish-i1'), self.done('facts-i1')), (2, 1))
        self.assertIn('按台词估计是', [c for c in self.calls if c[0] == 'polish-i1'][1][2])

    def test_real_voice_that_is_too_short(self):
        self.long = 36.0
        def longer(where):
            self.long = 70.0
        self.says['fit'] = [longer]
        self.run_all()
        self.assertIn('真实配音是 36.0 秒', next(c[2] for c in self.calls if c[0] == 'fit'))
        self.assertEqual(self.done('fit'), 1)

    def test_doubtful_sentence_is_said_again_before_anybody_is_asked(self):
        said = []
        def unheard(wav, timing, work):
            said.append(self.takes.get('s03-0', 0))
            return [dict(shot='s03', line=0, text='x', heard='y', alike=.3)] if said[-1] < 1 else []
        with mock.patch.object(film, 'unheard', unheard):
            self.run_all()
        self.assertEqual((said, self.done('fit'), core.load(DAY)['takes'], core.load(DAY)['open_issues']), ([0, 1], 0, {'s03-0': 1}, []))

    def test_sentence_that_stays_doubtful_is_told_to_phil(self):
        score = {0: .3, 1: .5, 2: .4}
        with mock.patch.object(film, 'unheard', lambda *a: [dict(shot='s03', line=0, text='x', heard='y', alike=score.get(self.takes.get('s03-0', 0), .2))]):
            self.run_all()
        r = core.load(DAY)
        self.assertEqual((self.takes['s03-0'], [i['shot'] for i in r['open_issues']], core.get(DAY, 'script.json')), (1, ['s03'], script(1)))  # the best of three; the words stay as they were

    def test_first_pictures_are_repaired_before_the_film(self):
        def other(where):
            b = core.get(DAY, 'board.json')
            b['shots'][2]['take'] = 2
            core.put(DAY, 'board.json', b)
        self.says.update(keycheck=[revise('s03')], board=[None, other])
        self.run_all()
        self.assertEqual((self.made['key'].count('s03'), self.made['key'].count('s04'), self.made['move'].count('s03')), (2, 1, 1))

    def test_film_review_repeats_only_the_bad_shot(self):
        def other(where):
            b = core.get(DAY, 'board.json')
            b['shots'][4]['motion'] = 'One eyebrow rises and stays there.'
            core.put(DAY, 'board.json', b)
        self.says.update(screen=[revise('s05')], board=[None, other])
        self.run_all()
        self.assertEqual((self.made['move'].count('s05'), len(self.made['move']), self.made['key'].count('s05')), (2, N + 1, 1))

    def test_what_stays_bad_waits_for_phil(self):
        self.says['keycheck'] = revise('s03', 'blocker')
        self.assertEqual(self.go(), 'BLOCKED')
        self.assertEqual((self.done('keycheck'), self.made['move']), (3, []))
        self.says['keycheck'] = revise('s03')  # not grave any more, but still a remark
        self.run_all()
        self.assertEqual([i['severity'] for i in core.load(DAY)['open_issues']], ['major'])

    def test_still_picture_is_made_again_once(self):
        facts = dict(seconds=70, width=1080, height=1920, loudness=-16.0)
        with mock.patch.object(film, 'measure', lambda *a: ([], facts, ['s07'])):
            self.run_all()
        self.assertEqual((self.made['move'].count('s07'), len(self.made['move'])), (2, N + 1))
        self.assertEqual(core.load(DAY)['open_issues'][0]['shot'], 's07')

    def test_bad_film_stops(self):
        with mock.patch.object(film, 'measure', lambda *a: (['黑屏 3'], dict(seconds=70), [])):
            self.assertEqual(self.go(), 'BLOCKED')
        self.assertIn('黑屏', core.load(DAY)['error'])

    def test_phils_remark_on_one_script(self):
        self.run_all()
        with core.edit(DAY) as r:
            joke.reset(r, 'write', '开头再快一点', key='i2')
        self.run_all()
        self.assertEqual((self.done('write-i2'), self.done('write-i3')), (2, 1))
        self.assertIn('开头再快一点', [c for c in self.calls if c[0] == 'write-i2'][1][2])


    def test_camera_operator_has_bad_shots_made_again_once(self):
        self.says['takes'] = [dict(retakes=[dict(shot='s04', why='脸变形')], summary='一个坏了')]
        self.run_all()
        self.assertEqual((self.made['move'].count('s04'), len(self.made['move']), self.done('takes')), (2, N + 1, 1))
        self.assertIn('摄影师重拍 s04', ' '.join(h['text'] for h in core.load(DAY)['history']))

    def test_helpers_who_fail_do_not_stop_the_film(self):
        self.says.update(takes=dict(retakes=[dict(shot='s99', why='x')], summary='x'), cut=dict(cuts=[dict(shot='s01', line=0, parts=['other words', 'here'])]))
        self.run_all()
        self.assertEqual((self.done('takes'), self.done('cut'), len(self.made['move'])), (3, 3, N))
        self.assertFalse((core.folder(DAY) / 'edit.json').exists() or (core.folder(DAY) / 'takes.json').exists())

    def test_film_editor_works_once_for_the_same_words(self):
        self.says['screen'] = [revise('s05')]
        self.run_all()
        self.assertEqual((self.done('cut'), self.done('screen')), (1, 2))

    def test_rounds_that_phil_chose(self):
        core.save_options(rounds=dict(script=0, film=0))
        self.says.update({'facts-i1': revise(), 'screen': [revise('s05')]})
        self.run_all()
        self.assertEqual((self.done('write-i1'), self.done('screen'), 'i1' in core.load(DAY)['good']), (1, 1, False))


class Asking(Base):
    def ask(self, cmd, **q):
        return joke_ui.answer(dict(q, cmd=cmd, req=7))

    def good(self, cmd, **q):
        x = self.ask(cmd, **q)
        self.assertNotIn('后台', str(x.get('error')))
        self.assertTrue(x.get('ok'), x)
        json.dumps(x)
        return x

    def setUp(self):
        super().setUp()
        for name, what in (('today', lambda: DAY), ):
            p = mock.patch.object(joke_ui, name, what)
            p.start()
            self.addCleanup(p.stop)
        self.started = []
        p = mock.patch.object(joke, 'spawn', lambda *a, **k: self.started.append(a))
        p.start()
        self.addCleanup(p.stop)


class Window(Asking):
    def test_every_page_at_every_stage(self):
        shutil.rmtree(core.DAYS)
        self.assertEqual(self.good('state')['days'], [])
        self.good('library'), self.good('setup')
        self.assertEqual(self.good('start')['day'], DAY)
        self.assertEqual(self.started, [('run', DAY)])
        self.assertEqual(self.good('day', day=DAY)['scripts'], [])
        seen, real = [], self.answers
        def look(name, where):  # the window is opened after every piece of work
            real(name, where)
            x = self.good('day', day=DAY)
            seen.append(sum(v['status'] == 'done' for v in x['steps'].values()))
            self.good('state')
        self.answers = look
        self.run_all()
        x = self.good('day', day=DAY)
        self.assertEqual((x['status'], x['script']['title'], len(x['shots']), x['posts']['zh'], bool(x['film']), x['scripts'][0]['rank']['place']), ('WAITING', 'Title number 1', N, '说明', True, 1))
        self.assertGreater(len(set(seen)), 8)

    def test_broken_file_of_a_writer_at_work(self):
        core.put(DAY, 'ideas.json', dict(ideas=[idea(1)]))
        core.put(DAY, 'scripts/i1.json', dict(title='half'))
        with core.edit(DAY) as r:
            r['steps']['research']['status'] = r['steps']['ideas']['status'] = 'done'
        self.assertIsNone(self.good('day', day=DAY)['scripts'][0]['script'])

    def test_phil_chooses_in_the_window(self):
        t = self.review()
        x = self.good('day', day=DAY)
        o = x['offer']
        self.assertEqual((o['id'], o['script']['title'], o['why'], o['worry'], o['origin'], o['laugh'], o['others'], [q['id'] for q in o['topics']], len(x['found'])), ('i1', 'Title number 1', '好', '无', '自动检索', 4, 2, ['t1'], 8))
        self.assertIn('error', self.ask('choose', day=DAY, script='i9'))
        self.good('choose', day=DAY, script='i2')
        t.join(30)
        self.assertEqual((core.load(DAY)['status'], core.load(DAY)['choice'], self.started), ('WAITING', 'i2', []))  # the process that waited goes on
        self.assertIn('error', self.ask('choose', day=DAY, script='i1'))

    def test_changes_that_phil_asks_for(self):
        self.run_all()
        self.assertIn('要求', self.ask('redo', day=DAY, step='board', note=' ')['error'])
        self.assertIn('镜头', self.ask('redo', day=DAY, step='shots', key='s77')['error'])
        self.good('redo', day=DAY, step='shots', key='s06')
        self.run_all()
        self.assertEqual((self.made['move'].count('s06'), len(self.made['move']), self.done('takes')), (2, N + 1, 1))
        self.good('redo', day=DAY, step='board', key='s03', note='更冷面')
        self.run_all()
        self.assertIn('s03：更冷面', [c for c in self.calls if c[0] == 'board'][-1][2])
        self.good('redo', day=DAY, step='write', note='开头再快')
        self.run_all()
        self.assertEqual((self.done('write-i1'), self.done('write-i3'), core.load(DAY)['choice']), (2, 1, 'i1'))
        self.good('redo', day=DAY, step='choose')
        self.assertIsNone(core.load(DAY).get('choice'))
        self.run_all()
        self.assertEqual((core.load(DAY)['choice'], scripts.entry(f'{DAY}-i1')['status'], scripts.entry(f'{DAY}-i2')['status']), ('i2', 'ready', 'used'))  # he wanted another one, so not the same again

    def test_going_back_while_it_waits_for_him(self):
        t = self.review()
        self.good('redo', day=DAY, step='ideas', note='多一点学校')
        t.join(10)
        r = core.load(DAY)
        self.assertEqual((r['status'], r['steps']['ideas']['status'], r['steps']['research']['status'], self.started), ('QUEUED', 'pending', 'done', [('run', DAY)]))

    def test_one_episode_at_a_time(self):
        day = joke.next_trial()
        with core.edit(day) as r:
            r['runner'] = dict(heartbeat=core.now())
        for cmd, q in (('start', {}), ('tryOut', {}), ('start', dict(day=day))):
            self.assertIn('正在制作', self.ask(cmd, **q)['error'])
        self.good('pause', day=day)
        self.assertTrue(core.load(day)['pause'])
        self.assertIn('没有在制作', self.ask('pause', day=DAY)['error'])

    def test_trial_of_a_library_script(self):
        scripts.keep('YNM-001', FIRST, 'x')
        day = self.good('tryOut', script='YNM-001')['day']
        self.assertEqual(self.started, [('run', day)])
        self.assertNotIn('ideas', self.good('day', day=day)['redo'])
        self.run_all(day)
        self.assertIn('不能', self.ask('redo', day=day, step='write', note='x')['error'])
        self.good('redo', day=day, step='posts', note='更短')

    def test_words_of_the_library_can_be_changed(self):
        scripts.keep('YNM-001', FIRST, 'x')
        rows = lambda: {s['id']: dict(texts=list(s['texts']), said=list(s['said']), zh=s['zh']) for s in next(x for x in self.good('library')['rows'] if x['id'] == 'YNM-001')['parts']}
        new = rows()
        self.good('rewrite', script='YNM-001', lines=new)
        self.assertEqual(scripts.entry('YNM-001')['script'], FIRST)  # nothing changed, nothing lost
        new['s08']['texts'][1], new['s08']['zh'], new['s02']['said'][0] = 'Fine. It is only my birthday.', '又吃面？', '都可以。'
        self.good('rewrite', script='YNM-001', lines=new)
        x = {s['id']: s['say'] for s in scripts.shots(scripts.entry('YNM-001')['script'])}
        self.assertEqual((x['s08'], x['s02']), (['Noodles again?', dict(pause=.5), 'Fine. It is only my birthday.'], [dict(zh='都可以。', text='Anything is fine.')]))
        for bad in ('', ' '.join(['word'] * 15), '你好'):
            new['s03']['texts'][0] = bad
            self.assertIn('error', self.ask('rewrite', script='YNM-001', lines=new))
        self.good('shelf', script='YNM-001', status='dropped')
        scripts.mark('YNM-001', 'used', DAY)
        self.assertIn('error', self.ask('shelf', script='YNM-001', status='ready'))
        self.assertIn('error', self.ask('rewrite', script='YNM-001', lines=rows()))

    def test_today_with_a_script_of_the_library(self):
        shutil.rmtree(core.DAYS)
        scripts.keep('YNM-001', FIRST, 'x'), scripts.keep('OTHER', script(9), 'x')
        self.good('queue', script='OTHER'), self.good('queue', script='YNM-001')
        self.assertEqual(([x['id'] for x in scripts.entries() if x.get('next')], self.good('state')['next']['id'], self.good('library')['rows'][0]['id']), (['YNM-001'], 'YNM-001', 'YNM-001'))  # only one is the next
        self.assertEqual(self.good('start')['day'], DAY)
        t = self.review()  # it is shown to him before anything is made
        self.assertEqual((self.good('day', day=DAY)['offer']['shelf'], self.calls, self.made['voice']), ('YNM-001', [], 0))
        self.good('choose', day=DAY, script='YNM-001')
        t.join(30)
        self.assertIsNone(scripts.queued())
        self.assertEqual((self.done('research'), scripts.entry('YNM-001')['day'], self.good('day', day=DAY)['channels'] is not None), (0, DAY, True))
        self.assertIn('已经做好', self.ask('start')['error'])

    def test_another_script(self):
        scripts.keep('SPARE', script(9), 'x')
        t = self.review()
        seen = []
        for _ in range(3):
            seen.append(self.good('day', day=DAY)['offer']['shelf'])
            self.good('another', day=DAY)
        self.assertEqual((seen, self.good('day', day=DAY)['offer']['shelf'], self.started), ([f'{DAY}-i{n}' for n in (1, 2, 3)], 'SPARE', []))  # first what is left of today, then the library
        self.good('another', day=DAY)  # nothing left: new ones are written
        t.join(10)
        r = core.load(DAY)
        self.assertEqual((r['status'], r['steps']['research']['status'], r['steps']['ideas']['status'], self.started), ('QUEUED', 'done', 'pending', [('run', DAY)]))
        self.assertIn('Title number 9', r['feedback']['ideas'][0]['text'])
        self.assertEqual({x['status'] for x in scripts.entries()}, {'ready'})  # nothing is lost
        self.assertIn('没有等你审核', self.ask('another', day=DAY)['error'])

    def test_a_script_is_changed_before_it_is_made(self):
        better = script(1)
        scripts.shots(better)[3]['say'] = ['A much better line for everybody here.']
        self.says['write-i1'] = [None, better]
        t = self.review()
        self.assertIn('要求', self.ask('revise', day=DAY, note=' ')['error'])
        self.good('another', day=DAY)
        with core.edit(DAY) as r:
            r.update(passed=[], offer=dict(script='i1'))
        self.good('revise', day=DAY, note='更快')
        t.join(10)
        t = self.review()
        x = self.good('day', day=DAY)['offer']
        self.assertEqual((x['id'], x['script']['lines'][3]['text'], self.done('write-i1'), self.done('write-i2'), self.done('research')), ('i1', 'A much better line for everybody here.', 2, 1, 1))
        self.assertIn('更快', [c for c in self.calls if c[0] == 'write-i1'][1][2])
        self.assertEqual(scripts.entry(f'{DAY}-i1')['script'], better)
        self.good('choose', day=DAY, script='i1')
        t.join(30)
        self.assertEqual((core.load(DAY)['status'], core.get(DAY, 'script.json')), ('WAITING', better))

    def test_a_library_script_is_changed_by_the_writer(self):
        scripts.keep('SPARE', script(9), '你的点子：x'), scripts.queue('SPARE')
        t = self.review()
        new = dict(script(9), id='i1', title='Changed by the writer')
        self.says['write-i1'] = [new]
        self.good('revise', day=DAY, note='换个标题')
        t.join(10)
        t = self.review()
        o, e = self.good('day', day=DAY)['offer'], scripts.entry('SPARE')
        self.assertEqual((o['id'], o['shelf'], o['origin'], o['script']['title'], e['script']['title'], self.done('facts-i1'), self.done('research')), ('i1', 'SPARE', '你的点子', 'Changed by the writer', 'Changed by the writer', 1, 0))
        self.good('choose', day=DAY, script='i1')
        t.join(30)
        self.assertEqual((core.load(DAY)['status'], [(x['id'], x['status']) for x in scripts.entries()]), ('WAITING', [('SPARE', 'used')]))

    def test_a_change_that_fails_is_told(self):
        t = self.review()
        bad = script(1)
        scripts.shots(bad)[3]['say'] = ['A rude line that nobody wants to hear.']
        self.says.update({'write-i1': bad, 'facts-i1': revise(severity='blocker')})
        self.good('revise', day=DAY, note='更凶')
        t.join(10)
        t = self.review()
        o = self.good('day', day=DAY)['offer']
        self.assertEqual(o['id'], 'i2')
        self.assertIn('没有通过检查（修改', o['note'])
        self.good('pause', day=DAY)
        t.join(10)

    def test_what_phil_corrects_by_hand_is_what_is_made(self):
        t = self.review()
        sid = f'{DAY}-i1'
        rows = {s['id']: dict(texts=list(s['texts']), said=list(s['said']), zh=s['zh']) for s in next(x for x in self.good('library')['rows'] if x['id'] == sid)['parts']}
        rows['s04']['texts'][0] = 'My own words for this moment.'
        self.good('rewrite', script=sid, lines=rows)
        self.assertEqual(self.good('day', day=DAY)['offer']['script']['lines'][3]['text'], 'My own words for this moment.')
        self.good('choose', day=DAY, script='i1')
        t.join(30)
        self.assertEqual(scripts.said(scripts.shots(core.get(DAY, 'script.json'))[3]), ['My own words for this moment.'])

    def test_nothing_found_uses_a_spare(self):
        self.says['research'] = dict(topics=[])
        self.assertEqual(self.go(), 'BLOCKED')  # and without a spare he is told
        scripts.keep('DULL', script(8), 'x', dict(laugh=2)), scripts.keep('FUNNY', script(9), 'x', dict(laugh=5))
        t = self.review()
        x = self.good('day', day=DAY)
        self.assertEqual((x['offer']['shelf'], x['found'], x['scripts'], self.done('write-i1')), ('FUNNY', [], [], 0))
        self.assertIn('没有找到好故事', x['steps']['ideas']['summary'])
        self.good('another', day=DAY), self.good('another', day=DAY)
        t.join(10)
        self.assertEqual((core.load(DAY)['steps']['research']['status'], core.load(DAY)['feedback']['ideas'][0]['from']), ('pending', 'Phil'))  # there was no search to go on from

    def test_a_reserved_script_that_cannot_be_used_today(self):
        scripts.keep('OLD', script(2), 'x', status='used', day='2027-01-04')
        scripts.keep('SAME', script(13, twist_kind=script(2)['twist_kind']), 'x')
        self.assertIn('现在还不能用', self.ask('queue', script='SAME')['error'])
        self.assertIn('只有备用', self.ask('queue', script='OLD')['error'])
        scripts.queue('SAME')
        self.says['ideas'] = dict(ideas=[idea(n) for n in (3, 4, 5)])
        self.says['ideas']['ideas'] = [dict(x, id=f'i{k}') for k, x in enumerate(self.says['ideas']['ideas'], 1)]
        for k, n in enumerate((3, 4, 5), 1):
            self.says[f'write-i{k}'] = script(n, k=f'i{k}')
        t = self.review()
        self.assertEqual((self.done('research'), self.good('day', day=DAY)['offer']['id'], scripts.queued()['id']), (1, 'i1', 'SAME'))
        self.assertIn('今天不能用', ' '.join(h['text'] for h in core.load(DAY)['history']))
        self.good('queue'), self.assertIsNone(scripts.queued())
        self.good('pause', day=DAY)
        t.join(10)

    def test_an_idea_of_phil_becomes_a_script(self):
        self.assertIn('一两句话', self.ask('idea', text='hm')['error'])
        self.good('idea', text='妈妈把 not bad 听成不错')
        day = self.started[0][1]
        self.assertTrue(core.wish(day))
        x = self.good('library')
        self.assertEqual([(i['text'], i['status']) for i in x['ideas']], [('妈妈把 not bad 听成不错', 'QUEUED')])
        self.assertIn('还在写', self.ask('idea', text='另外一个好笑的点子')['error'])
        self.assertEqual([d['day'] for d in self.good('state')['days']], [DAY])  # no episode and no trial
        self.says['facts-i1'] = revise(severity='blocker')
        self.assertEqual(self.runner(day).run(), 'BLOCKED')
        self.assertIn('不对', self.good('library')['ideas'][0]['error'])
        self.says.pop('facts-i1')
        self.good('ideaAgain', day=day)
        self.assertEqual(self.runner(day).run(), 'SHELVED')
        self.assertIn('not bad', next(c[2] for c in self.calls if c[0] == 'ideas'))
        self.assertEqual((self.done('research'), self.done('rank'), self.made['voice']), (0, 0, 0))
        x = self.good('library')
        self.assertEqual((x['ideas'], [(r['id'], r['origin'], r['status']) for r in x['rows']]), ([], [(f'{day}-i1', '你的点子', 'ready')]))

    def test_an_idea_is_written_beside_an_episode(self):
        t = self.review()
        self.good('idea', text='妈妈把 not bad 听成不错')
        day = self.started[-1][1]
        with core.edit(day) as r:
            r.update(status='RUNNING', runner=dict(heartbeat=core.now()))
        self.good('choose', day=DAY, script='i1')
        t.join(30)
        self.assertEqual(core.load(DAY)['status'], 'WAITING')
        self.assertIn('正在写', self.ask('ideaHide', day=day)['error'])
        with core.edit(day) as r:
            r.update(status='BLOCKED', error='x', runner={})
        self.good('ideaHide', day=day)
        self.assertEqual(self.good('library')['ideas'], [])

    def test_list_of_episodes(self):
        self.run_all()
        trial = joke.next_trial()
        rows = {x['day']: x for x in self.good('state')['days']}
        a, b = rows[DAY], rows[trial]
        self.assertEqual((a['number'], a['title'], a['story'], bool(a['cover']), a['stage'], a['plan']), (1, 'Title number 1', '第1件事', True, '发布', None))
        self.assertEqual((b['trial'], b['number'], b['title'], b['stage']), (True, None, None, '检索'))

    def test_one_shot_is_spoken_again(self):
        self.run_all()
        self.good('redo', day=DAY, step='voice', key='s02')
        self.assertEqual(core.load(DAY)['takes'], {'s02-0': 1})
        self.run_all()
        self.assertEqual((self.takes, self.done('fit')), ({'s02-0': 1}, 0))
        self.good('redo', day=DAY, step='voice', key='s02', note='慢一点')
        self.run_all()
        self.assertIn('s02：慢一点', next(c[2] for c in self.calls if c[0] == 'fit'))

    def test_daily_start_is_made_only_with_an_hour_that_phil_chose(self):
        asked = []
        def windows(*a):
            asked.append(a[0] + (Path(a[-1]).read_text(encoding='utf-16') if a[0] == '/Create' else ''))
            return mock.Mock(returncode=0, stderr=b'')
        with mock.patch.object(joke_ui, 'windows', windows):
            self.assertEqual((core.options()['schedule'], joke_ui.next_time()), (dict(on=False, start='', publish=''), ''))
            self.assertIn('请先选', self.ask('schedule', on=True)['error'])
            self.assertIn('无效', self.ask('schedule', on=False, publish='25:00')['error'])
            self.assertEqual(asked, [])
            self.good('schedule', on=True, start='13:40', publish='18:15')
            self.assertIn('T13:40:00', asked[0])
            self.assertIn('joke.py" daily', asked[0].replace('&quot;', '"'))
            self.assertRegex(joke_ui.next_time(), r'^\d{4}-\d\d-\d\dT18:15$')
            self.good('schedule', on=False, start='13:40', publish='')
            self.assertEqual((asked[-1], core.options()['schedule']['on'], list(core.HOME.glob('task.xml'))), ('/Delete', False, []))

    def test_voice_of_a_child_is_chosen_by_phil(self):
        self.assertEqual(voices.of('leo'), SERIES['people']['leo']['voice'])
        self.good('save', who='leo', voice='leo-c')
        self.assertEqual(voices.of('leo'), 'leo-c')
        for who, voice in (('leo', 'ethan-a'), ('dad', 'leo-a'), ('x', 'leo-a')):
            self.assertIn('error', self.ask('save', who=who, voice=voice))

    def test_every_step_has_someone_who_answers_for_it(self):
        x = self.good('setup')
        ids = {r['id'] for r in x['roles']}
        self.assertEqual([s['who'] for s in x['steps'] if s['who'] not in ids], ['Phil'])
        self.assertEqual(ids - {s['who'] for s in x['steps']}, set())
        self.assertTrue(all(r['steps'] and r['duties'] and r['forbidden'] for r in x['roles']))
        self.assertEqual([k for _, ks in x['phases'] for k in ks], joke.ORDER)

    def test_settings_of_the_roles_reach_the_work(self):
        self.good('role', role='J10', pick='codex'), self.good('role', role='J10', note='看牙齿'), self.good('save', keys=0), self.good('save', channels=['x', 'youtube'], profile='p', accounts=dict(x='1', bad='2'), tiktok_privacy='SELF_ONLY', repo_sync=False)
        self.assertIn('error', self.ask('role', role='J99', pick='')), self.assertIn('error', self.ask('role', role='J1', pick='nobody')), self.assertIn('error', self.ask('save', film=9))
        self.assertIn('error', self.ask('save', channels=['website']))
        o = core.options()
        self.assertEqual((o['rounds'], o['channels'], o['accounts'], o['repo_sync']), (dict(keys=0), ['youtube', 'x'], dict(x='1'), False))
        self.run_all()
        mine = [c for c in self.calls if c[0].startswith('takes')]
        self.assertEqual([c[1] for c in mine], ['codex', 'claude'])  # Codex is checked by Claude Code
        self.assertIn('看牙齿', mine[0][2])
        self.good('rolesDefault')
        self.assertEqual(core.settings()['role_provider'], {})

    def test_unknown_requests(self):
        for q in (dict(cmd='x'), dict(cmd='day', day='../x'), dict(cmd='day', day='2020-01-01'), dict(cmd='start', day='2020-01-01'), dict(cmd='tryOut', script='../../x')):
            self.assertTrue(joke_ui.answer(q)['error'])


class Going(Base):
    def test_pause_and_go_on(self):
        def pause(where):
            with core.edit(DAY) as r:
                r['pause'] = True
            core.write_json(Path(where) / 'rank.json', dict(order=[dict(id=x, why='好', worry='无') for x in ('i1', 'i2', 'i3')]))
        self.says['rank'] = [pause]
        self.assertEqual(self.runner().run(), 'STOPPED')
        n = len(self.calls)
        self.run_all()
        self.assertEqual((self.done('research'), self.done('write-i1'), self.done('rank')), (1, 1, 1))
        self.assertGreater(len(self.calls), n)

    def test_power_cut_in_the_middle(self):
        real, n = self.move, []
        def cut(card, shot, *a, **k):
            n.append(1)
            if len(n) == 6:
                raise KeyboardInterrupt()
            return real(card, shot, *a, **k)
        with mock.patch.object(people, 'move', cut):
            self.assertRaises(KeyboardInterrupt, self.go)
        self.assertEqual((core.load(DAY)['status'], core.load(DAY)['steps']['shots']['status']), ('RUNNING', 'running'))
        self.run_all()
        self.assertEqual(sorted(self.made['move']), [f's{k:02d}' for k in range(1, N + 1)])

    def test_quota_goes_to_the_other_platform_and_claude_checks_codex(self):
        self.says['research'] = [cli.Limit('x', datetime.now().astimezone() + timedelta(hours=2))]
        r, waited = self.runner(), []
        def wait(until, step, why=''):
            waited.append(step)
            with core.edit(DAY) as x:
                x['limited'] = {}
        r.wait = wait
        self.assertEqual(r.do_research(print)['provider'], 'codex+claude')
        self.assertEqual(([c[1] for c in self.calls], waited), (['claude', 'codex', 'claude'], ['research']))

    def test_pause_for_quota_continues_by_itself(self):
        core.save_settings(dict(switch=False))
        self.addCleanup(core.save_settings, dict(switch=True))
        soon = datetime.now().astimezone() - timedelta(minutes=2) + timedelta(seconds=3)
        self.says['research'] = [cli.Limit('x', soon)]
        self.runner().do_research(print)
        r = core.load(DAY)
        self.assertEqual((r['status'], [c[1] for c in self.calls]), ('RUNNING', ['claude', 'claude']))
        self.assertIn('自动继续', r['history'][-1]['text'])

    def test_cross_validation_setting(self):
        for st, want in ((dict(), ['claude']), (dict(role_cross=dict(J1='check')), ['claude', 'codex']), (dict(role_provider=dict(J1='codex')), ['codex', 'claude'])):
            core.save_settings(dict(dict(role_cross={}, role_provider={}), **st))
            self.calls.clear()
            self.runner().do_research(print)
            self.assertEqual([c[1] for c in self.calls], want)

    def test_scripts_of_codex_are_checked_by_claude(self):
        core.save_settings(dict(role_provider=dict(J3='codex', J5='codex')))
        self.run_all()
        self.assertEqual({c[1] for c in self.calls if c[0].startswith('write')}, {'codex'})
        self.assertEqual({c[1] for c in self.calls if c[0].startswith('facts')}, {'claude'})

    def test_only_one_process_at_a_time(self):
        with core.file_lock(core.folder(DAY) / 'runner.lock'):
            self.assertEqual(self.runner().run(), 'QUEUED')
        self.assertEqual(self.calls, [])

    def test_trial_from_the_library_begins_at_the_voices(self):
        scripts.keep('YNM-001', FIRST, 'x')
        day = joke.next_trial('YNM-001')
        self.assertTrue(core.trial(day))
        self.run_all(day)
        self.assertEqual((self.done('research'), self.done('board')), (0, 1))
        self.assertEqual(scripts.entry('YNM-001')['status'], 'ready')  # a trial uses nothing up
        self.assertNotEqual(joke.next_trial(), day)


class Card(Base):
    def test_who_looks_right_is_made_left_and_mirrored(self):
        root, asked = TMP / 'home/mirror', []

        class Left:  # a picture model that turns every head to the left: the left half is dark
            def edit(self, prompt, refs, target, w, h, seed):
                asked.append((target.relative_to(root).as_posix(), prompt))
                p = Image.new('RGB', (w, h), (250, 250, 250))
                p.paste((0, 0, 0), (0, 0, w // 2, h))
                p.putpixel((w - 9, 9), (seed % 250, seed // 250 % 250, 9))
                p.save(target)

        class Free:
            def do(self, job):
                return job(Left())
        s, b = script(), board(script())
        b['shots'][7]['look'] = 'camera'
        core.write_json(root / 'script.json', s), core.write_json(root / 'board.json', b)
        quiet = lambda t: None
        self.assertEqual(people.keys(Free(), root, quiet), N + 8)  # the shots, four base pictures, four that look away
        dark = lambda name: 'left' if Image.open(root / f'keys/{name}.png').convert('L').getpixel((5, 5)) < 99 else 'right'
        for x in scripts.shots(s):
            self.assertEqual(dark(x['id']), b['sides'].get(x['who'], 'left'))
        self.assertEqual((dark('facing-dad'), dark('facing-leo')), ('right', 'left'))
        self.assertFalse([p for k, p in asked if 's06' not in k and (re.search('to the right|empty|PLACE', p) or s['scene'].replace('-', ' ') not in p)])
        words = dict(asked)
        for who, file in (('mum', 's01'), ('dad', 's04'), ('leo', 's03')):  # a woman stays she, the others are he
            text = next(p for k, p in asked if k.endswith(f'base-{who}.png'))
            self.assertEqual(bool(re.search(r'\b(she|her)\b', text, re.I)), who == 'mum')
        self.assertTrue(all(w in words['keys/s06.png'] for w in ('first from the left', 'fourth from the left', 'All four freeze', SERIES['sets'][s['scene']]['prompt'])))
        stamps = lambda: {f: f.stat().st_mtime_ns for f in (root / 'keys').glob('s*.png')}
        before = stamps()
        self.assertEqual(people.keys(Free(), root, quiet), 0)  # nothing changed, nothing is made again
        self.assertEqual(before, stamps())
        b['shots'][0]['take'] = 2
        core.write_json(root / 'board.json', b)
        self.assertEqual(people.keys(Free(), root, quiet), 1)
        self.assertEqual([f.stem for f in before if f.stat().st_mtime_ns != before[f]], ['s01'])
        self.assertIn(people.TURN[:9], asked[-1][1])  # the picture it came from may be the bad one: ask for the turn again
        for sides in (dict(b['sides'], mum='left'), b['sides']):  # another seat and back: never yesterday's direction
            core.write_json(root / 'board.json', dict(b, sides=sides))
            people.keys(Free(), root, quiet)
            self.assertEqual({dark(x['id']) for x in scripts.shots(s) if x['who'] == 'mum'}, {sides['mum']})

    def news(self, status=None, updated=None, on=True, start='18:00'):
        (people.NEWS / 'days/2027-01-05').mkdir(parents=True, exist_ok=True)
        core.write_json(people.NEWS / 'options.json', dict(schedule=dict(on=on, start='06:00', publish='09:00', second=dict(start=start, publish='21:00'))))
        if status:
            core.write_json(people.NEWS / 'days/2027-01-05/day.json', dict(status=status, updated=updated or core.now()))

    def test_times_of_ai_news(self):
        self.news()
        at = lambda h, m: people.news_needs(30, datetime(2027, 1, 5, h, m))
        self.assertEqual([bool(at(*x)) for x in ((5, 29), (5, 31), (12, 0), (17, 29), (17, 30), (18, 10), (18, 40))], [False, True, False, False, True, True, False])
        self.news('RUNNING')
        self.assertIn('正在制作', people.news_needs(30))
        self.news('RUNNING', '2020-01-01T00:00:00+10:00')  # died long ago
        self.assertIsNone(people.news_needs(30, datetime(2027, 1, 5, 12, 0)))
        self.news('PUBLISHED', on=False)
        self.assertIsNone(people.news_needs(30, datetime(2027, 1, 5, 6, 0)))

    def test_waits_for_a_busy_card_and_closes_nothing(self):
        free, told = iter([(22000, 24000), (22000, 24000), (1000, 24000)]), []
        with mock.patch.object(people.gen, 'memory', lambda: next(free)):
            with people.Card(TMP / 'w', told.append) as card:
                self.assertEqual(card.do(lambda s: 7), 7)
        self.assertEqual(len(told), 1)
        self.assertIn('只剩 2 GB', told[0])

    def test_gives_way_to_ai_news_and_goes_on(self):
        why = iter([None, None, 'AI News 18:00 开始', 'AI News 18:00 开始', None, None, None, None])
        with mock.patch.object(people.Card, 'why', lambda self: next(why, None)):
            with people.Card(TMP / 'w', lambda t: None) as card:
                tries = []
                def job(s):
                    tries.append(1)
                    if s.stop() or s.stop():
                        raise cli.Swapped()
                    return 'done'
                self.assertEqual((card.do(job), len(tries)), ('done', 2))

    def test_pause_while_waiting(self):
        with mock.patch.object(people.gen, 'memory', lambda: (23000, 24000)):
            card = people.Card(TMP / 'w', lambda t: None, lambda: True)
            self.assertRaises(cli.Swapped, card.do, lambda s: 1)

    def test_short_memory_is_waited_for_but_other_faults_are_not(self):
        faults = [people.gen.Broken('生成失败：CUDA out of memory')]
        def job(s):
            if faults:
                raise faults.pop()
            return 1
        with people.Card(TMP / 'w', lambda t: None) as card:
            self.assertEqual(card.do(job), 1)
            faults.append(people.gen.Broken('生成失败：bad node'))
            self.assertRaises(people.gen.Broken, card.do, job)


class Crowd(Base):
    REAL = staticmethod(people.faces)

    def one(self, seen):
        made, target = [], core.folder(DAY) / 'x.png'
        def draw(s, n):
            made.append(n)
            target.write_bytes(b'%d' % n)
        with mock.patch.object(people, 'faces', lambda p: seen.pop(0)), people.Card(core.folder(DAY)) as card:
            try:
                return people.make(card, target, ['a place'], [], draw, 0) > 0, made, target
            except people.media.Failed as e:
                return str(e), made, target

    def test_a_stranger_in_the_picture_is_thrown_away(self):
        ok, made, target = self.one([1, 2, 0])
        self.assertEqual((ok, made, target.read_bytes()), (True, [0, 1, 2], b'2'))
        self.assertEqual(self.one([])[1], [])  # kept, not made again

    def test_after_four_it_stops_and_keeps_nothing(self):
        why, made, target = self.one([1, 1, 1, 1])
        self.assertIn('多余的人', why)
        self.assertEqual((made, target.exists(), target.with_suffix('.json').exists()), ([0, 1, 2, 3], False, False))

    def test_places_are_described_without_people(self):
        for k, v in core.config('series')['sets'].items():
            self.assertNotRegex(people.LOCATION + v['prompt'], r'(?i)people|nobody|person|face|skin', k)

    def test_the_real_detector(self):
        for name, n in (('family', 4), ('leo', 1), ('dining', 0)):
            p = core.HERE.parent / f'cast/{name}.png'
            if p.is_file():
                self.assertEqual(self.REAL(p), n, name)


class Library(Base):
    def wrong(self, change, **k):
        x = script(1)
        change(x)
        return '；'.join(scripts.problems(x, DAY, **k))

    def test_rules(self):
        shot = lambda x, n=0: scripts.shots(x)[n]
        self.assertEqual(scripts.problems(script(1), DAY), [])
        self.assertEqual(scripts.problems(FIRST, DAY), [])
        self.assertTrue(58 <= scripts.length(FIRST) <= 88 and 58 <= scripts.length(script(1)) <= 88)
        self.assertIn('14–36 个镜头', self.wrong(lambda x: x['chapters'][0].update(shots=scripts.shots(x)[:9])))
        self.assertIn('最多 14 个', self.wrong(lambda x: shot(x).update(say=['one two three four five six seven', 'one two three four five six seven eight'])))
        self.assertIn('只能写一个人', self.wrong(lambda x: shot(x).update(who='dad and mum')))
        self.assertIn('写法不对', self.wrong(lambda x: shot(x).update(say=['Hello 你好'])))
        self.assertIn('放不进两行', self.wrong(lambda x: shot(x).update(say=['Extraordinarily responsible grandparents congratulate unbelievably hardworking schoolchildren everywhere.'])))
        self.assertIn('最多 16 个字', self.wrong(lambda x: shot(x).update(say=[dict(zh='好' * 17, text='Good.')])))
        self.assertIn('英文字幕', self.wrong(lambda x: shot(x).update(say=[dict(zh='好。')])))
        self.assertIn('停顿要在', self.wrong(lambda x: shot(x).update(say=['Hello', dict(pause=4)])))
        self.assertIn('英文字幕', self.wrong(lambda x: shot(x).update(say=['Hello', dict(shout=4)])))
        self.assertIn('第一个镜头要有台词', self.wrong(lambda x: shot(x).update(say=[dict(pause=1)])))
        self.assertIn('无声反应', self.wrong(lambda x: shot(x, 3).update(say=[dict(pause=.3)])))
        self.assertIn('不能有台词', self.wrong(lambda x: shot(x, 3).update(who='family')))
        self.assertIn('无声镜头有 5 个', self.wrong(lambda x: [shot(x, n).update(say=[dict(pause=1)]) for n in (7, 8, 9, 10)]))
        self.assertIn('不能念', self.wrong(lambda x: shot(x).update(say=['*sighs* Hello'])))
        self.assertIn('3 个家人', self.wrong(lambda x: [s.update(who='dad') for s in scripts.shots(x) if s['who'] != 'family']))
        self.assertIn('scene 要和点子一致', self.wrong(lambda x: None, want=dict(idea(1), scene='beach')))
        self.assertIn('缺少 why_funny', self.wrong(lambda x: x.pop('why_funny')))

    def test_duplicates(self):
        scripts.keep('OLD', script(1), 'x', status='dropped')
        self.assertIn('剧本库 OLD雷同', self.wrong(lambda x: None))
        self.assertEqual(scripts.problems(script(1), DAY, own='OLD'), [])
        self.assertEqual(scripts.problems(script(2), DAY), [])
        x = script(2)
        scripts.shots(x)[0]['say'] = scripts.shots(script(1))[0]['say']  # one line alone is no copy
        self.assertEqual(scripts.problems(x, DAY), [])
        self.assertIn('今天的 i2雷同', '；'.join(scripts.problems(script(3), DAY, others=[('今天的 i2', script(3, title='New'))])))
        self.assertIn('语言点（point-1）相同', '；'.join(scripts.problems(script(4, point_id='point-1'), DAY)))

    def test_a_day_made_again_is_no_copy_of_itself(self):
        scripts.keep(f'{DAY}-i1', script(1), 'x')
        self.assertEqual(scripts.problems(script(1), DAY, own=DAY), [])
        self.assertIn('雷同', '；'.join(scripts.problems(script(1), DAY + '-t1', own=DAY + '-t1')))

    def test_rest_between_episodes(self):
        for n in range(1, 6):
            scripts.keep(f'E-{n}', script(n), 'x', status='used', day=f'2026-12-{n + 20}')
        why = lambda **k: '；'.join(scripts.rested(script(30, **dict(dict(kind='school', twist_kind='swap', scene='beach'), **k)), DAY))
        self.assertEqual(why(), '')
        self.assertIn('场景', why(scene=script(5)['scene']))
        self.assertEqual(why(scene=script(4)['scene']), '')  # a home comes back soon
        self.assertIn('笑点类型', why(kind=script(4)['kind']))
        self.assertEqual(why(kind=script(3)['kind']), '')
        self.assertIn('语言点', why(point_id='point-1'))  # never again

    def test_leads_take_turns(self):
        seen = []
        for n in range(1, 9):
            day = f'2027-01-{n:02d}'
            seen.append(scripts.lead_for(day))
            scripts.keep(f'L{n}', script(n, lead=seen[-1]), 'x', status='used', day=day)
        self.assertEqual(seen, FAMILY * 2)

    def test_story_goes_on(self):
        self.assertIn('第一批故事', tasks.before(DAY))
        for n, day in ((3, '2027-01-02'), (4, '2027-01-03'), (6, '2027-01-04')):
            scripts.keep(f'E-{n}', script(n), 'x', status='used', day=day)
        t = scripts.story(DAY)
        self.assertEqual((scripts.number(DAY), t['threads']['barry']['so_far'], t['threads']['dumplings']['so_far']), (4, ['变化3', '变化6'], ['还没有开始，观众还不知道']))
        text = tasks.write(DAY, core.config(), idea(1), [])
        self.assertTrue(all(w in text for w in ('第 3 集', '变化6', '陈一乐', '13 岁', '不出镜')))

    def test_script_overtaken_by_the_story(self):
        scripts.keep('OLD', script(3), 'x'), scripts.keep('FREE', script(4), 'x')
        self.assertFalse(scripts.outdated(scripts.entry('OLD')))
        scripts.keep('NEW', script(6), 'x', status='used', day='2099-01-01')
        self.assertEqual([scripts.outdated(scripts.entry(k)) for k in ('OLD', 'FREE')], [True, False])

    def test_another_choice_frees_the_first(self):
        scripts.keep('AAA', script(1), 'x'), scripts.keep('BBB', script(2), 'x')
        joke.choose(DAY, 'AAA'), joke.choose(DAY, 'BBB')
        self.assertEqual((scripts.entry('AAA')['status'], scripts.entry('BBB')['status']), ('ready', 'used'))
        self.assertRaises(ValueError, scripts.entry, '../day')


class Roles(Base):
    def test_ideas(self):
        core.put(DAY, 'trends.json', TREND)
        check = lambda rows: '；'.join(core.put(DAY, 'ideas.json', dict(ideas=rows)) or tasks.ideas_problems(DAY, core.config(), 'dad'))
        good = [idea(n) for n in range(1, 4)]
        self.assertEqual(check(good), '')
        self.assertIn('i1–i3', check(good[:2]))
        self.assertIn('不同', check([dict(x, point_id='same') for x in good]))
        self.assertIn('scene 至少', check([dict(x, scene='cafe') for x in good]))
        self.assertIn('lead 只能是 dad', check([dict(x, lead='leo') for x in good]))
        self.assertIn('推进剧情线', check([dict(x, thread='') for x in good]))
        self.assertIn('thread 只能', check([dict(x, thread='romance') for x in good]))
        self.assertIn('最多 1 个在家里', check([dict(good[0], scene='kitchen'), dict(good[1], scene='dining'), good[2]]))
        mine = lambda x, day=DAY + '-p1': '；'.join(core.put(day, 'ideas.json', dict(ideas=[x])) or tasks.ideas_problems(day, core.config(), 'dad', 'x'))
        self.assertEqual(mine(dict(good[0], lead='leo', topics=[])), '')
        scripts.keep('E', script(1), 'x', status='used', day='2027-01-04')
        self.assertIn('刚用过', check(good))
        self.assertIn('用过', mine(good[0]))  # the same point never comes twice
        self.assertEqual(mine(dict(good[0], point_id='new-point')), '')  # but the place may: it waits in the library

    def test_board(self):
        core.put(DAY, 'script.json', script(1))
        def check(change):
            b = board(script(1))
            change(b)
            core.put(DAY, 'board.json', b)
            return '；'.join(tasks.board_problems(DAY))
        one = lambda n=0, **k: check(lambda b: b['shots'][n].update(k))
        self.assertEqual(check(lambda b: None), '')
        self.assertIn('按顺序', check(lambda b: b['shots'].pop()))
        self.assertIn('sides 要写', check(lambda b: b['sides'].pop('dad')))
        self.assertIn('也有人朝右', check(lambda b: b.update(sides={k: 'left' for k in b['sides']})))
        self.assertIn('会被画出来', one(face='a smile at someone outside the picture'))
        self.assertIn('会被画出来', one(motion='He smiles at his mother slowly.'))
        self.assertIn('英文', one(face='微笑，眉毛抬得很高很高很高，眼睛睁得很大很大，嘴角上扬'))
        self.assertIn('全家同框', one(5, size='close-up'))
        self.assertIn('嘴要闭着', one(5, face='All four stare with their mouths wide open.'))
        self.assertEqual(one(0, face='a surprised face with the mouth slightly open'), '')  # somebody who speaks may
        self.assertIn('最多 4 个', check(lambda b: [x.update(look='camera') for x in b['shots']]))
        self.assertIn('两种 size', check(lambda b: [x.update(size='close-up') for x in b['shots'] if x['size'] != 'family']))

    def test_verdicts(self):
        check = lambda v, name='keycheck', where=('s01', 's03'): '；'.join(core.put(DAY, f'verdicts/{name}.json', v) or tasks.verdict_problems(DAY, name, where))
        self.assertEqual((check(OK), check(revise())), ('', ''))
        self.assertIn('没有时判 pass', check(dict(OK, verdict='revise')))
        self.assertIn('没有时判 pass', check(dict(revise(), verdict='pass')))
        self.assertIn('镜头编号', check(revise('everywhere')))
        self.assertIn('至少 3 个', check(dict(OK, searched=['a']), 'facts-i1', None))

    def test_posts(self):
        check = lambda **k: '；'.join(core.put(DAY, 'posts.json', {**copy.deepcopy(POSTS), **k}) or tasks.posts_problems(DAY))
        self.assertEqual(check(), '')
        self.assertIn('full episode', check(youtube=dict(POSTS['youtube'], text=POSTS['youtube']['text'] + ' Full episode on this channel')))
        self.assertIn('OzAtlas', check(youtube=dict(POSTS['youtube'], text=POSTS['youtube']['text'] + ' OzAtlas')))
        self.assertIn('AI-generated', check(youtube=dict(POSTS['youtube'], text='Yeah Nah, Mum, Episode 1. Who decides dinner at your place?')))
        self.assertIn('PL&RS', check(social=dict(text='Who decides dinner at your place? AI-generated people and voices')))

    def test_every_role_and_step(self):
        ids = [r['id'] for r in core.config()['roles']]
        self.assertEqual(ids, [f'J{n}' for n in range(1, 13)])
        self.assertLessEqual({x[2] for x in joke.STEPS} - {'Phil', '程序'}, set(ids))
        for r in core.config()['roles']:
            self.assertIn(r['name'], tasks.head(r, core.config(), DAY))

    def test_ordinary_words_are_no_keys(self):
        self.assertIn('ris%6b-', core.harmless('https://a.example/ris' + 'k-assessment-for-dating-apps'))
        self.assertNotIn('sk-', core.harmless('a task-oriented desk-based risk-averse person'))
        real = 's' + 'k-' + 'aB3xK9mQ2pL7vR4tY8wZ1n'
        self.assertIn(real, core.harmless('key ' + real))  # still stops in agent_cli


class Tube:
    """YouTube as far as publish.py uses it."""
    def __init__(self):
        self.videos, self.lose, self.refuse, self.writes = [], False, False, 0

    def __call__(self, method, url, headers, data=None):
        ok = lambda x, h={}: (200, h, json.dumps(x).encode())
        if 'oauth2' in url:
            return ok(dict(access_token='t'))
        if '/channels' in url:
            return ok(dict(items=[dict(id='UC1', snippet=dict(title='PL&RS'), contentDetails=dict(relatedPlaylists=dict(uploads='UU1')))]))
        if '/playlistItems' in url:
            return ok(dict(items=[dict(snippet=dict(title=v['snippet']['title'], publishedAt=datetime.now(timezone.utc).isoformat(), resourceId=dict(videoId=v['id']))) for v in self.videos]))
        if '/upload/' not in url and method == 'GET':
            return ok(dict(items=self.videos))
        if '/upload/' not in url:
            self.writes += 1
            x = json.loads(data)
            next(v for v in self.videos if v['id'] == x['id'])['status'] = x['status']
            return ok(x)
        if method == 'POST':
            if self.refuse:
                return 403, {}, json.dumps(dict(error=dict(errors=[dict(reason='quotaExceeded')]))).encode()
            self.body = json.loads(data)
            return ok({}, dict(location='https://www.googleapis.com/upload/x'))
        if data:
            self.videos.append(dict(self.body, id=f'video{len(self.videos):06d}'))
        if self.lose:
            raise ConnectionError()
        return ok(dict(id=self.videos[-1]['id']))


class Web:
    """GitHub and Socialync as far as the shared programs use them."""
    def __init__(self):
        self.files, self.posts, self.gone, self.commits, self.state, self.off, self.blobs = {'README.md': b'course', 'joke/old.py': b'old', 'news/a.py': b'a'}, [], [], 0, 'scheduled', (), {}

    def __call__(self, method, url, body, data, headers):
        ok = lambda x: (200, json.dumps(x).encode())
        path = url.split('?')[0]
        if 'socialync' in url or 'upload.example' in url:
            if '/connections' in url:
                return ok(dict(data=[dict(platform=p, status='expired' if p in self.off else 'connected', profileId='P-' + p) for p in ('tiktok', 'instagram', 'facebook', 'twitter')]))
            if path.endswith('/media'):
                return ok(dict(id='u1', files=[dict(uploadUrl='https://upload.example/1')]))
            if path.endswith('/finalize'):
                return ok(dict(mediaId='m1'))
            if path.endswith('/posts'):
                self.posts.append(body)
                return ok(dict(id=f'p{len(self.posts)}', status='scheduled'))
            if method == 'DELETE':
                self.gone.append(path.split('/')[-1])
                return ok({})
            return ok(dict(status=self.state, error='no') if 'posts' in path else {})
        if '/git/ref/' in url:
            return ok(dict(object=dict(sha='c0')))
        if '/git/commits' in url:
            if method == 'POST':
                self.files = {k: v for k, v in {**self.files, **self.next}.items() if k not in self.out}
                self.commits += 1
            return ok(dict(sha='c1', tree=dict(sha='t0')))
        if '/git/trees' in url:
            if method == 'POST':
                self.next = {x['path']: x['content'].encode() if 'content' in x else self.blobs[x['sha']] for x in body['tree'] if x.get('content') is not None or x.get('sha')}
                self.out = [x['path'] for x in body['tree'] if x.get('sha', 1) is None]
                return ok(dict(sha='t1'))
            return ok(dict(tree=[dict(path=p, type='blob', sha=publisher.blob_sha(d), size=len(d)) for p, d in self.files.items()]))
        if '/git/blobs' in url:
            if method == 'GET':
                return ok(dict(content=base64.b64encode(next(d for d in self.files.values() if publisher.blob_sha(d) == path.split('/')[-1])).decode()))
            d = base64.b64decode(body['content'])
            self.blobs[publisher.blob_sha(d)] = d
            return ok(dict(sha=publisher.blob_sha(d)))
        return ok({}) if method == 'PATCH' else ok(dict(permissions=dict(push=True), default_branch='main'))


class Publishing(Asking):
    """Every rule of publishing with simulated platforms; nothing leaves this computer."""
    EVERY = ['youtube', 'tiktok', 'instagram', 'facebook', 'x']

    def setUp(self):
        super().setUp()
        self.tube, self.web = Tube(), Web()
        for where, name, what in ((youtube, 'SEND', self.tube), (publisher, 'TRANSPORT', self.web)):
            p = mock.patch.object(where, name, what)
            p.start()
            self.addCleanup(p.stop)
        (core.HOME / 'options.json').unlink(missing_ok=True)
        core.save_options(profile='prof1', accounts={k: 'P-' + ('twitter' if k == 'x' else k) for k in publish.SOCIAL})
        self.ready()

    def ready(self, day=DAY):
        joke.create(day)
        d = core.folder(day)
        (d / 'film.mp4').write_bytes(b'film of ' + day.encode())
        core.put(day, 'posts.json', POSTS), core.put(day, 'report.json', dict(seconds=70, sha256=core.sha(d / 'film.mp4'))), core.put(day, 'script.json', script(1))
        with core.edit(day) as r:
            r.update(status='WAITING', choice='i1')
            for x in r['steps'].values():
                x['status'] = 'done'

    def later(self, **k):
        return (datetime.now() + timedelta(**(k or dict(hours=3)))).strftime('%Y-%m-%dT%H:%M')

    def go_out(self, channels, at=None):
        self.good('approve', day=DAY, channels=channels, at=at)
        self.assertEqual(self.started[-1], ('run', DAY))
        return publish.run(DAY)

    def test_all_platforms_at_once(self):
        self.assertEqual(self.go_out(self.EVERY), 'SCHEDULED')
        v, p = self.tube.videos, self.web.posts
        self.assertEqual((len(v), v[0]['snippet']['categoryId'], v[0]['status']['privacyStatus'], v[0]['status']['containsSyntheticMedia'], v[0]['status']['selfDeclaredMadeForKids']), (1, '23', 'public', True, False))
        self.assertEqual([sorted(x['platforms']) for x in p], [['facebook', 'instagram', 'tiktok', 'twitter']])  # one post for all of them
        self.assertEqual(core.load(DAY)['status'], 'SCHEDULED')
        publish.run(DAY)  # once more: nothing twice
        self.assertEqual((len(self.tube.videos), len(self.web.posts)), (1, 1))
        self.web.state = 'published'
        self.assertEqual(publish.look(DAY), 'PUBLISHED')
        x = self.good('day', day=DAY)
        self.assertEqual((x['plan']['url'], x['redo'], set(x['plan']['state'].values())), ('https://www.youtube.com/shorts/video000000', {}, {'ONLINE'}))
        self.assertFalse([f for f in self.web.files if 'docs' in f])  # never the website

    def test_only_the_platforms_he_ticked_at_the_time_he_chose(self):
        at = self.later()
        self.assertEqual(self.go_out(['youtube', 'tiktok'], at), 'SCHEDULED')
        when = publish.zulu(at)
        self.assertEqual((self.tube.videos[0]['status'].get('publishAt'), self.tube.videos[0]['status']['privacyStatus'], [(x['platforms'], x['scheduledAt']) for x in self.web.posts]), (when, 'private', [(['tiktok'], when)]))
        self.assertEqual((core.options()['channels'], publish.waiting()), (['youtube', 'tiktok'], []))

    def test_what_is_refused(self):
        no = lambda **q: self.ask('approve', **dict(dict(day=DAY, channels=['youtube']), **q)).get('error') or ''
        self.assertIn('至少勾选', no(channels=[]))
        self.assertIn('至少勾选', no(channels=['website']))
        self.assertIn('分钟以后', no(at=self.later(minutes=3)))
        self.assertIn('分钟以后', no(at=self.later(days=40)))
        self.assertIn('请选择', no(at='tomorrow'))
        core.put(DAY, 'report.json', dict(core.get(DAY, 'report.json'), seconds=150))
        self.assertIn('X 最长', no(channels=['x']))
        (core.folder(DAY) / 'film.mp4').write_bytes(b'another')
        self.assertIn('版本不同', no())
        self.ready(DAY + '-t1')
        self.assertIn('不会发布', no(day=DAY + '-t1'))
        self.assertIsNone(self.good('day', day=DAY + '-t1')['channels'])
        core.save_options(profile='')
        self.assertIn('读取账号', no(channels=['tiktok']))
        self.assertEqual((self.tube.videos, self.web.posts, core.load(DAY)['status'], self.started), ([], [], 'WAITING', []))
        self.assertRaises(ValueError, publish.run, DAY)  # not without his approval

    def test_one_platform_fails_and_is_sent_again_alone(self):
        self.web.off = ('instagram',)
        self.assertEqual(self.go_out(self.EVERY), 'APPROVED')
        self.assertIn('Instagram', core.load(DAY)['error'])
        self.web.off = ()
        self.assertEqual(self.good('state')['days'][0]['plan']['state']['instagram'], 'FAILED')
        self.assertIn('没有这个平台', self.ask('resend', day=DAY, channel='website')['error'])
        self.good('resend', day=DAY, channel='instagram')
        self.assertEqual(self.started[-1], ('run', DAY, 'instagram'))
        self.assertEqual(publish.run(DAY, 'facebook'), 'APPROVED')  # that one is there already: nothing is sent
        self.assertEqual(publish.run(DAY, 'instagram'), 'SCHEDULED')
        self.assertEqual(([x['platforms'] for x in self.web.posts][1], len(self.tube.videos)), (['instagram'], 1))

    def test_upload_whose_answer_was_lost_is_not_repeated(self):
        self.tube.lose = True
        self.assertEqual(self.go_out(['youtube']), 'APPROVED')
        n = len(self.tube.videos)
        self.tube.videos = self.tube.videos[:1]
        self.tube.lose = False
        self.assertEqual((publish.run(DAY), len(self.tube.videos), n), ('SCHEDULED', 1, 1))

    def test_he_takes_it_back_and_approves_again(self):
        self.go_out(['youtube', 'tiktok'], self.later())
        self.good('recall', day=DAY)
        self.assertEqual((self.web.gone, core.load(DAY)['status'], self.tube.videos[0]['status'].get('publishAt'), self.tube.videos[0]['status']['privacyStatus']), (['p1'], 'WAITING', None, 'private'))
        self.assertIsNotNone(self.good('day', day=DAY)['channels'])
        self.assertEqual(self.go_out(['youtube', 'tiktok']), 'SCHEDULED')
        self.assertEqual((len(self.tube.videos), self.tube.videos[0]['status']['privacyStatus'], len(self.web.posts)), (1, 'public', 2))
        self.assertIn('不能撤回', self.ask('recall', day=DAY)['error'])

    def test_a_post_that_socialync_could_not_send_is_told(self):
        self.go_out(['tiktok'])
        self.web.state = 'failed'
        publish.look(DAY)
        self.assertIn('TikTok', core.load(DAY)['error'])
        publish.run(DAY)
        self.assertEqual(len(self.web.posts), 1)  # never doubled by the program

    def test_programs_in_the_course_repository(self):
        self.assertIn('error', publish.sync_repo())  # the tests have no real repository
        with mock.patch.object(publish, 'real', lambda: True):
            r = publish.sync_repo()
            self.assertIsNone(r['error'])
            self.assertEqual([self.web.commits, (again := publish.sync_repo())['error'], again['changed'], self.web.commits], [1, None, 0, 1])
        mine = {f for f in self.web.files if f.startswith('joke/')}
        self.assertTrue({'joke/engine/joke.py', 'joke/config/series.json', 'joke/app/app.js', 'joke/设计方案.md'} <= mine)
        self.assertFalse([f for f in mine - {'joke/old.py'} if re.search(r'\.(png|wav|mp4|exe)$|options|library|days|cast|old\.py', f)])
        self.assertEqual((self.web.files['README.md'], self.web.files['news/a.py']), (b'course', b'a'))  # nothing else is touched


class Sound(unittest.TestCase):
    def test_who_speaks_which_sentence(self):
        """Only what changed is spoken again; the time of every sentence is right; Mandarin keeps both texts."""
        day, asked = TMP / 'home/say', []
        shutil.rmtree(day, ignore_errors=True)
        def speak(items, work, stop, seed):
            for text, lang, who, path in items:
                asked.append((text, lang, who, seed))
                film.media.save_wav(path, np.concatenate([np.zeros(2400), .3 * np.sin(np.arange(round(.05 * len(text) * 24000)) / 9)]).astype('float32'))
        x = copy.deepcopy(FIRST)
        with mock.patch.object(film.voices, 'speak', speak):
            t = film.voice(x, day)
            n = len(asked)
            self.assertEqual(n, len({a[:3] for a in asked}))
            self.assertIn(('随便。', 'zh', 'mum', 20), asked)
            rows = {s['id']: s for s in t['shots']}
            self.assertEqual((rows['s02']['lines'][0][2], rows['s02']['zh'], rows['s06']['lines'], rows['s09']['who']), ('Anything is fine.', {'0': '随便。'}, [], 'family'))
            self.assertAlmostEqual(t['seconds'], sum(s['seconds'] for s in t['shots']), places=2)
            self.assertTrue(all(round(s['seconds'] * 25, 3) == round(s['seconds'] * 25) for s in t['shots']))
            scripts.shots(x)[3]['say'][0] = 'Leo, please no.'
            film.voice(x, day)
            self.assertEqual([a[0] for a in asked[n:]], ['Leo, please no.'])
            film.voice(x, day, {'s04-0': 1})
            self.assertEqual(asked[-1], ('Leo, please no.', 'en', 'ethan', 30))

    def test_subtitle_that_does_not_give_the_joke_away(self):
        text = 'Translation: we will never meet again.'
        core.put(DAY, 'timing.json', dict(shots=[dict(id='s02', lines=[[.1, 2.6, text], [2.7, 3.2, 'No way.']])]))
        rows = tasks.cuttable(DAY)
        self.assertEqual([(x['shot'], x['line'], x['text']) for x in rows], [('s02', 0, text)])
        def bad(*parts, line=0):
            core.put(DAY, 'edit.json', dict(cuts=[dict(shot='s02', line=line, parts=list(parts))]))
            return tasks.cut_problems(DAY, rows)
        self.assertEqual(bad('Translation:', 'we will never meet again.'), [])
        for parts in (('Translation:', 'we will never meet.'), (text,), ('Translation: we will never meet', 'again.')):
            self.assertTrue(bad(*parts), parts)
        self.assertTrue(bad('No', 'way.', line=1))
        cues = film.cut([.1, 2.6, text], ['Translation:', 'we will never meet again.'])
        self.assertEqual((cues[0][0], round(cues[-1][1], 3), cues[0][1]), (.1, 2.6, cues[1][0]))

    def test_rising_end(self):
        t = np.arange(24000) / 24000
        x = sum(np.sin(2 * np.pi * 170 * k * t) / k for k in range(1, 8)).astype('float32') * .2
        y = film.rising(x, 8)
        f = [v for v in film.pitch(y) if v]
        self.assertEqual(len(y), len(x))
        self.assertAlmostEqual(f[5], 170, delta=6)
        self.assertGreater(max(f[-15:]), 215)

    def test_subtitles_fit(self):
        c = core.config()['subtitle']
        for text in ('Hi!', 'We should totally hang out sometime!', "It means I love you, I'm sorry,", 'I translate polite English into English.'):
            w, h = film.label(TMP / 'x.png', text, c['size'], c['width'], c['stroke'])
            self.assertLessEqual(w, c['width'] + 8)
            self.assertLessEqual(h, c['bottom'] - c['top'])
        self.assertRaises(film.media.Failed, film.label, TMP / 'x.png', 'Extraordinarily ' * 8, c['size'], c['width'], c['stroke'])

    def test_still_and_misheard(self):
        timing = dict(shots=[dict(id='s01', start=0, seconds=3, lines=[[.3, 1, 'Hello there my friend']]), dict(id='s02', start=3, seconds=3, lines=[[1.5, 2.8, 'I am fine']])])
        text = lambda a, d: f'freeze_start: {a}\nfreeze_duration: {d}\n'
        self.assertEqual((film.frozen(text(.2, 1), timing), film.frozen(text(3, 1.4), timing), film.frozen(text(4.5, 1), timing)), (['s01'], [], ['s02']))
        rows = dict(a=('s01', 0, 'Hello there my friend', 'Hello there my friend'), b=('s02', 0, 'I am fine today', 'I am fine today'))
        self.assertEqual([b['shot'] for b in film.misheard(dict(a=dict(text='hello there, my friend'), b=dict(text='banana')), rows, 'en')], ['s02'])
        self.assertEqual(film.misheard(dict(a=dict(text='24 plates?')), dict(a=('s01', 0, 'Twenty-four plates?', 'Twenty-four plates?')), 'en'), [])
        self.assertEqual([voices.spelled(n) for n in (0, 13, 80, 101, 2350)], ['zero', 'thirteen', 'eighty', 'one hundred one', 'two thousand three hundred fifty'])
        self.assertEqual(film.misheard(dict(a=dict(text='May.')), dict(a=('s02', 0, 'Mei.', 'Mei.')), 'en'), [])
        self.assertEqual(film.misheard(dict(a=dict(text='隋便。')), dict(a=('s02', 0, 'Anything is fine.', '随便。')), 'zh'), [])  # another character of the same sound

    def test_mandarin_stands_above_its_translation(self):
        c = core.config()['subtitle']
        a = film.label(TMP / 'x.png', 'Anything is fine.', c['size'], c['width'], c['stroke'])
        b = film.label(TMP / 'x.png', 'Anything is fine.', c['size'], c['width'], c['stroke'], zh='随便。')
        self.assertGreater(b[1], a[1] + 40)
        w, h = film.label(TMP / 'x.png', 'Please take your warm jacket to school.', c['size'], c['width'], c['stroke'], zh='出门前记得带上那件厚外套好不好啊')
        self.assertTrue(w <= c['width'] + 8 and h <= c['bottom'] - c['top'] + 90, (w, h))


if __name__ == '__main__':
    try:
        unittest.main(verbosity=1)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
