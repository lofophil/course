from stage import *
from theme import *


# ------------------------------------------------ parts of this episode

HOT = 'Summer'        # the season in which the new thermometer reads higher, as spoken in s02, s04 and s21


class Thermo(VGroup):
    """A thermometer without a scale. Old: blue, round bulb. New: orange, square bulb. level is 0 to 1."""

    def __init__(self, level, new=False, height=2.6):
        super().__init__()
        c, self.k = WARM if new else COOL, height
        w = 0.15 * height
        self.tube = RoundedRectangle(width=w, height=height, corner_radius=w / 2.05, color=INK, stroke_width=2.5, fill_color=BACKGROUND, fill_opacity=1)
        bulb = Square(w * 1.75, color=c, fill_opacity=1, stroke_width=0) if new else Circle(w * 0.98, color=c, fill_opacity=1, stroke_width=0)
        bulb.move_to(self.tube.get_bottom())
        self.fluid = Rectangle(width=w * 0.52, height=self.tall(level), stroke_width=0, fill_color=c, fill_opacity=1).move_to(self.tube.get_bottom(), aligned_edge=DOWN)
        self.add(self.tube, bulb, self.fluid)

    def tall(self, level):
        return self.k * (0.12 + 0.76 * level)

    def top(self, level):
        """Height on the picture of the liquid at this level."""
        return self.tube.get_bottom()[1] + self.tall(level)

    def rise(self, level):
        return self.fluid.animate.stretch_to_fit_height(self.tall(level), about_edge=DOWN)


def pair(old, new, height=2.6, gap=1.7):
    """Two thermometers side by side: out[0] old, out[1] new."""
    return VGroup(Thermo(old, False, height).shift(LEFT * gap / 2), Thermo(new, True, height).shift(RIGHT * gap / 2))


def across(two, level, reach=0.45, color=INK):
    """Dashed level line through both thermometers."""
    y = two[0].top(level)
    return DashedLine([two.get_left()[0] - reach, y, 0], [two.get_right()[0] + reach, y, 0], color=color, stroke_width=3, dash_length=0.12)


def bar(x0, x1, y, color, height=0.55, solid=True):
    """A period on a time axis. Corrected or parallel periods are outlined, not filled."""
    return Rectangle(width=x1 - x0, height=height, color=color, stroke_width=3, fill_color=color, fill_opacity=0.75 if solid else 0.15).move_to([(x0 + x1) / 2, y, 0])


def lines(items, size=LABEL, buff=0.2, color=INK):
    return VGroup(*(words(t, size, color) for t in items)).arrange(DOWN, buff=buff, aligned_edge=LEFT)


def mono(text, size=26, color=INK, bold=False):
    return Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL)


# ------------------------------------------------ shots

class S02(Shot):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, max(self.left(1) * 0.80, 2.0))
        lock = target_frame(scene[1].station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.5), run_time=0.35)

        self.at(2)
        head = heading('(b)', 'What if?')
        key = VGroup(*legend([('Old thermometer', COOL, 'circle'), ('New thermometer', WARM, 'square')])).arrange(RIGHT, buff=0.6).move_to([6.6, 3.32, 0], aligned_edge=RIGHT)
        panels, pairs = VGroup(), []
        for name, x, level in (('Winter', -3.35, 0.30), (HOT, 3.35, 0.62)):
            b = box(6.4, 4.75, MUTED, 0.05).move_to([x, 0.2, 0])
            p = pair(level, level, 3.0).move_to([x, -0.35, 0])
            pairs.append(p)
            panels.add(VGroup(b, words(name, TITLE, INK, True).next_to(b.get_top(), DOWN, buff=0.25), p, across(p, level)))
        source = note(ILLUSTRATION + ' · ' + SIMULATED)
        self.play(FadeOut(scene), FadeOut(lock), FadeIn(panels), FadeIn(head), FadeIn(key), FadeIn(source), run_time=0.5)
        # "but in summer": the new one climbs
        self.at(2, 2.1)
        hot = pairs[1]
        high = DashedLine([hot[1].get_left()[0] - 0.25, hot[1].top(0.92), 0], [hot.get_right()[0] + 0.45, hot[1].top(0.92), 0], color=WARM, stroke_width=3, dash_length=0.12)
        self.play(hot[1].rise(0.92), run_time=0.9)
        x = hot.get_right()[0] + 0.35
        rise = DoubleArrow([x, hot[1].top(0.62), 0], [x, hot[1].top(0.92), 0], buff=0.03, color=WARM, stroke_width=5, tip_length=0.18)
        self.play(FadeIn(high), GrowFromCenter(rise), FadeIn(target_frame(hot[1], buff=0.14, arm=0.2)), run_time=0.4)


class S07(Shot):
    def play_shot(self):
        self.add(backdrop())                                 # a real paper: no simulated-data note until sentence 3
        head = heading('(a)', 'Paper check')
        title = words('A daily homogenized temperature\ndata set for Australia', 36, INK, True, line_spacing=0.85)
        who = words('Trewin (2013)', BODY, MUTED)
        doi = mono('DOI 10.1002/joc.3530', 30, COOL)
        ref = VGroup(title, who, doi).arrange(DOWN, buff=0.28, aligned_edge=LEFT)
        card = box(12.4, ref.height + 0.8, COOL).move_to([0, 0.95, 0])
        ref.move_to(card).align_to(card, LEFT).shift(RIGHT * 0.5)
        done = checklist(['Abstract checked'], 34, [True])
        todo = checklist(['Formula: not verified'], 34, [False])
        done.move_to([-6.2, -1.5, 0], aligned_edge=LEFT)
        todo.move_to([0.4, -1.5, 0], aligned_edge=LEFT)
        self.add(head)
        self.play(FadeIn(card), FadeIn(ref), run_time=0.5)
        self.at(1, 0.9)
        self.play(FadeIn(done, shift=RIGHT * 0.3), run_time=0.5)
        self.at(2)
        self.play(FadeIn(todo, shift=RIGHT * 0.3), run_time=0.4)
        lock = target_frame(todo)
        self.play(FadeIn(lock, scale=1.4), run_time=0.4)

        # the first three fields of one row of the method table
        self.at(3)
        w, left, top = (3.9, 3.6, 5.6), -6.55, 2.62
        head2, cells, names = heading('(b)', 'Method table'), VGroup(), VGroup()
        body = [lines(['WMO-No. 1245 (2020)', '§2.4.5 · p. 19'], LABEL),
                words('D(t) = X(t) − Y(t)', 30, INK, True, t2c={'X(t)': WARM, 'Y(t)': COOL}),
                lines(['t = day', 'X = new maximum (°C)', 'Y = old reference maximum (°C)', 'D = gap (°C)'], LABEL, 0.17)]
        x, mid = left, top - 0.7 - 1.13
        for name, cell, wide in zip(('Source', 'Formula', 'Variables and units'), body, w):
            names.add(seat(words(name, LABEL, COOL, True).move_to([x + 0.15, top - 0.35, 0], aligned_edge=LEFT), top - 0.35))
            cells.add(fit(cell, wide - 0.3).move_to([x + 0.15, mid, 0], aligned_edge=LEFT))
            x += wide
        body[2][1].set_color(WARM)
        body[2][2].set_color(COOL)
        rules = VGroup(*(Line([left, y, 0], [left + sum(w), y, 0], color=MUTED, stroke_width=s) for y, s in ((top, 3), (top - 0.7, 2), (top - 2.96, 3))))
        self.play(FadeOut(VGroup(head, card, ref, done, todo, lock)), FadeIn(head2), FadeIn(note()), run_time=0.4)
        self.play(FadeIn(rules), FadeIn(names), FadeIn(cells[0]), run_time=0.6)
        self.at(3, 2.6)
        self.play(FadeIn(cells[1]), run_time=0.5)
        self.play(FadeIn(cells[2]), run_time=0.5)

        # same day, one above the other
        axis = Arrow([-4.6, -2.05, 0], [4.4, -2.05, 0], buff=0, color=MUTED, stroke_width=3, max_tip_length_to_length_ratio=0.03)
        day = words('t', LABEL, MUTED).next_to(axis, RIGHT, buff=0.15)
        xs, old = np.linspace(-3.6, 3.2, 5), [-1.55, -1.40, -1.62, -1.48, -1.58]
        dy = 0.78
        low = VGroup(*(mark('circle', COOL, 0.12).move_to([a, b, 0]) for a, b in zip(xs, old)))
        up = VGroup(*(mark('square', WARM, 0.12).move_to([a, b + dy, 0]) for a, b in zip(xs, old)))
        same = VGroup(*(DashedLine([a, -2.05, 0], [a, b - 0.12, 0], color=MUTED, stroke_width=2, dash_length=0.07) for a, b in zip(xs, old)))
        tags = VGroup(words('Y', LABEL, COOL, True).next_to(low[0], LEFT, buff=0.2), words('X', LABEL, WARM, True).next_to(up[0], LEFT, buff=0.2))
        self.play(FadeIn(axis), FadeIn(day), FadeIn(same), FadeIn(low), FadeIn(up), FadeIn(tags), run_time=0.5)
        self.at(4)
        gaps = VGroup(*(DoubleArrow([a, b + 0.1, 0], [a, b + dy - 0.1, 0], buff=0, color=INK, stroke_width=4, tip_length=0.14) for a, b in zip(xs, old)))
        d = VGroup(*(words('D', LABEL, INK, True).next_to(g, RIGHT, buff=0.12) for g in gaps))
        self.play(LaggedStart(*(FadeIn(VGroup(g, t)) for g, t in zip(gaps, d)), lag_ratio=0.15), run_time=0.8)


class S10(Shot):
    def play_shot(self):
        self.add(backdrop(), note(), heading('(c)', 'Method table · same row'))
        src = words('WMO-No. 1245 · §§2.1, 2.4, 2.4.5, 2.6 · pp. 10, 16, 19, 21', NOTE, MUTED).move_to([6.6, NOTE_Y, 0], aligned_edge=RIGHT)
        self.add(src)
        wide, xs = 4.25, (-4.45, 0, 4.45)
        cols = VGroup(*(box(wide, 4.95, MUTED, 0.05).move_to([x, 0.2, 0]) for x in xs))
        names = VGroup(*(words(n, BODY, COOL, True).move_to([x - wide / 2 + 0.25, 2.3, 0], aligned_edge=LEFT) for n, x in zip(('Conditions', 'Assumption', 'Limit'), xs)))
        for n in names:
            seat(n, 2.3)

        def put(mob, i, y):
            return mob.move_to([xs[i] - wide / 2 + 0.25, y, 0], aligned_edge=UL)

        # 1 · same-day pairs, subtracted
        self.play(FadeIn(cols), FadeIn(names), run_time=0.3)
        lock = target_frame(cols[0], buff=0.08, arm=0.4)
        a = put(lines(['Same-day', 'parallel readings'], 28, 0.14), 0, 1.85)
        b = put(words('Additive difference', 28), 0, 0.72)
        self.play(FadeIn(lock), FadeIn(a), run_time=0.4)
        self.play(FadeIn(b), run_time=0.4)
        # 2 · bell shape, no data
        self.at(2)
        c = put(lines(['Roughly normal', 'temperatures'], 28, 0.14), 0, 0.07)
        t = np.linspace(-3, 3, 80)
        base = Line([xs[0] - 1.6, -1.85, 0], [xs[0] + 1.6, -1.85, 0], color=MUTED, stroke_width=3)
        bell = VMobject(color=COOL, stroke_width=5).set_points_as_corners([[xs[0] + 0.5 * v, -1.83 + 0.85 * np.exp(-v * v / 2), 0] for v in t])
        tag = words(ILLUSTRATION, 20, MUTED).move_to([xs[0], -2.08, 0])
        self.play(FadeIn(c), run_time=0.5)
        self.play(FadeIn(base), FadeIn(tag), Create(bell), run_time=1.4)
        # 3 · what we have to believe
        self.at(3)
        d = put(lines(['Old setup represents', 'earlier conditions'], 28, 0.14), 1, 1.85)
        old = Thermo(0.5, False, 1.7).move_to([xs[1] + 1.2, -0.85, 0])
        back = Arrow([xs[1] + 0.8, -0.85, 0], [xs[1] - 0.1, -0.85, 0], buff=0, color=INK, stroke_width=5, max_tip_length_to_length_ratio=0.22)
        past = VGroup(*(Thermo(0.5, False, 1.7).move_to([xs[1] - 1.6 + 0.56 * i, -0.85, 0]).set_opacity(0.25 + 0.12 * i) for i in range(3)))
        self.play(lock.animate.move_to(cols[1]), FadeIn(d), run_time=0.6)
        self.play(FadeIn(old), run_time=0.3)
        self.play(GrowArrow(back), FadeIn(past, shift=LEFT * 0.3), run_time=0.9)
        # 4 · where it fails: the opening case again
        self.at(4)
        e = put(lines(['One annual adjustment', 'can miss seasonal shifts'], 28, 0.14), 2, 1.85)
        fit(e, wide - 0.45).align_to(names[2], LEFT)
        w, j = pair(0.30, 0.30, 1.7, 0.85).move_to([xs[2] - 1.0, -0.65, 0]), pair(0.62, 0.62, 1.7, 0.85).move_to([xs[2] + 1.0, -0.65, 0])
        labels = VGroup(words('Winter', LABEL).move_to([xs[2] - 1.0, -1.95, 0]), words(HOT, LABEL).move_to([xs[2] + 1.0, -1.95, 0]))
        for m in labels:
            seat(m, -1.95)
        self.play(lock.animate.move_to(cols[2]), FadeIn(e), run_time=0.6)
        self.play(FadeIn(w), FadeIn(j), FadeIn(labels), run_time=0.4)
        self.play(j[1].rise(0.95), run_time=0.8)


class S14(Shot):
    X0, X1 = -5.9, 6.1

    def x(self, year):
        """Position of the first day of a year; the records run from 1986 to the end of 2025."""
        return self.X0 + (year - 1986) / 40 * (self.X1 - self.X0)

    def axis(self, y):
        line = Line([self.X0, y, 0], [self.X1, y, 0], color=MUTED, stroke_width=3)
        marks = VGroup(*(VGroup(Line([self.x(v), y, 0], [self.x(v), y - 0.1, 0], color=MUTED, stroke_width=3), words(str(v), NOTE, MUTED).move_to([self.x(v), y - 0.32, 0])) for v in (1986, 1995, 2005, 2015, 2025)))
        return VGroup(line, marks)

    def play_shot(self):
        self.add(backdrop(), note())
        # 1 · two records on one time axis
        head = heading('(a)', 'protocol.json + data_card.md')
        axis = self.axis(-1.35)
        year = words('Year', LABEL).move_to([0, -2.1, 0])
        old = bar(self.x(1986), self.x(2007), 0.95, COOL, 0.7)
        early = bar(self.x(2005), self.x(2007), -0.45, WARM, 0.7, False)
        new = bar(self.x(2007), self.x(2026), -0.45, WARM, 0.7)
        t_old = words('Old · 1986–2006', BODY, COOL, True).next_to(old, UP, buff=0.2).align_to(old, LEFT)
        t_new = words('New · 2007–2025', BODY, WARM, True).next_to(new, UP, buff=0.2).align_to(new, RIGHT)
        self.add(head, axis, year)
        self.play(GrowFromEdge(old, LEFT), FadeIn(t_old), run_time=0.6)
        self.play(FadeIn(early), GrowFromEdge(new, LEFT), FadeIn(t_new), run_time=0.6)
        both = DashedVMobject(Rectangle(width=self.x(2007) - self.x(2005) + 0.16, height=2.5, color=INK, stroke_width=3).move_to([self.x(2006), 0.25, 0]), num_dashes=36)
        self.play(FadeIn(both), run_time=0.4)

        # 2-4 · open the two shared years
        self.at(2)
        head2 = heading('(b)', 'Both thermometers')
        simple = words('Course simplification', LABEL, MUTED).move_to([6.6, 3.32, 0], aligned_edge=RIGHT)
        blocks = VGroup()
        for x, text in ((-3.35, '2005 · Estimate'), (3.35, '2006 · Check only')):
            b = box(6.3, 2.75, MUTED, 0.05).move_to([x, 1.2, 0])
            t = words(text, BODY, INK, True).next_to(b.get_top(), DOWN, buff=0.22)
            o, n = bar(x - 2.0, x + 2.75, 1.05, COOL, 0.5), bar(x - 2.0, x + 2.75, 0.3, WARM, 0.5)
            blocks.add(VGroup(b, t, o, n, words('Old', LABEL, COOL, True).next_to(o, LEFT, buff=0.2), words('New', LABEL, WARM, True).next_to(n, LEFT, buff=0.2)))
        mean = words('b = mean(T_new − T_old)', 34, INK, True, t2c={'T_new': WARM, 'T_old': COOL})
        plate = VGroup(box(mean.width + 0.6, 0.85, INK, 0.05), mean).move_to([-3.35, -1.35, 0])
        mean.move_to(plate[0])
        unit = words('Daily maxima and bias in °C', LABEL, MUTED).move_to([-3.35, -2.1, 0])
        self.play(FadeOut(VGroup(head, axis, year, old, early, new, t_old, t_new)), FadeOut(both, scale=2.5), FadeIn(blocks), FadeIn(head2), FadeIn(simple), run_time=0.6)
        # the same difference that s07 called D
        same = VGroup(words('T_new − T_old', LABEL, INK, t2c={'T_new': WARM, 'T_old': COOL}), words('= same daily gap D', LABEL, INK)).arrange(DOWN, buff=0.14, aligned_edge=LEFT)
        same.move_to([0.2, -1.35, 0], aligned_edge=LEFT)
        self.play(FadeIn(plate), FadeIn(unit), run_time=0.6)
        self.play(FadeIn(same), run_time=0.4)
        self.at(3)
        use = Arrow([-3.35, -0.2, 0], [-3.35, -0.9, 0], buff=0, color=INK, stroke_width=6, max_tip_length_to_length_ratio=0.35)
        ring = target_frame(blocks[0][0], buff=0.06, arm=0.4)
        self.play(FadeIn(ring), GrowArrow(use), run_time=0.7)
        self.at(4)
        cell = Square(0.85, color=MUTED, stroke_width=4).move_to([4.9, -1.35, 0])
        down = Arrow([4.9, -0.2, 0], [4.9, -0.9, 0], buff=0, color=INK, stroke_width=6, max_tip_length_to_length_ratio=0.35)
        self.play(ring.animate.move_to(blocks[1][0]), GrowArrow(down), FadeIn(cell), run_time=0.6)

        # 5 · the comparison: only the later part of the lower record is changed
        self.at(5)
        head3 = heading('(c)', 'Baseline · no correction')
        top_old, top_new = bar(self.x(1986), self.x(2007), 2.2, COOL, 0.6), bar(self.x(2007), self.x(2026), 2.2, WARM, 0.6)
        second = words('Corrected · from 2007', TITLE, INK, True).move_to([LEFT_EDGE + 0.2, 1.2, 0], aligned_edge=LEFT)
        low_old, low_new = bar(self.x(1986), self.x(2007), 0.1, COOL, 0.6), bar(self.x(2007), self.x(2026), 0.1, WARM, 0.6)
        axis3 = self.axis(-0.45)
        axis3.add(words('Year', NOTE, INK).move_to([0, -1.1, 0]))
        tags = VGroup(*(seat(words(t, LABEL, INK, True).move_to([b.get_x(), y, 0]), y) for t, b, y in (('Old', top_old, 2.2), ('New', top_new, 2.2), ('Old', low_old, 0.1), ('New', low_new, 0.1))))
        fix = words('T_corrected = T_new − b', BODY, INK, True, t2c={'T_new': WARM}).move_to([self.x(2016.5), 1.2, 0])
        fit(fix, 5.6)
        rule = VGroup(words('Count days with a maximum ≥ 35.0 °C each year', 34, INK, True))
        rule.add_to_back(box(rule.width + 0.7, 0.9, COOL)).move_to([0, -1.92, 0])
        rule[1].move_to(rule[0])
        self.play(FadeOut(VGroup(blocks, plate, unit, same, use, ring, cell, down, head2, simple)), FadeIn(head3), FadeIn(axis3), FadeIn(top_old), FadeIn(top_new), FadeIn(tags[:2]), run_time=0.5)
        self.play(FadeIn(second), FadeIn(low_old), FadeIn(low_new), FadeIn(tags[2:]), run_time=0.4)
        self.play(low_new.animate.set_fill(WARM, 0.15), FadeIn(fix), FadeIn(target_frame(low_new, buff=0.08)), run_time=0.7)
        self.play(FadeIn(rule), run_time=0.5)


class S18(Shot):
    def play_shot(self):
        self.add(backdrop(), note(), heading('(a)', 'Separate pilot · constant gap'))
        run = path('demos.py → out/demos.json', 26).move_to([-6.5, 2.25, 0], aligned_edge=LEFT)
        name = mono('pilot_constant', 28, COOL, True).next_to(run, RIGHT, buff=0.4)
        self.play(FadeIn(run, shift=RIGHT * 0.3), run_time=0.5)
        self.play(FadeIn(name), run_time=0.4)

        # 2 · what we put in
        self.at(2)
        x0, unit = -2.6, 13.0                                # 0.1 °C = 1.3 units
        base = Line([x0, 1.35, 0], [x0, -1.75, 0], color=MUTED, stroke_width=3)
        ticks = VGroup(*(VGroup(Line([x0 + unit * v, -1.75, 0], [x0 + unit * v, 1.35, 0], color=MUTED, stroke_width=1.2, stroke_opacity=0.3), words(f'{v:.1f}', NOTE, MUTED).move_to([x0 + unit * v, -2.0, 0])) for v in (0, 0.1, 0.2, 0.3, 0.4, 0.5)))
        axis = words('°C', NOTE, MUTED).move_to([x0 + unit * 0.5 + 0.75, -2.0, 0])
        pairs = words('2001 · 365 pairs', 28, INK).move_to([6.6, 2.25, 0], aligned_edge=RIGHT)
        known = Rectangle(width=unit * 0.50, height=0.95, stroke_width=0, fill_color=COOL, fill_opacity=0.8).move_to([x0, 0.65, 0], aligned_edge=LEFT)
        k1 = words('Known gap', BODY, COOL, True).move_to([x0 - 0.3, 0.65, 0], aligned_edge=RIGHT)
        k2 = words('0.50 °C', TITLE, INK, True).next_to(known, RIGHT, buff=0.25)
        seat(k1, 0.65)
        seat(k2, 0.65)
        self.play(FadeIn(base), FadeIn(ticks), FadeIn(axis), FadeIn(pairs), FadeIn(k1), run_time=0.5)
        self.play(GrowFromEdge(known, LEFT), run_time=0.9)
        self.play(FadeIn(k2), run_time=0.3)

        # 3 · the viewer's turn
        self.at(3)
        e1 = words('Estimated bias', BODY, WARM, True).move_to([x0 - 0.3, -0.85, 0], aligned_edge=RIGHT)
        seat(e1, -0.85)
        empty = DashedVMobject(Rectangle(width=unit * 0.50, height=0.95, color=WARM, stroke_width=3).move_to([x0, -0.85, 0], aligned_edge=LEFT), num_dashes=50)
        ask = words('?', 60, WARM, True).move_to(empty)
        self.play(FadeIn(e1), FadeIn(empty), FadeIn(ask, scale=0.6), run_time=0.6)
        self.play(ask.animate.scale(1.25), run_time=1.0, rate_func=there_and_back)

        # 4 · what came out
        self.at(4)
        got = Rectangle(width=unit * 0.49, height=0.95, stroke_width=0, fill_color=WARM, fill_opacity=0.85).move_to([x0, -0.85, 0], aligned_edge=LEFT)
        e2 = words('0.49 °C', TITLE, INK, True).next_to(known, RIGHT, buff=0.25)
        seat(e2, -0.85)
        self.play(FadeOut(ask), FadeOut(empty), GrowFromEdge(got, LEFT), run_time=0.9)
        self.play(FadeIn(e2), run_time=0.3)
        self.at(5)
        self.play(FadeIn(target_frame(VGroup(k2, e2), buff=0.12), scale=1.3), run_time=0.5)


class S20(Shot):
    def play_shot(self):
        self.add(backdrop(), note(), heading('(b)', 'Separate pilot · gap grows with heat'))
        name = mono('pilot_grows_with_heat', 30, COOL, True).move_to([-6.5, 2.45, 0], aligned_edge=LEFT)
        a = box(4.6, 4.0, MUTED, 0.05).move_to([-4.3, -0.05, 0])
        a1 = words('2001 · Estimated bias', BODY, INK, True)
        fit(a1, 4.1).next_to(a.get_top(), DOWN, buff=0.35)
        a2 = words('0.45 °C', 64, WARM, True).move_to([-4.3, -0.15, 0])
        self.add(name)
        self.play(FadeIn(a), FadeIn(a1), run_time=0.4)
        self.play(FadeIn(a2, scale=0.8), run_time=0.5)

        # 2 · one year later, hot days only: after the correction, still above the old thermometer
        self.at(2)
        b = box(8.1, 4.0, MUTED, 0.05).move_to([2.55, -0.05, 0])
        b1 = words('2002 · Hot days', BODY, INK, True).next_to(b.get_top(), DOWN, buff=0.35).align_to(b, LEFT).shift(RIGHT * 0.35)
        b2 = words('Mean of corrected minus old', LABEL).next_to(b1, DOWN, buff=0.2).align_to(b1, LEFT)
        go = Arrow(a.get_right(), b.get_left(), buff=0, color=MUTED, stroke_width=4)
        low, high, x0, x1 = -1.65, -0.25, 0.75, 3.05
        l0 = Line([x0, low, 0], [x1, low, 0], color=COOL, stroke_width=6)
        l1 = Line([x0, low, 0], [x1, low, 0], color=WARM, stroke_width=6)
        t0 = words('Old', LABEL, COOL, True).next_to(l0, LEFT, buff=0.15)
        t1 = words('Corrected', LABEL, WARM, True)
        self.play(GrowArrow(go), FadeIn(b), FadeIn(b1), run_time=0.5)
        self.play(FadeIn(b2), FadeIn(l0), FadeIn(t0), run_time=0.6)
        self.at(2, 2.0)
        self.add(l1)
        self.play(l1.animate.shift(UP * (high - low)), run_time=1.0)
        t1.next_to(l1, LEFT, buff=0.15)
        up = Arrow([1.9, low, 0], [1.9, high, 0], buff=0.05, color=INK, stroke_width=5, max_tip_length_to_length_ratio=0.2)
        big = words('+0.75 °C', 54, WARM, True).move_to([4.85, (low + high) / 2, 0])
        self.play(FadeIn(t1), GrowArrow(up), FadeIn(big, scale=0.8), run_time=0.7)

        # 3 · how little that is
        self.at(3)
        few = words('n = 4 days · Illustration only', BODY, INK, True).move_to([6.4, 2.47, 0], aligned_edge=RIGHT)
        self.play(FadeIn(few), FadeIn(target_frame(few, buff=0.14), scale=1.2), run_time=0.5)


class S23(Shot):
    def play_shot(self):
        self.add(backdrop())                                 # a real repository: no simulated-data note
        root = path('github.com/lofophil/research', 32).move_to([-6.6, 3.25, 0], aligned_edge=LEFT)
        credit = words('AI Paper by lofophil, https://github.com/lofophil/research', NOTE, MUTED).move_to([-6.6, NOTE_Y, 0], aligned_edge=LEFT)
        rights = words('Templates · CC BY 4.0', NOTE, MUTED).move_to([6.6, NOTE_Y, 0], aligned_edge=RIGHT)
        x = -6.2
        trunk = Line([x, 2.9, 0], [x, 2.2, 0], color=COOL, stroke_width=4)
        twig = Line([x, 2.2, 0], [x + 0.4, 2.2, 0], color=COOL, stroke_width=4)
        a = VGroup(words('(a)', BODY, COOL, True), mono('AI_Workflow/06_AI_Paper/templates/', 30, INK, True)).arrange(RIGHT, buff=0.25).move_to([x + 0.55, 2.2, 0], aligned_edge=LEFT)

        def leaf(name, text, x):
            b = box(5.9, 1.5, COOL)
            t = VGroup(*(seat(m.move_to([b.get_left()[0] + 0.35, y, 0], aligned_edge=LEFT), y) for m, y in ((mono(name, 32, INK, True), 0.3), (words(text, 28), -0.3))))
            return VGroup(b, t).move_to([x, 0.95, 0])

        one = leaf('04_literature.md', 'AI extracts the method', -2.65)
        two = leaf('07_method.md', 'Write code and run a pilot', 3.65)
        self.add(root, credit, rights)
        self.play(Create(trunk), Create(twig), FadeIn(a), run_time=0.6)
        self.play(FadeIn(one, shift=UP * 0.2), run_time=0.5)
        lock = target_frame(one, buff=0.1)
        self.play(FadeIn(lock, scale=1.2), run_time=0.4)
        self.at(2)
        self.play(FadeIn(two, shift=UP * 0.2), lock.animate.move_to(two), run_time=0.7)

        # 3 · the real project, from the same root
        self.at(3)
        trunk2 = Line([x, 2.2, 0], [x, -0.3, 0], color=WARM, stroke_width=4)
        twig2 = Line([x, -0.3, 0], [x + 0.4, -0.3, 0], color=WARM, stroke_width=4)
        b = VGroup(words('(b)', BODY, WARM, True), words('Case B · View only', BODY, INK, True)).arrange(RIGHT, buff=0.25).move_to([x + 0.55, -0.3, 0], aligned_edge=LEFT)
        for t in b:
            seat(t, -0.3)
        where = fit(mono('projects/05_C_Factor/code/R-20261220-225634/experiments/pilot/', 26), 12.1).move_to([x + 0.55, -0.88, 0], aligned_edge=LEFT)
        script = mono('check_truth.py', 32, WARM, True).move_to([x + 0.95, -1.5, 0], aligned_edge=LEFT)
        self.play(VGroup(a, one[1], two[1]).animate.set_opacity(0.5), VGroup(one[0], two[0]).animate.set_stroke(opacity=0.4), FadeOut(lock), Create(trunk2), Create(twig2), FadeIn(b), run_time=0.5)
        self.play(FadeIn(where, shift=RIGHT * 0.3), run_time=0.5)
        self.play(FadeIn(script), FadeIn(target_frame(script, buff=0.14, arm=0.2), scale=1.3), run_time=0.5)


class S28(Shot):
    def play_shot(self):
        def column(tag, title, color, width):
            b = box(width, 4.2, color, 0.06)
            t = VGroup(words(tag, 23, color, True), words(title, 23, INK, True)).arrange(RIGHT, buff=0.15).next_to(b.get_corner(UL), DR, buff=0.25)
            for m in t:
                seat(m, b.get_top()[1] - 0.42)
            return VGroup(b, t)

        def fill(col, rows, pitch):
            x, y = col[1].get_left()[0], col[0].get_top()[1] - 1.05
            return VGroup(*(seat(m.move_to([x, y - i * pitch, 0], aligned_edge=LEFT), y - i * pitch) for i, m in enumerate(rows)))

        one, two, three = column('(a)', 'Literature', COOL, 3.9), column('(b)', 'Course worksheet only', INK, 4.7), column('(c)', 'Method and pilot', WARM, 3.75)
        cols = VGroup(one, two, three).arrange(RIGHT, buff=0.1)
        fa = fill(one, [mono(t, 24) for t in ('review.md', 'references.bib', 'evidence_matrix.csv')], 0.6)
        fb = fill(two, [mono('method_table.csv', 28, COOL, True), *(words(t, 24) for t in ('Formula', 'Variables and units', 'Conditions', 'Assumptions', 'Limits', 'Source'))], 0.46)
        fc = fill(three, [words('Code', 28), mono('pilot.md', 28)], 0.6)
        limit = words('Limit: assumes\na steady gap', 26, INK, line_spacing=0.8, t2c={'Limit:': WARM}).next_to(fc[1], DOWN, buff=0.4).align_to(fc[0], LEFT)
        content = VGroup(cols, fa, fb, fc, limit)
        plate = figure_plate(5, 'method_table.csv + pilot.md', content, 'Method table and pilot record')
        self.add(backdrop(), note(), plate[0], plate[1])
        self.play(FadeIn(two), FadeIn(fb), run_time=0.6)
        self.play(FadeIn(three), FadeIn(fc), run_time=0.5)
        self.play(FadeIn(one), FadeIn(fa), run_time=0.5)
        self.play(FadeIn(plate[3]), run_time=0.4)
        # 2 · the limit that stays with the pilot record
        self.at(2)
        self.play(FadeIn(limit, shift=RIGHT * 0.2), run_time=0.5)
        self.at(3)
        lock = target_frame(limit, buff=0.13, arm=0.2)
        self.play(FadeIn(lock, scale=1.3), run_time=0.5)
        # 4 · code, record and limit go to the full run
        self.at(4)
        nxt =words('Next · Full comparison', LABEL, WARM, True).move_to([three.get_center()[0], plate[3].get_y(), 0]).align_to(plate[0], RIGHT)
        go = Arrow([three.get_center()[0], three.get_bottom()[1] - 0.02, 0], [three.get_center()[0], nxt.get_top()[1] + 0.06, 0], buff=0, color=WARM, stroke_width=6, max_tip_length_to_length_ratio=0.4)
        self.play(Transform(lock, target_frame(three, buff=0.05, arm=0.35)), run_time=0.6)
        self.play(GrowArrow(go), FadeIn(nxt), run_time=0.6)
