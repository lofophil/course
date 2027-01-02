"""AI Joke · backend of the window. The desktop program sends one JSON request on stdin per call."""
import sys, time, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import *
import joke, scripts, publish, voices, agent_cli as cli

PHASES = [('检索', ('research', 'ideas')), ('剧本', ('write', 'polish', 'facts', 'taste', 'rank', 'choose')), ('画面', ('voice', 'board', 'keys', 'keycheck', 'shots')), ('成片', ('film', 'measure', 'screen', 'posts'))]  # the fifth stage, publishing, belongs to publish.py
TASK = 'AI Joke Daily'
REDO = dict(ideas='重新检索和定故事', write='修改剧本', choose='换一个剧本', voice='改配音或重说一句', board='改表情、首帧或表演', shots='重拍一个镜头', film='重新剪字幕和合成', posts='重写标题和文案')
ROUNDS = dict(script=('剧本退回编剧', 3), keys=('首帧退回导演', 3), film=('成片退回导演', 2))
SAMPLE = dict(dad=[('My lawn is not bad? What is wrong with my lawn?', 'en'), ('我的草坪，哪里不好？', 'zh')], mum=[('I am not angry. I am only asking.', 'en'), ('你们随便，我都可以。', 'zh')],
              ethan=[('What Mum means is, she would love some help.', 'en'), ('妈，我不是那个意思。', 'zh')], leo=[('Mum, why did you say it was cheap? You said it was very expensive.', 'en'), ('爸爸，我吃饱了。', 'zh')])


def need(ok, why):
    if not ok:
        raise ValueError(why)


def today():
    return datetime.now().strftime('%Y-%m-%d')


def records():
    """{day: record}, newest first."""
    names = sorted((d.name for d in DAYS.iterdir() if DAY.fullmatch(d.name)), key=lambda n: (n[:10], int(n[12:] or 0)), reverse=True)[:120] if DAYS.is_dir() else []
    return {n: r for n in names if (r := read_json(DAYS / n / 'day.json'))}


def status(r):
    """A run whose process has ended without a word has stopped."""
    return 'STOPPED' if r['status'] in ('RUNNING', 'PAUSED', 'REVIEW') and not joke.alive(r) and (datetime.now().astimezone() - datetime.fromisoformat(r['updated'])).total_seconds() > joke.STALE else r['status']


def running(d):
    return joke.alive(load(d))


def state(q):
    used = sorted({x['day'] for x in scripts.entries('used') if x.get('day')})  # an episode counts from the day its script was taken
    rows = [dict(day=d, trial=trial(d), status=status(r), error=r.get('error'), choice=r.get('choice'), done=sum(x['status'] == 'done' for x in r['steps'].values()), total=len(r['steps']),
                 now='、'.join(joke.TITLE[k] for k, x in r['steps'].items() if x['status'] == 'running') or None, **result(d, r, used)) for d, r in records().items() if not wish(d)]
    queued = scripts.queued()
    late = publish.waiting()
    if late and not os.environ.get('AIWF_NOSPAWN'):
        joke.spawn('look', program='publish.py')  # at most every ten minutes, see publish.waiting
    return dict(today=today(), days=rows, options=options(), series={k: config('series')[k] for k in ('series', 'zh')}, names={k: x['call'] for k, x in config('series')['people'].items()}, library={k: len(scripts.entries(k)) for k in scripts.STATUS}, next=dict(id=queued['id'], title=queued['script']['title']) if queued else None, version=config()['version'])


def result(d, r, used):
    """What the list of episodes tells about one."""
    x = (get(d, 'script.json') or {}) if r.get('choice') else {}
    plan = publish.plan_of(d) if r['status'] in ('APPROVED', 'SCHEDULED', 'PUBLISHED') else None
    return dict(title=x.get('title'), story=x.get('recap'), number=used.index(d) + 1 if d in used else None, cover=stamp(folder(d) / 'keys/s01.png') if x and r['steps']['keys']['status'] == 'done' else None,
                stage=next((t for t, ks in PHASES if any(r['steps'][k]['status'] != 'done' for k in ks)), '发布'), plan={k: plan.get(k) for k in ('at', 'state', 'errors', 'doing')} if plan else None)


def lines(x):
    return [dict(id=s['id'], who=s['who'], silent=scripts.silent(s), text=' '.join(scripts.said(s)), said=' '.join(y['zh'] for y in s['say'] if isinstance(y, dict) and y.get('zh')) or None, zh=s.get('zh'), acting=s.get('acting')) for s in scripts.shots(x)]


def card(x):
    """A script as it is shown."""
    c = config('series')
    return dict({k: x.get(k) for k in ('title', 'lead', 'point', 'story', 'twist', 'why_funny', 'recap', 'change', 'scene')}, place=c['sets'].get(x.get('scene'), {}).get('zh'), kind=c['kinds'].get(x.get('kind')), thread=(c['threads'].get(x.get('thread') or '') or {}).get('zh'), seconds=scripts.length(x), lines=lines(x))


def people():
    """{step: who answers for it}: a role with the platform and model that Phil chose for it, or Phil himself."""
    st, cfg, out = settings(), config(), {}
    for step, _, who in joke.STEPS:
        r = next((r for r in cfg['roles'] if r['id'] == who), None)
        platform, model = role_choice(st, r) if r else (None, None)
        out[step] = dict(id=who, name=r['name'], platform=platform or r['executor'], model=model) if r else dict(id=None, name='你')
    return out


def stamp(p):
    return int(p.stat().st_mtime) if p.is_file() else None


def day(q):
    d, r = q['day'], load(q['day'])
    at, ready = folder(d), lambda k: r['steps'][k]['status'] == 'done'
    out = {k: r.get(k) for k in ('day', 'error', 'steps', 'lines', 'rounds', 'retake', 'open_issues', 'usage', 'history', 'choice', 'good', 'lead', 'resume_at', 'remind')}
    out.update(status=status(r), alive=joke.alive(r), trial=trial(d), titles=joke.TITLE, order=joke.ORDER, work=joke.WORK, phases=PHASES, side=joke.LINES, people=people())
    ideas = {x['id']: x for x in (get(d, 'ideas.json') or {}).get('ideas') or []} if ready('ideas') else {}
    order = {x['id']: dict(x, place=n) for n, x in enumerate((get(d, 'rank.json') or {}).get('order') or [], 1)} if ready('rank') else {}
    out['scripts'] = []
    for k, i in ideas.items():
        x, t = get(d, f'scripts/{k}.json'), get(d, f'tastes/{k}.json')
        row = dict(id=k, point=i.get('point'), story=i.get('story'), rank=order.get(k), good=k in (r.get('good') or []), dropped=(r.get('dropped') or {}).get(k))
        try:
            row['script'] = card(x) if x else None
        except (KeyError, TypeError, AttributeError):  # the writer is still at it
            row['script'] = None
        out['scripts'].append(dict(row, taste={a: t.get(a) for a in ('laugh', 'understood', 'funny', 'lost', 'more')} if t else None))
    out['scripts'].sort(key=lambda x: (x['rank'] or {}).get('place', 9))
    out['script'] = card(get(d, 'script.json')) if r.get('choice') else None
    board = {x['id']: x for x in (get(d, 'board.json') or {}).get('shots') or []} if ready('board') else {}
    timing = {x['id']: x for x in (get(d, 'timing.json') or {}).get('shots') or []} if ready('voice') else {}
    out['shots'] = [dict(x, key=stamp(at / f'keys/{x["id"]}.png'), film=stamp(at / f'shots/{x["id"]}/shot.mp4') if ready('board') else None, size=(board.get(x['id']) or {}).get('size'), look=(board.get(x['id']) or {}).get('look'), seconds=(timing.get(x['id']) or {}).get('seconds')) for x in (out['script'] or {}).get('lines') or []] if r.get('choice') and ready('board') else []
    out['voice'] = stamp(at / 'voice.wav') if ready('voice') else None
    out['film'] = stamp(at / 'film.mp4') if ready('film') else None
    out['report'] = get(d, 'report.json') if ready('measure') else None
    out['viewer'] = get(d, 'tastes/film.json') if ready('screen') else None
    out['posts'] = get(d, 'posts.json') if ready('posts') else None
    topics = {t['id']: {k: t.get(k) for k in ('id', 'moment', 'why_now', 'sources')} for t in (get(d, 'trends.json') or {}).get('topics') or []} if ready('research') else {}
    out['found'], out['passed'] = list(topics.values()), len(r.get('passed') or [])
    out['offer'] = offer(d, r['offer'], ideas, order, topics) if r.get('offer') and not r.get('choice') and ready('rank') else None
    plan = publish.plan_of(d) or {}
    out['plan'] = dict({k: plan.get(k) for k in ('at', 'state', 'errors', 'doing')}, url=(plan.get('youtube') or {}).get('url')) if plan and r['status'] != 'WAITING' else None
    out['channels'] = dict(names=publish.NAMES, bad=publish.problems(d), chosen=options()['channels'], at=next_time()) if r['status'] == 'WAITING' and not trial(d) else None
    out['redo'] = {} if r['status'] in ('APPROVED', 'SCHEDULED', 'PUBLISHED') else {k: t for k, t in REDO.items() if ideas or not trial(d) or joke.ORDER.index(k) >= joke.ORDER.index('voice')}  # a trial of a library script has no steps before the voices
    return out


def offer(d, o, ideas, order, topics):
    """The one script that Phil is asked about, with the reasons for it."""
    k, sid = o['script'], joke.shelf_id(d, o['script'])
    x = read_json(LIBRARY / f'{sid}.json') or {}
    t = get(d, f'tastes/{k}.json') or dict(laugh=(x.get('scores') or {}).get('laugh'))
    return dict(id=k, shelf=sid, note=o.get('note'), origin=scripts.origin(x) if x else '自动检索', script=card(joke.words_of(d, k)), why=(order.get(k) or {}).get('why'), worry=(order.get(k) or {}).get('worry'),
                laugh=t.get('laugh'), topics=[topics[i] for i in (ideas.get(k) or {}).get('topics') or [] if i in topics], others=len(order) - 1 if k in order else 0)


def next_time():
    """The next time of the day that Phil set for publishing, as the form wants it; empty when he has set none."""
    at = options()['schedule'].get('publish')
    if not at:
        return ''
    t = datetime.combine(datetime.now().date(), datetime.strptime(at, '%H:%M').time())
    return f'{t if t > datetime.now() + timedelta(minutes=publish.LEAST + 5) else t + timedelta(days=1):%Y-%m-%dT%H:%M}'


# ---------------------------------------------------------------- the work

def others(d=None):
    return next((n for n, r in records().items() if n != d and joke.alive(r) and r['status'] != 'REVIEW' and not wish(n)), None)  # one that waits for Phil is in nobody's way, nor is an idea that is being written


def start(q):
    d = q.get('day') or today()
    need(not (o := others(d)), f'{o} 正在制作，做完后再开始')
    if (folder(d) / 'day.json').is_file():
        need(not running(d), '正在制作')
    else:
        need(d == today(), '只能开始今天的短片')
        joke.create(d)
    need(load(d)['status'] not in ('WAITING', 'APPROVED', 'SCHEDULED', 'PUBLISHED'), '今天这一集已经做好')
    with edit(d) as r:
        r.pop('pause', None)
        r.update(status='QUEUED', error=None)
        for x in r['steps'].values():
            if x['status'] == 'failed':
                x['status'] = 'pending'
    joke.spawn('run', d)
    return dict(message='已开始，关闭窗口也会继续', day=d)


def try_out(q):
    """A trial that is never published; with a script of the library it begins at the voices."""
    need(not (o := others()), f'{o} 正在制作，做完后再测试')
    d = joke.next_trial(q.get('script') or None)
    joke.spawn('run', d)
    return dict(message='测试已开始，做好后不会发布', day=d)


def pause(q):
    need(running(q['day']), '现在没有在制作')
    with edit(q['day']) as r:
        r['pause'] = True
    return dict(message='已请求暂停，当前这一小步做完就停')


def choose(q):
    d = q['day']
    need(running(d) or not others(d), '另一期正在制作，做完后再选')
    joke.choose(d, q['script'])
    if not running(d):
        with edit(d) as r:
            r.update(status='QUEUED', error=None)
        joke.spawn('run', d)
    return dict(message='已同意，开始配音和拍摄')


def halt(d):
    """Makes the process that only waits for Phil go away, so that the work can begin somewhere else."""
    need(not (o := others(d)), f'{o} 正在制作，做完后再改')
    if running(d):
        need(load(d)['status'] == 'REVIEW', '正在制作，请先暂停')
        with edit(d) as r:
            r['pause'] = True
        for _ in range(60):
            if not running(d):
                break
            time.sleep(.5)
        need(not running(d), '程序还没有停下，请稍后再试')


def again(d, why):
    """New stories; what was found today is used again when there is something."""
    start = 'ideas' if get(d, 'trends.json') else 'research'
    with edit(d) as r:
        joke.reset(r, start)
        r['feedback'].setdefault('ideas', []).append({'from': 'Phil', 'text': why})
        r.update(status='QUEUED')
        say(r, '重新检索和定故事：' + why)
    joke.spawn('run', d)


def another(q):
    """Another script instead of the one that Phil is shown."""
    d = q['day']
    need(load(d).get('offer') and not load(d).get('choice'), '现在没有等你审核的剧本')
    need(running(d) or not others(d), '另一期正在制作，做完后再选')
    if joke.another(d):
        return dict(message='已换成下一个，原来的留在剧本库')
    halt(d)
    again(d, '前面的故事 Phil 都没有选，请定完全不同的：' + '；'.join(scripts.entry(s)['script']['title'] for s in load(d)['passed'] if (LIBRARY / f'{s}.json').is_file()))
    return dict(message='没有备用剧本了，已开始重新检索和写作')


def revise(q):
    """Phil says what he wants different in the script; the writer changes it and everything is checked again."""
    d, note = q['day'], str(q.get('note') or '').strip()
    need(note, '请写明你的要求')
    r = load(d)
    need(r['status'] not in ('APPROVED', 'SCHEDULED', 'PUBLISHED'), '这一集已经批准发布，不能再改剧本')
    sid = r.get('choice') or (r.get('offer') or {}).get('script')
    need(sid, '现在没有可以修改的剧本')
    halt(d)
    k = sid if joke.INSIDE.fullmatch(sid) else joke.adopt(d, sid)
    with edit(d) as r:
        joke.reset(r, 'write', note, key=k)
        for s in ('research', 'ideas'):
            r['steps'][s].update(status='done')
        r.update(status='QUEUED', want=k, passed=[s for s in r.get('passed') or [] if s != joke.shelf_id(d, k)])
        say(r, f'Phil 要求修改剧本：{note}')
    joke.spawn('run', d)
    return dict(message='编剧开始修改，改好后再给你看')


def redo(q):
    """Phil sends the episode back to a step, with his reason."""
    d, step, key, note = q['day'], q['step'], str(q.get('key') or '') or None, str(q.get('note') or '').strip()
    need(step in day(q)['redo'], '不能从这一步重做')
    need(note or step in ('choose', 'shots', 'film') or step == 'voice' and key, '请写明你的要求')
    if step == 'write':
        return revise(q)
    if step == 'ideas':
        halt(d)
        again(d, note)
        return dict(message='已开始：' + REDO[step])
    shots = [x['id'] for x in scripts.shots(get(d, 'script.json') or dict(chapters=[]))]
    need(step != 'shots' or key in shots, '请选择要重拍的镜头')
    need(step != 'voice' or key in (None, *shots), '没有这个镜头')
    need(all(load(d)['steps'][k]['status'] == 'done' for k in joke.ORDER[:joke.ORDER.index(step)]), '还没有做到这一步')
    halt(d)
    with edit(d) as r:
        if step == 'choose' and r.get('choice'):
            r['passed'] = [*(r.get('passed') or []), joke.shelf_id(d, r['choice'])]
        joke.reset(r, step, (f'{key}：{note}' if key and note and step in ('board', 'voice') else note) or None)
        if step == 'shots':
            r.setdefault('retake', {})[key] = r.get('retake', {}).get(key, 0) + 1
            r['rounds']['shots'] = 1  # Phil has looked himself
        if step == 'voice' and key and not note:  # the same words, said another time
            s = next(x for x in scripts.shots(get(d, 'script.json')) if x['id'] == key)
            takes = r.setdefault('takes', {})
            takes.update({f'{key}-{k}': takes.get(f'{key}-{k}', 0) + 1 for k, y in enumerate(s['say']) if scripts.spoken(y)})
        r.update(status='QUEUED')
        say(r, f'Phil 要求{REDO[step]}' + (f' {key}' if key else '') + (f'：{note}' if note else ''))
    joke.spawn('run', d)
    return dict(message=f'已开始：{REDO[step]}')


# ---------------------------------------------------------------- publishing

def approve(q):
    publish.approve(q['day'], q.get('channels'), q.get('at') or None)
    joke.spawn('run', q['day'], program='publish.py')
    return dict(message='已批准，正在提交各平台')


def resend(q):
    need(load(q['day'])['status'] == 'APPROVED', '没有需要重新提交的平台')
    need(q.get('channel') in (None, '', *publish.NAMES), '没有这个平台')
    joke.spawn('run', q['day'], *([q['channel']] if q.get('channel') else []), program='publish.py')
    return dict(message='正在重新提交' + (publish.NAMES[q['channel']] if q.get('channel') else '没有成功的平台'))


def recall(q):
    publish.recall(q['day'])
    return dict(message='已撤回，没有公开')


def accounts(q):
    """What is connected, read from the platforms. Publishes nothing."""
    c = publish.publisher.connections()
    return dict(youtube=c['youtube'], social=c['social'])


def task_xml(at):
    """A daily task that wakes the computer and is made up for when the computer was off at that hour."""
    from xml.sax.saxutils import escape
    exe = Path(sys.executable).with_name('pythonw.exe')
    return f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.3" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<Triggers><CalendarTrigger><StartBoundary>{today()}T{at}:00</StartBoundary><Enabled>true</Enabled><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger></Triggers>
<Settings><MultipleInstancesPolicy>Parallel</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><WakeToRun>true</WakeToRun><ExecutionTimeLimit>PT0S</ExecutionTimeLimit><Enabled>true</Enabled></Settings>
<Actions><Exec><Command>{escape(str(exe))}</Command><Arguments>-I -B -X utf8 {escape('"' + str(HERE / 'joke.py') + '"')} daily</Arguments></Exec></Actions>
</Task>'''


def windows(*args):
    return subprocess.run(['schtasks', *args], capture_output=True, creationflags=NO_WINDOW)


def schedule(q):
    """Only when Phil presses the button: the hour at which each day's episode starts, and the hour that is offered to him for publishing."""
    on, start_, out_ = bool(q.get('on')), str(q.get('start') or ''), str(q.get('publish') or '')
    clock = re.compile(r'([01]\d|2[0-3]):[0-5]\d')
    need(not on or clock.fullmatch(start_), '请先选每天开始制作的时间')
    need(not start_ or clock.fullmatch(start_), '开始时间无效')
    need(not out_ or clock.fullmatch(out_), '发布时间无效')
    if on:
        p = HOME / 'task.xml'
        p.write_text(task_xml(start_), encoding='utf-16')
        r = windows('/Create', '/F', '/TN', TASK, '/XML', str(p))
        p.unlink()
        need(r.returncode == 0, 'Windows 没有接受这个计划：' + r.stderr.decode('mbcs', 'replace')[:200])
    elif windows('/Query', '/TN', TASK).returncode == 0:
        need(windows('/Delete', '/TN', TASK, '/F').returncode == 0, '没有关闭成功')
    save_options(schedule=dict(on=on, start=start_, publish=out_))
    return dict(message=f'已开启：每天 {start_} 开始检索和写剧本，写好后等你审核' if on else '已保存，每天定时是关闭的')


def sync(q):
    r = publish.sync_repo()
    need(not r.get('error'), f'没有同步：{r.get("error")}')
    return dict(message=f'已同步到 GitHub，更新了 {r["changed"]} 个文件' if r['changed'] else 'GitHub 上已是最新')


# ---------------------------------------------------------------- library

def library(q):
    rows = [dict(card(x['script']), id=x['id'], status=x['status'], day=x.get('day'), origin=scripts.origin(x), source=x.get('source'), next=bool(x.get('next')), laugh=(x.get('scores') or {}).get('laugh'), added=x.get('added'),
                 outdated=x['status'] == 'ready' and scripts.outdated(x), parts=[dict(id=s['id'], who=s['who'], zh=s.get('zh'), texts=scripts.said(s), said=[y.get('zh') if isinstance(y, dict) else None for y in s['say'] if scripts.spoken(y)]) for s in scripts.shots(x['script'])]) for x in scripts.entries()]
    rows.sort(key=lambda x: str(x['day'] or x['added']), reverse=True)  # the newest first, and the next episode before everything
    return dict(rows=sorted(rows, key=lambda x: not x['next']), names=scripts.STATUS, ideas=[dict(day=d, text=r['idea'], status=status(r), error=r.get('error'), now='、'.join(joke.TITLE[k] for k, x in r['steps'].items() if x['status'] == 'running') or None) for d, r in records().items() if wish(d) and r['status'] != 'SHELVED' and not r.get('hidden')])


def idea(q):
    """A sentence of Phil's becomes a script for the library; an episode may be made meanwhile."""
    text = ' '.join(str(q.get('text') or '').split())
    need(5 <= len(text) <= 500, '请用一两句话写下你的点子')
    need(not (o := writing()), f'上一个点子还在写：{o}')
    d = joke.create(joke.free('p'), text)
    joke.spawn('run', d)
    return dict(message='已开始写，写好后放进剧本库')


def writing():
    return next((r['idea'][:30] for d, r in records().items() if wish(d) and status(r) in ('QUEUED', 'RUNNING', 'PAUSED')), None)


def idea_again(q):
    d = q['day']
    need(wish(d) and not running(d), '这个点子正在写')
    need(not (o := writing()), f'上一个点子还在写：{o}')
    with edit(d) as r:
        if all(x['status'] == 'done' for x in r['steps'].values()):  # it was written and did not pass
            joke.reset(r, 'ideas', '上次写的没有通过：' + str(r.get('error') or '')[:600], who='程序')
            r['rounds'] = {}
        for x in r['steps'].values():
            if x['status'] == 'failed':
                x['status'] = 'pending'
        r.update(status='QUEUED', error=None)
    joke.spawn('run', d)
    return dict(message='已重新开始写')


def idea_hide(q):
    need(wish(q['day']) and not running(q['day']), '这个点子正在写')
    with edit(q['day']) as r:
        r['hidden'] = True
    return dict(message='已从列表中拿掉')


def queue(q):
    """Sets a script aside for the next episode, or takes that back."""
    if not q.get('script'):
        scripts.queue()
        return dict(message='已取消，下一集照常自动检索')
    x = scripts.entry(q['script'])
    need(x['status'] == 'ready', '只有备用的剧本可以定为下一集')
    need(not scripts.outdated(x), '后来的剧情已经走到它前面，请先修改台词')
    need(not (why := scripts.rested(x['script'], today())), '现在还不能用：' + '；'.join(why))
    scripts.queue(x['id'])
    return dict(message=f'下一集用《{x["script"]["title"]}》，开始后先给你审核')


def shelf(q):
    x = scripts.entry(q['script'])
    need(x['status'] != 'used', '已经用过的剧本不能改状态')
    need(q['status'] in ('ready', 'dropped'), '没有这种状态')
    scripts.mark(x['id'], q['status'])  # a script that is put aside is no longer the next one
    return dict(message='已改为' + scripts.STATUS[q['status']])


def rewrite(q):
    """Phil's own words in a script of the library. Pauses stay; a spelling or intonation made for the old words goes."""
    x = scripts.entry(q['script'])
    need(x['status'] != 'used', '已经用过的剧本不能修改')
    new = json.loads(json.dumps(x['script']))
    for s in scripts.shots(new):
        mine = q['lines'].get(s['id']) or {}
        texts, said = [str(t or '').strip() for t in mine.get('texts') or []], [str(t or '').strip() for t in mine.get('said') or []]
        at = [n for n, y in enumerate(s['say']) if scripts.spoken(y)]
        said += [''] * (len(at) - len(said))
        need(len(texts) == len(at) and all(texts), f'{s["id"]} 的台词不能空着')
        for n, t, zh in zip(at, texts, said):
            old = s['say'][n] if isinstance(s['say'][n], dict) else dict(text=s['say'][n])
            if (t, zh) != (old['text'], old.get('zh') or ''):
                y = dict(text=t, **(dict(zh=zh) if zh else {}), **(dict(rate=old['rate']) if old.get('rate') else {}))
                s['say'][n] = t if set(y) == {'text'} else y
        s['zh'] = str((q['lines'].get(s['id']) or {}).get('zh') or '').strip() or s['zh']
    bad = [b for b in scripts.problems(new, today(), own=x['id']) if '用过' not in b]
    need(not bad, '；'.join(bad)[:500])
    write_json(LIBRARY / f'{x["id"]}.json', dict(x, script=new))
    return dict(message='剧本已保存')


# ---------------------------------------------------------------- settings

def setup(q):
    st, cfg, series = settings(), config(), config('series')
    roles = [dict({k: r[k] for k in ('id', 'name', 'en', 'mission', 'executor', 'duties', 'forbidden', 'network')}, pick=st.get('role_provider', {}).get(r['id']) or '', cross=st.get('role_cross', {}).get(r['id']) or '', usual=cross_policy(dict(st, role_cross={}), r, role_choice(st, r)[0] or r['executor']),
                  note=st.get('role_notes', {}).get(r['id']) or '', steps=[[k, t] for k, t, who in joke.STEPS if who == r['id']] + ([['screen', '试看成片']] if r['id'] == 'J6' else [])) for r in cfg['roles']]
    return dict(options=options(), roles=roles, models=cli.model_options(), steps=[dict(id=k, title=t, who=who, work=joke.WORK[k]) for k, t, who in joke.STEPS], phases=PHASES, people=people(),
                rounds={k: dict(text=t, most=m, now=options()['rounds'].get(k, cfg['limits']['rounds'][k])) for k, (t, m) in ROUNDS.items()}, seconds=cfg['video']['seconds'], rest=cfg['episode']['rest'],
                cast=[dict(id=k, picture=stamp(CAST / f'{k}.png'), voice=voices.of(k), voices=[dict(id=v, made=config('voices')['samples'][v]['made_from'], sample=stamp(CAST / f'voices/try-{v}.wav')) for v in config('voices')['choices'].get(k) or [x['voice']]], **{a: x[a] for a in ('name', 'zh_name', 'call', 'age', 'zh', 'speaks')}) for k, x in series['people'].items()],
                family=stamp(CAST / 'family.png'), series={k: series[k] for k in ('series', 'zh', 'about', 'warmth', 'children')}, threads=[dict(id=k, **{a: t[a] for a in ('zh', 'start', 'goal')}, so_far=scripts.story(today())['threads'][k]['so_far']) for k, t in series['threads'].items()], told=scripts.story(today())['episodes'],
                sets=[dict(id=k, zh=x['zh'], group=series['places'][x['group']], picture=stamp(CAST / f'{k}.png')) for k, x in series['sets'].items()],
                channels=publish.NAMES, bad=publish.problems(), sync=read_json(HOME / 'sync.json', {}) or {}, task=windows('/Query', '/TN', TASK).returncode == 0)


def save(q):
    change = {}
    if 'channels' in q:
        need(set(q['channels']) <= set(publish.NAMES), '没有这个平台')
        change['channels'] = [c for c in publish.NAMES if c in q['channels']]
    if 'profile' in q:
        change.update(profile=str(q['profile'])[:80], accounts={k: str(v)[:120] for k, v in (q.get('accounts') or {}).items() if k in publish.SOCIAL})
    if 'tiktok_privacy' in q:
        need(q['tiktok_privacy'] in publish.publisher.PRIVACY, '没有这个选项')
        change['tiktok_privacy'] = q['tiktok_privacy']
    if 'voice' in q:
        need(q['voice'] in config('voices')['choices'].get(q.get('who'), []), '没有这个声音')
        change['voices'] = {**options()['voices'], q['who']: q['voice']}
    if 'repo_sync' in q:
        change['repo_sync'] = bool(q['repo_sync'])
    for k, (_, most) in ROUNDS.items():
        if k in q:
            need(str(q[k]).isdigit() and int(q[k]) <= most, '次数无效')
            change['rounds'] = {**options()['rounds'], k: int(q[k])}
    need(change, '没有要保存的内容')
    save_options(**change)
    return dict(message='已保存' + ('，从下一次开始制作时生效' if 'rounds' in change else ''))


def role(q):
    rid, st = q['role'], settings()
    need(rid in {r['id'] for r in config()['roles']}, '角色不存在')
    if 'pick' in q:
        need(not q['pick'] or q['pick'] in {o['value'] for o in cli.model_options()}, '该模型不可用')
    if 'cross' in q:
        need(not q['cross'] or q['cross'] in ('off', 'fix', 'check'), '该选项不可用')
    for k, name, most in (('pick', 'role_provider', 80), ('cross', 'role_cross', 10), ('note', 'role_notes', 1500)):
        if k in q:
            rows, v = dict(st.get(name) or {}), str(q[k]).strip()[:most]
            rows.pop(rid, None) if not v else rows.__setitem__(rid, v)
            save_settings({name: rows})
    return dict(message=f'{rid} 已保存')


def roles_default(q):
    st, ids = settings(), {r['id'] for r in config()['roles']}
    save_settings({k: {a: b for a, b in (st.get(k) or {}).items() if a not in ids} for k in ('role_provider', 'role_cross')})
    return dict(message='全部角色已恢复默认：Claude Code 最强模型，不交叉验证')


def sample(q):
    """Both languages of one person, one after the other."""
    import course_media as media, people
    import numpy as np
    who, work = q['who'], HOME / 'logs/sample'
    need(who in SAMPLE, '没有这个人物')
    need(people.gen.memory()[1] - people.gen.memory()[0] > 7000, '显卡正在使用，请过一会儿再试')
    work.mkdir(parents=True, exist_ok=True)
    rows = [(t, lang, who, work / f'{who}-{lang}.wav') for t, lang in SAMPLE[who]]
    voices.speak(rows, work)
    (CAST / 'voices').mkdir(parents=True, exist_ok=True)
    media.save_wav(CAST / f'voices/try-{voices.of(who)}.wav', np.concatenate([x for *_, p in rows for x in (media.trimmed(media.load_wav(p)), np.zeros(media.RATE // 2, 'float32'))]))
    return dict(message='试听已生成')


def show(q):
    if q['what'] == 'url':
        need(re.match(r'https://[^\s"<>]+$', str(q.get('url'))), '链接无效')
        os.startfile(q['url'])
        return {}
    p = {'day': lambda: folder(q['day']), 'plan': lambda: HERE.parent / '设计方案.md', 'cast': lambda: CAST}[q['what']]()
    need(p.exists(), '还没有这个文件夹')
    os.startfile(p)
    return {}


CALLS = dict(state=state, day=day, start=start, tryOut=try_out, pause=pause, choose=choose, another=another, revise=revise, redo=redo, idea=idea, ideaAgain=idea_again, ideaHide=idea_hide, queue=queue, library=library, shelf=shelf, rewrite=rewrite, setup=setup, save=save, role=role, rolesDefault=roles_default, sample=sample, show=show, approve=approve, resend=resend, recall=recall, accounts=accounts, schedule=schedule, sync=sync)


def answer(q):
    try:
        need(q.get('cmd') in CALLS, '未知操作')
        return dict(CALLS[q['cmd']](q) or {}, req=q.get('req'), ok=True)  # ok: an "error" in it is the reason why an episode stopped, not a failed call
    except Exception as e:
        return dict(req=q.get('req'), error=(str(e) if isinstance(e, ValueError) and str(e) else f'{type(e).__name__}: {e}')[:600])


if __name__ == '__main__':
    q = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(answer(q), ensure_ascii=False))
