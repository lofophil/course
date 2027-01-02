"""AI Joke · makes one episode of the family series from the search for everyday misunderstandings to the finished vertical film.
Publishes nothing: that is publish.py's work, after Phil's approval.

Phil decides twice: whether the script is filmed, and whether the finished film goes out. Three scripts are written side by side and he is
shown the best; the graphics card is used only after he has agreed. A script that he has set aside for the next episode comes first, and
the library helps out when the search brings nothing good. What is finished is kept with a mark of what it was made from, so a pause, a fault or a correction
repeats only what it touches.

    python joke.py run [YYYY-MM-DD]      make today's episode, or go on where it stopped
    python joke.py daily                 the same, started by Windows at the hour that Phil chose
    python joke.py trial [script]        a trial, never published; with the number of a library script it begins at the voices
    python joke.py choose <day> <script> take a script: i1–i9 or a number of the library
    python joke.py pause <day>
    python joke.py status [day]"""
import sys, time, threading, subprocess, shutil, hashlib, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the folder of the program out
from concurrent.futures import ThreadPoolExecutor
from core import *
import agent_cli as cli
import scripts, tasks

STEPS = [('research', '找生活误会', 'J1'), ('ideas', '定故事', 'J2'), ('write', '写剧本', 'J3'), ('polish', '改稿和量时长', 'J4'), ('facts', '核查剧本', 'J5'), ('taste', '试看剧本', 'J6'), ('rank', '比较，选最好的', 'J2'),
         ('choose', '你审核剧本', 'Phil'), ('voice', '配音', 'J12'), ('board', '分镜', 'J7'), ('keys', '竖屏首帧', 'J7'), ('keycheck', '看首帧', 'J8'), ('shots', '真人镜头', 'J10'), ('film', '字幕和合成', 'J11'), ('measure', '测量成片', 'J8'),
         ('screen', '审片和试看', 'J8'), ('posts', '标题和文案', 'J9')]
LINES = ('write', 'polish', 'facts', 'taste')  # side by side, script by script
ORDER, TITLE = [x[0] for x in STEPS], {x[0]: x[1] for x in STEPS}
STALE = 90
INSIDE = re.compile(r'i\d')  # a script of the day; everything else is a number of the library
WISHED = ('ideas', *LINES)  # what is done for an idea of Phil's
# What the program does in a step and what its role decides; shown in the window.
WORK = dict(research='上网找澳洲华人家庭的文化和语言误会，附来源', ideas='读前情，定 3 个不同的故事，接着剧情线往下走', write='3 个剧本同时写，互相看不到', polish='删词、调整停顿、守住每个人的说话方式；程序估算时长', facts='查雷同、中英文和习俗、冒犯、孩子的戏、前后矛盾，有问题退回编剧', taste='不懂中文，只看字幕，说出哪里好笑、哪里没懂；没看懂就退回编剧', rank='比较写好的剧本，只把最好的 1 个交给你，其余进入剧本库',
            choose='你审核：同意、修改，或者换一个', voice='程序用四个固定的声音说中英文，并自己听一遍，读错的重说；配音导演处理剩下的问题和时长', board='定谁朝哪边、每个镜头的景别、表情和动作', keys='程序按分镜画出每个镜头的第一张图', keycheck='逐张看首帧，不合格退回导演', shots='程序生成会说话的镜头和无声反应；摄影师看一遍，坏的马上重拍', film='剪辑师定字幕在哪里断开；程序合成画面、中英文字幕和声音',
            measure='程序量尺寸、时长、响度、黑屏和静止，并听一遍字幕是否都说出来了', screen='审片员看成片，同时试看观众看一遍；有问题退回导演', posts='写标题、各平台文案和标签')

def spawn(*args, program='joke.py'):
    """In a process of its own, so that closing the window stops nothing."""
    if os.environ.get('AIWF_NOSPAWN'):
        return False
    subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / program), *args], cwd=str(HERE.parent), creationflags=0x00000008 | 0x00000200 | NO_WINDOW, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


class Back(Exception):
    """A review found something that an earlier step has to repair."""
    def __init__(self, step, text):
        super().__init__(text)
        self.step = step


class Stopped(Exception):
    pass


def alive(r):
    hb = (r.get('runner') or {}).get('heartbeat')
    return bool(hb) and (datetime.now().astimezone() - datetime.fromisoformat(hb)).total_seconds() < STALE


def create(day=None, idea=None):
    """idea: a sentence of Phil's that becomes a script for the library; such a day ends with the script."""
    day = day or datetime.now().strftime('%Y-%m-%d')
    p = folder(day) / 'day.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(p.with_suffix('.lock')):
        if not p.is_file():
            write_json(p, dict(day=day, status='QUEUED', created=now(), updated=now(), version=config()['version'], lead=scripts.lead_for(day), steps={x: dict(status='pending') if not idea or x in WISHED else dict(status='done', summary='不需要') for x in ORDER}, made={}, lines={}, feedback={}, rounds={}, retake={}, open_issues=[],
                               usage=dict(calls=0, claude=0, codex=0, seconds=0), limited={}, history=[], runner={}, **(dict(idea=idea) if idea else {})))
    return day


def take(day, script):
    """An episode that begins with a script of the library: the steps before the voices are left out."""
    choose(day, script)
    with edit(day) as r:
        for x in ORDER[:ORDER.index('voice')]:
            r['steps'][x] = dict(status='done', summary='直接用剧本库的剧本')


def free(mark):
    """The next number of today for a trial (t) or an idea (p)."""
    date = datetime.now().strftime('%Y-%m-%d')
    return f'{date}-{mark}{max([0, *(int(d.name.split("-" + mark)[1]) for d in DAYS.glob(f"{date}-{mark}*") if DAY.fullmatch(d.name))]) + 1}'


def next_trial(script=None):
    """A trial of its own, which is never published."""
    if script:
        scripts.entry(script)
    day = create(free('t'))
    if script:
        take(day, script)
    return day


def choose(day, sid):
    """Takes a script of the day (i1–i9) or of the library. What was taken for this day before becomes free again."""
    inside = INSIDE.fullmatch(str(sid))
    x = words_of(day, sid)
    if not x:
        raise ValueError(f'没有剧本 {sid}')
    if inside and sid not in (load(day).get('good') or []):
        raise ValueError(f'剧本 {sid} 没有通过检查')
    if not trial(day) and (why := scripts.rested(x, day)):
        raise ValueError('；'.join(why))
    with edit(day) as r:
        if any(r['steps'][s]['status'] != 'pending' for s in ORDER[ORDER.index('voice'):]):
            raise ValueError('这一期已经开始制作。要换剧本，请先退回「选剧本」')
        put(day, 'script.json', x)
        r.update(choice=sid, lead=x['lead'])
        say(r, f'选定剧本 {sid}：{x["title"]}')
    if not trial(day):
        for e in scripts.entries('used'):
            if e.get('day') == day:
                scripts.mark(e['id'], 'ready')
        if inside and not (LIBRARY / f'{shelf_id(day, sid)}.json').is_file():
            scripts.keep(shelf_id(day, sid), x, day)
        scripts.mark(shelf_id(day, sid), 'used', day)


# What Phil is offered is one script: {"script": i1–i9 or a number of the library}. `passed` holds what he did not want today, by its
# number in the library; `want` is the script that he had changed and now wants to see again.

def shelf_id(day, sid):
    """Under which number a script of the day stands in the library; a library script that was changed keeps its own."""
    if not INSIDE.fullmatch(str(sid)):
        return sid
    return next((x['from'] for x in (get(day, 'ideas.json') or {}).get('ideas') or [] if x['id'] == sid and x.get('from')), f'{day}-{sid}')


def words_of(day, sid):
    """A script as it stands now: in the library Phil may have corrected a line himself."""
    if not INSIDE.fullmatch(str(sid)):
        return scripts.entry(sid)['script']
    return (read_json(LIBRARY / f'{shelf_id(day, sid)}.json') or {}).get('script') or get(day, f'scripts/{sid}.json')


def spares(day):
    """What of the library could be made on this day, the best first."""
    rows = [x for x in scripts.entries('ready') if trial(day) or not scripts.rested(x['script'], day) and not scripts.outdated(x)]
    return sorted(rows, key=lambda x: (-((x.get('scores') or {}).get('laugh') or 3), str(x.get('added'))))


def next_offer(day):
    """What Phil is shown next: what he had changed, then the best of today, then a spare of the library. None when nothing is left."""
    r = load(day)
    good, passed = r.get('good') or [], r.get('passed') or []
    order = [x['id'] for x in (get(day, 'rank.json') or {}).get('order') or []] if good else []
    for k in dict.fromkeys([r.get('want'), *order]):
        if k in good and (s := shelf_id(day, k)) not in passed and (read_json(LIBRARY / f'{s}.json') or {}).get('status') != 'dropped':
            return dict(script=k)
    today = {shelf_id(day, k) for k in good}
    return next((dict(script=x['id']) for x in spares(day) if x['id'] not in passed and x['id'] not in today), None)


def another(day):
    """Phil wants to see another one. None when there is none left: then new ones have to be written."""
    sid = (load(day).get('offer') or {}).get('script')
    if not sid:
        raise ValueError('现在没有等你审核的剧本')
    s = shelf_id(day, sid)
    with edit(day) as r:
        r['passed'] = [*(r.get('passed') or []), s]
        r.pop('offer', None), r.pop('want', None)
        say(r, f'你没有选 {s}，它留在剧本库的备用里')
    if (scripts.queued() or {}).get('id') == s:
        scripts.queue()
    if o := next_offer(day):
        with edit(day) as r:
            r['offer'] = o
    return o


def adopt(day, sid):
    """A library script that Phil wants changed becomes one of the day's own, so that the same roles work on it and check it. Returns its number in the day."""
    x, rows = scripts.entry(sid)['script'], (get(day, 'ideas.json') or {}).get('ideas') or []
    k = next((i['id'] for i in rows if shelf_id(day, i['id']) == sid), None)
    if not k:
        k = next((f'i{n}' for n in range(1, 10) if f'i{n}' not in {i['id'] for i in rows}), None)
        if not k:
            raise ValueError('今天的剧本太多了，请先换一个或重新检索')
        put(day, 'ideas.json', dict(ideas=[*rows, dict({a: x.get(a) for a in (*scripts.FIXED, 'point', 'story', 'twist')}, id=k, hook=next(iter(scripts.said(scripts.shots(x)[0])), ''), topics=[], **{'from': sid})]))
    put(day, f'scripts/{k}.json', dict(x, id=k))
    return k


def ready_made(day, why, sid=None):
    """Nothing has to be written: Phil is offered a script of the library, the steps before that are left out."""
    with edit(day) as r:
        for x in ORDER[:ORDER.index('choose')]:
            if r['steps'][x]['status'] != 'done':
                r['steps'][x] = dict(status='done', summary=why)
        r.update(good=[], **(dict(offer=dict(script=sid)) if sid else {}))
        say(r, why)


def reset(r, start, note=None, who='Phil', key=None):
    """Redo from this step on. key: one script (i1–i6) or one shot; what does not depend on the change is kept by its marks."""
    first = 'write' if start in LINES else start
    for x in ORDER[ORDER.index(first):]:
        r['steps'][x] = dict(status='pending')
    if start in LINES:
        for k in [k for k in r['made'] if k.split(':')[0] == start and key in (None, k.split(':')[1])]:
            r['made'].pop(k)
    elif ORDER.index(start) < ORDER.index('write'):
        r.update(made={}, lines={}, open_issues=[])
        r['feedback'] = {k: v for k, v in r['feedback'].items() if k in ORDER[:ORDER.index(start) + 1]}
    if ORDER.index(first) <= ORDER.index('choose'):
        for k in ('choice', 'offer', *(('good',) if first != 'choose' else ()), *(('want',) if ORDER.index(first) < ORDER.index('write') else ())):
            r.pop(k, None)
    if who == 'Phil':  # a remark on one script gives the others, which had their chances, no new ones
        r['rounds'] = {k: v for k, v in r['rounds'].items() if ORDER.index(k.split(':')[0]) < ORDER.index(first) or key and first == 'write' and k.startswith('facts:') and k != f'facts:{key}'}
    if note:
        r['feedback'].setdefault(start, []).append({'from': who, 'text': str(note)[:3000], **({'key': key} if key else {})})
    for k in ('error', 'resume_at', 'approved'):
        r.pop(k, None)
    if wish(r['day']):
        for x in ORDER:
            if x not in WISHED:
                r['steps'][x] = dict(status='done', summary='不需要')


def digest(*parts):
    return hashlib.sha1(json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


class Runner:
    def __init__(self, day, invoke=None):
        self.day, self.invoke, self.cfg, self.over = day, invoke or cli.invoke, config(), threading.Event()
        self.cfg['limits']['rounds'].update(options()['rounds'])
        self.root, self.seats = folder(day), threading.BoundedSemaphore(self.cfg['limits']['agents'])

    # ------------------------------------------------ record

    def beat(self):
        while not self.over.wait(20):
            try:
                with edit(self.day) as r:
                    r['runner'] = dict(pid=os.getpid(), heartbeat=now())
            except Exception:
                pass

    def note(self, step):
        def write(text):
            with edit(self.day) as r:
                r['steps'][step]['doing'] = str(text)[:200]
        return write

    def cell(self, step, key, state, text=None):
        """Where a script stands in the lines, for the window; the step is done when all of them are."""
        with edit(self.day) as r:
            r['lines'].setdefault(key, {})[step] = dict(status=state, **(dict(text=str(text)[:300]) if text else {}), **(dict(since=now()) if state == 'running' else {}))
            done, x = sum((r['lines'].get(k, {}).get(step) or {}).get('status') in ('done', 'dropped') for k in self.ids), r['steps'][step]
            if done == len(self.ids):
                x.update(status='done', ended=now(), summary=f'{done} 个剧本', provider='、'.join(sorted({m['provider'] for k, m in r['made'].items() if k.split(':')[0] == step and m.get('provider')})) or None)
                x.pop('doing', None)
            elif state == 'running' or done:
                x.setdefault('started', now())
                x.update(status='running', doing=f'完成 {done}/{len(self.ids)}')

    def stop(self):
        return bool(load(self.day).get('pause'))

    def notes(self, step, key=None):
        return [n for n in load(self.day)['feedback'].get(step, []) if not key or n.get('key') in (None, key)]

    # ------------------------------------------------ AI (as in AI News)

    def role(self, rid):
        return next(x for x in self.cfg['roles'] if x['id'] == rid)

    def platform(self, role, made=(), force=None):
        """(platform, model): what Phil chose, else the default. What Codex wrote is always reviewed by Claude Code."""
        st, r = settings(), load(self.day)
        mine, model = role_choice(st, role)
        want = force or ('claude' if role.get('review') and 'codex' in made else mine or role['executor'])
        t = datetime.now().astimezone()
        until = {p: datetime.fromisoformat(r['limited'][p]) if r['limited'].get(p) else None for p in cli.PROVIDERS}
        free = lambda p: st.get(p) and not (until[p] and until[p] > t)
        if free(want):
            return want, model if want == mine else None
        if not force and free(cli.peer(want)) and not ('codex' in made and want == 'claude') and st.get('switch'):
            return cli.peer(want), None
        if not st.get(want) and (force or not st.get(cli.peer(want))):
            raise cli.Paused('Claude Code 和 Codex 都已停用，请在「设置」启用' if not force else f'{force} 已停用，不能交叉验证')
        raise cli.Limit('额度用尽', until[want] or t + timedelta(minutes=30))

    def ask(self, step, rid, prompt, problems, name, made=(), force=None, where=None):
        """One piece of AI work, repeated with the reasons until the program finds no more problems. Returns the platform that did it."""
        role, faults, bad, tries, p = self.role(rid), 0, [], 0, None
        while True:
            if self.stop():
                raise Stopped()
            try:
                p, model = self.platform(role, made, force)
                text = harmless(tasks.head(role, self.cfg, self.day) + '\n\n' + prompt + ('\n\n# 上一次没有通过程序检查，在原文件上改好\n' + '\n'.join('- ' + b for b in bad) if bad else '') + '\n\n完成后，最后一条回复只写一句话摘要。')
                log = self.root / 'logs' / f'{name}.{tries + faults + 1}.log'
                log.parent.mkdir(exist_ok=True)
                log.with_suffix('.prompt.md').write_text(text, encoding='utf-8')
                with self.seats:
                    out = self.invoke(p, text, where or self.root, network=role['network'], timeout=self.cfg['limits']['timeout'], log=log, **(dict(model=model) if model else {}), **(dict(stop=self.stop) if self.invoke is cli.invoke else {}))
            except cli.Swapped:
                raise Stopped()
            except cli.Limit as e:
                until = (e.resets or datetime.now().astimezone() + timedelta(minutes=30)) + timedelta(minutes=2)
                with edit(self.day) as r:
                    if p:
                        r['limited'][p] = until.isoformat(timespec='seconds')
                try:
                    self.platform(role, made, force)
                    continue  # the other platform goes on
                except cli.Limit as again:
                    self.wait(again.resets, step)
                    continue
            except cli.ServiceError as e:
                faults += 1
                if e.category not in ('throttle', 'unavailable', 'network', 'timeout', 'unknown') or faults > 3:
                    raise
                self.wait(datetime.now().astimezone() + timedelta(minutes=3 * faults), step, str(e))
                continue
            u = out.get('usage') or {}
            append_usage(dict(time=now(), run='J-' + self.day, line='J', step=step, role=rid, provider=p, seconds=out.get('seconds', 0), **{k: u.get(k, 0) for k in ('input_tokens', 'output_tokens', 'cached_tokens', 'cost_usd')}, model=u.get('model', ''), effort=u.get('effort', '')))
            with edit(self.day) as r:
                r['usage'].update(calls=r['usage']['calls'] + 1, seconds=round(r['usage']['seconds'] + out.get('seconds', 0)), **{p: r['usage'].get(p, 0) + 1})
            try:
                bad = problems()
            except (ValueError, TypeError, KeyError, AttributeError) as e:
                bad = [f'文件的格式无法读取：{type(e).__name__}: {e}'[:300]]
            if not bad:
                return p
            tries += 1
            if not force and cross_policy(settings(), role, p) == 'fix' and settings().get(cli.peer(p)):
                force = cli.peer(p)  # Phil: after an error the other platform corrects
            if tries >= self.cfg['limits']['attempts']:
                raise ValueError(f'{role["name"]} {tries} 次未通过检查：' + '；'.join(bad)[:900])

    def wait(self, until, step, why='额度用尽'):
        with edit(self.day) as r:
            r.update(status='PAUSED', resume_at=until.isoformat(timespec='seconds'), error=why)
            say(r, f'{TITLE[step]}：{why}，{until.astimezone().strftime("%m-%d %H:%M")} 自动继续')
        while datetime.now().astimezone() < until:
            if self.stop():
                raise Stopped()
            time.sleep(10)
        with edit(self.day) as r:
            r.update(status='RUNNING', error=None)
            r.pop('resume_at', None)

    def make(self, step, rid, prompt, problems, name, path, made=(), where=None):
        """ask(), and then the cross-validation that is set for the role."""
        p = self.ask(step, rid, prompt, problems, name, made, where=where)
        role, other = self.role(rid), cli.peer(p)
        if cross_policy(settings(), role, p) != 'check' or p == 'codex' and step in ('write', 'polish') and not settings().get('role_cross', {}).get(rid):
            return p  # a script that Codex wrote goes to the checker next, who is then always Claude Code
        try:
            self.platform(role, force=other)
        except (cli.Limit, cli.Paused) as e:
            if other == 'codex':
                with edit(self.day) as r:
                    say(r, f'{role["name"]} {name}：Codex 现在不能用，跳过交叉验证')
                return p
            if not isinstance(e, cli.Limit):
                raise
        self.ask(step, rid, tasks.recheck(prompt, p, path), problems, name + '-cross', force=other, where=where)
        return f'{p}+{other}'

    def helped(self, step, rid, prompt, problems, name, path, where=None):
        """make() for work that improves the film but is not needed for it: after three faulty answers the program goes on without."""
        (self.root / path).unlink(missing_ok=True)
        try:
            return self.make(step, rid, prompt, problems, name, path, where=where)
        except ValueError as e:
            if type(e) is not ValueError:
                raise
            (self.root / path).unlink(missing_ok=True)
            with edit(self.day) as r:
                say(r, f'{self.role(rid)["name"]}没有交出可用的结果，按程序的默认做法继续')

    # ------------------------------------------------ the scripts

    def do_research(self, note):
        p = self.make('research', 'J1', tasks.research(self.day, self.cfg, self.notes('research')), lambda: tasks.research_problems(self.day), 'research', 'trends.json')
        return dict(provider=p, summary=f'{len(get(self.day, "trends.json")["topics"])} 个生活误会')

    def do_ideas(self, note):
        r = load(self.day)
        lead, mine = r['lead'], r.get('idea')
        p = self.make('ideas', 'J2', tasks.ideas(self.day, self.cfg, lead, self.notes('ideas'), mine), lambda: tasks.ideas_problems(self.day, self.cfg, lead, mine), 'ideas', 'ideas.json')
        return dict(provider=p, summary='；'.join(x['point'] for x in get(self.day, 'ideas.json')['ideas']))

    def piece(self, step, key, mark, work, sound=lambda: True):
        """One piece of a line; skipped when it was already made from the same things."""
        old = load(self.day)['made'].get(f'{step}:{key}') or {}
        if old.get('mark') == mark and sound():
            self.cell(step, key, 'done')
            return old.get('provider')
        if self.stop():
            raise Stopped()
        self.cell(step, key, 'running')
        try:
            p = work()
        except BaseException as e:
            self.cell(step, key, 'pending' if isinstance(e, Stopped) else 'failed', None if isinstance(e, Stopped) else e)
            raise
        with edit(self.day) as r:
            r['made'][f'{step}:{key}'] = dict(mark=mark, provider=p)
        self.cell(step, key, 'done')
        return p

    def others(self, k):
        return [(f'今天的 {o}', x) for o in self.ids if o < k and (x := get(self.day, f'scripts/{o}.json'))]

    def timed(self, seconds, measured):
        a, b = self.cfg['video']['seconds']
        return [] if a <= seconds <= b else [f'{"真实配音是" if measured else "按台词估计是"} {seconds:.1f} 秒，要在 {a}–{b} 秒之间：' + (f'还差 {a + 3 - seconds:.0f} 秒左右，加台词或停顿' if seconds < a else f'要去掉 {seconds - b + 3:.0f} 秒左右')]

    def script(self, idea):
        """One script from the writer to the verdicts. Returns None, or why it was dropped."""
        k, name = idea['id'], f'scripts/{idea["id"]}.json'
        sound = lambda measured=True: scripts.problems(get(self.day, name), self.day, idea, self.others(k), [self.day, idea.get('from')]) or (self.timed(scripts.length(get(self.day, name)), False) if measured else [])
        while True:
            notes = self.notes('write', k)

            def write():
                p = self.make('write', 'J3', tasks.write(self.day, self.cfg, idea, notes), lambda: sound(False), f'write-{k}', name)
                put(self.day, f'drafts/{k}.json', get(self.day, name))
                return p
            by = self.piece('write', k, digest(idea, notes), write, lambda: bool(get(self.day, f'drafts/{k}.json')))
            draft, more = get(self.day, f'drafts/{k}.json'), self.notes('polish', k)

            def polish():
                put(self.day, name, draft)  # a polish that was interrupted begins again
                return self.make('polish', 'J4', tasks.polish(self.day, self.cfg, k, more), sound, f'polish-{k}', name)
            by = f'{by}+{self.piece("polish", k, digest(draft, more), polish, lambda: bool(get(self.day, name)))}'.split('+')
            text = get(self.day, name)

            def taste():
                box = self.root / f'audience/{k}'  # the viewer works where there is nothing but the lines
                shutil.rmtree(box, ignore_errors=True)
                box.mkdir(parents=True)
                p = self.make('taste', 'J6', tasks.taste(text), lambda: tasks.taste_problems(box, [s['id'] for s in scripts.shots(text)]), f'taste-{k}', 'taste.json', where=box)
                put(self.day, f'tastes/{k}.json', read_json(box / 'taste.json'))
                return p
            with ThreadPoolExecutor(2) as pool:
                jobs = [pool.submit(self.piece, 'facts', k, digest(text), lambda: self.make('facts', 'J5', tasks.facts(self.day, self.cfg, k), lambda: tasks.verdict_problems(self.day, f'facts-{k}'), f'facts-{k}', f'verdicts/facts-{k}.json', by)),
                        pool.submit(self.piece, 'taste', k, digest(tasks.plain(text)), taste)]
            for j in jobs:
                j.result()
            v, t = get(self.day, f'verdicts/facts-{k}.json'), get(self.day, f'tastes/{k}.json')
            rows = [{'from': '核查员', 'key': k, 'text': f'[{i["severity"]}] {i.get("where", "")}：{i["detail"]}'} for i in v['issues'] if i['severity'] != 'minor']
            if not t['understood']:
                rows.append({'from': '试看观众', 'key': k, 'text': f'没看懂。以为在误会：{t["about"]}；最后一句：{t["last_line"]}；没懂的地方：' + '；'.join(f'{x["shot"]} {x["why"]}' for x in t['lost'])})
            if not rows:
                return None
            n = load(self.day)['rounds'].get('facts:' + k, 0)
            if n >= self.cfg['limits']['rounds']['script']:
                return f'修改 {n} 次仍不合格：' + rows[0]['text']
            with edit(self.day) as r:
                r['rounds']['facts:' + k] = n + 1
                r['feedback']['write'] = [x for x in r['feedback'].get('write', []) if x['from'] == 'Phil' or x.get('key') != k] + [dict(x, round=n + 1) for x in rows]  # the same remark again is work again
                say(r, f'剧本 {k} 退回编剧：{rows[0]["text"]}')

    def do_lines(self):
        ideas = get(self.day, 'ideas.json')['ideas']
        self.ids = [x['id'] for x in ideas]
        with edit(self.day) as r:
            r['lines'] = {k: {s: x if x['status'] == 'done' else dict(status='pending') for s, x in v.items()} for k, v in r['lines'].items() if k in self.ids}

        def one(idea):
            try:
                why = self.script(idea)
            except ValueError as e:  # three faulty answers: this script is given up, the others go on
                if type(e) is not ValueError:
                    raise
                why = str(e)
            with edit(self.day) as r:
                r['dropped'] = {k: v for k, v in (r.get('dropped') or {}).items() if k != idea['id']} | ({idea['id']: str(why)[:600]} if why else {})
            if why:
                for s in LINES:
                    if (load(self.day)['lines'].get(idea['id'], {}).get(s) or {}).get('status') != 'done':
                        self.cell(s, idea['id'], 'dropped', why)
                with edit(self.day) as r:
                    say(r, f'剧本 {idea["id"]} 不用了：{why}')
            return why
        with ThreadPoolExecutor(len(ideas)) as pool:
            jobs = [pool.submit(one, x) for x in ideas]
        errors = [e for j in jobs if (e := j.exception())]
        if errors:
            raise next((e for e in errors if isinstance(e, Stopped)), errors[0])
        with edit(self.day) as r:
            r['good'] = [x['id'] for x, j in zip(ideas, jobs) if not j.result()]
            for s in LINES:
                r['steps'][s].update(status='done', summary=f'{len(r["good"])} 个剧本可用')
                r['steps'][s].pop('doing', None)

    def do_rank(self, note):
        good = load(self.day)['good']
        if not good:
            put(self.day, 'rank.json', dict(order=[]))
            if not next_offer(self.day):
                raise ValueError('今天写的剧本都没有通过检查，剧本库里也没有备用的。请重新检索')
            return '今天写的剧本都没有通过检查，改用剧本库的备用剧本'
        p = self.make('rank', 'J2', tasks.rank(self.day, self.cfg, good, self.notes('rank')), lambda: tasks.rank_problems(self.day, self.cfg, good), 'rank', 'rank.json')
        for k in good:  # a good script is never lost
            self.shelve(k)
        return dict(provider=p, summary='最好的是 ' + get(self.day, f'scripts/{get(self.day, "rank.json")["order"][0]["id"]}.json')['title'])

    def shelve(self, k):
        """Puts a script of the day in the library; one that is there already and has not been written anew keeps what Phil corrected in it."""
        sid, x, t = shelf_id(self.day, k), get(self.day, f'scripts/{k}.json'), get(self.day, f'tastes/{k}.json')
        old, mark = read_json(LIBRARY / f'{sid}.json') or {}, digest(x)
        if not old or (load(self.day)['made'].get('kept:' + k) or {}).get('mark') != mark:
            mine = load(self.day).get('idea')
            scripts.keep(sid, x, f'{scripts.MINE}：{mine}' if mine else old.get('source') or self.day, dict(laugh=t['laugh']))
            with edit(self.day) as r:
                r['made']['kept:' + k] = dict(mark=mark)
        return sid

    def finish_idea(self):
        """An idea of Phil's ends here: its script goes into the library, or he is told why it did not work."""
        good = load(self.day)['good']
        sid = self.shelve(good[0]) if good else None
        with edit(self.day) as r:
            why = None if sid else next(iter((r.get('dropped') or {}).values()), '没有写成')
            r.update(status='SHELVED' if sid else 'BLOCKED', error=why, **(dict(shelf=sid) if sid else {}))
            say(r, f'写好了，已放进剧本库：{sid}' if sid else f'这个点子没有写成：{why}')

    def do_choose(self, note):
        """Phil agrees to the script that he is offered, has it changed or wants another. The program never decides for him; after an hour it only reminds."""
        r = load(self.day)
        if not r.get('choice'):
            offer = r.get('offer') or next_offer(self.day)
            if not offer:
                raise ValueError('没有可以给你看的剧本了，请重新检索')
            want = r.get('want')
            note = f'按你的要求改的剧本没有通过检查（{(r.get("dropped") or {}).get(want, "")}），所以换成这一个' if want and want not in (r.get('good') or []) else None
            with edit(self.day) as r:
                r.update(status='REVIEW', offer=dict(offer, **(dict(note=note) if note else {})))
                r.pop('want', None)
                say(r, '剧本写好了，等你审核')
            begin, told = time.monotonic(), False
            while not load(self.day).get('choice'):
                if self.stop():
                    raise Stopped()
                if not told and time.monotonic() - begin > self.cfg['limits']['remind_minutes'] * 60:
                    told = True
                    with edit(self.day) as r:
                        r['remind'] = now()
                        say(r, '还在等你审核剧本。你同意后才开始配音和画面')
                time.sleep(1)
            with edit(self.day) as r:
                r['status'] = 'RUNNING'
                r.pop('remind', None)
        return f'{load(self.day)["choice"]}：{get(self.day, "script.json")["title"]}'

    # ------------------------------------------------ voice and pictures

    def speak(self, x, card, note):
        """The voices of this script, every doubtful sentence spoken up to three times, the best of them kept.
        Returns (problems of length, sentences that are still doubtful)."""
        import film
        takes, heard = dict(load(self.day).get('takes') or {}), {}

        def ready():
            card.wait()
            note('正在配音')
        voice = lambda: film.voice(x, self.root, takes, self.stop, ready)
        t = voice()
        if bad := self.timed(t['seconds'], True):
            return bad, []
        for n in range(3):
            note('正在听一遍配音')
            unsure = film.unheard(self.root / 'voice.wav', read_json(self.root / 'timing.json'), self.root / 'work/hear')
            at = {f'{s["id"]}-{k}': (s['id'], sum('pause' not in y if isinstance(y, dict) else True for y in s['say'][:k])) for s in scripts.shots(x) for k, y in enumerate(s['say']) if scripts.spoken(y)}
            score = {(u['shot'], u['line']): u for u in unsure}
            for name in [k for k, where in at.items() if where in score or k in heard]:
                heard.setdefault(name, {})[takes.get(name, 0)] = score.get(at[name])
            again = [k for k, rows in heard.items() if None not in rows.values()]
            if not again or n == 2:
                break
            takes.update({k: takes.get(k, 0) + 1 for k in again})
            voice()
        best = {k: next((t for t, u in rows.items() if u is None), None) if None in rows.values() else max(rows, key=lambda t: rows[t]['alike']) for k, rows in heard.items()}
        if any(takes.get(k, 0) != t for k, t in best.items()):
            takes.update(best)
            voice()
        with edit(self.day) as r:
            r['takes'] = takes
        return self.timed(read_json(self.root / 'timing.json')['seconds'], True), [heard[k][t] for k, t in best.items() if heard[k][t]]

    def do_voice(self, note):
        first, card, unsure, notes = get(self.day, 'script.json'), self.card(note), [], self.notes('voice')
        mark, done = digest(notes), (load(self.day)['made'].get('voice:fit') or {}).get('mark')

        def trouble():
            x = get(self.day, 'script.json')
            if x != first and (bad := [b for b in scripts.problems(x, self.day, {k: first.get(k) for k in scripts.FIXED}, own=load(self.day).get('choice')) if '雷同' not in b and '用过' not in b]):
                return bad
            bad, unsure[:] = self.speak(x, card, note)
            return bad
        p, bad = None, trouble()
        asked = notes and mark != done
        if bad or unsure or asked:
            try:
                p = self.make('voice', 'J12', tasks.fit(self.day, self.cfg, bad + [f'{u["shot"]}「{u["text"]}」机器听成「{u["heard"]}」' for u in unsure] or ['没有程序发现的问题，只按下面的意见改'], notes), trouble, 'fit', 'script.json')
            except ValueError as e:
                if type(e) is not ValueError or bad or asked:
                    raise
                put(self.day, 'script.json', first)  # only a doubtful reading: the first one stays, and Phil is told
                trouble()
        with edit(self.day) as r:
            r['made']['voice:fit'] = dict(mark=mark, provider=p)
            r['open_issues'] = [i for i in r['open_issues'] if i.get('step') != 'voice'] + [dict(step='voice', severity='minor', shot=u['shot'], detail=f'「{u["text"]}」机器听成「{u["heard"]}」，请你听一下') for u in unsure]
        return dict(provider=p, summary=f'{read_json(self.root / "timing.json")["seconds"]:.1f} 秒' + (f'，{len(unsure)} 句机器听着不确定' if unsure else ''))

    def do_board(self, note):
        p = self.make('board', 'J7', tasks.board(self.day, self.cfg, self.notes('board')), lambda: tasks.board_problems(self.day), 'board', 'board.json')
        return dict(provider=p, summary=f'{len(get(self.day, "board.json")["shots"])} 个镜头')

    def card(self, note):
        import people
        return people.Card(self.root / 'studio', note, self.stop)

    def do_keys(self, note):
        import people
        with self.card(note) as card:
            n = people.keys(card, self.root, note)
        return f'新做 {n} 张'

    def judge(self, step, target, prompt, ids, made, most):
        """A review that sends the director back. Serious remarks that remain are Phil's to decide."""
        if (n := load(self.day)['rounds'].get(step, 0)) and (before := (get(self.day, f'verdicts/{step}.json') or {}).get('issues')):
            prompt += '\n\n# 这是复查\n你上一轮提出了下面的意见，已经修改。逐条确认是否改好，并检查改过的镜头有没有新的错误。没有改动的镜头不要提新的小问题。\n' + json.dumps(before, ensure_ascii=False)
        p = self.make(step, 'J8', prompt, lambda: tasks.verdict_problems(self.day, step, ids), step, f'verdicts/{step}.json', made)
        v = get(self.day, f'verdicts/{step}.json')
        hard = [i for i in v['issues'] if i['severity'] != 'minor']
        if hard and n < most:
            with edit(self.day) as r:
                r['rounds'][step] = n + 1
                r['feedback'][target] = [x for x in r['feedback'].get(target, []) if x['from'] == 'Phil'] + [{'from': '审片员', 'text': f'[{i["severity"]}] {i["where"]}：{i["detail"]}。只改这个镜头；描述没有错就把 take 加 1'} for i in hard]
            raise Back(target, f'审片员要求重做 {len({i["where"] for i in hard})} 个镜头：{v.get("summary", "")}')
        with edit(self.day) as r:
            r['open_issues'] = [i for i in r['open_issues'] if i.get('step') != step] + [dict(step=step, severity=i['severity'], shot=i.get('where'), detail=i['detail'][:500]) for i in v['issues']]
        if any(i['severity'] == 'blocker' for i in hard):
            raise ValueError('重做后画面仍有严重问题，等你决定：' + '；'.join(f'{i["where"]} {i["detail"]}' for i in hard if i['severity'] == 'blocker')[:900])
        return p

    def maker(self, step):
        return str(load(self.day)['steps'][step].get('provider') or '').split('+')

    def do_keycheck(self, note):
        p = self.judge('keycheck', 'board', tasks.keycheck(self.day, self.cfg), [s['id'] for s in scripts.shots(get(self.day, 'script.json'))], self.maker('board'), self.cfg['limits']['rounds']['keys'])
        return dict(provider=p, summary=str(get(self.day, 'verdicts/keycheck.json').get('summary'))[:300])

    def do_shots(self, note):
        import people, film
        with self.card(note) as card:
            n, sec = people.moves(card, self.root, load(self.day).get('retake') or {}, note)
            p = None
            if not load(self.day)['rounds'].get('shots'):  # once in an episode; later changes are seen in the finished film
                card.close()  # others may use it while the operator looks
                note('摄影师正在看拍好的镜头')
                ids = [s['id'] for s in scripts.shots(get(self.day, 'script.json'))]
                film.sheets(self.root, None, self.root / 'takes')
                p = self.helped('shots', 'J10', tasks.takes(self.day, self.cfg), lambda: tasks.takes_problems(self.day, ids), 'takes', 'takes.json')
                bad = get(self.day, 'takes.json')['retakes'] if p else []
                with edit(self.day) as r:
                    r['rounds']['shots'] = 1
                    for x in bad:
                        r.setdefault('retake', {})[x['shot']] = r.get('retake', {}).get(x['shot'], 0) + 1
                        say(r, f'摄影师重拍 {x["shot"]}：{x["why"]}')
                if bad:
                    more = people.moves(card, self.root, load(self.day)['retake'], note)
                    n, sec = n + more[0], sec + more[1]
        return dict(provider=p, summary=f'新做 {n} 个镜头，用时 {sec / 60:.0f} 分钟' + (f'，另外等显卡 {card.waited / 60:.0f} 分钟' if card.waited > 60 else ''))

    def do_film(self, note):
        import film
        rows, notes = tasks.cuttable(self.day), self.notes('film')
        mark, old = digest(rows, notes), load(self.day)['made'].get('film:cut') or {}
        p = old.get('provider')
        if old.get('mark') != mark:
            note('剪辑师正在定字幕')
            p = self.helped('film', 'J11', tasks.cut(self.day, self.cfg, rows, notes), lambda: tasks.cut_problems(self.day, rows), 'cut', 'edit.json') if rows else None
            if not rows:
                (self.root / 'edit.json').unlink(missing_ok=True)
            with edit(self.day) as r:
                r['made']['film:cut'] = dict(mark=mark, provider=p)
        note('正在合成')
        film.compose(self.root, self.root / 'film.mp4', note)
        return dict(provider=p, summary=f'已合成，{len((get(self.day, "edit.json") or {}).get("cuts") or [])} 句字幕按笑点断开')

    def do_measure(self, note):
        import film
        bad, facts, frozen = film.measure(self.root, self.root / 'film.mp4')
        put(self.day, 'report.json', dict(facts, problems=bad, frozen=frozen, sha256=sha(self.root / 'film.mp4'), time=now()))
        if again := [s for s in frozen if not (load(self.day).get('retake') or {}).get(s)]:
            with edit(self.day) as r:
                r.setdefault('retake', {}).update({s: 1 for s in again})
            raise Back('shots', '画面静止太久，重做镜头 ' + '、'.join(again))
        if bad:
            raise ValueError('成片没有通过测量：' + '；'.join(bad)[:900])
        with edit(self.day) as r:
            r['open_issues'] = [i for i in r['open_issues'] if i.get('step') != 'measure'] + [dict(step='measure', severity='major', shot=s, detail='重做后画面仍有静止') for s in frozen]
        return f'{facts["seconds"]} 秒，{facts["width"]}×{facts["height"]}，响度 {facts["loudness"]:.1f}'

    def do_screen(self, note):
        import film
        timing, ids = get(self.day, 'timing.json'), [s['id'] for s in scripts.shots(get(self.day, 'script.json'))]
        film.sheets(self.root, self.root / 'film.mp4', self.root / 'frames')
        box = self.root / 'audience/film'
        shutil.rmtree(box, ignore_errors=True)
        shutil.copytree(self.root / 'frames', box / 'frames')
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(self.judge, 'screen', 'board', tasks.screen(self.day, self.cfg), ids, self.maker('board'), self.cfg['limits']['rounds']['film']),
                    pool.submit(self.make, 'screen', 'J6', tasks.watch(timing['seconds']), lambda: tasks.taste_problems(box, ids), 'watch', 'taste.json', (), box)]
        jobs[1].result()
        t = read_json(box / 'taste.json')
        put(self.day, 'tastes/film.json', t)
        p = jobs[0].result()
        with edit(self.day) as r:
            r['open_issues'] += [] if t['understood'] and t['laugh'] > 2 else [dict(step='taste', severity='major', detail=f'试看观众{"没看懂" if not t["understood"] else "没怎么笑"}：' + '；'.join(f'{x["shot"]} {x["why"]}' for x in t['lost'])[:400])]
        return dict(provider=p, summary=f'{get(self.day, "verdicts/screen.json").get("summary", "")}；试看观众笑点 {t["laugh"]}/5'[:300])

    def do_posts(self, note):
        p = self.make('posts', 'J9', tasks.posts(self.day, self.cfg, self.notes('posts')), lambda: tasks.posts_problems(self.day), 'posts', 'posts.json')
        return dict(provider=p, summary=get(self.day, 'posts.json')['youtube']['title'])

    # ------------------------------------------------ the episode

    def reserved(self):
        """A script that Phil has set aside for the next episode comes before any search."""
        r, x = load(self.day), scripts.queued()
        if trial(self.day) or wish(self.day) or not x or r['steps']['research']['status'] == 'done' or x['id'] in (r.get('passed') or []):
            return
        if why := scripts.rested(x['script'], self.day) or (['后来的剧情已经走到它前面'] if scripts.outdated(x) else []):
            with edit(self.day) as r:
                say(r, f'你定的下一集 {x["id"]} 今天不能用：{"；".join(why)}。今天照常检索')
            return
        ready_made(self.day, '用你在剧本库里定的剧本', x['id'])

    def run(self):
        lock = file_lock(self.root / 'runner.lock', timeout=0.5)
        try:
            lock.__enter__()
        except TimeoutError:
            return load(self.day)['status']  # another process is at it
        threading.Thread(target=self.beat, daemon=True).start()
        try:
            with edit(self.day) as r:
                if r['status'] in ('WAITING', 'APPROVED', 'SCHEDULED', 'PUBLISHED') and all(x['status'] == 'done' for x in r['steps'].values()):
                    return r['status']
                r.update(status='RUNNING', error=None, runner=dict(pid=os.getpid(), heartbeat=now()))
                r.pop('pause', None), r.pop('resume_at', None)
            self.reserved()
            while True:
                r = load(self.day)
                step = next((x for x in ORDER if r['steps'][x]['status'] != 'done'), None)
                if not step:
                    break
                if r.get('pause'):
                    raise Stopped()
                if step in LINES:
                    with edit(self.day) as r:
                        say(r, f'{len(get(self.day, "ideas.json")["ideas"])} 个剧本同时写')
                    self.do_lines()
                    continue
                with edit(self.day) as r:
                    r['steps'][step].update(status='running', started=now(), ended=None)
                    say(r, f'{TITLE[step]} 开始')
                try:
                    out = getattr(self, 'do_' + step)(self.note(step))
                except Back as e:
                    with edit(self.day) as r:
                        reset(r, e.step, who='程序')
                        say(r, f'{TITLE[step]} 退回「{TITLE[e.step]}」：{e}')
                    continue
                except ValueError as e:
                    if type(e) is not ValueError or step not in ('research', 'ideas') or wish(self.day) or not spares(self.day):
                        raise
                    for name in ('trends.json', 'ideas.json') if step == 'research' else ('ideas.json',):
                        (self.root / name).unlink(missing_ok=True)
                    ready_made(self.day, '今天没有找到好故事，改用剧本库的备用剧本')
                    continue
                out = out if isinstance(out, dict) else dict(summary=out)
                with edit(self.day) as r:
                    r['steps'][step].pop('doing', None)
                    r['steps'][step].update(out, status='done', ended=now())
                    say(r, f'{TITLE[step]} 完成：{out.get("summary", "")}')
            if wish(self.day):
                self.finish_idea()
                return load(self.day)['status']
            with edit(self.day) as r:
                r.update(status='WAITING', error=None)
                say(r, '短片已做好，等你审核和发布' if not trial(self.day) else '测试做好了，不会发布')
        except (Stopped, cli.Swapped):
            with edit(self.day) as r:
                for x in r['steps'].values():
                    if x['status'] == 'running':
                        x['status'] = 'pending'
                r.update(status='STOPPED', error='已按你的要求暂停')
                r.pop('pause', None), r.pop('resume_at', None)
                say(r, '已暂停')
        except Exception as e:
            with edit(self.day) as r:
                for x in r['steps'].values():
                    if x['status'] == 'running':
                        x['status'] = 'failed'
                    x.pop('doing', None)
                r.update(status='BLOCKED', error=(str(e) if isinstance(e, (cli.Paused, ValueError)) else f'{type(e).__name__}: {e}')[:1200])
                say(r, '停下：' + r['error'])
            if os.environ.get('AIJOKE_TRACE'):
                raise
        finally:
            self.over.set()
            with edit(self.day) as r:
                r['runner'].pop('heartbeat', None)
            lock.__exit__(None, None, None)
        return load(self.day)['status']


if __name__ == '__main__':
    cmd, day, more = (sys.argv + ['', '', ''])[1:4]
    if sys.stdout is None or sys.stderr is None:  # started by Windows without a window: there is nowhere to print
        p = HOME / 'logs/schedule.log'
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.is_file() and p.stat().st_size > 1_000_000:
            p.unlink()
        sys.stdout = sys.stderr = open(p, 'a', encoding='utf-8', buffering=1)
        print(now(), cmd, day)
    else:
        sys.stdout.reconfigure(encoding='utf-8')
    if cmd in ('run', 'trial', 'daily'):  # the computer does not go to sleep over it
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        day = next_trial(day or None) if cmd == 'trial' else create(day or None)
        if cmd == 'daily':
            import publish
            print(publish.look_all())
        print(day, Runner(day).run())
    elif cmd == 'choose':
        choose(day, more)
        print('ok')
    elif cmd == 'pause':
        with edit(day) as r:
            r['pause'] = True
        print('ok')
    elif cmd == 'status':
        print(json.dumps(load(day) if day else {p.parent.name: load(p.parent.name)['status'] for p in sorted(DAYS.glob('*/day.json'))}, ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
