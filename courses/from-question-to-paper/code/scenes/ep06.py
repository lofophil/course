"""Episode 6 · Let the Result Be What It Is.
S06 and S30 use S20 annual counts supplied with the revision.
The reported estimates and intervals follow episodes/ep06.json.
"""
from stage import *
from theme import *

SPLICED, CORRECTED, POSTHOC = (3.89, 2.06, 5.73), (0.60, -1.02, 2.21), (1.77, -0.27, 3.80)      # hot days per decade
BIAS, EXTRA, RESIDUAL = (0.8166, 0.7864, 0.8468), (-0.0709, -0.1851, 0.0433), (-0.0424, -0.0718, -0.0129)      # °C
SCRIPT = 'analyse.py → results.json'
KEY = 'Point = estimate   Bar = 95% confidence interval'


# ------------------------------------------------ parts of this episode

def left(mob, x, y):
    return mob.move_to([x, y, 0], aligned_edge=LEFT)


def source(text=SCRIPT):
    """Source of the numbers, bottom right."""
    return words(text, NOTE, MUTED).move_to([RIGHT_EDGE - 0.2, NOTE_Y, 0], aligned_edge=RIGHT)


def interval(line, value, y, color=COOL, marker='circle', cap=0.16, size=0.13):
    """Point estimate with a capped bar at the height y above the number line."""
    m, lo, hi = (np.array([line.n2p(v)[0], y, 0]) for v in value)
    kw = dict(color=color, stroke_width=5)
    return VGroup(Line(lo, hi, **kw), Line(lo + DOWN * cap, lo + UP * cap, **kw), Line(hi + DOWN * cap, hi + UP * cap, **kw), mark(marker, color, size).move_to(m))


def scale(x0, x1, step, width, y, name, x=0.0, digits=1):
    """Horizontal axis with numbers and a name; [0] is the NumberLine."""
    line = NumberLine([x0, x1, step], length=width, color=MUTED, stroke_width=2.5, include_numbers=False, tick_size=0.08).move_to([x, y, 0])
    ticks = numbers(line, [x0 + i * step for i in range(int(round((x1 - x0) / step)) + 1)], NOTE, MUTED,
                    text=lambda v: f'{v + 0.0:.{digits}f}'.replace('-0.00', '0.00').replace('-', '−') if abs(v) > 1e-9 else '0')
    return VGroup(line, ticks, words(name, LABEL).next_to(line, DOWN, buff=0.62))


def upright(line, value, top, color=INK):
    """Dashed vertical line at a value of the axis."""
    x, y = line.n2p(value)[:2]
    return DashedLine([x, y, 0], [x, top, 0], color=color, stroke_width=3.5, dash_length=0.14)


def verdict(text, color):
    t = words(text, 36, color, True)
    return VGroup(box(t.width + 0.7, 0.85, color, 0.14).move_to(t), t)


# ------------------------------------------------ boards

class S02(Shot):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, 3.1, '(a)', 'Port Solvane')
        lock = target_frame(scene[1].station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.2), run_time=0.4)
        self.until(self.lines[0][1] + 0.1)

        head, src = heading('(b)', 'Daily maximum (°C)'), note(SIMULATED)
        line = NumberLine([32, 37, 1], length=11.5, color=MUTED, stroke_width=3, include_numbers=False).move_to([0, -1.35, 0])
        ticks = numbers(line, range(32, 38), BODY, INK)
        x = lambda v: line.n2p(v)[0]

        def ray(v, y, color, text):
            arrow = Arrow([x(v), y, 0], [x(37) + 0.3, y, 0], buff=0, color=color, stroke_width=6, max_tip_length_to_length_ratio=0.05)
            return VGroup(arrow, Dot([x(v), y, 0], radius=0.13, color=color), words(text, BODY, color, True).move_to([x(v), y + 0.5, 0], aligned_edge=LEFT))

        planned, proposed = ray(35, 1.75, COOL, 'Planned ≥ 35 °C'), ray(34, 0.45, WARM, 'Proposed ≥ 34 °C')
        self.play(FadeOut(scene), FadeOut(lock), FadeIn(VGroup(head, src, line, ticks)), run_time=0.45)
        self.play(FadeIn(planned, shift=RIGHT * 0.3), FadeIn(proposed, shift=RIGHT * 0.3), run_time=0.5)

        self.at(2)
        y = -0.75
        extra = VGroup(Line([x(34), y, 0], [x(35), y, 0], color=WARM, stroke_width=9), Dot([x(34), y, 0], radius=0.14, color=WARM),
                       Circle(0.14, color=WARM, stroke_width=4, fill_color=BACKGROUND, fill_opacity=1).move_to([x(35), y, 0]))
        frame = target_frame(extra, buff=0.16, arm=0.2)
        name = words('Extra days: 34 °C ≤ daily maximum < 35 °C', BODY).move_to([0, -2.3, 0])
        self.play(FadeIn(extra), FadeIn(frame, scale=1.8), FadeIn(name), run_time=0.6)


# S20 · hot_days_per_year.csv (simulated data)
# One count per year in chronological order. Only the 2007–2025 readings change.
YEARS = list(range(1986, 2026))
JOINED_COUNTS = [14, 12, 3, 5, 8, 18, 1, 11, 18, 8, 19, 32, 9, 15, 11, 13, 8, 23, 14, 9, 18, 25, 22, 15, 23, 23, 22, 29, 13, 21, 27, 30, 17, 37, 17, 19, 20, 16, 24, 20]
CORRECTED_COUNTS = [14, 12, 3, 5, 8, 18, 1, 11, 18, 8, 19, 32, 9, 15, 11, 13, 8, 23, 14, 9, 18, 14, 16, 11, 12, 14, 15, 16, 9, 14, 17, 20, 11, 24, 9, 8, 11, 9, 15, 11]


def annual_plot(corrected, bottom, compact=False):
    """Return axes, annual markers and fit separately for the narration in S06."""
    counts, estimate, color, shape = ((CORRECTED_COUNTS, CORRECTED, COOL, 'circle') if corrected
                                      else (JOINED_COUNTS, SPLICED, WARM, 'square'))
    if len(counts) != len(YEARS) or len(set(YEARS)) != 40:
        raise ValueError('Expected 40 distinct years and one count per year')
    slope, intercept = np.polyfit(YEARS, counts, 1)
    if round(slope * 10, 2) != estimate[0]:
        raise ValueError(f'Annual counts give {slope * 10:.4f} days per decade, expected {estimate[0]:.2f}')

    x0, width, height, radius = (-6.12, 3.78, 0.94, 0.036) if compact else (-5.52, 6.96, 1.49, 0.064)
    style = dict(color=MUTED, stroke_width=1.8, include_ticks=False, include_numbers=False)
    x = NumberLine([1985, 2026, 1], length=width, **style).move_to([x0 + width / 2, bottom, 0])
    y = NumberLine([0, 40, 20], length=height, **style).rotate(PI / 2).move_to([x0, bottom + height / 2, 0])
    point = lambda year, count: [x.n2p(year)[0], y.n2p(count)[1], 0]
    grid = VGroup(*(Line(point(1985, n), point(2026, n), color=MUTED, stroke_opacity=0.4, stroke_width=1.3)
                    for n in (20, 40)))
    ticks = (1986, 1996, 2006, 2016, 2025)
    for year in ticks:
        grid.add(Line(point(year, 0), point(year, 40), color=MUTED, stroke_opacity=0.22, stroke_width=1.2))
    axes = VGroup(grid, x, y, numbers(y, (0, 40) if compact else (0, 20, 40), 20, MUTED, LEFT))
    if corrected:
        if not compact:
            axes.add(numbers(x, ticks, 20, MUTED))
        axes.add(words('Year (1986–2025)', 20 if compact else NOTE).next_to(x, DOWN, buff=0.16 if compact else 0.49))
    dots = VGroup(*(mark(shape, color, radius).move_to(point(year, n)) for year, n in zip(YEARS, counts)))
    # Keep every marker in front of the fitted line, including points on the line.
    dots.set_stroke(BACKGROUND, width=0.65 if compact else 1.2).set_z_index(2)
    line = Line(*(point(year, slope * year + intercept) for year in (YEARS[0], YEARS[-1])),
                color=INK, stroke_width=2.3 if compact else 3.8)
    return axes, dots, line


class S06(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED), source('Daily maximum ≥ 35 °C'))
        inputs = words('protocol.json + Processed data + analyse.py', BODY)
        out = Text('08_Results/hot-days/experiments/results.json', font=MONO, font_size=30, color=COOL)
        header = VGroup(inputs, out).arrange(DOWN, buff=0.23, aligned_edge=LEFT).move_to([0, 2.42, 0])
        self.play(FadeIn(inputs), run_time=0.3)
        self.play(FadeIn(out, shift=UP * 0.12), run_time=0.4)
        self.play(header.animate.scale(0.76).move_to([-6.6, 3.25, 0], aligned_edge=LEFT), run_time=0.6)

        top, joined, first_fit = annual_plot(False, 0.54)
        lower, fixed, second_fit = annual_plot(True, -1.67)
        titles = VGroup(left(words('(a) Joined without correction', LABEL, WARM, True), -5.52, 2.36),
                        left(words('(b) Corrected', LABEL, COOL, True), -5.52, 0.15),
                        words('Hot days per year', 24).rotate(PI / 2).move_to([-6.42, 0.18, 0]))
        rule = Line([-6.6, 2.73, 0], [6.6, 2.73, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.55)
        self.play(FadeIn(VGroup(rule, titles, top, lower)), run_time=0.5)
        self.at(2)
        self.play(FadeIn(joined), FadeIn(fixed), run_time=0.75)

        self.at(3)
        symbols = VGroup(mark('square', WARM, 0.085), mark('circle', COOL, 0.085)).arrange(RIGHT, buff=0.12)
        key = VGroup(symbols, words('Annual count', NOTE), Line(LEFT * 0.26, RIGHT * 0.26, color=INK, stroke_width=3.8),
                     words('Fitted trend', NOTE)).arrange(RIGHT, buff=0.18).move_to([6.6, 3.25, 0], aligned_edge=RIGHT)
        self.play(Create(first_fit), Create(second_fit), FadeIn(key), run_time=0.85)

        self.at(4)
        unit = VGroup(words('Trend in hot days per decade', NOTE, INK, True),
                      words('[95% interval]', 22, MUTED)).arrange(DOWN, buff=0.09).move_to([4.23, 2.22, 0])

        def reading(field, result, color, y):
            value, lo, hi = result
            label = Text(field, font=MONO, font_size=26, color=color)
            num = words(f'{value:.2f} [{lo:.2f}, {hi:.2f}]'.replace('-', '−'), 32, INK, True)
            group = VGroup(label, num, words('n = 40 years', NOTE, MUTED)).arrange(DOWN, buff=0.18)
            return group.move_to([4.23, y, 0])

        a = reading('trend_spliced', SPLICED, WARM, 1.02)
        b = reading('trend_corrected', CORRECTED, COOL, -1.19)
        self.play(FadeIn(unit), FadeIn(a), FadeIn(b), run_time=0.45)
        frame = target_frame(a[1], buff=0.12, arm=0.18)
        self.play(FadeIn(frame), run_time=0.3)
        # The pause before “to zero point six zero” ends 60% through the fourth line.
        start, end = self.lines[3][:2]
        self.until(start + 0.60 * (end - start))
        self.play(Transform(frame, target_frame(b[1], COOL, buff=0.12, arm=0.18)), run_time=0.4)


class S14(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))
        head = heading('(a)', 'Decision rule fixed before the run')
        x0, rows = -3.6, (1.75, 0.35, -1.05)
        cut = DashedLine([x0, -1.85, 0], [x0, 2.3, 0], color=INK, stroke_width=4, dash_length=0.16)
        axis = Arrow([-6.5, -1.95, 0], [-0.75, -1.95, 0], buff=0, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.05)
        higher = words('higher', NOTE, MUTED).next_to(axis, UP, buff=0.0).align_to(axis, RIGHT)
        line_name = words('Decision line', LABEL).next_to(cut, UP, buff=0.1)
        self.play(FadeIn(head), Create(cut), FadeIn(line_name), run_time=0.7)
        self.play(GrowArrow(axis), FadeIn(higher), run_time=0.5)

        def bar(a, b, y, color, marker):
            kw = dict(color=color, stroke_width=6)
            return VGroup(Line([a, y, 0], [b, y, 0], **kw), *(Line([v, y - 0.17, 0], [v, y + 0.17, 0], **kw) for v in (a, b)), mark(marker, color, 0.14).move_to([(a + b) / 2, y, 0]))

        kinds = [((-2.9, -1.1), COOL, 'circle', 'Entire 95% confidence interval above', '→ supported'),
                 ((-6.1, -4.3), WARM, 'square', 'Entire interval below', '→ rejected'),
                 ((-4.7, -2.3), INK, 'triangle', 'Line in interval', '→ insufficient evidence')]
        frame, shown = None, VGroup(head, cut, axis, higher, line_name)
        for i, ((a, b), color, marker, when, then) in enumerate(kinds):
            self.at(i + 2)
            m, y = bar(a, b, rows[i], color, marker), rows[i]
            text = VGroup(left(words(when, 28), -0.35, y + 0.27), left(words(then, 34, color, True), -0.35, y - 0.28))
            new = target_frame(m, buff=0.17)
            self.play(Create(m), FadeIn(text, shift=RIGHT * 0.2), FadeIn(new, scale=1.6) if frame is None else Transform(frame, new), run_time=0.7)
            frame = frame or new
            shown.add(m, text)

        # 5 · first hypothesis; the viewer decides
        self.at(5, -0.1)
        ax = scale(0, 1, 0.2, 11.4, -1.0, '2005 mean difference, new − old (°C)')
        head2 = heading('(b)', 'HY1 · Does the new thermometer read higher?')
        line = upright(ax[0], 0.2, 1.3)
        name = words('Decision line = 0.2 °C', LABEL).next_to(line, UP, buff=0.12)
        hy1 = interval(ax[0], BIAS, 0.0, COOL)
        num = VGroup(words('bias_c   0.8166 [0.7864, 0.8468] °C', BODY, COOL, True), words('Estimate and 95% confidence interval', LABEL), words('n = 358 paired days', LABEL))
        num.arrange(DOWN, buff=0.16, aligned_edge=RIGHT).move_to([6.5, 1.75, 0], aligned_edge=RIGHT)
        self.play(FadeOut(shown), FadeOut(frame), run_time=0.35)
        self.play(FadeIn(VGroup(ax, head2, name, source(), hy1, num)), Create(line), run_time=0.6)


class S17(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED), source())
        key = words(KEY, NOTE, MUTED).move_to([0, -2.25, 0])
        # 1-3 · HY2
        ax = scale(-2, 3, 1, 11.0, -0.75, 'Hot days per decade', digits=0)
        head = heading('(a)', 'HY2 · Increase after correction')
        num = left(words('trend_corrected   0.60 [−1.02, 2.21]   n = 40 years', BODY), -6.6, 2.45)
        zero = upright(ax[0], 0, 1.3)
        name = words('Decision line = 0', LABEL).next_to(zero, UP, buff=0.1)
        hy2 = interval(ax[0], CORRECTED, 0.35, COOL)
        self.add(head, ax, num, key)
        self.play(Create(zero), FadeIn(name), Create(hy2), run_time=0.8)
        self.at(2)
        v = verdict('insufficient evidence', INK).move_to([3.65, 1.5, 0])
        self.play(FadeIn(v, scale=1.2), run_time=0.5)
        self.at(3)
        x0, x1 = ax[0].n2p(0)[0], ax[0].n2p(CORRECTED[2])[0]
        rise = Rectangle(width=x1 - x0, height=0.62, stroke_width=0, fill_color=WARM, fill_opacity=0.28).move_to([(x0 + x1) / 2, 0.35, 0]).set_z_index(-1)
        self.play(GrowFromEdge(rise, LEFT), run_time=0.7)

        # 4, 5 · HY3
        self.at(4, -0.1)
        ax2 = scale(-0.2, 0.3, 0.1, 11.0, -0.75, 'Mean gap on hot days − mean gap on other days (°C)')
        head2 = heading('(b)', 'HY3 · Larger gap on hot days?')
        num2 = left(words('hot_day_extra_c   −0.0709 [−0.1851, 0.0433] °C', BODY), -6.6, 2.5)
        facts = VGroup(left(words('27 hot and 690 other paired days', LABEL), -6.6, 1.95), left(words('Gap = new − old', LABEL, MUTED), -6.6, 1.5),
                       left(words('2005–2006 · Hot by old thermometer', LABEL, MUTED), -6.6, 1.05))
        cut = upright(ax2[0], 0.2, 0.95)
        name2 = words('Decision line = 0.2 °C', LABEL).next_to(cut, UP, buff=0.1)
        hy3 = interval(ax2[0], EXTRA, 0.1, WARM, 'square')
        self.play(FadeOut(VGroup(ax, head, num, zero, name, hy2, v, rise)), run_time=0.4)
        self.play(FadeIn(VGroup(ax2, head2, num2, facts)), run_time=0.6)
        self.play(Create(cut), FadeIn(name2), Create(hy3), run_time=0.9)
        a, b = ax2[0].n2p(EXTRA[2])[0], ax2[0].n2p(0.2)[0]
        space = Rectangle(width=b - a, height=0.5).move_to([(a + b) / 2, 0.1, 0])
        self.until(self.lines[3][0] + 2.6)
        self.play(FadeIn(target_frame(space, INK, buff=0.12), scale=1.6), run_time=0.6)
        self.at(5)
        self.play(FadeIn(verdict('rejected', WARM).move_to([5.05, 2.35, 0]), scale=1.2), run_time=0.5)


class S21(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))
        # 1, 2 · the check on 2006
        head = heading('(a)', 'Check on 2006 · mean of corrected new − old (°C)')
        num = left(words('check_residual_c   −0.0424 [−0.0718, −0.0129] °C', BODY), -6.6, 2.45)
        n = left(words('n = 359 paired days', LABEL), -6.6, 1.9)
        ax = scale(-0.08, 0.02, 0.02, 11.4, -0.95, 'Corrected new − old (°C)', digits=2)
        zero = upright(ax[0], 0, 1.05)
        name = words('Zero = no average difference', LABEL).next_to(zero, UP, buff=0.1).align_to([6.6, 0, 0], RIGHT)
        dot = interval(ax[0], RESIDUAL, 0.1, COOL)
        key = words(KEY, NOTE, MUTED).move_to([0, -2.3, 0])
        src = source('analyse.py → results.json · check_residual_c')
        self.play(FadeIn(VGroup(head, ax, key, src)), run_time=0.6)
        self.play(Create(zero), FadeIn(name), run_time=0.6)
        self.until(self.lines[0][0] + 2.6)
        self.play(Create(dot), FadeIn(num), FadeIn(n), run_time=1.0)
        self.at(2)
        a, b = ax[0].n2p(RESIDUAL[2])[0], ax[0].n2p(0)[0]
        frame = target_frame(Rectangle(width=b - a, height=0.5).move_to([(a + b) / 2, 0.1, 0]), buff=0.12)
        step = left(words('Smaller than the 0.1 °C recording step', LABEL, WARM, True), -6.6, 1.35)
        self.play(FadeIn(frame, scale=1.6), FadeIn(step), run_time=0.6)

        # 3 · b goes in as one fixed value
        self.at(3, -0.1)
        self.play(FadeOut(VGroup(head, num, n, ax, zero, name, dot, key, src, frame, step)), run_time=0.35)
        head2 = heading('(b)', 'Corrected trend with b held fixed')
        one = VGroup(words('b = mean of new − old, 2005 · 358 pairs', 22), words('b   0.8166 [0.7864, 0.8468] °C', 28, COOL, True)).arrange(DOWN, buff=0.2)
        two = VGroup(words('0.60 [−1.02, 2.21]', 28, COOL, True), words('hot days per decade · n = 40 years', 22)).arrange(DOWN, buff=0.2)
        left_box = VGroup(box(6.35, 1.35, COOL).move_to(one), one).move_to([-3.42, 2.0, 0])
        right_box = VGroup(box(5.5, 1.35, COOL).move_to(two), two).move_to([3.85, 2.0, 0])
        arrow = Arrow(left_box.get_right(), right_box.get_left(), buff=0.12, color=INK, stroke_width=5, max_tip_length_to_length_ratio=0.25)
        out = words('Uncertainty in b excluded', BODY, WARM, True).move_to([0, 0.88, 0])
        self.play(FadeIn(head2), FadeIn(left_box), run_time=0.5)
        self.play(GrowArrow(arrow), FadeIn(right_box), run_time=0.5)
        self.play(FadeIn(out, shift=UP * 0.15), run_time=0.4)

        # 4 · the two ends of b
        self.at(4)
        head3 = VGroup(words('(c)', 34, COOL, True), words('Two checks · Trend estimates only', 34, INK, True)).arrange(RIGHT, buff=0.22)
        left(head3, -6.6, 0.1)
        rule = Line([-6.6, 0.48, 0], [6.6, 0.48, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.6)

        def row(y, end, b_value, trend, color, marker):
            r = VGroup(left(words(end, 30), -6.3, y), left(words(b_value, 30, INK, True), -2.4, y), left(words('→', 30, MUTED), -0.2, y),
                       mark(marker, color, 0.13).move_to([0.85, y, 0]), left(words(trend, 30, color, True), 1.2, y))
            for t in (r[0], r[1], r[4]):
                seat(t, y)
            return r

        low = row(-0.72, 'Lower limit of b', '0.7864 °C', '0.85 days per decade', WARM, 'square')
        high = row(-1.52, 'Upper limit of b', '0.8468 °C', '0.60 days per decade', COOL, 'circle')
        self.play(FadeIn(rule), FadeIn(head3), FadeIn(source('analyse.py → results.json · trend_corrected_at_bias_ci')), run_time=0.5)
        self.play(FadeIn(low, shift=RIGHT * 0.2), run_time=0.5)
        mark_row = target_frame(low, buff=0.15, arm=0.22)
        self.play(FadeIn(mark_row, scale=1.15), run_time=0.4)
        self.until(self.lines[3][0] + 4.2)
        same = left(words('Same counts as the main estimate: readings are recorded to 0.1 °C', 24, MUTED), -6.3, -2.15)
        self.play(FadeIn(high, shift=RIGHT * 0.2), Transform(mark_row, target_frame(high, buff=0.15, arm=0.22)), run_time=0.6)
        self.play(FadeIn(same), run_time=0.5)


class S23(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED), source('demos.py → demos.json · Supplement'))
        ax = scale(-2, 4, 1, 11.0, -0.9, 'Corrected trend (hot days per decade)', digits=0)
        first = source('analyse.py → results.json · Primary').shift(UP * 0.38)
        key = left(words(KEY, NOTE, MUTED), -6.6, NOTE_Y + 0.38)
        zero = upright(ax[0], 0, 2.85)
        name = words('Zero = no change · n = 40 years each', NOTE, INK).move_to([6.6, 3.45, 0], aligned_edge=RIGHT)
        a = left(words('(a) Primary · Daily maximum ≥ 35 °C', 28, COOL, True), -6.6, 3.45)
        a_num = words('0.60 [−1.02, 2.21]', 30, COOL, True).move_to([6.6, 2.0, 0], aligned_edge=RIGHT)
        top = interval(ax[0], CORRECTED, 2.0, COOL)
        self.add(ax, zero, name, a, a_num, top, first, key)
        b = left(words('(b) Added after seeing results · Daily maximum ≥ 34 °C', 28, WARM, True), -6.6, 1.0)
        plate = SurroundingRectangle(b, buff=0.08, stroke_width=0, fill_color=BACKGROUND, fill_opacity=1)
        self.at(1)
        self.play(FadeIn(plate), FadeIn(b, shift=RIGHT * 0.2), run_time=0.7)
        self.at(2)
        low = interval(ax[0], POSTHOC, 0.2, WARM, 'square')
        b_num = words('1.77 [−0.27, 3.80]', 30, WARM, True).move_to([6.6, -0.42, 0], aligned_edge=RIGHT)
        self.play(Create(low), FadeIn(b_num), run_time=1.0)
        self.until(self.lines[1][0] + 2.4)
        spot = target_frame(Rectangle(width=0.8, height=0.5).move_to([ax[0].n2p(0)[0], 0.2, 0]), INK, buff=0.1, arm=0.2)
        self.play(FadeIn(spot, scale=1.6), run_time=0.5)
        self.at(3)
        self.play(Transform(spot, target_frame(top, INK, buff=0.2)), VGroup(low, b, b_num).animate.set_opacity(0.6), run_time=0.7)


def window(title, width=13.0, height=4.6, color=COOL):
    """A plain redrawn page: a bar with a title and an empty body."""
    outer = box(width, height, color, 0.05)
    bar = Rectangle(width=width, height=0.7, stroke_width=0, fill_color=color, fill_opacity=0.25).align_to(outer, UP)
    name = words(title, 28, INK, True).move_to(bar).align_to(outer, LEFT).shift(RIGHT * 0.35)
    return VGroup(outer, bar, name)


class S24(Shot):
    def play_shot(self):
        self.add(backdrop())
        # 1, 2 · the template
        page = window('GitHub · github.com/lofophil/research').move_to([0, 0.95, 0])
        file = VGroup(words('(a)', BODY, COOL, True), Text('AI_Workflow/06_AI_Paper/templates/08_experiment.md', font=MONO, font_size=28, color=INK)).arrange(RIGHT, buff=0.25)
        left(file, -6.15, 2.1)
        rule = words('Never edit a number by hand', TITLE, INK, True).move_to([0, 0.75, 0])
        credit = VGroup(words('AI Paper by lofophil, https://github.com/lofophil/research', NOTE, MUTED), words('CC BY 4.0', NOTE, MUTED)).arrange(DOWN, buff=0.14, aligned_edge=LEFT)
        left(credit, -6.15, -0.7)
        tab = VGroup(words('Course example · Port Solvane', NOTE, INK), words('Teaching example, simulated data', NOTE, MUTED)).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
        tab = VGroup(box(tab.width + 0.5, tab.height + 0.35, MUTED).move_to(tab), tab).move_to([-6.6, -2.3, 0], aligned_edge=LEFT)
        self.play(FadeIn(page), FadeIn(tab), run_time=0.5)
        self.play(FadeIn(file, shift=RIGHT * 0.2), run_time=0.5)
        self.play(FadeIn(rule), FadeIn(credit), run_time=0.5)
        self.at(2)
        frame = target_frame(rule, buff=0.22)
        self.play(FadeIn(frame, scale=1.4), run_time=0.5)

        # 3 · Case B, the file only
        self.at(3, -0.1)
        self.play(FadeOut(VGroup(page, file, rule, credit, tab, frame)), run_time=0.35)
        case = window('Case B · Real project · View only', height=2.75).move_to([0, 2.0, 0])
        tag = left(words('(b)', BODY, COOL, True), -6.15, 2.05)
        where = left(Text('projects/05_C_Factor/code/R-20261220-225634/experiments/', font=MONO, font_size=26, color=MUTED), -5.35, 2.05)
        name = left(Text('stats.py', font=MONO, font_size=36, color=INK, weight=BOLD), -5.35, 1.3)
        self.play(FadeIn(case), FadeIn(tag), FadeIn(where), run_time=0.5)
        self.play(FadeIn(name), FadeIn(target_frame(name, buff=0.14, arm=0.2), scale=1.4), run_time=0.5)

        # 4 · the review
        self.at(4)
        title = words('Review and revision', BODY, INK, True).move_to([0, 0.1, 0])
        old, new = verdict('supported', MUTED), verdict('insufficient evidence', INK)
        old.move_to([-3.6, -1.0, 0]), new.move_to([2.9, -1.0, 0])
        arrow = Arrow(old.get_right(), new.get_left(), buff=0.15, color=WARM, stroke_width=6, max_tip_length_to_length_ratio=0.2)
        self.play(FadeIn(title), FadeIn(old), FadeIn(left(words('Translated from Chinese', NOTE, MUTED), -6.6, NOTE_Y)), run_time=0.6)
        self.until(self.lines[3][0] + 3.0)
        self.play(GrowArrow(arrow), run_time=0.5)
        self.play(FadeIn(new, shift=RIGHT * 0.2), run_time=0.5)


class S30(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))
        plate = box(13.88, 4.55, MUTED, 0.05).move_to([0, 1.4, 0])
        walls = VGroup(*(Line([x, -0.65, 0], [x, 3.45, 0], color=MUTED, stroke_width=1.2, stroke_opacity=0.5) for x in (-2.12, 1.62)))
        # (a) the same annual counts and fits as in S06
        a = left(words('(a) Port Solvane ·', LABEL, COOL, True), -6.68, 3.25)
        unit = left(words('Hot days per year', 22, INK), -6.68, 2.87)
        joined = left(words('Joined', 20, WARM, True), -6.12, 2.46)
        fixed = left(words('Corrected', 20, COOL, True), -6.12, 0.99)
        left_part = VGroup(a, unit, joined, fixed, *annual_plot(False, 1.26, compact=True),
                           *annual_plot(True, -0.21, compact=True))
        # (b) decisions
        b = left(words('(b) Decisions', LABEL, COOL, True), -1.95, 3.2)
        rows = VGroup(*(VGroup(left(words(h, 28, INK, True), -1.95, y + 0.22), left(words(t, 25, c), -1.95, y - 0.22))
                        for h, t, c, y in (('HY1', 'supported', COOL, 2.2), ('HY2', 'insufficient evidence', INK, 1.05), ('HY3', 'rejected', WARM, -0.1))))
        # (c) files
        c = left(words('(c) Experiment outputs', LABEL, COOL, True), 1.82, 3.2)
        mono = lambda text, x, y, color=MUTED, bold=False: left(Text(text, font=MONO, font_size=20, color=color, weight=BOLD if bold else NORMAL), x, y)
        result = mono('results.json', 2.25, 2.27, INK, True)
        files = VGroup(mono('08_Results/hot-days/experiments/', 1.82, 2.7), result, mono('run_log.md', 2.25, 1.85, INK),
                       mono('08_Results/hot-days/analysis/', 1.82, 1.38), mono('analysis.md', 2.25, 1.0, INK),
                       mono('05_Images/hot-days/figures/', 1.82, 0.48), mono('04_Code/hot-days/', 1.82, -0.04), mono('reproduce.json', 2.25, -0.42, INK))
        check = VGroup(left(words('Check each result', LABEL, COOL, True), -6.6, -1.2),
                       left(words('Estimate + units · 95% confidence interval · Sample size · Source script · Verdict', 24), -6.6, -1.68),
                       left(words('Missing evidence → not verified → return to experiment', 24, WARM), -6.6, -2.14))
        self.play(FadeIn(plate), FadeIn(walls), FadeIn(left_part), run_time=0.5)
        self.play(FadeIn(b), LaggedStart(*(FadeIn(r, shift=RIGHT * 0.15) for r in rows), lag_ratio=0.3), FadeIn(c), FadeIn(files), run_time=0.8)
        self.at(2)
        self.play(FadeIn(target_frame(result, buff=0.08, arm=0.14), scale=1.5), run_time=0.5)
        self.until(self.lines[1][0] + 1.4)
        self.play(FadeIn(check, shift=UP * 0.15), run_time=0.6)
