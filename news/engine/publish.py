"""After Phil approved a day, or by itself when Phil chose automatic publishing and all checks passed: four videos to YouTube, the short ones to the other platforms through Socialync, the page of the day to
OzAtlas, the programs to the course repository. What is done is written down at once and never sent twice.

The shared programs do the sending: youtube (sign-in, channel), publisher (Socialync, GitHub access), gitsync (one commit with the differences)."""
import hashlib, html, shutil, time
from urllib.parse import urlencode, quote
from core import *
import keys, publisher, youtube, gitsync, network
from publisher import need

NAMES = dict(youtube='YouTube（4 个视频）', website='OzAtlas 网站', tiktok='TikTok（短视频）', instagram='Instagram（短视频）', facebook='Facebook（短视频）', x='X（短视频）')
PAUSE = time.sleep  # replaced in the tests
SOCIAL = ('tiktok', 'instagram', 'facebook', 'x')
FILMS = ('full-en', 'full-zh', 'short-en', 'short-zh')
SPEAK = dict(en='en', zh='zh-Hans')
FIELD = dict(politics=('Politics', '政治'), security=('Security', '安全'), economy=('Economy', '经济'), nature=('Environment', '自然环境'), technology=('Technology', '科技'), health=('Health', '健康'), society=('Society', '社会'))
AI = dict(en='Maps, charts and real footage. The voice is synthesised by AI. The analysis was written with AI from the sources below and checked in a separate AI review{person}.{view} Where things are heading is a judgement, not a certainty.',
          zh='画面是地图、图表和真实影像。配音由 AI 合成。分析由 AI 依据下列来源撰写，经单独的 AI 核查{person}。{view}对走向的看法是判断，不是定论。')
VIEW = dict(en=' Parts marked as commentary are the opinion of this channel.', zh='标明“评论”的部分是本频道的观点。')
LEAN = dict(strong=('Very likely', '很可能'), moderate=('Likely', '较可能'), slight=('Possible', '也有可能'))
PERSON = dict(en=', and approved by a person', zh='，并由人批准')


def about(day, lang, by=None):
    """What the viewer is told about how it was made. That a person approved it is said only when one did."""
    by = by or (plan_of(day) or {}).get('by', 'Phil')
    commented = any((get(day, f'analysis/{e["id"]}.json') or {}).get('view') for e in get(day, 'events.json')['events'])
    return AI[lang].format(person=PERSON[lang] if by == 'Phil' else '', view=VIEW[lang] if commented else '')


def plan_of(day):
    return get(day, 'publish.json')


def cutoff(text, size):
    """At most `size` bytes of UTF-8, whole lines."""
    out = []
    for line in text.split('\n'):
        if len('\n'.join([*out, line]).encode()) > size:
            break
        out.append(line)
    return '\n'.join(out).rstrip()


def page_url(day, lang):
    pub = registry()['publishing']
    return f'{pub["site"]}{config()["publishing"]["site_paths"][lang]}{day}/'


def clock(x):
    return f'{int(x // 60)}:{int(x % 60):02d}'


def text_of(day, name, by='Phil', site=True):
    """Title, description and tags of one video on YouTube."""
    kind, lang = name.split('-')
    film, timing = get(day, 'film.json'), get(day, 'timing.json')['shots'][name]
    p, events = film['posts'][kind][lang], get(day, 'events.json')['events']
    clean = lambda t: re.sub(r'[<>]', '', str(t)).strip()
    title = clean(p['title'])[:100]
    if (mark := label_of(day, lang)) and len(title) + len(mark) < 100:   # the two editions of a day are told apart
        title += ' ' + mark
    w = dict(en=('Chapters', 'Sources', 'Footage', 'Full report, network pictures and sources: '), zh=('章节', '来源', '画面', '完整报道、来龙去脉图和来源：'))[lang]
    lines = [clean(p['text']), *(['', w[3] + page_url(day, lang)] if site else []), '', about(day, lang, by)]  # no link to a page that is not made
    if kind == 'full':
        rows, seen = [(0, dict(en='Today', zh='今日要闻')[lang])], set()
        for s in timing:
            if s['event'] and s['event'] not in seen:
                seen.add(s['event'])
                rows.append((s['start'], next(e for e in events if e['id'] == s['event'])['title'][lang]))
        if len(rows) > 3 and all(b[0] - a[0] >= 10 for a, b in zip(rows, rows[1:])):  # YouTube's rule for chapters
            lines += ['', w[0], *(f'{clock(t)} {clean(x)}' for t, x in rows)]
    lines += ['', w[2], *credits(day, kind, lang)]
    if kind == 'full':
        lines += ['', w[1], *(f'{e["title"][lang]}: ' + ' '.join(links(day, e['id'])[:3]) for e in events)]
    return dict(title=title, text=cutoff(clean('\n'.join(lines)), 4900), tags=[clean(t)[:60] for t in p['tags']][:12])


def links(day, event):
    a = get(day, f'analysis/{event}.json')
    return list(dict.fromkeys(u for x in [*a['facts'], *a['causes']['direct'], *a['causes']['deep'], *(a.get('view') or {}).get('evidence', []), *(a.get('view') or {}).get('precedents', [])] for u in x['sources'] if re.match(r'https?://[^\s<>"]+$', u)))


def credits(day, kind, lang):
    assets, film = {a['id']: a for a in get(day, 'assets.json', [])}, get(day, 'film.json')
    used = list(dict.fromkeys(x['asset'] for k in ([kind] if kind else ('full', 'short')) for s in film[k] for x in s['visuals'] if x.get('asset')))
    return list(dict.fromkeys([f'{a["name"][:70]} — {a["author"][:60]}, {a["license"]}' + (f' {a["page"]}' if a.get('page') else '') for a in map(assets.get, used)])) + [dict(en='Maps: Natural Earth (public domain)', zh='地图：Natural Earth（公有领域）')[lang]]


# ---------------------------------------------------------------- approval

def problems(day):
    """What stands in the way of publishing this day: {channel: reason}."""
    opt, check, out = options(), get(day, 'check.json', {}), {}
    if not keys.bound('youtube'):
        out['youtube'] = '尚未绑定 YouTube'
    if not keys.bound('github'):
        out['website'] = '尚未绑定网站令牌'
    for ch in SOCIAL:
        if not keys.bound('social'):
            out[ch] = '尚未绑定 Socialync'
        elif not opt.get('profile'):
            out[ch] = '请先在「设置」读取账号，并选择 Socialync 资料组'
        elif not (opt.get('accounts') or {}).get(ch):
            out[ch] = 'Socialync 资料组里没有连接这个平台'
    longest = max((check.get(f'short-{l}', {}).get('seconds', 0) for l in ('en', 'zh')), default=0)
    if 'x' not in out and longest > config()['video']['x_seconds']:
        out['x'] = f'短视频 {longest:.0f} 秒，X 普通账号最长 140 秒'
    return out


def holds(day):
    """Why a day must not go out without Phil, although Phil chose automatic publishing."""
    r, out = load(day), []
    if serious := [i for i in r.get('open_issues') or [] if i.get('severity') in ('blocker', 'major')]:
        out.append(f'核查员还有 {len(serious)} 条重要意见')
    if doubt := [u for u in get(day, 'timing.json', {}).get('unsure') or [] if u.get('alike', 1) < 0.5]:
        out.append(f'{len(doubt)} 句配音可能读错')
    if why := problems(day).get('youtube'):
        out.append(why)
    if datetime.now().astimezone() > datetime.fromisoformat(r['publish_at']) + timedelta(hours=config()['limits']['late_hours']):
        out.append('已经比发布时间晚太多')
    if later := [d for d in issues() if d > day and get(d, 'events.json')]:
        out.append(f'新的一期（{date_of(later[-1])} {label_of(later[-1], "zh")}'.strip() + '）已经开始，这一期的内容旧了')
    return out


def decide(day):
    """At the end of a run: with automatic publishing, a day that passed everything is approved for its hour. Anything else waits for Phil."""
    r, plan = load(day), options()['schedule']
    if trial(day) or r['status'] != 'WAITING' or not r.get('auto') or not plan['on'] or plan['mode'] != 'auto':
        return r['status']
    if why := holds(day):
        with edit(day) as r:
            if r.get('held') != '；'.join(why):
                r['held'] = '；'.join(why)
                say(r, '没有自动发布，等你决定：' + r['held'])
        return 'WAITING'
    bad = problems(day)
    approve(day, [c for c in options()['channels'] if c not in bad or c == 'youtube'], by='auto', at=r['publish_at'])
    return finish(day)


def due():
    """Started by Windows at the publishing hour, in case the process that waited for it is gone."""
    out = {}
    for d in issues()[-4:]:
        try:
            status = load(d)['status']
            if status == 'WAITING':
                out[d] = decide(d)
            elif status == 'APPROVED':
                out[d] = finish(d)
        except (ValueError, OSError) as e:
            out[d] = str(e)
    return out


def recall(day):
    """Phil takes back an approval whose hour has not come."""
    with file_lock(folder(day) / 'publish.lock', timeout=2):
        plan = plan_of(day)
        need(plan and load(day)['status'] == 'APPROVED' and not started(plan), '已经开始发布，不能撤回')
        (folder(day) / 'publish.json').unlink()
        with edit(day) as r:
            r.update(status='WAITING', error=None, auto=False)
            r.pop('approved', None)
            say(r, 'Phil 撤回了定时发布')


def started(plan):
    return any(x != 'PENDING' for x in plan['state'].values()) or bool(plan.get('doing')) or any(f.get('post') or f.get('sending') for f in plan['films'].values())


def approve(day, channels, by='Phil', at=None):
    """Freezes what Phil has watched, or what passed every check: exactly these files go out, at once or at the hour `at`."""
    need(not trial(day), '手动测试的内容不能发布')
    with edit(day) as r:
        need(r['status'] == 'WAITING' and all(x['status'] == 'done' for x in r['steps'].values()), '这一天还没有做好，或已经批准')
        bad, opt = problems(day), options()
        chosen = [c for c in NAMES if c in set(channels)]
        need(chosen, '请至少选择一个发布渠道')
        for c in chosen:
            need(c not in bad, f'{NAMES[c]}：{bad.get(c)}')
        need('website' not in chosen or 'youtube' in chosen, '网站页面嵌入 YouTube 视频，需要同时选择 YouTube')
        check, files = get(day, 'check.json'), {}
        for name in FILMS:
            p = folder(day) / f'video/{name}.mp4'
            need(p.is_file() and sha(p) == check[name]['sha256'], f'{name} 与检查过的版本不同，请重新合成')
            files[name] = dict(text_of(day, name, by, 'website' in chosen), file=f'video/{name}.mp4', sha256=check[name]['sha256'])
        film = get(day, 'film.json')
        plan = dict(id='N-' + day, day=day, approved=now(), by=by, at=at if at and datetime.fromisoformat(at) > datetime.now().astimezone() else None, state={c: 'PENDING' for c in chosen}, errors={}, films=files, channel=youtube.channel() if 'youtube' in chosen else None, revisions=[])
        chs = [c for c in chosen if c in SOCIAL]
        if chs:
            posts = lambda: [dict(key=f'short-{l}', file=f'video/short-{l}.mp4', sha256=check[f'short-{l}']['sha256'], title=files[f'short-{l}']['title'], text=re.sub(r'[<>]', '', film['posts']['short'][l]['text'])[:270], when=publisher.soon()) for l in ('en', 'zh')]
            plan['publish'] = dict(profile=opt['profile'], tiktok_privacy=opt['tiktok_privacy'], accounts=opt.get('accounts') or {}, channels={c: dict(name=NAMES[c], now=True, state='PENDING', posts=posts()) for c in chs})
        put(day, 'publish.json', plan)
        r.update(status='APPROVED', approved=now(), error=None)
        say(r, ('Phil 批准发布：' if by == 'Phil' else '全部检查通过，自动发布：') + '、'.join(NAMES[c] for c in chosen) + ('，时间 ' + plan['at'][5:16].replace('T', ' ') if plan['at'] else ''))


# ---------------------------------------------------------------- YouTube

def upload(data, p, lang, expected, note):
    """Like youtube.upload, with the category and language of a news video. The voice is synthetic, so YouTube's mark for
    altered or synthetic content is on (config: youtube_synthetic); the description says what is real."""
    cfg, a = config()['publishing'], youtube.account()
    access = youtube.token(a)
    if expected and youtube.whose(access)['id'] != expected:
        raise ValueError('绑定的 YouTube 频道与批准时不同，请重新确认')
    body = json.dumps(dict(snippet=dict(title=p['title'], description=p['text'], tags=p['tags'], categoryId=cfg['youtube_category'], defaultLanguage=SPEAK[lang], defaultAudioLanguage=SPEAK[lang]),
                           status=dict(privacyStatus='public', selfDeclaredMadeForKids=False, containsSyntheticMedia=bool(cfg.get('youtube_synthetic')), embeddable=True)), ensure_ascii=False).encode()
    status, head, raw = youtube.send('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', {
        'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Length': str(len(data)), 'X-Upload-Content-Type': 'video/mp4'}, body)
    if status != 200 or not head.get('location'):
        raise ValueError(youtube.problem(status, raw))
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
            note(at / total)
            continue
        if status and status < 500:
            raise ValueError(youtube.problem(status, raw))
        failed += 1
        if failed > 8:
            raise youtube.Unknown('上传多次中断，下次会先到频道核对，再决定是否重传')
        youtube.WAIT(min(2 ** failed, 60))


def uploaded(title, since):
    """The id of a video of this title that reached the channel after `since`, or None. Asked before anything is sent again."""
    access = youtube.token(youtube.account())
    mine = youtube.ask('channels', access, part='contentDetails', mine='true')['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    for x in youtube.ask('playlistItems', access, part='snippet', playlistId=mine, maxResults=50).get('items') or []:
        s = x['snippet']
        if s['title'].strip() == title.strip() and utc(s['publishedAt']) >= utc(since) - timedelta(minutes=5):
            return s['resourceId']['videoId']


def to_youtube(day, plan, save, note):
    for name in FILMS:
        p, lang = plan['films'][name], name.split('-')[1]
        if p.get('post'):
            continue
        video = uploaded(p['title'], p['sending']) if p.get('sending') else None
        if not video:
            data = (folder(day) / p['file']).read_bytes()
            need(hashlib.sha256(data).hexdigest() == p['sha256'], f'{name} 与批准的版本不一致')
            p['sending'] = now()
            save()
            try:
                video = upload(data, p, lang, (plan.get('channel') or {}).get('id'), lambda x: note(f'上传 {name} {x:.0%}'))
            except youtube.Unknown:
                raise
            except ValueError:  # refused: nothing arrived
                p.pop('sending')
                save()
                raise
        p.pop('sending', None)
        p.update(post=video, url=f'https://www.youtube.com/{"watch?v=" if name.startswith("full") else "shorts/"}{video}', when=now())
        save()


# ---------------------------------------------------------------- the other platforms

def frozen(s, f):
    data = (folder(s['day']) / f['file']).read_bytes()
    need(hashlib.sha256(data).hexdigest() == f['sha256'], f'{f["file"]} 与批准的版本不一致')
    return data


publisher.frozen = frozen  # in this process only: the approved files of a news day lie in its own folder


def to_social(plan, chs, save):
    need(set(chs) <= set(SOCIAL) and not {'youtube', 'shorts'} & set(plan['publish']['channels']), 'YouTube 的长视频和 Shorts 只用本机的 YouTube 接口上传，不经过 Socialync')   # Phil, 2027-01-02
    bad = publisher.send_social(plan, chs, save)
    for ch in chs:
        if ch in bad:
            plan['errors'][ch] = str(bad[ch])[:300]
        else:
            plan['state'][ch] = 'SUBMITTED'
            plan['errors'].pop(ch, None)
    save()


def look(day):
    """What Socialync says about the posts that went out."""
    with file_lock(folder(day) / 'publish.lock', timeout=2):
        plan = plan_of(day)
        for ch, c in ((plan or {}).get('publish') or {}).get('channels', {}).items():
            if plan['state'][ch] == 'SUBMITTED':
                publisher.look_social(ch, c)
                if c.get('error'):
                    plan['errors'][ch] = c['error']
                elif c['state'] == 'ONLINE':
                    plan['state'][ch] = 'ONLINE'
                    plan['errors'].pop(ch, None)
        if plan:
            put(day, 'publish.json', plan)


# ---------------------------------------------------------------- pages on OzAtlas

W = dict(
    en=dict(news='World News, Analysed', stories='In this edition', hero='World news, <span class="grad-text">analysed.</span>', read='Read the analysis', film='Full video', brief='Short', earlier='Earlier days', intro='The events of each day that matter most to the world: what happened, why, and where it is heading.', full='Full analysis', short='News in under 3 minutes', other='Watch in Chinese', view='Commentary: our view', proof='Evidence', past='What happened before', steps='How the evidence leads to what comes next', alike='The same', differs='Different this time', counter='The strongest objection', answer='Our answer', outlook='Where this leads', what='What happened', press='How the world reported it',
            why='Why it happened', effects='What it changes', next='Where it is heading', path='What led to what', together='What belongs together', until='by', basis='Based on', signals='Watch for', against='Would change our view', sources='Sources', disputes='What is disputed', outlets='outlets', countries='countries', trend='Reports per hour, last 24 hours', where='Outlets by continent',
            links='Who is connected', days='All days', footage='Footage and maps', rising='Coverage rising', falling='Coverage falling', steady='Coverage steady', single='one source', disputed='disputed', actors='The most connected actors today, by reports that name them together with these events.', method='Method', background='Background',
            how='Reports come from the public feeds of more than 400 news outlets on six continents. Reports of the same event are grouped by the meaning of their text. An event counts by outlets, countries and continents, not by clicks.'),
    zh=dict(news='每日世界大事', stories='本期新闻', hero='每日<span class="grad-text">世界大事</span>', read='看图文分析', film='完整视频', brief='短视频', earlier='往日新闻', intro='每天影响世界的大事：发生了什么，为什么发生，事情会往哪走。', full='完整分析', short='3 分钟看新闻', other='观看英文版', view='评论：我们的观点', proof='证据', past='过往的新闻和事实', steps='由证据推出走向', alike='相同', differs='这次不同', counter='最有力的反对意见', answer='我们的回应', outlook='据此判断', what='发生了什么', press='各国媒体怎样报道', why='为什么发生', effects='改变了什么', next='事情会往哪走', path='来龙去脉', together='哪些事连在一起', until='截至', basis='依据', signals='观察',
            against='什么会推翻它', sources='来源', disputes='有争议的地方', outlets='家媒体', countries='个国家', trend='过去 24 小时每小时报道量', where='各洲媒体数', links='谁和谁有关', days='所有日期', footage='影像和地图', rising='热度上升', falling='热度回落', steady='热度平稳', single='单一来源', disputed='有争议',
            actors='今天与这些大事联系最多的角色，按共同出现的报道数计算。', method='方法', background='背景', how='报道来自六大洲 400 多家新闻媒体的公开订阅源。程序按文字含义把同一事件的报道归在一起，用媒体数、国家数和洲数衡量影响，不看点击量。'))
WEEK = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
CONTINENT = dict(EU=('Europe', '欧洲'), AF=('Africa', '非洲'), AS=('Asia', '亚洲'), OC=('Oceania', '大洋洲'), NA=('North America', '北美洲'), SA=('South America', '南美洲'))
CSS = '''/* AI News pages. Written by a program, see github.com/lofophil/course/tree/main/news */
.nw-map{position:relative;border:1px solid rgba(148,163,184,.18);border-radius:14px;overflow:hidden;background:#0a1220}
.nw-map img{display:block;width:100%}
.nw-map a{position:absolute;transform:translate(-50%,-50%);min-width:26px;height:26px;border-radius:13px;background:#f97316;color:#fff;font:700 13px/26px system-ui;text-align:center;text-decoration:none;box-shadow:0 0 0 5px rgba(249,115,22,.25)}
.nw-map a:hover,.nw-map a:focus{background:#fff;color:#c2410c;z-index:2}
.nw-video{position:relative;aspect-ratio:16/9;max-width:560px;border-radius:14px;overflow:hidden;background:#000}
.nw-video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
/* Phil, 2027-01-02, as on the courses page: a video is at most 560 px wide, so that it is seen together with the stories */
.nw-video.tall{width:225px;height:400px;aspect-ratio:auto}
.nw-two{display:grid;grid-template-columns:minmax(0,560px) auto minmax(0,1fr);gap:28px clamp(24px,2.6vw,44px);align-items:start}
.nw-two h2{font-size:20px;line-height:1.3;margin:0 0 12px}.nw-two .nw-list{margin:0}.nw-two .nw-list li:first-child a{border-top:0;padding-top:0}
.nw-list{margin:18px 0 0;padding:0;list-style:none}
.nw-list a{display:grid;grid-template-columns:34px 1fr;padding:9px 0;color:inherit;text-decoration:none;border-top:1px solid rgba(148,163,184,.14)}
.nw-list b{color:#f97316}
.nw-event{padding:44px 0;border-top:1px solid rgba(148,163,184,.18);scroll-margin-top:70px}
.nw-event h2{margin:6px 0 12px;text-wrap:balance}
.nw-event h3{margin:28px 0 8px;font-size:1.05rem}
.nw-event p,.nw-event li{max-width:72ch}
.nw-f{display:grid;grid-template-columns:92px 1fr;gap:18px;padding:16px 0;border-top:1px solid rgba(148,163,184,.14)}
.nw-f>b{font-size:1.05rem;line-height:1.5;color:#fbbf24;font-variant-numeric:tabular-nums}
.nw-f p{margin:0 0 6px}.nw-f small{display:block;opacity:.75;margin-top:3px;max-width:72ch}
.nw-src{font-size:.86rem;opacity:.85;overflow-wrap:anywhere}
.nw-view{margin-top:28px;padding:4px 22px 14px;border:1px solid rgba(249,115,22,.45);border-radius:14px;background:rgba(249,115,22,.06)}
.nw-view h3{color:#f97316}
.nw-view .nw-claim{font-size:1.2rem;line-height:1.5}
.nw-tag{font-size:.75rem;border:1px solid currentColor;border-radius:4px;padding:0 5px;opacity:.7;white-space:nowrap}
.nw-pic{display:block;width:100%;height:auto;border-radius:12px;border:1px solid rgba(148,163,184,.18)}
/* the directory */
.nw-newest{display:grid;grid-template-columns:minmax(0,560px) minmax(0,1fr);gap:24px clamp(24px,2.6vw,48px);align-items:start;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:clamp(16px,2vw,32px)}
.nw-newest .actions{margin-top:18px}
.nw-newest h2{font-size:clamp(21px,1.8vw,29px);line-height:1.3;margin:8px 0 14px;text-wrap:balance}
.nw-newest h2 a,.nw-row h3 a{color:var(--text)}
.nw-newest h2 span{display:inline-block}
.nw-stories{list-style:none;columns:2 300px;column-gap:36px}
.nw-stories li{border-top:1px solid var(--border);break-inside:avoid}
.nw-stories li>a,.nw-stories li:not(:has(a)){color:var(--text);font-size:15px;line-height:1.45}
.nw-stories li>a,.nw-stories li:not(:has(a)){display:grid;grid-template-columns:30px 1fr;padding:8px 0}
.nw-stories b{font-family:var(--mono);font-weight:500;color:var(--cyan)}
.nw-stories a:hover span{text-decoration:underline}.nw-stories a:hover{text-decoration:none}
.nw-month{border-top:1px solid var(--border-strong)}
.nw-month summary{cursor:pointer;padding:16px 0;font-size:19px;font-weight:600}
.nw-month summary span{font-family:var(--mono);font-size:12.5px;font-weight:400;color:var(--muted);margin-left:10px}
.nw-month ul{list-style:none;padding-bottom:20px}
.nw-row{display:grid;grid-template-columns:76px minmax(0,1fr);gap:20px;padding:20px 0;border-top:1px solid var(--border)}
.nw-row time{font-family:var(--mono);font-size:12.5px;color:var(--muted);text-align:center}
.nw-row time b{display:block;font-size:32px;line-height:1.1;font-weight:600;color:var(--text)}
.nw-row h3{font-size:18.5px;line-height:1.4}
.nw-row p{color:var(--muted);font-size:14.5px;margin:4px 0 8px;max-width:110ch}
.nw-links{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:14.5px}
@media(max-width:1180px){.nw-two{grid-template-columns:minmax(0,560px) auto;justify-content:start}.nw-two .nw-stand{grid-column:1/-1}}
@media(max-width:960px){.nw-newest{grid-template-columns:1fr}}
@media(max-width:600px){.nw-row{grid-template-columns:50px minmax(0,1fr);gap:14px}.nw-row time b{font-size:26px}}
@media(max-width:820px){.nw-two{grid-template-columns:1fr}.nw-f{grid-template-columns:1fr;gap:4px}}
'''


def world_svg():
    """One picture of the world for all days, equal-area enough for pins: longitude and latitude in a straight grid from 80° N to 58° S."""
    d = json.loads((DATA / 'countries_110m.geojson').read_text(encoding='utf-8'))
    out = []
    for f in d['features']:
        g = f['geometry']
        for poly in [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']:
            ring = poly[0]
            if max(p[1] for p in ring) > -57:
                out.append('M' + 'L'.join(f'{(x + 180) * 3:.0f} {(80 - max(min(y, 80), -58)) * 3:.0f}' for x, y in ring) + 'Z')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 414"><rect width="1080" height="414" fill="#0a1220"/><path d="{"".join(out)}" fill="#1f3047" stroke="#0a1220" stroke-width=".8"/></svg>'.encode()


def pin(place):
    return (place['lon'] + 180) / 3.6, (80 - max(min(place['lat'], 78), -56)) / 1.38


def networks(day):
    """{e1: network, ..., day: network}: what the films of this day show as pictures, for the page. Empty for days before version 1.2."""
    out = {e['id']: network.of_event(n, get(day, f'analysis/{e["id"]}.json')) for e in get(day, 'events.json')['events'] if (n := get(day, f'networks/{e["id"]}.json'))}
    if out:
        out['day'] = network.of_day(get(day, 'metrics.json')['network'])
    return out


def network_files(day):
    import io
    from PIL import Image
    v, out, base = config()['video'], {}, config()['publishing']['site_paths']
    for key, n in networks(day).items():
        for lang in ('en', 'zh'):
            im, b = network.picture((v['width'], v['height']), 'clusters' if key == 'day' else 'time', n, lang), io.BytesIO()
            im.crop((0, round(v['height'] * .145), v['width'], round(v['height'] * .145) + v['width'] * 2 // 5)).resize((1600, 640), Image.LANCZOS).save(b, 'WEBP', quality=82)
            out[f'{base[lang]}{day}/network-{key}.webp'] = b.getvalue()
    return out


def page(day, lang, films):
    e_, w, k = html.escape, W[lang], 0 if lang == 'en' else 1
    base = config()['publishing']['site_paths']
    here, other = base[lang] + day + '/', base['zh' if lang == 'en' else 'en'] + day + '/'
    up = '../' * here.count('/')
    events, post = get(day, 'events.json')['events'], get(day, 'film.json')['posts']['full'][lang]
    drawn = networks(day)
    shown = lambda key, title, says: f'<h3>{title}</h3><p><a href="network-{key}.webp"><img class="nw-pic" src="network-{key}.webp" alt="{e_(says)}" width="1600" height="640" loading="lazy"></a></p>'
    vid = lambda name: (films.get(name) or {}).get('post')
    frame = lambda name, tall='': f'<div class="nw-video{tall}"><iframe src="https://www.youtube-nocookie.com/embed/{e_(vid(name))}" title="{e_(films[name]["title"])}" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" referrerpolicy="strict-origin-when-cross-origin"></iframe></div>' if vid(name) else ''
    spots, pins = [], []
    for n, e in enumerate(events, 1):
        x, y = pin(e['place'])
        while any(abs(x - a) < 2.4 and abs(y - b) < 6 for a, b in spots):  # events in the same region stay apart
            x += 2.5
        spots.append((x, y))
        pins.append(f'<a href="#{e["id"]}" style="left:{min(x, 98):.1f}%;top:{y:.1f}%" title="{e_(e["title"][lang])}" aria-label="{n}. {e_(e["title"][lang])}">{n}</a>')
    parts = [f'''    <link rel="stylesheet" href="{up}{base["en"]}news.css?v={hashlib.sha256(CSS.encode()).hexdigest()[:8]}">
    <section class="page-head"><div class="container"><div class="eyebrow">// NEWS · {f'{date_of(day)} {label_of(day, lang)}'.strip()}</div><h1>{e_(post["title"])}</h1><p>{e_(post["text"])}</p></div></section>
    <section class="section" style="padding-top:12px"><div class="container"><div class="nw-two"><div><h2>{w["full"]}</h2>{frame("full-" + lang)}</div><div><h2>{w["short"]}</h2>{frame("short-" + lang, " tall")}</div>
    <div class="nw-stand"><h2>{w["stories"]}</h2><ol class="nw-list">{"".join(f'<li><a href="#{e["id"]}"><b>{n}</b><span>{e_(e["title"][lang])}</span></a></li>' for n, e in enumerate(events, 1))}</ol></div></div>
    <p style="margin-top:16px"><a href="{up}{other}index.html">{w["other"]}</a></p></div></section>
    <section class="section" style="padding-top:0"><div class="container"><div class="nw-map"><img src="{up}{base["en"]}world.svg" alt="" width="1080" height="414">{"".join(pins)}</div></div></section>''']
    def opinion(v):
        if not v:
            return ''
        rows = ''.join(f'<p><b>{w[k]}{"：" if lang == "zh" else ": "}</b>{e_(v[k][lang])}</p>' for k in ('counter', 'answer', 'outlook'))
        past = ''.join(f'<li><b>{e_(str(x["when"]))}</b> {e_(x[lang])} {w["alike"]}{"：" if lang == "zh" else ": "}{e_(x["alike"][lang])} {w["differs"]}{"：" if lang == "zh" else ": "}{e_(x["differs"][lang])}</li>' for x in v.get('precedents', []))
        steps = ''.join(f'<li>{e_(x[lang])}</li>' for x in v.get('reasoning', []))
        rows = (f'<b>{w["past"]}</b><ul>{past}</ul>' if past else '') + (f'<b>{w["steps"]}</b><ol>{steps}</ol>' if steps else '') + rows
        return f'<div class="nw-view"><h3>{w["view"]}</h3><p class="nw-claim">{e_(v["claim"][lang])}</p><b>{w["proof"]}</b><ul>{"".join(f"<li>{e_(x[lang])}</li>" for x in v["evidence"])}</ul>{rows}</div>'
    for n, e in enumerate(events, 1):
        a = get(day, f'analysis/{e["id"]}.json')
        mark = lambda f: '' if f['status'] == 'confirmed' else f' <span class="nw-tag">{w[f["status"]]}</span>'
        li = lambda rows, extra=lambda x: '': '<ul>' + ''.join(f'<li>{e_(x[lang])}{extra(x)}</li>' for x in rows) + '</ul>'
        parts.append(f'''    <article class="nw-event" id="{e["id"]}"><div class="container"><div class="eyebrow">{n} / {len(events)} · {FIELD[e["category"]][k]} · {e_(e["place"][lang])}</div><h2>{e_(e["title"][lang])}</h2>
    <p>{e_(e["summary"][lang])}</p><h3>{w["what"]}</h3>{li(a["facts"], mark)}{f"<h3>{w['disputes']}</h3>" + li(a["disputes"]) if a.get("disputes") else ""}
    <h3>{w["why"]}</h3>{li([*a["causes"]["direct"], *a["causes"]["deep"]])}<h3>{w["background"]}</h3><p>{e_(a["background"][lang])}</p><h3>{w["effects"]}</h3>{li(a["effects"])}{opinion(a.get("view"))}
    {shown(e["id"], w["path"], ", ".join(x["title"][lang] for x in get(day, f'networks/{e["id"]}.json')["events"])) if e["id"] in drawn else ""}<h3>{w["next"]}</h3>{"".join(f"""<div class="nw-f"><b>{LEAN[f.get("leaning")][k] if f.get("leaning") in LEAN else ""}</b><div><p>{e_(f[lang])} <span class="nw-tag">{FIELD[f["field"]][k]} · {w["until"]} {f["until"]}</span></p><small>{w["basis"]}: {e_(f["basis"][lang])}</small><small>{w["signals"]}: {e_(f["signals"][lang])}</small><small>{w["against"]}: {e_(f["against"][lang])}</small></div></div>""" for f in a["forecasts"])}
    <h3>{w["sources"]}</h3><p class="nw-src">{" · ".join(f'<a href="{e_(u)}" rel="nofollow noopener">{e_(re.sub(r"^https?://(www[.])?([^/]+).*", r"\\2", u))}</a>' for u in links(day, e["id"])[:14])}</p></div></article>''')
    parts.append(f'''    <section class="section"><div class="container">{shown("day", w["together"], w["links"]) if "day" in drawn else ""}
    <h2 style="margin-top:36px">{w["method"]}</h2><p>{w["how"]}</p><p>{about(day, lang)}</p><h3>{w["footage"]}</h3><p class="nw-src">{"<br>".join(e_(x) for x in credits(day, None, lang))}</p><p><a href="{up}{base[lang]}index.html">{w["days"]}</a></p></div></section>''')
    return here + 'index.html', frame_page(lang, here, other, post['title'], post['text'][:200], '\n'.join(parts))


def frame_page(lang, here, other, title, desc, body):
    """The page frame of the website, with this section in the menu."""
    raw = gitsync._page(lang, here, other, title, desc, body, 'news').decode()
    up = '../' * here.count('/')
    pre = 'zh/' if lang == 'zh' else ''
    link = ''.join(f'        <a href="{up}{pre}{h}index.html" data-section="{k}">{t}</a>\n' for k, h, t in (('courses', 'course/', 'Courses' if lang == 'en' else '课程'), ('news', 'news/', 'News' if lang == 'en' else '新闻')) if not re.search(f'<a [^>]*data-section="{k}"', raw))
    return re.sub(r'( *<a href="[^"]*" data-section="about">)', lambda m: link + m[1], raw, count=1).encode()


def published():
    return read_json(HOME / 'published.json', {}) or {}


def listed(days):
    """Every published day, newest first: those with a page here, and those that went to YouTube only."""
    out = []
    here = issues()  # never a trial run
    for d in sorted({*days, *here}, reverse=True):
        plan, ev, film = plan_of(d) or {}, (get(d, 'events.json') or {}).get('events') or [], get(d, 'film.json') or {}
        if d not in days and not ((plan.get('state') or {}).get('youtube') == 'ONLINE' and ev and film.get('posts')):
            continue
        x = days.get(d) or dict(title={l: film['posts']['full'][l]['title'] for l in ('en', 'zh')}, events={l: [e['title'][l] for e in ev] for l in ('en', 'zh')})
        ids = [e['id'] for e in ev] if len(ev) == len(x['events']['en']) else []
        out.append(dict(x, day=d, page=d in days, ids=ids, films={k: v['post'] for k, v in (plan.get('films') or {}).items() if v.get('post')}))
    return out


def weekday(day, lang):
    n = datetime.strptime(date_of(day), '%Y-%m-%d').weekday()
    return '周' + '一二三四五六日'[n] if lang == 'zh' else WEEK[n][:3]


def spoken_date(day, lang, year=True):
    t = datetime.strptime(date_of(day), '%Y-%m-%d')
    if lang == 'zh':
        return f'{t.year}年' * year + f'{t.month}月{t.day}日 星期{"一二三四五六日"[t.weekday()]}'
    return f'{WEEK[t.weekday()]} {t.day} {MONTHS[t.month - 1]}' + f' {t.year}' * year


# A browser may keep the page for some minutes, or for days in an open tab: it asks once whether there is a newer edition, and shows that.
NEWEST = """
    <script>
    addEventListener('pageshow', function () {
      var mine = document.getElementById('news-data').textContent;
      fetch(location.href.split('#')[0], { cache: 'no-cache' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (html) {
        var now = new DOMParser().parseFromString(html, 'text/html').getElementById('news-data');
        if (now && now.textContent !== mine && sessionStorage.getItem('news-seen') !== now.textContent) {
          sessionStorage.setItem('news-seen', now.textContent);
          location.reload();
        }
      }).catch(function () {});
    });
    </script>"""


def index(lang, days):
    """The News section: the newest day with its film and stories, then all earlier days by month."""
    e_, w, base = html.escape, W[lang], config()['publishing']['site_paths']
    rows, up = listed(days), '../' * base[lang].count('/')
    head = lambda x: re.split(r'\s*[|｜]\s*', x['title'][lang])[0]
    clauses = lambda t: ''.join(f'<span>{e_(c)}</span>' for c in re.findall(r'[^，]+，?', t)) if lang == 'zh' else e_(t)  # a line ends at a comma, not inside a word
    film = lambda x, kind: x['films'].get(f'{kind}-{lang}')
    watch = lambda x, kind: f'https://www.youtube.com/{"shorts/" if kind == "short" else "watch?v="}{film(x, kind)}'
    goal = lambda x: f'{x["day"]}/index.html' if x['page'] else watch(x, 'full') if film(x, 'full') else ''
    link = lambda url, inner, more='': f'<a href="{e_(url)}"{more}{"" if url.startswith("20") else ' target="_blank" rel="noopener"'}>{inner}</a>' if url else inner
    def stories(x):
        line = lambda n, t: link(f'{x["day"]}/index.html#{x["ids"][n]}' if x['page'] and x['ids'] else '', f'<b>{n + 1}</b><span>{e_(t)}</span>')
        return '<ol class="nw-stories">' + ''.join(f'<li>{line(n, t)}</li>' for n, t in enumerate(x['events'][lang])) + '</ol>'
    def newest(x):
        video = f'<div class="nw-video"><iframe src="https://www.youtube-nocookie.com/embed/{e_(film(x, "full"))}" title="{e_(head(x))}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" referrerpolicy="strict-origin-when-cross-origin"></iframe></div>' if film(x, 'full') else ''
        buttons = (link(goal(x), w['read'] + ' →', ' class="btn btn-primary btn-sm"') if x['page'] else '') + (link(watch(x, 'short'), w['short'], ' class="btn btn-ghost btn-sm"') if film(x, 'short') else '')
        return f'''    <section class="section section-top"><div class="container"><article class="nw-newest"><div>{video}<div class="actions">{buttons}</div></div>
    <div><div class="eyebrow"><time datetime="{date_of(x["day"])}">{spoken_date(x["day"], lang)}{" · " + m if (m := label_of(x["day"], lang)) else ""}</time></div><h2>{link(goal(x), clauses(head(x)))}</h2>{stories(x)}</div></article></div></section>'''
    def row(x):
        links = ''.join([link(goal(x), w['read']) if x['page'] else '', link(watch(x, 'full'), w['film']) if film(x, 'full') else '', link(watch(x, 'short'), w['brief']) if film(x, 'short') else ''])
        return f'<li class="nw-row"><time datetime="{date_of(x["day"])}"><b>{int(x["day"][8:10])}</b>{weekday(x["day"], lang)}{"<br>" + m if (m := label_of(x["day"], lang)) else ""}</time><div><h3>{link(goal(x), e_(head(x)))}</h3><p>{e_(("；" if lang == "zh" else "; ").join(x["events"][lang][1:5]))}</p><div class="nw-links">{links}</div></div></li>'
    months = []
    for x in rows[1:]:
        if not months or months[-1][0] != x['day'][:7]:
            months.append((x['day'][:7], []))
        months[-1][1].append(x)
    named = lambda m: f'{m[:4]}年{int(m[5:])}月' if lang == 'zh' else f'{MONTHS[int(m[5:]) - 1]} {m[:4]}'
    older = ''.join(f'<details class="nw-month"{" open" if n < 2 else ""}><summary>{named(m)}<span>{len(v)}</span></summary><ul>{"".join(map(row, v))}</ul></details>' for n, (m, v) in enumerate(months))
    data = [dict(date=date_of(x['day']), edition=label_of(x['day'], lang), title=head(x), events=x['events'][lang][:8], url=goal(x), video=film(x, 'full')) for x in rows[:3]]
    body = f'''    <link rel="stylesheet" href="{up}{base["en"]}news.css?v={hashlib.sha256(CSS.encode()).hexdigest()[:8]}">
    <section class="hero hero-sub"><div class="container"><div class="eyebrow">// NEWS</div><h1>{w["hero"]}</h1><p class="lead">{w["intro"]}</p></div></section>
{newest(rows[0]) if rows else ""}
    ''' + (f'<section class="section" style="padding-top:28px"><div class="container"><div class="section-head"><h2>{w["earlier"]}</h2></div>{older}</div></section>' if older else '') + '''
    <script type="application/json" id="news-data">''' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>' + NEWEST
    return base[lang] + 'index.html', frame_page(lang, base[lang], base['zh' if lang == 'en' else 'en'], w['news'], w['intro'], body)


def addresses(data, html=True):
    """The key check before an upload takes ordinary words (core.WORDY) for a key. Only there the k is written as its code, which a
    reader's browser or program shows as before. Anything else still stops."""
    code = lambda m: m[0][:-2] + (f'&#{ord(m[0][-2])};-' if html else f'\\u{ord(m[0][-2]):04x}-')
    return WORDY.sub(code, data.decode()).encode()


def pages(day, films):
    ev, film = get(day, 'events.json')['events'], get(day, 'film.json')
    entry = {l: film['posts']['full'][l]['title'] for l in ('en', 'zh')}
    days = {**published(), day: dict(title=entry, events={l: [e['title'][l] for e in ev] for l in ('en', 'zh')})}
    base = config()['publishing']['site_paths']['en']
    files = dict([page(day, 'en', films), page(day, 'zh', films), index('en', days), index('zh', days)])
    files = {k: addresses(v if isinstance(v, bytes) else v.encode()) for k, v in files.items()}
    files.update({base + 'news.css': CSS.encode(), base + 'world.svg': world_svg(), **network_files(day)})
    return files, days


def to_site(day, plan):
    pub = registry()['publishing']
    files, days = pages(day, plan['films'])
    gitsync.check(files)
    with file_lock(publisher.GIT_LOCK, timeout=600):
        r = gitsync.push(pub['site_repo'], pub['site_branch'], files, config()['publishing']['site_paths']['en'], f'News {day}', own=lambda p: p in files)  # pages of other days are never touched
    need(not r['skipped'], '网站上的这些文件被别人改过，没有覆盖：' + '、'.join(r['skipped'])[:300])
    write_json(HOME / 'published.json', days)
    return dict(commit=r['commit'], url=page_url(day, 'en'), url_zh=page_url(day, 'zh'), time=now())


# ---------------------------------------------------------------- programs to the course repository

CODE = ('README.md', '设计方案.md', 'config/*.json', 'engine/*.py', 'voices/clone/fetch.py', *('app/' + x for x in ('*.js', '*.css', '*.html', '*.cs', '*.ps1')))


def day_files(day):
    """What a published day was made from, as data: events, counted numbers, analysis with sources, script, credits. No videos,
    pictures, recordings, downloads, prompts or logs. All of it is already public on the website and in the videos."""
    ev, out, plan = get(day, 'events.json')['events'], {}, plan_of(day)
    show = lambda x: addresses(json.dumps(x, ensure_ascii=False, indent=1).encode(), html=False)
    m = get(day, 'metrics.json')
    out['events.json'] = show(ev)
    out['metrics.json'] = show(dict(end=m.get('end'), network=m['network'], events=[{k: v for k, v in x.items() if k != 'posts'} for x in m['events']]))
    out['script.json'] = show(get(day, 'film.json'))
    for e in ev:
        out[f'analysis/{e["id"]}.json'] = show(get(day, f'analysis/{e["id"]}.json'))
        if n := get(day, f'networks/{e["id"]}.json'):
            out[f'networks/{e["id"]}.json'] = show(n)
    lines = [f'# AI News · {date_of(day)} {label_of(day, "zh")}'.strip(), '', *(f'{n}. {e["title"]["zh"]} / {e["title"]["en"]}' for n, e in enumerate(ev, 1)), '', '## 视频 / Videos', '', *(f'- [{f["title"]}]({f["url"]})' for f in plan['films'].values() if f.get('url')), '', '## 画面 / Footage', '', *('- ' + x for x in credits(day, None, 'zh')), '', about(day, 'zh'), '', about(day, 'en'), '']
    out['README.md'] = '\n'.join(lines).encode()
    return {f'{config()["publishing"]["repo_folder"]}days/{day}/{k}': v for k, v in out.items()}


def public_days():
    """The days that are out. One whose data holds an address is left out as a whole."""
    out = {}
    for d in sorted(x.name for x in DAYS.iterdir() if DAY.fullmatch(x.name)) if DAYS.is_dir() else []:
        try:
            if load(d)['status'] == 'PUBLISHED' and plan_of(d)['state'].get('website') == 'ONLINE':  # only what the website shows anyway
                files = day_files(d)
                if not any(gitsync.EMAIL.search(x.decode('utf-8', 'ignore')) for x in files.values()):
                    out.update(files)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def code_files():
    """Only programs, settings and documents. Never videos, options, models or recordings."""
    home, out = HERE.parent, {}
    for g in CODE:
        for p in sorted(home.glob(g)):
            if p.is_file() and not p.is_symlink():
                out[config()['publishing']['repo_folder'] + p.relative_to(home).as_posix()] = p.read_bytes()
    return out


def sync_repo():
    cfg, old = config()['publishing'], read_json(HOME / 'sync.json', {}) or {}
    try:
        files = code_files()
        gitsync.check(files)
        need(not any(gitsync.EMAIL.search(d.decode('utf-8', 'ignore')) for d in files.values()), '程序里有邮箱地址，已停止同步')
        data = public_days()
        gitsync.check(data)
        files.update(data)
        with file_lock(publisher.GIT_LOCK, timeout=600):
            r = gitsync.push(cfg['repo'], None, files, cfg['repo_folder'], 'Daily update (AI News)', own=lambda p: p.startswith(cfg['repo_folder']))
        out = dict(last_ok=now(), tried=now(), error=None, files=r['files'], changed=r['changed'], skipped=r['skipped'], commit=r['commit'] or old.get('commit'), url=f'https://github.com/{cfg["repo"]}/tree/main/{cfg["repo_folder"].rstrip("/")}')
    except Exception as e:
        out = dict(old, tried=now(), error=(str(e) or type(e).__name__)[:400])
    write_json(HOME / 'sync.json', out)
    return out


# ---------------------------------------------------------------- the approved day

def clear(day):
    """When every channel is online, what was downloaded or made on the way goes at once, and the four films some hours later: by then
    they can be watched online. The analysis, the scripts, the sources and the records stay, and so do the clips that Phil brought in."""
    d, plan = folder(day), plan_of(day)
    if load(day)['status'] != 'PUBLISHED' or not plan or any(x != 'ONLINE' for x in plan['state'].values()):
        return False
    old = datetime.now().astimezone() - datetime.fromisoformat(max(plan.get('at') or '', plan['approved'])) > timedelta(hours=config()['limits']['film_hours'])
    size = sweep(day, *(('video',) if old else ()), 'items.json', 'vectors.npy', 'official.json', 'official.npy', 'social', 'social.json', 'search.json')
    if size:
        with edit(day) as r:
            say(r, f'已全部发布，自动删除了{"成片、" if old else ""}下载的素材和临时文件，腾出 {size / 1e6:.0f} MB')
    return True


def sweep(day, *more):
    """Deletes what was downloaded or made on the way (pictures, clips, voice pieces), and says how much it was. Anything else, such as
    the films, only when named; what Phil brought in (import/) never."""
    d, size = folder(day), 0
    for name in ('raw', 'work', 'voice', 'strips', 'review', *more):
        p = d / name
        if p.is_symlink() or not p.exists():
            continue
        size += p.stat().st_size if p.is_file() else sum(x.stat().st_size for x in p.rglob('*') if x.is_file())
        p.unlink() if p.is_file() else shutil.rmtree(p, ignore_errors=True)
    return size


def finish(day, wait=120, turns=15):
    """Publishes, then waits up to half an hour for the platforms to confirm the short videos, and clears the day."""
    while (plan := plan_of(day)) and plan.get('at') and datetime.fromisoformat(plan['at']) > datetime.now().astimezone():
        if load(day)['status'] != 'APPROVED':
            return load(day)['status']  # taken back
        PAUSE(20)
    if load(day)['status'] not in ('APPROVED', 'PUBLISHED'):
        return load(day)['status']
    status = run(day)
    for n in range(3):  # the website and the programs on GitHub belong to every publication: a broken connection is not the end of it
        state = (plan_of(day) or {}).get('state') or {}
        if {c for c, x in state.items() if x == 'FAILED'} == {'website'}:
            PAUSE(wait)
            status = run(day)
        elif status == 'PUBLISHED' and options()['repo_sync'] and ROOT == HERE.parents[1] and (read_json(HOME / 'sync.json', {}) or {}).get('error'):
            PAUSE(wait)
            sync_repo()
        else:
            break
    if status == 'PUBLISHED' and options()['repo_sync'] and ROOT == HERE.parents[1]:
        s = read_json(HOME / 'sync.json', {}) or {}
        with edit(day) as r:
            say(r, '程序和当天的数据没有同步到 GitHub，明天再试：' + s['error'] if s.get('error') else '程序和当天的数据已同步到 GitHub')
    for n in range(turns):
        if status != 'PUBLISHED' or clear(day):
            break
        PAUSE(wait)
        try:
            look(day)
        except Exception:
            pass  # asked again; the next day's run asks too
    return status


def run(day):
    lock = file_lock(folder(day) / 'publish.lock', timeout=0.5)
    try:
        lock.__enter__()
    except TimeoutError:
        return load(day)['status']
    try:
        plan = plan_of(day)
        need(plan and load(day)['status'] in ('APPROVED', 'PUBLISHED'), '这一天还没有批准')
        if load(day)['status'] == 'PUBLISHED' and not {'PENDING', 'FAILED'} & set(plan['state'].values()):
            return 'PUBLISHED'  # another process has done it
        save = lambda: put(day, 'publish.json', plan)

        def note(text):
            plan['doing'] = text
            save()

        def part(ch, work):
            if plan['state'].get(ch) not in ('PENDING', 'FAILED'):
                return
            note(f'发布到 {NAMES[ch]}')
            try:
                found = work()
                plan['state'][ch] = 'ONLINE'
                plan['errors'].pop(ch, None)
                if found:
                    plan[ch] = found
            except Exception as e:
                plan['state'][ch] = 'FAILED'
                plan['errors'][ch] = (str(e) if isinstance(e, (ValueError, TimeoutError)) and str(e) else f'{type(e).__name__}: {e}')[:400]
            save()
        part('youtube', lambda: to_youtube(day, plan, save, note))
        chs = [c for c in SOCIAL if plan['state'].get(c) in ('PENDING', 'FAILED')]
        if chs:
            note('提交短视频到 Socialync')
            try:
                to_social(plan, chs, save)
            except Exception as e:
                plan['errors'].update({c: (str(e) or type(e).__name__)[:300] for c in chs})
            for c in chs:
                if plan['state'][c] == 'PENDING':
                    plan['state'][c] = 'FAILED'

        def site():
            need(plan['state'].get('youtube') == 'ONLINE', '等 YouTube 上传成功后再更新网站')
            return to_site(day, plan)
        part('website', site)
        plan.pop('doing', None)
        save()
        bad = {c: plan['errors'].get(c, '') for c, x in plan['state'].items() if x == 'FAILED'}
        with edit(day) as r:
            r.update(status='APPROVED' if bad else 'PUBLISHED', error='；'.join(f'{NAMES[c]}：{t}' for c, t in bad.items())[:900] or None)
            say(r, '没有全部发出：' + r['error'] if bad else '已发布：' + '、'.join(NAMES[c] for c in plan['state']))
        if options()['repo_sync'] and ROOT == HERE.parents[1]:
            sync_repo()
        return load(day)['status']
    finally:
        lock.__exit__(None, None, None)
