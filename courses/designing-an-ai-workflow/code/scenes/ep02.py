from stage import *
from theme import *


# ------------------------------------------------ text of this episode

def cell(text, size=26, color=INK, bold=False):
    """Like words(), with lines closer together."""
    return Text(text, font=FONT, font_size=size, color=color, weight=BOLD if bold else NORMAL, line_spacing=0.55)


def put(t, x, y):
    """Left edge at x; the block of one or more lines is centred on the height y, level with other blocks at y."""
    size, n, pitch = t.font_size, len(t.original_text.split('\n')), 0
    if n > 1:
        pitch = cell('x\nx', size).height - cell('x', size).height
    return seat(t, y - size * 0.0046 - (n - 1) * pitch / 2, x)


# ------------------------------------------------ the line of light that runs through the whole episode

def even(p, gap=0.06):
    """The same path with points at equal distances, so that light moves on it at an even speed."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(int(s[-1] / gap), 2) + 1)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1]), 0 * t], axis=1)


def bend(a, b, c, n=14):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c


def route(*corners, r=0.35):
    """Path through the corners, with round bends."""
    p = [np.array([x, y, 0.0]) for x, y in corners]
    out = [p[0][None]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        k = min(r, np.linalg.norm(u) / 2, np.linalg.norm(v) / 2)
        out.append(bend(b + normalize(u) * k, b, b + normalize(v) * k))
    return even(np.concatenate(out + [p[-1][None]]))


def bow(a, b, height):
    """Curved path from a to b that rises (or sinks) by height."""
    a, b = np.array([*a, 0.0]), np.array([*b, 0.0])
    return even(bend(a, (a + b) / 2 + UP * height * 2, b, 40))


def spot(p, s):
    i = min(max(s, 0), 1) * (len(p) - 1)
    k = min(int(i), len(p) - 2)
    return p[k] + (p[k + 1] - p[k]) * (i - k)


def cut(p, a, b):
    i, j = int(np.floor(a * (len(p) - 1))) + 1, int(np.ceil(b * (len(p) - 1)))
    return np.concatenate([spot(p, a)[None], p[i:j], spot(p, b)[None]])


class Flow(VGroup):
    """A line of light. `drawn`: how much of the dim line exists; `on`: how much of it is lit; `power`: brightness.
    Small pulses run along the lit part until calm()."""

    def __init__(self, path, color=MACHINE, dashed=False, drawn=1.0, on=0.0, pulses=True):
        super().__init__()
        self.path, self.dashed, self.clock, self.seen = path, dashed, 0.0, None
        self.long = 0.06 * (len(path) - 1)
        self.drawn, self.on, self.power = ValueTracker(drawn), ValueTracker(on), ValueTracker(1.0)
        self.dim = VMobject(stroke_color=QUIET, stroke_width=3)
        if dashed:
            self.dim = DashedVMobject(self.dim.set_points_as_corners(path), num_dashes=max(int(self.long / 0.24), 3))
        self.layers = VGroup(*(VMobject(stroke_color=color, stroke_width=w) for w in (20, 11, 5)))
        self.pulses = VGroup(*(VMobject(stroke_color=INK, stroke_width=5) for _ in range(int(self.long / 1.9) + 1 if pulses else 0)))
        self.add(self.dim, self.layers, self.pulses)
        self.add_updater(Flow.tick)
        self.tick(0)

    def tick(self, dt):
        self.clock += dt
        drawn, on, power = (t.get_value() for t in (self.drawn, self.on, self.power))
        if self.seen != (drawn, on, power):
            self.seen = (drawn, on, power)
            self.dim.set_stroke(opacity=0.5 if drawn > 0.01 else 0)
            if not self.dashed and drawn > 0.01:
                self.dim.set_points_as_corners(cut(self.path, 0, drawn))
            for m, o in zip(self.layers, (0.09, 0.2, 1.0)):
                m.set_stroke(opacity=o * power if on > 0.002 else 0)
                if on > 0.002:
                    m.set_points_as_corners(cut(self.path, 0, on))
        size, turn = 0.32 / self.long, max(len(self.pulses), 1) * 1.9
        for i, m in enumerate(self.pulses):
            s = ((self.clock * 2.4 + i * 1.9) % turn) / self.long
            m.set_stroke(opacity=0.8 * power if s + size < on else 0)
            if s + size < on:
                m.set_points_as_corners(cut(self.path, s, s + size))

    def share(self, x, y):
        """How far along the path the point nearest to (x, y) is."""
        return int(np.argmin(np.linalg.norm(self.path - np.array([x, y, 0]), axis=1))) / (len(self.path) - 1)

    def to(self, x=None, y=None, seconds=0.7):
        return self.on.animate(run_time=seconds, rate_func=smooth).set_value(1.0 if x is None else self.share(x, y))


class Spark(VGroup):
    """The point of light at the head of a flow."""

    def __init__(self, flow, color=MACHINE):
        super().__init__(*(Circle(r, stroke_width=0, fill_color=color, fill_opacity=o) for r, o in ((0.36, 0.08), (0.25, 0.16), (0.16, 0.5))),
                         Circle(0.085, stroke_width=0, fill_color=INK, fill_opacity=1))
        self.ride(flow)

    def ride(self, flow):
        self.clear_updaters()
        self.add_updater(lambda m: m.move_to(spot(flow.path, flow.on.get_value())), call_updater=True)
        return self


def calm(scene):
    """Everything stops: no pulses, no drifting. For reading."""
    for top in scene.mobjects:
        for m in top.get_family():
            m.clear_updaters()
            if isinstance(m, Flow):
                m.pulses.set_stroke(opacity=0)


# ------------------------------------------------ glowing parts

class Pod(VGroup):
    """A glass panel with a glowing edge. look(0–1) sets how bright it is."""

    def __init__(self, x0, x1, y0, y1, color=MACHINE, level=0.3, dark=0.0):
        super().__init__()
        box = lambda **kw: RoundedRectangle(corner_radius=0.14, width=x1 - x0, height=y1 - y0, **kw).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])
        self.dark = dark
        self.body = box(stroke_width=0, fill_color=BLACK if dark else color, fill_opacity=dark or 0.1)
        self.edges = VGroup(*(box(stroke_color=color, stroke_width=w, fill_opacity=0) for w in (18, 9, 2.5)))
        k, d = min(0.42, (y1 - y0) / 3), 0.14
        self.marks = VGroup(*(VMobject(stroke_color=color, stroke_width=6).set_points_as_corners(np.concatenate([[[x, y + k * v, 0]], bend(np.array([x, y + d * v, 0]), np.array([x, y, 0]), np.array([x + d * h, y, 0])), [[x + k * h, y, 0]]]))
                              for x, y, h, v in ((x0, y1, 1, -1), (x1, y0, -1, 1))))
        self.add(self.body, self.edges, self.marks)
        self.look(level)

    def look(self, level):
        if not self.dark:
            self.body.set_fill(opacity=0.05 + 0.1 * level)
        for m, o in zip(self.edges, (0.08, 0.16, 0.9)):
            m.set_stroke(opacity=o * level)
        self.marks.set_stroke(opacity=min(1, 0.15 + level))
        return self


class Node(VGroup):
    """A station on the line."""

    def __init__(self, x, y, color=MACHINE, size=0.17, level=0.0):
        super().__init__()
        self.tint = color
        self.halo = Circle(size * 1.9, stroke_width=0, fill_color=color)
        self.ring = Circle(size, stroke_width=4, fill_color=BACKGROUND, fill_opacity=1)
        self.core = Circle(size * 0.5, stroke_width=0, fill_color=INK)
        self.add(self.halo, self.ring, self.core).move_to([x, y, 0])
        self.look(level)

    def look(self, level):
        self.halo.set_fill(opacity=0.22 * level)
        self.ring.set_stroke(self.tint if level > 0.5 else QUIET, opacity=1)
        self.core.set_fill(opacity=level)
        return self


def ping(x, y, color=MACHINE, size=0.3, seconds=0.6):
    """A ring that spreads and disappears: something has arrived."""
    return FadeOut(Circle(size, stroke_color=color, stroke_width=4).move_to([x, y, 0]), scale=2.6, run_time=seconds)


def space(motes=16):
    """Faint grid and slow drifting points behind everything."""
    grid = VGroup(*(Line([x, -4, 0], [x, 4, 0], stroke_color=MACHINE, stroke_width=1, stroke_opacity=0.07) for x in np.arange(-6.3, 7, 0.9)),
                  *(Line([-7.2, y, 0], [7.2, y, 0], stroke_color=MACHINE, stroke_width=1, stroke_opacity=0.07) for y in np.arange(-3.6, 4, 0.9)))
    dust = VGroup()
    for _ in range(motes):
        d = Dot([random.uniform(-7.1, 7.1), random.uniform(-3.9, 3.9), 0], radius=random.uniform(0.015, 0.028), color=MACHINE, fill_opacity=random.uniform(0.08, 0.2))
        d.pace = random.uniform(0.12, 0.4)
        dust.add(d)

    def drift(m, dt):
        for d in m:
            d.shift(RIGHT * d.pace * dt)
            if d.get_x() > 7.2:
                d.set_x(-7.2)
    dust.add_updater(drift)
    return VGroup(grid), dust


def late(share=0.45):
    """Rate function that starts after `share` of the time."""
    return lambda t: smooth(min(max((t - share) / (1 - share), 0), 1))


def pause_mark(size=0.62):
    ring = Circle(size / 2 + 0.08, stroke_color=QUIET, stroke_width=4, fill_color=BACKGROUND, fill_opacity=1)
    bars = VGroup(*(Rectangle(width=size * 0.15, height=size * 0.5, stroke_width=0, fill_color=QUIET, fill_opacity=1) for _ in range(2)))
    return VGroup(ring, bars.arrange(RIGHT, buff=size * 0.15).move_to(ring))


def play_mark(size=0.62):
    ring = Circle(size / 2 + 0.08, stroke_color=MACHINE, stroke_width=5, fill_color=interpolate_color(ManimColor(BACKGROUND), ManimColor(MACHINE), 0.25), fill_opacity=1)
    tip = Triangle(stroke_width=0, fill_color=INK, fill_opacity=1).rotate(-PI / 2).scale_to_fit_height(size * 0.52)
    return VGroup(ring, tip.move_to(ring).shift(RIGHT * 0.04))


def packet():
    """The call of s05 made small: one package with five parts."""
    box = RoundedRectangle(corner_radius=0.08, width=0.86, height=0.5, stroke_color=MACHINE, stroke_width=4, fill_color=BACKGROUND, fill_opacity=1)
    glow = box.copy().set_stroke(width=16, opacity=0.2).set_fill(opacity=0)
    bars = VGroup(*(Rectangle(width=0.08, height=0.26, stroke_width=0, fill_color=INK, fill_opacity=1) for _ in range(5))).arrange(RIGHT, buff=0.055)
    return VGroup(glow, box, bars.move_to(box))


def diamond(x, y, size=0.27):
    return Square(size, stroke_width=0, fill_color=PERSON, fill_opacity=1).rotate(PI / 4).move_to([x, y, 0])


# ------------------------------------------------ boards

class S05(Shot):
    """One call is one package: the line runs through five bays and leaves the last one with two files."""

    def play_shot(self):
        tag = seat(words('Teaching example', NOTE, QUIET), 3.17, -6.42)
        pill = RoundedRectangle(corner_radius=0.2, width=tag.width + 0.4, height=0.5, stroke_color=QUIET, stroke_width=2).move_to([tag.get_x(), 3.26, 0])
        head = title('One call: independent review').shift(RIGHT * (pill.get_right()[0] + 0.3 + 6.6))

        a, b, c = (2.66, 0.66), (0.4, -1.16), (-1.42, -2.4)       # top and bottom of the three storeys
        la, lb, lc = a[0] - 0.56, b[0] - 0.56, c[0] - 0.62          # the line, under the names
        bays = [('Role', -6.55, -1.2, a), ('Rules', -1.0, 6.55, a), ('Task', -6.55, 2.25, b), ('Input files', 2.45, 6.55, b), ('Required output files', -6.55, -1.75, c)]
        inside = ["Independent reviewer.\nYou didn't write the draft.\nDon't rewrite it.",
                  "Don't invent facts.\nPoint to the place of every problem.\nNo evidence: write \"not verified\".",
                  'Does the draft answer the question in the plan?\nIs every claim supported?',
                  'plan.md, sources.md,\nresults.md, draft.md']
        pods = [Pod(x0, x1, y1, y0, level=0.25) for _, x0, x1, (y0, y1) in bays]
        names = [seat(cell(n, 28, bold=True), y0 - 0.42, x0 + 0.25) for n, x0, x1, (y0, y1) in bays]
        texts = [put(cell(t), x0 + 0.25, (y0 - 0.56 + y1) / 2 - 0.02) for t, (_, x0, x1, (y0, y1)) in zip(inside, bays)]

        shell = [(-6.72, a[0] + 0.12), (6.72, a[0] + 0.12), (6.72, b[1] - 0.12), (-1.58, b[1] - 0.12), (-1.58, c[1] - 0.12), (-6.72, c[1] - 0.12), (-6.72, a[0] + 0.12)]
        hull = VGroup(*(VMobject(stroke_color=MACHINE, stroke_width=w, stroke_opacity=o).set_points_as_corners(route(*shell, r=0.2)) for w, o in ((16, 0.08), (3, 0.55))))

        ga, gb = (a[1] + b[0]) / 2, (b[1] + c[0]) / 2
        line = Flow(route((-7.3, la), (6.95, la), (6.95, ga), (-6.95, ga), (-6.95, lb), (6.95, lb), (6.95, gb), (-6.95, gb), (-6.95, lc), (-1.62, lc), r=0.14), drawn=0)
        ends = [(-1.2, la), (6.55, la), (2.25, lb), (6.55, lb), (-1.62, lc)]
        up, down = -1.62, -2.42
        outs = [Flow(route((-1.62, lc), (-1.3, lc), (-1.3, y), (-0.95, y), r=0.12), drawn=0) for y in (up, down)]
        icons = [file('x', 0.5)[0].move_to([-0.68, y, 0]) for y in (up, down)]
        notes = [put(cell('review.md: pass or revise, with reasons'), -0.32, up), put(cell('report.json: done or blocked.\nIf blocked, ask a question.'), -0.32, down)]

        # 1  the line links five empty bays
        self.add(*space(), *pods, line, *outs)
        self.play(FadeIn(tag), FadeIn(pill), FadeIn(head, shift=RIGHT * 0.3), FadeIn(hull), run_time=0.3)
        self.play(line.drawn.animate(rate_func=linear).set_value(1), LaggedStart(*(FadeIn(n, shift=RIGHT * 0.2) for n in names), lag_ratio=0.45), run_time=1.2)

        # 2-5  the light enters one bay per sentence
        spark = Spark(line)
        self.add(spark)
        for i in range(4):
            self.at(i + 2)
            self.play(line.to(*ends[i], seconds=0.85), pods[i].animate(run_time=0.85, rate_func=late(0.3)).look(1), names[i].animate(run_time=0.4).set_color(PERSON),
                      *([names[i - 1].animate(run_time=0.4).set_color(INK), pods[i - 1].animate(run_time=0.4).look(0.6)] if i else []),
                      FadeIn(texts[i], shift=RIGHT * 0.2, run_time=0.85, rate_func=late(0.45)))

        # 6  one bay, two files
        self.at(6)
        self.play(line.to(*ends[4], seconds=0.8), pods[4].animate(run_time=0.8, rate_func=late(0.4)).look(1), names[4].animate(run_time=0.4).set_color(PERSON),
                  names[3].animate(run_time=0.4).set_color(INK), pods[3].animate(run_time=0.4).look(0.6))
        for out, icon, text, when in zip(outs, icons, notes, (0.9, 2.05)):
            self.at(6, after=when)
            out.drawn.set_value(1)
            self.play(out.to(seconds=0.3), run_time=0.3)
            self.play(FadeIn(icon, scale=0.6), FadeIn(text, shift=RIGHT * 0.2), ping(-0.68, icon.get_y()), run_time=0.45)


class S08(Shot):
    """Who does what: the line lights four stations, the last one is a person."""

    def play_shot(self):
        head = title('Who does what')
        date = seat(words('Checked 27 December 2026', NOTE, QUIET), 3.12).set_x(6.6, RIGHT)
        top, turn, low, px, first = 2.05, 0.2, -0.42, 0.95, -4.5

        main = Flow(route((-7.3, top), (6.9, top), (6.9, turn), (-6.9, turn), (-6.9, low), (px - 0.38, low), r=0.3))
        last = Flow(route((px, low - 0.3), (px, -2.42)), PERSON)
        nodes = [Node(first, top), Node(-6.3, low), Node(-2.3, low)]
        who = person(0.62, QUIET).move_to([px, low + 0.02, 0])
        gates, stop = [diamond(px, y).set_fill(QUIET) for y in (-1.16, -1.76)], Node(px, -2.42, PERSON, 0.12)

        n1, d1 = seat(cell('Claude Code, Codex', 30, bold=True), 2.3, first + 0.4), seat(cell('Plan, write, review', 28), 2.3, first + 5.1)
        n2, d2 = seat(cell('Open models on\nyour computer', 28, bold=True), -1.5, -6.45), seat(cell('Pictures and voices\nfor a course'), -2.52, -6.45)
        n3, d3 = seat(cell('Program', 28, bold=True), -1.04, -2.45), seat(cell('Starts steps,\ncompares results'), -2.06, -2.45)
        n4 = seat(cell('You', 30, PERSON, bold=True), low - 0.12, px + 0.5)
        d4 = [put(cell(t), px + 0.4, y) for t, y in (('Gate 1: approve the plan', -1.16), ('Gate 2: accept the result', -1.76), ('Questions only you can answer', -2.42))]

        def command(tool, x0, x1):
            t = Text(tool + ' "<your call>"', font=MONO, font_size=33, color=INK)
            return Pod(x0, x1, 0.96, 1.82, level=0.9, dark=0.45), seat(t, 1.29).set_x((x0 + x1) / 2)

        one, two = command('claude -p', -6.6, -0.12), command('codex exec', 0.12, 6.6)
        calls = [c[1][-len('<yourcall>"'):-1] for c in (one, two)]
        short = seat(words('Short form. Writing files needs an extra permission option: see the handout.', NOTE, INK, width=12.7), 0.5, -6.45)

        # 1  the two platforms
        spark = Spark(main)
        self.add(*space(), main, last, *nodes, who, *gates, stop, spark)
        self.play(FadeIn(head, shift=RIGHT * 0.3), FadeIn(date), main.to(first, top, 0.5), run_time=0.5)
        self.play(nodes[0].animate.look(1), ping(first, top), FadeIn(n1, shift=RIGHT * 0.2), FadeIn(d1, shift=RIGHT * 0.2), run_time=0.5)

        # 2  one command each; the package with all five parts goes into this station only
        self.at(2)
        self.play(*(FadeIn(m) for c in (one, two) for m in c), run_time=0.4)
        pack, way = packet().move_to([-7.7, top, 0]), ValueTracker(-7.7)
        pack.add_updater(lambda m: m.set_x(way.get_value()))
        self.add(pack)
        self.play(way.animate.set_value(first), *(c.animate.set_color(PERSON) for c in calls), FadeIn(short), run_time=1.1)
        pack.clear_updaters()
        self.play(FadeOut(pack, scale=0.3), ping(first, top), *(Indicate(c, color=PERSON, scale_factor=1.08) for c in calls), run_time=0.7)

        # 3-4  this computer
        self.at(3)
        self.play(main.to(-6.3, low, 0.9), run_time=0.9)
        self.play(nodes[1].animate.look(1), ping(-6.3, low), FadeIn(n2, shift=UP * 0.15), FadeIn(d2, shift=UP * 0.15), run_time=0.45)
        self.at(4)
        self.play(main.to(-2.3, low, 0.5), run_time=0.5)
        self.play(nodes[2].animate.look(1), ping(-2.3, low), FadeIn(n3, shift=UP * 0.15), FadeIn(d3, shift=UP * 0.15), run_time=0.45)

        # 5  the person
        self.at(5)
        self.play(main.to(seconds=0.4), run_time=0.4)
        self.remove(spark)
        self.play(who.animate.set_color(PERSON), ping(px, low, PERSON), FadeIn(n4, shift=RIGHT * 0.2), run_time=0.3)
        self.play(last.to(seconds=1.2), *(g.animate(run_time=1.2, rate_func=late(s)).set_fill(PERSON) for g, s in zip(gates, (0.15, 0.4))), stop.animate(run_time=1.2, rate_func=late(0.7)).look(1),
                  *(FadeIn(d, shift=RIGHT * 0.2, run_time=1.2, rate_func=late(s)) for d, s in zip(d4, (0.15, 0.4, 0.65))))


class S13(Shot):
    """Nine stops, nine restarts; the light still waits in front of Gate 2."""

    def play_shot(self):
        y, gx = 0.35, 4.85
        head = title('Real case: one paper')
        count = seat(words('9 usage limits in 4 days', H1, bold=True), 1.5, -6.6)
        xs = [-6.2 + i * 1.02 for i in range(9)]
        line = Flow(route((-7.3, y), (gx - 1.1, y)))
        marks = [pause_mark().move_to([x, y, 0]) for x in xs]
        remark = seat(words('Marks show the count, not the timing', NOTE, QUIET), -0.72, -6.6)
        goes_on = seat(words('Continued after each reset', H2, MACHINE, bold=True), -1.7, -6.6)
        g2 = gate('Gate 2').move_to([gx, y, 0])
        halo = VGroup(*(Square(s, stroke_width=0, fill_color=PERSON, fill_opacity=0.1).rotate(PI / 4).move_to(g2) for s in (1.72, 1.98)))
        asof = seat(words('As of 27 December 2026', 26, INK, width=3.9), 1.85).set_x(gx)
        state = [seat(words('Gate 2: waiting', BODY, PERSON, bold=True), -1.45).set_x(gx), seat(words('Not published', BODY, bold=True), -2.05).set_x(gx)]

        # 1  the count, on a dark line
        self.add(*space(), line)
        self.play(FadeIn(head, shift=RIGHT * 0.3), FadeIn(remark), FadeIn(g2.set_opacity(0.3)), run_time=0.4)
        self.play(LaggedStart(*(FadeIn(m, scale=0.6) for m in marks), lag_ratio=0.3), run_time=1.6)
        self.play(FadeIn(count, shift=UP * 0.15), run_time=0.4)

        # 2  the light stops at every mark and goes on
        self.at(2)
        spark = Spark(line)
        self.add(spark)
        beat = self.left(2) / 9
        for i, (x, m) in enumerate(zip(xs, marks)):
            self.play(line.to(x, y, beat * 0.5), *([FadeIn(goes_on, run_time=beat * 0.5)] if i == 0 else []), run_time=beat * 0.5)
            self.play(Transform(m, play_mark().move_to(m)), run_time=beat * 0.5)

        # 3  it stops in front of Gate 2 and does not pass
        self.at(3)
        self.play(line.to(gx - 1.32, y, 0.6), g2.animate(run_time=0.6, rate_func=late(0.4)).set_opacity(1), FadeIn(asof), run_time=0.6)
        self.play(FadeIn(halo), ping(gx, y, PERSON, 0.8), FadeIn(state[0], shift=UP * 0.15), run_time=0.45)
        self.bring_to_back(halo)
        self.at(3, after=1.6)
        self.play(FadeIn(state[1], shift=UP * 0.15), run_time=0.4)


class S14(Shot):
    """How the case was run, and what both vendors write; everything stands still for eight seconds of reading."""

    def play_shot(self):
        head = title('How the real case was run')
        how = seat(words('Command-line tools, signed in with subscription accounts', BODY, width=13), 2.32, -6.6)
        rail, mid = 1.92, 0.36
        left, right = Pod(-6.6, -0.45, -0.88, 1.6, level=0.3), Pod(0.45, 6.6, -0.88, 1.6, level=0.3)
        below, amber = Pod(-6.6, 6.6, -2.8, -1.3, level=0.3), Pod(-6.6, 6.6, -2.8, -1.3, PERSON, level=1)
        openai = put(cell('OpenAI docs: API keys\nare the recommended\ndefault for automation.', 28), -6.3, mid)
        claude = put(cell("Anthropic docs: claude -p on\na plan login uses your plan's\nlimits. Those limits assume\nordinary, individual use.", 28), 0.75, mid)
        check = put(cell('Checked 27 December 2026.\nRead the current terms for your own account.', BODY), -6.25, -2.05)
        trunk = Flow(route((-7.3, rail), (0, rail), (0, -1.3)))
        arms = [Flow(route((0, mid), (x, mid))) for x in (-0.45, 0.45)]
        spark = Spark(trunk)

        # 1  how it was run; the line reaches both panels
        self.add(*space(), trunk, *arms, left, right, below, spark)
        self.play(FadeIn(head, shift=RIGHT * 0.3), FadeIn(how, shift=RIGHT * 0.2), run_time=0.5)
        self.play(trunk.to(0, mid, 1.2), run_time=1.2)
        self.play(*(a.to(seconds=0.35) for a in arms), run_time=0.35)

        # 2  all advice at once, then stillness for reading
        self.at(2)
        self.play(trunk.to(seconds=0.5), left.animate.look(1), right.animate.look(1), below.animate.look(1), FadeIn(openai), FadeIn(claude), FadeIn(check), run_time=0.5)
        self.remove(spark)
        calm(self)

        # 3  the reminder
        self.at(3)
        self.play(FadeOut(below), FadeIn(amber), check.animate.set_color(PERSON), run_time=0.5)


class S18(Shot):
    """At most two rounds; then the cause, an earlier step, and only then the person."""

    def play_shot(self):
        y, h = 0.0, 0.68
        tag = seat(words('Teaching example', NOTE, QUIET), -2.72, -6.6)

        def station(text, x, w, level=0.35):
            t = cell(text, 30, bold=True).move_to([x, y, 0])
            return Pod(x - w / 2, x + w / 2, y - h, y + h, level=level), t

        early, rework, review, cause = station('Earlier\nstep', -5.7, 1.8), station('Rework', -3.15, 1.9), station('Independent\nreview', 0.25, 3.0), station('Find the\ncause', 5.6, 2.2)
        out, back = Flow(bow((0.25, y - h), (-3.15, y - h), -0.8), dashed=True, pulses=False), Flow(bow((-3.15, y + h), (0.25, y + h), 0.8), dashed=True, pulses=False)
        limit = seat(words('At most 2 rounds', H2, bold=True), 1.78).set_x(-1.45)
        leave = Flow(route((1.8, y), (4.45, y)), dashed=True)
        home = Flow(route((5.6, y + h), (5.6, 2.85), (-5.7, 2.85), (-5.7, y + h), r=0.6), dashed=True)
        still = Flow(route((5.6, y - h), (5.6, -1.42)), dashed=True)
        fails = seat(cell('If it still fails', 26), y + 0.25).set_x(3.12)
        who, ask = person(0.85).move_to([5.6, -1.95, 0]), seat(words('Still stuck: ask the person', H2, PERSON, bold=True), -2.1).set_x(4.95, RIGHT)

        # 1  two rounds, then the light stops
        self.add(*space(), out, back, *review, *rework, tag, limit)
        review[0].look(1)
        spark = Spark(out)
        self.add(spark)
        beat = (self.lines[0][1] + 0.1 - self.now) / 4
        for lap in range(2):
            out.on.set_value(0)
            back.on.set_value(0)
            for flow, there in ((out, rework), (back, review)):
                spark.ride(flow)
                self.play(flow.to(seconds=beat), there[0].animate(run_time=beat, rate_func=late(0.5)).look(1), run_time=beat)

        # 2  the condition, the cause, the place to restart
        self.at(2)
        self.add(leave)
        spark.ride(leave)
        self.play(*(m.power.animate.set_value(0.25) for m in (out, back)), rework[0].animate.look(0.25), rework[1].animate.set_opacity(0.55), FadeIn(fails), FadeIn(VGroup(*cause)), run_time=0.5)
        self.play(leave.to(seconds=0.7), run_time=0.7)
        self.play(cause[0].animate.look(1), ping(5.6, y, size=0.5), run_time=0.4)
        self.at(2, after=2.15)
        self.add(home, still)
        spark.ride(home)
        self.play(home.to(seconds=1.0), FadeIn(VGroup(*early), run_time=0.4), FadeIn(who, run_time=0.4), FadeIn(ask, run_time=0.4))
        self.play(early[0].animate.look(1), ping(-5.7, y, size=0.5), run_time=0.4)


class S24(Shot):
    """One line, three branches: what happened, what to do, why."""

    def play_shot(self):
        xa, xb, xc = -5.95, -2.65, 3.4
        rails = (1.32, 0.0, -2.6)
        head = title('Three failures, three responses')
        heads = [seat(cell(t, 26, MACHINE, bold=True), 2.52, x) for t, x in (('What happened', xa), ('What to do', xb), ('Why', xc))]
        above = lambda t, x, r: seat(t, r + 0.3, x)
        what = [above(cell(t, bold=True), xa, r) for t, r in zip(('Usage limit', 'Not good\nenough', 'Only a person\ncan decide'), rails)]
        do = [[above(cell('Switch platform,\nor wait and continue'), xb, rails[0])],
              [above(cell('Independent review sends it back'), xb, rails[1]), seat(cell('At most 2 rounds, then find the cause.', 22), -0.48, xb), seat(cell('Still stuck: ask the person', bold=True), -0.98, xb)],
              [above(cell('Stop, report "blocked", ask'), xb, rails[2])]]
        why = [above(cell(t), xc, r) for t, r in zip(('Only capacity\nis missing.', 'The content\nmust change.', "Another AI doesn't\nhave the answer\neither."), rails)]
        rows = [[a, *b, c] for a, b, c in zip(what, do, why)]

        fork = -6.55
        lanes = [Flow(route((-7.3, rails[1]), (fork, rails[1]), (fork, r), (6.75, r), r=0.25) if r != rails[1] else route((-7.3, r), (6.75, r))) for r in rails]
        stops = [[Node(x + 0.1, r, size=0.12) for x in (xa, xb, xc)] for r in rails]
        who = person(0.5).move_to([xb + 0.2, rails[2] - 0.06, 0])
        stops[2][1] = who
        plate = Circle(0.36, stroke_width=0, fill_color=BACKGROUND, fill_opacity=1).move_to(who)
        again = Flow(bow((xb + 0.1, -0.12), (xa + 0.1, -0.12), -0.62), dashed=True, pulses=False)
        tip = Triangle(stroke_width=0, fill_color=MACHINE, fill_opacity=1).scale_to_fit_height(0.2).move_to([xa + 0.14, -0.24, 0]).rotate(0.35).set_opacity(0)

        for row in rows:
            for t in row:
                t.set_opacity(0.6)
        self.add(*space(), *lanes, again, *(n for s in stops[:2] for n in s), stops[2][0], stops[2][2], plate, who, tip, head, *heads, *(t for row in rows for t in row))
        sparks = [Spark(m) for m in lanes]
        bright = lambda i: [t.animate(run_time=0.4).set_opacity(1) for t in rows[i]]

        # 1  a short stop, then on
        self.until(0.15)
        self.add(sparks[0])
        self.play(lanes[0].to(xb + 0.1, rails[0], 0.9), stops[0][0].animate(run_time=0.5).look(1), *bright(0))
        self.play(stops[0][1].animate.look(1), ping(xb + 0.1, rails[0], size=0.2), run_time=0.5)
        self.play(lanes[0].to(seconds=0.6), stops[0][2].animate(run_time=0.5).look(1))

        # 2  the review sends it back
        self.at(2)
        self.add(sparks[1])
        self.play(lanes[1].to(xb + 0.1, rails[1], 0.8), stops[1][0].animate(run_time=0.5).look(1), *bright(1))
        self.play(stops[1][1].animate.look(1), ping(xb + 0.1, rails[1], size=0.2), run_time=0.3)
        sparks[1].ride(again)
        self.play(again.to(seconds=1.0), tip.animate(run_time=1.0, rate_func=late(0.8)).set_opacity(1))

        # 3  the light stops in front of the person
        self.at(3)
        self.add(sparks[2])
        self.play(lanes[2].to(xb - 0.42, rails[2], 1.0), stops[2][0].animate(run_time=0.5).look(1), *bright(2))
        self.play(ping(*who.get_center()[:2], PERSON), run_time=0.6)

        # the reasons; then six seconds without any movement
        self.until(self.lines[2][1] - 0.15)
        self.remove(*sparks)
        self.play(*(m.on.animate.set_value(1) for m in lanes), stops[1][2].animate.look(1), stops[2][2].animate.look(1),
                  *(t.animate.set_color(PERSON) for t in why), heads[2].animate.set_color(PERSON), run_time=0.32)
        calm(self)


class S28(Shot):
    """Three claims pass the check; only evidence lights a claim."""

    def play_shot(self):
        y, gx, xs = -0.35, 5.75, (-4.5, -0.7, 3.1)
        tag = seat(words('Teaching example', NOTE, QUIET), -2.72, -6.6)
        line = Flow(route((7.4, y), (-7.4, y)), on=1)

        def half(start, colours=((20, 0.1), (11, 0.22), (5, 1.0))):
            arc = lambda **kw: Arc(1, start, PI, **kw).stretch(0.42, 0).stretch(1.15, 1)
            return VGroup(*(arc(stroke_color=MACHINE, stroke_width=w, stroke_opacity=o) for w, o in colours)).shift([gx, y, 0])

        far, near = half(-PI / 2), half(PI / 2)
        for g in (far, near):                               # both halves share the axis x = gx
            g.shift(RIGHT * (gx - (g[2].get_left()[0] if g is far else g[2].get_right()[0])))
        check = seat(words('Check', BODY, MACHINE, bold=True), y + 1.42).set_x(gx)
        files = [file('x', 1.05)[0].move_to([x, 1.85, 0]) for x in xs[:2]]
        proof = [seat(words('Evidence', 28, MACHINE, bold=True), 2.65).set_x(x) for x in xs[:2]]
        links = [Flow(route((x, 1.24), (x, y + 0.36))) for x in xs[:2]]
        for m in links:
            m.drawn.set_value(0)
        claims = [Circle(0.36, stroke_color=QUIET, stroke_width=6, fill_color=BACKGROUND, fill_opacity=1).move_to([7.7, y, 0]) for _ in xs]
        labels = [seat(words(f'Claim {c}', BODY, bold=True), y - 1.0).set_x(x) for c, x in zip('ABC', xs)]
        missing = seat(words('not verified', H2, INK, bold=True), y - 1.65).set_x(xs[2])

        self.add(*space(), line, far, *claims, near, check, *files, *proof, *links, tag)

        # 1  two claims meet their evidence
        beat = (self.lines[0][1] + 0.1 - self.now) / 2
        for i in (0, 1):
            self.play(claims[i].animate.set_x(xs[i]), FadeIn(labels[i], rate_func=late(0.6)), run_time=beat * 0.6, rate_func=smooth)
            links[i].drawn.set_value(1)
            self.play(links[i].to(seconds=beat * 0.4), run_time=beat * 0.4)
            if i == 0:
                claims[0].set_stroke(MACHINE).set_fill(MACHINE, 1)
            else:
                claims[1].set_stroke(MACHINE).set_fill(MACHINE, 1)

        # 2  the third one finds none and stays hollow
        self.at(2)
        self.play(ping(xs[1], y, size=0.4), claims[2].animate.set_x(xs[2]), FadeIn(labels[2], rate_func=late(0.5)), run_time=0.7)
        self.play(FadeIn(missing, shift=UP * 0.15), run_time=0.35)

        # 3  the check is over; the open claim stays open
        self.at(3)
        self.play(*(FadeOut(m) for m in (far, near, check)), run_time=0.6)


class S31(Shot):
    """The line ends in two tasks and three next courses."""

    def play_shot(self):
        head, x = title('Your turn'), -6.3
        ya, yb, rail, box = 2.2, 0.6, -0.6, -1.36
        one = [seat(words('1. Pick one step. Write its call.', H2, bold=True), ya - 0.13, x + 0.55), seat(words('Role, rules, task, input files, required output files', 30, MACHINE), ya - 0.77, x + 0.55)]
        two = [seat(words('2. Plan for each failure.', H2, bold=True), yb - 0.13, x + 0.55), seat(words('Usage limit, not good enough, only a person can decide', 30, MACHINE, width=12.2), yb - 0.77, x + 0.55)]
        nodes = [Node(x, ya, size=0.22), Node(x, yb, size=0.22)]
        spots = (-2.85, 0.75, 4.35)
        ends = [Flow(route((x, yb), (x, rail), (s, rail), (s, box + 0.42), r=0.3), pulses=s == spots[-1]) for s in spots]
        stem = Flow(route((-7.3, ya), (x, ya), (x, yb), r=0.05))
        pods = [Pod(s - 1.6, s + 1.6, box - 0.42, box + 0.42, level=0.25) for s in spots]
        names = [seat(words(t, BODY, bold=True), box - 0.13).set_x(s) for t, s in zip(('Software', 'Research', 'Course'), spots)]
        after = seat(words('Next:', H2, bold=True), box - 0.13, -6.45)
        small = [seat(words(t, NOTE, QUIET), y, -6.6) for t, y in (('Nora and Leo are fictional characters generated with AI.', -2.32), ('Commands and terms checked 27 December 2026.', -2.76))]
        for n in names:
            n.set_opacity(0.5)

        # 1  the call
        self.add(*space(), stem, *ends, *pods, *nodes, *small, *names)
        spark = Spark(stem)
        self.add(spark)
        self.play(FadeIn(head, shift=RIGHT * 0.3), stem.to(x, ya, 0.45), run_time=0.45)
        self.play(nodes[0].animate.look(1), ping(x, ya), FadeIn(one[0], shift=RIGHT * 0.2), run_time=0.4)
        self.at(1, after=1.2)
        self.play(FadeIn(one[1], shift=RIGHT * 0.2), run_time=0.4)

        # 2  the failures
        self.at(2)
        self.play(stem.to(seconds=0.4), FadeIn(two[0], shift=RIGHT * 0.2), run_time=0.4)
        self.play(nodes[1].animate.look(1), ping(x, yb), FadeIn(two[1], shift=RIGHT * 0.2), run_time=0.4)

        # 3  the next courses
        self.at(3)
        spark.ride(ends[2])
        self.play(FadeIn(after), *(m.to(seconds=0.9 + 0.35 * i) for i, m in enumerate(ends)),
                  *(p.animate(run_time=0.9 + 0.35 * i, rate_func=late(0.7)).look(1) for i, p in enumerate(pods)),
                  *(n.animate(run_time=0.9 + 0.35 * i, rate_func=late(0.7)).set_opacity(1) for i, n in enumerate(names)))
        self.play(FadeOut(spark), ping(spots[2], box, size=0.5), run_time=0.4)
