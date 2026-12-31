"""AI News · runs one day from the search to the finished videos, then waits for Phil. After his approval publish.py sends them.

    python news.py run [YYYY-MM-DD]       make today's news, or go on where it stopped
    python news.py publish YYYY-MM-DD     send what Phil approved
    python news.py sync                   programs to the course repository
    python news.py status [YYYY-MM-DD]"""
import sys, time, threading, subprocess, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the folder of the program out
from concurrent.futures import ThreadPoolExecutor
from core import *
import agent_cli as cli
import collect, analyse, tasks

STEPS = [('collect', '检索', None), ('cluster', '聚类', None), ('select', '选大事', 'N1'), ('measure', '趋势和来源', None), ('analyse', '前因后果和预测', 'N2'), ('verify', '核查分析', 'N3'),
         ('material', '素材和地图', None), ('script', '脚本', 'N4'), ('proof', '核查脚本和画面', 'N3'), ('voice', '配音', None), ('film', '合成视频', None), ('check', '检查视频', None)]
ORDER, TITLE = [x[0] for x in STEPS], {x[0]: x[1] for x in STEPS}
STALE = 90


class Back(Exception):
    """A program found something that an earlier step has to repair."""
    def __init__(self, step, text):
        super().__init__(text)
        self.step = step


class Stopped(Exception):
    pass


def alive(r):
    hb = (r.get('runner') or {}).get('heartbeat')
    return bool(hb) and (datetime.now().astimezone() - datetime.fromisoformat(hb)).total_seconds() < STALE


def create(day=None):
    day = day or datetime.now().strftime('%Y-%m-%d')
    p = folder(day) / 'day.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(p.with_suffix('.lock')):
        if not p.is_file():
            write_json(p, dict(day=day, status='QUEUED', created=now(), updated=now(), version=config()['version'], steps={x: dict(status='pending') for x in ORDER}, feedback={}, rounds={}, open_issues=[], usage=dict(calls=0, claude=0, codex=0, seconds=0), limited={}, history=[], runner={}))
    return day


def reset(r, start, note=None, who='Phil'):
    """Redo from this step on."""
    for x in ORDER[ORDER.index(start):]:
        r['steps'][x] = dict(status='pending')
    if note:
        r['feedback'].setdefault(start, []).append({'from': who, 'text': str(note)[:3000]})
    for k in ('error', 'approved', 'resume_at'):
        r.pop(k, None)


class Runner:
    def __init__(self, day, invoke=None):
        self.day, self.invoke, self.cfg, self.over = day, invoke or cli.invoke, config(), threading.Event()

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

    def stop(self):
        return bool(load(self.day).get('pause'))

    # ------------------------------------------------ AI

    def platform(self, role, made=()):
        """(platform, model). What Codex wrote is always checked by Claude Code; other work by the platform that did not write it, if it has quota."""
        st, r = settings(), load(self.day)
        mine, model = role_choice(st, role)
        want = mine or ('claude' if 'codex' in made else 'codex' if made else role['executor'])
        t = datetime.now().astimezone()
        until = {p: datetime.fromisoformat(r['limited'][p]) if r['limited'].get(p) else None for p in cli.PROVIDERS}
        free = lambda p: st.get(p) and not (until[p] and until[p] > t)
        if free(want):
            return want, model if want == mine else None
        if free(cli.peer(want)) and not ('codex' in made and want == 'claude') and st.get('switch'):
            return cli.peer(want), None
        if not st.get(want) and not st.get(cli.peer(want)):
            raise cli.Paused('Claude Code 和 Codex 都已停用，请在「设置」启用')
        raise cli.Limit('额度用尽', until[want] or t + timedelta(minutes=30))

    def ask(self, step, rid, prompt, problems, name, made=()):
        """One piece of AI work, repeated with the reasons until the program finds no more problems. Returns the platform that did it."""
        role, faults, bad = next(x for x in self.cfg['roles'] if x['id'] == rid), 0, []
        tries = 0
        while True:
            if self.stop():
                raise Stopped()
            try:
                p, model = self.platform(role, made)
                text = tasks.head(role, self.cfg, None, self.day) + '\n\n' + prompt + ('\n\n# 上一次没有通过程序检查，在原文件上改好\n' + '\n'.join('- ' + b for b in bad) if bad else '') + '\n\n完成后，最后一条回复只写一句话摘要。'
                log = folder(self.day) / 'logs' / f'{name}.{tries + faults + 1}.log'
                log.parent.mkdir(exist_ok=True)
                log.with_suffix('.prompt.md').write_text(text, encoding='utf-8')
                out = self.invoke(p, text, folder(self.day), network=role['network'], timeout=self.cfg['limits']['timeout'], log=log, **(dict(model=model) if model else {}), **(dict(stop=self.stop) if self.invoke is cli.invoke else {}))
            except cli.Swapped:
                raise Stopped()
            except cli.Limit as e:
                until = (e.resets or datetime.now().astimezone() + timedelta(minutes=30)) + timedelta(minutes=2)
                p_ = locals().get('p')
                with edit(self.day) as r:
                    if p_:
                        r['limited'][p_] = until.isoformat(timespec='seconds')
                try:
                    self.platform(role, made)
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

    # ------------------------------------------------ steps

    def notes(self, step, event=None):
        return [n for n in load(self.day)['feedback'].get(step, []) if not event or n.get('event') in (None, 'all', event)]

    def do_collect(self, note):
        return collect.run(self.day, note)

    def do_cluster(self, note):
        return analyse.cluster(self.day, note)

    def do_select(self, note):
        p = self.ask('select', 'N1', tasks.select(self.day, self.cfg, self.notes('select')), lambda: tasks.select_problems(self.day, self.cfg), 'select')
        return dict(provider=p, summary='；'.join(e['title']['zh'] for e in get(self.day, 'events.json')['events']))

    def do_measure(self, note):
        return analyse.measure(self.day, note)

    def do_analyse(self, note):
        events, done, made = get(self.day, 'events.json')['events'], [], {}
        old = load(self.day)['steps']['analyse'].get('made') or {}
        known = {n.get('event') for n in self.notes('analyse')}

        def one(e):
            key, mine = e['id'], self.notes('analyse', e['id'])
            mark = json.dumps([e['title'], e['candidates'], mine], ensure_ascii=False)
            if (old.get(key) or {}).get('mark') == mark and not tasks.analyse_problems(self.day, self.cfg, e):
                return key, old[key]
            return key, dict(mark=mark, provider=self.ask('analyse', 'N2', tasks.analyse(self.day, self.cfg, e, mine), lambda: tasks.analyse_problems(self.day, self.cfg, e), f'analyse-{key}'))
        with ThreadPoolExecutor(self.cfg['limits']['agents']) as pool:
            jobs = [pool.submit(one, e) for e in events]
            errors = []
            for j in jobs:
                try:
                    k, v = j.result()
                except Exception as x:
                    errors.append(x)
                    continue
                made[k] = v
                done.append(k)
                with edit(self.day) as r:
                    r['steps']['analyse']['made'] = {**old, **made}
                    r['steps']['analyse']['doing'] = f'完成 {len(done)}/{len(events)} 件'
            if errors:
                raise next((x for x in errors if isinstance(x, Stopped)), errors[0])
        n = sum(len(get(self.day, f'analysis/{e["id"]}.json')['forecasts']) for e in events)
        return dict(made=made, provider='、'.join(sorted({v['provider'] for v in made.values()})), summary=f'{len(events)} 件大事的前因后果，{n} 条预测')

    def judge(self, step, target, name, prompt, made):
        """A review that sends the author back at most twice. Serious remarks that remain are Phil's to decide."""
        if before := [i for i in (get(self.day, f'verdicts/{name}.json') or {}).get('issues') or [] if load(self.day)['rounds'].get(step)]:
            prompt += '\n\n# 这是复查\n你上一轮提出了下面的意见，作者已经修改。逐条确认是否改好，并检查修改的地方有没有带来新的错误。没有改动的内容上一轮已经核查过，不用再查，也不要提出新的小问题。\n' + json.dumps(before, ensure_ascii=False)
        p = self.ask(step, 'N3', prompt, lambda: tasks.verdict_problems(self.day, name), step, made)
        v = get(self.day, f'verdicts/{name}.json')
        r = load(self.day)
        hard = [i for i in v['issues'] if i.get('severity') in ('blocker', 'major')]
        if v['verdict'] == 'revise':
            if r['rounds'].get(step, 0) < self.cfg['limits']['rounds']:
                with edit(self.day) as r:
                    r['rounds'][step] = r['rounds'].get(step, 0) + 1
                    r['feedback'][target] = [n for n in r['feedback'].get(target, []) if n['from'] == 'Phil'] + [{'from': '核查员', 'event': i.get('event'), 'text': f'[{i["severity"]}] {i.get("where", "")}：{i.get("detail", "")}'[:1500]} for i in hard]
                raise Back(target, f'核查员要求修改 {len(hard)} 处：{v.get("summary", "")}')
            if any(i['severity'] == 'blocker' for i in hard):
                raise ValueError('修改两轮后仍有严重问题：' + '；'.join(str(i.get('detail')) for i in hard if i['severity'] == 'blocker')[:900])
        with edit(self.day) as r:
            r['open_issues'] = [i for i in r['open_issues'] if i.get('step') != step] + [dict(step=step, severity=i.get('severity'), event=i.get('event'), detail=str(i.get('detail'))[:500]) for i in v['issues']]
        return dict(provider=p, summary=str(v.get('summary'))[:300])

    def do_verify(self, note):
        return self.judge('verify', 'analyse', 'analysis', tasks.verify(self.day, self.cfg), [v['provider'] for v in load(self.day)['steps']['analyse'].get('made', {}).values()])

    def do_material(self, note):
        import material
        return material.gather(self.day, note)

    def do_script(self, note):
        p = self.ask('script', 'N4', tasks.script(self.day, self.cfg, self.notes('script')), lambda: tasks.script_problems(self.day, self.cfg), 'script')
        f = get(self.day, 'film.json')
        return dict(provider=p, summary=f'完整版 {len(f["full"])} 个镜头，Shorts {len(f["short"])} 个镜头')

    def do_proof(self, note):
        return self.judge('proof', 'script', 'film', tasks.proof(self.day, self.cfg), [load(self.day)['steps']['script'].get('provider')])

    def do_voice(self, note):
        import film
        try:
            text, bad = film.speak(self.day, note, self.stop)
        except InterruptedError:
            raise Stopped()
        if bad:
            with edit(self.day) as r:
                n = r['rounds']['voice'] = r['rounds'].get('voice', 0) + 1
                if n <= 3:
                    r['feedback'].setdefault('script', []).append({'from': '配音程序', 'text': bad})
            if n <= 3:
                raise Back('script', bad)
            raise ValueError(bad)
        return text

    def do_film(self, note):
        import film
        return film.make(self.day, note)

    def do_check(self, note):
        import film
        return film.check(self.day, note)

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
                r.update(status='RUNNING', error=None, runner=dict(pid=os.getpid(), heartbeat=now()))
                r.pop('pause', None)
            while True:
                r = load(self.day)
                step = next((x for x in ORDER if r['steps'][x]['status'] != 'done'), None)
                if not step:
                    break
                if r.get('pause'):
                    raise Stopped()
                with edit(self.day) as r:
                    r['steps'][step].update(status='running', started=now(), ended=None)
                    say(r, f'{TITLE[step]} 开始')
                try:
                    out = getattr(self, 'do_' + step)(self.note(step))
                except Back as e:
                    with edit(self.day) as r:
                        keep = r['steps']['analyse'].get('made')
                        reset(r, e.step)
                        if e.step == 'analyse' and keep:
                            r['steps']['analyse']['made'] = keep
                        say(r, f'{TITLE[step]} 退回「{TITLE[e.step]}」：{e}')
                    continue
                out = out if isinstance(out, dict) else dict(summary=out)
                with edit(self.day) as r:
                    r['steps'][step].pop('doing', None)
                    r['steps'][step].update(out, status='done', ended=now())
                    say(r, f'{TITLE[step]} 完成：{out.get("summary", "")}')
            with edit(self.day) as r:
                r.update(status='WAITING', error=None)
                say(r, '4 个视频已做好，等你看过后批准')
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


def tidy():
    """Days that are out are cleared. Raw downloads of days that never went out are removed after some weeks."""
    import publish
    for d in sorted(DAYS.iterdir()) if DAYS.is_dir() else []:
        try:
            if DAY.fullmatch(d.name) and (d / 'items.json').is_file() and load(d.name)['status'] == 'PUBLISHED' and not publish.clear(d.name):
                publish.look(d.name)
                publish.clear(d.name)
        except Exception:
            pass  # asked again on the next day
    keep = (datetime.now() - timedelta(days=config()['limits']['keep_days'])).strftime('%Y-%m-%d')
    for d in DAYS.iterdir() if DAYS.is_dir() else []:
        if DAY.fullmatch(d.name) and d.name < keep and d.is_dir() and not d.is_symlink():
            for sub in ('raw', 'work', 'voice'):
                shutil.rmtree(d / sub, ignore_errors=True)
            (d / 'vectors.npy').unlink(missing_ok=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd, day = (sys.argv + ['', ''])[1:3]
    if cmd == 'run':
        day = create(day or None)
        try:
            tidy()
        except OSError:
            pass
        print(Runner(day).run())
    elif cmd == 'publish':
        import publish
        print(publish.finish(day))
    elif cmd == 'sync':
        import publish
        print(json.dumps(publish.sync_repo(), ensure_ascii=False))
    elif cmd == 'status':
        print(json.dumps({d.name: load(d.name)['status'] for d in sorted(DAYS.iterdir()) if (d / 'day.json').is_file()} if not day else load(day), ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
