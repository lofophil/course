from stage import *
from theme import *

STEPS = ['1  Plan', '2  Find sources', '3  Analyze', '4  Write', '5  Independent review', '6  Rework']


# ------------------------------------------------ parts used only in this episode
# One glowing line runs through all boards. A light on the line (Spark) is a file. Short streaks only show that the line is alive.

def backdrop():
    """Deep space behind a board: a soft blue glow and a fine grid that fade to BACKGROUND at the edges."""
    w, h = 960, 540
    x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, -1, h))
    edge = np.clip((1 - np.abs(x)) * 5, 0, 1) * np.clip((1 - np.abs(y)) * 4, 0, 1)
    haze = np.exp(-((x - 0.25) ** 2 / 0.5 + (y - 0.1) ** 2 / 0.35)) + 0.6 * np.exp(-((x + 0.7) ** 2 / 0.12 + (y + 0.3) ** 2 / 0.3))
    grid = np.zeros((h, w))
    grid[::45, :] = 1
    grid[:, ::45] = 1
    light = (haze[..., None] * np.array([3, 17, 30]) + (grid * (0.25 + haze))[..., None] * np.array([5, 11, 15])) * edge[..., None]
    grain = np.random.default_rng(7).random((h, w, 1)) - 0.5
    rgb = np.clip(np.array([0x13, 0x20, 0x2F]) + light + grain * edge[..., None], 0, 255).round().astype(np.uint8)
    return ImageMobject(np.dstack([rgb, np.full((h, w), 255, np.uint8)])).scale_to_fit_height(HIGH).stretch_to_fit_width(WIDE)


def track(*points, r=0.45):
    """The corners of a line, each corner rounded with radius r."""
    p = [np.array([a[0], a[1], 0.0]) for a in points]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        s, e = b + normalize(a - b) * r, b + normalize(c - b) * r
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t ** 2 * e for t in np.linspace(0, 1, 10)]
    return np.array(out + [p[-1]])


def bow(a, b, lift, n=24):
    """A curve from a to b whose middle is `lift` higher than the straight line."""
    a, b = np.array([*a, 0.0]), np.array([*b, 0.0])
    c = (a + b) / 2 + UP * lift * 2
    return np.array([(1 - t) ** 2 * a + 2 * t * (1 - t) * c + t ** 2 * b for t in np.linspace(0, 1, n)])


def sway(a, b, n=20):
    """An S-shaped curve that leaves a and reaches b horizontally."""
    a, b = np.array([*a, 0.0]), np.array([*b, 0.0])
    c, d = np.array([(a[0] + b[0]) / 2, a[1], 0]), np.array([(a[0] + b[0]) / 2, b[1], 0])
    return np.array([(1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * c + 3 * t ** 2 * (1 - t) * d + t ** 3 * b for t in np.linspace(0, 1, n)])


class Beam(VGroup):
    """The glowing line. It shines from the beginning to `reach`; the rest is a dim rail. Positions are lengths along it.
    Change it only through its trackers: reach, power (brightness), shine (streaks), pace (speed of the streaks)."""

    LAYERS = ((20, 0.07), (12, 0.13), (6.5, 0.32), (2.6, 1.0))

    def __init__(self, knots, color=MACHINE, reach=None, power=1.0, streaks=0, speed=2.4, thick=1.0, rail=0.3):
        super().__init__()
        self.knots = np.array(knots, dtype=float)
        self.sums = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.knots, axis=0), axis=1))])
        self.total = self.sums[-1]
        self.reach, self.power = ValueTracker(self.total if reach is None else reach), ValueTracker(power)
        self.shine, self.pace = ValueTracker(1), ValueTracker(1)
        self.speed, self.phase = speed, 0.0
        self.rail = VMobject(stroke_color=QUIET, stroke_width=2 * thick, stroke_opacity=rail).set_points_as_corners(self.knots)
        self.glow = VGroup(*(VMobject(stroke_color=color, stroke_width=w * thick) for w, _ in self.LAYERS))
        self.dashes = VGroup(*(VMobject(stroke_color=INK, stroke_width=4 * thick) for _ in range(streaks)))
        self.add(self.rail, self.glow, self.dashes)
        self.refresh(0)
        self.add_updater(lambda m, dt: m.refresh(dt))

    def spot(self, s):
        s = float(np.clip(s, 0, self.total))
        i = min(int(np.searchsorted(self.sums, s, side='right')) - 1, len(self.knots) - 2)
        return self.knots[i] + (self.knots[i + 1] - self.knots[i]) * (s - self.sums[i]) / max(self.sums[i + 1] - self.sums[i], 1e-9)

    def near(self, x, y):
        """Position on the line that is closest to the point (x, y)."""
        p, best = np.array([x, y, 0.0]), (1e9, 0)
        for a, b, s in zip(self.knots, self.knots[1:], self.sums):
            d = b - a
            t = float(np.clip(np.dot(p - a, d) / max(np.dot(d, d), 1e-9), 0, 1))
            best = min(best, (float(np.linalg.norm(a + d * t - p)), s + t * float(np.linalg.norm(d))))
        return best[1]

    def cut(self, line, a, b):
        a, b = max(a, 0), min(b, self.total)
        if b - a < 0.01:
            line.clear_points()
        else:
            line.set_points_as_corners(np.array([self.spot(a), *self.knots[(self.sums > a + 1e-6) & (self.sums < b - 1e-6)], self.spot(b)]))

    def refresh(self, dt):
        reach, power = self.reach.get_value(), self.power.get_value()
        self.phase += dt * self.speed * self.pace.get_value()
        for line, (_, o) in zip(self.glow, self.LAYERS):
            self.cut(line, 0, reach)
            line.set_stroke(opacity=o * power)
        for i, line in enumerate(self.dashes):
            s = (self.phase + i * self.total / len(self.dashes)) % self.total
            self.cut(line, s - 0.5, min(s, reach))
            line.set_stroke(opacity=0.75 * power * self.shine.get_value())


class Spark(VGroup):
    """A file on its way: a light with a short tail on a Beam. Move it with `go`."""

    def __init__(self, beam, at=0.0, color=MACHINE, size=1.0, tail=0.9):
        super().__init__()
        self.beam, self.tail = beam, tail
        self.place, self.power = ValueTracker(at), ValueTracker(0)
        self.trace = VGroup(*(VMobject(stroke_color=color, stroke_width=w * size) for w in (15, 8)))
        self.rings = VGroup(*(Circle(radius, stroke_width=0, fill_color=c) for radius, c in ((0.36 * size, color), (0.25 * size, color), (0.16 * size, color), (0.095 * size, INK))))
        self.add(self.trace, self.rings)
        self.refresh()
        self.add_updater(lambda m, dt: m.refresh())

    def refresh(self):
        s, power = self.place.get_value(), self.power.get_value()
        for line, part, o in zip(self.trace, (1, 0.6), (0.22, 0.5)):
            self.beam.cut(line, s - self.tail * part, s)
            line.set_stroke(opacity=o * power)
        for ring, o in zip(self.rings, (0.12, 0.22, 0.6, 1)):
            ring.move_to(self.beam.spot(s)).set_fill(opacity=o * power)

    def go(self, s, time, ease=smooth):
        """Move to position s and take the bright part of the line along."""
        return self.place.animate(run_time=time, rate_func=ease).set_value(s)


def to(tracker, value, time, ease=smooth):
    return tracker.animate(run_time=time, rate_func=ease).set_value(value)


def during(kind, thing, a, b, time, **kw):
    """An animation that happens between the parts a and b (0–1) of a longer movement."""
    return kind(thing, run_time=time, rate_func=squish_rate_func(smooth, max(a, 0), min(max(b, a + 0.01), 1)), **kw)


def aura(shape, color=MACHINE, strength=1.0):
    """Soft light around the outline of a shape."""
    return VGroup(*(shape.copy().set_fill(opacity=0).set_stroke(color, w, o * strength) for w, o in ((26, 0.06), (16, 0.11), (9, 0.2))))


def pulse(shape, time=0.6, color=MACHINE, a=0.0, b=1.0):
    """A shape flashes once and nothing stays behind."""
    flash = VGroup(aura(shape, color, 2.2), shape.copy().set_fill(color, 0.35).set_stroke(color, 4, 1))
    beat = squish_rate_func(there_and_back, a, b)
    return FadeOut(flash, run_time=time, rate_func=lambda t: 1 - beat(t))


def pod(name, x, y, width=2.5, height=0.66, size=24):
    """A step on the line: glowing rounded box. Parts: aura, plate that hides the line, box, name."""
    box = RoundedRectangle(corner_radius=0.18, width=width, height=height, stroke_color=MACHINE, stroke_width=4, fill_color=MACHINE, fill_opacity=0.2).move_to([x, y, 0])
    plate = box.copy().set_fill(BACKGROUND, 1).set_stroke(width=0)
    parts = VGroup(aura(box), plate, box)
    if name:
        parts.add(seat(words(name, size, bold=True, width=width - 0.25), y - size * 0.0048).set_x(x).set_z_index(3))
    return parts


def asleep(p):
    """A step that the light has not reached yet."""
    p.awake = p.copy()
    p[0].set_stroke(opacity=0)
    p[2].set_stroke(opacity=0.35).set_fill(opacity=0.05)
    p[3].set_opacity(0.45)
    return p


def lock(name, x, y, size=1.6):
    """A gate: amber diamond with amber light."""
    d = gate(name, size).move_to([x, y, 0])
    d[1].set_z_index(3)
    return VGroup(aura(d[0], PERSON, 1.3), d)


def sheet(height, x, y, color=MACHINE):
    """File icon without a name, with light around it and its middle at (x, y)."""
    icon = file('x', height, color)[0]
    icon.move_to([x, y, 0])
    return VGroup(aura(icon[0], color, 0.8), icon[0].copy().set_fill(BACKGROUND, 1).set_stroke(width=0), icon)


def lines_at(text, y, x, size=NOTE, color=INK, bold=False, middle=False, pitch=None):
    """Lines of text whose block is centred on height y; x is the left edge, or the middle."""
    rows, pitch = text.split('\n'), pitch or size * 0.0165
    out = VGroup()
    for i, row in enumerate(rows):
        t = seat(words(row, size, color, bold), y + ((len(rows) - 1) / 2 - i) * pitch - size * 0.005)
        out.add(t.set_x(x) if middle else t.set_x(x, LEFT))
    return out


def bracket(a, b, y, side):
    """A square bracket over (side -1) or under (side 1) the stretch from a to b."""
    return VMobject(stroke_color=QUIET, stroke_width=4).set_points_as_corners([[a, y + 0.16 * side, 0], [a, y, 0], [b, y, 0], [b, y + 0.16 * side, 0]])


class Chat(VGroup):
    """An endless chat that flows away into the depth: new messages come in at the bottom, old ones get small and dim.
    Messages have running numbers; those in `marked` are decisions (amber) until they are deep down."""

    def __init__(self, x, wide, low=-2.45, horizon=2.75, start=12.0, speed=0.7, marked=(), count=30, depth=0.15, high=0.44):
        super().__init__()
        self.x, self.wide, self.low, self.horizon, self.deep, self.high = x, wide, low, horizon, depth, high
        self.clock, self.count, self.marked = start, count, list(marked)
        self.speed, self.power = ValueTracker(speed), ValueTracker(1)
        self.limit = ValueTracker(count)                               # older messages than this are gone
        self.lamps = {m: ValueTracker(0) for m in self.marked}          # 0 like every message, 1 bright amber
        far = 1 + depth * count
        self.walls = VGroup(*(VMobject(stroke_color=QUIET, stroke_width=w).set_points_as_corners([[x + side * (wide / 2 + 0.2), low - 0.2, 0], [x + side * (wide / 2 + 0.2) / far, horizon - (horizon - low) / far, 0]])
                              for side in (-1, 1) for w in (9, 2)))
        self.halos = VGroup(*(VMobject(stroke_width=0) for _ in range(2 * len(self.marked))))
        self.bubbles = VGroup(*(VMobject(stroke_width=2) for _ in range(count)))
        self.add(self.walls, self.halos, self.bubbles)
        self.refresh(0)
        self.add_updater(lambda m, dt: m.refresh(dt))

    def shape(self, m, age, grow=0.0):
        """Outline of message m; the farther away, the smaller and flatter."""
        z = 1 + self.deep * age
        w = self.wide * (0.62, 0.46, 0.7, 0.4, 0.55, 0.66)[m % 6]
        side = 1 if m % 2 else -1
        h = self.high / z ** 1.75
        x = self.x + side * (self.wide - w) / 2 / z
        y = self.horizon - (self.horizon - self.low) / z
        return RoundedRectangle(corner_radius=min(h, w / z) * 0.42, width=w / z + grow, height=h + grow).move_to([x, y, 0]).points

    def refresh(self, dt):
        self.clock += dt * self.speed.get_value()
        power, limit, k = self.power.get_value(), self.limit.get_value(), 0
        for line, o in zip(self.walls, (0.1, 0.4, 0.1, 0.4)):
            line.set_stroke(opacity=o * power)
        for h in self.halos:
            h.set_fill(opacity=0)
        first = int(np.floor(self.clock))
        for n, b in enumerate(self.bubbles):
            m = first - n
            age = self.clock - m
            z = 1 + self.deep * age
            seen = min(age * 1.6, 1) * z ** -1.25 * np.clip((self.count - age) / 6, 0, 1) * np.clip(limit - age, 0, 1) * power
            lamp = self.lamps[m].get_value() * float(np.clip((12.5 - age) / 5, 0, 1)) if m in self.lamps else 0
            b.set_points(self.shape(m, age))
            tint = interpolate_color(ManimColor(QUIET), ManimColor(PERSON), lamp)
            seen = min(seen * (1 + 1.2 * lamp), 1)
            b.set_fill(tint, seen * (0.45 + 0.55 * lamp)).set_stroke(tint, 2.5, min(seen * 1.4, 1))
            if m in self.lamps:
                for grow, o in ((0.34, 0.12), (0.17, 0.22)):
                    self.halos[k].set_points(self.shape(m, age, grow / z)).set_fill(PERSON, o * lamp * min(seen * 1.2, 1))
                    k += 1


# ------------------------------------------------ shots

class S03(Shot):
    """Three versions of the question light up in a long chat; new messages push them out of sight."""

    def play_shot(self):
        talk = Chat(-2.0, 7.6, marked=(10, 8, 6), start=11.5, speed=0.5)
        ask = words('Which version?', H1, PERSON, bold=True).move_to([4.45, -0.1, 0])
        self.add(backdrop(), talk, title('One long chat'))

        # 1  three versions of the research question
        self.play(LaggedStart(*(to(talk.lamps[m], 1, 0.3) for m in (6, 8, 10)), lag_ratio=0.5), Succession(Wait(0.25), FadeIn(ask, run_time=0.35)))

        # 2  new messages rush in
        self.at(2, after=-0.2)
        self.play(to(talk.speed, 6.2, 0.5))
        self.at(2, after=1.75)
        self.play(to(talk.speed, 2.2, 0.5))


class S06(Shot):
    """The summary drops an early decision, there is no file to check, and the maker checks itself."""

    def play_shot(self):
        x, icon = -5.0, -2.05
        ys = (1.95, 0.2, -1.62)
        talk = Chat(x, 2.9, low=-1.95, marked=(8,), start=12.0, speed=0.6, high=0.36)
        rows = [seat(words(t, 34), y - 0.16, -0.95) for t, y in zip(('1  Early decisions can get lost', '2  No separate file to check', '3  The maker checks its own work'), ys)]

        # 1  the long chat with one early decision
        self.add(backdrop(), talk)
        self.play(FadeIn(title('One long chat, three problems'), shift=RIGHT * 0.3), to(talk.lamps[8], 1, 0.5), run_time=0.5)

        # 2  old messages are pressed into a short summary; the decision falls out
        self.at(2)
        self.play(FadeIn(note('Source for 1: Claude Code docs, checked 27 December 2026')), FadeIn(rows[0]), run_time=0.4)
        age = talk.clock - 8
        lost = VMobject(stroke_width=0, fill_color=PERSON, fill_opacity=1).set_points(talk.shape(8, age))
        lost = VGroup(aura(lost, PERSON, 1.2), lost)
        talk.lamps[8].set_value(0)
        self.add(lost)
        y = talk.horizon - (talk.horizon - talk.low) / (1 + talk.deep * 5.2)
        box = RoundedRectangle(corner_radius=0.14, width=2.1, height=0.72, stroke_color=QUIET, stroke_width=3, fill_color=BACKGROUND, fill_opacity=1).move_to([x, y + 0.55, 0])
        inside = VGroup(*(Line([x - 0.85, box.get_y() + d, 0], [x + r, box.get_y() + d, 0], stroke_color=QUIET, stroke_width=4) for d, r in ((0.18, 0.8), (0, 0.5), (-0.18, 0.1))))
        gone = RoundedRectangle(corner_radius=0.15, width=1.15, height=0.38).move_to([icon, ys[0], 0])
        self.play(to(talk.limit, 4.6, 1.1), FadeIn(VGroup(aura(box, QUIET), box, inside), scale=1.5, run_time=1.1),
                  lost.animate(run_time=1.1, path_arc=-0.9).move_to(gone).scale(1.1))
        self.play(FadeIn(DashedVMobject(gone.copy().set_stroke(PERSON, 3).set_fill(opacity=0), num_dashes=22)), FadeOut(lost, scale=0.4), run_time=0.8)

        # 3  light passes an empty place for a file
        self.at(3)
        slot = DashedVMobject(file('x', 1.05, QUIET)[0][0].copy().set_fill(opacity=0).move_to([icon, ys[1] + 0.05, 0]), num_dashes=28)
        low = ys[1] - 0.72
        passing = Beam([[-3.35, low, 0], [-0.95, low, 0]], reach=0, streaks=2, speed=1.7, thick=0.8, rail=0)
        self.add(passing)
        self.play(FadeIn(slot), FadeIn(rows[1]), to(passing.reach, passing.total, 0.6), run_time=0.6)

        # 4  the light of the AI comes back to the AI
        self.at(4)
        ai = pod('AI', icon, ys[2] - 0.2, 1.35, 0.72, BODY)
        top = ys[2] + 0.16
        ring = Beam(track((icon + 0.42, top), (icon + 0.42, top + 0.5), (icon - 0.42, top + 0.5), (icon - 0.42, top + 0.1), r=0.3), reach=0, streaks=1, speed=1.5, rail=0)
        self.play(FadeIn(ai), FadeIn(rows[2]), run_time=0.4)
        self.add(ring)
        self.play(to(ring.reach, ring.total, 0.8), run_time=0.8)
        tip = Triangle(stroke_width=0, fill_color=MACHINE, fill_opacity=1).scale_to_fit_height(0.24).rotate(PI).move_to([icon - 0.42, top + 0.13, 0])
        self.play(FadeIn(tip), pulse(ai[2], 0.7), run_time=0.7)


class S10(Shot):
    """One step on the line: a file flows in, a file flows out, a checkpoint looks at it."""

    def play_shot(self):
        y, a, b, c, d = 0.85, -5.2, -1.65, 2.15, 5.3
        line = Beam([[-7.2, y, 0], [7.2, y, 0]], reach=0, power=0.8, streaks=4, speed=1.6)
        box = pod('Find sources', b, y, 3.4, 1.2, H2)
        plan, out = sheet(1.3, a, y), sheet(1.3, c, y)
        names = [seat(words(t, 30), -0.32).set_x(x) for t, x in (('plan', a), ('source list', c))]
        heads = [seat(words(t, BODY, bold=True), 2.05).set_x(x).set_z_index(3) for t, x in (('Input', a), ('Output file', c), ('Check', d))]
        ring = Circle(0.62, stroke_color=MACHINE, stroke_width=5, fill_color=MACHINE, fill_opacity=0.12).move_to([d, y, 0])
        port = VGroup(aura(ring), ring, Circle(0.76, stroke_color=MACHINE, stroke_width=2, stroke_opacity=0.6).move_to(ring))
        ask = seat(words('Does every source have a link?', 34), -1.75, -0.6)
        drop = Beam(track((d, y - 0.8), (d, -1.25), r=0.1), reach=0, thick=0.6, rail=0)
        near = lambda x: line.near(x, y)
        spark = Spark(line, near(a))

        # 1  the line and the step
        self.add(backdrop(), line)
        self.play(FadeIn(title('One step'), shift=RIGHT * 0.3), FadeIn(note('Teaching example')), to(line.reach, line.total, 1.1, linear), during(FadeIn, box, 0.35, 0.8, 1.1))

        # 2  the plan flows in
        self.at(2)
        self.play(FadeIn(plan), FadeIn(names[0]), FadeIn(heads[0]), run_time=0.45)
        self.add(spark, box)                                      # the light disappears behind the box
        spark.power.set_value(1)
        self.play(spark.go(near(b), 0.95))
        self.play(pulse(box[2], 0.35))

        # 3  the source list flows out
        self.at(3)
        spark.power.set_value(1)
        self.play(pulse(box[2], 0.7), spark.go(near(c), 0.8))
        spark.power.set_value(0)
        self.play(FadeIn(out, scale=0.5), FadeIn(names[1]), FadeIn(heads[1]), run_time=0.45)

        # 4, 5  the checkpoint
        self.at(4)
        self.play(FadeIn(port, scale=1.3), FadeIn(heads[2]), run_time=0.5)
        self.at(5, after=-0.1)
        self.add(drop, spark, out, names[1])
        spark.power.set_value(1)
        self.play(to(drop.reach, drop.total, 0.4), FadeIn(ask, run_time=0.4), spark.go(near(d), 1.0))
        ok = tick(0.52).move_to(ring)
        self.play(to(spark.power, 0, 0.3), Create(ok, run_time=0.35), pulse(ring, 0.5))

        # 6  the whole way once more: input, output file, check
        self.at(6)
        spark.place.set_value(0)
        self.add(spark, plan, box, out, port, ok)
        lamps = []
        for h in heads:
            pill = RoundedRectangle(corner_radius=0.2, width=h.width + 0.5, height=0.62, stroke_color=MACHINE, stroke_width=4, fill_color=MACHINE, fill_opacity=0.28).move_to([h.get_x(), 2.17, 0])
            lamps.append(VGroup(aura(pill), pill))
        time = self.left(6) - 0.35
        spots = [near(v) / near(d + 0.62) for v in (a, c, d)]
        spark.power.set_value(1)
        self.play(spark.go(near(d + 0.62), time, linear), *(during(FadeIn, m, s - 0.03, s + 0.12, time) for m, s in zip(lamps, spots)),
                  *(pulse(shape, time, a=s - 0.06, b=min(s + 0.16, 1)) for shape, s in zip((plan[2][0], box[2], out[2][0], ring), (spots[0], near(b) / near(d + 0.62), *spots[1:]))))
        self.play(to(spark.power, 0, 0.25))


class S15(Shot):
    """Six steps on one line; every file flows into the next step; rework goes back to the review."""

    def play_shot(self):
        up, low, back = 2.36, -0.9, 0.17
        xs, wide = [-3.67, -0.82, 2.03, 4.88, -2.25, 4.05], [2.5, 2.5, 2.5, 2.5, 3.6, 2.5]
        ys = [up] * 4 + [low] * 2
        files = ['plan', 'source list', 'results', 'draft', 'review', 'final version']
        checks = ['One clear\nquestion', 'Every source\nhas a link', 'A second run\ngives the same\nnumbers', 'Citations and\nnumbers match\nthe files', 'Every problem found points to a place', 'Reviewed again, at most two rounds']
        line = Beam(track((-5.15, up), (6.72, up), (6.72, back), (-4.9, back), (-4.9, low), (6.9, low)), reach=0, power=0.85, streaks=7, speed=1.8)
        pods = [pod(n, x, y, w) for n, x, y, w in zip(STEPS, xs, ys, wide)]
        labels = VGroup(*(seat(words(t, 22, QUIET, bold=True), y + v, -6.75) for y in (up, low) for t, v in (('Step', -0.1), ('Output file', -0.77), ('Check', -1.26))))
        outs, looks, icons = [], [], []
        for x, y, f, c in zip(xs, ys, files, checks):
            t = seat(words(f, 26, MACHINE), y - 0.77).set_x(x - 0.2)
            icon = sheet(0.36, t.get_right()[0] + 0.32, y - 0.67)
            icons.append(icon)
            outs.append(VGroup(t, icon))
            rows, look = c.split('\n'), VGroup()
            for i, r in enumerate(rows):
                look.add(seat(words(r, 24 if y == up else 22), y - 1.26 - i * 0.35).set_x(x))
            looks.append(look)
        at = [line.near(x, y) for x, y in zip(xs, ys)]
        edge = [line.near(x - w / 2, y) for x, w, y in zip(xs, wide, ys)]

        def link(i):   # from the file of step i up to the line in front of the next step
            start = icons[i].get_right() + RIGHT * 0.06
            end = xs[i] + wide[i] / 2 + (0.33 if i != 4 else 1.6)
            return Beam(sway((start[0], start[1]), (end, ys[i])), reach=0, power=0.8, thick=0.7, rail=0), line.near(end, ys[i])

        spark = Spark(line, 0)

        # 1  six steps on the line
        self.add(backdrop(), line)
        time = self._line(1)[1] - 0.45
        self.play(FadeIn(title("Leo's paper in six steps"), shift=RIGHT * 0.3), FadeIn(note('Teaching example')), FadeIn(labels[0]), FadeIn(labels[3]), run_time=0.45)
        self.play(to(line.reach, line.total, time, linear), *(during(FadeIn, p, e / line.total - 0.02, e / line.total + 0.12, time) for p, e in zip(pods, edge)))
        self.add(spark, *pods)

        # 2  the plan: notes flow in, one clear question comes out
        self.at(2)
        spark.power.set_value(1)
        self.play(spark.go(at[0], 0.5), FadeIn(labels[1], run_time=0.5), FadeIn(labels[4], run_time=0.5))
        spark.power.set_value(0)
        self.play(pulse(pods[0][2], 0.5), FadeIn(outs[0], run_time=0.5))
        self.at(2, after=1.6)
        look = frame(looks[0], buff=0.11)
        self.play(FadeIn(looks[0]), FadeIn(labels[2]), FadeIn(labels[5]), Create(look), run_time=0.7)

        # 3  every file flows into the next step
        def carry(i, time, more=()):
            way, join = link(i)
            mote = Spark(way, 0, size=0.85, tail=0.6)
            mote.power.set_value(1)
            self.add(way, mote, *pods)
            self.play(mote.go(way.total, time * 0.4, linear), to(way.reach, way.total, time * 0.4, linear), *more)
            self.remove(mote)
            spark.place.set_value(join)
            spark.power.set_value(1)
            self.play(spark.go(at[i + 1], time * 0.6, linear if i != 3 else smooth))
            spark.power.set_value(0)

        self.at(3, after=-0.2)
        for i in (0, 1, 2):
            carry(i, 0.33, [FadeOut(look, run_time=0.13)] if i == 0 else [])
            self.play(pulse(pods[i + 1][2], 0.2), FadeIn(outs[i + 1], run_time=0.2), FadeIn(looks[i + 1], run_time=0.2))

        # 4  the review points to a place
        self.at(4, after=-0.15)
        carry(3, 1.2)
        self.play(pulse(pods[4][2], 0.5), FadeIn(outs[4], run_time=0.4))
        look = frame(looks[4], buff=0.11)
        self.play(FadeIn(looks[4]), Create(look), run_time=0.6)

        # 5  the review flows into rework
        self.at(5)
        carry(4, 0.9, [FadeOut(look, run_time=0.3)])
        self.play(pulse(pods[5][2], 0.6), FadeIn(outs[5], run_time=0.5))

        # 6  back to the review
        self.at(6)
        arc = Beam(bow((xs[5], low + 0.36), (xs[4] + 0.3, low + 0.42), 0.42), reach=0, streaks=2, speed=2.4, rail=0)
        home = Spark(arc, 0)
        home.power.set_value(1)
        self.add(arc, home)
        self.play(FadeIn(looks[5], run_time=0.4), home.go(arc.total, 1.0), to(arc.reach, arc.total, 1.0))
        tip = Triangle(stroke_width=0, fill_color=MACHINE, fill_opacity=1).scale_to_fit_height(0.24).rotate(angle_of_vector(arc.knots[-1] - arc.knots[-3]) - PI / 2).move_to(arc.knots[-1])
        self.play(to(home.power, 0, 0.3), FadeIn(tip, run_time=0.3), pulse(pods[4][2], 0.6))


class S27(Shot):
    """Research, software and course are three streams through the same steps and the same two gates."""

    def play_shot(self):
        lanes = (0.93, -0.19, -1.31)
        top, bottom, head = 2.68, -1.58, 2.28
        g1, g2 = -2.95, 5.98
        streams = [Beam([[-6.75, v, 0], [7.2, v, 0]], reach=0, power=0.85, streaks=4, speed=1.9, rail=0.35) for v in lanes]
        names = [seat(words(t, 25, bold=True), v + 0.2, -6.75) for t, v in zip(('Research', 'Software', 'Course'), lanes)]
        sparks = [Spark(s, 0, size=1.05) for s in streams]
        at = lambda x: x + 6.75

        def portal(name, x, width):   # a step that all three streams pass through
            box = RoundedRectangle(corner_radius=0.2, width=width, height=top - bottom, stroke_color=MACHINE, stroke_width=4, fill_color=MACHINE, fill_opacity=0.13).move_to([x, (top + bottom) / 2, 0])
            return VGroup(aura(box), box, seat(words(name, 26, bold=True), head - 0.12).set_x(x).set_z_index(3))

        def barrier(name, x, text):   # a gate across all three streams: closed until the person decides
            d = lock(name, x, lanes[1], 1.5)
            post = lambda a, b: VGroup(*(Line([x, a, 0], [x, b, 0], stroke_color=PERSON, stroke_width=w, stroke_opacity=o) for w, o in ((20, 0.1), (12, 0.2), (5, 1))))
            posts = VGroup(*(post(a, b) for a, b in ((1.72, lanes[0] + 0.2), (lanes[0] - 0.2, lanes[1] + 0.74), (lanes[1] - 0.74, lanes[2] + 0.2), (lanes[2] - 0.2, bottom - 0.12))))
            rods = VGroup(posts, *(post(v + 0.2, v - 0.2) for v in (lanes[0], lanes[2])))
            return rods, d, lines_at(text, head, x, 23, PERSON, True, True)

        plan, make, check, rework = portal('Plan', -4.47, 1.0), portal('Make', -0.75, 2.55), portal('Check', 1.98, 2.3), portal('Rework', 4.24, 1.66)
        rods1, gate1, say1 = barrier('Gate 1', g1, 'approve\nthe plan')
        rods2, gate2, say2 = barrier('Gate 2', g2, 'accept\nthe result')
        made = [lines_at(t, v + 0.47, -1.5, 23) for t, v in zip(('paper', 'app', 'script, voice,\npictures'), lanes)]
        ticks = [tick(0.26).move_to([-1.76, v + 0.47, 0]) for v in lanes]
        tested = [lines_at(t, v + 0.47, 0.97, 22) for t, v in zip(('review,\ncitation check', 'tests, review', 'test learner,\nreview'), lanes)]
        rounds = lines_at('at most\n2 rounds', lanes[1] + 0.52, 4.24, 22, INK, True, True)

        def move(x, time, *more, ease=smooth):   # the three files move together and take the light along
            self.play(*(s.go(at(x), time, ease) for s in sparks), *(to(b.reach, at(x), time, ease) for b in streams), *more)

        def opening(rods):   # the gate lets the streams through
            return [FadeOut(r, scale=0.3, run_time=0.35) for r in rods[1:]]

        # 1  three streams
        self.add(backdrop(), *streams)
        self.play(FadeIn(title('Three workflows, one skeleton'), shift=RIGHT * 0.3), run_time=0.4)
        self.add(*sparks)
        for s in sparks:
            s.power.set_value(1)
        self.play(LaggedStart(*(AnimationGroup(FadeIn(n, run_time=0.5), s.go(at(-5.3), 0.9), to(b.reach, at(-5.3), 0.9)) for n, s, b in zip(names, sparks, streams)), lag_ratio=0.3))

        # 2  through the plan, stop at Gate 1, go
        self.at(2)
        self.play(FadeIn(plan), FadeIn(rods1), run_time=0.3)
        self.add(*sparks)
        move(-3.85, 0.65)
        self.play(FadeIn(gate1, scale=0.5), FadeIn(say1), run_time=0.4)
        self.at(2, after=1.75)
        self.play(pulse(gate1[1][0], 0.45, PERSON), *opening(rods1))

        # 3  every step has a check
        self.at(3)
        self.add(make, *sparks, gate1)
        move(0.22, 0.75, FadeIn(make, run_time=0.35), *(during(FadeIn, m, 0.35, 0.9, 0.75) for m in made))
        self.play(LaggedStart(*(Create(t, run_time=0.35) for t in ticks), lag_ratio=0.35), pulse(make[1], 0.6))

        # 4  the whole result is checked, reworked and checked again
        self.at(4)
        self.play(FadeIn(check, run_time=0.3))
        self.add(*sparks)
        move(2.75, 0.7, *(during(FadeIn, t, 0.3, 0.9, 0.7) for t in tested))
        self.at(4, after=1.45)
        self.play(FadeIn(rework, run_time=0.25), FadeIn(rounds, run_time=0.25))
        self.add(*sparks)
        move(4.8, 0.45)
        arc = Beam(bow((4.22, bottom - 0.06), (1.95, bottom - 0.1), -0.36), reach=0, streaks=2, speed=1.7, rail=0)
        home = Spark(arc, 0)
        home.power.set_value(1)
        self.add(arc, home)
        self.play(home.go(arc.total, 0.6), to(arc.reach, arc.total, 0.6))
        tip = Triangle(stroke_width=0, fill_color=MACHINE, fill_opacity=1).scale_to_fit_height(0.24).rotate(angle_of_vector(arc.knots[-1] - arc.knots[-3]) - PI / 2).move_to(arc.knots[-1])
        self.play(FadeIn(tip, run_time=0.25), to(home.power, 0, 0.25), pulse(check[1], 0.4))

        # 5  stop at Gate 2, go
        self.at(5)
        self.play(FadeIn(rods2, run_time=0.25))
        move(5.1, 0.4)
        self.play(FadeIn(gate2, scale=0.5), FadeIn(say2), run_time=0.4)
        self.at(5, after=1.2)
        self.play(pulse(gate2[1][0], 0.45, PERSON), *opening(rods2))
        self.add(*sparks, gate2)
        move(7.2, 0.35, ease=rush_into)
        for s in sparks:
            s.power.set_value(0)

        # 6  between the gates the light runs on its own
        self.at(6)
        line = -2.2
        span = VGroup(DashedLine([g1, line, 0], [g2, line, 0], stroke_color=PERSON, stroke_width=4, dash_length=0.16),
                      *(Line([x, line, 0], [x, line + 0.24, 0], stroke_color=PERSON, stroke_width=4) for x in (g1, g2)))
        inner = [Beam([[g1 + 0.1, v, 0], [g2 - 0.1, v, 0]], power=0, streaks=5, speed=2.6, rail=0) for v in lanes]
        self.add(*inner, gate1, gate2)
        self.play(Create(span, run_time=0.7), *(to(b.shine, 0, 0.5) for b in streams), *(to(b.power, 0.5, 0.7) for b in streams), *(to(b.power, 1, 0.7) for b in inner))
        self.play(FadeIn(seat(words('Comments welcome, watching optional', 28).set_x((g1 + g2) / 2), -2.68)), run_time=0.4)


class S28(Shot):
    """The same line and six steps: the light stops at both gates, each with the question that Leo answers there."""

    def play_shot(self):
        up, back, low = 1.5, -0.48, -1.36
        xs, wide = (-5.7, -0.85, 2.0, 4.4, -4.0, -0.7), (1.7, 2.7, 2.1, 1.8, 3.7, 2.1)
        ys = (up,) * 4 + (low,) * 2
        g1, g2 = (-3.4, up), (2.05, low)
        line = Beam(track((-7.2, up), (6.4, up), (6.4, back), (-6.45, back), (-6.45, low), (g2[0], low)), reach=0, streaks=6, speed=1.9, rail=0.55)
        pods = [asleep(pod(n, x, y, w, 0.74, 27)) for n, x, y, w in zip(STEPS, xs, ys, wide)]
        spark = Spark(line, 0, size=1.15)
        gates = [lock('Gate 1', *g1, 1.46), lock('Gate 2', *g2, 1.46)]
        asks = [lines_at('Is this the\nright question?', 0.22, g1[0], 31, PERSON, True, True), lines_at('Do I accept\nthis paper?', low, g2[0] + 1.15, 34, PERSON, True)]
        phases = [VGroup(bracket(-2.2, 5.3, 2.1, -1), seat(words('Make', 28, QUIET, bold=True), 2.3).set_x(1.55))]
        phases += [VGroup(bracket(x - w / 2, x + w / 2, -1.93, 1), seat(words(t, 26, QUIET, bold=True), -2.29).set_x(x)) for t, x, w in (('Check', -4.0, 3.7), ('Rework', -0.7, 2.1))]
        at = [line.near(x, y) for x, y in zip(xs, ys)]
        stop1, stop2 = line.near(g1[0] - 1.12, up), line.near(g2[0] - 1.12, low)

        def wake(i, time, a, b):   # a step lights up while the light passes
            return Transform(pods[i], pods[i].awake, run_time=time, rate_func=squish_rate_func(smooth, max(a, 0), min(b, 1)))

        # 1  the light passes the plan and stops at Gate 1
        self.add(backdrop(), line, spark, *pods, title("Leo's paper in six steps"), note('Teaching example'))
        spark.power.set_value(1)
        self.play(spark.go(stop1, 1.0), to(line.reach, stop1, 1.0), wake(0, 1.0, 0.25, 0.7))
        self.play(FadeIn(gates[0], scale=0.5), run_time=0.45)
        self.at(1, after=1.75)
        self.play(FadeIn(asks[0]), pulse(gates[0][1][0], 0.7, PERSON), run_time=0.5)

        # 2  go: make, check, rework; stop at Gate 2 and wait for the person
        self.at(2, after=-0.2)
        self.add(spark, *pods, gates[0])
        time, first = 1.55, stop1
        part = lambda s: (s - first) / (stop2 - first)
        self.play(spark.go(stop2, time, linear), to(line.reach, stop2, time, linear), *(wake(i, time, part(at[i]) - 0.05, part(at[i]) + 0.08) for i in range(1, 6)),
                  *(during(FadeIn, p, part(at[i]) - 0.05, part(at[i]) + 0.1, time) for p, i in zip(phases, (2, 4, 5))))
        self.play(FadeIn(gates[1], scale=0.5), run_time=0.4)
        self.at(2, after=1.85)
        self.play(FadeIn(asks[1]), pulse(gates[1][1][0], 0.7, PERSON), run_time=0.5)


class S29(Shot):
    """Task: seven empty places on the line, two of them optional, and both gates. Everything stops at the end."""

    def play_shot(self):
        node, left, widths, gap = -6.4, -5.95, (1.8, 1.5, 2.25, 1.5), 0.12
        xs = [left + sum(widths[:i]) + i * gap for i in range(4)]
        right = xs[-1] + widths[-1]
        ys = [1.72] + [0.86 - i * 0.53 for i in range(6)]
        line = Beam([[node, 2.75, 0], [node, -2.36, 0]], reach=0, streaks=3, speed=1.6)
        heads = [seat(words(t, 27, bold=True), 2.2, x + 0.06) for t, x in zip(('Step', 'Input', 'Output file', 'Check'), xs)]
        rows = []
        for i, y in enumerate(ys):
            color, row = MACHINE if i < 5 else QUIET, VGroup()
            for x, w in zip(xs, widths):
                slot = RoundedRectangle(corner_radius=0.12, width=w, height=0.42, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.08 if i < 5 else 0).move_to([x + w / 2, y, 0])
                row.add(VGroup(slot.copy().set_stroke(color, 10, 0.12), slot) if i < 5 else DashedVMobject(slot, num_dashes=30))
            knob = Circle(0.21, stroke_color=color, stroke_width=3, fill_color=BACKGROUND, fill_opacity=1).move_to([node, y, 0])
            row.add(knob, seat(words(str(i + 1), 22, INK, bold=True), y - 0.105).set_x(node))
            rows.append(row)

        def after(name, y):   # an amber line from the glowing line to the diamond
            d = lock(name, 2.75, y, 1.45)
            return Beam([[node, y, 0], [2.05, y, 0]], PERSON, reach=0, thick=0.8, rail=0), d, seat(words('I decide: ____', 30, PERSON, bold=True), y - 0.12, 3.62)

        gates = [after('Gate 1', 1.29), after('Gate 2', -2.16)]

        # 1  the line
        self.add(backdrop(), line)
        self.play(FadeIn(title('Your turn'), shift=RIGHT * 0.3, run_time=0.5), to(line.reach, line.total, 1.3))

        # 2  seven empty places
        self.at(2)
        self.play(FadeIn(heads[0], run_time=0.4), LaggedStart(*(FadeIn(r, shift=RIGHT * 0.35, run_time=0.45) for r in rows), lag_ratio=0.25))
        self.play(FadeIn(words('5–7 steps', H2, bold=True).move_to([3.0, -0.45, 0], aligned_edge=LEFT)), run_time=0.35)
        self.at(2, after=1.9)
        for h, k in zip(heads[1:], (1, 2, 3)):
            self.play(FadeIn(h, run_time=0.45), *(pulse(rows[i][k][1], 0.5) for i in range(5)))

        # 3  both gates; then the line stands still
        self.at(3)
        self.add(*(g[0] for g in gates), *rows)
        self.play(*(to(g[0].reach, g[0].total, 0.5) for g in gates), to(line.pace, 0, 1.0), to(line.shine, 0, 1.0), *(during(FadeIn, g[1], 0.35, 0.95, 1.0, scale=0.5) for g in gates))
        self.at(3, after=1.1)
        self.play(*(FadeIn(g[2]) for g in gates), run_time=0.45)
        for m in (line, gates[0][0], gates[1][0]):
            m.clear_updaters()


class S32(Shot):
    """End card: the long chat goes dark, the line with files and gates stays bright."""

    def play_shot(self):
        y = 0.72
        talk = Chat(-5.6, 2.1, low=-1.15, horizon=2.6, marked=(10, 8), start=12.0, speed=1.6, high=0.3, count=24)
        for t in talk.lamps.values():
            t.set_value(1)

        # 1  the chat slows down and gets dark
        self.add(backdrop(), talk)
        self.play(FadeIn(title('Steps leave files. Gates keep decisions.')), FadeIn(note('Nora and Leo are fictional characters generated with AI.')), run_time=0.45)
        time = self.left(1)
        self.play(to(talk.power, 0.32, time), to(talk.speed, 0.12, time), *(to(t, 0, time) for t in talk.lamps.values()))

        # 2  the line runs, every step leaves a file, both gates light up
        self.at(2, after=-0.15)
        line = Beam([[-4.1, y, 0], [7.2, y, 0]], reach=0, streaks=4, speed=2.2)
        spots = (-3.25, 0.2, 1.8, 3.4)
        pods = [pod('', x, y, 1.1, 0.86) for x in spots]
        files = [sheet(0.8, x, y - 1.2) for x in spots]
        gates = [lock('Gate 1', -1.5, y, 1.6), lock('Gate 2', 5.3, y, 1.6)]
        people = [person(0.7).next_to(g[1], UP, buff=0.12) for g in gates]
        spark = Spark(line, 0)
        spark.power.set_value(1)
        time, whole = 1.7, line.total
        part = lambda x: (x + 4.1) / whole
        self.add(line, spark)
        self.play(spark.go(whole, time, linear), to(line.reach, whole, time, linear),
                  *(during(FadeIn, p, part(x) - 0.08, part(x) + 0.05, time) for p, x in zip(pods, spots)),
                  *(during(FadeIn, f, part(x), part(x) + 0.16, time, shift=DOWN * 0.4) for f, x in zip(files, spots)),
                  *(during(FadeIn, VGroup(g, p), part(x) - 0.08, part(x) + 0.08, time) for g, p, x in zip(gates, people, (-1.5, 5.3))))
        spark.power.set_value(0)
        self.play(FadeIn(words('Next: How Do You Call Several AI Platforms, and What If Something Fails?', 30, bold=True, width=13.2).move_to([0, -1.9, 0])), run_time=0.4)
