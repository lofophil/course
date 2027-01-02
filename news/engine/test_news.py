"""Tests without network, AI or real accounts: python -I -B -X utf8 test_news.py"""
import os, re, sys, json, tempfile, shutil, unittest, wave, hashlib, base64, copy
from unittest import mock
from pathlib import Path
HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix='ainews-'))
(TMP / 'root/00_Platform/07_System_Configuration').mkdir(parents=True)
shutil.copy(HERE.parents[1] / '00_Platform/07_System_Configuration/agents.json', TMP / 'root/00_Platform/07_System_Configuration/agents.json')
os.environ.update(AIWF_ROOT=str(TMP / 'root'), AINEWS_HOME=str(TMP / 'home'), AIWF_NOSPAWN='1')  # another root: the real connections refuse to work
sys.path.insert(0, str(HERE))
import numpy as np
import core, news, publish, publisher, youtube, gitsync, keys, tasks, analyse, narrator, clone, news_ui
import omnideck, collect, network
omnideck.HOME_OF = TMP / 'OmniDeck'  # never Phil's own
from datetime import datetime, timedelta, timezone
DAY = '2027-01-05'
SECRETS = dict(youtube=json.dumps(dict(id='c', secret='s', refresh='r', scopes=[], channel=dict(id='UC1', title='PL&RS'))), social='social-' * 3, github='github-' * 3, research='research-' * 3)
keys.secret = lambda k: SECRETS[k] if k in SECRETS else (_ for _ in ()).throw(ValueError('尚未绑定'))
keys.bound = lambda k: k in SECRETS
youtube.WAIT = publish.PAUSE = lambda s: None
two = lambda a, b: dict(en=a, zh=b)


def event(n):
    return dict(id=f'e{n}', candidates=[f'c0{n}'], title=two(f'Event {n} <script>alert(1)</script>', f'大事 {n}'), summary=two('S.', '摘要。'), why=two('W.', '原因。'), category='security', impact=dict(scope=3, duration=3, irreversible=3),
                place=dict(en='Havana', zh='哈瓦那', lat=23.1, lon=-82.4, countries=['CU']), actors=[two('Cuba', '古巴')], footage=['Havana'], search=two('x', 'y'))


def analysis(n):
    s = ['https://a.example/x?a=1&b=2', 'https://b.example/y']
    return dict(id=f'e{n}', facts=[dict(two('F', '事实'), sources=s, status='confirmed') for _ in range(4)], disputes=[], background=two('B', '背景'), causes=dict(direct=[dict(two('C', '因'), sources=s)], deep=[dict(two('D', '因'), sources=s)]),
                effects=[dict(two('E', '果'), field='economy')], forecasts=[dict(two('P', '预测'), field=f, until='2027-06-01', leaning='moderate', basis=two('b', '依据'), signals=two('s', '观察'), against=two('a', '反'), **{'from': ['S3']}) for f in ('economy', 'politics')],
                view=dict(lens='economy', claim=two('Claim <i>', '观点'), evidence=[dict(two('E1', '证据'), sources=[u]) for u in s], counter=two('c', '反对'), answer=two('a', '回应'), outlook=two('o', '判断'), confidence='medium',
                          precedents=[dict(two(f'Past {y} <b>', '往事'), when=y, alike=two('same', '同'), differs=two('other', '异'), sources=s) for y in ('2018', '2026-12-30')],
                          reasoning=[dict(two('Step', '步'), rests_on=r) for r in (['F1', 'P1'], ['E2', 'S1'], ['P2', 'S2'])]))


def net_of(n):
    ev = [('n1', '2018', 'P1'), ('n2', '2026-12-30', 'P2'), ('n3', '2027-01', 'F1'), ('n4', '2027-01-03', 'F2'), ('n5', '2027-01-04', 'E1')]
    link = lambda a, b, r: {'from': a, 'to': b, 'label': two('then', '之后'), 'rests_on': [r]}
    return dict(id=f'e{n}', events=[dict(id=i, when=w, title=two('It happened ' + i, '发生 ' + i), rests_on=[r]) for i, w, r in ev], things=[dict(id='t1', kind='place', name=two('Havana', '哈瓦那')), dict(id='t2', kind='person', name=two('A person', '某人'))],
                links=[link('n1', 'n2', 'P1'), link('n2', 'n3', 'P2'), link('n3', 'n4', 'F1'), link('n4', 'n5', 'E1'), link('t1', 'n1', 'P1'), link('t1', 'n5', 'F1'), link('t2', 'n2', 'P2'), link('t2', 'n4', 'F2')],
                next={'title': two('It goes on', '还会继续'), 'from': ['n5'], 'rests_on': ['S3']}, reading=two('Look.', '看图。'))


def make_day(day=DAY, short=100.0):
    shutil.rmtree(core.folder(day), ignore_errors=True)
    news.create(day)
    ev = [event(n) for n in range(1, 6)]
    core.put(day, 'collect.json', dict(end='2027-01-05T00:00:00+00:00'))
    core.put(day, 'candidates.json', [dict(id=f'c0{n}', outlets=5, countries=3, continents=['EU'], reports=6, speed=1, social=[], close=[], samples=[]) for n in range(1, 7)])
    core.put(day, 'events.json', dict(events=ev))
    for n in range(1, 6):
        core.put(day, f'analysis/e{n}.json', analysis(n))
        core.put(day, f'networks/e{n}.json', net_of(n))
    core.put(day, 'metrics.json', dict(events=[dict(id=e['id'], title=e['title'], reports=5, posts=[], first=[], links=[], languages={}, outlets=5, countries=dict(CU=5), continents=dict(NA=5), influence=3, social={}, trend=dict(hours=[0] * 23 + [4], state='rising')) for e in ev],
                                       network=dict(nodes=[dict(id='a:cuba', kind='actor', name=two('Cuba', '古巴'), influence=9), *(dict(id=e['id'], kind='event', name=e['title'], influence=3) for e in ev)], ties=[dict(a='a:cuba', b='e1', strength=4), dict(a='a:cuba', b='e2', strength=2)], groups=[])))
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
    @classmethod
    def setUpClass(cls):  # the drawing itself is tested in Rest; here it would only take time
        from PIL import Image
        cls.drawn, network.picture = network.picture, lambda size, *a: Image.new('RGB', size)

    @classmethod
    def tearDownClass(cls):
        network.picture = cls.drawn

    def test_youtube_never_goes_through_socialync(self):
        """Phil, 2027-01-02: long videos and Shorts go to YouTube through its own interface on this computer; the other platforms stay as they are."""
        import publish
        from unittest import mock
        self.assertFalse({'youtube', 'shorts'} & set(publish.SOCIAL))
        with mock.patch.object(publish.publisher, 'send_social', lambda *a: self.fail('sent')):
            for plan, chs in ((dict(publish=dict(channels={'tiktok': {}, 'youtube': {}})), ['tiktok']), (dict(publish=dict(channels={})), ['youtube'])):
                with self.assertRaisesRegex(ValueError, 'Socialync'):
                    publish.to_social(plan, chs, lambda: None)
        self.go('youtube', 'tiktok')
        self.assertEqual(len(self.tube.videos), 4)   # two long ones and two Shorts, all at YouTube itself
        self.assertEqual(set(core.get(DAY, 'publish.json')['publish']['channels']), {'tiktok'})

    def test_a_stopped_day_is_shown(self):
        """2027-01-02: the window stayed empty because it took the reason why a day stopped for a failed call."""
        import news_ui
        good, bad = {}, news_ui.answer(dict(cmd='nothing', req=1))
        from unittest import mock
        with mock.patch.dict(news_ui.CALLS, day=lambda q: dict(status='BLOCKED', error='why it stopped')):
            good = news_ui.answer(dict(cmd='day', req=2))
        self.assertEqual((good['ok'], good['error'], 'ok' in bad, bool(bad['error'])), (True, 'why it stopped', False, True))
        self.assertIn('if (r.error && !r.ok)', (core.HERE.parent / 'app/app.js').read_text(encoding='utf-8'))

    def test_a_word_in_an_address_does_not_stop_the_day(self):
        """2027-01-02: the address of an article about a Maersk ship stopped all ten stories."""
        from unittest import mock
        from urllib.parse import unquote
        import agent_cli, publish, publisher

        def sent(text):
            with mock.patch.object(agent_cli, 'auth_status', lambda p: (False, 'reached')):
                try:
                    agent_cli.invoke('claude', news.links(text), '.')
                except agent_cli.ServiceError:
                    return True
                except agent_cli.Paused:
                    return False
        for url in ('https://a.org/maers' + 'k-box-ship-reportedly-hit-90962', 'https://a.org/x-ri' + 'sk-assessment.html'):
            self.assertTrue(sent(f'来源：{url}。'))
            self.assertEqual(unquote(news.links(url)), url)
        for word in ('ris' + 'k-assessment', 'A RIS' + 'K-ASSESSMENT', 'Elon-Mus' + 'k-700-invitados-118th-60s', 'elon-mus' + 'k-chiude-il-2026-con-un-81c68750-1b83-4bf0-bf09-4af7858a4xlk', 's' + 'k-hynix-shares-jump-9', 'S' + 'K-Innovation', 'des' + 'k-based-work的人', 'the flag bea' + 'rer and a standard bea' + 'rer, Ana', 'Spain bea' + 'rer of', 'NPP flagbea' + 'rer aspirant'):
            self.assertTrue(sent(f'他说 {word}。') and sent(f'"{word}"') and sent(word), word)
            self.assertEqual(news.links(word).split('\n\n（')[0].replace('\u2010', '-').replace('rer_', 'rer '), word)
            self.assertEqual(json.loads(publish.addresses(json.dumps(word, ensure_ascii=False).encode(), False)), word)
            self.assertIsNone(publisher.SECRET.search(publish.addresses(word.encode()).decode()))
        for bad in ('Authorization: Bea' + 'rer abcdef', 'bea' + 'rer aB3dEfgh12345678', 'bea' + 'rer abcdefghijklmnopqrst', 'ris' + 'k-ant-api03-' + 'aB3dEfgh' * 3, 's' + 'k-proj-' + 'aB3dEfgh' * 3, 's' + 'k-hynix-' + 'aB3dEfgh' * 3, 's' + 'k-abcdef-ghijkl', 'ris' + 'k-81c68750-1b83-4bf0-bf09-4af7858a4abc', 'pass' + 'word: x1'):
            self.assertFalse(sent(bad), bad)
        for bad in ('sk-' + 'abcdefgh' * 3, 'https://a.org/?k=sk-' + 'abcdefgh' * 3, 'https://a.org/risk-' + 'aB3dEfgh' * 3, 'https://a.org/risk-' + 'abc-def-' + 'aB3dEfgh' * 3, 'https://a.org/risk-' + 'abcdefgh' * 4):
            self.assertFalse(sent(bad), bad)

    def test_a_word_in_an_address_is_no_key(self):
        import publish, publisher
        url = 'https://a.org/news/x-ris' + 'k-uncertain-relief-act'
        for html in (True, False):
            t = publish.addresses(f'"{url}"'.encode(), html).decode()
            self.assertIsNone(publisher.SECRET.search(t))
            self.assertEqual(__import__('html').unescape(t).strip('"') if html else json.loads(t), url)
        for bad in ('sk-' + 'abcdefgh' * 3, 'https://a.org/?k=sk-' + 'abcdefgh' * 3, 'https://a.org/risk-' + 'aB3dEfgh' * 3):
            self.assertTrue(publisher.SECRET.search(publish.addresses(bad.encode()).decode()), bad)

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
        plan['approved'] = (datetime.now().astimezone() - timedelta(hours=core.config()['limits']['film_hours'] + 1)).isoformat()
        core.put(DAY, 'publish.json', plan)
        news.tidy()  # the next morning, by itself: the films go too
        self.assertFalse((d / 'video').exists())
        self.assertIn('自动删除了成片', core.load(DAY)['history'][-1]['text'])
        self.assertTrue(news_ui.answer(dict(cmd='day', day=DAY, req=1))['films_gone'])
        self.assertTrue((d / 'import/own.mp4').is_file() and (d / 'analysis/e1.json').is_file() and (d / 'assets.json').is_file())

    def test_downloads_of_a_trial_go_when_it_is_done(self):
        T = DAY + '-t7'
        d = core.folder(T)
        shutil.rmtree(d, ignore_errors=True)
        news.create(T)
        for p in ('raw/a.src', 'voice/c.wav', 'video/full-zh.mp4', 'import/own.mp4', 'items.json'):
            (d / p).parent.mkdir(exist_ok=True, parents=True)
            (d / p).write_bytes(b'[]')
        def idle(status, hours):
            r = core.load(T)
            core.put(T, 'day.json', dict(r, status=status, updated=(datetime.now().astimezone() - timedelta(hours=hours)).isoformat()))
            news.tidy()
            return not (d / 'raw').exists()
        self.assertFalse(idle('WAITING', 2))  # Phil may still be watching
        self.assertFalse(idle('RUNNING', 90))
        self.assertFalse(idle('STOPPED', 20))  # it may go on
        self.assertTrue(idle('WAITING', 13))
        self.assertFalse((d / 'voice').exists())
        self.assertTrue(all((d / p).is_file() for p in ('video/full-zh.mp4', 'import/own.mp4', 'items.json')))
        self.assertIn('下载的素材', core.load(T)['history'][-1]['text'])
        shutil.rmtree(d)

    def test_website_is_tried_again_by_itself(self):
        kept, tries = publish.to_site, []
        def site(day, plan):
            tries.append(1)
            if len(tries) < 3:
                raise ValueError('no connection')
            return kept(day, plan)
        publish.to_site = site
        try:
            self.go('youtube', 'website')
            publish.finish(DAY, 0, 1)
        finally:
            publish.to_site = kept
        self.assertEqual((core.load(DAY)['status'], len(tries), len(self.tube.videos), self.web.commits), ('PUBLISHED', 3, 4, 1))  # the videos are not uploaded twice

    def test_pages(self):
        self.go('youtube', 'website')
        en, zh = (self.web.files[f'{p}news/{DAY}/index.html'].decode() for p in ('', 'zh/'))
        for t in (en, zh):
            self.assertNotIn('<script>alert', t)
            self.assertEqual(t.count('youtube-nocookie.com/embed/video'), 2)
            self.assertIn('data-section="news"', t)
            self.assertEqual(t.count('class="nw-view"'), 5)
            self.assertIn('approved by a person' if t is en else '由人批准', t)
            self.assertEqual(t.count('class="nw-event"'), 5)
        self.assertIn('href="https://a.example/x?a=1&amp;b=2"', en)
        self.assertIn(f'href="{DAY}/index.html"', self.web.files['news/index.html'].decode())
        self.assertEqual(self.web.files['news/2027-01-01/index.html'], b'old day')  # a page this program did not make now
        make_day('2027-01-06')
        publish.approve('2027-01-06', ['youtube', 'website'])
        self.assertEqual(publish.run('2027-01-06'), 'PUBLISHED')
        self.assertIn(f'news/{DAY}/index.html', self.web.files)
        self.assertEqual(self.web.gone, [])
        for p in ('', 'zh/'):  # the directory: newest day first, the earlier ones below it, a menu with all sections
            t = self.web.files[f'{p}news/index.html'].decode()
            self.assertEqual(re.findall(r'<time datetime="([^"]+)"', t), ['2027-01-06', DAY])
            data = json.loads(re.search(r'id="news-data">(.*?)</script>', t)[1])
            self.assertEqual([(d['date'], d['url']) for d in data], [(x, f'{x}/index.html') for x in ('2027-01-06', DAY)])
            self.assertEqual(re.findall(r'data-section="(\w+)">', t)[1:], ['home', 'analysis', 'tools', 'courses', 'news', 'about'])
            self.assertIn(f'href="2027-01-06/index.html#e1"', t)
        make_day('2026-12-30')  # this one went to YouTube only: it is listed, with its film and without a page
        publish.approve('2026-12-30', ['youtube'])
        publish.run('2026-12-30')
        t = publish.index('en', publish.published())[1].decode()
        self.assertEqual(re.findall(r'<time datetime="([^"]+)"', t), ['2027-01-06', DAY, '2026-12-30'])
        self.assertNotIn('2026-12-30/index.html', t)
        self.assertIn('December 2026', t)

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
        core.put(DAY, 'publish.json', dict(by='Phil', state={}, films={}))
        r = publish.sync_repo()
        self.assertIsNone(r['error'])
        self.assertFalse(any(f'news/days/{DAY}/' in p for p in self.web.next))  # not published yet
        self.assertIn('index.html', self.web.files)
        self.assertTrue(all(p.startswith('news/') for p in self.web.next))

    def test_a_published_day_goes_to_github_as_data(self):
        self.go('youtube')
        self.assertNotIn('ozatlas.github.io', self.tube.videos[0]['snippet']['description'])
        self.assertEqual({p for p in publish.public_days() if DAY in p}, set())
        make_day()
        self.go('youtube', 'website')
        files = publish.code_files()
        files.update(publish.public_days())
        mine = {p for p in files if p.startswith(f'news/days/{DAY}/')}
        self.assertEqual({p.split('/', 3)[3] for p in mine}, {'README.md', 'events.json', 'metrics.json', 'script.json', *(f'{d}/e{n}.json' for n in range(1, 6) for d in ('analysis', 'networks'))})
        self.assertIn('youtube.com/watch?v=', files[f'news/days/{DAY}/README.md'].decode())
        a = analysis(1)
        a['background']['en'] = 'write to someone' + chr(64) + 'mail.example.com'
        core.put(DAY, 'analysis/e1.json', a)
        self.assertEqual({p for p in publish.public_days() if DAY in p}, set())

    def automatic(self, **change):
        core.save_options(channels=['youtube', 'website', 'x'], schedule=dict(on=True, start='07:00', publish='19:00', mode=change.get('mode', 'auto')))
        with core.edit(DAY) as r:
            r.update(auto=True, publish_at=(datetime.now().astimezone() - timedelta(hours=change.get('late', 1))).isoformat(), open_issues=change.get('issues', []))
        if change.get('unsure'):
            core.put(DAY, 'timing.json', dict(core.get(DAY, 'timing.json'), unsure=change['unsure']))
        return publish.decide(DAY)

    def test_automatic_publishing(self):
        self.assertEqual(self.automatic(), 'PUBLISHED')
        plan = core.get(DAY, 'publish.json')
        self.assertEqual((plan['by'], sorted(plan['state'])), ('auto', ['website', 'x', 'youtube']))
        self.assertNotIn('approved by a person', self.tube.videos[0]['snippet']['description'] + self.web.files[f'news/{DAY}/index.html'].decode())

    def test_automatic_publishing_waits_for_phil_when_something_is_doubtful(self):
        for bad in (dict(issues=[dict(severity='major', detail='x')]), dict(unsure=[dict(alike=.2)]), dict(late=20), dict(mode='manual')):
            make_day()
            self.assertEqual(self.automatic(**bad), 'WAITING', bad)
            self.assertFalse(self.tube.videos)
            self.assertEqual(bool(core.load(DAY).get('held')), 'mode' not in bad)

    def test_a_day_that_was_not_planned_automatic_is_never_sent(self):
        core.save_options(schedule=dict(on=True, start='07:00', publish='19:00', mode='auto'))
        self.assertEqual((publish.decide(DAY), publish.due(), self.tube.videos), ('WAITING', {DAY: 'WAITING', **{d: s for d, s in publish.due().items() if d != DAY}}, []))

    def test_approved_for_an_hour_and_taken_back(self):
        at = (datetime.now().astimezone() + timedelta(hours=3)).isoformat(timespec='seconds')
        publish.approve(DAY, ['youtube'], at=at)
        self.assertEqual(core.get(DAY, 'publish.json')['at'], at)
        publish.recall(DAY)
        self.assertEqual(core.load(DAY)['status'], 'WAITING')
        self.assertEqual(publish.finish(DAY), 'WAITING')
        self.go('youtube')
        self.assertRaises(ValueError, publish.recall, DAY)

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
        waited = []
        def wait(until, step, why=''):
            waited.append(step)
            with core.edit(DAY) as x:
                x['limited'] = {}
        r.wait = wait
        self.assertEqual(r.do_select(print)['provider'], 'codex+claude')  # and Claude looks at the work of Codex as soon as it can
        self.assertEqual(([p for p, _ in calls], waited), (['claude', 'codex', 'claude'], ['select']))

    def test_checker_sends_back_twice_then_phil_decides(self):
        bad = dict(verdict='revise', summary='x', issues=[dict(event='e2', severity='major', where='f', detail='错')])
        r, calls = self.runner([lambda: core.put(DAY, 'verdicts/analysis-e2.json', bad)])
        r.ids = [f'e{n}' for n in range(1, 6)]
        for n in (1, 2):
            with self.assertRaises(news.Back) as e:
                r.judge('verify', 'analyse', 'e2', 'analysis-e2', 'p', ['claude'])
            self.assertEqual((e.exception.step, core.load(DAY)['rounds']['verify:e2']), ('analyse', n))
        self.assertEqual(r.notes('analyse', 'e1'), [])
        self.assertEqual(len(r.notes('analyse', 'e2')), 1)
        r.judge('verify', 'analyse', 'e2', 'analysis-e2', 'p', ['claude'])
        self.assertEqual(core.load(DAY)['open_issues'][0]['detail'], '错')
        bad['issues'][0]['severity'] = 'blocker'
        self.assertRaises(ValueError, r.judge, 'verify', 'analyse', 'e2', 'analysis-e2', 'p', ['claude'])
        self.assertEqual({p for p, _ in calls}, {'claude'})

    def test_cross_validation(self):
        good = core.get(DAY, 'events.json')
        write, faulty = lambda: core.put(DAY, 'events.json', good), lambda: core.put(DAY, 'events.json', dict(events=[]))
        for st, does, want in ((dict(), [write], ['claude']), (dict(role_cross=dict(N1='check')), [write], ['claude', 'codex']), (dict(role_cross=dict(N1='fix')), [faulty, write], ['claude', 'codex']),
                               (dict(role_cross=dict(N1='fix')), [write], ['claude']), (dict(role_provider=dict(N1='codex')), [write], ['codex', 'claude']), (dict(role_cross=dict(N1='off')), [faulty, write], ['claude', 'claude'])):
            core.save_settings(dict(dict(role_cross={}, role_provider={}), **st))
            r, calls = self.runner(does)
            r.do_select(print)
            self.assertEqual([p for p, _ in calls], want, st)
        core.save_settings(dict(role_cross={}, role_provider={}))

    def test_review_of_the_choice(self):
        import threading, time
        core.save_options(review_topics=True)
        with core.edit(DAY) as r:
            r['steps']['topics'] = dict(status='pending')
        r, _ = self.runner([])
        t = threading.Thread(target=lambda: out.append(r.do_topics(print)))
        out = []
        t.start()
        time.sleep(1.5)
        self.assertEqual(core.load(DAY)['status'], 'REVIEW')
        ask = lambda **q: news_ui.answer(dict(q, day=DAY, req=1))
        self.assertIn('error', ask(cmd='topics', keep=['e1']))
        self.assertNotIn('error', ask(cmd='topics', keep=['e1', 'e3', 'e4']))
        t.join(5)
        self.assertEqual((out, [e['id'] for e in core.get(DAY, 'events.json')['events']]), (['你已确认'], ['e1', 'e3', 'e4']))
        core.save_options(review_topics=False)
        with core.edit(DAY) as x:
            x.pop('topics_ok')
        self.assertEqual(r.do_topics(print), '不审核，直接制作')

    def test_analysis_rules(self):
        cfg, e = core.config(), event(1)
        self.assertEqual(tasks.analyse_problems(DAY, cfg, e), [])
        a = analysis(1)
        a['facts'][0]['sources'] = ['https://www.a.example/1', 'https://a.example/2']
        a['forecasts'][0]['until'] = '2020-01-01'
        core.put(DAY, 'analysis/e1.json', a)
        self.assertEqual(len(tasks.analyse_problems(DAY, cfg, e)), 2)
        a = analysis(1)
        a['view']['evidence'] = a['view']['evidence'][:1]
        core.put(DAY, 'analysis/e1.json', a)
        self.assertIn('view.evidence', tasks.analyse_problems(DAY, cfg, e)[0])

    def test_commentary_needs_the_past_and_a_chain_of_reasons(self):
        cfg, a = core.config(), analysis(1)
        self.assertEqual(tasks.argued(DAY, cfg, a), [])
        def wrong(change):
            b = analysis(1)
            change(b)
            return '；'.join(tasks.argued(DAY, cfg, b))
        self.assertIn('precedents 要有', wrong(lambda b: b['view'].pop('precedents')))
        self.assertIn('不早于今天', wrong(lambda b: b['view']['precedents'][0].update(when=DAY)))
        self.assertIn('不早于今天', wrong(lambda b: b['view']['precedents'][0].update(when='long ago')))
        self.assertIn('reasoning 要有', wrong(lambda b: b['view'].update(reasoning=b['view']['reasoning'][:1])))
        self.assertIn('第 1 步', wrong(lambda b: b['view']['reasoning'][0].update(rests_on=['S2'])))
        self.assertIn('第 2 步', wrong(lambda b: b['view']['reasoning'][1].update(rests_on=['P9'])))
        self.assertIn('P（往事）', wrong(lambda b: [x.update(rests_on=['F1']) for x in b['view']['reasoning']]))
        self.assertIn('forecasts 第 2 条的 from', wrong(lambda b: b['forecasts'][1].update({'from': ['S7']})))

    def test_the_window_says_who_does_what(self):
        make_day()
        with core.edit(DAY) as r:
            r['lines'] = dict(e1=dict(analyse=dict(status='running'), verify=dict(status='done')))
        p = core.folder(DAY) / 'logs/analyse-e1.1.prompt.md'
        p.parent.mkdir(exist_ok=True)
        p.write_text('x')
        x = news_ui.answer(dict(cmd='day', day=DAY, req=1))
        self.assertEqual(set(x['people']), {s[0] for s in news.STEPS})
        self.assertEqual((x['people']['analyse']['id'], x['people']['topics']['name'], x['people']['voice']['id']), ('N2', '你', 'N11'))
        self.assertTrue(x['lines']['e1']['analyse']['since'])
        self.assertNotIn('since', x['lines']['e1']['verify'])
        roles = news_ui.answer(dict(cmd='setup', req=1))['roles']
        self.assertEqual([k for k, _ in next(r for r in roles if r['id'] == 'N3')['steps']], ['verify', 'proof'])

    def test_started_by_windows_without_a_window(self):
        import subprocess
        w = Path(sys.executable).with_name('pythonw.exe')
        for cmd in ('status', 'due'):
            r = subprocess.Popen([str(w), '-I', '-B', '-X', 'utf8', str(core.HERE / 'news.py'), cmd], creationflags=0x00000008, close_fds=True, env=dict(os.environ, AINEWS_HOME=str(core.HOME)))
            self.assertEqual(r.wait(50), 0, (core.HOME / 'logs/schedule.log').read_text('utf-8') if (core.HOME / 'logs/schedule.log').is_file() else 'no log')
        self.assertIn(' due', (core.HOME / 'logs/schedule.log').read_text('utf-8'))

    def test_one_voice_that_never_changes(self):
        import film
        v = core.config()['voice']
        for l in ('zh', 'en'):
            self.assertEqual((narrator.reference(l)['key'], narrator.reference(l)['lang']), (v[l]['sha256'][:12], l))
        self.assertNotEqual(v['zh']['sha256'], v['en']['sha256'])  # an English voice never speaks Chinese
        self.assertRegex(v['zh']['text'], r'^[\u4e00-\u9fff，。：、？]+$')
        make_day()
        for gone in (TMP / 'none.wav', core.folder(DAY) / 'day.json'):  # missing, or another file
            with mock.patch.object(narrator, 'sample_file', lambda lang: gone), self.assertRaisesRegex(ValueError, '没有改用其他声音'):
                film.speak(DAY)
        self.assertFalse({'voice_en', 'voice_zh', 'my_voice'} & set(core.options()))

    def test_window(self):
        ask = lambda **q: news_ui.answer(dict(q, req=1))
        self.assertEqual(ask(cmd='state')['days'][0]['done'], len(news.ORDER))
        self.assertIn('error', ask(cmd='day', day='../../x'))
        self.assertIn('error', ask(cmd='show', what='url', url='file:///c:/x'))
        self.assertIn('error', ask(cmd='schedule', on=True, start='25:00', publish='19:00', mode='auto'))
        self.assertIn('error', ask(cmd='schedule', on=True, start='07:00', publish='19:00', mode='both'))
        self.assertIn('error', ask(cmd='footage', day=DAY, credit=''))
        r = ask(cmd='redo', day=DAY, step='script', note='短一点')
        self.assertNotIn('error', r)
        s = core.load(DAY)
        self.assertEqual([s['steps'][k]['status'] for k in ('select', 'script', 'check')], ['done', 'pending', 'pending'])
        self.assertEqual(s['feedback']['script'][-1]['text'], '短一点')
        self.assertIn('sites', str(ask(cmd='setup')) + 'sites')

    def test_official_releases(self):
        import official
        end = core.utc('2027-01-02T06:00:00Z')
        page = lambda *names: ('<a href="/about">Short</a>' + ''.join(f'<a href="/news/{n}">{n} announces a decision on the national budget</a>' for n in names) + '<a href="https://other.org/x">A long enough headline that leads to another site</a>').encode()
        feed = b'<rss><channel><item><title>Central bank keeps its rate</title><link>https://b.org/1</link><pubDate>Fri, 01 Jan 2027 20:00:00 GMT</pubDate></item><item><title>Old decision</title><link>https://b.org/0</link><pubDate>Fri, 01 Jan 2021 20:00:00 GMT</pubDate></item></channel></rss>'
        seen = dict(page=page('A'))
        with mock.patch.object(official, 'bodies', lambda: [dict(country='FR', kind='bank', name='Bank', feed='https://b.org/f'), dict(country='INT', kind='world', name='Body', page='https://w.int/news'), dict(country='FR', kind='health', name='Gone', page='https://gone.fr')]), \
                mock.patch.object(official, 'fetch', lambda u, **k: feed if u.endswith('/f') else seen['page'] if 'w.int' in u else 1 / 0):
            rows, report = official.read(end, end)
            self.assertEqual([r['title'] for r in rows], ['Central bank keeps its rate'])   # the first look at a page only learns
            self.assertEqual([r['ok'] for r in report], [True, True, False])
            seen['page'] = page('A', 'B')
            for _ in range(2):   # a second run of the same day finds the same
                rows, _r = official.read(end, end)
                self.assertEqual([(r['url'], r['continent']) for r in rows if r['kind'] == 'world'], [('https://w.int/news/B', '')])
            rows, _r = official.read(end, end + timedelta(days=2))
            self.assertEqual(rows, [])
            seen['page'] = page(*(f'N{n}' for n in range(40)))   # a rebuilt page is not news
            self.assertEqual([r for r in official.read(end, end)[0] if 'N1' in r['url']], [])
        text = official.digest([dict(id='a', title='T', body='B', country='INT', kind='defence', time='1')], {})
        self.assertIn('- a [International · B] T', text)

    def test_trial_by_hand(self):
        import voices
        with mock.patch.object(news, 'spawn', lambda *a: None):
            d = news_ui.handle(dict(cmd='tryOut'))['day'] if hasattr(news_ui, 'handle') else news_ui.try_out({})['day']
        self.assertRegex(d, r'^\d{4}-\d\d-\d\d-t1$')
        with core.edit(d) as r:
            self.assertFalse(r.get('auto') or r.get('publish_at'))
            r['status'] = 'WAITING'
            for x in r['steps'].values():
                x['status'] = 'done'
        self.assertEqual(publish.decide(d), 'WAITING')
        self.assertNotIn(d, publish.due())
        with self.assertRaisesRegex(ValueError, '不能发布'):
            publish.approve(d, ['youtube'])
        self.assertEqual(voices.turn(d, 'x'), voices.turn(d[:10], 'x'))
        self.assertIn(f'新闻日期：{d[:10]}（', tasks.head(core.config()['roles'][0], core.config(), None, d))
        self.assertEqual(news.next_trial()[-3:], '-t2')
        for x in (d, d[:-1] + '2'):
            shutil.rmtree(core.folder(x))

    def test_largest_companies(self):
        """Phil, 2027-01-01: the 500 largest companies and their chief executives are a source too, looked at again every month."""
        import firms, official, upkeep, voices
        c = firms.companies()
        self.assertEqual((len(c), len({x['key'] for x in c})), (500, 500))
        self.assertTrue(all(x['country'] in core.sources()['countries'] and x['zh'] and x['name'] for x in c))
        self.assertTrue(sum(b['kind'] == 'company' for b in official.bodies()) > 50 and sum(p['group'] == 'business' for p in voices.people()) > 50)
        self.assertEqual((omnideck.patience([dict(pages=[{}])]), omnideck.patience([dict(pages=[{}]), dict(pages=[dict(scrolls=10)] * 26)]) > 26 * 25), (420, True))   # forty accounts a day need more time
        (about,) = voices.pages(DAY, 'x', [dict(place=dict(countries=['US']), title=dict(en='Nvidia halts chip sales'), search=dict(en='Nvidia chips', zh='英伟达'))])
        self.assertEqual([k for k in voices.members(about['url']) if voices.accounts('x')[k]['group'] == 'business'], ['x:jensenhuang'])   # only the company that it is about
        for t, want in (('Sam Old (Chairman) • Ann Lee (President & CEO)', 'Ann Lee'), (firms.flat('{{ubl|[[Ann Lee (manager)|Ann Lee]] {{small|(CEO)}}|Bo Ray (former CEO)}}'), 'Ann Lee'), ('Bo Ray (vice chairman & president)', ''), ('Cy Roe (chairman)', '')):
            self.assertEqual(firms.chief(t), want)
        value = lambda v, **q: [dict(rank='normal', mainsnak=dict(datavalue=dict(value=v)), qualifiers={k: [dict(datavalue=dict(value=dict(time=x)))] for k, x in q.items()})]
        human = lambda n, **k: dict(labels=dict(en=dict(value=n)), claims={a: value(b) for a, b in k.items()})
        base = [dict(name='Acme', zh='甲', listed='ACME', country='US', wikidata='Q1', home='https://acme.example', ceo=dict(name='Ann Lee', wikidata='Q11')), dict(name='Bolt', zh='乙', listed='BOLT', country='DE', wikidata='Q2', home='https://bolt.example', page='https://bolt.example/news', ceo=dict(name='Bo Ray', wikidata='Q12')),
                dict(name='Cord', zh='丙', listed='CORD', country='JP', wikidata='Q3', page='https://cord.example/news')]
        facts = dict(Q1=human('Acme', P169=dict(id='Q21')), Q2=human('Bolt', P169=dict(id='Q12')), Q3=human('Cord'), Q11=human('Ann Lee'), Q12=human('Bo Ray', P2002='boray'), Q21=human('Dee New', P2002='deenew'))
        told = dict(Q1='', Q2='Eve Next (CEO)', Q3='')
        with mock.patch.object(firms, 'listed', lambda: dict(list='2026', checked='2027-01-01', companies=base)), mock.patch.object(upkeep, 'wikidata', lambda ids, props='': {i: facts[i] for i in ids if i in facts}), mock.patch.object(firms, 'key_people', lambda d: {i: t for i, t in told.items() if i in d}), \
                mock.patch.object(firms, 'search', lambda t, l: []), mock.patch.object(firms, 'newsrooms', lambda rows: {x['key']: dict(page=x['home'] + '/press') for x in rows}), mock.patch.object(firms, 'ranking', lambda known: ('', [])):
            u, ceo = upkeep.updates(), lambda n: (firms.companies()[n].get('ceo') or {}).get('name')
            go = lambda day: (firms.refresh(u, {}, day, lambda t: None), core.write_json(upkeep.UPDATE, u))
            go('2027-01-20')
            self.assertNotIn('checked', u['firms'])   # not yet a month
            go('2027-02-01')
            self.assertEqual((ceo(0), ceo(1), u['firms']['ask']), ('Ann Lee', 'Bo Ray', ['c:Q1', 'c:Q3']))   # new names wait for the second look; nobody knows who leads Cord
            self.assertEqual(firms.companies()[0]['page'], 'https://acme.example/press')
            go('2027-02-04')
            self.assertEqual((ceo(0), ceo(1)), ('Dee New', 'Eve Next'))
            self.assertIn('deenew', [p.get('x') for p in firms.people()])
            self.assertEqual([k for k in u['pending'] if k.startswith(('ceo:', 'name:'))], [])
            page = {'https://cord.example/team': b'Cord Board: Finn Oak, President', 'https://other.example/': b'nothing about it'}
            with mock.patch.object(upkeep, 'look', lambda a, timeout=12: (a, page[a])):
                rows = [q for q in firms.questions(u) if q['key'] == 'c:Q3']
                answer = lambda url: firms.accept(rows, dict(ceo=[dict(key='c:Q3', name='Finn Oak', title='President', evidence=url)]), '2027-02-04')
                self.assertEqual((answer('https://other.example/'), answer('https://cord.example/team')['c:Q3']['name']), ({}, 'Finn Oak'))
            new = [dict(zh='甲', en='ACME', country='US'), dict(zh='乙', en='BOLT', country='DE'), dict(zh='丁', en='DUNE', country='FR')]
            facts['Q4'] = human('Dune', P856='https://dune.example', P17=dict(id='Q142'), P1128='5', P2139='7')
            with mock.patch.object(firms, 'ranking', lambda known: ('2027', new)), mock.patch.object(firms, 'search', lambda t, l: ['Q4']):
                go('2027-03-10')
            self.assertEqual([x['name'] for x in firms.companies()], ['Acme', 'Bolt', 'Dune'])   # one came in, one left
        upkeep.UPDATE.unlink()

    def test_sources_renew_themselves(self):
        import firms, upkeep, voices, official
        p_ = mock.patch.object(firms, 'refresh', lambda *a: [])   # has its own test
        p_.start(), self.addCleanup(p_.stop)
        for p in (upkeep.HEALTH, upkeep.UPDATE):
            p.unlink(missing_ok=True)
        o, b = core.sources()['outlets'][0], next(b for b in official.bodies() if b.get('wikidata') and b.get('page'))
        p = next(p for p in voices.people() if p.get('bluesky') and p.get('wikidata') and p.get('role') and not p.get('youtube'))
        days = [f'2027-02-{n:02}' for n in range(1, 29)]
        seen = lambda d, ok, n=1: upkeep.record(d, [dict(key=o['key'], ok=ok, why='HTTPError', newest=None)] + [dict(key=f'm:{i}', ok=True, why='') for i in range(n * 3)], [], [dict(key=f'{p["key"]}:bluesky', ok=ok, why='HTTPError'), dict(key='p:z:youtube', ok=True, why='')], [])
        seen(days[0], False), seen(days[0], False), seen(days[1], False, 0)   # the same day counts once; a day without any connection does not count
        self.assertEqual(core.read_json(upkeep.HEALTH)[o['key']]['bad'], 1)
        seen(days[1], False), seen(days[2], False)
        upkeep.record(days[3], [dict(key='m:old', ok=True, why='', newest='2026-12-01')], [], [], [])
        self.assertIn('没有新内容', core.read_json(upkeep.HEALTH)['m:old']['why'])
        t, home = datetime.now(timezone.utc), o['home']
        feed = ('<rss><channel>' + ''.join(f'<item><title>Story {n}</title><link>{home}/{n}</link><pubDate>{(t - timedelta(hours=n)).strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate></item>' for n in range(6)) + '</channel></rss>').encode()
        new, web = home.rstrip('/') + '/new-feed.xml', {}
        web = {new: (new, feed), home: (home, f'<html><link rel="alternate" type="application/rss+xml" href="/new-feed.xml"></html>'.encode())}

        def look(url, timeout=12):
            if url not in web:
                raise ValueError(url)
            return web[url]
        person = lambda **c: dict(labels=dict(en=dict(value=p['name'])), descriptions={}, claims={k: [dict(rank='normal', mainsnak=dict(datavalue=dict(value=v)))] for k, v in c.items()})
        facts = {p['wikidata']: person(P12361='new.name'), 'Q1': person(P31=dict(id='Q5'), P2002='newleader')}
        facts['Q1']['labels']['en']['value'] = 'New Leader'
        answers = dict(off=p['wikidata'])
        land = dict(P6=dict(id=p['wikidata']))
        with mock.patch.object(upkeep, 'look', look), mock.patch.object(upkeep, 'wikidata', lambda ids, props='': {i: facts.get(i) or (person(**land) if i == 'Q900' else {}) for i in ids}), \
                mock.patch.object(upkeep, 'sparql', lambda q: [dict(n='Q900', iso=p['country'])] if 'P297 ?iso}' in q and 'P39' not in q else []), mock.patch.object(upkeep, 'alive', lambda k, h: (h == 'new.name', p['name'])):
            out = upkeep.run(days[3], ai=False)
            self.assertEqual(out['faults'], [])
            self.assertEqual(next(x for x in core.sources()['outlets'] if x['key'] == o['key'])['feed'], new)   # the new address is in use, under the old key
            who = lambda: next(x for x in voices.people() if x['key'] == p['key'])
            self.assertEqual(who()['bluesky'], 'new.name')
            land['P6'] = dict(id='Q1')   # a new head of government: believed at the second look
            upkeep.run(days[4], ai=False)
            self.assertNotIn('New Leader', [x['name'] for x in voices.people()])
            upkeep.run(days[7], ai=False)
            self.assertEqual(next((x['role'], x['x']) for x in voices.people() if x['name'] == 'New Leader'), ('政府首脑', 'newleader'))
            self.assertNotIn('政府首脑', who().get('role') or '')
            web.clear()   # now the medium is gone for good: after three weeks it rests, and comes back by itself
            for d in days[5:]:
                seen(d, False)
            upkeep.run(days[27], ai=False)
            self.assertNotIn(o['key'], [x['key'] for x in core.sources()['outlets']])
            web[new] = (new, feed)
            upkeep.run('2027-03-10', ai=False)
            self.assertIn(o['key'], [x['key'] for x in core.sources()['outlets']])
            web[home] = ('https://parked.example/', b'buy this domain')   # an expired domain is never followed
            self.assertEqual(upkeep.addresses([home], {upkeep.site(home)}, 30, False), (None, 'https://parked.example/'))
            a = lambda base, n: ''.join(f'<a href="{base}/{i}">A long headline about the event number {i} of today</a>' for i in range(n))
            gov = 'https://gov.example/'
            front = f'<a href="/press-release/prices-rose-by-five-percent-in-may-9252">Press release</a><a href="/news/contact">News contact</a><a href="/newsroom">Newsroom</a>{a("/top", 9)}'.encode()
            web.update({gov: (gov, front), gov + 'newsroom': (gov + 'newsroom', (a('/top', 9) + a('/item', 7)).encode()), gov + 'press-release/prices-rose-by-five-percent-in-may-9252': (gov + 'press-release/x', a('/else', 20).encode())})
            self.assertEqual(upkeep.newsroom(gov, front), gov + 'newsroom')   # the list, not one article
            k = b['key']
            web[b['page']] = (b['page'], a(b['page'].rstrip('/'), 9).encode())   # the old page answers again: it stays
            u, h = upkeep.updates(), {k: dict(bad=3, why='ConnectionError')}
            self.assertEqual(upkeep.mend(u, h, days[9], lambda t: None), [])
            self.assertEqual((k in u['change'], h[k]['bad']), (False, 0))
            row = [dict(key=o['key'], kind='media', name='Daily Star', country='XX', home=home, why='')]
            u, h = upkeep.updates(), {o['key']: dict(bad=5)}
            web.update({'https://star.example/rss': ('https://star.example/rss', feed), 'https://proof.example/': ('https://proof.example/', b'The Daily Star is now at star.example'), 'https://liar.example/': ('https://liar.example/', b'nothing')})
            for evidence, want in (('https://liar.example/', None), ('https://star.example/rss', None), ('https://proof.example/', 'https://star.example/rss')):
                u['change'].pop(o['key'], None)
                upkeep.accept(u, h, days[9], row, dict(found=[dict(key=o['key'], what='feed', value='https://star.example/rss', evidence=evidence)], closed=[]))
                self.assertEqual((u['change'].get(o['key']) or {}).get('feed'), want)
        self.assertTrue(upkeep.summary()['history'])
        import agent_cli   # no quota left: the day that waits for its publishing hour stays as it is
        day = news.create('2027-02-11')
        with core.edit(day) as r:
            r['status'] = 'APPROVED'

        def empty(*a, **k):
            raise agent_cli.ServiceError('claude', 'network', 'no connection')
        lost = [dict(key=o['key'], kind='media', name='Daily Star', country='XX', home=home, why='')]
        with mock.patch.object(upkeep, 'mend', lambda *a: lost), mock.patch.object(upkeep, 'persons', lambda *a: []), mock.patch.object(agent_cli, 'invoke', empty), mock.patch.object(news.Runner, 'platform', lambda *a, **k: ('claude', None)):
            self.assertEqual(upkeep.run(day)['faults'], ['检索员：RuntimeError'])
        self.assertEqual((core.load(day)['status'], upkeep.updates().get('asked')), ('APPROVED', None))
        shutil.rmtree(core.folder(day))
        for f in (upkeep.HEALTH, upkeep.UPDATE):
            f.unlink(missing_ok=True)

    def test_authors_in_every_script(self):
        import draw
        for name in ('درفش کاویانی', 'नरेन्द्र मोदी', '김철수'):
            (one, mask), (rest, none) = draw.pieces(name + ' · CC0', 24)
            self.assertTrue(mask.width > 30 and none is None and rest.strip().endswith('CC0'), name)
        self.assertEqual(draw.pieces('Ömer 山田 · CC0', 24), [('Ömer 山田 · CC0', None)])

    def test_omnideck_in_another_language(self):
        """Phil changed OmniDeck's language while it was open: its browser keeps the old one until it starts again."""
        asked, shut = [], [dict(site='x', name='X', pages=0, words=0, why='COMException: (0x8007139F)')]

        def ask(day, sites, language, timeout=None):
            asked.append(language)
            return shut if language == 'zh-CN' or len(asked) > 2 else [dict(shut[0], pages=3, why='')]
        with mock.patch.dict(os.environ), mock.patch.object(omnideck, 'accounts', lambda: ({'x': 'acc-1'}, 'zh-CN')), mock.patch.object(omnideck, 'ask', ask), mock.patch.object(omnideck, 'READER', Path(__file__)):
            del os.environ['AIWF_NOSPAWN']
            self.assertEqual(collect.signed_in(DAY), '')
            self.assertEqual(asked, ['zh-CN', 'en-US'])
            self.assertIn('没有读到社交媒体', collect.signed_in(DAY))   # neither works: said, and the day goes on

    def test_two_editions_a_day(self):
        """Phil, 2027-01-02: 06:00 to 09:00 and 18:00 to 21:00, because the news had changed a lot by noon."""
        import publish, news_ui
        from datetime import datetime as T
        before = core.options()['schedule']
        plan = dict(on=True, start='06:00', publish='09:00', mode='auto', second=dict(start='18:00', publish='21:00'))
        made = []
        try:
            core.save_options(schedule=plan)
            at = lambda h, m=0: T(2027, 3, 4, h, m)
            self.assertEqual([core.current(at(*x)) for x in ((6,), (17, 30), (17, 59), (23,))], ['2027-03-04', '2027-03-04', '2027-03-04-pm', '2027-03-04-pm'])
            self.assertEqual([news.started(at(*x)) for x in ((5, 59), (11,), (18,), (1,), (5,))], ['2027-03-04', '2027-03-04', '2027-03-04-pm', '2027-03-03-pm', None])   # missed: made up for, unless the next one is near
            am, pm = (news.create(d) for d in ('2027-03-04', '2027-03-04-pm'))
            made += [am, pm]
            self.assertEqual([core.load(d)['publish_at'][:16] for d in (am, pm)], ['2027-03-04T09:00', '2027-03-04T21:00'])
            self.assertEqual([(core.label_of(d, 'zh'), core.label_of(d, 'en'), core.trial(d), core.date_of(d)) for d in (am, pm)], [('早间版', 'Morning', False, am), ('晚间版', 'Evening', False, am)])
            self.assertEqual(core.issues()[-2:], [am, pm])
            self.assertEqual(core.label_of(DAY, 'zh'), '')   # days before this stay as they were
            self.assertLess(core.issues('2027-03-04-t1')[-1], am)
            core.put(am, 'collect.json', dict(end='2027-03-03T19:10:00+00:00'))
            core.put(am, 'events.json', dict(events=[dict(id='e1', title=dict(zh='早上讲过的事', en='Told'))]))
            core.put(pm, 'clusters.json', dict(stories=[]))
            self.assertEqual(core.previous(pm)[0], am)
            told = tasks.select(pm, core.config(), [])
            self.assertTrue('2027-03-04早间版：早上讲过的事' in told and '实质变化' in told, told[-900:])
            self.assertIn('晚间版，每天早晚各一期。上一期是 2027-03-04 早间版，只知道 2027-03-03 19:10 UTC 以前的事', tasks.head(core.config()['roles'][0], core.config(), None, pm))
            core.put(pm, 'events.json', dict(events=[dict(id='e1')]))
            with mock.patch.object(publish, 'problems', lambda d: {}):
                self.assertTrue(any('晚间版' in x and '旧了' in x for x in publish.holds(am)))   # the morning edition does not go out after the evening one has begun
                self.assertFalse(any('旧了' in x for x in publish.holds(pm)))
            self.assertIn('今晚再见', tasks.frame(am, core.config(), []))
            self.assertIn('明天早上再见', tasks.frame(pm, core.config(), []))
            with core.edit(am) as r:
                r.update(status='RUNNING', runner=dict(pid=1, heartbeat=core.now()))
            self.assertEqual(news.make_way(pm, 0), [am])
            self.assertEqual((core.load(am)['pause'], core.load(am)['gave_way'], news.make_way(am, 0)), (True, pm, []))
            xml = news_ui.task_xml(['06:00', '18:00'], 'daily')
            self.assertEqual((xml.count('<CalendarTrigger>'), 'T06:00:00' in xml, 'T18:00:00' in xml, '-pmT' in xml), (2, True, True, False))
            with mock.patch.object(news_ui, 'tasks_set', lambda p: None):
                ask = lambda **q: news_ui.answer(dict(dict(cmd='schedule', req=1, on=True, mode='auto', start='06:00', publish='09:00'), **q))
                self.assertIn('error', ask(second=dict(start='08:00', publish='21:00')))
                self.assertIn('error', ask(second=dict(start='18:00', publish='18:00')))
                self.assertIn('21:00', ask(second=dict(start='18:00', publish='21:00'))['message'])
                self.assertEqual(len(core.rounds(core.options()['schedule'])), 2)
                ask(second=None)
                self.assertEqual(len(core.rounds(core.options()['schedule'])), 1)
        finally:
            core.save_options(schedule=before)
            for d in made:
                shutil.rmtree(core.folder(d))

    def test_what_cannot_be_read_is_left_out(self):
        """Phil, 2027-01-01: when something cannot be read, the news is made from what can be read."""
        half = dict(site='x', url='https://x.com/a', what='政要：Some One', time='2027-01-02T09:00:00+00:00', text='Some One\n@a\nSomething went wrong. Try reloading.\n' + 'x' * 300)
        core.put(DAY, 'social/x--v1.json', half)
        row = next(p for p in collect.read_pages(DAY)[1] if p.get('what') == half['what'])
        self.assertEqual((row['ok'], 'opened' in row), (False, False))   # asked again tomorrow
        (core.folder(DAY) / 'social/x--v1.json').unlink()
        for trouble in (ValueError('OmniDeck 的登录没有读成：超过时间'), OSError('no browser')):
            with mock.patch.object(omnideck, 'read', side_effect=trouble):
                self.assertEqual(collect.signed_in(DAY), str(trouble))   # only a note, never a stop

    def test_voices_take_turns(self):
        import voices
        known = {k for p in voices.people() for k in p if k in ('x', 'youtube', 'bluesky', 'telegram', 'tiktok', 'truthsocial')}
        self.assertTrue(known and all(p['group'] in ('voice', 'politician', 'business') and p['country'] in core.sources()['countries'] and set(p) & known for p in voices.people()))
        memo = core.HOME / 'voices-seen.json'
        memo.unlink(missing_ok=True)
        got, everybody = voices.pages(DAY, 'x'), set(voices.accounts('x'))
        many = [g for g in got if g['what'].startswith('账号组：')]
        self.assertEqual({k for g in many for k in voices.members(g['url'])}, everybody)   # Phil, 2027-01-01: everything within five days; X reads everybody every day
        self.assertTrue(len(many) < 35 and all(len(voices.unquote(g['url']).split('q=')[1]) <= 512 for g in many))
        self.assertEqual((got[:len(many)], len(got) - len(many)), (many, core.config()['voices']['checks']))   # the searches first
        (event,) = voices.pages(DAY, 'x', [dict(place=dict(countries=['IR', 'US']))])
        self.assertTrue({voices.accounts('x')[k]['country'] for k in voices.members(event['url'])} <= {'IR', 'US'} and event['file'] == 'x--p1.json')
        core.put(DAY, 'social/x--v1.json', dict(site='x', url='https://x.com/a', what='政要：Some One', time='2027-01-02T09:00:00+00:00', text='\n'.join(['Home', 'Some One', '12 posts', 'Some One', '@A', 'President', 'Joined May 2011', 'Some One', '@A', '·', '5h', 'We will answer this decision tomorrow', '1.2K', 'Some One reposted', 'Other', '@other', '2h', 'The words of somebody else entirely', '7', 'Some One', '@A', 'Dec 18, 2026', 'An old post that is not news any more', '9', 'Some One', '@A', '1月1日', 'A second answer, longer than the first', 'Quote', 'Third', '@third', 'Jan 1', 'What was quoted is not their own word', 'You might like', 'World Body', '@wb', 'Recommended by the platform, not said'])))
        post = next(p for p in collect.read_pages(DAY)[0] if p.get('voice'))
        self.assertEqual((post['voice'], post['who']), ('Some One', 'politician'))
        self.assertEqual([p['text'] for p in collect.read_pages(DAY)[0] if p.get('voice')], ['We will answer this decision tomorrow', 'A second answer, longer than the first'])
        (core.folder(DAY) / 'social/x--v1.json').unlink()
        a, b = (next(p for p in voices.people() if p.get('x') and p['group'] == g) for g in ('politician', 'business'))
        url = voices.together('x', 'g1', [f"x:{a['x']}".lower(), f"x:{b['x']}".lower()])
        words = ['Home', 'Latest', a['name'], '@' + a['x'], '3h', 'Translated from Polish', 'The first statement of the day', '4', b['name'], '@' + b['x'], '5h', 'We close two of our five plants', 'Quote', 'Third', '@third', 'Jan 1', 'What a stranger said about it', '7', 'Else', '@else', '6h', 'Nobody asked for this one here', '=== AI NEWS ===', 'Home', a['name'], '@' + a['x'], '3h', 'The first statement of the day', '4', '=== AI NEWS ===', *['.'] * 120]
        core.put(DAY, 'social/x--g1.json', dict(site='x', url=url['url'], what=url['what'], time='2027-01-02T09:00:00+00:00', text='\n'.join(words)))
        posts, rows = collect.read_pages(DAY)
        self.assertEqual([(p['voice'], p['who'], p['text']) for p in posts if p.get('voice')], [(a['name'], 'politician', 'The first statement of the day'), (b['name'], 'business', 'We close two of our five plants')])
        voices.remember(rows)
        first = lambda: voices.members(voices.pages('2027-01-06', 'x')[0]['url'])
        self.assertEqual(voices.read_json(memo)[f"x:{a['x']}".lower()], dict(tried=DAY, read=DAY, last='2027-01-02', posts=1))
        with mock.patch.object(voices, 'LOUD', 1):   # whoever writes very much moves to the last group
            together = next(g for g in voices.groups('2027-01-06', 'x') if f"x:{a['x']}".lower() in g)
            self.assertEqual(set(together[-2:]), {f"x:{a['x']}".lower(), f"x:{b['x']}".lower()})
        done = first()
        voices.remember([dict(group=done, day='2027-01-05', seen={})])
        self.assertNotEqual(first(), done)   # what was not read on the last day comes first
        memo.unlink()
        gone = f"x:{a['x']}".lower()
        voices.remember([dict(account=gone, read='2027-01-01', last='2024-11-06'), dict(platform='X')])   # abandoned: its own page is looked at again later
        self.assertEqual((gone in voices.quiet('2027-01-02'), gone in voices.quiet('2027-04-02')), (True, False))
        look, had = [f"truthsocial:{n}" for n in range(12)], []
        with mock.patch.object(voices, 'accounts', lambda site: {k: k for k in look}):   # a platform without such a search: everybody within five days
            for n in range(5):
                day = f'2027-03-0{n + 1}'
                today = voices.turn(day, 'truthsocial')
                voices.remember([dict(opened=k, day=day) for k in today])
                self.assertEqual(voices.turn(day, 'truthsocial'), today)
                had += today
        self.assertEqual(sorted(had[:12]), sorted(look))
        memo.unlink()
        (core.folder(DAY) / 'social/x--g1.json').unlink()

    def test_social_media_through_omnideck(self):
        import sqlite3
        self.assertFalse(omnideck.linked()['found'])
        have = ['acc-' + c * 16 for c in 'ab']
        for p in have:
            (omnideck.HOME_OF / f'WebView2/EBWebView/WV2Profile_{p}').mkdir(parents=True)
        c = sqlite3.connect(omnideck.HOME_OF / 'omnideck.db')
        c.executescript(f"CREATE TABLE accounts(id INTEGER PRIMARY KEY, site, profile); CREATE TABLE settings(key, value); INSERT INTO settings VALUES('language','en-US');"
                        f"INSERT INTO accounts(site,profile) VALUES('x','{have[0]}'),('x','{have[1]}'),('tiktok','../../else'),('weibo','{have[1]}')")
        c.close()
        self.assertEqual(omnideck.accounts(), (dict(x=have[0], weibo=have[1]), 'en-US'))
        self.assertEqual(omnideck.linked()['have'], ['X', '微博'])
        x = next(p for p in core.config()['platforms'] if p['site'] == 'x')
        self.assertEqual([p['url'] for p in omnideck.pages(x, [], DAY) if not re.search('--[vg]', p['file'])], ['https://x.com/explore/tabs/trending'])
        self.assertEqual([p['file'] for p in omnideck.pages(x, [event(n) for n in range(1, 6)], DAY) if '--p' not in p['file']], ['x--1.json', 'x--2.json', 'x--3.json'])
        core.put(DAY, 'social/x--1.json', dict(site='x', url='https://x.com/captcha/?a', text='Please prove that you are a human being'))
        core.put(DAY, 'social/x--2.json', dict(site='x', url='https://x.com/search', text='A long enough line about the ceasefire'))
        posts, report = collect.read_pages(DAY)
        self.assertEqual((len(posts), [r['ok'] for r in report]), (1, [False, True]))

    def test_publishing_hour(self):
        at = lambda start, out: news.due_at('2027-01-05', dict(start=start, publish=out))[:16]
        self.assertEqual((at('07:00', '19:00'), at('22:00', '07:30')), ('2027-01-05T19:00', '2027-01-06T07:30'))

    def test_a_day_of_version_1_0(self):
        with core.edit(DAY) as r:
            for k in ('topics', 'pick', 'frame', 'screen', 'network', 'chinese', 'english', 'posts'):
                r['steps'].pop(k)
            r['status'] = 'WAITING'
        self.assertEqual(self.runner([])[0].run(), 'WAITING')
        self.assertEqual(news_ui.answer(dict(cmd='day', day=DAY, req=1))['order'], [k for k in news.ORDER if k not in ('topics', 'pick', 'frame', 'screen', 'network', 'chinese', 'english', 'posts')])
        with core.edit(DAY) as r:
            news.reset(r, 'voice')
        s = core.load(DAY)['steps']
        self.assertEqual([k for k in news.ORDER if s[k]['status'] == 'pending'], ['voice', 'film', 'check', 'posts', 'screen'])


def script_of(i, k, n=5):
    """A script that passes the checks."""
    share, kinds = tasks.share(n, k), {}
    for kind in ('full', 'short'):
        parts = ['news', 'causes', 'view', 'outlook'] if kind == 'full' else ['news']
        a, b, c, d = share[kind]
        w, z = round((a + b) / 2 / len(parts) / 3), round((c + d) / 2 / len(parts) / 3)
        kinds[kind] = [dict(id=f'{i}{kind[0]}{m}', event=i, part=p, head=two('Head', '标题'), en=[(tasks.number(core.config(), k, kind)['en'] + ' ' if m == 1 else '') + 'we ' * (w - 4 * (m == 1)), *['word ' * w] * 2], zh=[(tasks.number(core.config(), k, kind)['zh'] if m == 1 else '') + '我' * (z - 8 * (m == 1)), *['字' * z] * 2], visuals=[dict(type='chart', chart='time', event=i), dict(type='map', event=i)] if p == 'view' else [dict(type='image', asset=f'{i}a01') if m == 1 else dict(type='map', event=i)]) for m, p in enumerate(parts, 1)]
    return kinds


class Lines(unittest.TestCase):
    """A whole day with a made-up AI: what runs side by side, what is kept, what is repeated."""
    def setUp(self):
        import material, film
        self.kept = [(material, 'hunt', material.hunt)] + [(film, x, getattr(film, x)) for x in ('speak', 'make', 'check', 'screen')]
        make_day()
        for d in ('parts', 'picks', 'analysis'):
            shutil.rmtree(core.folder(DAY) / d, ignore_errors=True)
        with core.edit(DAY) as r:
            r.update(status='QUEUED', topics_ok='x')
            for k in news.ORDER[news.ORDER.index('analyse'):]:
                r['steps'][k] = dict(status='pending')
        self.calls, self.now, self.most, self.broken, self.refuse, self.lock = [], 0, 0, set(), {}, __import__('threading').Lock()

        def hunt(day, events, ready, *a, **kw):
            for e in events:
                core.put(day, f'assets/{e["id"]}.json', [dict(id=e['id'] + 'a01', name='Port', kind='image', src=e['id'], event=e['id'], seconds=0, fresh=True)])
                ready(e, 'ok')
        material.hunt, film.make, film.check, film.screen = hunt, lambda d, n: 'film', lambda d, n: 'check', lambda d, n: None
        film.speak = lambda day, *a: (core.put(day, 'timing.json', dict(unsure=[])), ('voice', ''))[1]

    def tearDown(self):
        for m, name, f in self.kept:
            setattr(m, name, f)

    def ai(self, p, text, cwd, log=None, **kw):
        import time
        name = Path(log).name.split('.')[0]
        with self.lock:
            self.calls.append(name)
            self.now += 1
            self.most = max(self.most, self.now)
        time.sleep(0.2)
        with self.lock:
            self.now -= 1
        if name in self.broken:
            raise news.cli.ServiceError(p, 'login', 'x')
        step, _, i = name.partition('-')
        if name in ('screen', 'script-frame') or step == 'analysis' or step == 'script' and '核查一件大事的脚本' in text:
            bad = self.refuse.pop(('screen' if name == 'screen' else 'review-' + name), None)
            core.put(DAY, f'verdicts/{name}.json', dict(verdict='revise' if bad else 'pass', summary='s', issues=[dict(event=bad, severity='major', where='w', detail='d')] if bad else []))
        elif step == 'analyse':
            core.put(DAY, f'analysis/{i}.json', dict(analysis(int(i[1:])), again=len(self.calls)))
        elif step == 'pick':
            core.put(DAY, f'picks/{i}.json', dict(id=i, picks=[dict(asset=i + 'a01', **{'from': 0, 'to': 0}, shows='x', use='both')]))
        elif step == 'script':
            core.put(DAY, f'parts/{i}.json', dict(script_of(i, int(i[1:]) - 1), again=len(self.calls)))
        elif step == 'network':
            core.put(DAY, f'networks/{i}.json', dict(net_of(int(i[1:])), again=len(self.calls)))
        elif step == 'material':
            core.put(DAY, 'footage-2.json' if i else 'footage.json', {f'e{n}': ['Havana', 'Cuba', 'tanker', 'port', 'embassy', 'press briefing'] for n in range(1, 6)})
        elif step in ('chinese', 'english'):
            lang = dict(chinese='zh', english='en')[step]
            new = core.get(DAY, f'langs/{i}-{lang}.json')
            if (step, i) == ('chinese', 'e5'):
                new = dict(shots=[])  # a role that fails: the words of the draft are used
            else:
                self.assertFalse({'zh', 'en'} & set(new['shots'][0]))  # one language only
                new['shots'][-1]['say'][-1] = new['shots'][-1]['say'][-1].replace('字', '话').replace('word', 'yarn')
            core.put(DAY, f'langs/{i}-{lang}.json', new)
        elif step == 'film':
            core.put(DAY, 'edit.json', dict(shots=[dict(id=s['id'], order=[2, 1], starts=[1, 2]) for _, s in tasks.edited(core.get(DAY, 'film.json'))]))
        elif step == 'posts':
            core.put(DAY, 'posts.json', {k: two(dict(title='Better title', text='Text', tags=[]), dict(title='更好的标题', text='文字', tags=[])) for k in ('full', 'short')})
        elif step == 'frame':
            shot = lambda **v: dict(head=two('H', '标'), en=['One.'], zh=['一。'], visuals=[v])
            post = lambda: dict(title='Title', text='Text', tags=[])
            core.put(DAY, 'frame.json', dict(open=dict(head=two('H', '标')), links=shot(type='chart', chart='clusters'), close=shot(type='card', title=two('a', '一'), lines=[two('b', '二')]), posts={k: two(post(), post()) for k in ('full', 'short')}))
        return dict(usage={}, seconds=1)

    def go(self):
        self.calls = []
        out = news.Runner(DAY, self.ai).run()
        return out, core.load(DAY)

    def test_side_by_side_and_only_once(self):
        out, r = self.go()
        self.assertEqual((out, r['error']), ('WAITING', None))
        self.assertGreaterEqual(self.most, 5)
        self.assertEqual(len(self.calls), 5 * 8 + 2 + 4 + 2 + 3)  # five lines (one editor asked three times), frame, pictures, film
        self.assertTrue(all(x['status'] == 'done' for x in r['steps'].values()))
        t = news_ui.answer(dict(cmd='day', day=DAY, req=1))['texts']
        self.assertEqual((sorted(t), [s['part'] for s in t['e1']['full']]), (['all', 'e1', 'e2', 'e3', 'e4', 'e5'], ['news', 'causes', 'view', 'outlook']))
        new, was = core.get(DAY, 'parts/e5.json')['short'][-1], core.get(DAY, 'drafts/e5.json')['short'][-1]
        self.assertEqual((new['zh'], 'yarn' in new['en'][-1], 'yarn' in was['en'][-1]), (was['zh'], True, False))
        self.assertIn('话', core.get(DAY, 'parts/e1.json')['short'][-1]['zh'][-1])
        import film as f
        film = core.get(DAY, 'film.json')
        self.assertEqual((film['posts']['full']['en']['title'], [v['type'] for v in f.edited(DAY, film)['full'][3]['visuals']]), ('Better title', [v['type'] for v in film['full'][3]['visuals']][::-1]))
        self.assertEqual((film['full'][0]['part'], film['full'][-1]['part'], len(film['full']), len(film['short'])), ('open', 'close', 5 * 4 + 3, 6))
        self.assertIn('film', self.calls)
        with core.edit(DAY) as x:  # Phil wants another script for one event
            news.reset(x, 'script', '短一点', event='e2')
        out, r = self.go()
        # the words and shots came out as before, so the work of the language editors and the cut stay
        self.assertEqual((out, self.calls), ('WAITING', ['script-e2', 'script-e2', 'posts', 'screen']))

    def test_a_fault_stops_only_its_own_line(self):
        self.broken = {'analyse-e3'}
        out, r = self.go()
        self.assertEqual((out, r['lines']['e1']['proof']['status'], r['lines']['e3']['analyse']['status']), ('BLOCKED', 'done', 'failed'))
        self.broken = set()
        out, r = self.go()
        self.assertEqual((out, sorted(self.calls)), ('WAITING', ['analyse-e3', 'analysis-e3', 'chinese-all', 'chinese-e3', 'english-all', 'english-e3', 'film', 'frame', 'network-e3', 'posts', 'screen', 'script-e3', 'script-e3', 'script-frame']))

    def test_the_screening_editor_sends_one_event_back(self):
        self.refuse = {'screen': 'e4', 'review-analysis-e1': 'e1'}
        out, r = self.go()
        self.assertEqual(out, 'WAITING')
        self.assertEqual([self.calls.count(x) for x in ('analyse-e1', 'analysis-e1', 'analyse-e2', 'script-e4', 'script-e5', 'screen', 'pick-e4')], [2, 2, 1, 4, 2, 2, 1])


class Rest(unittest.TestCase):
    setUp = Making.setUp

    def test_no_statistics_and_no_forecasts(self):
        ok = script_of('e2', 1)
        self.assertEqual(tasks.script_problems(DAY, core.config(), event(2), ok) if not core.put(DAY, 'picks/e2.json', dict(id='e2', picks=[dict(asset='e2a01', **{'from': 0, 'to': 0}, shows='x', use='both')])) and not core.put(DAY, 'assets/e2.json', [dict(id='e2a01', kind='image', seconds=0)]) else 0, [])
        def wrong(part, zh, **v):
            f = copy.deepcopy(ok)
            s = next(s for s in f['full'] if s['part'] == part)
            s['zh'][1] = zh + s['zh'][1][len(zh):]  # the first sentence begins with the number of the story
            s['visuals'] = [*s['visuals'][1:], v] if v else s['visuals']
            return '；'.join(tasks.script_problems(DAY, core.config(), event(2), f))
        for t in ('我们预计会打', '概率约为', '有35%的可能'):
            self.assertIn('预测的数据', wrong('view', t))
        self.assertEqual(wrong('news', '央行说降息概率'), '')  # what others say is news
        self.assertIn('书面语', wrong('news', '据悉'))
        self.assertTrue(wrong('news', '', type='chart', chart='sources', event='e2'))
        self.assertIn('来龙去脉图', wrong('view', '', type='map', event='e2'))

    def test_nobody_says_that_they_may_be_wrong(self):
        for t in ('要是哪国军队过了边境不走，那就是我看错了。', '要是全送去了，就是我看错了。', '要是不比去年11月少，我就看错了。', '不过，这回我也可能看错。', '这回我们也可能看错。', '要是之后一个礼拜都没导弹，我就得重新想想了。', '如果不是这样，就是我判断错了。',
                  "If either army crosses and stays, I'm wrong.", 'If he’s sent Congress the lot by then, I’m wrong.', 'If not, I was wrong.', 'I could be wrong, though.', "I've got it wrong.", 'I got it wrong.', "I'll think again.", "I'll have another think.", 'That would prove me wrong.'):
            self.assertTrue(tasks.UNSAY.search(t), t)
            self.assertIn('可能看错', '；'.join(tasks.tone([('x', dict(zh=[t], en=[t]))], lambda s: False)), t)
        for t in ('赖清德说，特朗普讲芯片，讲得不对。', '台湾领导人赖清德说，这话讲错了。', '1971年，有个大国改了主意，一夜就谈成了。', '你会急着劝国内松口吗？', '我觉得武器更要紧。', '我更关心下一款车在哪儿造。', 'Lai Ching-te, said Donald Trump was wrong about Taiwan’s computer chips.',
                  'Would you ask your government to think again?', "I think that matters more.", 'I’d watch where car makers build their next model.'):
            self.assertFalse(tasks.UNSAY.search(t), t)

    def test_network_rules_and_picture(self):
        a, cfg = analysis(1), core.config()
        self.assertEqual(tasks.network_problems(DAY, cfg, event(1)), [])
        def wrong(change):
            n = net_of(1)
            change(n)
            core.put(DAY, 'networks/e1.json', n)
            return '；'.join(tasks.network_problems(DAY, cfg, event(1)))
        self.assertIn('n1', wrong(lambda n: n['events'][0].update(when='2028')))
        self.assertIn('n1', wrong(lambda n: n['events'][0].update(rests_on=['P9'])))
        self.assertIn('至少 2 个来自 P', wrong(lambda n: n['events'][0].update(rests_on=['F1'])))
        self.assertIn('没有连线', wrong(lambda n: n.update(links=n['links'][:6])))
        self.assertIn('next', wrong(lambda n: n['next']['title'].update(zh='概率六成')))
        g = network.of_event(net_of(1), a)
        at = {n['id']: n for n in g['nodes']}
        self.assertEqual(([at[f'n{k}']['step'] for k in range(1, 6)], at['next']['step'], at['t1']['step']), ([0, 1, 2, 3, 4], 5, 2))
        self.assertEqual((at['n1']['influence'], at['next']['influence']), (2 + 2 + 2, 1 + 2))
        one = [network.picture((1920, 1080), 'time', g, 'zh').tobytes() for _ in range(2)]
        self.assertEqual(one[0], one[1])
        self.assertEqual(len(list(network.frames((1920, 1080), 'time', g, 'en', 1))), 25)
        boxes, _, _ = network.in_columns(g, (60, 218, 1860, 865), 'zh')
        self.assertTrue(all(218 <= y and y + h <= 866 for _, y, h in boxes.values()))

    def test_the_language_may_change_but_not_the_film(self):
        f = script_of('e2', 1)
        def check(change, lang='zh'):
            new = tasks.lines(f, 'e2', lang)
            change(new['shots'][0])
            core.put(DAY, f'langs/e2-{lang}.json', new)
            return tasks.language_problems(DAY, 'e2', lang, f, lambda g: [])
        self.assertEqual(check(lambda s: s['say'].__setitem__(0, '换个说法')), [])
        self.assertIn('12', check(lambda s: s['say'].__setitem__(0, '死了 12 人'))[0])
        self.assertIn('句数', check(lambda s: s['say'].pop())[0])
        self.assertEqual(check(lambda s: s.update(head='New head'), 'en'), [])
        g = tasks.relined(f, 'e2', 'en', core.get(DAY, 'langs/e2-en.json'))
        self.assertEqual((g['full'][0]['head'], g['full'][0]['zh'], f['full'][0]['head']['en']), (dict(f['full'][0]['head'], en='New head'), f['full'][0]['zh'], 'Head'))

    def test_two_editors_and_plain_language(self):
        """Phil: nothing translated, the simplest spoken words, Chinese as Chinese people say it, English as Australians say it."""
        cfg = core.config()
        roles = {r['id']: r['name'] for r in cfg['roles']}
        self.assertEqual([(k, w) for k, _, w in news.STEPS if w in ('N13', 'N14')], [('chinese', 'N13'), ('english', 'N14')])
        self.assertEqual((roles['N13'], roles['N14']), ('中文语言编辑', '澳洲英语编辑'))
        zh, en = (tasks.language(DAY, cfg, 'e2', l, event(2)) for l in ('zh', 'en'))
        self.assertTrue(tasks.MANDARIN in zh and tasks.AUSSIE not in zh and tasks.AUSSIE in en and tasks.MANDARIN not in en)
        for text in (tasks.script(DAY, cfg, event(2), []), tasks.frame(DAY, cfg, [])):
            self.assertTrue(tasks.MANDARIN in text and tasks.AUSSIE in text and '不翻译' in text)
        said = lambda l, t: '；'.join(tasks.tone([('x', dict(head=two('H', '标'), en=[t] if l == 'en' else [], zh=[t] if l == 'zh' else []))], lambda s: False))
        for t in ('He said the defense budget', 'up seven percent', 'It had gotten worse', 'Well, mate'):
            self.assertIn('澳大利亚', said('en', t))
        for t in ('the defence budget', 'the Labor Party', 'seven per cent', 'the Pentagon, or Department of Defense'):
            self.assertEqual(said('en', t), '')
        self.assertIn('书面语', said('zh', '美军对船厂进行了打击'))
        f = script_of('e2', 1)
        for s in f['full']:
            s['zh'][2] = '我觉得' + s['zh'][2][3:]
        core.put(DAY, 'picks/e2.json', dict(id='e2', picks=[dict(asset='e2a01', **{'from': 0, 'to': 0}, shows='x', use='both')])), core.put(DAY, 'assets/e2.json', [dict(id='e2a01', kind='image', seconds=0)])
        self.assertIn('最多 1 次', '；'.join(tasks.script_problems(DAY, cfg, event(2), f)))

    def test_nothing_between_the_date_and_the_first_story(self):
        cfg, card = core.config(), dict(type='card', title=two('a', '一'), lines=[two('b', '二')])
        shot = lambda v: dict(head=two('H', '标'), en=['One.'], zh=['一。'], visuals=[v])
        post = lambda: {l: dict(title='Title', text='Text', tags=[]) for l in ('en', 'zh')}
        f = dict(open=dict(head=two('H', '标')), links=shot(dict(type='chart', chart='clusters')), close=shot(card), posts=dict(full=post(), short=post()))
        self.assertEqual(tasks.frame_problems(DAY, cfg, f), [])
        self.assertIn('后面不加话', '；'.join(tasks.frame_problems(DAY, cfg, dict(f, open=dict(f['open'], en=['x'], zh=['有个问题我一直放不下'])))))
        core.put(DAY, 'frame.json', f)
        for n in range(1, 6):
            core.put(DAY, f'parts/e{n}.json', script_of(f'e{n}', n - 1))
        tasks.assemble(DAY)
        film, g = core.get(DAY, 'film.json'), tasks.greeting(DAY, cfg, 5, 'full')
        self.assertEqual([film['full'][0][l] for l in ('en', 'zh')], [g['en'], g['zh']])
        self.assertTrue(film['full'][1]['zh'][0].startswith('今天分享的第一件新闻'))

    def test_pictures_follow_the_sentences(self):
        import film
        s, row = dict(visuals=[1, 2], starts=[1, 3], en=['a'] * 3), dict(frames=300, marks=[[0, 2], [2.2, 5], [5.4, 11]])
        self.assertEqual(film.spans(s, row), [int((5.4 - film.EXTRA) * 25), 300 - int((5.4 - film.EXTRA) * 25)])
        self.assertEqual(film.spans(dict(s, starts=None), row), [150, 150])

    def test_second_search(self):
        core.put(DAY, 'collect.json', dict(start='2027-01-04T00:00:00+00:00', end='2027-01-05T00:00:00+00:00', items=1))
        core.put(DAY, 'items.json', [dict(url='https://a.example/1', outlet='a.example', title='Old')])
        row = lambda url, **k: dict(dict(event='flood', title='Great flood hits northern France', url=url, outlet='B', country='FR', time='2027-01-04T10:00:00Z', lang='en'), **k)
        rows = [row('https://a.example/1'), row('https://b.example/2'), row('https://b.example/3', time='2027-01-01T10:00:00Z'), row('https://c.example/4', title='A story that no page tells')]
        core.put(DAY, 'more.json', dict(summary='s', found=rows))
        self.assertEqual(tasks.collect_problems(DAY, core.config()), [])
        core.put(DAY, 'more.json', dict(summary='s', found=[row('ftp://x'), row('https://b.example/2', country='Atlantis')]))
        self.assertEqual(len(tasks.collect_problems(DAY, core.config())), 2)
        kept, collect.fetch = collect.fetch, lambda *a, **k: '<h1>Great flood hits the north of France</h1>'.encode()
        try:
            self.assertEqual(collect.again(DAY, rows), 1)
        finally:
            collect.fetch = kept
        x = core.get(DAY, 'items.json')[-1]
        self.assertEqual((x['url'], x['country'], x['continent'], x['event']), ('https://b.example/2', 'FR', 'EU', 'flood'))

    def test_what_few_media_tell_reaches_the_editor(self):
        d = '2027-01-06'
        core.folder(d).mkdir(parents=True)
        end = '2027-01-06T00:00:00+00:00'
        rows = [dict(id=f'i{n}', title=f'Story {n // 4}', text='', url=f'https://m{n}.example/', time='2027-01-05T20:00:00+00:00', outlet=f'm{n}', country='FR', continent='EU', lang='en', kind='general', world=False) for n in range(4 * core.config()['events'][0])]
        rows.append(dict(rows[0], id='x', title='Epidemic', url='https://x.example/', outlet='x', country='KE', continent='AF', kind='search', event='epidemic'))
        core.put(d, 'items.json', rows), core.put(d, 'collect.json', dict(start='2027-01-05T00:00:00+00:00', end=end)), core.put(d, 'social.json', []), core.put(d, 'official.json', [])

        def vectors(texts):
            v = np.zeros((len(texts), 64), dtype='float32')
            for n, t in enumerate(texts):
                v[n, 63 if t.startswith('Epidemic') else int(t.split('.')[0].split()[1])] = 1
            return v
        with mock.patch.object(analyse, 'vectors', vectors):
            analyse.cluster(d)
        c = [x for x in core.get(d, 'candidates.json') if x.get('added')]
        self.assertEqual([(x['added'], x['outlets'], x['items']) for x in c], [('epidemic', 1, ['x'])])
        tasks.brief(d)
        self.assertIn('【检索员补充：epidemic】', (core.folder(d) / 'candidates.md').read_text('utf-8'))
        ev = [dict(id=f'e{n + 1}', candidates=[f'c{n + 1:02d}']) for n in range(core.config()['events'][0])]
        names = {x['id'] for x in core.get(d, 'candidates.json')}
        core.put(d, 'events.json', dict(events=ev, left_out=[]))
        said = lambda: any('检索员补充' in p for p in tasks.select_problems(d, core.config()))
        self.assertTrue(said() or c[0]['id'] in {x for e in ev for x in e['candidates']})
        core.put(d, 'events.json', dict(events=ev, left_out=[dict(candidate=c[0]['id'], why='small')]))
        self.assertFalse(said())
        shutil.rmtree(core.folder(d))

    def test_trend(self):
        end = datetime(2027, 1, 5, tzinfo=timezone.utc)
        t = analyse.trend([end - timedelta(hours=h, minutes=1) for h in (0, 0, 1, 2, 3, 9)], end)
        self.assertEqual((t['state'], t['last6'], t['peak'], sum(t['hours'])), ('rising', 5, 23, 6))


def tone(*parts):
    """Sound made of (seconds, loud or not)."""
    rng = np.random.default_rng(1)
    return np.concatenate([np.sin(np.arange(int(t * 24000)) / 24000 * 2 * np.pi * 110) * 0.3 if loud else rng.normal(0, 0.0003, int(t * 24000)) for t, loud in parts]).astype('float32')


class Voice(unittest.TestCase):
    def test_no_holes_inside_a_shot(self):
        raw, out, most = TMP / 'raw.wav', TMP / 'flow.wav', core.config()['voice']['pause']
        narrator.write(raw, tone((0.5, 0), (2, 1), (0.9, 0), (1, 1), (0.2, 0), (1, 1), (1.4, 0)))
        narrator.flow(raw, out, most)
        a = narrator.read(out)
        pauses = [(e - s) / 24000 for s, e in narrator.still(a, 0.05) if s and e < len(a) - 240]
        self.assertEqual(len(pauses), 2)
        self.assertLessEqual(max(pauses), most + 0.03)
        self.assertAlmostEqual(min(pauses), 0.2, delta=0.03)  # a short breath stays as it was
        self.assertAlmostEqual(len(a) / 24000, 4 + most + 0.2 + 0.06, delta=0.06)

    def test_no_holes_between_shots(self):
        import film
        v, shots = core.config()['voice'], [dict(event=e) for e in (None, 'e1', 'e1', 'e2', None)]
        p = [film.after(shots, k) for k in range(5)]
        self.assertEqual(p, [v['between_stories'], v['between_shots'], v['between_stories'], v['between_stories'], v['end']])
        self.assertLess(max(p[:-1]) + film.LEAD + 0.06, 0.6)

    def test_principles_are_fixed(self):
        """Phil, 2027-01-01: the principles as they are now are fixed. Whoever changes them without him fails here and nothing is synced."""
        self.assertEqual(news.drift(), [])
        kept, core.json.loads = core.json.loads, lambda t, **kw: (lambda x: dict(x, voice={}, rules=[], telling={}) if isinstance(x, dict) and 'limits' in x and 'voice' in x else x)(kept(t, **kw))
        try:
            self.assertEqual(news.drift(), ['voice', 'telling', 'rules'])
            self.assertEqual((core.config()['voice']['start'], bool(core.config()['rules']), bool(core.config()['telling'])), (2.0, True, True))  # what is fixed still counts
        finally:
            core.json.loads = kept

    def test_picture_first_then_the_voice(self):
        """Phil could not hear "大家好": players and headphones need a moment to wake up."""
        import film
        self.assertGreaterEqual(core.config()['voice']['start'], 1.5)
        self.assertEqual([film.before(k) for k in range(3)], [core.config()['voice']['start'], film.LEAD, film.LEAD])

    def test_what_is_in_the_subtitle_must_be_heard(self):
        import film
        D = '2031-05-05'
        shots = dict(full=[dict(id='open', zh=['大家好，欢迎来到这里。', '今天是星期一。'], en=['Hello, and welcome.', 'Today is Monday.'])], short=[dict(id='open', zh=['大家好，这里是新闻。'], en=['Hello, this is the news.'])])
        core.put(D, 'film.json', shots)
        rows = {f'{k}-{l}': [dict(start=0, frames=160, marks=[[2, 4], [4.2, 6]][:len(shots[k][0][l])])] for k in shots for l in ('en', 'zh')}
        say = dict(zh=dict(full=[[2, 2.6, '大家好'], [2.7, 4, '欢迎来到这里'], [4.3, 5.8, '今天是星期一']], short=[[2, 2.6, '大家好'], [2.7, 4, '这里是新闻']]), en=dict(full=[[2, 2.5, 'Hello'], [2.6, 4, 'and welcome'], [4.3, 5.8, 'Today is Monday']], short=[[2, 2.5, 'Hello'], [2.6, 4, 'this is the news']]))
        def run():
            def hear(files, lang, work):
                out = {}
                for f in files:
                    whole = say[lang]['full' if 'full' in (next((c[3] for c in cuts if c[0] == Path(f).name), Path(f).name)) else 'short']
                    cut = next((c for c in cuts if c[0] == Path(f).name), None)
                    w = [x for x in whole if not cut or cut[1] <= (x[0] + x[1]) / 2 <= cut[1] + cut[2]]
                    out[f] = dict(text=' '.join(x[2] for x in w), words=w)
                return out
            cuts = []
            def ffmpeg(*a, **kw):
                if 'again' in Path(a[-1]).name:
                    cuts.append((Path(a[-1]).name, float(a[1]), float(a[3]), Path(a[5]).name))
            kept = film.ffmpeg, film.narrator.hear
            film.ffmpeg, film.narrator.hear = ffmpeg, hear
            try:
                return film.unheard(D, dict(shots=rows, unsure=[]))
            finally:
                film.ffmpeg, film.narrator.hear = kept
        self.assertEqual(run(), {k: [] for k in rows})
        say['zh']['short'].pop(0)  # the greeting is missing, the rest is there
        say['en']['full'].pop()  # a whole sentence is missing
        bad = run()
        self.assertEqual([len(bad[k]) for k in ('full-en', 'short-en', 'full-zh', 'short-zh')], [1, 0, 0, 1])
        self.assertIn('大家好', bad['short-zh'][0])
        self.assertIn('Today is Monday', bad['full-en'][0])

    def test_every_sentence_is_found_in_the_passage(self):
        a = tone((2, 1), (0.25, 0), (1.5, 1), (0.25, 0), (1, 1))
        words = [[0, .7, '美国'], [.7, 1.4, '轰炸'], [1.4, 2, '哈瓦那'], [2.3, 3, '2027'], [3, 3.2, '年'], [3.2, 3.75, '开始'], [4, 5, '没有人知道']]
        m = narrator.sentences(['美国轰炸哈瓦那。', '二零二七年开始。', '没有人知道。'], dict(words=words), 'zh', a)
        for (x, y), q in zip(((0, 2), (2.25, 3.75), (4, 5)), m):
            self.assertAlmostEqual(q['a'], x, delta=0.05)
            self.assertAlmostEqual(q['b'], y, delta=0.05)
            self.assertEqual(q['alike'], 1)
        m = narrator.sentences(['美国轰炸哈瓦那。', '二零二七年开始。', '没有人知道。'], dict(words=words[:3] + words[6:]), 'zh', a)
        self.assertLess(m[1]['alike'], 0.8)  # a sentence that was left out is noticed
        self.assertTrue(all(x['a'] < x['b'] for x in m))

    def test_a_shot_is_spoken_in_one_go(self):
        import film
        make_day()
        s = dict(zh=['先说这件事', '“它”很重要。'], en=['First this', 'It matters.'])
        self.assertEqual([film.passage(DAY, s, l) for l in ('zh', 'en')], ['先说这件事。它很重要。', 'First this. It matters.'])
        self.assertEqual([film.spoken('PL&RS', l) for l in ('zh', 'en')], ['P L 和 R S', 'P L and R S'])  # the channel's name is heard every day
        self.assertEqual(narrator.alike(film.spoken('这里是 PL&RS 频道。', 'zh'), '这里是PL和RS频道', 'zh'), 1)

    def test_opening_and_numbers_are_fixed(self):
        cfg = core.config()
        g = tasks.greeting('2027-01-02', cfg, 9, 'full')
        self.assertIn('PL&RS', g['zh'][0] + g['en'][0])
        self.assertIn('2027年1月2日，星期六', g['zh'][1])
        self.assertIn('Saturday, the 2nd of January, 2027', g['en'][1])
        self.assertTrue('九件新闻' in g['zh'][2] and 'nine stories' in g['en'][2])
        for kind in ('full', 'short'):
            for n in range(cfg['events'][0], cfg['events'][1] + 1):
                x = tasks.greeting('2027-01-11-t1', cfg, n, kind)
                self.assertTrue(all(len(x['zh']) == len(x['en']) < 4 for _ in x))
                self.assertIn('1月11日', ''.join(x['zh']))
                self.assertIn('the 11th of January', ' '.join(x['en']))
            self.assertIn('第十件新闻', tasks.number(cfg, 9, kind)['zh'])

    def test_a_story_without_its_number_is_refused(self):
        make_day()
        core.put(DAY, 'picks/e2.json', dict(id='e2', picks=[dict(asset='e2a01', **{'from': 0, 'to': 0}, shows='x', use='both')])), core.put(DAY, 'assets/e2.json', [dict(id='e2a01', kind='image', seconds=0)])
        ok = script_of('e2', 1)
        self.assertEqual(tasks.script_problems(DAY, core.config(), event(2), ok), [])
        for kind, l in (('full', 'zh'), ('full', 'en'), ('short', 'zh'), ('short', 'en')):
            f = copy.deepcopy(ok)
            f[kind][0][l][0] = f[kind][0][l][1]
            self.assertIn('的第一句必须以', '；'.join(tasks.script_problems(DAY, core.config(), event(2), f)))
        f = copy.deepcopy(ok)
        for x in f['full']:
            x['zh'] = [t.replace('我', '字') for t in x['zh']]
        self.assertIn('听起来像播报', '；'.join(tasks.script_problems(DAY, core.config(), event(2), f)))

    def test_no_two_stories_sound_alike(self):
        make_day()
        core.put(DAY, 'picks/e2.json', dict(id='e2', picks=[dict(asset='e2a01', **{'from': 0, 'to': 0}, shows='x', use='both')])), core.put(DAY, 'assets/e2.json', [dict(id='e2a01', kind='image', seconds=0)])
        for l, t in (('zh', '我一直在想这件事'), ('en', 'So I keep coming back to it'), ('zh', '最有力的反对意见是这样'), ('en', 'The best argument against me')):
            f = copy.deepcopy(script_of('e2', 1))
            f['full'][2][l][1] = t + f['full'][2][l][1][len(t):]
            self.assertIn('套话', '；'.join(tasks.script_problems(DAY, core.config(), event(2), f)), t)
        ways = [tasks.script(DAY, core.config(), event(n), []) for n in range(1, 6)]
        self.assertTrue(all(tasks.WAYS[k] in w and tasks.DOUBTS[k] in w for k, w in enumerate(ways)))
        self.assertEqual((len(set(tasks.WAYS)), len(set(tasks.DOUBTS))), (10, 10))

    def test_new_rules_for_the_language_mean_new_scripts(self):
        was = tasks.style()
        with mock.patch.object(tasks, 'LANGUAGE', tasks.LANGUAGE + '.'):
            self.assertNotEqual(was, tasks.style())

    def test_the_opening_shows_every_story(self):
        import draw
        spec = dict(title=two('Today: ten stories', '今天分享十件新闻'), lines=[two('A rather long headline of forty-eight letters max', '一条比较长的新闻标题')] * 10)
        for size in ((1920, 1080), (1080, 1920)):
            pages = [draw.agenda(size, spec, 'en', k) for k in (0, 5, 10)]
            self.assertEqual(len({x.tobytes() for x in pages}), 3)
            box = __import__('PIL.ImageChops', fromlist=['x']).difference(pages[0], pages[2]).getbbox()
            self.assertLessEqual(box[3], draw.area(size)[3] + 6)

    def test_misread_is_told_from_misspelt(self):
        same = lambda a, b, l='zh': narrator.alike(a, b, l)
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
        for text, whole in (('习近平口气放软，赖清德反驳特朗普', '特朗普'), ('他说导弹很快就能打到美国本土去', '美国'), ('苏丹说无人机来自埃塞俄比亚境内', '埃塞俄比亚'), ('哈马斯必须在4月15日前交出武器', '哈马斯')):
            for wide in range(6, 16):  # a line ends between words, wherever the edge is
                rows = draw.wrap(text, F, wide)
                self.assertEqual(''.join(rows), text)
                self.assertTrue(any(whole in r for r in rows), rows)
                self.assertLessEqual(max(map(len, rows)), wide + 1)
        self.assertEqual(draw.plain('UN’s “first”'), 'UN\'s "first"')
        self.assertEqual(draw.plain('他说“可以”'), '他说“可以”')
        for wide in range(4, 14):  # an opening mark goes with its word, a date stays in one piece
            self.assertFalse([r for r in draw.wrap('他说“放手行动”，但不一定入侵', F, wide) if r.endswith('“')])
            self.assertTrue(wide < 6 or any('4月15日' in r for r in draw.wrap('以方宣布4月15日期限', F, wide)))
        f = draw.font(27, True)
        for text in ('Council recommends Waldheim', 'All seven candidates still in', 'Interim chief likely still in on 1 March'):
            self.assertEqual(' '.join(draw.even(text, f, 235)), text)
        f = draw.font(44, True)
        for text in ('特朗普在信中称空袭“有限、克制、有计划”，但没有说明美军的戒备会持续多久。', 'The Foreign Minister said its forces are “loaded and locked” to confront any new aggression now.'):
            rows, plain = draw.even(text, f, 1400), draw.wrap(text, f, 1400)
            self.assertEqual((len(rows), re.sub(r'\s', '', ''.join(rows))), (len(plain), re.sub(r'\s', '', ''.join(plain))))
            self.assertLessEqual(max(map(f.getlength, rows)), 1400)
            self.assertGreater(f.getlength(rows[-1]), 300)
        import network
        for name in ('美国开始卡古巴石油', '美军空袭哈瓦那船厂', '美国给扩产车企降税'):  # no single character on a line of its own
            f, rows, _ = network.words_of(dict(kind='event', name=dict(zh=name)), 'zh', 235, 27)
            self.assertEqual((''.join(rows), min(map(len, rows)) > 2), (name, True))
        import material
        self.assertEqual([material.maker(x) for x in ('This file comes from the website of the President of the Russian Federation and ', '[null Courtesy]', 'http://www.president.gov.ua/', 'Anonymous Unknown author', 'The Presidential Press and Information Office .', 'J. Cook for US National Park Service')],
                         ['kremlin.ru', 'Wikimedia Commons', 'president.gov.ua', 'Unknown author', 'The Presidential Press and Information Office', 'J. Cook for US National Park Service'])

    def test_pace(self):
        self.assertAlmostEqual(clone.weight('停火延长到2027年', 'zh'), 10)
        self.assertGreater(clone.weight('In 2027', 'en'), 15)


if __name__ == '__main__':
    try:
        unittest.main(verbosity=1)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
