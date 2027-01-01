"""The network pictures of OmniDeck for the films: "through time" (what led to what, from left to right) and "clusters" (what belongs
together). Counted and laid out as OmniDeck does it (EventNetwork.cs, NetworkLayout.cs, NetworkLook.cs): the size of a dot is its
influence, the width of a line the strength of the tie, the colour the time. OmniDeck keeps no network after it is closed, so the
pictures are made here from the checked analysis of the day. The same data always gives the same picture."""
import math, functools
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from core import *
from draw import font, even, area

SCALE = [(0x84, 0x68, 0xFF), (0x4A, 0x90, 0xFF), (0x22, 0xCF, 0xE6), (0x66, 0xF0, 0xA2), (0xFF, 0xE7, 0x5E)]
DARK, NOTIME, GUIDE, NEXT = (0x0A, 0x14, 0x24), (0x8F, 0xA3, 0xC0), (0x5F, 0xA8, 0xFF), (0xFF, 0x8A, 0x3D)
STEPS, SS = 6, 2  # most columns of time; drawn at twice the size
WORD = dict(time=('What led to what', '来龙去脉'), clusters=('What belongs together', '哪些事连在一起'), next=('What this points to', '判断：走向'), early=('earlier', '早'), late=('later', '晚'),
            size=('bigger: more influence', '圆越大，影响越大'), wide=('thicker: closer tie', '线越粗，联系越强'), event=('event', '事件'), thing=('who or what', '人物、机构、地点'), alone=('On its own', '单独的事'))
w_ = lambda k, lang: WORD[k][lang == 'zh']
mix = lambda a, b, p: tuple(round(x + (y - x) * p) for x, y in zip(a, b))


def colour(step, steps):
    if step is None:
        return NOTIME
    at = (1.0 if steps < 2 else min(step / (steps - 1), 1)) * (len(SCALE) - 1)
    k = min(int(at), len(SCALE) - 2)
    return mix(SCALE[k], SCALE[k + 1], at - k)


def site(u):
    return re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', str(u))


def backing(a):
    """{F1: the sites that support fact 1, ...} for facts, precedents and evidence."""
    v = a.get('view') or {}
    return {f'{k}{n}': {site(u) for u in x.get('sources') or []} for k, rows in (('F', a.get('facts')), ('P', v.get('precedents')), ('E', v.get('evidence'))) for n, x in enumerate(rows or [], 1)}


def of_event(net, a):
    """The network of one event with everything that is counted: ties, influence, steps of time and groups."""
    back = backing(a)
    many = lambda refs: max(len(set().union(*(back.get(r, set()) for r in refs or [])) or ()), 1)
    nodes = [dict(id=e['id'], kind='event', name=e['title'], when=str(e['when']), own=many(e.get('rests_on'))) for e in sorted(net['events'], key=lambda e: str(e['when']))]
    nodes += [dict(id=t['id'], kind=t.get('kind') or 'topic', name=t['name'], when=None, own=1) for t in net['things']]
    links = [dict(a=l['from'], b=l['to'], label=l.get('label'), strength=many(l.get('rests_on'))) for l in net['links']]
    if net.get('next'):
        nodes.append(dict(id='next', kind='next', name=net['next']['title'], when=None, own=1))
        links += [dict(a=i, b='next', label=None, strength=2) for i in net['next']['from']]
    return count(nodes, links)


def of_day(net, most=9):
    """The chosen events and the main actors in them, as they were counted in the reports of the day."""
    ties = [t for t in net['ties']]
    degree = Counter(x for t in ties for x in (t['a'], t['b']))
    keep = {n['id'] for n in net['nodes'] if n['kind'] == 'event'}
    actors = [n for n in net['nodes'] if n['kind'] == 'actor' and degree[n['id']]]
    keep |= {n['id'] for n in sorted(actors, key=lambda n: (-min(degree[n['id']], 2), -n['influence']))[:most]}  # those that connect events come first
    nodes = [dict(id=n['id'], kind='event' if n['kind'] == 'event' else n.get('what') or 'topic', name=n['name'], when=None, own=1) for n in net['nodes'] if n['id'] in keep]
    return count(nodes, [dict(a=t['b'], b=t['a'], label=None, strength=t['strength'], plain=True) for t in ties if t['a'] in keep and t['b'] in keep])


def count(nodes, links):
    import networkx as nx
    ties = {}
    for l in links:
        k = tuple(sorted((l['a'], l['b'])))
        t = ties.setdefault(k, dict(a=l['a'], b=l['b'], strength=0, label=None, both=False, plain=l.get('plain', False)))
        t['strength'] += l['strength']
        t['label'] = t['label'] or l.get('label')
        t['both'] = t['both'] or t['a'] != l['a']
    ties, at = list(ties.values()), {n['id']: n for n in nodes}
    for n in nodes:
        n['influence'] = n['own'] + sum(t['strength'] for t in ties if n['id'] in (t['a'], t['b']))
    low, high = min(n['influence'] for n in nodes), max(n['influence'] for n in nodes)
    for n in nodes:
        n['weight'] = (n['influence'] - low) / (high - low) if high > low else 0.5
    # time: several times share a step when there are many
    texts = list(dict.fromkeys(n['when'] for n in nodes if n['when']))
    many = min(STEPS, len(texts))
    steps = [[] for _ in range(many)]
    for i, t in enumerate(texts):
        steps[i * many // len(texts)].append(t)
    for n in nodes:
        n['step'] = texts.index(n['when']) * many // len(texts) if n['when'] else many if n['kind'] == 'next' else None
    while True:  # a thing stands in the middle of the events it is linked to
        before = {n['id']: n['step'] for n in nodes}
        for n in nodes:
            if before[n['id']] is None:
                near = [(before[o], t['strength']) for t in ties if n['id'] in (t['a'], t['b']) and (o := t['b'] if t['a'] == n['id'] else t['a']) != 'next' and before[o] is not None]
                if near:
                    n['step'] = int(sum(s * k for s, k in near) / sum(k for _, k in near) + 0.5)
        if before == {n['id']: n['step'] for n in nodes}:
            break
    g = nx.Graph()
    g.add_weighted_edges_from((t['a'], t['b'], t['strength']) for t in ties)
    groups = sorted(nx.community.greedy_modularity_communities(g, weight='weight'), key=lambda p: (-sum(at[i]['influence'] for i in p), min(p))) if ties else []
    for n in nodes:
        n['group'] = next((k for k, p in enumerate(groups) if n['id'] in p), None)
    names = [max(p, key=lambda i: (at[i]['kind'] != 'event', at[i]['influence'], i)) for p in groups]
    return dict(nodes=nodes, ties=ties, steps=[s[0] if len(s) == 1 else f'{s[0]} – {s[-1]}' for s in steps], groups=names)


# ---------------------------------------------------------------- places

def words_of(n, lang, wide, size):
    f = font(size, n['kind'] in ('event', 'next'))
    rows = even(n['name'][lang], f, wide)
    while len(rows) > 3 and size > 20:
        size -= 1
        f = font(size, n['kind'] in ('event', 'next'))
        rows = even(n['name'][lang], f, wide)
    return f, rows[:3], round(size * 1.24)


def radius(n):
    return math.sqrt(18 ** 2 + n['weight'] * (40 ** 2 - 18 ** 2)) if n['kind'] != 'next' else 38


def in_columns(net, box, lang):
    """A column for each step of time; neighbours at the same height, so that few lines cross."""
    x0, y0, x1, y1 = box
    nodes, at = net['nodes'], {n['id']: n for n in net['nodes']}
    columns = {}
    for n in nodes:
        columns.setdefault(99 if n['step'] is None else n['step'], []).append(n)
    columns = [(k, sorted(v, key=lambda n: (99 if n['group'] is None else n['group'], -n['influence']))) for k, v in sorted(columns.items())]
    for rows in (3, 4, 5):
        stacks = [(k, [v[i::p] for i in range(p)]) for k, v in columns for p in [-(-len(v) // rows)]]
        total = sum(len(p) for _, p in stacks)
        if total <= 8:
            break
    wide = min((x1 - x0) / total, 420)
    left = x0 + ((x1 - x0) - wide * total) / 2
    level = {}
    number = lambda v: [level.__setitem__(n['id'], (i + 0.5) / len(v)) for i, n in enumerate(v)]
    for _, v in columns:
        number(v)
    def near(n, of):
        r = [(of[t['b'] if t['a'] == n['id'] else t['a']], t['strength']) for t in net['ties'] if n['id'] in (t['a'], t['b'])]
        return sum(a * b for a, b in r) / sum(b for _, b in r) if r else of[n['id']]
    for _ in range(12):
        for _, v in columns:
            group = lambda n: np.mean([level[m['id']] for m in nodes if m['group'] == n['group']])
            v.sort(key=lambda n: 0.7 * near(n, level) + 0.3 * group(n))
            number(v)
    stacks = [(k, [v[i::len(p)] for i in range(len(p))]) for (k, v), (_, p) in zip(columns, stacks)]
    size = {}
    for n in nodes:
        f, rows, high = words_of(n, lang, wide - 22, 27)
        size[n['id']] = (max([f.getlength(r) for r in rows]) + 12, 2 * radius(n) + 8 + high * len(rows), f, rows, high)
    head, tall = 46, y1 - y0 - 46
    y = {i: l * tall for i, l in level.items()}
    boxes, areas = {}, []
    for turn in range(6):
        before = dict(y)
        for n in nodes:
            y[n['id']] = 0.8 * level[n['id']] * tall + 0.2 * near(n, before)
        for _, parts in stacks:
            for v in parts:
                room = max((tall - sum(size[n['id']][1] for n in v)) / max(len(v), 1), 6)
                gap, top = min(room * 0.85, 120), 0
                for n in v:
                    h = size[n['id']][1]
                    y[n['id']] = max(y[n['id']], top + h / 2)
                    top = y[n['id']] + h / 2 + gap
                low = tall
                for n in reversed(v):
                    h = size[n['id']][1]
                    y[n['id']] = min(y[n['id']], low - h / 2)
                    low = y[n['id']] - h / 2 - gap
    x = left
    for k, parts in stacks:
        areas.append(((x, y0, x + wide * len(parts), y1), w_('next', lang) if k == len(net['steps']) and any(n['kind'] == 'next' for v in parts for n in v) else net['steps'][k] if k < len(net['steps']) else '', k))
        for v in parts:
            for n in v:
                h = size[n['id']][1]
                boxes[n['id']] = (x + wide / 2, y0 + head + y[n['id']] - h / 2, h)
            x += wide
    return boxes, areas, size


def in_groups(net, box, lang):
    """What belongs together stands in one area that is named after its most influential member; the largest dot in its middle."""
    x0, y0, x1, y1 = box
    parts = {}
    for n in net['nodes']:
        parts.setdefault(99 if n['group'] is None else n['group'], []).append(n)
    parts = [(k, sorted(v, key=lambda n: -n['influence'])) for k, v in sorted(parts.items())]
    gap, best = 18, None
    for way in range(1 << (len(parts) - 1)):  # every way to break the areas into rows
        rows, row = [], []
        for i, p in enumerate(parts):
            row.append(p)
            if way >> i & 1 or i == len(parts) - 1:
                rows.append(row)
                row = []
        weigh = [sum(len(v) + 0.6 for _, v in r) for r in rows]
        places, y = [], y0
        for r, k in zip(rows, weigh):
            h, x = (y1 - y0 - gap * (len(rows) - 1)) * k / sum(weigh), x0
            for g, v in r:
                w = (x1 - x0 - gap * (len(r) - 1)) * (len(v) + 0.6) / k
                fits = max((min(w / c, (h - 40) / -(-len(v) // c) * 1.35), c) for c in range(1, len(v) + 1))
                places.append((g, v, (x, y, x + w, y + h), fits))
                x += w + gap
            y += h + gap
        worst = min(p[3][0] for p in places)
        if best is None or worst > best[0] + 1e-6:
            best = (worst, places)
    boxes, areas, size, at = {}, [], {}, {n['id']: n for n in net['nodes']}
    for g, v, (a, b, c, d), (_, cols) in best[1]:
        lines = -(-len(v) // cols)
        cw, ch = (c - a) / cols, (d - b - 40) / lines
        cells = sorted(((i, j) for j in range(lines) for i in range(cols)), key=lambda p: (abs(p[0] - (cols - 1) / 2) * cw + abs(p[1] - (lines - 1) / 2) * ch, p))
        areas.append(((a, b, c, d), w_('alone', lang) if g == 99 else at[net['groups'][g]]['name'][lang], g))
        for n, (i, j) in zip(v, cells):
            f, rows, high = words_of(n, lang, cw - 20, 25)
            while 2 * radius(n) + 8 + high * len(rows) > ch - 4 and high > 25:
                f, rows, high = words_of(n, lang, cw - 20, round(high / 1.24) - 1)
            r = min(radius(n), max((ch - 12 - high * len(rows)) / 2, 14))
            n['r'], h = r, 2 * r + 8 + high * len(rows)
            size[n['id']] = (max([f.getlength(t) for t in rows]) + 12, h, f, rows, high)
            last = len(v) - (lines - 1) * cols
            boxes[n['id']] = (a + (i + 0.5) * cw, b + 40 + (j + 0.5) * ch - h / 2, h)
    return boxes, areas, size


# ---------------------------------------------------------------- the picture

def glyph(d, kind, x, y, r, c):
    """What a dot stands for: lightning for an event, a person, a building, a pin, and # for the rest."""
    k = r * SS * 0.52
    p = lambda *q: [(x * SS + a * k, y * SS + b * k) for a, b in q]
    line = max(int(k * 0.17), 2)
    if kind == 'event':
        d.polygon(p((.18, -1), (-.62, .16), (-.06, .16), (-.2, 1), (.62, -.2), (.06, -.2)), fill=c)
    elif kind == 'person':
        d.ellipse(p((-.36, -.85), (.36, -.13)), outline=c, width=line)
        d.arc(p((-.75, .1), (.75, 1.6)), 180, 360, fill=c, width=line)
        d.line(p((-.75, .85), (.75, .85)), fill=c, width=line)
    elif kind == 'organization':
        d.rectangle(p((-.6, -.8), (.1, .8)), outline=c, width=line)
        d.rectangle(p((.1, -.2), (.7, .8)), outline=c, width=line)
        for b in (-.45, -.05, .35):
            d.line(p((-.38, b), (-.12, b)), fill=c, width=line)
    elif kind == 'place':
        d.arc(p((-.6, -.9), (.6, .3)), 150, 390, fill=c, width=line)
        d.line(p((-.52, .0), (0, .95), (.52, .0)), fill=c, width=line)
        d.ellipse(p((-.2, -.5), (.2, -.1)), outline=c, width=line)
    elif kind == 'next':
        d.line(p((-.7, 0), (.55, 0)), fill=c, width=line + 2)
        d.line(p((.1, -.5), (.65, 0), (.1, .5)), fill=c, width=line + 2, joint='curve')
    else:
        for a in (-.3, .3):
            d.line(p((a + .12, -.75), (a - .12, .75)), fill=c, width=line)
            d.line(p((-.75, a), (.75, a)), fill=c, width=line)


def curve(a, b, columns, others, off):
    (ax, ay), (bx, by) = a, b
    if columns and abs(bx - ax) > 60:
        p1, p2 = (ax + (bx - ax) / 2, ay + off), (bx - (bx - ax) / 2, by + off)
    else:
        nx_, ny = -(by - ay) * 0.22, (bx - ax) * 0.22
        k = 1 + off / 60
        p1, p2 = (ax + (bx - ax) / 3 + nx_ * k, ay + (by - ay) / 3 + ny * k), (bx - (bx - ax) / 3 + nx_ * k, by - (by - ay) / 3 + ny * k)
    t = np.linspace(0, 1, 61)[:, None]
    a, b, p1, p2 = map(np.array, (a, b, p1, p2))
    q = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * b
    hit = sum(bool(((q[:, 0] > l) & (q[:, 0] < r) & (q[:, 1] > u) & (q[:, 1] < v)).any()) + ((q[:, 0] > l) & (q[:, 0] < r) & (q[:, 1] > u) & (q[:, 1] < v)).mean() for l, u, r, v in others)
    return q, hit


@functools.lru_cache(None)
def ground(size):
    im = Image.new('RGB', (size[0] * SS, size[1] * SS), DARK)
    glow = Image.new('L', (size[0] // 8, size[1] // 8), 0)
    ImageDraw.Draw(glow).ellipse([size[0] * .015, size[1] * .01, size[0] * .11, size[1] * .115], fill=70)
    im.paste((22, 46, 84), mask=glow.filter(ImageFilter.GaussianBlur(26)).resize(im.size))
    d = ImageDraw.Draw(im)
    for x in range(0, im.width, 96 * SS):
        d.line([(x, 0), (x, im.height)], fill=(14, 28, 48), width=1)
    for y in range(0, im.height, 96 * SS):
        d.line([(0, y), (im.width, y)], fill=(14, 28, 48), width=1)
    return im


def picture(size, kind, net, lang, upto=None):
    """One drawing. upto: only the steps of time, or the groups, up to this one, for the film in which it grows."""
    x0, y0, x1, y1 = area(size)
    columns = kind == 'time'
    boxes, areas, words = (in_columns if columns else in_groups)(net, (x0 - 30, y0 + 48, x1 + 30, y1), lang)
    steps, at = len(net['steps']), {n['id']: n for n in net['nodes']}
    place = lambda n: (99 if n['step'] is None else n['step']) if columns else 99 if n['group'] is None else n['group']
    seen = lambda n: upto is None or place(n) <= upto
    tint = lambda n: NEXT if n['kind'] == 'next' else colour(n['step'], steps) if columns else colour(n['group'], max(len(net['groups']), 2))
    r = {n['id']: n.get('r') or radius(n) for n in net['nodes']}
    mid = {i: (b[0], b[1] + r[i]) for i, b in boxes.items()}
    full = {i: (b[0] - max(words[i][0] / 2, r[i]) - 2, b[1] - 3, b[0] + max(words[i][0] / 2, r[i]) + 2, b[1] + b[2] + 3) for i, b in boxes.items()}
    im = ground(size).copy()
    d = ImageDraw.Draw(im, 'RGBA')
    S = lambda *v: [q * SS for q in v]
    big = lambda s, bold=False: font(s * SS, bold)
    for n, (b, text, k) in enumerate(areas):
        if upto is not None and k > upto:
            continue
        future = columns and k == steps
        if columns:
            if future or n % 2 == 0:
                d.rectangle(S(*b), fill=(*(NEXT if future else GUIDE), 26 if future else 14))
        else:
            d.rounded_rectangle(S(*b), 18 * SS, fill=(*GUIDE, 20), outline=(*GUIDE, 110), width=SS)
        f = 27
        while font(f, True).getlength(text) > b[2] - b[0] - 12 and f > 17:
            f -= 1
        two = columns and ' – ' in text and f < 21
        for j, row in enumerate(text.replace(' – ', ' –\n').split('\n') if two else [text]):
            d.text(((b[0] + b[2]) / 2 * SS, (b[1] + 5 + j * 22) * SS), row, font=big(20 if two else f, True), fill=(*(NEXT if future else (0x9C, 0xC8, 0xFF)), 255), anchor='ma')
    # lines: first their light, then themselves
    light, taken, notes = Image.new('RGBA', (im.width // 4, im.height // 4)), [list(b) for i, b in full.items()], []
    dl, top = ImageDraw.Draw(light), max((t['strength'] for t in net['ties']), default=1)
    ways = []
    for t in sorted(net['ties'], key=lambda t: t['strength']):
        a, b = at[t['a']], at[t['b']]
        if not (seen(a) and seen(b)):
            continue
        others = [full[i] for i in full if i not in (a['id'], b['id'])] + ([] if columns else [((q[0] + q[2]) / 2 - 90, q[1], (q[0] + q[2]) / 2 + 90, q[1] + 42) for q, _, _ in areas])
        high, low = y0 + 48 + 54, y1 + 20  # below the dates, above the subtitles
        ways_ = (curve(mid[a['id']], mid[b['id']], columns, others, off) + (abs(off),) for off in ((0, 60, -60, 120, -120, 190, -190, 260, -260, 340, -340) if columns else (0, -60, -120, -30, -90, 40, -180)))
        q = min(ways_, key=lambda c: c[1] * 6 + c[2] / 110 + (((c[0][:, 1] < high) | (c[0][:, 1] > low)).any() * 14 if columns else 0))[0]
        if columns:
            q[:, 1] = q[:, 1].clip(high, low)
        inside = lambda p, i: math.hypot(p[0] - mid[i][0], p[1] - mid[i][1]) < r[i] + 5 or (p[1] > mid[i][1] + r[i] and full[i][0] < p[0] < full[i][2] and p[1] < full[i][3])
        s = next((k for k in range(len(q)) if not inside(q[k], a['id'])), 0)
        e = next((k for k in range(len(q) - 1, 0, -1) if not inside(q[k], b['id'])), len(q) - 1)
        if e - s < 4:
            continue
        wide = 2.2 + 6.5 * math.log1p(t['strength']) / math.log1p(top) if t['plain'] else min(2.4 + 1.5 * (t['strength'] - 1), 9)
        if t['plain'] and a['group'] != b['group']:
            wide = min(wide, 3)  # a tie to another group is there, but it does not cover the group
        ways.append((q[s:e + 1], tint(a), tint(b), wide, t, a, b))
    for q, ca, cb, wide, t, a, b in ways:
        for k in range(len(q) - 1):
            dl.line([tuple(q[k] * SS / 4), tuple(q[k + 1] * SS / 4)], fill=(*mix(ca, cb, k / len(q)), 90), width=max(int(wide * SS * 2.4 / 4), 2))
    light = light.filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BICUBIC)
    im.paste(light, mask=light.getchannel('A'))
    d = ImageDraw.Draw(im, 'RGBA')
    for q, ca, cb, wide, t, a, b in ways:
        head, future = 13 + wide * 1.8, b['kind'] == 'next'
        ends = [] if t['plain'] else [(q, cb)] + ([(q[::-1], ca)] if t['both'] else [])
        stop = len(q) - 1
        while ends and stop > 2 and np.hypot(*(q[stop] - q[-1])) < head * 0.8:
            stop -= 1
        for k in range(stop):
            if not future or k % 4 < 2:
                d.line([tuple(q[k] * SS), tuple(q[k + 1] * SS)], fill=(*mix(ca, cb, k / len(q)), 150 if t['plain'] else 235), width=round(wide * SS), joint='curve')
        for p, c in ends:
            k = next((k for k in range(len(p) - 1, 0, -1) if np.hypot(*(p[k] - p[-1])) >= head), 0)
            v = (p[-1] - p[k]) / max(np.hypot(*(p[-1] - p[k])), 1e-6)
            back, side = p[-1] - v * head, np.array([-v[1], v[0]]) * head * 0.46
            d.polygon([tuple(p[-1] * SS), tuple((back + side) * SS), tuple((back - side) * SS)], fill=(*c, 255))
        if t['label']:
            notes.append((q, t['label'][lang]))
    halo = Image.new('RGBA', (im.width // 4, im.height // 4))
    dh = ImageDraw.Draw(halo)
    for n in net['nodes']:
        if seen(n):
            (x, y), k = mid[n['id']], r[n['id']] * 1.7
            dh.ellipse([v * SS / 4 for v in (x - k, y - k, x + k, y + k)], fill=(*tint(n), 95))
    halo = halo.filter(ImageFilter.GaussianBlur(9)).resize(im.size)
    im.paste(halo, mask=halo.getchannel('A'))
    d = ImageDraw.Draw(im, 'RGBA')
    for n in net['nodes']:
        if not seen(n):
            continue
        (x, y), k, c, (wide, h, f, rows, high) = mid[n['id']], r[n['id']], tint(n), words[n['id']]
        filled = n['kind'] == 'event'
        if filled:
            for j in range(12, 0, -1):
                p = j / 12
                d.ellipse(S(x - k * p - (1 - p) * k * .2, y - k * p - (1 - p) * k * .3, x + k * p - (1 - p) * k * .2, y + k * p - (1 - p) * k * .3), fill=(*mix(mix(c, (255, 255, 255), .5), mix(c, DARK, .12), p), 255))
            d.ellipse(S(x - k, y - k, x + k, y + k), outline=(*mix(c, (255, 255, 255), .5), 255), width=2 * SS)
        else:
            d.ellipse(S(x - k, y - k, x + k, y + k), fill=(*mix(DARK, c, .18), 255), outline=(*c, 255), width=3 * SS)
        glyph(d, n['kind'], x, y, k, DARK if filled else c)
        d.rounded_rectangle(S(x - wide / 2, y + k + 4, x + wide / 2, y + k + 8 + high * len(rows)), 6 * SS, fill=(*DARK, 205))
        bold = n['kind'] in ('event', 'next')
        for j, row in enumerate(rows):
            d.text((x * SS, (y + k + 5 + j * high) * SS), row, font=big(f.size, bold), fill='white' if bold else (0xD6, 0xE4, 0xF5), anchor='ma')
    for q, text in notes:  # words on a line cover nothing; where the line has no room they stand close to it, then smaller
        def room():
            for size, away in ((22, (0,)), (22, (-26, 26, -44, 44)), (19, (0, -24, 24, -42, 42, -62, 62)), (17, (0, -22, 22, -40, 40, -60, 60, -80, 80))):
                f = font(size, True)
                w, h = f.getlength(text) + 14, size + 10
                for dy in away:
                    for p in (.5, .42, .58, .34, .66, .26, .74, .18, .82):
                        x, y = q[int(p * (len(q) - 1))] + np.array([0, dy])
                        b = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
                        if y0 + 84 < b[1] and b[3] < y1 and not any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in taken):
                            return size, x, y, b
        if found := room():
            big_as, x, y, b = found
            taken.append(b)
            d.rounded_rectangle(S(*b), 6 * SS, fill=(4, 9, 18, 235))
            d.text((x * SS, (y - 1) * SS), text, font=big(big_as, True), fill='white', anchor='mm')
    # what it means
    d.text(S(x0 - 24, y0 - 2), w_(kind, lang), font=big(30, True), fill=(0x9C, 0xC8, 0xFF))
    x, y, f = x0 - 24 + font(30, True).getlength(w_(kind, lang)) + 40, y0 + 6, big(22)
    def say(text, gap=34):
        nonlocal x
        d.text((x * SS, y * SS), text, font=f, fill=(0xB9, 0xCB, 0xE0))
        x += font(22).getlength(text) + gap
    if columns:
        say(w_('early', lang), 10)
        for k in range(110):
            d.line(S(x + k, y + 10, x + k, y + 19), fill=(*colour(k / 109 * 4, 5), 255), width=SS)
        x += 120
        say(w_('late', lang))
    say(w_('size', lang)), say(w_('wide', lang))
    return im.resize(size, Image.LANCZOS)


def frames(size, kind, net, lang, seconds, fps=25):
    """The network as it grows: one step of time after the other, or one group after the other. Then it stands."""
    order = sorted({(99 if n['step'] is None else n['step']) if kind == 'time' else 99 if n['group'] is None else n['group'] for n in net['nodes']})
    total = max(round(seconds * fps), 1)
    each = max(min(int(total * 0.6 / len(order)), int(1.3 * fps)), 1)
    fade, old = max(min(each // 2, 10), 1), None
    for k, upto in enumerate(order):
        new = picture(size, kind, net, lang, upto)
        for n in range(each if k < len(order) - 1 else max(total - each * (len(order) - 1), 0)):
            yield Image.blend(old, new, (n + 1) / fade) if old is not None and n < fade else new
        old = new
