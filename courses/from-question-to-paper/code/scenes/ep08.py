from stage import *
from theme import *

# Values printed on the boards come from the course run (script ep08, source S20).
ORIGINAL = (-1.02, 0.60, 2.21)
SHIFTED = (0.63, 2.29, 3.94)
UNCORRECTED, TRUE_TREND = 3.89, 0.83
EXAMPLE = 'Port Solvane • ' + SIMULATED
CREDIT = 'AI Paper by lofophil, https://github.com/lofophil/research'
X0 = LEFT_EDGE + 0.2


# ------------------------------------------------ parts of this episode

def say(text, x, y, size=LABEL, color=INK, bold=False, edge=LEFT):
    return seat(words(text, size, color, bold).move_to([x, y, 0], aligned_edge=edge), y)


def mono(text, x, y, size=26, color=INK, bold=False):
    return seat(Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL).move_to([x, y, 0], aligned_edge=LEFT), y)


def panel(x0, x1, y0, y1, color=MUTED, fill=0.06):
    return box(x1 - x0, y1 - y0, color, fill).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def footer():
    """The course example is named apart from the real repository or website above the rule."""
    return VGroup(Line([X0, -2.44, 0], [6.6, -2.44, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.6), note(EXAMPLE))


def planted():
    return say('Errors planted on purpose', 6.6, 3.32, LABEL, WARM, True, RIGHT)


def interval(lo, mid, hi, y, p, color, marker):
    caps = [Line([p(v), y - 0.14, 0], [p(v), y + 0.14, 0], color=color, stroke_width=5) for v in (lo, hi)]
    return VGroup(Line([p(lo), y, 0], [p(hi), y, 0], color=color, stroke_width=5), *caps, mark(marker, color, 0.15).move_to([p(mid), y, 0]))


class Axis(VGroup):
    """Horizontal axis from -2 to 4 with a grid and a clear zero line; p(value) gives x."""

    def __init__(self, y, top, center=3.2, length=6.3):
        super().__init__()
        line = NumberLine(x_range=[-2, 4, 1], length=length, color=MUTED, stroke_width=2.5, tick_size=0.07).move_to([center, y, 0])
        self.p = lambda v: float(line.n2p(v)[0])
        grid = VGroup(*(Line([self.p(v), y, 0], [self.p(v), top, 0], stroke_width=1.2, color=MUTED, stroke_opacity=0.22) for v in range(-2, 5) if v))
        zero = DashedLine([self.p(0), y, 0], [self.p(0), top, 0], color=INK, stroke_width=3, dash_length=0.13)
        ticks = numbers(line, range(-2, 5), NOTE, MUTED, text=lambda v: str(v).replace('-', '−'))
        self.add(grid, line, zero, ticks, words('Days per decade', LABEL).move_to([center, y - 0.78, 0]))


# ------------------------------------------------ boards

class S02(Shot):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, 2.1, '(a)', 'Port Solvane')
        lock = target_frame(scene[1].station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.5), run_time=0.35)

        self.at(2)
        head = heading('(b)', 'Same station, same day?')
        left, w, n, k = -5.25, 0.75, 14, 8

        def track(y, color):
            return VGroup(*(Rectangle(width=w, height=0.8, color=color, stroke_width=2, stroke_opacity=0.65, fill_color=color, fill_opacity=0.07).move_to([left + (i + 0.5) * w, y, 0]) for i in range(n)))

        old, new = track(0.95, COOL), track(-1.35, WARM)
        names = VGroup(say('Old thermometer', left, 1.68, BODY, COOL), say('New thermometer', left, -0.62, BODY, WARM))
        span = VGroup(Line([left, 2.3, 0], [-left, 2.3, 0], color=MUTED, stroke_width=2.5), *(Line([s * left, 2.18, 0], [s * left, 2.42, 0], color=MUTED, stroke_width=2.5) for s in (1, -1)))
        years = plate_label('2005–2006', BODY).move_to([0, 2.3, 0])
        self.play(FadeOut(scene), FadeOut(lock), FadeIn(head), FadeIn(note()), FadeIn(old), FadeIn(new), FadeIn(names), FadeIn(span), FadeIn(years), run_time=0.6)
        x = old[k].get_x()
        a, b = mark('circle', COOL, 0.2).move_to([x, 0.95, 0]), mark('circle', WARM, 0.2).move_to([x, -1.35, 0])
        self.play(FadeIn(a, scale=0.4), run_time=0.45)
        link = DashedLine([x, 0.7, 0], [x, -1.1, 0], color=INK, stroke_width=3)
        self.play(Create(link), run_time=0.4)
        self.play(FadeIn(b, scale=0.4), run_time=0.4)
        self.play(FadeIn(target_frame(VGroup(a, b), INK, 0.3), scale=1.4), run_time=0.5)


class S05(Shot):
    def play_shot(self):
        self.add(backdrop(), planted(), note())
        head = heading('(a)', 'Old July → August')
        months, w, left = ['Jun', 'Jul', 'Aug', 'Sep', 'Oct'], 1.6, -2.55

        def row(y, color, count):
            return VGroup(*(VGroup(Rectangle(width=w - 0.1, height=0.8, color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.12), seat(words(m, BODY), 0)).move_to([left + (i + 0.5) * w, y, 0]) for i, m in enumerate(months[:count])))

        old, new = row(1.75, COOL, 4), row(0.6, WARM, 5)
        names = VGroup(say('Old thermometer', X0, 1.75, BODY, COOL), say('New thermometer', X0, 0.6, BODY, WARM))
        self.play(FadeIn(head), FadeIn(names), FadeIn(old), FadeIn(new), run_time=0.45)
        self.play(old.animate.shift(RIGHT * w), run_time=0.8)
        lock = target_frame(VGroup(old[1], new[2]), WARM, 0.12)
        tag = say('New August', new[2].get_x(), -0.12, LABEL, WARM, True, ORIGIN)
        self.play(FadeIn(lock, scale=1.4), FadeIn(tag), run_time=0.4)

        self.at(2)
        head2 = VGroup(say('(b)', X0, -0.85, BODY, COOL, True), say('Shifted copy • identical reruns', X0 + 0.75, -0.85, BODY, INK, True))

        def run(x):
            bars = VGroup(*(Rectangle(width=0.3, height=h, stroke_width=0, fill_color=WARM, fill_opacity=0.9) for h in (0.22, 0.38, 0.30, 0.46, 0.26, 0.42, 0.34))).arrange(RIGHT, buff=0.16, aligned_edge=DOWN).move_to([x, -1.8, 0])
            return VGroup(box(4.2, 0.85, WARM).move_to([x, -1.8, 0]), bars)

        one, two = run(-2.7), run(2.7)
        same = words('=', 48, INK, True).move_to([0, -1.8, 0])
        self.play(FadeIn(head2), FadeIn(one), run_time=0.35)
        self.play(TransformFromCopy(one, two), FadeIn(same), run_time=0.55)

        self.at(3)
        ax = Axis(-1.2, 1.85)
        head3 = heading('(c)', 'Corrected hot days')
        key = VGroup(interval(-0.35, 0, 0.35, 0, lambda v: v, INK, 'circle').scale(0.8).move_to([X0 + 0.3, 2.5, 0]), say('Estimate and 95% confidence interval', X0 + 0.8, 2.5), say('n = 40 years', 6.6, 2.5, LABEL, INK, False, RIGHT))
        self.play(FadeOut(VGroup(head, names, old, new, lock, tag, head2, one, two, same)), FadeIn(head3), FadeIn(ax), FadeIn(key), run_time=0.5)

        def result(y, name, value, verdict, color):
            return VGroup(say(name, X0, y + 0.27, BODY, color, True), say(value, X0 + 2.05, y + 0.27, 28), say(verdict, X0, y - 0.3, LABEL, INK))

        a = result(1.2, 'Original', '0.60 [−1.02, 2.21]', 'HY2 • insufficient evidence', COOL)
        b = result(-0.35, 'Shifted', '2.29 [0.63, 3.94]', 'HY2 • supported', WARM)
        self.play(FadeIn(a), GrowFromCenter(interval(*ORIGINAL, 1.2, ax.p, COOL, 'circle')), run_time=0.7)
        self.at(3, 1.5)
        self.play(FadeIn(b), GrowFromCenter(interval(*SHIFTED, -0.35, ax.p, WARM, 'square')), run_time=0.7)
        self.play(FadeIn(target_frame(b[2], WARM, 0.13, 0.2), scale=1.3), run_time=0.5)


class S12(Shot):
    def play_shot(self):
        head = heading('', 'Reference and number check • local copy')
        flag = say('Errors planted on purpose', X0, 2.6, LABEL, WARM, True)
        self.add(backdrop(), head, flag, note())
        sub = VGroup(say('(a)', X0, 1.8, BODY, COOL, True), say('Corrected trend • days per decade', X0 + 0.75, 1.8, BODY, INK, True))
        lbox, rbox = panel(X0, -1.9, -1.35, 1.2, WARM), panel(-1.35, 6.6, -1.35, 1.2, COOL)
        lname, rname = mono('numbers.json', X0 + 0.35, 0.75), mono('results.json → trend_corrected.value', -1.0, 0.75)
        printed = say('0.06', -4.25, -0.45, 72, INK, True, ORIGIN)
        raw, rounded = say('0.5957', 0.3, -0.45, 48, INK, False, ORIGIN), say('0.60', 4.7, -0.45, 72, INK, True, ORIGIN)
        arrow = Arrow([1.65, -0.45, 0], [3.3, -0.45, 0], buff=0, color=MUTED, stroke_width=5, max_tip_length_to_length_ratio=0.2)
        self.play(FadeIn(sub), FadeIn(lbox), FadeIn(lname), FadeIn(printed), run_time=0.6)
        self.at(1, 1.1)
        self.play(FadeIn(rbox), FadeIn(rname), FadeIn(raw), run_time=0.6)

        self.at(2)
        lock = target_frame(printed, WARM, 0.2)
        self.play(FadeIn(lock, scale=1.4), run_time=0.4)
        self.play(GrowArrow(arrow), FadeIn(rounded, shift=RIGHT * 0.3), run_time=0.5)
        self.play(Transform(lock, target_frame(rounded, WARM, 0.2)), run_time=0.4)
        bad = VGroup(tick(False), words('Mismatch', TITLE, WARM, True)).arrange(RIGHT, buff=0.3).move_to([0, -1.95, 0])
        self.play(FadeIn(bad, scale=1.2), run_time=0.4)

        self.at(3)
        sub2 = VGroup(say('(b)', X0, 1.8, BODY, COOL, True), say('Saved reference', X0 + 0.75, 1.8, BODY, INK, True))
        card = panel(X0, 6.6, -0.75, 1.25, COOL)
        title = say('A daily homogenized temperature data set for Australia', X0 + 0.4, 0.75, 30)
        doi = mono('DOI 10.1002/joc.3530', X0 + 0.4, -0.15, 30)
        self.play(FadeOut(VGroup(sub, lbox, rbox, lname, rname, printed, raw, rounded, arrow, lock, bad)), FadeIn(sub2), FadeIn(card), FadeIn(title), FadeIn(doi), run_time=0.5)
        beam = Line([X0 + 0.05, 1.2, 0], [6.55, 1.2, 0], color=INK, stroke_width=3)
        self.play(beam.animate.shift(DOWN * 1.9), run_time=1.3, rate_func=linear)
        ok = VGroup(tick(True), words('DOI and title match', BODY, COOL, True)).arrange(RIGHT, buff=0.25).move_to([6.3, -0.15, 0], aligned_edge=RIGHT)
        self.play(FadeOut(beam), FadeIn(ok), run_time=0.4)
        self.at(3, 3.0)
        claim = VGroup(panel(X0, 6.6, -2.15, -1.1, WARM), say('“This study confirms the increase at Port Solvane.”', X0 + 0.4, -1.62, BODY))
        self.play(FadeIn(claim, shift=UP * 0.2), run_time=0.5)


class S20(Shot):
    def play_shot(self):
        repo = path('github.com/lofophil/research', 26).move_to([X0, 3.35, 0], aligned_edge=LEFT)
        real = say('Case B • real project, process only', 6.6, 3.35, LABEL, COOL, True, RIGHT)
        record = mono('projects/05_C_Factor/records/R-20261220-225634.md', X0, 2.7, 24)
        zh = say('Translated from Chinese', 6.6, 2.7, NOTE, MUTED, False, RIGHT)
        self.add(backdrop(), repo, real, record, zh)
        ys, xa, xb = [1.25, 0.05, -1.35], -6.25, 0.5

        def rail(x, y0, y1):
            return Line([x, y0, 0], [x, y1, 0], color=MUTED, stroke_width=3).set_z_index(-1)

        def node(x, y, ok):
            return VGroup(Circle(0.27, color=COOL if ok else WARM, stroke_width=4, fill_color=BACKGROUND, fill_opacity=1), tick(ok, 0.2)).move_to([x, y, 0])

        divider = Line([-0.05, 2.15, 0], [-0.05, -2.0, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.5)
        n1 = VGroup(node(xa, ys[0], True), say('(a)', xa + 0.55, ys[0], BODY, COOL, True), say('Rerun matched', xa + 1.25, ys[0], BODY, INK, True))
        self.play(FadeIn(n1), FadeIn(divider), run_time=0.5)

        self.at(2)
        n2 = VGroup(node(xa, ys[1], False), say('Month error and', xa + 0.55, ys[1] + 0.24, BODY), say('statistical problems', xa + 0.55, ys[1] - 0.24, BODY))
        self.play(Create(rail(xa, ys[0], ys[1])), run_time=0.5)
        self.play(FadeIn(n2), run_time=0.4)
        lock = target_frame(n2[1:], WARM, 0.16)
        self.play(FadeIn(lock, scale=1.3), run_time=0.4)
        self.at(2, 2.3)
        self.play(Create(rail(xa, ys[1], ys[2])), run_time=0.4)
        self.play(FadeIn(VGroup(mark('square', COOL, 0.13).move_to([xa, ys[2], 0]), say('Two experiment revisions', xa + 0.55, ys[2], BODY))), run_time=0.4)

        self.at(3)
        head = VGroup(say('(b)', xb - 0.27, 2.0, 30, COOL, True), say('References and numbers', xb + 0.5, 2.0, 30, INK, True))

        def check(y, a, b, ok):
            return VGroup(node(xb, y, ok), say(a, xb + 0.5, y, 28), say('• ' + b, xb + 3.65, y, 28, INK if ok else WARM, not ok))

        c1, c2, c3 = check(ys[0], 'First check', 'all matched', True), check(ys[1], 'After revision', '2 issues', False), check(ys[2], 'After correction', 'all matched', True)
        self.play(FadeIn(head), FadeIn(c1), Transform(lock, target_frame(c1[1:], COOL, 0.16)), run_time=0.6)
        self.at(4)
        self.play(Create(rail(xb, ys[0], ys[1])), run_time=0.4)
        self.play(FadeIn(c2), Transform(lock, target_frame(c2[1:], WARM, 0.16)), run_time=0.6)
        self.at(5)
        self.play(Create(rail(xb, ys[1], ys[2])), run_time=0.4)
        self.play(FadeIn(c3), Transform(lock, target_frame(c3[1:], COOL, 0.16)), run_time=0.6)


class S25(Shot):
    def play_shot(self):
        repo = path('github.com/lofophil/research', 26).move_to([X0, 3.35, 0], aligned_edge=LEFT)
        root = mono('AI_Workflow/06_AI_Paper/', 0.4, 3.35, 28, COOL, True)
        self.add(backdrop(), repo, say(CREDIT, X0, -2.08, NOTE, MUTED), footer())
        ha = VGroup(say('(a)', X0, 2.45, LABEL, COOL, True), say('Before completion', X0 + 0.6, 2.45, LABEL, INK, True))
        pa = VGroup(panel(X0, -0.15, -1.6, 1.95, COOL), mono('templates/10_review_results.md', X0 + 0.3, 1.55, 25, INK, True))
        self.play(FadeIn(root, shift=RIGHT * 0.3), run_time=0.5)
        self.play(FadeIn(ha), FadeIn(pa), run_time=0.5)

        def job(x, y, a, b):
            return VGroup(say(a, x, y, LABEL), say('→', x, y - 0.44, LABEL, COOL, True), mono(b, x + 0.5, y - 0.44, 25, COOL))

        self.at(2)
        ask = VGroup(say('Methods • statistics', X0 + 0.3, 1.05, 24), say('• selective reporting', X0 + 0.3, 0.67, 24))
        self.play(FadeIn(ask), FadeIn(job(X0 + 0.3, 0.1, 'Review results', 'results_review.md')), run_time=0.5)
        self.at(2, 1.3)
        self.play(FadeIn(job(X0 + 0.3, -0.82, 'Rerun within tolerance', 'reproduction.md')), run_time=0.4)
        self.at(2, 2.5)
        mid = VGroup(box(4.75, 0.55, WARM), seat(words('11 • Complete manuscript.md', 22), 0)).move_to([0.1, 2.45, 0])
        self.play(FadeIn(mid, shift=RIGHT * 0.3), run_time=0.4)

        self.at(3)
        hb = VGroup(say('(b)', 2.87, 2.45, LABEL, COOL, True), say('After completion', 3.47, 2.45, LABEL, INK, True))
        pb = VGroup(panel(0.15, 6.6, 0.0, 1.95, COOL), mono('templates/12_review_paper.md', 0.45, 1.62, 25, INK, True), say('Do key references', 0.45, 1.17, 24), say('support the statements?', 0.45, 0.8, 24),
                    say('Review paper →', 0.45, 0.32, LABEL), mono('paper_review.md', 3.33, 0.32, 25, COOL))
        self.play(FadeIn(hb), FadeIn(pb), run_time=0.5)
        self.at(3, 1.3)
        pc = VGroup(panel(0.15, 6.6, -1.6, -0.15, COOL), say('Check references and numbers', 0.45, -0.47, LABEL, INK, True), mono('11_manuscript.md, last section', 0.45, -0.88, 23), say('→', 0.45, -1.28, LABEL, COOL, True), mono('factcheck.md', 0.95, -1.28, 25, COOL))
        self.play(FadeIn(pc), run_time=0.5)


class S27(Shot):
    def play_shot(self):
        head = heading('(a)', 'Gate 2 • H2')
        order = say('After step 13 • Step 14 website optional', 6.6, NOTE_Y, NOTE, MUTED, False, RIGHT)
        self.add(backdrop(), head, note(), order)

        def sheets(n, color):
            return VGroup(*(Rectangle(width=0.36, height=0.48, color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.18) for _ in range(n))).arrange(RIGHT, buff=0.12)

        files = VGroup(sheets(7, COOL), words('+', BODY), sheets(4, WARM)).arrange(RIGHT, buff=0.25).move_to([X0, 2.4, 0], aligned_edge=LEFT)
        label = say('Episodes 1–7 + four reports', files.get_right()[0] + 0.4, 2.4, BODY)
        self.play(LaggedStart(*(FadeIn(m, shift=DOWN * 0.2) for m in [*files[0], files[1], *files[2]]), lag_ratio=0.12), FadeIn(label), run_time=1.1)
        cols, ys = [X0, -2.55, 5.0], [1.5, 0.7, -0.1, -0.8]
        rules = VGroup(*(Line([X0, y - 0.4, 0], [6.6, y - 0.4, 0], color=MUTED, stroke_width=3 if i == 0 else 1.2, stroke_opacity=1 if i == 0 else 0.5) for i, y in enumerate(ys[:3])))
        top = VGroup(*(say(t, x, ys[0], BODY, COOL, True) for t, x in zip(('Criterion', 'Evidence', 'Status'), cols)))
        r1 = VGroup(say('Same-day pairs', cols[0], ys[1], 30), say('raw files', cols[1], ys[1], 30))
        r2 = VGroup(say('Trace the estimate', cols[0], ys[2], 30), mono('results.json → trend_corrected.value', cols[1], ys[2], 25))
        more = VGroup(*(words('…', BODY, MUTED).move_to([x + 0.2, ys[3], 0]) for x in cols))
        self.play(FadeIn(top), FadeIn(rules), FadeIn(r1), FadeIn(r2), FadeIn(more), run_time=0.7)

        self.at(2)
        options = say('Met / Unmet / Not verified', 0, -1.75, TITLE, INK, True, ORIGIN)
        met = [VGroup(tick(True, 0.28).move_to([5.15, y, 0]), say('Met', 5.45, y, BODY, COOL, True)) for y in ys[1:3]]
        self.play(FadeIn(options), FadeIn(met[0], scale=1.3), run_time=0.5)
        self.play(FadeIn(met[1], scale=1.3), run_time=0.5)

        self.at(3)
        head2 = heading('(b)', 'Written decision')
        reason = VGroup(box(5.2, 1.0, WARM), seat(words('Reason + next step', 36, INK, True), 0)).move_to([X0 + 2.6, 0.55, 0])

        def way(y, a, b, color):
            goal = VGroup(box(4.1, 1.0, color), seat(words(b, 34, INK, True), 0)).move_to([4.55, y, 0])
            arrow = Arrow([-1.3, 0.55, 0], [2.45, y, 0], buff=0.08, color=color, stroke_width=5, max_tip_length_to_length_ratio=0.1)
            return VGroup(arrow, goal, say(a, 0.1, y + (0.25 if y > 0.55 else -0.25), BODY, color, True, ORIGIN))

        w1, w2 = way(1.75, 'Recalculate', '08 Experiment', WARM), way(-0.65, 'Otherwise', '11 Manuscript', COOL)
        self.play(FadeOut(VGroup(head, files, label, top, rules, r1, r2, more, options, *met)), FadeIn(head2), FadeIn(reason), run_time=0.5)
        self.play(FadeIn(w1), run_time=0.45)
        self.play(FadeIn(w2), run_time=0.45)


class S30(Shot):
    def play_shot(self):
        head = heading('(a)', 'Accept • all requirements met')
        why = VGroup(*(VGroup(tick(True).move_to([X0 + 0.25, y, 0]), say(t, X0 + 0.75, y, BODY)) for t, y in (('Dates pair up • estimate matches the file', 2.4), ('Uncertainty reported • decision rule followed', 1.75))))
        self.add(backdrop(), head, why, note())
        self.at(1)
        card = VGroup(panel(X0, 6.6, -2.2, 1.1, COOL), Rectangle(width=13.2, height=0.8, stroke_width=0, fill_color=COOL, fill_opacity=0.28).move_to([0, 0.7, 0]), mono('raw/sealed_answer.json', X0 + 0.4, 0.7, 30, INK, True))
        cover = Rectangle(width=13.1, height=2.4, stroke_width=0, fill_color='#12304A', fill_opacity=1).move_to([0, -0.95, 0])
        self.play(FadeIn(card), FadeIn(cover), run_time=0.45)
        self.at(2)
        key = VGroup(mono('true_hot_day_trend_days_per_decade', X0 + 0.4, -0.1, 28), say('0.83', 6.2, -0.1, TITLE, INK, True, RIGHT))
        both = say('True increase + high reading', X0 + 0.4, -0.85, 36, WARM, True)
        self.play(FadeOut(cover, shift=DOWN * 0.3), FadeIn(key), run_time=0.5)
        self.play(FadeIn(both), run_time=0.4)
        self.at(3)
        bias = VGroup(say('Instrument bias', X0 + 0.4, -1.6, 36), say('+0.80 °C', 6.2, -1.6, TITLE, WARM, True, RIGHT))
        self.play(FadeIn(bias, shift=UP * 0.15), run_time=0.4)

        self.at(3, 1.45)
        ax = Axis(-1.2, 2.6)
        head2 = heading('(b)', 'Hot days per decade • 1986–2025')

        def row(y, name, value, color):
            return VGroup(say(name, X0, y, 34, color, True), say(value, -0.75, y, 34, INK, True, RIGHT))

        r1, r2, r3 = row(2.1, 'Uncorrected', '3.89', WARM), row(1.1, 'True trend', '0.83', INK), row(0.1, 'Corrected', '0.60', COOL)
        m1, m2 = mark('square', WARM, 0.16).move_to([ax.p(UNCORRECTED), 2.1, 0]), mark('triangle', INK, 0.17).move_to([ax.p(TRUE_TREND), 1.1, 0])
        self.play(FadeOut(VGroup(head, why, card, key, both, bias)), FadeIn(head2), FadeIn(ax), run_time=0.5)
        self.play(FadeIn(r1), FadeIn(m1, scale=1.6), FadeIn(r2), FadeIn(m2, scale=1.6), run_time=0.5)
        self.at(4)
        ci = say('95% confidence interval   [−1.02, 2.21]', X0, -0.5, 24)
        held = say('n = 40 years • bias held fixed', X0, -1.05, 24, MUTED)
        self.play(FadeIn(r3), FadeIn(ci), FadeIn(held), GrowFromCenter(interval(*ORIGINAL, 0.1, ax.p, COOL, 'circle')), run_time=0.6)
        self.play(Create(DashedLine([ax.p(TRUE_TREND), 0.9, 0], [ax.p(TRUE_TREND), 0.13, 0], color=WARM, stroke_width=4, dash_length=0.1)), run_time=0.5)


class S34(Shot):
    def play_shot(self):
        repo = path('github.com/lofophil/research', 32).move_to([X0, 3.3, 0], aligned_edge=LEFT)
        self.add(backdrop(), repo, footer())
        root = VGroup(say('(a)', X0, 2.4, BODY, COOL, True), mono('AI_Workflow/06_AI_Paper/', X0 + 0.75, 2.4, 32, INK, True))
        t, x, kw = X0 + 1.0, X0 + 1.5, dict(color=MUTED, stroke_width=2.5)
        tree = VGroup(Line([t, 2.08, 0], [t, 1.1, 0], **kw), *(Line([t, y, 0], [x - 0.12, y, 0], **kw) for y in (1.75, 1.1)))
        guide = mono('GETTING_STARTED.md', x, 1.75, 30)
        folder = VGroup(mono('templates/', x, 1.1, 30), say('• 14 tasks + common rules', x + 2.5, 1.1, 30))
        lone = VGroup(panel(X0, 6.6, -1.05, 0.02, MUTED, 0.05), mono('projects/05_C_Factor/', X0 + 0.35, -0.3, 28, MUTED), say('• all rights reserved • view only', X0 + 4.9, -0.3, 28, MUTED), say('Raw and processed data excluded', X0 + 0.35, -0.76, 24, MUTED))
        self.play(FadeIn(root), run_time=0.5)
        self.play(FadeIn(tree), FadeIn(guide), FadeIn(folder), run_time=0.6)
        self.play(FadeIn(lone), run_time=0.5)

        self.at(2)
        lock = target_frame(guide, WARM, 0.15, 0.2)
        self.play(FadeIn(lock, scale=1.4), run_time=0.45)

        self.at(3)
        self.play(Transform(lock, target_frame(folder, WARM, 0.15, 0.2)), run_time=0.5)
        self.at(3, 1.6)
        one = mono('templates/12_review_paper.md', x + 0.75, 0.45, 30)
        arm = VGroup(Line([x + 0.25, 0.8, 0], [x + 0.25, 0.45, 0], **kw), Line([x + 0.25, 0.45, 0], [x + 0.55, 0.45, 0], **kw))
        self.play(FadeIn(arm), FadeIn(one), run_time=0.5)
        self.play(Transform(lock, target_frame(one, WARM, 0.12, 0.2)), run_time=0.5)
        self.at(3, 3.4)
        self.play(FadeIn(say('AI_Workflow/ • MIT code • CC BY 4.0 text, figures and templates', X0, -1.45, LABEL, COOL)), FadeIn(say(CREDIT, X0, -1.98, LABEL)), run_time=0.5)


class S36(Shot):
    def play_shot(self):
        self.add(backdrop(), footer())
        head = VGroup(say('(a)', X0, 3.32, LABEL, COOL, True), say('Command line • Windows', X0 + 0.6, 3.32, LABEL, INK, True))
        need = VGroup(panel(X0, -1.1, 1.15, 2.9, COOL), say('Python 3.12+ • Git • LibreOffice', X0 + 0.25, 2.5, 24), say('Claude Code or Codex', X0 + 0.25, 1.95, 24), say('• signed in with a subscription', X0 + 0.25, 1.53, 24))
        side = VGroup(Line([X0 + 0.05, 0.95, 0], [X0 + 0.05, -1.0, 0], color=MUTED, stroke_width=3), *(say(t, X0 + 0.25, y, 22, MUTED) for t, y in (('Chinese README', 0.8), ('Optional window in Chinese', 0.33), ('• source only', -0.03), ('Program • no paper', -0.5), ('through Gate 2 yet', -0.86))))
        self.play(FadeIn(head), FadeIn(need), run_time=0.5)
        self.play(FadeIn(side), run_time=0.4)

        self.at(2)
        x, kw = -0.7, dict(color=MUTED, stroke_width=2.5)
        head2 = VGroup(say('(b)', x, 3.32, 30, COOL, True), mono('AI_Workflow/06_AI_Paper/', x + 0.7, 3.32, 30, INK, True))
        tree = VGroup(Line([x + 0.25, 3.02, 0], [x + 0.25, 1.85, 0], **kw), *(Line([x + 0.25, y, 0], [x + 0.55, y, 0], **kw) for y in (2.6, 1.85)))
        other, engine = mono('templates/12_review_paper.md', x + 0.75, 2.6, 28, MUTED), mono('engine/paper_auto.py', x + 0.75, 1.85, 32, INK, True)
        self.play(FadeIn(head2), FadeIn(tree), FadeIn(other), FadeIn(engine), run_time=0.5)
        self.play(FadeIn(target_frame(engine, WARM, 0.14, 0.2), scale=1.4), run_time=0.35)
        index = VGroup(panel(x, 6.6, -0.95, 1.35, COOL), *(Square(0.13, color=COOL, fill_opacity=1, stroke_width=0).move_to([x + 0.35, y, 0]) for y in (0.95, 0.4, -0.15)),
                       *(say(t, x + 0.65, y, 28) for t, y in (('Reruns • references • numbers', 0.95), ('Printed precision', 0.4), ('Unregistered decimals', -0.15), ('in abstract and results', -0.6))))
        self.play(FadeIn(index, shift=DOWN * 0.2), run_time=0.5)

        self.at(3)
        gap = VGroup(panel(X0, 6.6, -2.15, -1.15, WARM, 0.14), say('Missing from numbers.json? Check whole numbers by hand.', 0, -1.65, 28, INK, True, ORIGIN))
        self.play(FadeIn(gap, shift=UP * 0.2), run_time=0.5)
        self.at(4)
        self.play(gap[0].animate.set_stroke(width=7).set_fill(opacity=0.3), run_time=0.5)


class S38(Shot):
    def play_shot(self):
        self.add(backdrop(), footer())
        # 1 · what may be reused
        a = VGroup(panel(X0, 6.6, 0.75, 3.1, COOL), tick(True, 0.5).move_to([X0 + 0.65, 2.3, 0]), say('Workflow templates • CC BY 4.0', X0 + 1.3, 2.3, TITLE, INK, True), say(CREDIT, X0 + 1.3, 1.35, LABEL, COOL))
        padlock = VGroup(Arc(radius=0.2, start_angle=0, angle=PI, color=WARM, stroke_width=6).shift(UP * 0.1), RoundedRectangle(width=0.6, height=0.44, corner_radius=0.06, color=WARM, fill_opacity=1, stroke_width=0).shift(DOWN * 0.12))
        b = VGroup(panel(X0, 6.6, -1.9, 0.25, WARM), padlock.move_to([X0 + 0.65, -0.82, 0]), mono('projects/', X0 + 1.3, -0.82, 38, INK, True), say('• all rights reserved • view only', X0 + 4.1, -0.82, 34))
        self.play(FadeIn(a), run_time=0.5)
        self.at(2)
        self.play(FadeIn(b), run_time=0.5)

        # 2 · the course repository
        self.at(3)
        head = VGroup(say('(a)', X0, 3.32, TITLE, COOL, True), mono('github.com/lofophil/course', X0 + 0.95, 3.32, 38, INK, True))
        x, kw = X0 + 0.95, dict(color=MUTED, stroke_width=2.5)
        where = mono('courses/<name>/handout.pdf', x, 2.2, 38)
        line = VGroup(Line([X0 + 0.35, 2.95, 0], [X0 + 0.35, 2.2, 0], **kw), Line([X0 + 0.35, 2.2, 0], [x - 0.3, 2.2, 0], **kw))
        hint = say('Look for From Question to Paper', x, 1.45, BODY, COOL)
        folder = say("This course's folder name • confirm once online", x, 0.9, LABEL, MUTED)
        self.play(FadeOut(VGroup(a, b)), FadeIn(head), run_time=0.5)
        self.play(FadeIn(line), FadeIn(where), run_time=0.6)
        self.at(3, 1.6)
        self.play(FadeIn(hint), FadeIn(folder), run_time=0.5)
        self.at(4)
        lock = target_frame(where, WARM, 0.18)
        pdf = VGroup(panel(X0, 0.6, -1.9, 0.3, COOL), say('One PDF for the whole course', X0 + 0.35, -0.8, 30, INK, True))
        side = VGroup(panel(0.95, 6.6, -0.75, 0.3, MUTED), say('Exercises • subtitles', 1.2, 0.0, 23), say('Scripts • storyboards • board code', 1.2, -0.45, 23))
        self.play(FadeIn(lock, scale=1.3), FadeIn(pdf), run_time=0.5)
        self.at(4, 1.1)
        self.play(FadeIn(side), run_time=0.4)
        self.at(5)
        off = VGroup(panel(0.95, 6.6, -1.9, -0.95, WARM), say('Videos off GitHub', 1.2, -1.42, BODY, WARM, True))
        self.play(FadeIn(off), run_time=0.4)

        # 3 · the website, drawn by the program
        self.at(6)
        head2 = VGroup(say('(b)', X0, 3.32, TITLE, COOL, True), mono('ozatlas.github.io', X0 + 0.95, 3.32, 38, INK, True))
        page = VGroup(panel(X0, 6.6, -1.75, 2.75, MUTED, 0.05), Rectangle(width=13.2, height=0.8, stroke_width=0, fill_color=MUTED, fill_opacity=0.18).move_to([0, 2.35, 0]), *(Dot([X0 + 0.4 + i * 0.32, 2.35, 0], 0.08, color=MUTED) for i in range(3)))
        lang = say('English / Chinese', 6.25, 2.35, BODY, INK, True, RIGHT)
        foot = VGroup(say('Checked 28 Dec 2026', X0, -2.1, NOTE, MUTED), say('YouTube • PL&RS', 6.6, -2.1, LABEL, INK, False, RIGHT))
        xs, wide = [-6.3, -2.05, 2.2], 4.05

        def section(i, name, rows):
            return VGroup(panel(xs[i], xs[i] + wide, -1.45, 1.65, COOL, 0.07), say(name, xs[i] + 0.25, 1.15, 36, COOL, True), *(say(t, xs[i] + 0.25, y, 25, c) for t, y, c in rows))

        cols = [section(0, 'Research', [('• 1 project', 0.45, INK), ('awaiting acceptance', 0.02, INK), ('Papers • software', -0.55, INK), ('• code', -0.98, INK)]),
                section(1, 'Tools', [('• 4 tools', 0.45, INK), ('• free downloads', 0.02, INK)]),
                section(2, 'Courses', [('→ AI workflows', 0.45, WARM), ('• 1 course', 0.02, INK), ('Course videos', -0.55, INK), ('• handouts • exercises', -0.98, INK)])]
        self.play(FadeOut(VGroup(head, line, where, hint, folder, lock, pdf, side, off)), FadeIn(head2), FadeIn(page), FadeIn(foot), *(FadeIn(c[:2]) for c in cols), run_time=0.5)
        self.play(FadeIn(lang, scale=1.2), run_time=0.4)
        focus = None
        for i, c in enumerate(cols):
            self.at(7 + i)
            frame = target_frame(c[0], WARM, 0.06)
            self.play(FadeIn(c[2:], shift=UP * 0.2), FadeIn(frame) if focus is None else Transform(focus, frame), run_time=0.5)
            focus = focus or frame


class S40(Shot):
    def play_shot(self):
        self.add(backdrop(), note(), panel(-6.95, 6.95, -2.45, 3.8, MUTED, 0.04))
        cols = [-6.7, -2.7, 2.0]
        head = VGroup(say('(a)', cols[0], 3.4, BODY, COOL, True), say('Review checklist', cols[0] + 0.75, 3.4, BODY, INK, True))
        rows = [(2.85, 2.58, ('Check',), ('Can find',), ('Cannot find',)),
                (2.3, 2.04, ('Rerun',), ('whether numbers match',), ('whether the method is sound',)),
                (1.77, 1.17, ('Independent review',), ('method, statistics, argument,', 'source support'), ('may miss errors',)),
                (0.9, 0.3, ('References and numbers',), ('wrong DOI, title or number',), ('whether a source', 'supports a claim'))]
        grid = VGroup()
        for i, (y, rule, *cells) in enumerate(rows):
            grid.add(VGroup(*(say(t, x, y - 0.35 * k, 24 if i == 0 else 22, COOL if i == 0 else INK, i == 0 or j == 0) for j, (x, cell) in enumerate(zip(cols, cells)) for k, t in enumerate(cell)),
                            Line([-6.7, rule, 0], [6.7, rule, 0], color=MUTED, stroke_width=2.5 if i == 0 else 1.2, stroke_opacity=1 if i == 0 else 0.5)))
        names = [mono(t, 0, 0, 20, MUTED) for t in ('results_review.md', 'reproduction.md', 'paper_review.md', 'factcheck.md')]
        strip = VGroup(names[0], *(m for n in names[1:] for m in (words('•', 20, MUTED), n))).arrange(RIGHT, buff=0.3).move_to([0, 0.09, 0])
        pb = VGroup(panel(-6.7, -1.2, -2.35, -0.15, MUTED, 0.06), say('(b)', -6.5, -0.47, LABEL, COOL, True), say('Public research package', -5.9, -0.47, LABEL, INK, True),
                    say('Manuscript • evidence • code', -6.5, -1.02, 24), say('• review reports', -6.5, -1.42, 24), say('Share only permitted materials', -6.5, -2.02, 24, WARM))
        x = -0.82
        pc = VGroup(panel(-1.02, 6.7, -2.35, -0.15, COOL, 0.08), say('(c)', x, -0.47, LABEL, COOL, True), say('Your Gate 2 decision', x + 0.6, -0.47, LABEL, INK, True))
        claim = say('Claim → file and key → limit', x, -0.86, 24)
        accept = say('Accept → human approval before release', x, -1.21, 24, COOL, True)
        back = VGroup(say('Return → reason + step', x, -1.72, 24, WARM, True), say('08 Experiment / 11 Manuscript', x, -2.07, 24))
        self.play(FadeIn(head), LaggedStart(*(FadeIn(r) for r in grid), lag_ratio=0.25), FadeIn(strip), run_time=0.9)
        self.play(FadeIn(pb), FadeIn(pc), run_time=0.4)
        self.at(1, 1.5)
        self.play(FadeIn(claim, shift=RIGHT * 0.2), run_time=0.4)
        self.at(2)
        self.play(FadeIn(accept, shift=RIGHT * 0.2), run_time=0.4)
        self.at(3)
        self.play(FadeIn(back), run_time=0.35)
        self.play(FadeIn(target_frame(back, WARM, 0.07, 0.18), scale=1.2), run_time=0.4)
