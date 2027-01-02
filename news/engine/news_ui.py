"""AI News · backend of the window. The desktop program sends one JSON request on stdin per call."""
import sys, shutil, subprocess, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import *
import news, keys, omnideck, agent_cli as cli, official, upkeep, voices

TASK, TASK_OUT = 'AI News', 'AI News Publish'
FOOTAGE = {'.mp4', '.mov', '.webm', '.mkv', '.jpg', '.jpeg', '.png', '.webp'}
TRY = dict(zh='大家好，欢迎来到我们的频道。我一直在想一个问题：当一件事发生在很远的地方，它为什么还是和我们有关？今天，我想和你一起找找答案。', en="Hello, and welcome. I keep coming back to one question: when something happens far away, why does it still matter to us? Today, I'd like to look for the answer with you.")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def today():
    return current()   # from the start of the evening edition on, that one


def days():
    out = []
    for d in sorted((x for x in DAYS.iterdir() if DAY.fullmatch(x.name)), reverse=True)[:60] if DAYS.is_dir() else []:
        r = read_json(d / 'day.json')
        if r:
            ev = get(d.name, 'events.json') or {}
            out.append(dict(day=d.name, edition=edition(d.name), status=status(r), error=r.get('error'), title=((get(d.name, 'film.json') or {}).get('posts') or {}).get('full', {}).get('zh', {}).get('title'), events=[e['title']['zh'] for e in ev.get('events') or []] if r['steps']['select']['status'] == 'done' else [],
                            done=sum(x['status'] == 'done' for x in r['steps'].values()), total=len(r['steps']), now='、'.join(news.TITLE[k] for k, x in r['steps'].items() if x['status'] == 'running') or None, at=(get(d.name, 'publish.json') or {}).get('at') or r.get('publish_at'), held=r.get('held')))
    return out


def status(r):
    """A run whose process has ended without a word has stopped."""
    return 'STOPPED' if r['status'] in ('RUNNING', 'PAUSED') and not news.alive(r) and (datetime.now().astimezone() - datetime.fromisoformat(r['updated'])).total_seconds() > news.STALE else r['status']


def auto():
    r = subprocess.run(['schtasks', '/Query', '/TN', TASK, '/XML'], capture_output=True, creationflags=NO_WINDOW)
    t = re.findall(rb'<StartBoundary>[^<]*T(\d\d:\d\d)', r.stdout.replace(b'\0', b'')) if r.returncode == 0 else []
    return '、'.join(sorted(x.decode() for x in t)) or None


def wider():
    """How many sources there are beside the media."""
    b, p = official.bodies(), voices.people()
    import firms
    f, b = firms.companies(), [x for x in b if x['kind'] != 'company']
    return dict(companies=len(f), rooms=sum(bool(c.get('feed') or c.get('page')) for c in f), chiefs=sum(bool(c.get('ceo')) for c in f), chiefs_x=sum(x['group'] == 'business' for x in p), official=len(b), lands=len({x['country'] for x in b} - {'INT'}), voices=sum(x['group'] == 'voice' for x in p), politicians=sum(x['group'] == 'politician' for x in p), x=len(voices.accounts('x')))


def signed(day):
    """Which platforms Phil had read in the window for this day."""
    return {f.stem.split('--')[0]: datetime.fromtimestamp(f.stat().st_mtime).strftime('%H:%M') for f in (folder(day) / 'social').glob('*.json')}


def state(q):
    return dict(today=today(), days=days(), options=options(), auto=auto(), signed=signed(today()), linked=omnideck.linked())


def people():
    """{step: who does it}: a role with the platform and model that Phil chose for it, Phil himself, or a program."""
    st, cfg, out = settings(), config(), {}
    for step, _, who in news.STEPS:
        r = next((r for r in cfg['roles'] if r['id'] == who), None)
        if r:
            platform, model = role_choice(st, r)
            out[step] = dict(id=who, name=r['name'], platform=platform or r['executor'], model=model)
        else:
            out[step] = dict(id=None, name='你' if who else '程序')
    return out


def since(d, r):
    """When the work that is going on now began; for a day whose record does not say, by the task that was last handed out."""
    for key, row in (r.get('lines') or {}).items():
        for step, x in row.items():
            if x['status'] == 'running' and not x.get('since') and (name := {'analyse': 'analyse', 'verify': 'analysis', 'pick': 'pick'}.get(step)):
                if t := max((p.stat().st_mtime for p in (folder(d) / 'logs').glob(f'{name}-{key}.*.prompt.md')), default=0):
                    x['since'] = datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')


def day(q):
    d, r = q['day'], load(q['day'])
    ev, m = get(d, 'events.json') if r['steps']['select']['status'] == 'done' else None, get(d, 'metrics.json') if (r['steps'].get('measure') or {}).get('status') == 'done' or (r.get('made') or {}).get('measure:all') else None
    out = dict(r, status=status(r), titles=news.TITLE, order=[k for k in news.ORDER if k in r['steps']], events=(ev or {}).get('events') or [], left_out=(ev or {}).get('left_out') or [], collect=get(d, 'collect.json'), signed=signed(d), imports=get(d, 'import/import.json', []))
    since(d, r)
    out['drawn'] = [e['id'] for e in out['events'] if (folder(d) / f'networks/{e["id"]}-zh.png').is_file()]
    out['stories'] = get(d, 'clusters.json') if r['steps']['cluster']['status'] == 'done' else None
    out['people'] = people()
    if tuple(map(int, str(r.get('version') or '1.0').split('.')[:2])) < (1, 2) and 'network' not in r['steps']:  # then these steps were done by programs alone
        out['people'].update({k: dict(id=None, name='程序') for k in ('collect', 'cluster', 'material', 'voice', 'film', 'check')})
    out['metrics'] = {x['id']: {k: x[k] for k in ('outlets', 'countries', 'continents', 'trend', 'influence', 'social')} for x in m['events']} if m else {}
    out['analysis'] = {e['id']: a for e in out['events'] if (a := get(d, f'analysis/{e["id"]}.json'))}
    if get(d, 'assets.json') and r['steps']['material']['status'] == 'done':
        film = get(d, 'film.json') if r['steps']['script']['status'] == 'done' else None
        used = {x.get('asset') for k in ('full', 'short') for s in (film or {}).get(k, []) for x in s['visuals']}
        out['assets'] = [dict({k: a.get(k) for k in ('id', 'kind', 'name', 'author', 'license', 'page', 'taken', 'event', 'fresh', 'mine')}, used=a['id'] in used) for a in get(d, 'assets.json', [])]
    if r['steps']['check']['status'] == 'done':
        out['videos'], out['posts'], out['voice'] = get(d, 'check.json'), get(d, 'film.json')['posts'], get(d, 'timing.json').get('voice')
        out['unsure'], out['films_gone'] = get(d, 'timing.json').get('unsure') or [], not (folder(d) / 'video/full-zh.mp4').is_file()
        import publish
        out['cannot'], out['channel_names'] = publish.problems(d), publish.NAMES
    out['texts'] = manuscript(d, out['events'], r) if ev else {}
    out['publish'] = get(d, 'publish.json')
    if out['publish']:
        out['publish'].pop('publish', None)
        import publish
        out['channel_names'] = publish.NAMES
    out['waiting'] = {k: n for k, n in r.get('feedback', {}).items() if any(x['from'] == 'Phil' for x in n)}
    return out


def manuscript(d, events, r):
    """The scripts as they stand, event by event, readable as soon as one is written. A day of version 1.0 has them only in its film."""
    film, frame, out = get(d, 'film.json') or {}, get(d, 'frame.json') or {}, {}
    show = lambda s: dict(part=s.get('part'), head=s.get('head'), en=s.get('en') or [], zh=s.get('zh') or [])
    for e in events:
        written = (r.get('lines') or {}).get(e['id'], {}).get('script', {}).get('status') == 'done' or r['steps']['script']['status'] == 'done'
        x = (get(d, f'parts/{e["id"]}.json') or {k: [s for s in film.get(k, []) if s.get('event') == e['id']] for k in ('full', 'short')}) if written else {}
        if x.get('full'):
            out[e['id']] = {k: [show(s) for s in x.get(k) or []] for k in ('full', 'short')}
    if frame.get('open') and (r['steps'].get('frame') or {}).get('status') == 'done':
        import tasks
        said = tasks.greeting(d, config(), len(events), 'full')  # the program puts it in front
        out['all'] = dict(full=[show(dict(frame[k], part=k, **({l: [*said[l], *(frame[k].get(l) or [])] for l in said} if k == 'open' and len(frame[k].get('zh') or []) < 2 else {}))) for k in ('open', 'links', 'close') if frame.get(k)], short=[])
    elif film and 'frame' not in r['steps']:
        out['all'] = dict(full=[show(s) for s in film.get('full', []) if not s.get('event')], short=[])
    return out


def running(d):
    r = load(d)
    return news.alive(r)


def try_out(q):
    need(not [d.name for d in DAYS.iterdir() if DAY.fullmatch(d.name) and (d / 'day.json').is_file() and running(d.name)] if DAYS.is_dir() else True, '还有一天正在制作，做完后再测试')
    d = news.next_trial()
    news.spawn('run', d)
    return dict(message='手动测试已开始，做好后不会发布', day=d)


def start(q):
    d = news.create(q.get('day') or None)
    need(not running(d), '正在制作')
    with edit(d) as r:
        need(r['status'] not in ('APPROVED', 'PUBLISHED'), '这一天已经批准')
        r.pop('pause', None)
        r.update(status='QUEUED', error=None)
        for x in r['steps'].values():
            if x['status'] == 'failed':
                x['status'] = 'pending'
    news.spawn('run', d)
    return dict(message='已开始，关闭窗口也会继续', day=d)


def pause(q):
    with edit(q['day']) as r:
        r['pause'] = True
    return dict(message='已请求暂停，当前这一小步做完就停')


def read_now(q):
    """One click: the platforms that are signed in in OmniDeck."""
    d = news.create(q.get('day') or None)
    ev = get(d, 'events.json') if load(d)['steps']['select']['status'] == 'done' else None
    rows = omnideck.read(d, (ev or {}).get('events') or [])
    need(rows, 'OmniDeck 里没有找到登录的账号，请先在 OmniDeck 里登录')
    import collect
    seen = {x['platform'] for x in collect.read_pages(d)[1] if x['ok']}
    bad = [r['name'] for r in rows if r['name'] not in seen]
    return dict(message=f'已读取 {len(rows) - len(bad)} 个平台' + (f'；没有读到内容：{"、".join(bad)}，请在 OmniDeck 里打开看看是否要登录或验证' if bad else ''))


def redo(q):
    """Phil sends the day back to a step, with his reason."""
    d, step, note = q['day'], q['step'], str(q.get('note') or '').strip()
    need(step in news.ORDER, '步骤无效')
    need(not running(d), '正在制作，请先暂停')
    with edit(d) as r:
        need(r['status'] not in ('APPROVED', 'PUBLISHED'), '已经批准的版本不能再改')
        news.reset(r, step, note or None, event=q.get('event') or None)
        r['rounds'] = {}
        r.update(status='QUEUED')
        say(r, f'Phil 要求从「{news.TITLE[step]}」重做' + (f'：{note}' if note else ''))
    news.spawn('run', d)
    return dict(message=f'已从「{news.TITLE[step]}」重新开始')


def topics(q):
    """Phil's review of the events that were chosen: which stay, or a new choice with a reason."""
    d, keep = q['day'], set(q.get('keep') or [])
    with edit(d) as r:
        need(r['status'] == 'REVIEW' or r['steps'].get('topics', {}).get('status') != 'done', '选题已经确认过')
        need(r['steps']['select']['status'] == 'done', '大事还没有选好')
        ev = get(d, 'events.json')
        chosen = [e for e in ev['events'] if e['id'] in keep]
        least = min(config()['limits']['fewest_events'], len(ev['events']))
        need(len(chosen) >= least, f'至少保留 {least} 件')
        if len(chosen) < len(ev['events']):
            put(d, 'events.json', dict(ev, events=chosen, left_out=(ev.get('left_out') or []) + [dict(candidate=e['candidates'][0], why=f'{e["title"]["zh"]}：Phil 去掉') for e in ev['events'] if e['id'] not in keep]))
        r['topics_ok'] = now()
        say(r, f'Phil 确认了 {len(chosen)} 件大事')
        if not news.alive(r):
            r['status'] = 'QUEUED'
    news.spawn('run', d)
    return dict(message=f'已确认 {len(chosen)} 件，继续制作')


def again(q):
    """Another choice of events, as Phil asks."""
    d, note = q['day'], str(q.get('note') or '').strip()
    need(note, '请写明你想要怎样的选题')
    if running(d):  # it waits at the review and does nothing else
        with edit(d) as r:
            need(r['status'] == 'REVIEW', '正在制作，请先暂停')
            r['pause'] = True
        for _ in range(100):
            if not running(d):
                break
            time.sleep(1)
    return redo(dict(day=d, step='select', note=note))


def approve(q):
    import publish
    at = load(q['day']).get('publish_at') if q.get('timed') else None
    need(not q.get('timed') or at and datetime.fromisoformat(at) > datetime.now().astimezone(), '发布时间已过，请选择立即发布')
    publish.approve(q['day'], q.get('channels') or [], at=at)
    save_options(channels=q.get('channels'))
    news.spawn('publish', q['day'])
    return dict(message=f'已批准，{at[5:16].replace("T", " ")} 发布' if at else '已批准，正在发布')


def recall(q):
    import publish
    publish.recall(q['day'])
    return dict(message='已撤回，没有发布任何内容')


def retry(q):
    news.spawn('publish', q['day'])
    return dict(message='正在重试没有发出的渠道')


def look(q):
    import publish
    publish.look(q['day'])
    publish.clear(q['day'])
    return dict(message='已更新各平台的结果')


def footage(q):
    """Clips and photos that Phil may use, with the source that will be shown on the picture."""
    d, credit = q['day'], str(q.get('credit') or '').strip()
    need(credit, '请先写明来源或作者，它会显示在画面上')
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    chosen = filedialog.askopenfilenames(parent=root, title='选择你有权使用的新闻影像', filetypes=[('视频和图片', ' '.join('*' + x for x in sorted(FOOTAGE)))])
    root.destroy()
    if not chosen:
        return dict(message='没有选择文件')
    news.create(d)
    box = folder(d) / 'import'
    box.mkdir(exist_ok=True)
    rows = get(d, 'import/import.json', []) or []
    for p in map(Path, chosen):
        need(p.suffix.lower() in FOOTAGE, f'不支持 {p.name}')
        name = re.sub(r'[^\w.-]+', '_', p.stem)[:60] + p.suffix.lower()
        n = 2
        while (box / name).exists():
            name = f'{Path(name).stem}_{n}{p.suffix.lower()}'
            n += 1
        shutil.copy2(p, box / name)
        rows.append(dict(file=name, credit=credit[:80], about=str(q.get('about') or '')[:300], page=str(q.get('page') or '')[:300], event=q.get('event') or None, taken=q.get('taken') or d, license=str(q.get('license') or '')[:60] or None))
    put(d, 'import/import.json', rows)
    r = load(d)
    return dict(message=f'已导入 {len(chosen)} 个文件' + ('。素材步骤已经做过，请点「用新素材重做」' if r['steps']['material']['status'] == 'done' else '，制作时会优先使用'))


def drop(q):
    rows = get(q['day'], 'import/import.json', []) or []
    put(q['day'], 'import/import.json', [x for x in rows if x['file'] != q['file']])
    return dict(message='已从素材中移除，文件仍留在当天文件夹')


# ---------------------------------------------------------------- settings

def voice_error():
    import narrator
    try:
        for lang in ('zh', 'en'):
            narrator.reference(lang)
    except ValueError as e:
        return str(e)


def setup(q):
    import narrator
    st, cfg, src = settings(), config(), sources()
    count = {c: sum(src['countries'][s['country']]['continent'] == c for s in src['outlets']) for c in CONT}
    return dict(options=options(), voice={l: cfg['voice'][l]['name'] for l in ('zh', 'en')}, voice_error=voice_error(), platforms=cfg['platforms'], outlets=count,
                lenses=__import__('tasks').LENSES, roles=[dict({k: r[k] for k in ('id', 'name', 'en', 'mission', 'executor', 'duties', 'forbidden', 'network')}, pick=st.get('role_provider', {}).get(r['id']) or '', cross=st.get('role_cross', {}).get(r['id']) or '', usual=cross_policy(dict(st, role_cross={}), r, role_choice(st, r)[0] or r['executor']), note=st.get('role_notes', {}).get(r['id']) or '', steps=[[k, t] for k, t, who in news.STEPS if who == r['id']]) for r in cfg['roles']], models=cli.model_options(),
                wider=wider(), upkeep=dict(upkeep.summary(), busy=upkeep.busy()), bound={k: keys.bound(k) for k in ('youtube', 'social', 'github', 'research')}, sync=read_json(HOME / 'sync.json'), auto=auto(), tests={l: (DAYS / f'voice-test-{l}.wav').is_file() for l in narrator.SIDES}, publishing=cfg['publishing'])


def save(q):
    change = {}
    if q.get('lens') in ('auto', *__import__('tasks').LENSES):
        change['lens'] = q['lens']
    for k in ('repo_sync', 'review_topics', 'omnideck'):
        if k in q:
            change[k] = bool(q[k])
    if q.get('tiktok_privacy') in ('PUBLIC_TO_EVERYONE', 'MUTUAL_FOLLOW_FRIENDS', 'FOLLOWER_OF_CREATOR', 'SELF_ONLY'):
        change['tiktok_privacy'] = q['tiktok_privacy']
    if 'profile' in q:
        need(re.fullmatch(r'[A-Za-z0-9_-]{0,128}', str(q['profile'])), '资料组无效')
        change.update(profile=q['profile'], accounts={k: str(v) for k, v in (q.get('accounts') or {}).items() if k in ('tiktok', 'instagram', 'facebook', 'x')})
    save_options(**change)
    return dict(message='已保存')


def accounts(q):
    import publisher
    c = publisher.connections()
    return dict(social=c['social'], youtube=c['youtube'], repos=c['github'].get('repos'))


def role(q):
    rid, st = q['role'], settings()
    need(rid in {r['id'] for r in config()['roles']}, '角色不存在')
    if 'pick' in q:
        need(not q['pick'] or q['pick'] in {o['value'] for o in cli.model_options()}, '该模型不可用')
        d = dict(st.get('role_provider') or {})
        d.pop(rid, None) if not q['pick'] else d.__setitem__(rid, q['pick'])
        save_settings(dict(role_provider=d))
    if 'cross' in q:
        need(not q['cross'] or q['cross'] in CROSS, '该选项不可用')
        d = dict(st.get('role_cross') or {})
        d.pop(rid, None) if not q['cross'] else d.__setitem__(rid, q['cross'])
        save_settings(dict(role_cross=d))
    if 'note' in q:
        d, note = dict(st.get('role_notes') or {}), str(q['note']).strip()[:1500]
        d.pop(rid, None) if not note else d.__setitem__(rid, note)
        save_settings(dict(role_notes=d))
    return dict(message=f'{rid} 已保存')


def sample(q):
    import narrator
    need(q['lang'] in TRY, '语言无效')
    narrator.audition(q['lang'], TRY[q['lang']])
    return dict(message='试听已生成')


def roles_default(q):
    st, ids = settings(), {r['id'] for r in config()['roles']}
    save_settings({k: {a: b for a, b in (st.get(k) or {}).items() if a not in ids} for k in ('role_provider', 'role_cross')})
    return dict(message='全部角色已恢复默认：Claude Code 最强模型')


def task_xml(hours, command):
    """A daily task, with every hour of the day at which it starts, that wakes the computer and is made up for when the computer was off at that hour."""
    from xml.sax.saxutils import escape
    exe = Path(sys.executable).with_name('pythonw.exe')
    return f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.3" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<Triggers>{''.join(f'<CalendarTrigger><StartBoundary>{date_of(today())}T{at}:00</StartBoundary><Enabled>true</Enabled><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>' for at in hours)}</Triggers>
<Settings><MultipleInstancesPolicy>Parallel</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><WakeToRun>true</WakeToRun><ExecutionTimeLimit>PT0S</ExecutionTimeLimit><Enabled>true</Enabled></Settings>
<Actions><Exec><Command>{escape(str(exe))}</Command><Arguments>-I -B -X utf8 {escape('"' + str(HERE / 'news.py') + '"')} {command}</Arguments></Exec></Actions>
</Task>'''


def tasks_set(plan):
    """The two tasks of Windows: the start, and the publishing hour."""
    for name, hours, command in ((TASK, [r['start'] for r in rounds(plan)], 'daily'), (TASK_OUT, [r['publish'] for r in rounds(plan)], 'due')):
        if plan['on']:
            p = HOME / 'task.xml'
            p.write_text(task_xml(hours, command), encoding='utf-16')
            r = subprocess.run(['schtasks', '/Create', '/F', '/TN', name, '/XML', str(p)], capture_output=True, creationflags=NO_WINDOW)
            p.unlink()
            need(r.returncode == 0, 'Windows 没有接受这个计划：' + r.stderr.decode('mbcs', 'replace')[:200])
        elif subprocess.run(['schtasks', '/Query', '/TN', name], capture_output=True, creationflags=NO_WINDOW).returncode == 0:
            r = subprocess.run(['schtasks', '/Delete', '/TN', name, '/F'], capture_output=True, creationflags=NO_WINDOW)
            need(r.returncode == 0, '没有删除成功')


def schedule(q):
    """Only when Phil presses the button: when each day starts, when it goes out, and whether it waits for Phil."""
    plan = dict(on=bool(q.get('on')), start=str(q.get('start') or ''), publish=str(q.get('publish') or ''), mode=q.get('mode'), second={k: str(q['second'].get(k) or '') for k in ('start', 'publish')} if q.get('second') else None)
    need(all(re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', r[k]) for r in rounds(plan) for k in ('start', 'publish')), '时间格式应为 07:00')
    need(plan['mode'] in ('manual', 'auto'), '请选择手动或自动发布')
    need(all(r['start'] != r['publish'] for r in rounds(plan)), '开始时间和发布时间不能相同')
    need(not plan['second'] or plan['start'] < plan['publish'] <= plan['second']['start'], '早间版要在晚间版开始之前发布')
    tasks_set(plan)
    save_options(schedule=plan)
    if not plan['on']:
        return dict(message='已关闭每天定时')
    return dict(message='；'.join(f'每天 {r["start"]} 开始制作，' + (f'检查全部通过后 {r["publish"]} 自动发布' if plan['mode'] == 'auto' else f'做好后等你批准，可在 {r["publish"]} 定时公开') for r in rounds(plan)))


def sync(q):
    import publish
    r = publish.sync_repo()
    need(not r.get('error'), f'没有同步：{r.get("error")}')
    return dict(message=f'已同步，更新了 {r["changed"]} 个文件' if r['changed'] else '已是最新')


def sources_(q):
    need(not upkeep.busy(), '正在检查')
    need(any((d / 'collect.json').is_file() for d in DAYS.iterdir()) if DAYS.is_dir() else False, '还没有检索过，做完第一天的新闻后再检查')
    news.spawn('sources')
    return dict(message='已开始检查，关闭窗口也会继续')


def show(q):
    what = q['what']
    if what == 'url':
        need(re.match(r'https://[^\s"<>]+$', str(q.get('url'))), '链接无效')
        os.startfile(q['url'])
    else:
        p = {'day': DAYS / 'x', 'plan': HERE.parent / '设计方案.md'}[what] if what != 'day' else folder(q['day'])
        need(p.exists(), '还没有这个文件夹')
        os.startfile(p)
    return {}


CALLS = dict(state=state, day=day, start=start, tryOut=try_out, pause=pause, redo=redo, approve=approve, retry=retry, look=look, footage=footage, drop=drop, setup=setup, save=save, accounts=accounts, role=role, sample=sample, schedule=schedule, topics=topics, again=again, recall=recall, readNow=read_now, rolesDefault=roles_default, sync=sync, sources=sources_, show=show)


def answer(q):
    try:
        need(q.get('cmd') in CALLS, '未知操作')
        return dict(CALLS[q['cmd']](q) or {}, req=q.get('req'), ok=True)   # ok: an "error" in it is the reason why a day stopped, not a failed call
    except Exception as e:
        return dict(req=q.get('req'), error=(str(e) if isinstance(e, ValueError) and str(e) else f'{type(e).__name__}: {e}')[:600])


if __name__ == '__main__':
    q = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(answer(q), ensure_ascii=False))
