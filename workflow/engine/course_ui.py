"""AI Course · backend of the window. The desktop program sends one JSON request on stdin per call.
Accounts, keys, files, website and platform checks are the shared programs of 00_Platform."""
import sys, os, json, time
from datetime import datetime, timedelta
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / '00_Platform/06_Python_Workers')]
from common import ROOT, CROSS, usage_summary, read_json, registry, projects, add_project, settings, save_settings, load_run, role_choice, cross_policy
import course, flow
import course_media as media
import pipeline as base
import studio, publisher, keys, gitsync, youtube
from course import FLOW, cli

SHARED = ('pickFiles', 'addRefs', 'settings', 'open', 'file', 'bindKey', 'forgetKey', 'connections', 'resolve', 'doctor')


def role_views(cfg, st):
    out = {}
    for r in cfg['roles']:
        auto = r['executor'] == 'auto'
        p = role_choice(st, r)[0] or (None if auto else r['executor'])
        out[r['id']] = dict(auto=auto, platform=p, default=None if auto else r['executor'], cross=None if auto else cross_policy(dict(st, role_cross={}), r, p))
    return out


def summary(s, cfg):
    steps, recs = FLOW.by_id(s, cfg), s['steps']
    of = lambda x: recs.get(x, {}).get('status')
    now = [x for x in steps if of(x) == 'running']
    return dict(id=s['id'], project=s['project'], project_name=s['project_name'], title=s.get('title'), direction=s['direction'][:160], status=s['status'], alive=flow.beating(s), paused=bool(s.get('paused')), pause=s.get('pause', False),
                now=[steps[x]['title'] for x in now], todo=[steps[x]['title'] for x in steps if of(x) in ('waiting', 'blocked')], done=sum(of(x) == 'done' for x in steps), total=len(steps), episodes=len(s.get('episodes') or []),
                acting=[dict(role=recs[x]['acting']['role'], step=steps[x]['title'], provider=recs[x]['acting']['provider']) for x in now if recs[x].get('acting')],
                resume_at=s.get('resume_at'), waiting_for=s.get('waiting_for'), error=s.get('error'), created=s['created'], updated=s.get('updated'), version=len(s.get('revisions') or []) + 1)


def link(p):
    """Address of a local file for the player in the window; the number changes with the file."""
    return f'{p.as_uri()}?v={p.stat().st_mtime_ns // 10 ** 6}' if p.is_file() else None


def documents(s, *items):
    return [dict(title=t, path=rel, text=studio.read_text(s['project'], rel)) for t, rel in items if (ROOT / s['project'] / rel).is_file()]


def film(s, ep, title):
    """One video with its contact sheets, as far as it exists."""
    root, run = ROOT / s['project'], s['id']
    p = media.paths(root, run, ep)
    if not p['film'].is_file():
        return None
    t = course.timing_of(s, ep)
    return dict(id=ep, title=title, video=link(p['film']), path=p['film'].relative_to(root).as_posix(), seconds=t.get('seconds'), chapters=t.get('chapters') or [], shots=[[x['id'], x['start']] for x in t.get('shots') or []],
                sheets=[link(f) for f in sorted(p['frames'].glob('sheet-*.jpg'))] if p['frames'].is_dir() else [], short=link(root / f'07_Videos/{run}/shorts/{ep}.mp4'))


def people(s):
    """The characters with their pictures, and the empty places."""
    where, names = media.places(ROOT / s['project'], s['id']), {c['id']: c for c in course.cast_of(s)}
    shown = lambda d: [dict(id=f.stem, picture=link(f)) for f in sorted(d.glob('*.png'))] if d.is_dir() else []
    return dict(cast=[dict(id=k, name=c.get('name'), role=c.get('role'), voice=(s.get('voices') or {}).get(k) or c.get('voice'), sex=c.get('sex'), picture=link(where['cast'] / f'{k}.png')) for k, c in names.items()], sets=shown(where['sets']))


def films(s):
    done = lambda e: s['steps'].get(f'film-{e}', {}).get('status') == 'done'
    return [f for e in s.get('episodes') or [] if done(e['id']) and (f := film(s, e['id'], e['title']))]


def detail(run_id):
    s, cfg = load_run(run_id), course.config()
    steps, recs, st = FLOW.by_id(s, cfg), s['steps'], settings()
    names = {r['id']: r['name'] for r in cfg['roles']}
    view, prefix = [], s['project'] + '/'
    for x in steps.values():
        r = recs.get(x['id'], {})
        files = [o['path'].removeprefix(prefix) for o in r.get('outputs') or []]
        v = dict({k: r.get(k) for k in ('status', 'provider', 'model', 'started', 'ended', 'seconds', 'summary', 'attempts', 'acting', 'hold', 'ask', 'check', 'verdict', 'problems', 'job')}, doing=r.get('doing') if r.get('status') == 'running' else None,
                 id=x['id'], title=x['title'], phase=x['phase'], part=x.get('part'), kind=x['kind'], role=x.get('role'), role_name=names.get(x.get('role'), 'Phil' if x['kind'] == 'gate' else '本机程序'),
                 after=[steps[d]['title'] for d in flow.requires(x)], waits=[steps[d]['title'] for d in flow.requires(x) if recs.get(d, {}).get('status') != 'done'],
                 files=files[:30], more=max(len(files) - 30, 0), before=(r.get('previous') or {}).get('summary'))
        if v['status'] == 'pending' and (x['kind'] in ('work', 'review') or r.get('job')):
            try:
                _, v['will'], v['will_model'] = FLOW.choose(s, x, st, r.get('job') or 'make')
            except cli.Paused:
                pass
        view.append(v)
    run, root, p = s['id'], ROOT / s['project'], course.plan_of(s)
    out = dict(phases=cfg['phases'], steps=view, redo=[] if s['status'] == 'CANCELLED' else FLOW.redo_choices(s), films=films(s), rates=cfg['rates'])
    why = media.available(cfg)
    out['voices'] = [dict(id=v['id'], name=v['name'], sex=v['sex'], sample=link(root / f'06_Audio/{run}/voices/{v["id"]}.wav')) for v in cfg['voices'] if not why[v['id']]]
    out['people'] = people(s)
    out['can_tune'] = s['status'] not in flow.FINAL and s['gates'].get('H1', {}).get('state') == 'approved' and any(recs.get(f'voice-{e["id"]}', {}).get('status') == 'done' for e in s.get('episodes') or [])
    if recs.get('H1', {}).get('status') == 'waiting':
        out.update(docs=documents(s, ('方案', f'00_Requirements/{run}/plan.md')), decisions=p.get('decisions') or [], sample=film(s, 'sample', '样片'),
                   plan=dict(audience=p.get('audience'), pace=cfg['video']['live_pace'], episodes=[dict(id=e['id'], title=e['title'], minutes=e['minutes'], objectives=[o['text'] for o in e['objectives']]) for e in p.get('episodes') or []]))
    elif s['status'] in ('WAITING_H2', 'ACCEPTED'):
        reports = [(f'{word}：{e["id"]}', f'10_Quality_Control/{run}/{d}/{e["id"]}.md') for e in s['episodes'] for word, d in (('剧本审查', 'proof'), ('首帧审查', 'keys'), ('本集审查', 'check'))]
        out.update(evidence=course.evidence(s), pdf=f'09_Documents/{run}/course/handout.pdf',
                   docs=documents(s, ('讲义', f'09_Documents/{run}/publish/handout.md'), ('方案', f'00_Requirements/{run}/plan.md'), ('资料核实', f'09_Documents/{run}/research/facts.md'), *reports))
        if s['status'] == 'ACCEPTED':
            out['missed'] = publisher.missed(s)
        if s['status'] == 'WAITING_H2':
            out['preview'] = publisher.preview(s)
            out['youtube'] = youtube.channel()
    keep = ('id', 'project', 'project_name', 'title', 'direction', 'created', 'status', 'error', 'paused', 'pause', 'resume_at', 'waiting_for', 'usage', 'models', 'references', 'decisions', 'open_issues', 'discussion', 'publish', 'gates', 'episodes', 'voices', 'rate')
    return dict(out, run=dict({k: s.get(k) for k in keep}, history=s['history'][-120:], alive=flow.beating(s), revising=base.revising(s),
                              version=len(s.get('revisions') or []) + 1, online=list(publisher.online(s)), talking=base.talking(s), cap=cfg['limits']['calls_per_run'] * (1 + len(s.get('revisions') or []))))


def watch(s):
    """The page of a published course is open: once a minute ask the platforms about posts whose time has come."""
    last = (s.get('publish') or {}).get('checked')
    if publisher.due(s) and not (last and datetime.fromisoformat(last) > datetime.now().astimezone() - timedelta(seconds=60)):
        mark = course.COURSE_RUNS / f'{s["id"]}.checking'  # the page asks every few seconds, one check at a time is enough
        if not mark.is_file() or time.time() - mark.stat().st_mtime > 60:
            mark.touch()
            FLOW.spawn('refresh', s['id'])


def follow_up():
    """Once a day, when the window is open: is everything published still online, and what do the platforms report."""
    mark = course.COURSE_RUNS / 'daily.txt'
    today = course.now()[:10]
    if any(s.get('publish') for s in FLOW.all()) and not (mark.is_file() and mark.read_text(encoding='utf-8') == today):
        mark.write_text(today, encoding='utf-8')
        FLOW.spawn('daily')


def state():
    for job in (FLOW.kick, follow_up):
        try:
            job()
        except Exception:
            pass
    try:
        gitsync.kick('course')
    except Exception:
        pass
    reg, cfg, st = registry(), course.config(), settings()
    why = media.available(cfg)
    return dict(version=cfg['version'], roles=cfg['roles'], phases=cfg['phases'], limits=cfg['limits'], projects=projects()['E'], settings=st, usage=usage_summary(reg), window=reg['budget']['window_hours'], coursesPage=reg['publishing']['site'] + 'zh/' + reg['publishing']['site_paths']['E'],
                voices=[dict(name=v['name'], why=why[v['id']]) for v in cfg['voices']], filmStudio=course.gen.ready(), keys={k: keys.bound(k) for k in ('github', 'social', 'youtube', 'research')}, youtube=youtube.channel(), courseRepo=reg['publishing']['course']['repo'],
                courseSync={k: v for k, v in gitsync.view('course').items() if k in ('on', 'ready', 'next', 'last_ok', 'error')},
                modelOptions=cli.model_options(), roleViews=role_views(cfg, st), models=read_json(cli.MODELS, {}) or {}, runs=[summary(s, cfg) for s in FLOW.all() if s['status'] != 'CANCELLED'])


def swap(ids):
    return '，正在执行的步骤马上由新选择接着做' if FLOW.roles_changed(ids) else '，之后开始的步骤使用新选择'


def handle(q):
    cmd, rid, note = q.get('cmd'), q.get('id'), q.get('note', '')
    if cmd == 'state':
        return state()
    if cmd == 'run':
        try:
            watch(load_run(rid))
        except Exception:
            pass  # the page must open in any case
        return detail(rid)
    if cmd == 'openSite':
        pub = registry()['publishing']
        os.startfile(pub['site'] + 'zh/' + pub['site_paths']['E'])
        return dict(ok=True, message='已在浏览器打开')
    if cmd == 'openVideo':
        plan = load_run(rid).get('publish') or {}
        if q.get('url') not in [p.get('url') for c in (plan.get('channels') or {}).values() for p in c.get('posts') or [] if p.get('url')]:
            raise ValueError('没有这个视频')
        os.startfile(q['url'])
        return dict(ok=True, message='已在浏览器打开')
    if cmd in SHARED:
        return studio.handle(q)
    if cmd == 'create':
        refs = base.check_references(q.get('refs'))  # before anything is created
        text = str(q.get('direction', '')).strip()
        if not 4 <= len(text) <= 3000:
            raise ValueError('请用 4–3000 字写清需求')
        project = add_project('E', q['newProject']) if q.get('newProject') else q.get('project') or None
        s = FLOW.new_run(text, project)
        if refs:
            base.add_references(s['id'], refs)
        FLOW.kick()
        return dict(ok=True, id=s['id'], message='已创建课程，先写方案并制作样片')
    if cmd == 'approve':
        s = FLOW.approve(rid, q['gate'], note, q.get('choices'), q.get('publish'), voices=q.get('voices'), rate=q.get('rate'), count=q.get('count'))
        if q['gate'] == 'H1':
            return dict(ok=True, message='已批准，开始核实资料和编写剧本')
        return dict(ok=True, message='已归档，正在按你的选择发布' if q.get('publish') else '已验收归档到 11_Products')
    if cmd == 'sound':
        n = FLOW.sound(rid, q.get('voices'), q.get('rate'), q.get('words'), q.get('episode') or None)
        return dict(ok=True, message=f'正在重新配音 {n} 集，声音有变化的人物镜头会重新生成')
    simple = dict(reject=lambda: (FLOW.reject(rid, q['gate'], note, q.get('restart')), '已退回，AI 按你的意见修改'),
                  comment=lambda: (FLOW.comment(rid, note, q.get('restart') or None), '已收到，从所选步骤重做' if q.get('restart') else '已收到，之后开始的步骤都会看到'),
                  decide=lambda: (FLOW.decide(rid, q['step'], note), '已收到你的意见，C5 读取后安排继续'),
                  retry=lambda: (FLOW.retry(rid, q['step']), '已重新执行'),
                  accept=lambda: (FLOW.accept_issues(rid, q['step'], note), '已带遗留问题继续'),
                  revise=lambda: (FLOW.revise(rid, note, q.get('restart')), '已开始修订，完成后再请你验收'),
                  ask=lambda: (FLOW.discuss(rid, q.get('text', ''), q.get('to') or None), '已发送，AI 正在阅读并回答'),
                  pause=lambda: (FLOW.pause(rid, bool(q.get('now'))), '正在停止' if q.get('now') else '进行中的步骤完成后暂停'),
                  resume=lambda: (FLOW.resume(rid), '已继续'), cancel=lambda: (FLOW.cancel(rid), '正在处理'))
    if cmd in simple:
        s, text = simple[cmd]()
        return dict(ok=True, status=s['status'], message=text)
    ids = {r['id'] for r in course.config()['roles']}
    if cmd == 'role':
        if q['role'] not in ids:
            raise ValueError('角色不存在')
        notes, text = dict(settings()['role_notes']), str(note).strip()[:1500]
        notes.pop(q['role'], None) if not text else notes.__setitem__(q['role'], text)
        save_settings(dict(role_notes=notes))
        return dict(ok=True, message='长期要求已保存')
    if cmd == 'rolePick':  # one of the drop-down lists on a role card
        r, key, value = q['role'], q['key'], str(q.get('value') or '')
        role = next((x for x in course.config()['roles'] if x['id'] == r), None)
        allowed = {'role_provider': [o['value'] for o in cli.model_options()], 'role_cross': list(CROSS) if role and role['executor'] != 'auto' else []}
        if not role or key not in allowed or value and value not in allowed[key]:
            raise ValueError('该选项不可用，请刷新后重选')
        picked = dict(settings()[key])
        picked.pop(r, None) if not value else picked.__setitem__(r, value)
        save_settings({key: picked})
        return dict(ok=True, message=f'{r} 已更换' + swap({r}))
    if cmd == 'rolesDefault':
        st = settings()
        save_settings({k: {a: b for a, b in st[k].items() if a not in ids} for k in ('role_provider', 'role_cross')})
        return dict(ok=True, message='6 个角色已恢复默认' + swap(ids))
    if cmd == 'addChannel':
        item = publisher.add_channel(rid, q['channel'])
        FLOW.spawn('publish', rid)
        return dict(ok=True, message=f'正在补发 {item["name"]}' + ('，约 5 分钟后发出' if item.get('now') else '，与各集同时公开'))
    if cmd == 'publishNow':
        publisher.check_now(rid)
        FLOW.spawn('publish-now', rid)
        return dict(ok=True, message='正在发布：整集马上公开，短视频几分钟后发出')
    if cmd == 'publishAgain':
        publisher.next_mornings(rid)
        FLOW.spawn('publish', rid)
        return dict(ok=True, message='已开始发布')
    raise ValueError('未知命令')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    q = json.loads(sys.stdin.buffer.read().decode('utf-8') or '{}')
    try:
        out = handle(q)
    except (ValueError, KeyError, TimeoutError, OSError) as e:
        out = dict(error=str(e) or type(e).__name__)
    out.update(req=q.get('req'), cmd=q.get('cmd'))
    sys.stdout.write(json.dumps(out))  # ASCII-only: the host reads stdout with the system code page


if __name__ == '__main__':
    main()
