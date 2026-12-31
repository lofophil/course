"""Step 7: real pictures for the videos. Searches Wikimedia Commons for videos and photos that may be used in a film that is not
itself under an open licence (public domain, CC0, CC BY and equal government licences; never share-alike, non-commercial or no
derivatives), takes the satellite image of the day from NASA, and adds what Phil brought in himself with its source."""
import io, subprocess, itertools, unicodedata
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from PIL import Image
from core import *
from collect import plain, moment
import requests, threading, time as time_

API = 'https://commons.wikimedia.org/w/api.php'
AGENT = {'User-Agent': 'AI-News/1.0 (' + (options().get('contact') or 'daily news video tool') + ')'}  # contact: a page or address that Phil allowed; never sent without that
GOOD = re.compile(r'^(public domain|pd\b|cc0|cc[ -]by[ -]\d|cc[ -]by$|ogl|kogl type 1|attribution$|no restrictions|godl|copyrighted free use)', re.I)
os.environ.setdefault('SSL_CERT_FILE', str(MEDIA_ENV / 'Library/ssl/cacert.pem'))  # ffmpeg checks the servers it reads from with these certificates
SITE = requests.Session()
SITE.headers.update(AGENT)
BAD = re.compile(r'\b(sa|nc|nd)\b', re.I)
FRESH = 21  # days
VIDEOS, IMAGES = 8, 7


TURN, last = threading.Lock(), [0.0]


def ask(tries=3, **q):
    """One question at a time, as the servers of Wikimedia ask of programs."""
    for n in range(tries):
        with TURN:
            time_.sleep(max(0, last[0] + 3 - time_.time()))
            try:
                r = SITE.get(API, params=dict(q, format='json', formatversion=2, maxlag=5), timeout=40)
            except requests.RequestException:
                r = None
            last[0] = time_.time() + 3  # their rule: five seconds after a slow question
            if r is not None and r.status_code == 200 and 'error' not in r.json():
                return r.json()
            wait = r is not None and r.headers.get('Retry-After') or ''
            time_.sleep(min(int(wait) if wait.isdigit() else 6 * (n + 1), 60))  # inside the lock: everybody waits
    raise ValueError('维基共享资源暂时没有回答')


def usable(license_):
    return bool(GOOD.search(license_ or '')) and not BAD.search((license_ or '').replace('-', ' '))


PROVEN = re.compile(r'PD[ -](US|NASA|self|old|author|user|scan|UK|Australia)|CC[ -]?(Zero|0)|Executive Office of the President|United States (Air Force|Navy|Army|Marine|Coast Guard|Department)|Defense Visual|Voice of America|NASA', re.I)
CAMERA = re.compile(r'CCTV|security camera|surveillance|dash ?cam|c.maras? de seguridad|webcam', re.I)


def proven(a, categories):
    """'Public domain' on a video of these years needs a reason: work of the US government, given away by its author, or a camera
    that films by itself. Broadcasts of state television and clips from social media that only claim it are left out."""
    if 'public domain' not in a['license'].lower() or (a['taken'] or a['uploaded']) < '1990':
        return True
    return bool(PROVEN.search(categories) or 'PD automated' in categories and CAMERA.search(' '.join((categories, a['about'], a['name']))))


def closest(words, text):
    text = text.lower()
    return max(words, key=lambda w: sum(x in text for x in w.lower().split()) / len(w.split()))


def fit(words, a):
    """(the search word that a find belongs to, how well it fits: 3 named in the title, 2 its words in the title, 1 named in the description, 0 only scattered words)"""
    flat = lambda t: ' ' + ' '.join(re.findall(r'\w+', ''.join(c for c in unicodedata.normalize('NFKD', t.lower()) if not unicodedata.combining(c)))) + ' '
    title, about = flat(a['name'].replace('_', ' ')), flat(a['about'])
    grade = lambda w: 3 if flat(w) in title else 2 if all(f' {x} ' in title for x in flat(w).split()) else 1 if flat(w) in about else 0
    w = max(words, key=grade)
    return w, grade(w)


def search(words, kind, count=50, newest=False):
    """All search words of an event in one question, because the servers allow few of them a minute."""
    words = [w for w in (re.sub(r'[^\w\s.-]', ' ', w).strip() for w in words) if w]
    query = ' OR '.join('(' + ' '.join(w.split()) + ')' for w in words)
    prop = dict(prop='videoinfo', viprop='url|size|mime|timestamp|extmetadata|derivatives', viurlwidth=500) if kind == 'video' else dict(prop='imageinfo', iiprop='url|size|mime|timestamp|extmetadata', iiurlwidth=500)
    d = ask(action='query', generator='search', gsrnamespace=6, gsrlimit=count, **(dict(gsrsort='create_timestamp_desc') if newest else {}), gsrsearch=f'filetype:{"video" if kind == "video" else "bitmap"} {query}', **prop)
    out = []
    for p in sorted((d.get('query') or {}).get('pages') or [], key=lambda p: p.get('index', 99)):
        i = (p.get('videoinfo') or p.get('imageinfo') or [None])[0]
        if not i:
            continue
        m = {k: plain(str(v.get('value')), 3000 if k == 'Categories' else 500) for k, v in (i.get('extmetadata') or {}).items()}
        lic, seconds = m.get('LicenseShortName', ''), float(i.get('duration') or 0)
        if not usable(lic) or kind == 'video' and not (6 <= seconds <= 600 and i.get('width', 0) >= 480) or kind == 'image' and (i.get('width', 0) < 1000 or i.get('height', 0) < 600 or i.get('mime') not in ('image/jpeg', 'image/png', 'image/webp')):
            continue
        taken = moment((re.search(r'\d{4}-\d{2}-\d{2}', m.get('DateTimeOriginal', '')) or [''])[0])  # never the day of the upload: an old picture must not pass for today's
        src = i['url']
        if kind == 'video':
            mp4 = [x for x in i.get('derivatives') or [] if 480 <= (x.get('height') or 0) <= 720 and re.search(r'\.(webm|mp4|ogv|mov)(\?|$)', x.get('src') or '')]  # not the lists of pieces for players
            src = max(mp4, key=lambda x: (x['height'], 'webm' in x.get('type', ''))).get('src') if mp4 else src
        elif i.get('width', 0) > 1920 and re.search(r'/\d+px-', i.get('thumburl') or ''):
            src = re.sub(r'/\d+px-', '/1920px-', i['thumburl'])  # a standard size, as the servers ask
        author = m.get('Artist') or m.get('Credit') or 'Wikimedia Commons'
        if re.match(r'unknown', author, re.I):
            author = 'Unknown author'
        a = dict(kind=kind, name=re.sub(r'^File:|\.\w{3,4}$', '', p['title']), about=m.get('ImageDescription', '')[:300], src=src if src.startswith('http') else 'https:' + src, page=i.get('descriptionurl'), thumb=i.get('thumburl'), width=i.get('width'), height=i.get('height'), seconds=seconds,
                        author=author[:80], license=lic, taken=taken.strftime('%Y-%m-%d') if taken else None, uploaded=str(i.get('timestamp'))[:10], query=closest(words, p['title'] + ' ' + m.get('ImageDescription', '')))
        if kind == 'image' or proven(a, m.get('Categories', '')):
            out.append(a)
    return out


def strip(asset, target):
    """Four moments of a video side by side, with their times, so that the editor can choose where to begin."""
    from PIL import ImageDraw, ImageFont
    frames = []
    for n in range(4):
        t = asset['seconds'] * (n + 0.4) / 4
        r = subprocess.run([str(FFMPEG), '-v', 'error', *(['-user_agent', AGENT['User-Agent']] if asset['src'].startswith('http') else []), '-ss', f'{t:.1f}', '-i', asset['src'], '-frames:v', '1', '-vf', 'scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:-1:-1', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'], capture_output=True, timeout=60, creationflags=NO_WINDOW)
        if r.returncode or not r.stdout:
            continue
        im = Image.open(io.BytesIO(r.stdout)).convert('RGB')
        ImageDraw.Draw(im).text((8, 6), f'{t:.0f}s', fill='white', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26), stroke_width=3, stroke_fill='black')
        frames.append(im)
    if len(frames) < 2:
        return False
    sheet = Image.new('RGB', (960, 540))
    for n, im in enumerate(frames):
        sheet.paste(im, (480 * (n % 2), 270 * (n // 2)))
    sheet.save(target, quality=82)
    return True


def satellite(day, e):
    """Yesterday's true-colour image of the place, from NASA's daily archive (free to use with credit)."""
    lat, lon, d = e['place']['lat'], e['place']['lon'], (datetime.fromisoformat(day) - timedelta(days=1)).strftime('%Y-%m-%d')
    h, w = 4.5, 8
    r = requests.get('https://wvs.earthdata.nasa.gov/api/v1/snapshot', params=dict(REQUEST='GetSnapshot', TIME=d, BBOX=f'{max(lat - h, -89)},{lon - w},{min(lat + h, 89)},{lon + w}', CRS='EPSG:4326', LAYERS='VIIRS_NOAA20_CorrectedReflectance_TrueColor,Coastlines_15m', FORMAT='image/jpeg', WIDTH=1920, HEIGHT=1080), headers=AGENT, timeout=90)
    r.raise_for_status()
    im = Image.open(io.BytesIO(r.content)).convert('RGB')
    dark = sum(im.convert('L').resize((96, 54)).histogram()[:8]) / (96 * 54)
    if dark > 0.35:
        return None
    path = f'raw/satellite-{e["id"]}.jpg'
    im.save(folder(day) / path, quality=92)
    return dict(kind='image', name=f'VIIRS satellite image, {e["place"]["en"]}', about=f'True-colour satellite image of {d}', src=str(folder(day) / path), page='https://worldview.earthdata.nasa.gov/', width=1920, height=1080, seconds=0, author='NASA Worldview / VIIRS NOAA-20', license='Public domain', taken=d, query='satellite', event=e['id'])


def imported(day):
    out = []
    for x in get(day, 'import/import.json', []) or []:
        p = folder(day) / 'import' / Path(x['file']).name
        if not p.is_file():
            continue
        video, seconds, size = p.suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv'), 0, (0, 0)
        if video:
            info = probe(p)
            seconds, size = float(info['format']['duration']), next(((s['width'], s['height']) for s in info['streams'] if s['codec_type'] == 'video'), (0, 0))
        else:
            size = Image.open(p).size
        out.append(dict(kind='video' if video else 'image', name=p.stem, about=x.get('about', ''), src=str(p), page=x.get('page') or '', width=size[0], height=size[1], seconds=seconds, author=x['credit'][:80], license=x.get('license') or 'Imported by the channel', taken=x.get('taken'), query='Phil', event=x.get('event') or None, mine=True))
    return out


def probe(p):
    r = subprocess.run([str(FFPROBE), '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(p)], capture_output=True, timeout=120, creationflags=NO_WINDOW)
    if r.returncode:
        raise ValueError(f'无法读取 {Path(p).name}')
    return json.loads(r.stdout)


def gather(day, note=lambda t: None):
    root, events, notes = folder(day), get(day, 'events.json')['events'], []
    for d in ('raw', 'thumbs'):
        (root / d).mkdir(exist_ok=True)
    limit = (datetime.fromisoformat(day) - timedelta(days=FRESH)).strftime('%Y-%m-%d')

    # The search service is often too busy for a while. What was found is kept, and what was refused is asked again later.
    known, key = get(day, 'search.json', {}), lambda e, kind: kind + '|' + '|'.join(e['footage'][:10])
    todo = [(e, kind) for e in events for kind in ('video', 'image') if key(e, kind) not in known]
    for turn in range(3):
        for e, kind in list(todo):
            note(f'找素材，还有 {len(todo)} 次检索')
            try:
                found = search(e['footage'][:10], kind)
                known[key(e, kind)] = (search(e['footage'][:10], kind, newest=True) if kind == 'video' else []) + found  # the latest uploads are often the scenes of these weeks
            except ValueError:
                continue
            todo.remove((e, kind))
            put(day, 'search.json', known)
    if len(todo) > len(events) // 2:
        raise ValueError(f'维基共享资源现在太忙，还有 {len(todo)} 次检索没有回答。请过一会儿点「继续」，已找到的素材会保留')

    def one(e):
        found, seen = dict(video=[], image=[]), set()
        for kind in ('video', 'image'):
            for a in known.get(key(e, kind)) or []:
                if a['page'] not in seen:
                    seen.add(a['page'])
                    found[kind].append(dict(a, event=e['id'], fresh=bool(a['taken'] and a['taken'] >= limit)))
        def best(rows, n):
            """In turn from every search word, so that one word does not fill the list: recent, then to the point, then new."""
            groups = {}
            for a in rows:
                a['query'], a['fit'] = fit(e['footage'][:10], a)
                if a['fit']:
                    groups.setdefault(a['query'], []).append(a)
            year = lambda a: int((a['taken'] or '1990')[:4])
            for g in groups.values():
                g.sort(key=lambda a: (not a['fresh'], year(a) < 2000, -a['fit'], -year(a)))
            order = [a for turn in itertools.zip_longest(*(groups[w] for w in e['footage'][:10] if w in groups)) for a in turn if a]
            return sorted(order, key=lambda a: (not a['fresh'], year(a) < 2000 and bool(a['taken'])))[:n]
        out = best(found['video'], VIDEOS) + best(found['image'], IMAGES)
        if e['category'] == 'nature':
            try:
                if sat := satellite(day, e):
                    out.insert(0, dict(sat, fresh=True))
            except Exception as x:
                notes.append(f'卫星图 {e["id"]}：{type(x).__name__}')
        return out
    assets = [dict(a, fresh=bool(a.get('taken') and a['taken'] >= limit)) for a in imported(day)]
    with ThreadPoolExecutor(3) as pool:
        for n, rows in enumerate(pool.map(one, events), 1):
            assets += rows
            note(f'找素材 {n}/{len(events)}')
    for n, a in enumerate(assets, 1):
        a['id'] = f'a{n:02d}'

    def picture(a):
        target = root / f'thumbs/{a["id"]}.jpg'
        try:
            if a['kind'] == 'video' and not a['src'].startswith('http'):
                return a, strip(a, target)
            if a['src'].startswith('http'):
                for n in range(3):
                    r = SITE.get(a['thumb'], timeout=40)
                    if r.status_code != 429:
                        break
                    time_.sleep(5 * (n + 1))
                r.raise_for_status()
                im = Image.open(io.BytesIO(r.content))
            else:
                im = Image.open(a['src'])
            im = im.convert('RGB')
            im.thumbnail((640, 640))
            im.save(target, quality=82)
            if a['kind'] == 'video':
                a['seen'] = round(a['seconds'] / 2, 1)  # Commons shows the middle of a video
            return a, True
        except Exception:
            return a, False
    note(f'查看 {len(assets)} 个素材')
    with ThreadPoolExecutor(2) as pool:
        assets = [a for a, ok in pool.map(picture, assets) if ok]
    put(day, 'assets.json', assets)
    v = sum(a['kind'] == 'video' for a in assets)
    bare = [e['title']['zh'] for e in events if not any(a.get('event') == e['id'] for a in assets)]
    return f'{v} 段视频，{len(assets) - v} 张照片和卫星图，其中近期的 {sum(a["fresh"] for a in assets)} 个' + (f'；没有找到素材、只用地图和图表：{"、".join(bare)}' if bare else '')
