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


def maker(text):
    """The name to show for who made a picture, without the phrases and links that Commons pages wrap it in."""
    text = re.sub(r'\[?\bnull\b\s*(courtesy)?\]?', '', text, flags=re.I)
    if re.search(r'website of the President of the Russian Federation', text):
        return 'kremlin.ru'
    text = re.sub(r'https?://(?:www\.)?([^/\s]+)\S*', r'\1', text)
    text = re.sub(r'\s+([.,;])', r'\1', text).strip(' .,;[]')
    if re.search(r'\bunknown\b', text, re.I):
        return 'Unknown author'
    return text or 'Wikimedia Commons'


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
        author = maker(m.get('Artist') or m.get('Credit') or '')
        a = dict(kind=kind, name=re.sub(r'^File:|\.\w{3,4}$', '', p['title']), about=m.get('ImageDescription', '')[:300], src=src if src.startswith('http') else 'https:' + src, page=i.get('descriptionurl'), thumb=i.get('thumburl'), width=i.get('width'), height=i.get('height'), seconds=seconds,
                        author=author[:80], license=lic, taken=taken.strftime('%Y-%m-%d') if taken else None, uploaded=str(i.get('timestamp'))[:10], query=closest(words, p['title'] + ' ' + m.get('ImageDescription', '')))
        if kind == 'image' or proven(a, m.get('Categories', '')):
            out.append(a)
    return out


def strip(src, seconds, target):
    """A whole video at a glance: 12 or 24 moments with their times, so that the picture editor sees what comes when."""
    from PIL import ImageDraw, ImageFont
    n = 24 if seconds > 40 else 12
    r = subprocess.run([str(FFMPEG), '-v', 'error', '-threads', '4', '-i', str(src), '-vf', f'fps={n}/{seconds:.2f}:round=down,scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:-1:-1', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, timeout=300, creationflags=NO_WINDOW)
    size = 320 * 180 * 3
    pictures = [Image.frombytes('RGB', (320, 180), r.stdout[k * size:(k + 1) * size]) for k in range(len(r.stdout) // size)]
    if len(pictures) < 2:
        return False
    sheet, letters = Image.new('RGB', (1920, 180 * -(-len(pictures) // 6))), ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 24)
    for k, im in enumerate(pictures):
        ImageDraw.Draw(im).text((6, 4), f'{(k + 0.5) * seconds / n:.1f}s', fill='white', font=letters, stroke_width=3, stroke_fill='black')
        sheet.paste(im, (320 * (k % 6), 180 * (k // 6)))
    sheet.save(target, quality=80)
    return True


def satellite(day, e):
    """Yesterday's true-colour image of the place, from NASA's daily archive (free to use with credit)."""
    lat, lon, d = e['place']['lat'], e['place']['lon'], (datetime.fromisoformat(date_of(day)) - timedelta(days=1)).strftime('%Y-%m-%d')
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


def best(e, rows, most):
    """In turn from every search word, so that one word does not fill the list: recent, then to the point, then new."""
    groups, year = {}, lambda a: int((a['taken'] or '1990')[:4])
    for a in rows:
        a['query'], a['fit'] = fit(e['footage'][:10], a)
        if a['fit']:
            groups.setdefault(a['query'], []).append(a)
    for g in groups.values():
        g.sort(key=lambda a: (not a['fresh'], year(a) < 2000, -a['fit'], -year(a)))
    order = [a for turn in itertools.zip_longest(*(groups[w] for w in e['footage'][:10] if w in groups)) for a in turn if a]
    return sorted(order, key=lambda a: (not a['fresh'], year(a) < 2000 and bool(a['taken'])))[:most]


def picture(root, a):
    """The small picture of an asset for the lists; False when it cannot be had."""
    target = root / f'thumbs/{a["id"]}.jpg'
    try:
        if a['src'].startswith('http'):
            for n in range(3):
                r = SITE.get(a['thumb'], timeout=40)
                if r.status_code != 429:
                    break
                time_.sleep(5 * (n + 1))
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content))
        elif a['kind'] == 'video':
            subprocess.run([str(FFMPEG), '-y', '-v', 'error', '-ss', f'{a["seconds"] / 2:.1f}', '-i', a['src'], '-frames:v', '1', '-vf', 'scale=640:-2', str(target)], check=True, capture_output=True, timeout=60, creationflags=NO_WINDOW)
            return True
        else:
            im = Image.open(a['src'])
        im = im.convert('RGB')
        im.thumbnail((640, 640))
        im.save(target, quality=82)
        if a['kind'] == 'video':
            a['seen'] = round(a['seconds'] / 2, 1)  # Commons shows the middle of a video
        return True
    except Exception:
        return False


LOOKED = 4  # videos of an event that are fetched and looked at from beginning to end


def hunt(day, events, ready, note=lambda t: None, stop=lambda: False, minutes=15):
    """Real pictures for these events, one after the other as the servers ask. ready(event, text) is called as soon as an event has its own.
    The search service is often too busy for a while; after `minutes` the films are made with what is there."""
    import film
    root, begin = folder(day), time_.time()
    late = lambda: time_.time() - begin > minutes * 60
    for d in ('raw', 'thumbs', 'strips', 'assets'):
        (root / d).mkdir(exist_ok=True)
    limit = (datetime.fromisoformat(date_of(day)) - timedelta(days=FRESH)).strftime('%Y-%m-%d')
    known, asks = get(day, 'search.json', {}), (('video', True), ('video', False), ('image', False))
    key = lambda e, kind, new: f'{kind}{"+" if new else ""}|' + '|'.join(e['footage'][:10])
    mine = [dict(a, fresh=bool(a.get('taken') and a['taken'] >= limit)) for a in imported(day)]
    queue, turns = list(events), {}
    while queue:  # an event whose searches were refused goes to the end of the line and is asked again
        e = queue.pop(0)
        note(f'找「{e["title"]["zh"]}」的素材')
        for a in asks:
            if key(e, *a) not in known and not late() and not stop():
                try:
                    known[key(e, *a)] = search(e['footage'][:10], a[0], newest=a[1])
                    put(day, 'search.json', known)
                except ValueError:
                    pass
        if stop():
            return
        turns[e['id']] = turns.get(e['id'], 0) + 1
        if any(key(e, *a) not in known for a in asks) and turns[e['id']] < 4 and not late():
            queue.append(e)
            continue
        rows, seen = dict(video=[], image=[]), set()
        for kind, new in asks:
            for a in known.get(key(e, kind, new)) or []:
                if a['page'] not in seen:
                    seen.add(a['page'])
                    rows[kind].append(dict(a, event=e['id'], fresh=bool(a['taken'] and a['taken'] >= limit)))
        out = [dict(a) for a in mine if a.get('event') in (None, e['id'])] + best(e, rows['video'], VIDEOS) + best(e, rows['image'], IMAGES)
        if e['category'] == 'nature':
            try:
                if sat := satellite(day, e):
                    out.insert(0, dict(sat, fresh=True))
            except Exception:
                pass  # clouds, or the archive does not answer
        for n, a in enumerate(out, 1):
            a.update(id=f'{e["id"]}a{n:02d}', event=e['id'])
        note(f'下载「{e["title"]["zh"]}」的素材')
        with ThreadPoolExecutor(2) as pool:
            out = [a for a, ok in zip(out, pool.map(lambda a: picture(root, a), out)) if ok]
        for n, a in enumerate([a for a in out if a['kind'] == 'video']):
            if (n < LOOKED or a.get('mine')) and not (late() and a['src'].startswith('http')) and not stop():
                try:
                    a['strip'] = strip(film.whole(day, a), a['seconds'], root / f'strips/{a["id"]}.jpg')
                except (ValueError, OSError, subprocess.SubprocessError):
                    a['strip'] = False
        put(day, f'assets/{e["id"]}.json', out)
        with file_lock(root / 'assets.lock'):
            put(day, 'assets.json', [a for a in get(day, 'assets.json', []) or [] if a.get('event') != e['id'] and a.get('event')] + out)
        v = sum(a['kind'] == 'video' for a in out)
        ready(e, f'{v} 段视频，{len(out) - v} 张图片，近期的 {sum(a["fresh"] for a in out)} 个' if out else '没有找到素材，用地图和图表')
