"""Shared look of all teaching pictures: figures of a remote-sensing paper on deep navy, with a few science-fiction marks.

Rules
- Colours: INK text · MUTED axes, grid, notes · COOL old / before / baseline · WARM new / problem / look here.
  Continuous data uses RAMP (cividis). Never tell two things apart by colour only: also change the marker, line or label.
- Sizes: TITLE 40, BODY 32, LABEL 26, NOTE 22. Nothing below 20.
- Every figure: backdrop(), heading('(a)', …), axis names with units, legend if two series, note(…).
- One science-fiction mark per screen: target_frame, scan_line, orbit_arc or layers. Never on top of data for long.
- Parts that contain a picture (globe, city_map) are Group, not VGroup: use Group(...) and FadeIn/FadeOut on them."""
from stage import *

BACKGROUND = '#07121F'
INK, MUTED, COOL, WARM = '#EEF5FA', '#93A9BC', '#5BB8F0', '#FFB14A'
RAMP = ['#00224E', '#35456C', '#666970', '#948E77', '#C8B866', '#FEE838']      # cividis, dark = low
TITLE, BODY, LABEL, NOTE = 40, 32, 26, 22
SIMULATED = 'Teaching example, simulated data'
ILLUSTRATION = 'Illustration'
NOTE_Y = -2.72                                                                 # centre line of the note
SITE = dict(lon=(-102.25, -101.75), lat=(-31.50, -31.20))                      # Port Solvane is fictional: open ocean


# ------------------------------------------------ text

def words(text, size=BODY, color=INK, bold=False, **kw):
    return Text(text, font=FONT, font_size=size, color=color, weight=BOLD if bold else NORMAL, **kw)


def seat(text, y, size=None):
    """Put a one-line text so that its capitals are centred on y. Letters like g and p then do not lift the line."""
    chars, size = [c for c in text.original_text if not c.isspace()], size or text.font_size
    if '\n' not in text.original_text and len(chars) == len(text.submobjects):
        for c, m in zip(chars, text.submobjects):
            if c.isalnum() and c not in 'gjpqyQJ':
                return text.shift(UP * (y - 0.0051 * size - m.get_bottom()[1]))
    return text.set_y(y)


def fit(mob, width):
    """Shrink to a width if needed. The preview reports letters that become too small."""
    return mob.scale_to_fit_width(width) if mob.width > width else mob


def backdrop():
    """Fine grid behind everything. Add it first, without animation."""
    kw = dict(stroke_width=1, stroke_color=MUTED, stroke_opacity=0.10)
    return VGroup(*(Line([x, -4, 0], [x, 4, 0], **kw) for x in np.arange(-7, 7.1, 1)),
                  *(Line([-7.12, y, 0], [7.12, y, 0], **kw) for y in np.arange(-4, 4.1, 1))).set_z_index(-10)


def heading(tag, text):
    """Panel letter and short title, top left: heading('(a)', 'Station record'). tag may be ''."""
    parts = ([words(tag, TITLE, COOL, True)] if tag else []) + [words(text, TITLE, INK, True)]
    row = VGroup(*parts).arrange(RIGHT, buff=0.25)
    fit(row, 12.8).move_to([LEFT_EDGE + 0.2, 3.32, 0], aligned_edge=LEFT)
    for t in row:
        seat(t, 3.32)
    return row


def note(text=SIMULATED):
    """Short source note, bottom left."""
    return words(text, NOTE, MUTED).move_to([LEFT_EDGE + 0.2, NOTE_Y, 0], aligned_edge=LEFT)


def plate_label(text, size=LABEL, color=INK):
    """Text on a dark plate, for labels on maps."""
    t = words(text, size, color)
    box = SurroundingRectangle(t, buff=0.1, stroke_width=0, fill_color=BACKGROUND, fill_opacity=0.82, corner_radius=0.05)
    return VGroup(box, t)


def callout(text, target, direction=UP, length=0.9, color=WARM, size=LABEL):
    """A label with an arrow to a point or an object."""
    p = target.get_critical_point(direction) if isinstance(target, Mobject) else np.array(target, dtype=float)
    d = np.array(direction, dtype=float) / np.linalg.norm(direction)
    arrow = Arrow(p + d * length, p + d * 0.1, buff=0, color=color, stroke_width=4, max_tip_length_to_length_ratio=0.3)
    return VGroup(arrow, words(text, size, color).next_to(p + d * length, direction, buff=0.12))


def formula(text, colors=None, size=44):
    """One line of plain-text mathematics; colors = {'gap': WARM}."""
    return words(text, size, INK, t2c=colors or {})


def term(word, meaning, size=BODY):
    """First use of a term: the word, then a plain explanation (use \\n for a second line)."""
    a, b = words(word, TITLE, COOL, True), words(meaning, size, INK, line_spacing=0.9)
    text = VGroup(a, b).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
    bar = Line(UP, DOWN, color=COOL, stroke_width=5).scale_to_fit_height(text.height + 0.2).next_to(text, LEFT, buff=0.3)
    return VGroup(bar, text)


# ------------------------------------------------ figures

class Figure(VGroup):
    """Axes of a paper figure. f = Figure((0, 30, 5), (22, 26, 1), xlabel='Year of record', ylabel='Daily maximum (°C)')
    f.axes.c2p(x, y); f.line(xs, ys, COOL); f.dots(xs, ys, WARM, 'square'); f.level(0)."""

    def __init__(self, x, y, width=11.0, height=4.2, xlabel='', ylabel='', xtext=None, ytext=None, center=(0.55, 0.50)):
        super().__init__()
        self.axes = Axes(x_range=list(x), y_range=list(y), x_length=width, y_length=height, tips=False,
                         axis_config=dict(color=MUTED, stroke_width=2.5, tick_size=0.07, include_numbers=False))
        self.axes.move_to([*center, 0])
        c, (x0, x1, dx), (y0, y1, dy) = self.axes.c2p, x, y
        xs, ys = np.arange(x0, x1 + dx / 1e3, dx), np.arange(y0, y1 + dy / 1e3, dy)
        kw = dict(stroke_width=1.2, color=MUTED, stroke_opacity=0.22)
        self.grid = VGroup(*(Line(c(v, y0), c(v, y1), **kw) for v in xs[1:]), *(Line(c(x0, v), c(x1, v), **kw) for v in ys[1:]))
        show = lambda v: f'{v:g}'.replace('-', '−')
        self.ticks = VGroup(*(words((xtext or show)(v), NOTE, MUTED).next_to(c(v, y0), DOWN, buff=0.16) for v in xs),
                            *(words((ytext or show)(v), NOTE, MUTED).next_to(c(x0, v), LEFT, buff=0.16) for v in ys))
        self.names = VGroup()
        if xlabel:
            self.names.add(words(xlabel, LABEL, INK).next_to(c((x0 + x1) / 2, y0), DOWN, buff=0.52))
        if ylabel:
            t = words(ylabel, LABEL, INK).rotate(PI / 2)
            self.names.add(t.next_to(VGroup(self.axes, self.ticks), LEFT, buff=0.16).set_y(self.axes.get_y()))
        self.add(self.grid, self.axes, self.ticks, self.names)

    def line(self, xs, ys, color=COOL, width=4, dashed=False):
        m = VMobject(color=color, stroke_width=width).set_points_as_corners([self.axes.c2p(a, b) for a, b in zip(xs, ys)])
        return DashedVMobject(m, num_dashes=40) if dashed else m

    def dots(self, xs, ys, color=COOL, marker='circle', size=0.085):
        return VGroup(*(mark(marker, color, size).move_to(self.axes.c2p(a, b)) for a, b in zip(xs, ys)))

    def level(self, y, color=INK, dashed=True):
        x0, x1 = self.axes.x_range[:2]
        a, b = self.axes.c2p(x0, y), self.axes.c2p(x1, y)
        return DashedLine(a, b, color=color, stroke_width=3, dash_length=0.14) if dashed else Line(a, b, color=color, stroke_width=3)

    def band(self, xs, low, high, color=COOL):
        """Confidence interval."""
        pts = [self.axes.c2p(a, b) for a, b in zip(xs, low)] + [self.axes.c2p(a, b) for a, b in zip(xs[::-1], high[::-1])]
        return Polygon(*pts, stroke_width=0, fill_color=color, fill_opacity=0.25)

    def span(self, x0, x1, color=WARM):
        """Shaded period."""
        y0, y1 = self.axes.y_range[:2]
        return Polygon(*(self.axes.c2p(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))), stroke_width=0, fill_color=color, fill_opacity=0.16)


def mark(kind='circle', color=COOL, size=0.085):
    if kind == 'square':
        return Square(size * 1.9, color=color, fill_opacity=1, stroke_width=0)
    if kind == 'triangle':
        return Triangle(color=color, fill_opacity=1, stroke_width=0).scale_to_fit_height(size * 2.3)
    if kind == 'ring':
        return Circle(size, color=color, stroke_width=3)
    return Dot(radius=size, color=color)


def legend(items, size=LABEL):
    """legend([('Old thermometer', COOL, 'circle'), ('New thermometer', WARM, 'square')])"""
    rows = [VGroup(VGroup(Line(LEFT * 0.28, RIGHT * 0.28, color=c, stroke_width=4), mark(m, c, 0.1)), words(t, size, INK)).arrange(RIGHT, buff=0.2) for t, c, m in items]
    return VGroup(*rows).arrange(DOWN, buff=0.16, aligned_edge=LEFT)


def colorbar(label, ticks, height=3.6, colors=RAMP):
    """Vertical colour bar; ticks from low to high at equal steps."""
    n, h = 60, height / 60
    shades = color_gradient(colors, n)
    bar = VGroup(*(Rectangle(width=0.3, height=h, stroke_width=1.5, stroke_color=s, fill_opacity=1, fill_color=s).move_to(UP * (i - (n - 1) / 2) * h) for i, s in enumerate(shades)))
    edge = Rectangle(width=0.3, height=height, color=MUTED, stroke_width=1.5)
    text = VGroup(*(words(str(t), NOTE, MUTED).next_to([0.15, height * (i / (len(ticks) - 1) - 0.5), 0], RIGHT, buff=0.14) for i, t in enumerate(ticks)))
    name = words(label, NOTE, INK).next_to(edge, UP, buff=0.22).align_to(edge, LEFT)
    return VGroup(bar, edge, text, name)


# ------------------------------------------------ Earth and city (drawn by the program, always with note('Illustration'))

def _noise(x, y, seed, n=14, scale=1.0):
    r = np.random.default_rng(seed)
    out = np.zeros_like(x)
    for k in range(n):
        f, a, p = scale * (1 + k * 0.7), r.uniform(0, 2 * np.pi), r.uniform(0, 2 * np.pi)
        out += np.sin(f * (np.cos(a) * x + np.sin(a) * y) + p) / (1 + k * 0.55)
    return out


def globe(size=5.6, pixels=900):
    """A simple Earth with invented continents; the fictional site is at the centre."""
    a = np.linspace(-1.06, 1.06, pixels)
    x, y = np.meshgrid(a, -a)
    r2 = x ** 2 + y ** 2
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    lat = np.arcsin(np.clip(y * np.cos(0.45) + z * np.sin(0.45), -1, 1))
    lon = np.arctan2(x, z * np.cos(0.45) - y * np.sin(0.45))
    land = _noise(x * 1.3 + z, y * 1.3 - 0.6 * z, 11, scale=1.7) + 2.6 * np.exp(-((x - 0.12) ** 2 + y ** 2) / 0.05) - 0.55
    cloud = np.clip(_noise(x * 2 + z, y * 3.4, 5, 18, 2.2) - 0.7, 0, 1.6) / 1.6
    sea, soil = np.array([16, 62, 104]), np.array([96, 124, 126])
    m = 1 / (1 + np.exp(-land * 14))[..., None]
    rgb = sea * (1 - m) + soil * m
    lines = np.minimum(np.abs(np.sin(lat * 6)), np.abs(np.sin(lon * 6)) * np.cos(lat)) < 0.022
    rgb = np.where(lines[..., None], rgb * 0.75 + 45, rgb)
    rgb = rgb * (1 - 0.55 * cloud[..., None]) + 235 * 0.55 * cloud[..., None]
    light = np.clip(0.35 + 0.8 * (-0.45 * x + 0.4 * y + 0.75 * z), 0.16, 1.1)[..., None]
    rim = np.clip((r2 - 0.72) / 0.28, 0, 1)[..., None] ** 2
    rgb = rgb * light * (1 - 0.5 * rim) + np.array([91, 184, 240]) * 0.6 * rim
    r = np.sqrt(r2)
    alpha = np.where(r <= 1, 1.0, np.clip(1 - (r - 1) / 0.055, 0, 1) ** 2 * 0.5)
    rgb = np.where((r > 1)[..., None], np.array([91, 184, 240]), rgb)
    return ImageMobject(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)).scale_to_fit_height(size)


class CityMap(Group):
    """Port Solvane and its surroundings: frame, graticule, scale bar, north arrow, elevation colours, city, station.
    m.point(lon, lat); m.station is the marker, m.labels the names, m.bar the colour bar."""

    def __init__(self, height=5.3, center=(-0.75, 0.2), names=True, bar=True):
        super().__init__()
        (w, e), (s, n) = SITE['lon'], SITE['lat']
        km = 111.2 * np.cos(np.radians((s + n) / 2))                            # one degree of longitude
        width = height * (e - w) * km / ((n - s) * 111.2)
        self.box = (center[0] - width / 2, center[1] - height / 2, width, height)
        px, py = 1000, int(1000 * height / width)
        u, v = np.meshgrid(np.linspace(0, 1, px), np.linspace(1, 0, py))
        inland = u - self._coast(v) + 0.012 * _noise(u * 9, v * 9, 3, 10, 2.0)
        hills = 0.80 + 0.13 * _noise(u * 2.2, v * 2.2, 8, 7, 1.6)
        elev = np.clip(600 * (1 - np.exp(-np.clip(u - self._coast(v), 0, 1) / 0.42)) * hills, 0, 600)
        stops = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in RAMP], dtype=float)
        k = 0.16 + 0.84 * elev / 600
        rgb = np.dstack([np.interp(k, np.linspace(0, 1, len(RAMP)), stops[:, i]) for i in range(3)])
        slope = np.gradient(elev, axis=1) - np.gradient(elev, axis=0)
        rgb = np.clip(rgb * (1 + np.clip(slope * 0.05, -0.28, 0.28))[..., None], 0, 255)
        depth = np.clip(-inland / 0.4, 0, 1)[..., None]
        rgb = np.where((inland > 0)[..., None], rgb, np.array([20, 58, 92]) * (1 - depth) + np.array([9, 28, 48]) * depth)
        rgb = np.where((np.abs(inland) < 0.0028)[..., None], np.array([238, 245, 250]), rgb)
        self.picture = ImageMobject(np.dstack([rgb, np.full(rgb.shape[:2], 255)]).astype(np.uint8)).stretch_to_fit_width(width).stretch_to_fit_height(height).move_to([*center, 0])
        frame = Rectangle(width=width, height=height, color=MUTED, stroke_width=2.5).move_to([*center, 0])
        p, g = self.point, dict(color=INK, stroke_width=1, stroke_opacity=0.22)
        lons, lats = np.arange(w + 0.05, e, 0.2), np.arange(s + 0.1, n, 0.1)
        lines = VGroup(*(Line(p(a, s), p(a, n), **g) for a in lons), *(Line(p(w, b), p(e, b), **g) for b in lats))
        ticks = VGroup(*(words(f'{-a:.1f}°W', NOTE, MUTED).next_to(p(a, s), DOWN, buff=0.12) for a in lons),
                       *(words(f'{-b:.1f}°S', NOTE, MUTED).next_to(p(w, b), LEFT, buff=0.12) for b in lats))
        r, blocks = np.random.default_rng(4), VGroup()
        for i in range(17):
            for j in range(15):
                a, b = 0.36 + i * 0.0155, 0.33 + j * 0.0225
                far = ((a - 0.485) / 0.125) ** 2 + ((b - 0.49) / 0.165) ** 2
                if far + r.uniform(0, 0.5) < 1.05 and a - self._coast(b) > 0.03:
                    blocks.add(Rectangle(width=0.085 * r.uniform(0.7, 1), height=0.085 * r.uniform(0.7, 1), stroke_width=0, fill_color=INK, fill_opacity=0.8).move_to(self._uv(a, b)))
        self.city = blocks
        self.station = VGroup(Triangle(color=BACKGROUND, fill_color=WARM, fill_opacity=1, stroke_width=3).scale_to_fit_height(0.36)).move_to(self._uv(0.66, 0.40))
        self.labels = VGroup(plate_label('Port Solvane').next_to(self._uv(0.33, 0.70), LEFT, buff=0), plate_label('Weather station', color=WARM).next_to(self.station, DOWN, buff=0.3))
        x0, y0 = self._uv(0.045, 0.075)[:2]
        ten = 10 / ((e - w) * km) * width
        bar_km = VGroup(Rectangle(width=ten / 2, height=0.1, stroke_color=INK, stroke_width=2, fill_color=INK, fill_opacity=1).move_to([x0, y0, 0], aligned_edge=LEFT),
                        Rectangle(width=ten / 2, height=0.1, stroke_color=INK, stroke_width=2, fill_color=BACKGROUND, fill_opacity=1).move_to([x0 + ten / 2, y0, 0], aligned_edge=LEFT))
        bar_km.add(words('0', NOTE).next_to([x0, y0, 0], UP, buff=0.14), words('10 km', NOTE).next_to([x0 + ten, y0, 0], UP, buff=0.14))
        arrow = VGroup(Polygon([0, 0.36, 0], [-0.16, -0.16, 0], [0, -0.04, 0], [0.16, -0.16, 0], color=INK, fill_opacity=1, stroke_width=0), words('N', LABEL, INK, True).move_to([0, 0.6, 0])).move_to(self._uv(0.075, 0.87))
        self.add(self.picture, lines, frame, ticks, blocks, bar_km, arrow, self.station)
        if names:
            self.add(self.labels)
        self.bar = colorbar('Elevation (m)', [0, 200, 400, 600], 3.4, self._shades()).next_to(frame, RIGHT, buff=0.45)
        if bar:
            self.add(self.bar)

    @staticmethod
    def _coast(v):
        return 0.36 + 0.07 * np.sin(5.2 * v + 0.6) - 0.05 * np.exp(-((v - 0.2) / 0.10) ** 2)

    @staticmethod
    def _shades():
        """The colours that the land really uses (the darkest end of RAMP would vanish in the sea)."""
        full = color_gradient(RAMP, 101)
        return [full[int(16 + 84 * i / 10)] for i in range(11)]

    def _uv(self, u, v):
        x, y, w, h = self.box
        return np.array([x + u * w, y + v * h, 0])

    def point(self, lon, lat):
        (w, e), (s, n) = SITE['lon'], SITE['lat']
        return self._uv((lon - w) / (e - w), (lat - s) / (n - s))


def city_map(**kw):
    return CityMap(**kw)


def earth_zoom(shot, run_time=3.0, tag='(a)', text='Study area'):
    """Opening of every episode: Earth -> city, under 5 seconds. Returns Group(heading, map, note) that is now on the screen."""
    earth, m = globe(), city_map()
    lock = target_frame(Square(0.9))
    source, head = note(ILLUSTRATION), heading(tag, text)
    rest = Group(*[x for x in m.submobjects if x is not m.picture])
    small = m.picture.copy().scale(0.30).move_to(ORIGIN)
    shot.add(earth, source)
    shot.play(FadeIn(lock, scale=2.2), run_time=run_time * 0.20)
    shot.play(earth.animate.scale(3.6), lock.animate.scale(2.6), run_time=run_time * 0.30, rate_func=rate_functions.ease_in_quad)
    shot.play(earth.animate.scale(1.7), FadeIn(small, scale=0.6), run_time=run_time * 0.12, rate_func=linear)
    shot.play(earth.animate.scale(1.6).set_opacity(0), Transform(small, m.picture), FadeOut(lock, scale=2.6), run_time=run_time * 0.20, rate_func=rate_functions.ease_out_quad)
    shot.remove(earth, small, lock)
    shot.add(m.picture)
    shot.play(FadeIn(rest), FadeIn(head), run_time=run_time * 0.18)
    return Group(head, m, source)


# ------------------------------------------------ science-fiction marks (one per screen)

def target_frame(mob, color=WARM, buff=0.15, arm=0.28):
    """Four corner brackets around an object."""
    w, h, c = mob.width / 2 + buff, mob.height / 2 + buff, mob.get_center()
    arm = min(arm, w * 0.7, h * 0.7)
    out = VGroup()
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = c + np.array([sx * w, sy * h, 0])
            out.add(VMobject(color=color, stroke_width=4).set_points_as_corners([p - [sx * arm, 0, 0], p, p - [0, sy * arm, 0]]))
    return out


def scan_reveal(figure, *series, run_time=2.0):
    """A scan line that draws the series of a Figure from left to right: self.play(scan_reveal(f, line, dots, run_time=…)).
    Each part appears when the line reaches it. The line removes itself."""
    a = figure.axes
    (x0, x1), (y0, y1) = a.x_range[:2], a.y_range[:2]
    left, right = a.c2p(x0, y0)[0], a.c2p(x1, y0)[0]
    beam = Line(a.c2p(x0, y0), a.c2p(x0, y1), color=INK, stroke_width=3, stroke_opacity=0.9)
    steps = [beam.animate(run_time=run_time, rate_func=linear, remover=True).shift(RIGHT * (right - left))]
    for m in series:
        for part in (m.submobjects or [m]):
            t0 = np.clip((part.get_left()[0] - left) / (right - left), 0, 1) * run_time
            t1 = np.clip((part.get_right()[0] - left) / (right - left), 0, 1) * run_time
            grow = Create(part, run_time=max(t1 - t0, 0.12), rate_func=linear) if part.width > 0.5 else FadeIn(part, run_time=0.12)
            steps.append(Succession(Wait(max(t0, 0.02)), grow))
    return AnimationGroup(*steps)


def orbit_arc(width=15, y=-0.4, color=COOL):
    """A thin orbit with a small satellite dot, for a transition. Animate with Create, then FadeOut."""
    arc = Arc(radius=width, start_angle=PI * 0.66, angle=-PI * 0.32, color=color, stroke_width=2.5).move_to([0, y, 0])
    return VGroup(arc, Dot(arc.point_from_proportion(0.62), radius=0.09, color=INK))


def layers(names, width=5.2):
    """Tilted sheets, one above the other, with names on the right. Show with LaggedStart(*(FadeIn(x, shift=UP*0.3) for x in …))."""
    out = VGroup()
    for i, name in enumerate(names):
        y = i * 1.05
        sheet = Polygon([-width / 2, y, 0], [width / 2 - 1, y, 0], [width / 2, y + 0.75, 0], [-width / 2 + 1, y + 0.75, 0], color=COOL, stroke_width=2.5, fill_color=COOL, fill_opacity=0.14)
        out.add(VGroup(sheet, words(name, BODY).next_to([width / 2 + 0.2, y + 0.38, 0], RIGHT, buff=0.1)))
    return out.move_to([0, 0.2, 0])


# ------------------------------------------------ files, code, tables, steps

def box(width, height, color=MUTED, fill=0.08):
    return RoundedRectangle(width=width, height=height, corner_radius=0.12, color=color, stroke_width=2.5, fill_color=color, fill_opacity=fill)


def file_card(name, lines=(), color=COOL, width=None, size=26):
    """A file: name in the bar, a few short lines below. The usual way to show the file of the episode."""
    head = Text(name, font=MONO, font_size=28, color=INK, weight=BOLD)
    body = VGroup(*(Text(t, font=MONO, font_size=size, color=INK) for t in lines)).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
    w = width or max(head.width, body.width if lines else 0) + 0.8
    h = 0.75 + (body.height + 0.6 if lines else 0)
    outer = box(w, h, color)
    bar = Rectangle(width=w, height=0.7, stroke_width=0, fill_color=color, fill_opacity=0.28).align_to(outer, UP)
    head.move_to(bar).align_to(outer, LEFT).shift(RIGHT * 0.35)
    if lines:
        body.next_to(bar, DOWN, buff=0.28).align_to(head, LEFT)
    return VGroup(outer, bar, head, body)


def code(lines, highlight=(), size=26):
    """Program lines with numbers; highlight = numbers of the lines to mark (from 1)."""
    rows, step = VGroup(), Text('0' * 20, font=MONO, font_size=size).width / 19.9
    for i, t in enumerate(lines, 1):
        y, k = -i * size * 0.0195, len(t) - len(t.lstrip())
        n = seat(Text(str(i), font=MONO, font_size=size, color=MUTED).move_to([0, y, 0], aligned_edge=RIGHT), y)
        row = VGroup(n)
        if t.strip():
            row.add(seat(Text(t.strip(), font=MONO, font_size=size, color=WARM if i in highlight else INK).move_to([0.4 + k * step, y, 0], aligned_edge=LEFT), y))
        rows.add(row)
    back = box(rows.width + 0.8, rows.height + 0.6).move_to(rows)
    return VGroup(back, rows)


def path(text, size=30):
    """A repository path or web address."""
    t = Text(text, font=MONO, font_size=size, color=INK)
    return VGroup(box(t.width + 0.6, t.height + 0.4, COOL).move_to(t), t)


def table(rows, widths, size=26, row_height=0.78):
    """rows[0] is the head. Cells are short strings; \\n makes a second line."""
    out, total = VGroup(), sum(widths)
    for i, row in enumerate(rows):
        line, x, y = VGroup(), -total / 2, -i * row_height
        for cell, w in zip(row, widths):
            line.add(seat(fit(words(cell, size, COOL if i == 0 else INK, i == 0, line_spacing=0.75), w - 0.3).move_to([x + 0.15, y, 0], aligned_edge=LEFT), y))
            x += w
        rule = Line([-total / 2, y - row_height / 2, 0], [total / 2, y - row_height / 2, 0], color=MUTED, stroke_width=3 if i == 0 else 1.2, stroke_opacity=1 if i == 0 else 0.5)
        out.add(VGroup(line, rule))
    return out.move_to([0, 0.2, 0])


def tick(ok=True, size=0.32):
    """Check mark or cross: shape and colour both change."""
    pts = [[[-1, 0, 0], [-0.3, -0.7, 0], [1, 0.8, 0]]] if ok else [[[-1, -1, 0], [1, 1, 0]], [[-1, 1, 0], [1, -1, 0]]]
    return VGroup(*(VMobject(color=COOL if ok else WARM, stroke_width=7).set_points_as_corners(p) for p in pts)).scale_to_fit_height(size)


def checklist(items, size=BODY, marks=None):
    """marks = [True, False, None …]: check, cross, empty box (default)."""
    rows = VGroup()
    for i, t in enumerate(items):
        square = Square(0.42, color=MUTED, stroke_width=3)
        m = marks[i] if marks else None
        rows.add(VGroup(VGroup(square, *([] if m is None else [tick(m).move_to(square)])), words(t, size, line_spacing=0.8)).arrange(RIGHT, buff=0.35))
    return rows.arrange(DOWN, buff=0.38, aligned_edge=LEFT).move_to([0, 0.2, 0])


def compare(left, right, width=6.1, height=4.4, size=BODY):
    """compare(('Before', 'text\\ntext'), ('After', 'text')): problem on the left, better version on the right."""
    out = VGroup()
    for (head, text), color, ok in ((left, WARM, False), (right, COOL, True)):
        b = box(width, height, color)
        h = VGroup(tick(ok), words(head, BODY, color, True)).arrange(RIGHT, buff=0.25).next_to(b.get_corner(UL), DR, buff=0.32)
        out.add(VGroup(b, h, fit(words(text, size, line_spacing=0.9), width - 0.7).next_to(h, DOWN, buff=0.4).align_to(h, LEFT)))
    return out.arrange(RIGHT, buff=0.4).move_to([0, 0.15, 0])


def flow(steps, size=LABEL, color=COOL, width=12.8):
    """Boxes joined by arrows, left to right. out[0] = boxes, out[1] = arrows."""
    texts = [words(t, size, line_spacing=0.8) for t in steps]
    h = max(t.height for t in texts) + 0.6
    boxes = VGroup(*(VGroup(box(t.width + 0.5, h, color), seat(t, 0)) for t in texts)).arrange(RIGHT, buff=0.7)
    fit(boxes, width)
    arrows = VGroup(*(Arrow(a.get_right(), b.get_left(), buff=0.08, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.35) for a, b in zip(boxes, boxes[1:])))
    return VGroup(boxes, arrows).move_to([0, 0.2, 0])


def figure_plate(number, name, content, caption):
    """Last picture of an episode: its output file as a figure of a paper. content is any Mobject, at most 11.8 x 4.5."""
    b = box(12.6, 5.5, MUTED, 0.05).move_to([0, 0.95, 0])
    if content.width > 11.8:
        content.scale_to_fit_width(11.8)
    if content.height > 4.5:
        content.scale_to_fit_height(4.5)
    content.move_to([0, 0.62, 0])
    tag = Text(name, font=MONO, font_size=30, color=COOL, weight=BOLD).next_to(b.get_corner(UL), DR, buff=0.28)
    text = VGroup(words(f'Fig. {number}', LABEL, COOL, True), words(caption, LABEL)).arrange(RIGHT, buff=0.25)
    fit(text, 12.6).next_to(b, DOWN, buff=0.25).align_to(b, LEFT)
    return Group(b, tag, content, text)
