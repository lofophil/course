"""AI Joke · sends out exactly the film that Phil has watched, to the platforms he ticked, at the time he chose, and keeps the programs
of this workflow in his course repository. Nothing goes out without his approval of this one film.

YouTube is used directly (Shorts), TikTok, Instagram, Facebook and X through Socialync, as in AI Course. The platforms themselves hold
the film until its time, so this computer need not be on then. The film is never put on the OzAtlas website.

    python publish.py run <day>     send what was approved, and ask whether it went out
    python publish.py look          ask about all films that should be out by now
    python publish.py sync          programs to the course repository"""
import sys, time, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from datetime import timezone
from core import *
from common import ROOT
import keys, youtube, publisher, gitsync

NAMES = dict(youtube='YouTube Shorts', tiktok='TikTok', instagram='Instagram', facebook='Facebook', x='X')
SOCIAL = ('tiktok', 'instagram', 'facebook', 'x')
LEAST = 20  # minutes from the approval to a chosen time; YouTube wants 15
PAUSE = time.sleep  # replaced in the tests
CODE = ('README.md', '设计方案.md', 'config/*.json', 'engine/*.py', 'engine/*.ps1', *('app/' + x for x in ('*.js', '*.css', '*.html', '*.cs', '*.ps1')))


def need(ok, why):
    if not ok:
        raise ValueError(why)


def zulu(t):
    return datetime.fromisoformat(t).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def plan_of(day):
    return get(day, 'publish.json')


def problems(day=None):
    """Why a platform cannot be used now: {channel: reason}."""
    opt, out = options(), {}
    if not keys.bound('youtube'):
        out['youtube'] = '还没有绑定 YouTube'
    for ch in SOCIAL:
        if not keys.bound('social'):
            out[ch] = '还没有绑定 Socialync'
        elif not opt['profile']:
            out[ch] = '请先在「平台和定时」读取账号'
        elif not opt['accounts'].get(ch):
            out[ch] = 'Socialync 资料组里没有连接这个平台'
    seconds = (get(day, 'report.json') or {}).get('seconds', 0) if day else 0
    if 'x' not in out and seconds > config()['publishing']['x_seconds']:
        out['x'] = f'短片 {seconds:.0f} 秒，X 最长 {config()["publishing"]["x_seconds"]} 秒'
    return out


def approve(day, channels, at=None):
    """Phil has watched the film. at: local time, or None for at once. Freezes the film and its words."""
    need(not trial(day), '测试做的短片不会发布。要发布，请在剧本库里把这个剧本定为下一集')
    bad, opt, chosen = problems(day), options(), [c for c in NAMES if c in set(channels or [])]
    need(chosen, '请至少勾选一个平台')
    for c in chosen:
        need(c not in bad, f'{NAMES[c]}：{bad.get(c)}')
    if at:
        try:
            when = datetime.fromisoformat(at).astimezone()
        except ValueError:
            raise ValueError('请选择发布日期和时间') from None
        now_ = datetime.now().astimezone()
        need(now_ + timedelta(minutes=LEAST) <= when <= now_ + timedelta(days=30), f'发布时间要在 {LEAST} 分钟以后、30 天以内；想马上发布请点“立刻发布”')
        at = when.isoformat(timespec='seconds')
    with edit(day) as r:
        need(r['status'] == 'WAITING' and all(x['status'] == 'done' for x in r['steps'].values()), '这一集还没有做好，或已经批准')
        p, film, old = get(day, 'posts.json'), folder(day) / 'film.mp4', plan_of(day) or {}
        mark = sha(film)
        need((get(day, 'report.json') or {}).get('sha256') == mark, '成片和检查过的版本不同，请重新合成')
        post = lambda: dict(key='short', file='film.mp4', sha256=mark, title=p['youtube']['title'], text=p['social']['text'], when=zulu(at) if at else publisher.soon())
        plan = dict(id='J-' + day, day=day, approved=now(), at=at, state={c: 'PENDING' for c in chosen}, errors={}, film=dict(file='film.mp4', sha256=mark), revisions=(old.get('revisions') or []) + ([old['approved']] if old else []),
                    youtube=dict(title=p['youtube']['title'], text=p['youtube']['text'], tags=p['youtube']['tags'], channel=youtube.channel() if 'youtube' in chosen else None))
        before = old.get('youtube') or {}
        if before.get('post') and old['film']['sha256'] == mark and before['title'] == plan['youtube']['title']:
            plan['youtube']['post'], plan['youtube']['again'] = before['post'], True  # taken back earlier: it lies there, private
        social = [c for c in chosen if c in SOCIAL]
        plan['publish'] = dict(profile=opt['profile'], tiktok_privacy=opt['tiktok_privacy'], accounts=opt['accounts'], channels={c: dict(name=NAMES[c], now=not at, state='PENDING', posts=[post()]) for c in social})
        put(day, 'publish.json', plan)
        r.update(status='APPROVED', approved=now(), error=None)
        say(r, 'Phil 批准发布：' + '、'.join(NAMES[c] for c in chosen) + ('，时间 ' + at[:16].replace('T', ' ') if at else '，立刻发布'))
    save_options(channels=chosen)  # ticked again next time


# ---------------------------------------------------------------- YouTube

def upload(data, p, when, note):
    """Like youtube.upload, as comedy. The people and voices are synthetic, and YouTube is told so."""
    cfg = config()['publishing']
    access = youtube.token(youtube.account())
    need(youtube.whose(access)['id'] == (p.get('channel') or {}).get('id'), '绑定的 YouTube 频道与批准时不同，请重新确认')
    body = json.dumps(dict(snippet=dict(title=p['title'], description=p['text'], tags=p['tags'], categoryId=cfg['youtube_category'], defaultLanguage='en', defaultAudioLanguage='en'),
                           status=dict(**(dict(privacyStatus='private', publishAt=when) if when else dict(privacyStatus='public')), selfDeclaredMadeForKids=False, containsSyntheticMedia=cfg['youtube_synthetic'], embeddable=True)), ensure_ascii=False).encode()
    status, head, raw = youtube.send('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', {
        'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Length': str(len(data)), 'X-Upload-Content-Type': 'video/mp4'}, body)
    need(status == 200 and head.get('location'), youtube.problem(status, raw))
    place, at, failed, total = head['location'], 0, 0, len(data)
    while True:
        try:
            if failed:  # ask how much arrived
                status, head, raw = youtube.send('PUT', place, {'Content-Range': f'bytes */{total}', 'Content-Length': '0'}, b'')
            else:
                part = data[at:at + youtube.PART]
                status, head, raw = youtube.send('PUT', place, {'Content-Type': 'video/mp4', 'Content-Range': f'bytes {at}-{at + len(part) - 1}/{total}'}, part)
        except (RuntimeError, ValueError):
            raise
        except Exception:
            status, raw = 0, b''
        if status in (200, 201):
            return json.loads(raw)['id']
        if status == 308:
            at, failed = int(head['range'].split('-')[1]) + 1 if head.get('range') else 0, 0
            note(f'上传 YouTube {at / total:.0%}')
            continue
        need(not status or status >= 500, youtube.problem(status, raw))
        failed += 1
        if failed > 8:
            raise youtube.Unknown('上传多次中断，下次会先到频道核对，再决定是否重传')
        youtube.WAIT(min(2 ** failed, 60))


def timed(video, when, public=False):
    """Another time for a private film on YouTube; without a time it stays private, or becomes public at once."""
    if public:
        return youtube.release(video)
    access = youtube.token(youtube.account())
    found = next((v for v in youtube.ask('videos', access, part='status', id=video).get('items') or [] if v['id'] == video), None)
    need(found, '在 YouTube 上找不到这个视频')
    need(found['status'].get('privacyStatus') != 'public', '这个视频在 YouTube 上已经公开，不能撤回')
    keep = {k: found['status'][k] for k in ('embeddable', 'license', 'publicStatsViewable', 'selfDeclaredMadeForKids', 'containsSyntheticMedia') if k in found['status']}
    status, _, raw = youtube.send('PUT', youtube.API + 'videos?part=status', {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json; charset=UTF-8'},
                                  json.dumps(dict(id=video, status=dict(keep, privacyStatus='private', **(dict(publishAt=when) if when else {})))).encode())
    need(status == 200, youtube.problem(status, raw))


def to_youtube(day, plan, save, note):
    p = plan['youtube']
    when = zulu(plan['at']) if plan['at'] else None
    need(not when or datetime.fromisoformat(plan['at']) > datetime.now().astimezone() + timedelta(minutes=5), '选的发布时间已过，请撤回后重新选时间')
    if p.get('again'):
        timed(p['post'], when, public=not when)
        p.pop('again')
    elif not p.get('post'):
        there = [v for t, v in youtube.uploads(p['sending']) if t == p['title'].strip()] if p.get('sending') else []  # an upload whose answer was lost
        need(len(there) < 2, '频道上有多个同名视频，请先到 YouTube Studio 核对')
        if not there:
            data = frozen(plan, plan['film'])
            p['sending'] = now()
            save()
            try:
                there = [upload(data, p, when, note)]
            except youtube.Unknown:
                raise
            except ValueError:  # refused: nothing arrived
                p.pop('sending')
                save()
                raise
        p['post'] = there[0]
        p.pop('sending', None)
    p['url'] = f'https://www.youtube.com/shorts/{p["post"]}'
    save()


def frozen(s, f):
    data = (folder(s['day']) / f['file']).read_bytes()
    need(hashlib.sha256(data).hexdigest() == f['sha256'], '成片与批准的版本不一致')
    return data


publisher.frozen = frozen  # in this process only: the approved film lies in the folder of its day


# ---------------------------------------------------------------- sending, asking, taking back

def run(day, only=None):
    """Sends what was approved and has not been sent. What is sent already is never sent again. only: this one platform, which failed before."""
    with file_lock(folder(day) / 'publish.lock', timeout=5):
        plan = plan_of(day)
        need(plan and load(day)['status'] in ('APPROVED', 'SCHEDULED', 'PUBLISHED'), '这一集还没有批准')
        save = lambda: put(day, 'publish.json', plan)

        def note(text):
            plan['doing'] = text
            save()
        todo = [c for c, x in plan['state'].items() if x in ('PENDING', 'FAILED') and only in (None, '', c)]
        if 'youtube' in todo:
            note('上传 YouTube')
            try:
                to_youtube(day, plan, save, note)
                plan['state']['youtube'] = 'SCHEDULED'
                plan['errors'].pop('youtube', None)
            except Exception as e:
                plan['state']['youtube'], plan['errors']['youtube'] = 'FAILED', (str(e) or type(e).__name__)[:300]
        if social := [c for c in todo if c in SOCIAL]:
            note('提交给 Socialync')
            try:
                bad = publisher.send_social(plan, social, save)
            except Exception as e:
                bad = {c: str(e) or type(e).__name__ for c in social}
            for c in social:
                plan['state'][c] = 'FAILED' if c in bad else 'SCHEDULED'
                plan['errors'].pop(c, None)
                if c in bad:
                    plan['errors'][c] = str(bad[c])[:300]
        plan.pop('doing', None)
        save()
        if todo:
            with edit(day) as r:
                settle(r, plan)
                say(r, '没有全部提交：' + r['error'] if r.get('error') else '已提交全部平台' + (f'，{plan["at"][5:16].replace("T", " ")} 公开' if plan['at'] else ''))
    return load(day)['status']


def settle(r, plan):
    """The status of the episode from the state of its platforms."""
    bad = {c: plan['errors'].get(c, '') for c, x in plan['state'].items() if x == 'FAILED'}
    r.update(status='APPROVED' if bad or 'PENDING' in plan['state'].values() else 'PUBLISHED' if set(plan['state'].values()) == {'ONLINE'} else 'SCHEDULED', error='；'.join(f'{NAMES[c]}：{t}' for c, t in bad.items())[:900] or None)


def look(day):
    """Asks the platforms whether the film is public."""
    with file_lock(folder(day) / 'publish.lock', timeout=2):
        plan = plan_of(day)
        if not plan or 'SCHEDULED' not in plan['state'].values():
            return load(day)['status']
        if plan['state'].get('youtube') == 'SCHEDULED':
            v = youtube.look([plan['youtube']['post']]).get(plan['youtube']['post'])
            if not v or v.get('why'):
                plan['state']['youtube'], plan['errors']['youtube'] = 'FAILED', (v or {}).get('why') or '在 YouTube 上找不到这个视频'
            elif v['privacy'] == 'public':
                plan['state']['youtube'] = 'ONLINE'
        for ch, c in plan['publish']['channels'].items():
            if plan['state'][ch] == 'SCHEDULED':
                publisher.look_social(ch, c)
                if c.get('error'):
                    plan['state'][ch], plan['errors'][ch] = 'LOST', c['error']  # Socialync has it and could not post it: sending again might double it
                elif c['state'] == 'ONLINE':
                    plan['state'][ch] = 'ONLINE'
        plan['looked'] = now()
        put(day, 'publish.json', plan)
        with edit(day) as r:
            was = r['status']
            settle(r, plan)
            if lost := {c: plan['errors'][c] for c, x in plan['state'].items() if x == 'LOST'}:
                r['error'] = '；'.join(f'{NAMES[c]}：{t}' for c, t in lost.items())[:900]
            if r['status'] == 'PUBLISHED' != was:
                say(r, '全部平台都已公开')
    return load(day)['status']


def recall(day):
    """Phil takes the film back before its time."""
    with file_lock(folder(day) / 'publish.lock', timeout=5):
        plan = plan_of(day)
        need(plan and load(day)['status'] in ('APPROVED', 'SCHEDULED'), '这一集没有等待发布')
        sent = [c for c, x in plan['state'].items() if x in ('SCHEDULED', 'ONLINE', 'LOST')]
        need(not sent or plan['at'] and datetime.fromisoformat(plan['at']) > datetime.now().astimezone() + timedelta(minutes=2), '已经发布，不能撤回。请到各平台删除')
        gone = set()
        for ch, c in plan['publish']['channels'].items():
            for p in c['posts']:
                if p.get('post') and p['post'] not in gone:
                    r = publisher.call('social', 'DELETE', f'{publisher.social_base()}/posts/{p["post"]}', missing_ok=True) or {}
                    need(not r.get('failed'), 'Socialync 没有取消，请再试一次')
                    gone.add(p['post'])
                p.pop('post', None)
            plan['state'][ch] = 'PENDING'
            put(day, 'publish.json', plan)
        if plan['youtube'].get('post') and plan['state'].get('youtube') == 'SCHEDULED':
            timed(plan['youtube']['post'], None)
            plan['state']['youtube'] = 'PENDING'
        put(day, 'publish.json', plan)
        with edit(day) as r:
            r.update(status='WAITING', error=None)
            r.pop('approved', None)
            say(r, 'Phil 撤回了发布' + ('。YouTube 上的视频改为私享，再次批准时继续使用，不会重复上传' if plan['youtube'].get('post') else ''))


def waiting():
    """Films whose time has come and that are not confirmed, asked at most every ten minutes."""
    out = []
    for p in sorted(DAYS.glob('*/publish.json'))[-60:]:
        plan, t = read_json(p) or {}, datetime.now().astimezone()
        if 'SCHEDULED' in (plan.get('state') or {}).values() and datetime.fromisoformat(plan.get('at') or plan['approved']) <= t and datetime.fromisoformat(plan.get('looked') or '2020-01-01T00:00:00+00:00') < t - timedelta(minutes=10):
            out.append(p.parent.name)
    return out


def look_all():
    out = {}
    for d in waiting():
        try:
            out[d] = look(d)
        except (ValueError, OSError, RuntimeError, TimeoutError) as e:
            out[d] = str(e)
    return out


def finish(day, only=None, turns=15, wait=120):
    """Sends, and then asks for up to half an hour when it was to go out at once. Later the window and the daily start ask."""
    status = run(day, only)
    for _ in range(turns):
        if status != 'SCHEDULED' or plan_of(day)['at']:
            break
        PAUSE(wait)
        try:
            status = look(day)
        except (ValueError, OSError, RuntimeError, TimeoutError):
            pass
    if options()['repo_sync']:
        sync_repo()
    return status


# ---------------------------------------------------------------- programs to the course repository

def code_files():
    """Only programs, settings and documents: no pictures, voices, films, scripts of episodes, or choices of Phil."""
    home, out = HERE.parent, {}
    for g in CODE:
        for p in sorted(home.glob(g)):
            if p.is_file() and not p.is_symlink():
                out[config()['publishing']['repo_folder'] + p.relative_to(home).as_posix()] = p.read_bytes()
    return out


def real():
    """Not the tests, which work in folders of their own."""
    return ROOT == HERE.parents[1] and HOME == HERE.parent


def sync_repo():
    """One commit in Phil's course repository with what has changed here. Touches only its own folder there."""
    cfg, old = config()['publishing'], read_json(HOME / 'sync.json', {}) or {}
    if not real():
        return dict(old, error='测试环境不同步')
    try:
        files = code_files()
        gitsync.check(files)
        need(not any(gitsync.EMAIL.search(d.decode('utf-8', 'ignore')) for d in files.values()), '程序里有邮箱地址，已停止同步')
        with file_lock(publisher.GIT_LOCK, timeout=600):
            r = gitsync.push(cfg['repo'], None, files, cfg['repo_folder'], 'Update (AI Joke)', own=lambda p: p.startswith(cfg['repo_folder']))
        out = dict(last_ok=now(), tried=now(), error=None, files=r['files'] if 'files' in r else len(files), changed=r['changed'], commit=r['commit'] or old.get('commit'), url=f'https://github.com/{cfg["repo"]}/tree/main/{cfg["repo_folder"].rstrip("/")}')
    except Exception as e:
        out = dict(old, tried=now(), error=(str(e) or type(e).__name__)[:400])
    write_json(HOME / 'sync.json', out)
    return out


if __name__ == '__main__':
    cmd, day, only = (sys.argv + ['', '', ''])[1:4]
    if sys.stdout is None:
        sys.stdout = sys.stderr = open(os.devnull, 'w', encoding='utf-8')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
    if cmd == 'run':
        print(finish(day, only))
    elif cmd == 'look':
        print(look_all())
    elif cmd == 'sync':
        print(json.dumps(sync_repo(), ensure_ascii=False))
    else:
        raise SystemExit(__doc__)
