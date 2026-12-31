"""AI News · backend of the window. The desktop program sends one JSON request on stdin per call."""
import sys, shutil, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import *
import news, keys, agent_cli as cli

TASK = 'AI News'
FOOTAGE = {'.mp4', '.mov', '.webm', '.mkv', '.jpg', '.jpeg', '.png', '.webp'}
TRY = dict(zh='各位好，这里是每日世界大事。今天我们先看三件影响世界的新闻，再看它们接下来可能怎样发展。', en='Hello, and welcome to World News, Analysed. Today we begin with three events that matter to the whole world.')


def need(ok, why):
    if not ok:
        raise ValueError(why)


def today():
    return datetime.now().strftime('%Y-%m-%d')


def days():
    out = []
    for d in sorted((x for x in DAYS.iterdir() if DAY.fullmatch(x.name)), reverse=True)[:60] if DAYS.is_dir() else []:
        r = read_json(d / 'day.json')
        if r:
            ev = get(d.name, 'events.json') or {}
            out.append(dict(day=d.name, status=status(r), error=r.get('error'), title=((get(d.name, 'film.json') or {}).get('posts') or {}).get('full', {}).get('zh', {}).get('title'), events=[e['title']['zh'] for e in ev.get('events') or []] if r['steps']['select']['status'] == 'done' else [],
                            done=sum(x['status'] == 'done' for x in r['steps'].values()), total=len(news.ORDER), now=next((news.TITLE[k] for k, x in r['steps'].items() if x['status'] == 'running'), None)))
    return out


def status(r):
    """A run whose process has ended without a word has stopped."""
    return 'STOPPED' if r['status'] in ('RUNNING', 'PAUSED') and not news.alive(r) and (datetime.now().astimezone() - datetime.fromisoformat(r['updated'])).total_seconds() > news.STALE else r['status']


def auto():
    r = subprocess.run(['schtasks', '/Query', '/TN', TASK, '/XML'], capture_output=True, creationflags=NO_WINDOW)
    t = re.search(rb'<StartBoundary>[^<]*T(\d\d:\d\d)', r.stdout.replace(b'\0', b'')) if r.returncode == 0 else None
    return t[1].decode() if t else None


def signed(day):
    """Which platforms Phil had read in the window for this day."""
    return {f.stem.split('--')[0]: datetime.fromtimestamp(f.stat().st_mtime).strftime('%H:%M') for f in (folder(day) / 'social').glob('*.json')}


def state(q):
    return dict(today=today(), days=days(), options=options(), auto=auto(), signed=signed(today()))


def day(q):
    d, r = q['day'], load(q['day'])
    ev, m = get(d, 'events.json') if r['steps']['select']['status'] == 'done' else None, get(d, 'metrics.json') if r['steps']['measure']['status'] == 'done' else None
    out = dict(r, status=status(r), titles=news.TITLE, order=news.ORDER, events=(ev or {}).get('events') or [], left_out=(ev or {}).get('left_out') or [], collect=get(d, 'collect.json'), signed=signed(d), imports=get(d, 'import/import.json', []))
    out['metrics'] = {x['id']: {k: x[k] for k in ('outlets', 'countries', 'continents', 'trend', 'influence', 'social')} for x in m['events']} if m else {}
    out['analysis'] = {e['id']: a for e in out['events'] if (a := get(d, f'analysis/{e["id"]}.json'))}
    if r['steps']['material']['status'] == 'done':
        film = get(d, 'film.json') if r['steps']['script']['status'] == 'done' else None
        used = {x.get('asset') for k in ('full', 'short') for s in (film or {}).get(k, []) for x in s['visuals']}
        out['assets'] = [dict({k: a.get(k) for k in ('id', 'kind', 'name', 'author', 'license', 'page', 'taken', 'event', 'fresh', 'mine')}, used=a['id'] in used) for a in get(d, 'assets.json', [])]
    if r['steps']['check']['status'] == 'done':
        out['videos'], out['posts'], out['voice'] = get(d, 'check.json'), get(d, 'film.json')['posts'], get(d, 'timing.json').get('voice')
        out['unsure'] = get(d, 'timing.json').get('unsure') or []
        import publish
        out['cannot'], out['channel_names'] = publish.problems(d), publish.NAMES
    out['publish'] = get(d, 'publish.json')
    if out['publish']:
        out['publish'].pop('publish', None)
        import publish
        out['channel_names'] = publish.NAMES
    out['waiting'] = {k: n for k, n in r.get('feedback', {}).items() if any(x['from'] == 'Phil' for x in n)}
    return out


def running(d):
    r = load(d)
    return news.alive(r)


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


def redo(q):
    """Phil sends the day back to a step, with his reason."""
    d, step, note = q['day'], q['step'], str(q.get('note') or '').strip()
    need(step in news.ORDER, '步骤无效')
    need(not running(d), '正在制作，请先暂停')
    with edit(d) as r:
        need(r['status'] not in ('APPROVED', 'PUBLISHED'), '已经批准的版本不能再改')
        made = r['steps']['analyse'].get('made')
        news.reset(r, step, note or None)
        r['rounds'] = {}
        if made and step == 'analyse' and q.get('event'):  # only this event is written again
            r['steps']['analyse']['made'] = made
            r['feedback']['analyse'][-1]['event'] = q['event']
        r.update(status='QUEUED')
        say(r, f'Phil 要求从「{news.TITLE[step]}」重做' + (f'：{note}' if note else ''))
    news.spawn('run', d)
    return dict(message=f'已从「{news.TITLE[step]}」重新开始')


def approve(q):
    import publish
    publish.approve(q['day'], q.get('channels') or [])
    save_options(channels=q.get('channels'))
    news.spawn('publish', q['day'])
    return dict(message='已批准，正在发布')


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

def setup(q):
    import myvoice
    st, cfg, src = settings(), config(), sources()
    count = {c: sum(src['countries'][s['country']]['continent'] == c for s in src['outlets']) for c in CONT}
    return dict(options=options(), voices=cfg['voices'], mine={l: myvoice.look(l) for l in myvoice.SIDES}, installed=myvoice.installed(), use=myvoice.ready(), box=str(myvoice.BOX), platforms=cfg['platforms'], outlets=count,
                roles=[dict({k: r[k] for k in ('id', 'name', 'mission', 'executor')}, pick=st.get('role_provider', {}).get(r['id']) or '', note=st.get('role_notes', {}).get(r['id']) or '') for r in cfg['roles']], models=cli.model_options(),
                bound={k: keys.bound(k) for k in ('youtube', 'social', 'github', 'research')}, sync=read_json(HOME / 'sync.json'), auto=auto(), tests={l: (DAYS / f'voice-test-{l}.wav').is_file() for l in myvoice.SIDES}, publishing=cfg['publishing'])


def save(q):
    cfg, change = config(), {}
    if q.get('voice_en') in {v['id'] for v in cfg['voices']['en']}:
        change['voice_en'] = q['voice_en']
    if q.get('voice_zh') in {v['id'] for v in cfg['voices']['zh']}:
        change['voice_zh'] = q['voice_zh']
    for k in ('my_voice', 'repo_sync'):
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
    if 'note' in q:
        d, note = dict(st.get('role_notes') or {}), str(q['note']).strip()[:1500]
        d.pop(rid, None) if not note else d.__setitem__(rid, note)
        save_settings(dict(role_notes=d))
    return dict(message=f'{rid} 已保存')


def script(q):
    """What Phil says in a recording, kept as a text file beside it."""
    import myvoice
    p = next((p for p in myvoice.files(q['side']) if p.name == q['name']), None)
    need(p, '没有这段录音')
    p.with_suffix('.txt').write_text(str(q.get('text') or '').strip()[:5000], encoding='utf-8')
    return dict(message='文字稿已保存')


def sample(q):
    import myvoice
    need(q['lang'] in TRY, '语言无效')
    myvoice.sample(q['lang'], TRY[q['lang']])
    return dict(message='试听已生成')


def autostart(q):
    """Only when Phil presses the button: a task of Windows that starts the day at this time while he is signed in."""
    at = str(q.get('at') or '')
    if not at:
        r = subprocess.run(['schtasks', '/Delete', '/TN', TASK, '/F'], capture_output=True, creationflags=NO_WINDOW)
        need(r.returncode == 0, '没有删除成功')
        return dict(message='已取消每天自动开始')
    need(re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', at), '时间格式应为 07:00')
    exe = Path(sys.executable).with_name('pythonw.exe')
    r = subprocess.run(['schtasks', '/Create', '/F', '/TN', TASK, '/SC', 'DAILY', '/ST', at, '/TR', f'"{exe}" -I -B -X utf8 "{HERE / "news.py"}" run'], capture_output=True, creationflags=NO_WINDOW)
    need(r.returncode == 0, 'Windows 没有接受这个计划：' + r.stderr.decode('mbcs', 'replace')[:200])
    return dict(message=f'每天 {at} 自动开始制作，做好后等你批准')


def sync(q):
    import publish
    r = publish.sync_repo()
    need(not r.get('error'), f'没有同步：{r.get("error")}')
    return dict(message=f'已同步，更新了 {r["changed"]} 个文件' if r['changed'] else '已是最新')


def show(q):
    import myvoice
    what = q['what']
    if what == 'url':
        need(re.match(r'https://[^\s"<>]+$', str(q.get('url'))), '链接无效')
        os.startfile(q['url'])
    else:
        p = {'voice': myvoice.BOX, 'day': DAYS / 'x', 'plan': HERE.parent / '设计方案.md'}[what] if what != 'day' else folder(q['day'])
        need(p.exists(), '还没有这个文件夹')
        os.startfile(p)
    return {}


CALLS = dict(state=state, day=day, start=start, pause=pause, redo=redo, approve=approve, retry=retry, look=look, footage=footage, drop=drop, setup=setup, save=save, accounts=accounts, role=role, script=script, sample=sample, autostart=autostart, sync=sync, show=show)


def answer(q):
    try:
        need(q.get('cmd') in CALLS, '未知操作')
        return dict(CALLS[q['cmd']](q) or {}, req=q.get('req'))
    except Exception as e:
        return dict(req=q.get('req'), error=(str(e) if isinstance(e, ValueError) and str(e) else f'{type(e).__name__}: {e}')[:600])


if __name__ == '__main__':
    q = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(answer(q), ensure_ascii=False))
