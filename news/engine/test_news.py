"""Tests without network, AI or real accounts: python -I -B -X utf8 test_news.py"""
import os, sys, json, tempfile, shutil, unittest, wave, hashlib, base64, copy
from pathlib import Path
HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix='ainews-'))
(TMP / 'root/00_Platform/07_System_Configuration').mkdir(parents=True)
shutil.copy(HERE.parents[1] / '00_Platform/07_System_Configuration/agents.json', TMP / 'root/00_Platform/07_System_Configuration/agents.json')
os.environ.update(AIWF_ROOT=str(TMP / 'root'), AINEWS_HOME=str(TMP / 'home'), AIWF_NOSPAWN='1')  # another root: the real connections refuse to work
sys.path.insert(0, str(HERE))
import numpy as np
import core, news, publish, publisher, youtube, gitsync, keys, tasks, analyse, myvoice, clone, news_ui
from datetime import datetime, timedelta, timezone
DAY = '2027-01-05'
SECRETS = dict(youtube=json.dumps(dict(id='c', secret='s', refresh='r', scopes=[], channel=dict(id='UC1', title='PL&RS'))), social='social-' * 3, github='github-' * 3, research='research-' * 3)
keys.secret = lambda k: SECRETS[k] if k in SECRETS else (_ for _ in ()).throw(ValueError('尚未绑定'))
keys.bound = lambda k: k in SECRETS
youtube.WAIT = lambda s: None
two = lambda a, b: dict(en=a, zh=b)


def event(n):
    return dict(id=f'e{n}', candidates=[f'c0{n}'], title=two(f'Event {n} <script>alert(1)</script>', f'大事 {n}'), summary=two('S.', '摘要。'), why=two('W.', '原因。'), category='security', impact=dict(scope=3, duration=3, irreversible=3),
                place=dict(en='Havana', zh='哈瓦那', lat=23.1, lon=-82.4, countries=['CU']), actors=[two('Cuba', '古巴')], footage=['Havana'], search=two('x', 'y'))


def analysis(n):
    s = ['https://a.example/x?a=1&b=2', 'https://b.example/y']
    return dict(id=f'e{n}', facts=[dict(two('F', '事实'), sources=s, status='confirmed') for _ in range(4)], disputes=[], background=two('B', '背景'), causes=dict(direct=[dict(two('C', '因'), sources=s)], deep=[dict(two('D', '因'), sources=s)]),
                effects=[dict(two('E', '果'), field='economy')], forecasts=[dict(two('P', '预测'), field=f, until='2027-06-01', probability=40, basis=two('b', '依据'), signals=two('s', '观察'), against=two('a', '反')) for f in ('economy', 'politics')])


def make_day(day=DAY, short=100.0):
    shutil.rmtree(core.folder(day), ignore_errors=True)
    news.create(day)
    ev = [event(n) for n in range(1, 6)]
    core.put(day, 'collect.json', dict(end='2027-01-05T00:00:00+00:00'))
    core.put(day, 'candidates.json', [dict(id=f'c0{n}', outlets=5, countries=3, continents=['EU'], reports=6, speed=1, social=[], close=[], samples=[]) for n in range(1, 7)])
    core.put(day, 'events.json', dict(events=ev))
    for n in range(1, 6):
        core.put(day, f'analysis/e{n}.json', analysis(n))
    core.put(day, 'metrics.json', dict(events=[dict(id=e['id'], title=e['title'], outlets=5, countries=dict(CU=5), continents=dict(NA=5), influence=3, social={}, trend=dict(hours=[0] * 23 + [4], state='rising')) for e in ev],
                                       network=dict(nodes=[dict(id='a:cuba', kind='actor', name=two('Cuba', '古巴'), influence=9)], ties=[], groups=[])))
    core.put(day, 'assets.json', [dict(id='a01', kind='image', name='Pic', author='Ann <b>', license='CC0', page='https://commons.wikimedia.org/x', fresh=False)])
    post = lambda t: dict(title=t, text='Text <b>', tags=['news'])
    core.put(day, 'film.json', dict(full=[dict(visuals=[dict(type='image', asset='a01')])], short=[dict(visuals=[])], posts={k: two(post(f'{k} English'), post(f'{k} 中文')) for k in ('full', 'short')}))
    shots = [dict(event=None, start=0)] + [dict(event=f'e{n}', start=n * 30.0) for n in range(1, 6)]
    core.put(day, 'timing.json', dict(shots={k: shots for k in publish.FILMS}, seconds={}))
    check = {}
    for k in publish.FILMS:
        p = core.folder(day) / f'video/{k}.mp4'
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(k.encode() * 50)
        check[k] = dict(seconds=short if 'short' in k else 400, sha256=core.sha(p))
    core.put(day, 'check.json', check)
    with core.edit(day) as r:
        r['status'] = 'WAITING'
        for x in r['steps'].values():
            x['status'] = 'done'


class Tube:
    """YouTube as far as publish.py uses it."""
    def __init__(self):
        self.videos, self.lose, self.refuse = [], 0, False

    def __call__(self, method, url, headers, data=None):
        ok = lambda x, h={}: (200, h, json.dumps(x).encode())
        if 'oauth2' in url:
            return ok(dict(access_token='t'))
        if '/channels' in url:
            return ok(dict(items=[dict(id='UC1', snippet=dict(title='PL&RS'), contentDetails=dict(relatedPlaylists=dict(uploads='UU1')))]))
        if '/playlistItems' in url:
            return ok(dict(items=[dict(snippet=dict(title=v['snippet']['title'], publishedAt=datetime.now(timezone.utc).isoformat(), resourceId=dict(videoId=v['id']))) for v in self.videos]))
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
        self.files, self.blobs, self.posts, self.commits = {'index.html': b'home', 'news/2027-01-01/index.html': b'old day'}, {}, [], 0

    def __call__(self, method, url, body, data, headers):
        ok = lambda x: (200, json.dumps(x).encode())
        path = url.split('?')[0]
        if 'socialync' in url or 'upload.example' in url:
            if '/connections' in url:
                return ok(dict(data=[dict(platform=p, status='connected', profileId='P-' + p) for p in ('tiktok', 'instagram', 'facebook', 'twitter')]))
            if path.endswith('/media'):
                return ok(dict(id='u1', files=[dict(uploadUrl='https://upload.example/1')]))
            if path.endswith('/finalize'):
                return ok(dict(mediaId='m1'))
            if path.endswith('/posts'):
                self.posts.append(body)
                return ok(dict(id=f'p{len(self.posts)}', status='scheduled'))
            return ok({})
        if '/git/ref/' in url:
            return ok(dict(object=dict(sha='c0')))
        if '/git/commits' in url:
            if method == 'POST':
                self.files.update(self.next)
                self.commits += 1
            return ok(dict(sha='c1', tree=dict(sha='t0')))
        if '/git/trees' in url:
            if method == 'POST':
                self.next = {x['path']: x['content'].encode() if 'content' in x else self.blobs[x['sha']] for x in body['tree'] if x.get('content') is not None or x.get('sha')}
                self.gone = [x['path'] for x in body['tree'] if x.get('sha', 1) is None]
                return ok(dict(sha='t1'))
            return ok(dict(tree=[dict(path=p, type='blob', sha=publisher.blob_sha(d), size=len(d)) for p, d in self.files.items()]))
        if '/git/blobs' in url:
            if method == 'POST':
                d = base64.b64decode(body['content'])
                self.blobs[publisher.blob_sha(d)] = d
                return ok(dict(sha=publisher.blob_sha(d)))
            return ok(dict(content=base64.b64encode(next(d for d in self.files.values() if publisher.blob_sha(d) == path.split('/')[-1])).decode()))
        if method == 'PATCH':
            return ok({})
        return ok(dict(permissions=dict(push=True), default_branch='main'))


class Publishing(unittest.TestCase):
    def setUp(self):
        self.tube, self.web = Tube(), Web()
        youtube.SEND, publisher.TRANSPORT = self.tube, self.web
        for f in ('published.json', 'options.json'):
            (core.HOME / f).unlink(missing_ok=True)
        core.save_options(profile='prof1', accounts={k: 'P-' + ('twitter' if k == 'x' else k) for k in ('tiktok', 'instagram', 'facebook', 'x')})
        make_day()

    def go(self, *channels):
        publish.approve(DAY, channels)
        return publish.run(DAY)

    def test_everything_goes_out_once(self):
        self.assertEqual(self.go('youtube', 'website', 'tiktok', 'instagram', 'facebook'), 'PUBLISHED')
        self.assertEqual([v['snippet']['defaultLanguage'] for v in self.tube.videos], ['en', 'zh-Hans', 'en', 'zh-Hans'])
        for v in self.tube.videos:
            s = v['snippet']
            self.assertEqual((s['categoryId'], v['status']['privacyStatus'], v['status']['containsSyntheticMedia']), ('25', 'public', True))
            self.assertLessEqual(len(s['description'].encode()), 5000)
            self.assertNotRegex(s['description'] + s['title'], '[<>]')
            self.assertIn('ozatlas.github.io/', s['description'])
        self.assertIn('0:30 Event 1', self.tube.videos[0]['snippet']['description'])
        self.assertEqual([(sorted(p['platforms']), p['mediaId']) for p in self.web.posts], [(['facebook', 'instagram', 'tiktok'], 'm1')] * 2)
        self.assertEqual(publish.run(DAY), 'PUBLISHED')
        self.assertEqual((len(self.tube.videos), len(self.web.posts), self.web.commits), (4, 2, 1))

    def test_cleared_when_all_is_online(self):
        d = core.folder(DAY)

        def fill():
            for p in ('raw/a.src', 'work/b.mp4', 'voice/c.wav', 'items.json', 'vectors.npy', 'import/own.mp4'):
                (d / p).parent.mkdir(exist_ok=True)
                (d / p).write_bytes(b'[]')
        fill()
        self.tube.refuse = True
        self.go('youtube', 'tiktok')
        self.assertFalse(publish.clear(DAY))
        self.assertTrue((d / 'raw/a.src').is_file())
        self.tube.refuse = False
        publish.finish(DAY, 0, 1)
        plan = core.get(DAY, 'publish.json')
        self.assertEqual(plan['state']['tiktok'] == 'ONLINE', not (d / 'raw').exists())  # nothing goes before the platform has confirmed
        plan['state']['tiktok'] = 'ONLINE'
        core.put(DAY, 'publish.json', plan)
        self.assertTrue(publish.clear(DAY))
        self.assertEqual([x for x in ('raw', 'work', 'voice', 'items.json', 'vectors.npy') if (d / x).exists()], [])
        self.assertEqual(len(list((d / 'video').glob('*.mp4'))), 4)
        self.assertTrue((d / 'import/own.mp4').is_file() and (d / 'analysis/e1.json').is_file() and (d / 'assets.json').is_file())

    def test_pages(self):
        self.go('youtube', 'website')
        en, zh = (self.web.files[f'{p}news/{DAY}/index.html'].decode() for p in ('', 'zh/'))
        for t in (en, zh):
            self.assertNotIn('<script>alert', t)
            self.assertEqual(t.count('youtube-nocookie.com/embed/video'), 2)
            self.assertIn('data-section="news"', t)
            self.assertEqual(t.count('class="nw-event"'), 5)
        self.assertIn('href="https://a.example/x?a=1&amp;b=2"', en)
        self.assertIn(f'href="{DAY}/index.html"', self.web.files['news/index.html'].decode())
        self.assertEqual(self.web.files['news/2027-01-01/index.html'], b'old day')  # a page this program did not make now
        make_day('2027-01-06')
        publish.approve('2027-01-06', ['youtube', 'website'])
        self.assertEqual(publish.run('2027-01-06'), 'PUBLISHED')
        self.assertIn(f'news/{DAY}/index.html', self.web.files)
        self.assertEqual(self.web.gone, [])
        self.assertEqual(self.web.files['news/index.html'].decode().count('class="card"'), 2)

    def test_lost_answer_is_looked_up_not_sent_again(self):
        self.tube.lose = 1
        self.assertEqual(self.go('youtube', 'website'), 'APPROVED')
        self.assertEqual(core.get(DAY, 'publish.json')['state'], dict(youtube='FAILED', website='FAILED'))
        self.tube.lose, self.tube.videos = 0, self.tube.videos[:1]  # it had arrived
        self.assertEqual(publish.run(DAY), 'PUBLISHED')
        self.assertEqual([v['snippet']['title'] for v in self.tube.videos], ['full English', 'full 中文', 'short English', 'short 中文'])

    def test_refused_then_repeated(self):
        self.tube.refuse = True
        self.assertEqual(self.go('youtube'), 'APPROVED')
        self.assertIn('配额', core.load(DAY)['error'])
        self.tube.refuse = False
        self.assertEqual(publish.run(DAY), 'PUBLISHED')
        self.assertEqual(len(self.tube.videos), 4)

    def test_only_what_phil_watched(self):
        p = core.folder(DAY) / 'video/full-en.mp4'
        p.write_bytes(b'other')
        self.assertRaisesRegex(ValueError, '不同', publish.approve, DAY, ['youtube'])
        make_day()
        publish.approve(DAY, ['youtube'])
        p.write_bytes(b'other')
        self.assertEqual(publish.run(DAY), 'APPROVED')
        self.assertFalse(self.tube.videos)

    def test_refusals(self):
        self.assertRaises(ValueError, publish.approve, DAY, [])
        self.assertRaisesRegex(ValueError, 'YouTube', publish.approve, DAY, ['website'])
        make_day(short=160)
        self.assertRaisesRegex(ValueError, '140', publish.approve, DAY, ['youtube', 'x'])
        core.save_options(profile='')
        self.assertRaisesRegex(ValueError, '资料组', publish.approve, DAY, ['tiktok'])
        with core.edit(DAY) as r:
            r['status'] = 'RUNNING'
        self.assertRaises(ValueError, publish.approve, DAY, ['youtube'])
        self.assertRaises(ValueError, publish.run, DAY)

    def test_programs_only(self):
        files = publish.code_files()
        self.assertIn('news/engine/publish.py', files)
        for p in files:
            self.assertNotRegex(p, r'我的声音|days/|options|\.(wav|mp4|exe|safetensors)$|clone/(model|ref|env)')
        r = publish.sync_repo()
        self.assertIsNone(r['error'])
        self.assertIn('index.html', self.web.files)
        self.assertTrue(all(p.startswith('news/') for p in self.web.next))

    def test_real_connections_refuse_here(self):
        self.assertRaises(RuntimeError, publisher._transport, 'GET', 'https://api.github.com', None, None, {})
        self.assertRaises(RuntimeError, youtube._send, 'GET', 'https://www.googleapis.com', {})


class Making(unittest.TestCase):
    def setUp(self):
        make_day()
        with core.edit(DAY) as r:
            r['status'] = 'QUEUED'

    def runner(self, does):
        calls = []

        def invoke(p, text, cwd, **kw):
            calls.append((p, text))
            x = does[min(len(calls), len(does)) - 1]
            if isinstance(x, Exception):
                raise x
            x()
            return dict(usage={}, seconds=1)
        return news.Runner(DAY, invoke), calls

    def test_faulty_work_goes_back_with_the_reasons(self):
        good = core.get(DAY, 'events.json')
        r, calls = self.runner([lambda: core.put(DAY, 'events.json', dict(events=[])), lambda: core.put(DAY, 'events.json', good)])
        r.do_select(print)
        self.assertEqual(len(calls), 2)
        self.assertIn('5–10 件大事', calls[1][1].split('上一次没有通过')[1])

    def test_the_other_platform_goes_on_when_quota_ends(self):
        good = core.get(DAY, 'events.json')
        r, calls = self.runner([news.cli.Limit('x', datetime.now().astimezone() + timedelta(hours=2)), lambda: core.put(DAY, 'events.json', good)])
        self.assertEqual(r.do_select(print)['provider'], 'codex')
        self.assertEqual([p for p, _ in calls], ['claude', 'codex'])

    def test_checker_sends_back_twice_then_phil_decides(self):
        bad = dict(verdict='revise', summary='x', issues=[dict(event='e2', severity='major', where='f', detail='错')])
        r, calls = self.runner([lambda: core.put(DAY, 'verdicts/analysis.json', bad)])
        for n in (1, 2):
            with self.assertRaises(news.Back) as e:
                r.judge('verify', 'analyse', 'analysis', 'p', ['claude'])
            self.assertEqual((e.exception.step, core.load(DAY)['rounds']['verify']), ('analyse', n))
        self.assertEqual(r.notes('analyse', 'e1'), [])
        self.assertEqual(len(r.notes('analyse', 'e2')), 1)
        r.judge('verify', 'analyse', 'analysis', 'p', ['claude'])
        self.assertEqual(core.load(DAY)['open_issues'][0]['detail'], '错')
        bad['issues'][0]['severity'] = 'blocker'
        self.assertRaises(ValueError, r.judge, 'verify', 'analyse', 'analysis', 'p', ['claude'])

    def test_analysis_rules(self):
        cfg, e = core.config(), event(1)
        self.assertEqual(tasks.analyse_problems(DAY, cfg, e), [])
        a = analysis(1)
        a['facts'][0]['sources'] = ['https://www.a.example/1', 'https://a.example/2']
        a['forecasts'][0]['until'] = '2020-01-01'
        core.put(DAY, 'analysis/e1.json', a)
        self.assertEqual(len(tasks.analyse_problems(DAY, cfg, e)), 2)

    def test_window(self):
        ask = lambda **q: news_ui.answer(dict(q, req=1))
        self.assertEqual(ask(cmd='state')['days'][0]['done'], 12)
        self.assertIn('error', ask(cmd='day', day='../../x'))
        self.assertIn('error', ask(cmd='show', what='url', url='file:///c:/x'))
        self.assertIn('error', ask(cmd='autostart', at='25:00'))
        self.assertIn('error', ask(cmd='footage', day=DAY, credit=''))
        r = ask(cmd='redo', day=DAY, step='script', note='短一点')
        self.assertNotIn('error', r)
        s = core.load(DAY)
        self.assertEqual([s['steps'][k]['status'] for k in ('material', 'script', 'check')], ['done', 'pending', 'pending'])
        self.assertEqual(s['feedback']['script'][-1]['text'], '短一点')
        self.assertIn('sites', str(ask(cmd='setup')) + 'sites')

    def test_trend(self):
        end = datetime(2027, 1, 5, tzinfo=timezone.utc)
        t = analyse.trend([end - timedelta(hours=h, minutes=1) for h in (0, 0, 1, 2, 3, 9)], end)
        self.assertEqual((t['state'], t['last6'], t['peak'], sum(t['hours'])), ('rising', 5, 23, 6))


class Voice(unittest.TestCase):
    def record(self, lang, name, parts):
        d = myvoice.BOX / myvoice.SIDES[lang]
        d.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(1)
        a = np.concatenate([np.concatenate([np.sin(np.arange(int(s * 24000)) / 24000 * 2 * np.pi * 180) * 0.3, rng.normal(0, 0.0004, 14400)]) for s in parts])
        with wave.open(str(d / name), 'wb') as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(24000)
            f.writeframes((a * 32767).astype('<i2').tobytes())

    def setUp(self):
        shutil.rmtree(myvoice.BOX, ignore_errors=True)
        myvoice.CLONE, myvoice.HEAR = TMP / 'clone', TMP / 'hear'
        myvoice.installed = lambda: True

    def test_recordings(self):
        self.assertEqual(myvoice.ready(), {})
        self.record('zh', '短.wav', [2])
        self.assertEqual(myvoice.ready(), {})
        self.record('zh', '01.wav', [6, 5])
        (myvoice.BOX / '中文/01.txt').write_bytes('大家好'.encode('gb18030'))
        self.assertEqual(myvoice.ready(), dict(zh='zh', en='zh'))
        r = myvoice.reference('zh')
        self.assertEqual(r['text'], '大家好')
        self.assertTrue(Path(r['path']).is_file())

    def test_long_recording_is_cut_at_a_pause_and_loses_its_text(self):
        self.record('zh', '01.wav', [9, 9, 9, 9, 9])
        (myvoice.BOX / '中文/01.txt').write_text('整段的文字', encoding='utf-8')
        r = myvoice.reference('zh')
        with wave.open(r['path']) as f:
            self.assertLess(f.getnframes() / 24000, 21)
        self.assertEqual(r['text'], '')

    def test_misread_is_told_from_misspelt(self):
        same = lambda a, b, l='zh': myvoice.alike(a, b, l)
        self.assertEqual(same('到2027年3月，概率约为35%', '到二零二七年三月概率约为百分之三十五'), 1)
        self.assertEqual(same('特朗普致函国会', '特朗普至涵国会'), 1)
        self.assertLess(same('停火于周四生效', '停火'), 0.8)
        self.assertGreater(same('A 35 percent chance of 1,200 strikes.', 'A 35% chance of 1200 strikes', 'en'), 0.95)

    def test_public_domain_needs_a_reason(self):
        import material
        ok = lambda cats, about='', lic='Public domain', taken='2026-12-28': material.proven(dict(license=lic, taken=taken, uploaded=taken, about=about, name='x'), cats)
        self.assertTrue(ok('PD US Air Force|Videos of aircraft'))
        self.assertTrue(ok('PD automated', 'CCTV footage from a gym'))
        self.assertTrue(ok('TeleSUR', lic='CC BY 4.0'))
        self.assertFalse(ok('TeleSUR|PD Venezuela official|Media from YouTube'))
        self.assertFalse(ok('PD automated|Fires in Kyiv', 'a reel'))

    def test_no_line_starts_with_punctuation(self):
        import draw
        class F:
            getlength = staticmethod(len)
        self.assertEqual(draw.wrap('上涨3.7%。', F, 6), ['上涨', '3.7%。'])

    def test_pace(self):
        self.assertAlmostEqual(clone.weight('停火延长到2027年', 'zh'), 10)
        self.assertGreater(clone.weight('In 2027', 'en'), 15)


if __name__ == '__main__':
    try:
        unittest.main(verbosity=1)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
