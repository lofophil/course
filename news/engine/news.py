"""AI News · runs one day from the search to the finished videos. publish.py sends them after Phil's approval, or by itself when Phil
chose automatic publishing and every check passed.

After the choice of events every event has a line of its own: analysis and commentary, check, network, pictures, script, spoken language, check. The lines run
side by side, and the dubbing starts with the first script that is done. What is finished is kept with a mark of what it was made
from, so a pause, a fault or a correction repeats only what it touches.

    python news.py run [YYYY-MM-DD]       make today's news, or go on where it stopped
    python news.py daily                  the same, started by Windows at the hour Phil set
    python news.py due                    send what is approved and due, started by Windows at the publishing hour
    python news.py publish YYYY-MM-DD     send what Phil approved
    python news.py sync                   programs to the course repository
    python news.py status [YYYY-MM-DD]"""
import sys, time, threading, subprocess, shutil, hashlib, queue
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the folder of the program out
from concurrent.futures import ThreadPoolExecutor
from core import *
import agent_cli as cli
import collect, analyse, tasks, network

STEPS = [('collect', '检索', 'N8'), ('cluster', '聚类和趋势', 'N9'), ('select', '选大事', 'N1'), ('topics', '审核选题', 'Phil'),
         ('analyse', '分析和评论', 'N2'), ('verify', '核查分析', 'N3'), ('network', '来龙去脉图', 'N9'), ('material', '找真实素材', 'N10'), ('pick', '挑选画面', 'N4'), ('script', '分段脚本', 'N5'), ('chinese', '中文语言校正', 'N13'), ('english', '英文语言校正（澳洲英语）', 'N14'), ('proof', '核查脚本', 'N3'), ('frame', '开头、联系和结尾', 'N6'),
         ('voice', '配音', 'N11'), ('film', '剪辑合成', 'N12'), ('check', '检查视频', 'N7'), ('posts', '标题和简介定稿', 'N6'), ('screen', '审片', 'N7')]
LINES = ('analyse', 'verify', 'network', 'material', 'pick', 'script', 'chinese', 'english', 'proof', 'frame')  # side by side, event by event
ORDER, TITLE = [x[0] for x in STEPS], {x[0]: x[1] for x in STEPS}
STALE = 90


class Back(Exception):
    """A program found something that an earlier step has to repair."""
    def __init__(self, step, text):
        super().__init__(text)
        self.step = step


def links(text):
    """The text of a prompt with the ordinary words of core.WORDY and core.BEARER written so that the key check does not stop the day for them: in an address
    the k as its code (the address still works), in a sentence with the long hyphen. Whatever else looks like a key still stops, before anything is sent."""
    new = ADDRESS.sub(lambda m: WORDY.sub(lambda x: x[0][:-2] + ('%6b-' if x[0][-2] == 'k' else '%4B-'), m[0]), text)
    new, a = WORDY.subn(lambda x: x[0][:-1] + '\u2010', new)
    new, b = BEARER.subn(r'\1_', new)
    return new + ('\n\n（上文里的“\u2010”就是普通连字符“-”，写进文件时用“-”。）' if a else '') + ('\n\n（上文里“bearer_”的下划线是空格，写进文件时用空格。）' if b else '')


class Stopped(Exception):
    pass


def alive(r):
    hb = (r.get('runner') or {}).get('heartbeat')
    return bool(hb) and (datetime.now().astimezone() - datetime.fromisoformat(hb)).total_seconds() < STALE


def due_at(day, plan):
    """When this day goes out: at the hour Phil set, on the next morning if the start is later than that hour."""
    r = next((r for r in rounds(plan) if r['end'] and day.endswith(r['end'])), rounds(plan)[0])
    t = datetime.fromisoformat(f'{date_of(day)}T{r["publish"]}').astimezone()
    return (t + timedelta(days=1) if r['publish'] <= r['start'] else t).isoformat(timespec='seconds')


def create(day=None):
    day = day or current()
    p = folder(day) / 'day.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(p.with_suffix('.lock')):
        if not p.is_file():
            plan = options()['schedule']
            write_json(p, dict(day=day, status='QUEUED', created=now(), updated=now(), version=config()['version'], steps={x: dict(status='pending') for x in ORDER}, made={}, lines={}, feedback={}, rounds={}, open_issues=[], usage=dict(calls=0, claude=0, codex=0, seconds=0), limited={}, history=[], runner={},
                               **(dict(edition='pm' if day.endswith('-pm') else 'am') if ISSUE.fullmatch(day) and plan['on'] and len(rounds(plan)) > 1 else {}),
                               **(dict(auto=plan['mode'] == 'auto', publish_at=due_at(day, plan)) if plan['on'] and not trial(day) else {})))
    return day


def started(t=None):
    """Which edition Windows means when it starts the program. A start that was missed is made up for, also after midnight, but not when the next one is near. → its name or None"""
    t, plan = t or datetime.now(), options()['schedule']
    r = rounds(plan)
    if len(r) > 1 and (t + timedelta(minutes=2)).strftime('%H:%M') < r[0]['start']:
        first = datetime.fromisoformat(f'{t:%Y-%m-%d}T{r[0]["start"]}')
        return f'{t - timedelta(days=1):%Y-%m-%d}-pm' if first - t > timedelta(hours=3) else None
    return current(t)


def make_way(day, wait=600):
    """Two editions are never made at the same time: one that is still at work when the next begins stops, because its news is old by then. Phil can let it go on in the window."""
    def busy(d):
        r = load(d)
        return r['status'] in ('QUEUED', 'RUNNING', 'PAUSED') and alive(r)
    old = [d for d in issues(day)[-3:] if (folder(d) / 'day.json').is_file() and busy(d)]
    for d in old:
        with edit(d) as r:
            r.update(pause=True, gave_way=day)
            say(r, f'{date_of(day)} {label_of(day, "zh")}开始了，这一期还没做完，内容已经旧了，所以停下。需要时可以点「继续」')
    end = time.monotonic() + wait
    while any(busy(d) for d in old) and time.monotonic() < end:
        time.sleep(5)
    return old


def next_trial():
    date = datetime.now().strftime('%Y-%m-%d')
    return create(f'{date}-t{max([0, *(int(d.name.split("-t")[1]) for d in DAYS.glob(date + "-t*") if DAY.fullmatch(d.name))]) + 1}')


def reset(r, start, note=None, who='Phil', event=None):
    """Redo from this step on. In the lines only what is named is made again; what follows from it changes by its marks."""
    for x in ORDER:
        if x not in r['steps']:  # a day of version 1.0
            r['steps'][x] = dict(status='done', summary='')
    first = 'analyse' if start in LINES else start
    for x in ORDER[ORDER.index(first):]:
        r['steps'][x] = dict(status='pending')
    r.setdefault('made', {}), r.setdefault('lines', {})
    if start in LINES:
        for k in [k for k in r['made'] if k.split(':')[0] == start and event in (None, k.split(':')[1])]:
            r['made'].pop(k)
    elif ORDER.index(start) < ORDER.index('analyse'):
        r.update(made={}, lines={}, open_issues=[])
        r['feedback'] = {k: v for k, v in r['feedback'].items() if k in ORDER[:ORDER.index(start) + 1]}  # remarks on events that may no longer be there
        if start == 'select':
            r.pop('topics_ok', None)
    if note:
        r['feedback'].setdefault(start, []).append({'from': who, 'text': str(note)[:3000], **({'event': event} if event else {})})
    for k in ('error', 'approved', 'resume_at', 'held'):
        r.pop(k, None)


def digest(*parts):
    return hashlib.sha1(json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


class Runner:
    def __init__(self, day, invoke=None):
        self.day, self.invoke, self.cfg, self.over = day, invoke or cli.invoke, config(), threading.Event()
        self.seats = threading.BoundedSemaphore(self.cfg['limits']['agents'])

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
        """Where an event stands in the lines, for the window; the step is done when all of them are."""
        with edit(self.day) as r:
            row = r['lines'].setdefault(key, {})
            row[step] = dict(status=state, **(dict(text=str(text)[:300]) if text else {}), **(dict(since=now()) if state == 'running' else {}))
            names = self.keys(step)
            done, x = sum((r['lines'].get(k, {}).get(step) or {}).get('status') == 'done' for k in names), r['steps'][step]
            if done == len(names):
                x.update(status='done', ended=now(), summary=f'{done} 件完成' if step != 'frame' else '完成', provider='、'.join(sorted({m['provider'] for k, m in r['made'].items() if k.split(':')[0] == step and m.get('provider')})) or None)
                x.pop('doing', None)
            elif state == 'running' or done:
                x.setdefault('started', now())
                x.update(status='running', doing=f'完成 {done}/{len(names)}')

    def keys(self, step):
        return ['all'] if step == 'frame' else self.ids + (['all'] if step in ('chinese', 'english', 'proof') else [])

    def stop(self):
        return bool(load(self.day).get('pause'))

    # ------------------------------------------------ AI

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

    def ask(self, step, rid, prompt, problems, name, made=(), force=None):
        """One piece of AI work, repeated with the reasons until the program finds no more problems. Returns the platform that did it."""
        role, faults, bad, tries, p = self.role(rid), 0, [], 0, None
        while True:
            if self.stop():
                raise Stopped()
            try:
                p, model = self.platform(role, made, force)
                text = tasks.head(role, self.cfg, None, self.day) + '\n\n' + prompt + ('\n\n# 上一次没有通过程序检查，在原文件上改好\n' + '\n'.join('- ' + b for b in bad) if bad else '') + '\n\n完成后，最后一条回复只写一句话摘要。'
                text = links(text)
                log = folder(self.day) / 'logs' / f'{name}.{tries + faults + 1}.log'
                log.parent.mkdir(exist_ok=True)
                log.with_suffix('.prompt.md').write_text(text, encoding='utf-8')
                with self.seats:
                    out = self.invoke(p, text, folder(self.day), network=role['network'], timeout=self.cfg['limits']['timeout'], log=log, **(dict(model=model) if model else {}), **(dict(stop=self.stop) if self.invoke is cli.invoke else {}))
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
            append_usage(dict(time=now(), run='N-' + self.day, line='N', step=step, role=rid, provider=p, seconds=out.get('seconds', 0), **{k: u.get(k, 0) for k in ('input_tokens', 'output_tokens', 'cached_tokens', 'cost_usd')}, model=u.get('model', ''), effort=u.get('effort', '')))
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

    def make(self, step, rid, prompt, problems, name, path, made=()):
        """ask(), and then the cross-validation that is set for the role."""
        p = self.ask(step, rid, prompt, problems, name, made)
        role, other = self.role(rid), cli.peer(p)
        if cross_policy(settings(), role, p) != 'check' or p == 'codex' and step in ('analyse', 'script', 'frame') and not settings().get('role_cross', {}).get(rid):
            return p  # what Codex wrote here goes to the fact checker next, who is then always Claude Code
        try:
            self.platform(role, force=other)
        except (cli.Limit, cli.Paused) as e:
            if other == 'codex':  # Claude's work stands when Codex has no quota; the work of Codex waits for Claude
                with edit(self.day) as r:
                    say(r, f'{role["name"]} {name}：Codex 现在不能用，跳过交叉验证')
                return p
            if not isinstance(e, cli.Limit):
                raise
            # ask() waits for its quota
        self.ask(step, rid, tasks.recheck(prompt, p, path), problems, name + '-cross', force=other)
        return f'{p}+{other}'

    def helped(self, step, rid, prompt, problems, name, path, made=()):
        """make() for work without which the day can go on: after three faulty answers the program's own way is taken, and the record says so."""
        try:
            return self.make(step, rid, prompt, problems, name, path, made)
        except ValueError as e:
            if type(e) is not ValueError:
                raise
            with edit(self.day) as r:
                say(r, f'{TITLE[step]}：{e}。已改用程序的默认做法')
            return None

    # ------------------------------------------------ steps

    def notes(self, step, event=None):
        return [n for n in load(self.day)['feedback'].get(step, []) if not event or n.get('event') in (None, 'all', event)]

    def do_collect(self, note):
        text = collect.run(self.day, note)
        note('检索员正在看有没有漏掉的大事')
        p = self.helped('collect', 'N8', tasks.collect(self.day, self.cfg), lambda: tasks.collect_problems(self.day, self.cfg), 'collect', 'more.json')
        more = get(self.day, 'more.json') if p else None
        n = collect.again(self.day, more['found']) if more and more['found'] else 0
        return dict(provider=p, summary=text + (f'；检索员：{more["summary"]}' + (f'（补充 {n} 条报道）' if more['found'] else '') if more else ''))

    def do_cluster(self, note):
        text = analyse.cluster(self.day, note)
        note('网络分析员正在整理聚类和走势')
        p = self.helped('cluster', 'N9', tasks.cluster(self.day, self.cfg), lambda: tasks.cluster_problems(self.day, self.cfg), 'cluster', 'clusters.json')
        if not p:
            put(self.day, 'clusters.json', dict(stories=[dict(id=f's{n}', candidates=[c['id']], name=dict(en=c['samples'][0]['title'], zh=c['samples'][0]['title']), trend=c['trend']['state'], why='程序的归类', related=[]) for n, c in enumerate(get(self.day, 'candidates.json'), 1)], mixed=[]))
        d = get(self.day, 'clusters.json')
        up = sum(s['trend'] == 'rising' for s in d['stories'])
        return dict(provider=p, summary=f'{text}，整理成 {len(d["stories"])} 件事，{up} 件热度上升，{len(d["mixed"])} 个候选内容混杂')

    def do_select(self, note):
        p = self.make('select', 'N1', tasks.select(self.day, self.cfg, self.notes('select')), lambda: tasks.select_problems(self.day, self.cfg), 'select', 'events.json')
        return dict(provider=p, summary='；'.join(e['title']['zh'] for e in get(self.day, 'events.json')['events']))

    def do_topics(self, note):
        """Phil looks at the choice, if he wants to. Meanwhile the search for pictures already runs."""
        if load(self.day).get('topics_ok') or not options()['review_topics']:
            return '你已确认' if load(self.day).get('topics_ok') else '不审核，直接制作'
        import material
        with edit(self.day) as r:
            r['status'] = 'REVIEW'
            say(r, '大事已选好，等你审核')
        decided = lambda: bool(load(self.day).get('topics_ok')) or not options()['review_topics'] or self.stop()

        def ahead():
            try:
                events = get(self.day, 'events.json')['events']
                material.hunt(self.day, self.worded(events), lambda e, text: None, note, decided, self.cfg['limits']['footage_minutes'])
            except Exception:
                pass  # tried again in its own step
        t = threading.Thread(target=ahead, daemon=True)
        if self.invoke is cli.invoke:
            t.start()
        while not decided():
            time.sleep(1)
        if t.is_alive():
            t.join()
        if self.stop():
            raise Stopped()
        with edit(self.day) as r:
            r['status'] = 'RUNNING'
        return '你已确认' if load(self.day).get('topics_ok') else '不审核，直接制作'

    def measured(self, events):
        """The trend, the sources and the network of the chosen events, counted once before the lines begin."""
        mark = digest([(e['id'], e['candidates'], e['actors']) for e in events])
        if (load(self.day)['made'].get('measure:all') or {}).get('mark') == mark and get(self.day, 'metrics.json'):
            return
        note = self.note('analyse')
        note('在你登录的社交媒体上检索这几件大事')
        if self.invoke is cli.invoke and (trouble := collect.signed_in(self.day, events)):
            with edit(self.day) as r:
                say(r, '登录的社交媒体：' + trouble)
        if self.invoke is cli.invoke or not get(self.day, 'metrics.json'):
            text = analyse.measure(self.day, note)
            with edit(self.day) as r:
                say(r, '趋势和网络：' + text)
        with edit(self.day) as r:
            r['made']['measure:all'] = dict(mark=mark)

    # ------------------------------------------------ the lines

    def read(self, name):
        """What a file says, for the mark of the work that is built on it."""
        return get(self.day, name)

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
            self.cell(step, key, 'back' if isinstance(e, Back) else 'pending' if isinstance(e, Stopped) else 'failed', None if isinstance(e, Stopped) else e)
            raise
        with edit(self.day) as r:
            r['made'][f'{step}:{key}'] = dict(mark=mark, provider=p)
        self.cell(step, key, 'done')
        return p

    def judge(self, step, target, key, name, prompt, made, most=None):
        """A review that sends the author back at most twice. Serious remarks that remain are Phil's to decide. key: an event, or 'all'."""
        count = step + ':' + key
        if before := [i for i in (get(self.day, f'verdicts/{name}.json') or {}).get('issues') or [] if load(self.day)['rounds'].get(count)]:
            prompt += '\n\n# 这是复查\n你上一轮提出了下面的意见，作者已经修改。逐条确认是否改好，并检查修改的地方有没有带来新的错误。没有改动的内容上一轮已经核查过，不用再查，也不要提出新的小问题。\n' + json.dumps(before, ensure_ascii=False)
        rid = next(x[2] for x in STEPS if x[0] == step)
        p = self.make(step, rid, prompt, lambda: tasks.verdict_problems(self.day, name), name, f'verdicts/{name}.json', made)
        v, r = get(self.day, f'verdicts/{name}.json'), load(self.day)
        hard = [i for i in v['issues'] if i.get('severity') in ('blocker', 'major')]
        if v['verdict'] == 'revise':
            if r['rounds'].get(count, 0) < (self.cfg['limits']['rounds'] if most is None else most):
                with edit(self.day) as r:
                    r['rounds'][count] = r['rounds'].get(count, 0) + 1
                    who = self.role(rid)['name']
                    rows = [{'from': who, 'event': i.get('event') if i.get('event') in self.ids else 'all', 'text': f'[{i["severity"]}] {i.get("where", "")}：{i.get("detail", "")}'[:1500]} for i in hard]
                    if step == 'screen':  # remarks on the whole go to who wrote the frame, the others to the event
                        r['feedback']['script'] = r['feedback'].get('script', []) + [x for x in rows if x['event'] != 'all']
                        r['feedback']['frame'] = r['feedback'].get('frame', []) + [x for x in rows if x['event'] == 'all']
                    else:
                        if step == 'proof' and (drawn := [x for x, i in zip(rows, hard) if str(i.get('detail', '')).startswith('图：')]):  # the picture is the analyst's, not the writer's
                            r['feedback']['network'] = [n for n in r['feedback'].get('network', []) if n['from'] == 'Phil' or n.get('event') != key] + [dict(x, event=key) for x in drawn]
                        r['feedback'][target] = [n for n in r['feedback'].get(target, []) if n['from'] == 'Phil' or n.get('event') != key and target != 'frame'] + [dict(x, event=key) for x in rows]
                raise Back(target, f'{who}要求修改 {len(hard)} 处：{v.get("summary", "")}')
            if any(i['severity'] == 'blocker' for i in hard):
                raise ValueError('修改后仍有严重问题：' + '；'.join(str(i.get('detail')) for i in hard if i['severity'] == 'blocker')[:900])
        with edit(self.day) as r:
            r['open_issues'] = [i for i in r['open_issues'] if (i.get('step'), i.get('key')) != (step, key)] + [dict(step=step, key=key, severity=i.get('severity'), event=i.get('event'), detail=str(i.get('detail'))[:500]) for i in v['issues']]
        return p

    def reviewed(self, write, review):
        """Written, reviewed, and repaired until the reviewer is content or the rounds are used up."""
        while True:
            maker = write()
            try:
                return review(maker)
            except Back as e:
                with edit(self.day) as r:
                    say(r, str(e))

    def analysed(self, e):
        k, name = e['id'], f'analysis/{e["id"]}.json'
        reports = lambda: next(m for m in self.read('metrics.json')['events'] if m['id'] == k)['reports']

        def write():
            notes = self.notes('analyse', k)
            return self.piece('analyse', k, digest(e['title'], e['candidates'], reports(), notes, options()['lens']), lambda: self.make('analyse', 'N2', tasks.analyse(self.day, self.cfg, e, notes), lambda: tasks.analyse_problems(self.day, self.cfg, e), f'analyse-{k}', name), lambda: not tasks.analyse_problems(self.day, self.cfg, e))
        return self.reviewed(write, lambda by: self.piece('verify', k, digest(self.read(name)), lambda: self.judge('verify', 'analyse', k, f'analysis-{k}', tasks.verify(self.day, self.cfg, e), str(by).split('+')[:1])))

    def picked(self, e):
        k = e['id']
        while not self.found[k].wait(1):
            if self.stop():
                raise Stopped()
        notes, assets = self.notes('pick', k), self.read(f'assets/{k}.json') or []

        def work():
            if not assets:
                put(self.day, f'picks/{k}.json', dict(id=k, picks=[], note='没有找到素材'))
                return None
            return self.make('pick', 'N4', tasks.pick(self.day, self.cfg, e, notes), lambda: tasks.pick_problems(self.day, self.cfg, e), f'pick-{k}', f'picks/{k}.json')
        self.piece('pick', k, digest([(a['src'], a.get('strip')) for a in assets], notes), work, lambda: self.read(f'picks/{k}.json') is not None and not tasks.pick_problems(self.day, self.cfg, e))

    def networked(self, e):
        """What led to what in this event, as a picture for the commentary. The places and sizes are the program's."""
        k, name, notes = e['id'], f'networks/{e["id"]}.json', self.notes('network', e['id'])

        def work():
            p = self.make('network', 'N9', tasks.network(self.day, self.cfg, e, notes), lambda: tasks.network_problems(self.day, self.cfg, e), f'network-{k}', name)
            net, v = network.of_event(self.read(name), self.read(f'analysis/{k}.json')), self.cfg['video']
            for lang in ('en', 'zh'):
                network.picture((v['width'], v['height']), 'time', net, lang).save(folder(self.day) / f'networks/{k}-{lang}.png')
            return p
        self.piece('network', k, digest(self.read(f'analysis/{k}.json'), notes), work, lambda: (folder(self.day) / f'networks/{k}-zh.png').is_file() and not tasks.network_problems(self.day, self.cfg, e))

    def polished(self, k, name, by, check, e=None):
        """The draft of the writer, told again in each language by its own editor, who sees nothing of the other one. The draft is kept; when nothing
        better comes for a language, its words are used as they are."""
        draft = self.read(f'drafts/{"frame" if k == "all" else k}.json')

        def one(step, rid, lang):
            notes, path, was = self.notes(step, k), f'langs/{k}-{lang}.json', tasks.lines(draft, k, lang)

            def work():
                put(self.day, path, was)
                p = self.helped(step, rid, tasks.language(self.day, self.cfg, k, lang, e, notes), lambda: tasks.language_problems(self.day, k, lang, draft, check), f'{step}-{k}', path)
                if not p:
                    put(self.day, path, was)
                return p
            return self.piece(step, k, digest(was, notes, tasks.style()), work, lambda: self.read(path) is not None and not tasks.language_problems(self.day, k, lang, draft, lambda f: []))
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(one, *x) for x in (('chinese', 'N13', 'zh'), ('english', 'N14', 'en'))]
        who = [j.result() for j in jobs]
        new = draft
        for lang in ('zh', 'en'):
            new = tasks.relined(new, k, lang, self.read(f'langs/{k}-{lang}.json'))
        put(self.day, name, new)
        return '+'.join(dict.fromkeys(x for p in (by, *who) for x in str(p or '').split('+') if x))

    def drafted(self, k, name, p):
        put(self.day, f'drafts/{k}.json', self.read(name))
        return p

    def written(self, e, before):
        k, name = e['id'], f'parts/{e["id"]}.json'
        for f in before:  # analysis and pictures are made at the same time
            f.result()

        def write():
            self.networked(e)
            notes = self.notes('script', k)
            by = self.piece('script', k, digest(self.read(f'analysis/{k}.json'), self.read(f'networks/{k}.json'), self.read(f'picks/{k}.json'), notes, tasks.place(self.day, e), tasks.style()), lambda: self.drafted(k, name, self.make('script', 'N5', tasks.script(self.day, self.cfg, e, notes), lambda: tasks.script_problems(self.day, self.cfg, e), f'script-{k}', name)), lambda: self.read(f'drafts/{k}.json') is not None and not tasks.script_problems(self.day, self.cfg, e))
            return self.polished(k, name, by, lambda f: tasks.script_problems(self.day, self.cfg, e, f), e)
        self.reviewed(write, lambda by: self.piece('proof', k, digest(self.read(name), self.read(f'networks/{k}.json')), lambda: self.judge('proof', 'script', k, f'script-{k}', tasks.proof(self.day, self.cfg, e), str(by).split('+'))))
        self.speakable.put(k)

    def framed(self, before):
        for f in before:
            f.result()

        def write():
            notes = self.notes('frame')
            by = self.piece('frame', 'all', digest([self.read(f'analysis/{k}.json') for k in self.ids], notes, tasks.style()), lambda: self.drafted('frame', 'frame.json', self.make('frame', 'N6', tasks.frame(self.day, self.cfg, notes), lambda: tasks.frame_problems(self.day, self.cfg), 'frame', 'frame.json')), lambda: self.read('drafts/frame.json') is not None and not tasks.frame_problems(self.day, self.cfg))
            return self.polished('all', 'frame.json', by, lambda f: tasks.frame_problems(self.day, self.cfg, f))
        self.reviewed(write, lambda by: self.piece('proof', 'all', digest(self.read('frame.json')), lambda: self.judge('proof', 'frame', 'all', 'script-frame', tasks.proof_frame(self.day, self.cfg), str(by).split('+'))))

    def worded(self, events):
        """The events with the search words of N10; with those of the editor where N10 gave none."""
        mark = lambda e: digest(e['title'], e['summary'], self.notes('material', e['id']))
        have = self.read('words.json') or {}
        todo = [e for e in events if (have.get(e['id']) or {}).get('mark') != mark(e)]
        if todo:
            notes = [n for n in self.notes('material') if n.get('event') in (None, 'all', *(e['id'] for e in todo))]
            p = self.helped('material', 'N10', tasks.footage(self.day, self.cfg, todo, notes=notes), lambda: tasks.footage_problems(self.day, todo, 'footage.json'), 'material', 'footage.json')
            new = self.read('footage.json') if p else {}
            have.update({e['id']: dict(mark=mark(e), by=p, words=new.get(e['id']) or e['footage']) for e in todo})
            put(self.day, 'words.json', have)
        return [dict(e, footage=have[e['id']]['words']) for e in events]

    def hunting(self, events):
        import material
        for e in events:
            self.cell('material', e['id'], 'running')
        events = self.worded(events)
        brought, words = self.read('import/import.json') or [], self.read('words.json')
        mark = lambda e: digest(words[e['id']]['words'], e['category'], [x for x in brought if x.get('event') in (None, e['id'])], len(self.notes('material', e['id'])))
        made, todo, few = load(self.day)['made'], [], []
        for e in events:
            if (made.get('material:' + e['id']) or {}).get('mark') == mark(e) and self.read(f'assets/{e["id"]}.json') is not None:
                self.cell('material', e['id'], 'done')
                self.found[e['id']].set()
            else:
                todo.append(e)

        def ready(e, text):
            with edit(self.day) as r:
                r['made']['material:' + e['id']] = dict(mark=mark(e), provider=words[e['id']].get('by'))
            self.cell('material', e['id'], 'done', text)
            self.found[e['id']].set()

        def first(e, text):
            if len(self.read(f'assets/{e["id"]}.json')) < self.cfg['limits']['fewest_pictures']:
                few.append(e)  # other words may find more
            else:
                ready(e, text)
        if todo:
            material.hunt(self.day, todo, first, self.note('material'), self.stop, self.cfg['limits']['footage_minutes'])
        if few and not self.stop():
            found = {e['id']: [a['name'][:60] for a in self.read(f'assets/{e["id"]}.json')] for e in few}
            p = self.helped('material', 'N10', tasks.footage(self.day, self.cfg, few, found), lambda: tasks.footage_problems(self.day, few, 'footage-2.json'), 'material-2', 'footage-2.json')
            new = self.read('footage-2.json') if p else {}
            material.hunt(self.day, [dict(e, footage=list(dict.fromkeys([*(new.get(e['id']) or [])[:7], *e['footage']]))[:10]) for e in few], ready, self.note('material'), self.stop, self.cfg['limits']['footage_minutes'] / 2)
        if self.stop():
            raise Stopped()

    def dubbing(self):
        """Speaks every script as soon as its review is over; several that wait are spoken together, because loading the voice takes time."""
        import film
        while True:
            names = [self.speakable.get()]
            while not self.speakable.empty():
                names.append(self.speakable.get())
            parts = [self.read(f'parts/{k}.json') for k in names if k]
            if parts:
                try:
                    film.speak(self.day, self.note('voice'), self.stop, dict(full=[s for x in parts for s in x['full']], short=[s for x in parts for s in x['short']]))
                except Exception:
                    pass  # spoken again in its own step, which reports what is wrong
            if None in names or self.stop():
                return

    def do_lines(self):
        events = get(self.day, 'events.json')['events']
        self.ids, self.found, self.speakable = [e['id'] for e in events], {e['id']: threading.Event() for e in events}, queue.Queue()
        with edit(self.day) as r:
            for k in list(r['lines']):
                if k not in [*self.ids, 'all']:
                    r['lines'].pop(k)
            for row in r['lines'].values():
                for k, x in row.items():
                    if x['status'] != 'done':
                        x['status'] = 'pending'
        self.measured(events)
        dub = threading.Thread(target=self.dubbing, daemon=True)
        if self.invoke is cli.invoke:
            dub.start()
        try:
            with ThreadPoolExecutor(3 * len(events) + 2) as pool:
                def hunted():
                    try:
                        self.hunting(events)
                    finally:
                        for x in self.found.values():
                            x.set()
                hunt = pool.submit(hunted)
                facts = {e['id']: pool.submit(self.analysed, e) for e in events}
                shots = {e['id']: pool.submit(self.picked, e) for e in events}
                texts = [pool.submit(self.written, e, (facts[e['id']], shots[e['id']])) for e in events]
                every = [hunt, *facts.values(), *shots.values(), *texts, pool.submit(self.framed, list(facts.values()))]
        finally:
            self.speakable.put(None)
        errors = [x for f in every if (x := f.exception())]
        if errors:
            raise next((x for x in errors if isinstance(x, Stopped)), errors[0])
        tasks.assemble(self.day)  # before the wait: whoever stops the program now finds the film when going on
        if dub.is_alive():
            with edit(self.day) as r:
                r['steps']['voice'].update(status='running', started=now())
            dub.join()

    def do_voice(self, note):
        import film
        if not get(self.day, 'film.json'):
            tasks.assemble(self.day)
        say_, p = lambda: film.speak(self.day, note, self.stop), None
        try:
            text, bad = say_()
            unsure, tried = [u for u in get(self.day, 'timing.json')['unsure'] if u['alike'] < 0.8], get(self.day, 'say.json') or {}
            unsure = [u for u in unsure if u['text'] not in tried][:40]
            if unsure and not bad:
                note(f'配音导演正在处理 {len(unsure)} 句可能读错的话')
                if p := self.helped('voice', 'N11', tasks.respell(self.day, unsure), lambda: tasks.respell_problems(self.day, unsure), 'voice', 'respell.json'):
                    new = {unsure[x['n'] - 1]['text']: x['say'] if x['verdict'] == 'say' else unsure[x['n'] - 1]['text'] for x in get(self.day, 'respell.json')['lines']}
                    put(self.day, 'say.json', {**tried, **new})
                    if any(k != v for k, v in new.items()):
                        text, bad = say_()
                        now_, worse = {u['text']: u['alike'] for u in get(self.day, 'timing.json')['unsure']}, {}
                        for u in unsure:
                            if new[u['text']] != u['text'] and now_.get(u['text'], 1) < u['alike']:
                                worse[u['text']] = u['text']  # the first reading was closer
                        if worse:
                            put(self.day, 'say.json', {**tried, **new, **worse})
                            text, bad = say_()
        except InterruptedError:
            raise Stopped()
        if bad:
            with edit(self.day) as r:
                n = r['rounds']['voice'] = r['rounds'].get('voice', 0) + 1
                if n <= 3:  # one remark for all events; the newest replaces the older ones
                    r['feedback']['script'] = [x for x in r['feedback'].get('script', []) if x['from'] != '配音程序'] + [{'from': '配音程序', 'text': bad + '。每件大事的脚本都按这个比例改'}]
            if n <= 3:
                raise Back('script', bad)
            raise ValueError(bad)
        left = len(get(self.day, 'timing.json')['unsure'])
        return dict(provider=p, summary=text + (f'；还有 {left} 句机器听着不确定' if left else ''))

    def do_film(self, note):
        import film
        notes = self.notes('film')
        cut = digest({k: get(self.day, 'film.json')[k] for k in ('full', 'short')}, notes)
        old = load(self.day)['made'].get('film:edit') or {}
        p = old.get('provider')
        if old.get('mark') != cut:
            (folder(self.day) / 'edit.json').unlink(missing_ok=True)
            if tasks.edited(get(self.day, 'film.json')):
                note('剪辑师正在定每个画面配哪一句')
                p = self.helped('film', 'N12', tasks.edit_film(self.day, self.cfg, notes), lambda: tasks.edit_problems(self.day), 'film', 'edit.json')
                if not p:
                    (folder(self.day) / 'edit.json').unlink(missing_ok=True)
            with edit(self.day) as r:
                r['made']['film:edit'] = dict(mark=cut, provider=p)
        return dict(provider=p, summary=film.make(self.day, note))

    def do_check(self, note):
        import film
        return film.check(self.day, note)

    def do_posts(self, note):
        note('发布编辑正在按成片定稿标题和简介')
        p = self.helped('posts', 'N6', tasks.posts(self.day, self.cfg, self.notes('posts')), lambda: tasks.posts_problems(get(self.day, 'posts.json')), 'posts', 'posts.json')
        if p:
            put(self.day, 'film.json', dict(get(self.day, 'film.json'), posts=get(self.day, 'posts.json')))
        return dict(provider=p, summary=get(self.day, 'film.json')['posts']['full']['zh']['title'])

    def do_screen(self, note):
        import film
        self.ids = [e['id'] for e in get(self.day, 'events.json')['events']]
        film.screen(self.day, note)
        note('审片员正在看 4 个视频')
        p = self.judge('screen', 'script', 'all', 'screen', tasks.screen(self.day, self.cfg), [], self.cfg['limits']['screens'])
        return dict(provider=p, summary=str(get(self.day, 'verdicts/screen.json').get('summary'))[:300])

    # ------------------------------------------------ the day

    def run(self):
        lock = file_lock(folder(self.day) / 'runner.lock', timeout=0.5)
        try:
            lock.__enter__()
        except TimeoutError:
            return load(self.day)['status']  # another process is at it
        threading.Thread(target=self.beat, daemon=True).start()
        try:
            with edit(self.day) as r:
                if r['status'] in ('WAITING', 'APPROVED', 'PUBLISHED') and all(x['status'] == 'done' for x in r['steps'].values()):
                    return r['status']
                r.setdefault('made', {}), r.setdefault('lines', {})
                r.update(status='RUNNING', error=None, runner=dict(pid=os.getpid(), heartbeat=now()))
                r.pop('pause', None), r.pop('gave_way', None)
                if 'network' not in r['steps'] and 'topics' in r['steps'] and any(r['steps'][x]['status'] != 'done' for x in r['steps']):  # a day that began with version 1.1 and is not finished
                    early = [x for x in ORDER[:ORDER.index('analyse')] if r['steps'].get(x, {}).get('status') != 'done']
                    reset(r, early[0] if early else 'analyse')
                    r['steps'].pop('measure', None)
                elif 'topics' not in r['steps'] and any(r['steps'][x]['status'] != 'done' for x in ORDER[:ORDER.index('voice')] if x in r['steps']):
                    reset(r, 'analyse')  # a day of version 1.0 that is not beyond its script
            while True:
                r = load(self.day)
                step = next((x for x in ORDER if (r['steps'].get(x) or dict(status='done'))['status'] != 'done'), None)
                if not step:
                    break
                if r.get('pause'):
                    raise Stopped()
                if step in LINES:
                    with edit(self.day) as r:
                        say(r, '各件大事同时制作')
                    self.do_lines()
                    with edit(self.day) as r:
                        say(r, '全部脚本完成')
                    continue
                with edit(self.day) as r:
                    r['steps'][step].update(status='running', started=now(), ended=None)
                    say(r, f'{TITLE[step]} 开始')
                try:
                    out = getattr(self, 'do_' + step)(self.note(step))
                except Back as e:
                    with edit(self.day) as r:
                        made = dict(r.get('made') or {})
                        reset(r, e.step)
                        r['made'] = made  # the new remarks change the marks of what has to be written again
                        say(r, f'{TITLE[step]} 退回「{TITLE[e.step]}」：{e}')
                    continue
                out = out if isinstance(out, dict) else dict(summary=out)
                with edit(self.day) as r:
                    r['steps'][step].pop('doing', None)
                    r['steps'][step].update(out, status='done', ended=now())
                    say(r, f'{TITLE[step]} 完成：{out.get("summary", "")}')
            with edit(self.day) as r:
                r.update(status='WAITING', error=None)
                say(r, '4 个视频已做好')
        except Stopped:
            with edit(self.day) as r:
                for x in r['steps'].values():
                    if x['status'] == 'running':
                        x['status'] = 'pending'
                r.update(status='STOPPED', error='已按你的要求暂停')
                r.pop('pause', None)
                r.pop('resume_at', None)
                say(r, '已暂停')
        except Exception as e:
            with edit(self.day) as r:
                for x in r['steps'].values():
                    if x['status'] == 'running':
                        x['status'] = 'failed'
                    x.pop('doing', None)
                r.update(status='BLOCKED', error=(str(e) if isinstance(e, (cli.Paused, ValueError)) else f'{type(e).__name__}: {e}')[:1200])
                say(r, '停下：' + r['error'])
            if os.environ.get('AINEWS_TRACE'):
                raise
        finally:
            self.over.set()
            with edit(self.day) as r:
                r['runner'].pop('heartbeat', None)
            lock.__exit__(None, None, None)
        return load(self.day)['status']


def spawn(*args):
    """In a process of its own, so that closing the window stops nothing."""
    if os.environ.get('AIWF_NOSPAWN'):
        return False
    subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'news.py'), *args], cwd=str(ROOT), creationflags=0x00000008 | 0x00000200 | NO_WINDOW, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def sealed():
    """What is fixed, as it stands in the files now."""
    import tasks
    cfg = json.loads((HERE.parent / 'config/news.json').read_text(encoding='utf-8'))
    return dict(fixed={k: cfg[k] for k in FIXED}, writing=hashlib.sha256('\n'.join((tasks.LANGUAGE, tasks.UNSAY.pattern, tasks.STIFF.pattern, tasks.AMERICAN.pattern, tasks.JUDGED)).encode()).hexdigest())


def drift():
    """Where the files differ from what Phil fixed."""
    was, now_ = read_json(HERE.parent / 'config/principles.json', {}) or {}, sealed()
    return [k for k in FIXED if (was.get('fixed') or {}).get(k) != now_['fixed'][k]] + (['writing'] if was.get('writing') != now_['writing'] else [])


def tidy():
    """Days that are out are cleared of everything large, every morning. Of days that did not go out and of trials the downloads go after
    some days, when nobody works on them any more, and the films after some weeks."""
    import publish
    for d in sorted(DAYS.iterdir()) if DAYS.is_dir() else []:
        try:
            if DAY.fullmatch(d.name) and ((d / 'items.json').is_file() or (d / 'video').is_dir()) and load(d.name)['status'] == 'PUBLISHED' and not publish.clear(d.name):
                publish.look(d.name)
                publish.clear(d.name)
        except Exception:
            pass  # asked again on the next day
    for d in sorted(DAYS.iterdir()) if DAYS.is_dir() else []:
        try:
            if DAY.fullmatch(d.name) and d.is_dir() and not d.is_symlink():
                r = load(d.name)
                idle = datetime.now().astimezone() - datetime.fromisoformat(r['updated']) > timedelta(hours=config()['limits']['trial_hours' if trial(d.name) and r['status'] == 'WAITING' else 'unsent_hours'])
                if idle and r['status'] in ('WAITING', 'STOPPED', 'BLOCKED') and (size := publish.sweep(d.name)):
                    with edit(d.name) as r:
                        say(r, f'没有再使用，自动删除了下载的素材和临时文件，腾出 {size / 1e6:.0f} MB；成片和稿子还在')
        except (OSError, ValueError, KeyError):
            pass
    keep = (datetime.now() - timedelta(days=config()['limits']['keep_days'])).strftime('%Y-%m-%d')
    for d in DAYS.iterdir() if DAYS.is_dir() else []:
        if DAY.fullmatch(d.name) and d.name < keep and d.is_dir() and not d.is_symlink():
            for sub in ('raw', 'work', 'voice', 'video', 'strips', 'review'):
                shutil.rmtree(d / sub, ignore_errors=True)
            (d / 'vectors.npy').unlink(missing_ok=True)


if __name__ == '__main__':
    cmd, day = (sys.argv + ['', ''])[1:3]
    if sys.stdout is None or sys.stderr is None:  # started by Windows without a window: there is nowhere to print, so it goes to a file
        p = HOME / 'logs/schedule.log'
        p.parent.mkdir(exist_ok=True)
        if p.is_file() and p.stat().st_size > 1_000_000:
            p.unlink()
        sys.stdout = sys.stderr = open(p, 'a', encoding='utf-8', buffering=1)
        print(now(), cmd, day)
    else:
        sys.stdout.reconfigure(encoding='utf-8')
    if cmd in ('run', 'daily', 'publish', 'due'):  # the computer does not go to sleep over it
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    if cmd in ('run', 'daily'):
        import publish
        if cmd == 'daily' and not day and not (day := started()):
            print('missed, and the next edition is near')
            raise SystemExit
        day = create(day or None)
        if not trial(day):
            make_way(day)
        try:
            tidy()
        except OSError:
            pass
        if changed := drift():
            with edit(day) as r:
                say(r, '程序文件和 Phil 固定的原则不同：' + '、'.join(dict(voice='声音', telling='开头和顺序', commentary='评论', rules='规则', writing='写作规则')[x] for x in changed) + '。声音、开头、评论和规则仍按固定的执行')
        print(Runner(day).run())
        if trial(day):  # by hand, to look at: nothing goes out and nothing else is touched
            raise SystemExit
        if load(day).get('gave_way') and load(day)['status'] == 'STOPPED':
            raise SystemExit
        if options()['repo_sync']:
            publish.sync_repo()  # the programs go to GitHub every day, also when nothing is published
        print(publish.decide(day))
        if not any(read_json(folder(d) / 'day.json', {}).get('upkeep') for d in issues() if date_of(d) == date_of(day)):   # the sources are looked after once a day
            import upkeep  # last, so that the films never wait for it
            print(upkeep.run(day))
            with edit(day) as r:
                r['upkeep'] = now()
    elif cmd == 'due':
        import publish
        print(publish.due())
    elif cmd == 'publish':
        import publish
        print(publish.finish(day))
    elif cmd == 'sources':
        import upkeep
        print(upkeep.run(max(d for d in issues() if (folder(d) / 'day.json').is_file())))
    elif cmd == 'seal':  # only after Phil asked for a change of the principles and approved the result
        write_json(HERE.parent / 'config/principles.json', dict(note='Phil 固定的原则。程序以这里为准；只有 Phil 要求修改并确认后，才用 news.py seal 重新固定。', by='Phil', date=now()[:10], version=json.loads((HERE.parent / 'config/news.json').read_text(encoding='utf-8'))['version'], **sealed()))
        print('fixed', drift())
    elif cmd == 'sync':
        import publish
        print(json.dumps(publish.sync_repo(), ensure_ascii=False))
    elif cmd == 'status':
        print(json.dumps({d.name: load(d.name)['status'] for d in sorted(DAYS.iterdir()) if (d / 'day.json').is_file()} if not day else load(day), ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
