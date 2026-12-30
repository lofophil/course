from stage import *
from theme import *


# ------------------------------------------------ parts of this episode

def link(*points, color=MUTED, tip=True, width=3.5, size=0.17):
    """A connector through corner points; the arrow head sits on the last point."""
    pts = [np.array([x, y, 0.0]) for x, y in points]
    d = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])
    n = np.array([-d[1], d[0], 0])
    end = pts[-1] - d * size * 0.8 if tip else pts[-1]
    out = VGroup(VMobject(color=color, stroke_width=width).set_points_as_corners([*pts[:-1], end]))
    if tip:
        out.add(Polygon(pts[-1], pts[-1] - d * size + n * size * 0.55, pts[-1] - d * size - n * size * 0.55, stroke_width=0, fill_color=color, fill_opacity=1))
    return out


def node(text, x, y, w, h=0.48, size=22, color=COOL, fill=0.12, bold=False):
    t = words(text, size, INK, bold, line_spacing=0.8)
    t = t.move_to([x, y, 0]) if '\n' in text else seat(t.move_to([x, y, 0]), y)
    return VGroup(box(w, h, color, fill).move_to([x, y, 0]), t)


def gate(text, x, y, w, h=0.48, size=22):
    return node(text, x, y, w, h, size, INK, 0.20, True)


def side_glyph():
    return VGroup(box(0.42, 0.3, COOL, 0.2), box(0.42, 0.3, COOL, 0.2)).arrange(RIGHT, buff=0.12)


def join_glyph():
    return VGroup(link((-0.36, 0.26), (-0.09, -0.12), color=WARM, size=0.14), link((0.36, 0.26), (0.09, -0.12), color=WARM, size=0.14), box(0.7, 0.16, COOL, 0.2).move_to([0, -0.24, 0]))


def key_row(glyph, text, size=LABEL):
    return VGroup(glyph, words(text, size, line_spacing=0.8)).arrange(RIGHT, buff=0.25)


def interval(x0, x1, y, color, width=7):
    cap = 0.17
    return VGroup(Line([x0, y, 0], [x1, y, 0], color=color, stroke_width=width), *(Line([x, y - cap, 0], [x, y + cap, 0], color=color, stroke_width=width) for x in (x0, x1)))


def trend_axis(x0, x1, y, zero, size=LABEL):
    """Horizontal axis of the decision rule: directions and name, no values except 0."""
    line = Line([x0, y, 0], [x1, y, 0], color=MUTED, stroke_width=3)
    left = VGroup(link((x0 + 0.5, y - 0.34), (x0, y - 0.34)), words('Decrease', size, MUTED).move_to([x0 + 0.62, y - 0.34, 0], aligned_edge=LEFT))
    right = VGroup(link((x1 - 0.5, y - 0.34), (x1, y - 0.34)), words('Increase', size, MUTED).move_to([x1 - 0.62, y - 0.34, 0], aligned_edge=RIGHT))
    name = words('Trend in annual hot days (days per decade)', size).move_to([(x0 + x1) / 2, y - 0.8, 0])
    return VGroup(line, left, right, name)


def zero_line(x, y0, y1, size=LABEL):
    return VGroup(DashedLine([x, y0, 0], [x, y1, 0], color=INK, stroke_width=3.5, dash_length=0.13), words('0', size, INK, True).move_to([x, y0 - 0.34, 0]))


def document(done=True, lines=4):
    """A page without readable text."""
    page = RoundedRectangle(width=1.5, height=1.9, corner_radius=0.1, color=COOL, stroke_width=3, fill_color=COOL, fill_opacity=0.10)
    rows = VGroup(*(Line([-0.5, 0.55 - i * 0.37, 0], [0.5 if i % 2 == 0 else 0.2, 0.55 - i * 0.37, 0], color=MUTED, stroke_width=5) for i in range(lines)))
    return VGroup(page if done else DashedVMobject(RoundedRectangle(width=1.5, height=1.9, corner_radius=0.1, color=MUTED, stroke_width=3), num_dashes=36), rows)


# ------------------------------------------------ s02 · two cutoffs

def cutoff_card(x, level, up):
    """A thermometer with a cutoff line at a height, and the outcome it would give. No data."""
    b = box(5.3, 3.9, MUTED, 0.06).move_to([x, 0.15, 0])
    tx = x - 1.55
    tube = RoundedRectangle(width=0.42, height=2.5, corner_radius=0.2, color=INK, stroke_width=3).move_to([tx, 0.45, 0])
    bulb = Circle(0.36, color=INK, stroke_width=3, fill_color=COOL, fill_opacity=1).move_to([tx, -1.0, 0])
    fill = Rectangle(width=0.18, height=2.1, stroke_width=0, fill_color=COOL, fill_opacity=1).move_to([tx, 0.3, 0])
    cut = DashedLine([tx - 0.6, level, 0], [tx + 0.6, level, 0], color=WARM, stroke_width=5, dash_length=0.13)
    if up:
        sign = Arrow([x + 0.95, -0.35, 0], [x + 0.95, 1.25, 0], buff=0, color=INK, stroke_width=9, max_tip_length_to_length_ratio=0.32)
    else:
        sign = Line([x + 0.35, 0.45, 0], [x + 1.55, 0.45, 0], color=INK, stroke_width=9)
    return VGroup(b, tube, bulb, fill, cut, sign, words('Increase' if up else 'No increase', 34, INK, True).move_to([x + 0.95, -1.05, 0]))


class S02(Shot):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, min(self.left(1) * 0.93, 3.2))

        self.at(2)
        head = heading('(b)', 'Suppose we try two cutoffs')
        tag = words('Hypothetical choices', LABEL, MUTED).move_to([LEFT_EDGE + 0.2, 2.6, 0], aligned_edge=LEFT)
        source = note(SIMULATED)
        one, two = cutoff_card(-3.0, 0.95, True), cutoff_card(3.0, 0.2, False)
        self.play(FadeOut(scene), FadeIn(head), FadeIn(tag), FadeIn(source), *(FadeIn(VGroup(*c[:4])) for c in (one, two)), run_time=0.6)
        self.play(Create(one[4]), Create(two[4]), run_time=0.6)
        self.play(FadeIn(one[5], shift=UP * 0.3), FadeIn(one[6]), run_time=0.5)
        self.play(FadeIn(two[5], shift=RIGHT * 0.3), FadeIn(two[6]), run_time=0.5)

        self.at(3)
        self.play(FadeIn(target_frame(VGroup(one, two), buff=0.18, arm=0.5), scale=1.15), run_time=0.6)


# ------------------------------------------------ s10 · the whole workflow

R1, R2, R3, R4, R5, R6, R7, R8 = 3.30, 2.52, 1.74, 0.66, -0.14, -0.92, -1.70, -2.46     # rows of panel (b)
H = 0.24                                                                                 # half height of a box


def after_approval():
    """Panel (b) at its final size. Returns three groups: 04-07, the arrows into 08 and 09, 08 to acceptance."""
    first = dict(
        review=node('04 Literature review', -1.05, R1, 3.2),
        list=node('05 Download list', 3.6, R1, 3.4),
        download=node('Download', 2.0, R2, 2.6),
        process=node('06 Process data', 2.0, R3, 2.6),
        test=node('07 Test method on\na small sample', 5.2, (R2 + R3) / 2, 3.0, R2 - R3 + 2 * H),
        a1=link((2.4, R1 - H), (2.4, R2 + H)), a2=link((4.8, R1 - H), (4.8, R2 + H)), a3=link((2.0, R2 - H), (2.0, R3 + H)))
    top, turn = R4 + H, 1.17
    long = link((4.0, R3 - H), (4.0, turn), (-0.2, turn), (-0.2, top), color=WARM)
    bridge = Line([2.6, turn - 0.12, 0], [2.6, turn + 0.12, 0], color=BACKGROUND, stroke_width=16)
    cross = VGroup(long, bridge,
                   link((2.6, R3 - H), (2.6, top), color=WARM), link((4.6, R3 - H), (4.6, top), color=WARM),
                   link((-1.9, R1 - H), (-1.9, top), color=WARM), link((0.7, R3), (-1.05, R3), (-1.05, top), color=WARM))
    second = dict(
        draft=node('09 Start draft', -1.05, R4, 2.6), run=node('08 Experiment', 3.6, R4, 2.7),
        check=node('Review results', 2.3, R5, 2.4), rerun=node('Rerun calculations', 5.15, R5, 2.9),
        paper=node('Complete paper', 1.9, R6, 2.6),
        read=node('Review paper', 0.4, R7, 2.2), refs=node('Check references and numbers', 4.1, R7, 4.7),
        accept=gate('Gate 2 · Human acceptance', 2.2, R8, 4.7),
        b1=link((2.8, R4 - H), (2.8, R5 + H)), b2=link((4.4, R4 - H), (4.4, R5 + H)),
        j1=VGroup(link((-1.05, R4 - H), (-1.05, R6), (0.6, R6), color=WARM), link((2.3, R5 - H), (2.3, R6 + H), color=WARM), link((5.15, R5 - H), (5.15, R6), (3.2, R6), color=WARM)),
        b3=link((1.1, R6 - H), (1.1, R7 + H)), b4=link((2.7, R6 - H), (2.7, R7 + H)),
        j2=VGroup(link((0.9, R7 - H), (0.9, R8 + H), color=WARM), link((3.3, R7 - H), (3.3, R8 + H), color=WARM)))
    stubs = VGroup(*(VGroup(link((x, top + 0.34), (x, top), color=WARM), words(t, 22, WARM, True).move_to([x, top + 0.50, 0])) for x, t in ((-1.9, '04'), (-1.05, '06'), (-0.2, '07'), (2.6, '06'), (4.6, '07'))))
    return first, cross, second, stubs


class S10(Shot):
    def play_shot(self):
        self.add(backdrop())
        source = note(SIMULATED)

        # 1 · one card starts two jobs
        head = heading('(a)', 'Before approval')
        card = VGroup(box(4.2, 0.72, INK, 0.12), Text('question_card.md', font=MONO, font_size=30, color=INK, weight=BOLD)).move_to([0, 2.3, 0])
        self.add(head, source, card)

        def job(name, file, x):
            b = box(4.6, 1.3, COOL, 0.12).move_to([x, 0.75, 0])
            return VGroup(b, seat(words(name, 30, INK, True).move_to([x, 1.05, 0]), 1.05), Text(file, font=MONO, font_size=28, color=COOL).move_to([x, 0.45, 0]))
        scan, check = job('01 Literature scan', 'scan.md', -3.2), job('02 Source check', 'source_check.json', 3.2)
        go = [link((-1.2, 1.94), (-1.2, 1.67), (-3.2, 1.67), (-3.2, 1.40)), link((1.2, 1.94), (1.2, 1.67), (3.2, 1.67), (3.2, 1.40))]
        self.at(1)
        self.play(*(Create(g) for g in go), run_time=0.5)
        self.play(*(FadeIn(VGroup(*j[:2]), shift=DOWN * 0.2) for j in (scan, check)), run_time=0.5)
        self.play(FadeIn(scan[2]), FadeIn(check[2]), run_time=0.4)

        # 2 · both files go into the plan
        self.at(2)
        plan = node('03 Plan', 0, -0.75, 3.0, 0.72, 32, bold=True)
        joins = [link((-3.2, 0.10), (-3.2, -0.75), (-1.5, -0.75), color=WARM), link((3.2, 0.10), (3.2, -0.75), (1.5, -0.75), color=WARM)]
        self.play(*(Create(j) for j in joins), run_time=1.0)
        self.play(FadeIn(plan, scale=0.9), run_time=0.5)

        # 3 · a person decides
        self.at(3)
        g1 = gate('Gate 1 (H1)', 0, -2.0, 3.0, 0.72, 32)
        alias = words('H1 = Gate 1 in the repository', NOTE, MUTED).move_to([1.75, NOTE_Y, 0], aligned_edge=LEFT)
        self.play(FadeIn(g1, shift=DOWN * 0.2), FadeIn(alias), Create(link((0, -1.11), (0, -1.64))), run_time=0.6)
        back = link((-1.5, -2.0), (-2.3, -2.0), (-2.3, -1.0), (-1.5, -1.0))
        yes = link((1.5, -2.0), (2.9, -2.0), color=COOL)
        self.play(Create(back), FadeIn(words('Return', LABEL).move_to([-3.05, -1.5, 0])), run_time=0.6)
        self.play(Create(yes), FadeIn(words('Approve', LABEL, COOL, True).move_to([3.75, -2.0, 0])), run_time=0.6)

        # 4 · 04 to 07, seen close
        first, cross, second, stubs = after_approval()
        self.at(4, -0.28)
        near = VGroup(*first.values()).copy()
        near.scale(1.40).move_to([0, 0.55, 0])
        n = dict(zip(first, near))
        head_b = heading('(b)', 'After approval')
        old = [m for m in self.mobjects if m is not source and m.z_index > -10]
        self.play(*(FadeOut(m) for m in old), FadeIn(head_b), run_time=0.45)
        self.play(FadeIn(n['review'], shift=DOWN * 0.2), FadeIn(n['list'], shift=DOWN * 0.2), run_time=0.4)
        side = key_row(side_glyph(), 'Side by side = can overlap', 30).move_to([0, -1.75, 0])
        self.play(*(FadeIn(n[k], shift=DOWN * 0.2) for k in ('a1', 'a2', 'a3', 'download', 'process', 'test')), FadeIn(side), run_time=0.6)

        # 5 · 08 to acceptance, seen close
        self.at(5, -0.28)
        close = VGroup(*second.values(), stubs).copy()
        close.scale(1.24).move_to([0.95, 0, 0]).align_to([0, 2.82, 0], UP)
        c = dict(zip([*second, 'stubs'], close))
        join = key_row(join_glyph(), 'Join =\nwait for all', 28).move_to([-6.6, -1.2, 0], aligned_edge=LEFT)
        self.play(FadeOut(near, shift=UP * 0.8), FadeOut(side), *(FadeIn(c[k]) for k in ('stubs', 'draft', 'run')), run_time=0.45)
        self.play(*(FadeIn(c[k], shift=DOWN * 0.15) for k in ('b1', 'b2', 'check', 'rerun')), FadeIn(join), run_time=0.4)
        self.play(Create(c['j1']), FadeIn(c['paper']), run_time=0.55)
        self.play(*(FadeIn(c[k], shift=DOWN * 0.15) for k in ('b3', 'b4', 'read', 'refs')), run_time=0.35)
        self.play(Create(c['j2']), FadeIn(c['accept']), run_time=0.45)

        # pause · the whole picture
        self.until(self.lines[4][1])
        small = VGroup(words('(b)', 32, COOL, True), words('After\napproval', 32, INK, True, line_spacing=0.8)).arrange(RIGHT, buff=0.2, aligned_edge=UP).move_to([-6.6, 3.1, 0], aligned_edge=LEFT)
        keys = VGroup(key_row(side_glyph(), 'Side by side\n= can overlap', 24), key_row(join_glyph(), 'Join = wait for all', 24)).arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to([-6.6, 0.2, 0], aligned_edge=LEFT)
        self.play(FadeOut(head_b), FadeOut(join), FadeOut(c['stubs']), FadeIn(small), run_time=0.2)
        self.play(*(Transform(c[k], second[k]) for k in second), *(FadeIn(m, shift=DOWN * 0.4) for m in first.values()), FadeIn(cross), FadeIn(keys), run_time=0.6)


# ------------------------------------------------ s20, s21 · the decision rule

class S20(Shot):
    def play_shot(self):
        self.add(backdrop())

        # 1 · what is tested, and why one line is not enough
        head = heading('(a)', 'HY2 · Increase after correction')
        source, sketch_note = note(SIMULATED), words(ILLUSTRATION, NOTE, MUTED).move_to([RIGHT_EDGE - 0.2, NOTE_Y, 0], aligned_edge=RIGHT)
        what = VGroup(words('1986–2025', 44, COOL, True), words('Hot day · Daily maximum ≥ 35.0 °C', 30)).arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to([-6.5, 0.6, 0], aligned_edge=LEFT)
        x0, y0, w, h = 1.8, -1.5, 4.8, 3.6
        axes = VGroup(Line([x0, y0, 0], [x0 + w, y0, 0], color=MUTED, stroke_width=3), Line([x0, y0, 0], [x0, y0 + h, 0], color=MUTED, stroke_width=3),
                      words('Year', LABEL).move_to([x0 + w / 2, y0 - 0.35, 0]), words('Hot days per year', LABEL).rotate(PI / 2).move_to([x0 - 0.4, y0 + h / 2, 0]))
        r = np.random.default_rng(2)
        dots = VGroup(*(Dot([x0 + 0.35 + i * 0.3, y0 + 1.45 + 0.045 * i + r.normal(0, 0.42), 0], radius=0.07, color=MUTED) for i in range(15)))
        mid = np.array([x0 + 2.45, y0 + 1.76, 0])
        fan = VGroup(*(Line(mid - [2.2, 2.2 * k, 0], mid + [2.2, 2.2 * k, 0], color=COOL, stroke_width=5) for k in (-0.05, 0.13, 0.31)))
        self.add(head, source, sketch_note, what, axes, dots)
        self.at(1)
        self.play(LaggedStart(*(Create(f) for f in fan), lag_ratio=0.45), run_time=self.left(1) * 0.85)

        # 2 · the range becomes an interval on an axis
        self.at(2)
        head_b = heading('(b)', 'Decision rule')
        axis = trend_axis(-6.3, 2.7, -1.35, -1.8)
        glyph = interval(-6.5, -5.2, 2.45, INK, 6)
        name = words('95% confidence interval', 30).next_to(glyph, RIGHT, buff=0.3)
        self.play(FadeOut(VGroup(head, what, axes, dots)), ReplacementTransform(fan, glyph), FadeIn(head_b), run_time=0.9)
        self.play(FadeIn(name), run_time=0.4)
        self.play(Create(axis[0]), FadeIn(axis[3]), run_time=0.7)
        self.play(FadeIn(axis[1]), FadeIn(axis[2]), run_time=0.5)

        # 3 · zero
        self.at(3)
        self.play(Create(zero_line(-1.8, -1.35, 1.95)), run_time=0.8)

        # 4, 5 · one interval on each side
        for n, a, y, color, verdict in ((4, -0.9, 1.35, COOL, 'supported'), (5, -5.3, 0.3, WARM, 'rejected')):
            self.at(n)
            self.play(GrowFromCenter(interval(a, a + 2.6, y, color)), run_time=0.8)
            self.until(self.lines[n - 1][1] - 0.75)
            self.play(FadeIn(words(verdict, 36, color, True).move_to([3.4, y, 0], aligned_edge=LEFT), shift=RIGHT * 0.2), run_time=0.45)


class S21(Shot):
    def play_shot(self):
        self.add(backdrop())
        left = box(4.3, 4.6, MUTED, 0.06).move_to([-4.5, 0.45, 0])
        tag = VGroup(words('(a)', 30, COOL, True), Text('protocol.json', font=MONO, font_size=30, color=INK, weight=BOLD)).arrange(RIGHT, buff=0.2)
        text = VGroup(tag, words('Before seeing results', 26, COOL), words('Daily maximum\n≥ 35.0 °C', 28, line_spacing=0.8), words('Increase\nafter correction', 28, line_spacing=0.8)).arrange(DOWN, buff=0.42, aligned_edge=LEFT).move_to([-6.4, 0.55, 0], aligned_edge=LEFT)
        head = VGroup(words('(b)', 36, COOL, True), words('HY2 · Decision rule', 36, INK, True)).arrange(RIGHT, buff=0.2).move_to([-1.9, 3.32, 0], aligned_edge=LEFT)
        zero, rows = 0.75, (1.6, 0.82, -0.25)
        axis, line = trend_axis(-1.9, 3.4, -1.35, zero, 22), zero_line(zero, -1.35, 2.0, 24)
        glyph = interval(-1.9, -1.1, 2.5, INK, 6)
        name = words('95% confidence interval', 26).next_to(glyph, RIGHT, buff=0.25)
        old = VGroup(interval(1.3, 3.0, rows[0], COOL), interval(-1.5, 0.2, rows[1], WARM),
                     words('supported', 28, COOL, True).move_to([3.75, rows[0], 0], aligned_edge=LEFT), words('rejected', 28, WARM, True).move_to([3.75, rows[1], 0], aligned_edge=LEFT))
        self.add(left, text, head, axis, line, glyph, name, old, note(SIMULATED), words(ILLUSTRATION, NOTE, MUTED).move_to([RIGHT_EDGE - 0.2, NOTE_Y, 0], aligned_edge=RIGHT))

        # 1 · the estimate first, then its interval
        self.at(1, 0.45)
        dot = Dot([zero + 0.5, rows[2], 0], radius=0.15, color=INK).set_z_index(3)
        self.play(FadeIn(dot, scale=3), run_time=0.5)
        self.until(self.lines[0][1] - 1.35)
        self.play(GrowFromPoint(interval(zero - 0.35, zero + 1.35, rows[2], INK), dot.get_center()), run_time=0.9)

        # 2 · only the crossing with zero
        self.at(2)
        self.play(Create(Circle(0.27, color=WARM, stroke_width=5).move_to([zero, rows[2], 0])), run_time=0.7)

        # 3 · the third verdict
        self.at(3)
        verdict = VGroup(words('insufficient\nevidence', 28, INK, True, line_spacing=0.8), words('Includes or\ntouches zero', 26, INK, line_spacing=0.8)).arrange(DOWN, buff=0.25, aligned_edge=LEFT)
        verdict.move_to([3.75, 0.2, 0], aligned_edge=UL)
        self.play(FadeIn(verdict, shift=RIGHT * 0.2), run_time=0.5)


# ------------------------------------------------ s23 · the template and the three files

class S23(Shot):
    def bar(self, tag, name, y, on=True):
        b = Rectangle(width=13.0, height=0.62, stroke_width=0, fill_color=COOL, fill_opacity=0.28 if on else 0.12).move_to([0, y, 0])
        t = VGroup(words(tag, 28, COOL, True), Text(name, font=MONO, font_size=28, color=INK, weight=BOLD)).arrange(RIGHT, buff=0.25).move_to([-6.25, y, 0], aligned_edge=LEFT)
        return VGroup(b, t)

    def play_shot(self):
        self.add(backdrop())

        # 1 · where the template is
        source = note(SIMULATED)
        web = path('github.com/lofophil/research', 34).move_to([-6.6, 2.9, 0], aligned_edge=LEFT)
        by = words('AI Paper by lofophil, https://github.com/lofophil/research', 24, MUTED)
        cc = words('CC BY 4.0', 24, MUTED)
        rights = VGroup(by, cc).arrange(RIGHT, buff=0.5).move_to([0, -1.75, 0])
        file = Text('AI_Workflow/06_AI_Paper/templates/03_plan.md', font=MONO, font_size=32, color=INK, weight=BOLD, t2c={'03_plan.md': WARM})
        sheet = VGroup(box(12.6, 3.0, COOL, 0.08), Rectangle(width=12.6, height=0.95, stroke_width=0, fill_color=COOL, fill_opacity=0.25)).move_to([0, 0.35, 0])
        sheet[1].align_to(sheet[0], UP)
        file.move_to(sheet[1])
        rows = VGroup(*(Line([-5.6, -i * 0.42, 0], [-5.6 + s, -i * 0.42, 0], color=MUTED, stroke_width=7, stroke_opacity=0.6) for i, s in enumerate((4.2, 9.6, 8.1)))).move_to([0, -0.15, 0]).align_to([-5.6, 0, 0], LEFT)
        self.add(web)
        self.play(FadeIn(sheet, shift=DOWN * 0.3), FadeIn(file, shift=DOWN * 0.3), run_time=0.6)
        self.play(LaggedStart(*(Create(x) for x in rows), lag_ratio=0.3), FadeIn(rights), run_time=0.8)

        # 2 · (a) question and hypotheses
        self.at(2)
        head = heading('', 'Example plan')
        a = self.bar('(a)', 'question_card.md → plan.md', 2.45)
        body_a = VGroup(words('Section 1 Question · Section 4 Hypotheses (HY1–HY3)', 32, COOL, True), words('Goal · Test for an increase after correction', 30),
                        words('Method · Compare trends with and without correction', 30), words('Out of scope · Citywide causes', 30))
        for i, t in enumerate(body_a):
            seat(t.move_to([-5.9, 0, 0], aligned_edge=LEFT), 1.55 - i * 0.9)
        rights2 = VGroup(words('AI Paper by lofophil, https://github.com/lofophil/research', 20, MUTED), words('CC BY 4.0', 20, MUTED)).arrange(DOWN, buff=0.12, aligned_edge=RIGHT).move_to([RIGHT_EDGE - 0.3, 3.32, 0], aligned_edge=RIGHT)
        self.play(FadeOut(VGroup(web, sheet, file, rows, rights)), FadeIn(head), FadeIn(a), FadeIn(rights2), FadeIn(source), run_time=0.45)
        self.play(LaggedStart(*(FadeIn(t, shift=RIGHT * 0.2) for t in body_a), lag_ratio=0.3), run_time=0.9)

        # 3 · (b) every criterion with its check
        self.at(3)
        b = self.bar('(b)', 'plan.json', 1.73)
        crit = words('Criterion · Report both trends in days per decade', 30).move_to([-5.9, 0.95, 0], aligned_edge=LEFT)
        how = Text('how_to_verify', font=MONO, font_size=30, color=WARM, weight=BOLD).move_to([-5.9, 0.05, 0], aligned_edge=LEFT)

        def proof(lines, y):
            def entry(s, m):
                parts = Text(s, font=MONO, font_size=24, color=COOL), words(m, 24)
                return VGroup(*(seat(p.move_to([x, 0, 0], aligned_edge=LEFT), 0) for p, x in zip(parts, (0, 3.05))))
            t = VGroup(*(entry(s, m) if m else words(s, 25) for s, m in lines)).arrange(DOWN, buff=0.16, aligned_edge=LEFT)
            f = box(8.3, t.height + 0.4, MUTED, 0.08).move_to([2.45, y, 0])
            return VGroup(f, t.move_to(f).align_to(f, LEFT).shift(RIGHT * 0.25))
        p1 = proof([('Find both entries in results.json', ''), ('trend_spliced', 'without correction'), ('trend_corrected', 'with correction')], -0.28)
        p2 = proof([('Check that analysis.md states days per decade', '')], -1.78)
        l1 = link((-2.85, 0.05), (-1.72, 0.05), color=WARM)
        l2 = link((-4.4, -0.2), (-4.4, -1.78), (-1.72, -1.78), color=WARM)
        self.play(FadeOut(body_a), a[0].animate.set_fill(opacity=0.12), FadeIn(b, shift=UP * 0.2), FadeIn(crit), run_time=0.45)
        self.play(FadeIn(how), run_time=0.3)
        self.play(Create(l1), FadeIn(p1), run_time=0.5)
        self.play(Create(l2), FadeIn(p2), run_time=0.5)

        # 4 · (c) the rules have their own file
        self.at(4)
        c = self.bar('(c)', 'protocol.json', 1.01)
        rule = VGroup(*(VGroup(box(3.9, 1.5, COOL, 0.12), words(t, 34, INK, True)) for t in ('Measure', 'Cutoff', 'Decision rule'))).arrange(RIGHT, buff=0.45).move_to([0, -0.75, 0])
        self.play(FadeOut(VGroup(crit, how, p1, p2, l1, l2)), b[0].animate.set_fill(opacity=0.12), FadeIn(c, shift=UP * 0.2), run_time=0.45)
        self.play(LaggedStart(*(FadeIn(x, shift=UP * 0.2) for x in rule), lag_ratio=0.4), run_time=1.0)


# ------------------------------------------------ s26 · a real project

class S26(Shot):
    def play_shot(self):
        self.add(backdrop())
        head = heading('', 'Case B · Gate 1 (H1)')
        site = words('GitHub · github.com/lofophil/research', LABEL, MUTED).move_to([-6.6, 2.55, 0], aligned_edge=LEFT)
        file = path('projects/05_C_Factor/records/R-20261220-225634.md', 28).move_to([-6.6, 1.85, 0], aligned_edge=LEFT)
        lang = words('Translated from Chinese', NOTE, MUTED).move_to([-6.6, NOTE_Y, 0], aligned_edge=LEFT)
        xs, y = (-4.5, 0, 4.5), -0.05
        pages = [document().move_to([x, y, 0]) for x in xs[:2]]
        draft = document(False).move_to([xs[2], y, 0])
        arrows = [link((a + 1.0, y), (b - 1.0, y)) for a, b in zip(xs, xs[1:])]

        def verdict(text, ok, x):
            color = COOL if ok else WARM
            row = VGroup(tick(ok, 0.34), words(text, 34, color, True)).arrange(RIGHT, buff=0.25).move_to([x, -1.55, 0])
            seat(row[1], -1.55)
            return row
        self.add(head, site, lang)
        self.at(1)
        self.play(FadeIn(file, shift=RIGHT * 0.3), run_time=0.7)
        self.play(FadeIn(pages[0], shift=UP * 0.2), run_time=0.7)

        # 2 · returned, revised, returned again
        self.at(2)
        self.play(FadeIn(verdict('Returned', False, xs[0]), scale=1.3), run_time=0.4)
        self.play(Create(arrows[0]), FadeIn(pages[1], shift=RIGHT * 0.3), run_time=0.45)
        self.play(FadeIn(verdict('Returned', False, xs[1]), scale=1.3), run_time=0.4)

        # 3-5 · still returned; the third version is being written
        self.at(3)
        self.play(Create(arrows[1]), FadeIn(draft[0]), run_time=1.2)
        for n, part in ((4, draft[1][:2]), (5, draft[1][2:])):
            self.at(n)
            self.play(LaggedStart(*(Create(x) for x in part), lag_ratio=0.8), run_time=1.6)

        # 6 · approved, but not the end
        self.at(6)
        done = document().move_to([xs[2], y, 0])
        self.play(FadeOut(draft[0]), FadeIn(done[0]), FadeIn(verdict('Approved', True, xs[2]), scale=1.3), run_time=0.5)
        self.play(FadeIn(words('Awaiting final human acceptance · Unpublished', LABEL, INK).move_to([RIGHT_EDGE - 0.2, -2.45, 0], aligned_edge=RIGHT)), run_time=0.4)


# ------------------------------------------------ s30 · the review sheet

class S30(Shot):
    def play_shot(self):
        self.add(backdrop(), heading('', 'Gate 1 · Human decision'), note(SIMULATED))
        left, right = box(5.0, 4.0, WARM, 0.05).move_to([-4.1, 0.75, 0]), box(8.05, 4.0, COOL, 0.05).move_to([2.625, 0.75, 0])

        def title(tag, text, b):
            return VGroup(words(tag, 28, COOL, True), words(text, 28, INK, True)).arrange(RIGHT, buff=0.2).next_to(b.get_corner(UL), DR, buff=0.28)
        ta, tb = title('(a)', 'Returned to 03 Plan', left), title('(b)', 'Checklist', right)
        miss = VGroup(tick(False, 0.3), words('Missing check\nfor uncertainty', 26, line_spacing=0.8)).arrange(RIGHT, buff=0.3).next_to(ta, DOWN, buff=0.4).align_to(ta, LEFT)
        fixed = words('Revision · Check both\ninterval limits in\nresults.json', 26, COOL, line_spacing=0.8).next_to(miss, DOWN, buff=0.45).align_to(miss[1], LEFT)
        turn = link((miss[0].get_x(), miss.get_bottom()[1] - 0.05), (miss[0].get_x(), fixed.get_y()), (fixed.get_left()[0] - 0.08, fixed.get_y()), color=COOL)
        asks = ('A check for each criterion?', 'Measure, cutoff and rule fixed in advance?', 'Could a result rule out the hypothesis?')
        rows = VGroup(*(VGroup(Square(0.42, color=MUTED, stroke_width=3), words(t, 24)) for t in asks))
        for r in rows:
            r.arrange(RIGHT, buff=0.25)
        rows.arrange(DOWN, buff=0.38, aligned_edge=LEFT).next_to(tb, DOWN, buff=0.4).align_to(tb, LEFT)
        rest = words('No evidence → not verified', 24, MUTED).move_to([rows.get_left()[0], -0.85, 0], aligned_edge=LEFT)
        sign = box(13.25, 0.8, COOL, 0.16).move_to([0.025, -1.85, 0])
        yes = VGroup(tick(True, 0.36), words('Approved', 32, COOL, True)).arrange(RIGHT, buff=0.25).move_to([-6.3, -1.85, 0], aligned_edge=LEFT)
        why = words('· Checks and rejection rule specified', 30).next_to(yes, RIGHT, buff=0.2)
        seat(yes[1], -1.85), seat(why, -1.85)

        # 1 · returned, revised
        self.add(left, ta, miss)
        self.at(1)
        self.play(Create(turn), FadeIn(fixed), FadeIn(right), FadeIn(tb), FadeIn(rows), FadeIn(rest), run_time=0.5)

        # 2 · the first question, 3 · the other two, then the decision with its reason
        marks = [tick(True).move_to(r[0]) for r in rows]
        self.at(2)
        self.play(Create(marks[0]), rows[0][1].animate.set_color(COOL), run_time=0.6)
        self.at(3)
        self.play(Create(marks[1]), rows[1][1].animate.set_color(COOL), run_time=0.6)
        self.until(self.lines[2][1] - 2.2)
        self.play(Create(marks[2]), rows[2][1].animate.set_color(COOL), run_time=0.6)
        self.play(FadeIn(sign), FadeIn(yes), FadeIn(why), run_time=0.5)


# ------------------------------------------------ s32 · figure plate

class S32(Shot):
    def play_shot(self):
        def panel(tag, name, lines, w, h, gap=0.24):
            b = box(w, h, COOL, 0.07)
            top = Rectangle(width=w, height=0.58, stroke_width=0, fill_color=COOL, fill_opacity=0.25).align_to(b, UP)
            t = VGroup(words(tag, 26, COOL, True), Text(name, font=MONO, font_size=26, color=INK, weight=BOLD)).arrange(RIGHT, buff=0.2).move_to(top).align_to(b, LEFT).shift(RIGHT * 0.22)
            text = VGroup(*lines).arrange(DOWN, buff=gap, aligned_edge=LEFT).next_to(top, DOWN, buff=gap).align_to(t, LEFT)
            return VGroup(b, top, t, text)
        need = words('Data needed · Both thermometer records', 26)
        a = panel('(a)', 'plan.md', [words('One station · 1986–2025', 26), need], 7.65, 1.85, 0.2)
        b = panel('(b)', 'plan.json', [VGroup(tick(True, 0.34), words('Each criterion\nhas a check', 26, line_spacing=0.8)).arrange(RIGHT, buff=0.3)], 3.95, 1.85)
        c = panel('(c)', 'protocol.json', [words('Daily maximum ≥ 35.0 °C', 26), words('HY2 · Compare the 95% interval with 0 days per decade', 26), words('HY1, HY3 · Compare the 95% interval with 0.2 °C', 26)], 11.8, 2.4, 0.17)
        content = VGroup(VGroup(a, b).arrange(RIGHT, buff=0.2), c).arrange(DOWN, buff=0.2)
        plate = figure_plate(2, 'Port Solvane · Gate 1', content, 'Approved · Checks specified and decision rule fixed')
        nxt = VGroup(box(4.45, 0.62, WARM, 0.16), words('Next · Download list', 28, WARM, True)).move_to([3.67, 3.28, 0])
        seat(nxt[1], 3.28)
        self.add(backdrop(), *plate, note(SIMULATED))

        # 2 · the plan names the data; the list comes next
        self.at(2)
        lock = target_frame(need, buff=0.1, arm=0.2)
        self.play(FadeIn(lock, scale=1.3), run_time=0.6)
        self.until(self.lines[1][1] - 1.5)
        self.play(Create(link((0.7, a.get_top()[1] + 0.03), (0.7, 3.28), (nxt.get_left()[0] - 0.04, 3.28), color=WARM)), FadeIn(nxt, shift=RIGHT * 0.2), run_time=0.7)
