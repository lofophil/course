"""Everything the program draws itself: maps that move from the world to the place, charts of the counted numbers, cards, and the
texts over the pictures. Boundaries: Natural Earth (public domain), drawn as they are in that data set."""
import math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from core import *

BG, SEA, LAND, EDGE, HOT, BLUE, INK, DIM, AMBER, GREEN = '#0b1626', '#0e2036', '#23405f', '#0b1626', '#ff5a4f', '#38b6ff', '#ffffff', '#9fb3c8', '#ffb84d', '#4cd29a'
GROUP = ('#38b6ff', '#ffb84d', '#4cd29a', '#c58bff', '#ff7fa8', '#8fd3ff', '#d9d17a', '#9fb3c8')
W = dict(rising=('Coverage rising', '热度上升'), falling=('Coverage falling', '热度回落'), steady=('Coverage steady', '热度平稳'), trend=('Reports per hour, last 24 hours (UTC)', '过去 24 小时每小时报道量（UTC）'),
         sources=('Media outlets reporting, by continent', '报道该事件的媒体数，按洲'), network=('How the main events and actors connect', '大事与主要角色的联系'), hint=('Numbers: events · Size: influence · Colour: cluster', '数字：大事 · 圆的大小：影响力 · 颜色：聚类'),
         reports=('reports', '条报道'), outlets=('outlets', '家媒体'), countries=('countries', '个国家和地区'), file=('File footage', '资料画面'), photo=('File photo', '资料照片'), taken=('Filmed', '拍摄于'), prob=('Probability', '概率'), first=('First seen', '最早报道'))
t = lambda k, lang: W[k][lang == 'zh']


@functools.lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/' + ('msyhbd.ttc' if bold else 'msyh.ttc'), size)


def wrap(text, f, width):
    """Lines that fit. Chinese may break anywhere except before punctuation, other text at spaces."""
    if not re.search(r'[\u2e80-\u9fff]', text):  # the font draws curly quotes as wide as a Chinese character
        text = text.translate({0x201c: '"', 0x201d: '"', 0x2018: "'", 0x2019: "'"})
    parts, lines, line = re.findall(r'[\u2e80-\u9fff\uff00-\uffef][，。！？；：、”）》」]*|[^\s\u2e80-\u9fff\uff00-\uffef]+[，。！？；：、”）》」]*\s*|\s+', text), [], ''
    for p in parts:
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
        low, high = (low, mid) if len(wrap(text, f, mid)) == len(rows) and max(map(f.getlength, wrap(text, f, mid))) <= mid else (mid, high)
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


# ---------------------------------------------------------------- charts and cards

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
    for r in rows[:lines + 1]:
        d.text(xy, r, font=f, fill=fill)
        xy = (xy[0], xy[1] + int(size * gap))
    return xy[1]


def facts_row(d, box, m, lang, y):
    tall, x = box[2] - box[0] < 1200, box[0]
    for v, k in ((m['reports'], 'reports'), (m['outlets'], 'outlets'), (len(m['countries']), 'countries')):
        f1, f2 = font(64, True), font(30)
        d.text((x, y), str(v), font=f1, fill=BLUE)
        wide = f1.getlength(str(v)) + 14
        d.text((x + wide, y + 34), t(k, lang), font=f2, fill=DIM)
        x += wide + f2.getlength(t(k, lang)) + (40 if tall else 70)
    return y + 110


def chart(size, kind, metrics, event, lang):
    im = canvas(size)
    d, box = ImageDraw.Draw(im), area(size)
    if kind == 'network':
        return network(im, box, metrics['network'], lang)
    m = next(x for x in metrics['events'] if x['id'] == event)
    x0, y0, x1, y1 = box
    d.text((x0, y0), t(kind, lang), font=font(34), fill=DIM)
    y0 = facts_row(d, box, m, lang, y0 + 56) + 20
    if kind == 'trend':
        bins, top = m['trend']['hours'], max(max(m['trend']['hours']), 1)
        wide, base = (x1 - x0) / len(bins), y1 - 50
        for n, v in enumerate(bins):
            h = (base - y0 - 50) * v / top
            d.rounded_rectangle([x0 + n * wide + 4, base - max(h, 3), x0 + (n + 1) * wide - 4, base], 5, fill=HOT if n == m['trend']['peak'] else BLUE)
        d.text((x0 + (m['trend']['peak'] + 0.5) * wide, base - (base - y0 - 50) - 8), str(top), font=font(30, True), fill=INK, anchor='ms')
        end = utc(metrics['end'])
        for n in range(0, len(bins), 6 if size[0] > size[1] else 8):
            d.text((x0 + n * wide, base + 10), (end - timedelta(hours=len(bins) - n)).strftime('%H:%M'), font=font(26), fill=DIM)
        state, col = m['trend']['state'], dict(rising=HOT, falling=GREEN, steady=AMBER)[m['trend']['state']]
        f = font(36, True)
        wide = f.getlength(t(state, lang)) + 44
        place = (x1 - wide, box[1] + 70) if size[0] > size[1] else (x1 - wide, box[1] - 10)
        d.rounded_rectangle([place[0], place[1], place[0] + wide, place[1] + 62], 31, outline=col, width=4)
        d.text((place[0] + 22, place[1] + 5), t(state, lang), font=f, fill=col)
    else:
        names, rows = sources()['continents'], list(m['continents'].items())
        top, high, left = max(m['continents'].values()), min((y1 - y0) / max(len(rows), 1), 100), 260
        for n, (c, v) in enumerate(rows):
            y = y0 + n * high
            d.text((x0, y + high / 2), names[c][lang == 'en'], font=font(34), fill=INK, anchor='lm')
            d.rounded_rectangle([x0 + left, y + high * 0.2, x0 + left + max((x1 - x0 - left - 90) * v / top, 8), y + high * 0.8], 8, fill=GROUP[n % 6])
            d.text((x0 + left + (x1 - x0 - left - 90) * v / top + 16, y + high / 2), str(v), font=font(34, True), fill=INK, anchor='lm')
    return im


def network(im, box, net, lang):
    """Events and actors by strength of their ties; the most influential in the middle."""
    import networkx as nx
    d = ImageDraw.Draw(im, 'RGBA')
    x0, y0, x1, y1 = box
    d.text((x0, y0), t('network', lang), font=font(34), fill=DIM)
    hint = font(26)
    d.text((x0, y0 + 46), t('hint', lang), font=hint, fill=DIM)
    y0 += 100
    g = nx.Graph()
    nodes = {n['id']: n for n in net['nodes'] if n['kind'] == 'event'}
    nodes.update({n['id']: n for n in [n for n in net['nodes'] if n['kind'] == 'actor'][:14]})
    g.add_nodes_from(sorted(nodes))
    g.add_edges_from((e['a'], e['b'], dict(weight=math.log1p(e['strength']))) for e in net['ties'] if e['a'] in nodes and e['b'] in nodes)
    if g.number_of_edges():
        g.remove_nodes_from(list(nx.isolates(g)))  # an event without ties stands only in the list: in the picture it would lie on the ties of others
    events = sorted((n for n in nodes.values() if n['kind'] == 'event'), key=lambda n: int(re.sub(r'\D', '', n['id']) or 0))
    wide, room = im.width > im.height, (y1 - y0) * (1 if im.width > im.height else 0.45)
    for pt in range(28, 17, -1):
        f, high, gap = font(pt), round(pt * 1.25), round(pt * 0.3)
        names = {n['id']: wrap(n['name'][lang], f, 560 if wide else x1 - x0 - 60)[:2] for n in events}
        if sum(high * len(x) + gap for x in names.values()) <= room:
            break
    row = lambda n: high * len(names[n['id']]) + gap
    y = y0 if wide else y1 - sum(map(row, events))
    if not wide:
        y1 = y - 20
    for n in events:  # the titles stand in a list, the picture has only their numbers
        d.text((x0, y), str(int(re.sub(r'\D', '', n['id']) or 0)), font=font(pt, True), fill=GROUP[(n['group'] or 0) % len(GROUP)])
        for k, line in enumerate(names[n['id']]):
            d.text((x0 + 44, y + high * k), line, font=f, fill=INK)
        y += row(n)
    if wide:
        x0 += 640
    ratio = (x1 - x0) / (y1 - y0)
    pos = nx.kamada_kawai_layout(g, weight=None) if g.number_of_edges() else nx.circular_layout(g)
    first = next(n['id'] for n in net['nodes'] if n['id'] in g)
    p = np.array([pos[n] for n in g])
    p = (p - p.min(0)) / np.maximum(p.max(0) - p.min(0), 1e-6)
    if ratio < 1 and p[:, 0].std() > p[:, 1].std() or ratio > 1 and p[:, 1].std() > p[:, 0].std() * 1.2:
        p = p[:, ::-1]
    pad = 110
    at = {n: np.array([x0 + pad + q[0] * (x1 - x0 - 2 * pad), y0 + 60 + q[1] * (y1 - y0 - 130)]) for n, q in zip(g, p)}
    size = {n: (24 if nodes[n]['kind'] == 'event' else 12) + 34 * nodes[n]['weight'] ** 0.5 for n in g}
    keep = lambda n: (at[n].__setitem__(0, min(max(at[n][0], x0 + size[n] + 60), x1 - size[n] - 60)), at[n].__setitem__(1, min(max(at[n][1], y0 + size[n]), y1 - size[n] - 40)))
    for _ in range(300):  # push apart what overlaps, with room for the names
        for a in g:
            for b in g:
                if a < b:
                    v = at[b] - at[a]
                    need = np.array([size[a] + size[b] + 145, size[a] + size[b] + 58])
                    over = need - np.abs(v)
                    if (over > 0).all():
                        k = 0 if over[0] / need[0] < over[1] / need[1] else 1
                        s = (1 if v[k] >= 0 else -1) * over[k] / 2 * 0.5
                        at[a][k] -= s
                        at[b][k] += s
        for n in g:
            keep(n)
    top = max((x['weight'] for _, _, x in g.edges(data=True)), default=1)
    for a, b, x in g.edges(data=True):
        d.line([tuple(at[a]), tuple(at[b])], fill=(140, 170, 200, 120), width=int(2 + 9 * x['weight'] / top))
    for n in g:
        v, r, (x, y) = nodes[n], size[n], at[n]
        col = GROUP[(v['group'] or 0) % len(GROUP)]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline='white' if n == first else BG, width=5 if n == first else 3)
        if v['kind'] == 'event':
            d.text((x, y), str(int(re.sub(r'\D', '', n) or 0)), font=font(30, True), fill=BG, anchor='mm')
    for n in g:
        v, r, (x, y) = nodes[n], size[n], at[n]
        if v['kind'] == 'event':
            continue
        f = font(25)
        rows = wrap(v['name'][lang], f, 250)[:2]
        for k, row in enumerate(rows):
            d.text((x, y + r + 5 + k * 31), row, font=f, fill='#dbe5ee', anchor='ma', stroke_width=4, stroke_fill=BG)
    return im


def card(size, spec, lang):
    im = canvas(size)
    d, (x0, y0, x1, y1) = ImageDraw.Draw(im), area(size)
    y, tall = fit(d, (x0, y0), spec['title'][lang], x1 - x0, 54, AMBER, True) + 24, size[0] < size[1]
    rows = spec['lines']
    high = min((y1 - y) / len(rows), 230 if tall else 165)
    for r in rows:
        v = r.get('value')
        right = x1 - (220 if isinstance(v, (int, float)) else 0)
        d.rounded_rectangle([x0, y + 8, x0 + 8, y + high - 18], 4, fill=BLUE)
        fit(d, (x0 + 34, y + 6), r[lang], right - x0 - 50, 42, INK, lines=3 if tall else 2, low=28)
        if isinstance(v, (int, float)):
            d.text((x1, y + 2), f'{v:.0f}%', font=font(60, True), fill=BLUE, anchor='ra')
            d.rounded_rectangle([x0 + 34, y + high - 32, right - 20, y + high - 20], 6, fill='#1b3350')
            d.rounded_rectangle([x0 + 34, y + high - 32, x0 + 34 + (right - 54 - x0) * v / 100, y + high - 20], 6, fill=BLUE)
        y += high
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
        d.text((x, 30), head, font=font(46, True), fill=INK)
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
    wide = max(f.getlength(r) for r in rows) + 28
    d.rounded_rectangle([right - wide, y, right, y + 32 * len(rows) + 12], 8, fill=(6, 12, 22, 170))
    for k, r in enumerate(rows):
        d.text((right - wide + 14, y + 4 + 32 * k), r, font=f, fill='#d6e0ea')
    return im
