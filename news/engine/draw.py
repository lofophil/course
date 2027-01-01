"""Everything the program draws itself: maps that move from the world to the place, cards, and the texts over
the pictures. The networks are in network.py. Boundaries: Natural Earth (public domain), drawn as they are in that data set."""
import math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from core import *

BG, SEA, LAND, EDGE, HOT, BLUE, INK, DIM, AMBER, GREEN = '#0b1626', '#0e2036', '#23405f', '#0b1626', '#ff5a4f', '#38b6ff', '#ffffff', '#9fb3c8', '#ffb84d', '#4cd29a'
W = dict(file=('File footage', '资料画面'), photo=('File photo', '资料照片'), taken=('Filmed', '拍摄于'), sent=('uploaded {}', '{} 上传'), unknown=('date unknown', '拍摄时间不详'))
t = lambda k, lang: W[k][lang == 'zh']


@functools.lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/' + ('msyhbd.ttc' if bold else 'msyh.ttc'), size)


def plain(text):
    """The font draws curly quotes as wide as a Chinese character: in other texts they become straight."""
    return text if re.search(r'[\u2e80-\u9fff]', text) else text.translate({0x201c: '"', 0x201d: '"', 0x2018: "'", 0x2019: "'"})


NAMES = ('特朗普', '哈马斯', '泽连斯基', '霍尔木兹', '霍尔木兹海峡', '内塔尼亚胡', '快速支援部队', '加沙', '红海', '胡塞', '真主党', '换俘', '军售', '无人机', '精炼铜', '人工智能')


@functools.lru_cache(None)
def lexicon():
    """{word: weight} from the word list of jieba, which the film environment brings along. Without it a line may break anywhere, as before."""
    p = MEDIA_ENV / 'Lib/site-packages/jieba/dict.txt'
    if not p.is_file():
        return {}
    known = {w: int(n) for w, n in (r.split(' ')[:2] for r in p.read_text(encoding='utf-8').splitlines() if r) if 1 < len(w) < 8}
    total = sum(known.values())
    names = [c['zh'] for c in sources()['countries'].values()] + list(NAMES)
    return {**{w: math.log(n + 1) - math.log(total) for w, n in known.items()}, **{w: -7 for w in names if 1 < len(w) < 8}}


@functools.lru_cache(4096)
def words(text):
    """A run of Chinese characters in words."""
    known = lexicon()
    if not known:
        return list(text)
    best = [(0, 0)] + [None] * len(text)
    for n in range(1, len(text) + 1):
        best[n] = max((best[k][0] + known.get(text[k:n], -13 if n - k == 1 else -99), k) for k in range(max(n - 7, 0), n))
    out, n = [], len(text)
    while n:
        k = best[n][1]
        out.insert(0, text[k:n])
        n = k
    return out


DATED = re.compile(r'\d[\d.,]*(?:年\d+月\d+[日号]|年\d+月|月\d+[日号]|[年月日号万亿吨个名天岁])')


def wrap(text, f, width, cut=True):
    """Lines that fit. Chinese breaks between words and never before punctuation, other text at spaces."""
    text, lines, line, parts = plain(text), [], '', []
    for run in re.findall(DATED.pattern + r'|(?:(?!' + DATED.pattern + r')[^\u2e80-\u9fff])+|[\u2e80-\u9fff]+', text):
        if DATED.fullmatch(run):  # a number stays with its unit, a date in one piece
            parts.append(run)
            continue
        if re.match(r'[\u3040-\u9fff]', run):
            parts += words(run)
            continue
        m = re.match(r'[，。！？；：、”’）》」%％]+', run)
        if m and parts:
            parts[-1] += m[0]
            run = run[m.end():]
        parts += re.findall(r'[\u2e80-\u303f\uff00-\uffef][，。！？；：、”）》」]*|[^\s\u2e80-\u303f\uff00-\uffef]+[，。！？；：、”）》」]*\s*|\s+', run)
    for k in range(len(parts) - 1, 0, -1):  # an opening mark belongs to what follows
        if re.fullmatch(r'[“‘（《「]+', parts[k - 1]):
            parts[k - 1:k + 1] = [parts[k - 1] + parts[k]]
    for p in parts:
        for p in ([p] if not cut or f.getlength(p.rstrip()) <= width else list(p)):  # a word longer than the line
            if line and f.getlength((line + p).rstrip()) > width:
                lines.append(line.rstrip())
                line = p.lstrip()
            else:
                line += p
    return lines + ([line.rstrip()] if line.strip() else [])


def even(text, f, width):
    """The same number of lines, as equally long as possible, so that no line has a single word or character."""
    rows = wrap(text, f, width)
    low, high = width // max(len(rows), 1), width
    while len(rows) > 1 and high - low > 8:
        mid = (low + high) // 2
        tried = wrap(text, f, mid, False)  # a word is never cut to make the lines equal
        low, high = (low, mid) if len(tried) == len(rows) and max(map(f.getlength, tried)) <= mid else (mid, high)
    return wrap(text, f, high)


def area(size):
    """The part of the picture that is free of titles and subtitles."""
    w, h = size
    return (90, 170, w - 90, h - 215) if w > h else (60, 420, w - 60, h - 560)


# ---------------------------------------------------------------- maps

def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(min(lat, 83), -83)) / 2)))


@functools.lru_cache(None)
def shapes(detail):
    out = []
    for f in json.loads((DATA / f'countries_{detail}.geojson').read_text(encoding='utf-8'))['features']:
        p, g = f['properties'], f['geometry']
        code = p['ISO_A2_EH'] if p['ISO_A2_EH'] != '-99' else p['WB_A2']
        for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
            a = np.array(poly[0], float)[:, :2]
            a[:, 1] = [merc(y) for y in a[:, 1]]
            lo, hi = a.min(0), a.max(0)
            if code == 'RU' and lo[0] > 32 and hi[0] < 37 and lo[1] > merc(44) and hi[1] < merc(46.5):
                code = 'CRIMEA'  # the data set follows who controls it, the UN General Assembly (68/262) counts it as Ukraine
            out.append((code, a, lo, hi))
    return out


def world(size, cx, cy, wide, hot=(), detail='110m', scale=2):
    w, h = size[0] * scale, size[1] * scale
    k = w / wide
    im = Image.new('RGB', (w, h), SEA)
    d = ImageDraw.Draw(im)
    step = 30 if wide > 120 else 10 if wide > 40 else 5
    for x in range(-180, 541, step):
        px = (x - 180 - cx) * k + w / 2
        d.line([(px, 0), (px, h)], fill='#16304b', width=scale)
    for y in range(-80, 81, step):
        py = h / 2 - (merc(y) - cy) * k
        d.line([(0, py), (w, py)], fill='#16304b', width=scale)
    high = wide * size[1] / size[0]
    for off in (-360, 0, 360):
        for code, a, lo, hi in shapes(detail):
            if lo[0] + off > cx + wide / 2 or hi[0] + off < cx - wide / 2 or lo[1] > cy + high / 2 or hi[1] < cy - high / 2:
                continue
            pts = np.column_stack([(a[:, 0] + off - cx) * k + w / 2, h / 2 - (a[:, 1] - cy) * k])
            paint = lambda c: ('#c2473f' if c == hot[0] else '#3f6f9f') if c in hot else LAND
            d.polygon([tuple(p) for p in pts], fill=paint('UA' if code == 'CRIMEA' else code))
            if code == 'CRIMEA' and paint('RU') != paint('UA'):  # disputed: stripes of both sides
                stripes, mask = Image.new('RGB', (w, h), paint('UA')), Image.new('1', (w, h))
                gap, sd = max(int(k * 0.35), 4 * scale), ImageDraw.Draw(stripes)
                for x in range(-h, w, 2 * gap):
                    sd.line([(x, h), (x + h, 0)], fill=paint('RU'), width=max(gap * 2 // 3, 2))
                ImageDraw.Draw(mask).polygon([tuple(p) for p in pts], fill=1)
                im.paste(stripes, (0, 0), mask)
            d.line([tuple(p) for p in pts] + [tuple(pts[0])], fill=EDGE, width=scale)
    return im.resize(size, Image.LANCZOS)


def map_frames(size, place, lang, seconds, fps=25):
    """Frames of the map: from the world to the place in the first seconds, then it stands and the place pulses."""
    lat, lon, tall = place['lat'], place['lon'], size[0] < size[1]
    codes, cy = tuple(place['countries']), merc(lat)
    big = [(hi - lo) for c, a, lo, hi in shapes('50m') if c == codes[0] and hi[0] - lo[0] < 180]
    span = max([max(b[0], b[1] * 1.5) for b in big] or [6])
    end_w = min(max(span * (1.7 if tall else 2.4), 9 if tall else 16), 75 if tall else 110)
    start_w, shift = (150 if tall else 330), (0.02 if tall else -0.01)
    move = min(2.4, seconds * 0.45)
    names, flat = sources()['countries'], {}
    label, sub = place[lang], names[codes[0]][lang]
    n = 54 if not tall else 58
    while n > 30 and font(n, True).getlength(label) > size[0] - 120:
        n -= 2  # a long name stays in the picture
    f1, f2 = font(n, True), font(32 if not tall else 36)
    total, still = max(int(round(seconds * fps)), 1), None
    for n in range(total):
        s = min(n / fps / move, 1)
        s = s * s * (3 - 2 * s)
        wide = math.exp(math.log(start_w) * (1 - s) + math.log(end_w) * s)
        near = 1 - (wide - end_w) / (start_w - end_w)  # the place stays in the picture on the way
        cx = lon * near if not tall else lon
        yy = max(min(cy * (near if not tall else 1), 100), -60) + shift * wide
        if s >= 1 and still is not None:
            im = still.copy()
        else:
            im = world(size, cx, yy, wide, codes, '50m' if wide < 100 else '110m', 2 if s >= 1 else 1)
            if s >= 1:
                still = im.copy()
        k = size[0] / wide
        x, y = (lon - cx) * k + size[0] / 2, size[1] / 2 - (cy - yy) * k
        d = ImageDraw.Draw(im, 'RGBA')
        r = 14 + 34 * ((n / fps) % 1.6) / 1.6
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, int(230 * (1 - (r - 14) / 34))), width=4)
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=HOT, outline='white', width=3)
        if s > 0.75:
            tw = max(f1.getlength(label), f2.getlength(sub)) + 48
            bx = x + 34 if x + 34 + tw < size[0] - 40 else x - 34 - tw
            bx = max(min(bx, size[0] - tw - 30), 30)
            by = y + 40 if bx - 24 < x < bx + tw + 24 else y - 60  # never on the marker
            same = sub.lower() in label.lower()
            d.rounded_rectangle([bx, by, bx + tw, by + (84 if same else 128)], 12, fill=(11, 22, 38, 225))
            d.text((bx + 24, by + 6), label, font=f1, fill=INK)
            if not same:
                d.text((bx + 24, by + 76), sub, font=f2, fill=DIM)
        yield im


# ---------------------------------------------------------------- cards and photos

def canvas(size):
    im = Image.new('RGB', size, BG)
    d = ImageDraw.Draw(im)
    for y in range(0, size[1], 4):
        c = int(8 * y / size[1])
        d.rectangle([0, y, size[0], y + 4], fill=(11 + c, 22 + c, 38 + c * 2))
    return im


def fit(d, xy, text, width, size, fill=INK, bold=False, lines=2, gap=1.35, low=22):
    """Text in a box: smaller until it fits. Returns the next free y."""
    while True:
        f = font(size, bold)
        rows = wrap(text, f, width)
        if len(rows) <= lines or size <= low:
            break
        size -= 2
    if len(rows) > 1 and f.getlength(rows[-1]) < width * .2:  # no single word on the last line
        rows = even(text, f, width)
    for r in rows[:lines + 1]:
        d.text(xy, r, font=f, fill=fill)
        xy = (xy[0], xy[1] + int(size * gap))
    return xy[1]


def card(size, spec, lang):
    im = canvas(size)
    d, (x0, y0, x1, y1) = ImageDraw.Draw(im), area(size)
    y, tall = fit(d, (x0, y0), spec['title'][lang], x1 - x0, 54, AMBER, True) + 24, size[0] < size[1]
    high = min((y1 - y) / len(spec['lines']), 230 if tall else 165)
    for r in spec['lines']:
        d.rounded_rectangle([x0, y + 8, x0 + 8, y + high - 18], 4, fill=BLUE)
        fit(d, (x0 + 34, y + 6), r[lang], x1 - x0 - 50, 42, INK, lines=3 if tall else 2, low=28)
        y += high
    return im


def agenda(size, spec, lang, shown):
    """The stories of the day with their numbers, for the opening. shown: how many of them are there already."""
    im = canvas(size)
    d, (x0, y0, x1, y1), n = ImageDraw.Draw(im), area(size), len(spec['lines'])
    tall = size[0] < size[1]
    y = fit(d, (x0, y0), spec['title'][lang], x1 - x0, 54, AMBER, True, lines=1) + 22
    down = n if tall or n < 7 else -(-n // 2)  # two columns in the wide picture when there are many
    wide, high = (x1 - x0) if down == n else (x1 - x0) / 2, min((y1 - y) / down, 130)
    for k, r in enumerate(spec['lines'][:shown]):
        x, top = x0 + wide * (k // down), y + high * (k % down)
        d.rounded_rectangle([x, top + 8, x + 62, top + 70], 12, fill=HOT)
        d.text((x + 31, top + 38), str(k + 1), font=font(36, True), fill=INK, anchor='mm')
        fit(d, (x + 84, top + 12), r[lang], wide - 110, min(38, int((high - 12) / 2.4)), INK, lines=2, gap=1.2, low=24)
    return im


def still(size, path):
    """A photo in full, over its own blurred copy."""
    im = Image.open(path).convert('RGB')
    w, h = size
    k = max(w / im.width, h / im.height)
    back = im.resize((max(int(im.width * k / 8), 1), max(int(im.height * k / 8), 1))).filter(ImageFilter.GaussianBlur(6)).resize((int(im.width * k) + 1, int(im.height * k) + 1)).point(lambda v: v * 0.45)
    back = back.crop(((back.width - w) // 2, (back.height - h) // 2, (back.width - w) // 2 + w, (back.height - h) // 2 + h))
    if w > h and im.width / im.height > 1.45:
        k = max(w / im.width, h / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        return im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))
    if w < h and im.width > im.height * 0.9:  # a wide photo in the upright picture: cut the sides a little so that it is not a thin strip
        cut = min(im.width, int(im.height * 1.15))
        im = im.crop(((im.width - cut) // 2, 0, (im.width + cut) // 2, im.height))
    k = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    back.paste(im, ((w - im.width) // 2, (h - im.height) // 2 - (60 if w < h else 0)))
    return back


# ---------------------------------------------------------------- texts over the pictures

def title(size, head, tag, date, label=None):
    im = Image.new('RGBA', size)
    d, tall = ImageDraw.Draw(im), size[0] < size[1]
    if tall:
        for y in range(0, 420):
            d.line([(0, y), (size[0], y)], fill=(6, 12, 22, int(215 * (1 - max(y - 260, 0) / 160))))
        d.text((60, 120), f'AI News · {date}', font=font(32), fill=DIM)
        if tag:
            d.text((size[0] - 60, 120), tag, font=font(32, True), fill=HOT, anchor='ra')
        fit(d, (60, 176), head, size[0] - 120, 64, INK, True, lines=2, gap=1.3, low=44)
        if label:
            d.text((60, 366), label, font=font(28), fill=DIM)
    else:
        for y in range(0, 170):
            d.line([(0, y), (size[0], y)], fill=(6, 12, 22, int(205 * (1 - max(y - 90, 0) / 80))))
        x = 60
        if tag:
            f = font(30, True)
            wide = f.getlength(tag) + 32
            d.rounded_rectangle([x, 38, x + wide, 86], 8, fill=HOT)
            d.text((x + 16, 40), tag, font=f, fill=INK)
            x += wide + 24
        d.text((x, 30), plain(head), font=font(46, True), fill=INK)
        d.text((size[0] - 60, 34), f'AI News · {date}', font=font(28), fill=DIM, anchor='ra')
        if label:
            d.text((size[0] - 60, 74), label, font=font(24), fill=DIM, anchor='ra')
    return im


def subtitle(size, text):
    im = Image.new('RGBA', size)
    d, tall = ImageDraw.Draw(im), size[0] < size[1]
    n = 54 if tall else 44
    while True:
        f = font(n, True)
        rows = wrap(text, f, size[0] - (140 if tall else 360))
        if len(rows) <= (4 if tall else 2) or n <= 30:
            break
        n -= 2
    rows = even(text, f, size[0] - (140 if tall else 360))
    step = int(n * 1.38)
    wide, high = max(f.getlength(r) for r in rows) + 56, step * len(rows) + 26
    x, y = (size[0] - wide) / 2, (size[1] - 330 - high) if tall else size[1] - 42 - high
    d.rounded_rectangle([x, y, x + wide, y + high], 14, fill=(6, 12, 22, 200))
    for k, r in enumerate(rows):
        d.text((size[0] / 2, y + 8 + k * step), r, font=f, fill=INK, anchor='ma')
    return im


@functools.lru_cache(None)
def letters(name):
    from fontTools.ttLib import TTFont
    with TTFont('C:/Windows/Fonts/' + name, fontNumber=0, lazy=True) as f:
        return frozenset(f.getBestCmap())


@functools.lru_cache(256)
def foreign(text, size):
    """A name in letters that the usual font does not have (Arabic, Hindi, Thai ...), as a mask. Pillow here cannot join such letters or write
    from right to left; Windows can, and finds a font by itself. None when it cannot."""
    import ctypes
    from ctypes import wintypes as w
    gdi, user = ctypes.WinDLL('gdi32'), ctypes.WinDLL('user32')
    for f in (gdi.CreateCompatibleDC, gdi.CreateDIBSection, gdi.CreateFontW, gdi.SelectObject):
        f.restype = ctypes.c_void_p
    gdi.CreateCompatibleDC.argtypes = gdi.DeleteDC.argtypes = gdi.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi.SelectObject.argtypes = [ctypes.c_void_p] * 2
    gdi.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, w.DWORD]
    gdi.SetTextColor.argtypes = gdi.SetBkColor.argtypes = [ctypes.c_void_p, w.DWORD]
    user.DrawTextW.argtypes = [ctypes.c_void_p, w.LPCWSTR, ctypes.c_int, ctypes.POINTER(w.RECT), w.UINT]
    wide, high = 80 + 2 * size * len(text), size * 2
    dc, bits = gdi.CreateCompatibleDC(None), ctypes.c_void_p()
    head = (ctypes.c_uint32 * 10)(40, wide, (-high) & 0xffffffff, 1 | 32 << 16, 0, 0, 0, 0, 0, 0)
    bmp, pen = gdi.CreateDIBSection(dc, head, 0, ctypes.byref(bits), None, 0), gdi.CreateFontW(-size, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 4, 0, 'Segoe UI')  # 4: smooth grey edges
    if not (dc and bmp and pen and bits):
        return None
    old = gdi.SelectObject(dc, bmp), gdi.SelectObject(dc, pen)
    gdi.SetTextColor(dc, 0xffffff)
    gdi.SetBkColor(dc, 0)
    user.DrawTextW(dc, text, -1, ctypes.byref(w.RECT(20, 0, wide, high)), 0x824)  # one line, no prefix signs, in the middle
    gdi.GdiFlush()
    im = Image.frombytes('RGBX', (wide, high), ctypes.string_at(bits, wide * high * 4)).convert('L')
    for x in old:
        gdi.SelectObject(dc, x)
    for x in (bmp, pen):
        gdi.DeleteObject(x)
    gdi.DeleteDC(dc)
    box = im.getbbox()
    return im.crop((box[0], 0, box[2], high)) if box else None


def pieces(text, size):
    """The text in parts that the usual font can write, and masks for the others. Letters that cannot be drawn are left out."""
    have, out = letters('msyh.ttc'), []
    for part in re.split(r'(\s+)', text):
        odd = any(ord(c) not in have and not c.isspace() for c in part)
        if out and (out[-1][1] == odd or part.isspace()):
            out[-1][0] += part
        elif part:
            out.append([part, odd])
    done = []
    for s, odd in out:
        mask = foreign(s.strip(), size) if odd else None
        if odd and not mask:
            s = ''.join(c for c in s if ord(c) in have or c.isspace())
        done.append((s, mask))
    return done


def credit(size, text, old=None):
    """Who made the picture. An old picture has a yellow tag with its month, so that nobody takes it for today's."""
    im = Image.new('RGBA', size)
    d, tall, f = ImageDraw.Draw(im), size[0] < size[1], font(24)
    y, right = 430 if tall else 176, size[0] - (60 if tall else 50)
    if old:
        b = font(32, True)
        wide = b.getlength(old) + 32
        d.rounded_rectangle([right - wide, y, right, y + 50], 8, fill=AMBER)
        d.text((right - wide / 2, y + 24), old, font=b, fill='#0b1626', anchor='mm')
        y += 58
    rows = wrap(text, f, size[0] - 160 if tall else 900)[:2]
    rows = [pieces(r, 24) for r in rows]
    gap = f.getlength(' ')
    wide = max(sum(m.width + gap if m else f.getlength(s) for s, m in r) for r in rows) + 28
    d.rounded_rectangle([right - wide, y, right, y + 32 * len(rows) + 12], 8, fill=(6, 12, 22, 170))
    for k, r in enumerate(rows):
        x = right - wide + 14
        for s, m in r:
            if m:
                im.paste(Image.new('RGBA', m.size, '#d6e0ea'), (int(x), int(y + 32 * k - 2)), m)
                x += m.width + gap
            else:
                d.text((x, y + 4 + 32 * k), s, font=f, fill='#d6e0ea')
                x += f.getlength(s)
    return im
