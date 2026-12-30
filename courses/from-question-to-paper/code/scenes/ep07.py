from stage import *
from theme import *

# Values of 08_Results/hot-days/experiments/results.json as given in the script (trend_spliced, trend_corrected).
RESULTS = '08_Results/hot-days/experiments/results.json'
VALUE, LOW, HIGH_END, YEARS = 0.5957, -1.0183, 2.2097, 40


# ------------------------------------------------ parts of this episode

def mono(text, size=LABEL, color=INK, bold=False, **kw):
    return Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL, **kw)


def block(lines, x, y, size=LABEL, color=INK, font=FONT, bold=False, pitch=None):
    """Lines of text with the left edge at x and the first line centred on y, at a fixed line distance."""
    pitch, out = pitch or size * 0.0158, VGroup()
    for i, t in enumerate(lines):
        row = Text(t.strip(), font=font, font_size=size, color=color, weight=BOLD if bold else NORMAL)
        row.move_to([x + 0.17 * (len(t) - len(t.lstrip())), 0, 0], aligned_edge=LEFT)
        out.add(seat(row, y - i * pitch))
    return out


def middle(lines, x, y, size=LABEL, **kw):
    """block() centred vertically on y."""
    pitch = kw.pop('pitch', None) or size * 0.0158
    return block(lines, x, y + (len(lines) - 1) * pitch / 2, size, pitch=pitch, **kw)


def rule(y, strong=False, x0=-6.6, x1=6.6):
    return Line([x0, y, 0], [x1, y, 0], color=MUTED, stroke_width=3 if strong else 1.2, stroke_opacity=1 if strong else 0.5)


def on(lock, mob, buff=0.12):
    """Move the one target frame of a screen to another object."""
    return Transform(lock, target_frame(mob, buff=buff, arm=0.2))


# ------------------------------------------------ boards

class S02(Shot):
    def play_shot(self):
        simulated = words('Teaching example,\nsimulated data', NOTE, MUTED, line_spacing=0.8).move_to([3.75, -2.35, 0], aligned_edge=LEFT).set_z_index(5)
        self.add(backdrop(), simulated)
        scene = earth_zoom(self, 2.9, text='Port Solvane')
        station = scene[1].station
        lock = target_frame(station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.5), run_time=0.5)
        self.at(3)
        self.play(lock.animate.scale(1.35), rate_func=there_and_back, run_time=1.0)


class S07(Shot):
    X = (-6.5, -3.6, 1.2, 3.75)

    def row(self, y, name, key, stored, shown, color):
        x = self.X
        return VGroup(middle(name, x[0], y, BODY, color=color, bold=True), middle([key], x[1], y, 28, font=MONO),
                      middle([stored], x[2], y, BODY, font=MONO), middle([shown], x[3], y, 46, color=color, bold=True))

    def play_shot(self):
        x = self.X
        head = heading('(a)', 'Annual hot-day trend')
        file = path(RESULTS, 26).move_to([-6.6, 2.45, 0], aligned_edge=LEFT)
        names = VGroup(middle(['Key'], x[1], 1.4, color=COOL, bold=True), middle(['Stored value'], x[2], 1.4, color=COOL, bold=True),
                       middle(['Days per decade', '(rounded)'], x[3], 1.4, color=COOL, bold=True))
        before = self.row(0.05, ['Before', 'correction'], 'trend_spliced.value', '3.8940', '3.89', WARM)
        after = self.row(-1.65, ['After', 'correction'], 'trend_corrected.value', '0.5957', '0.60', COOL)
        self.add(backdrop(), head, note())
        self.play(FadeIn(file), FadeIn(names), Create(rule(0.85, True)), FadeIn(before), run_time=0.45)
        self.play(Create(rule(-0.8)), run_time=0.15)
        lock = target_frame(before[3], buff=0.16, arm=0.2)
        self.play(FadeIn(lock, scale=1.8), run_time=0.4)
        self.until(self.lines[0][1] + 0.15)
        self.play(on(lock, before[1], 0.16), run_time=0.7)
        self.at(2)
        self.play(on(lock, before[0], 0.16), run_time=0.5)
        self.at(3)
        self.play(FadeIn(after), before.animate.set_opacity(0.55), Create(rule(-2.4)), on(lock, after, 0.16), run_time=0.6)


class S11(Shot):
    def play_shot(self):
        y = 0.35
        line = NumberLine([-2, 3, 1], length=11.4, color=MUTED, stroke_width=3, tick_size=0.09).move_to([0, -1.0, 0])
        ticks = numbers(line, [-2, -1, 0, 1, 2, 3], LABEL, MUTED, text=lambda v: str(v).replace('-', '−'))
        name = words('Hot-day trend (days per decade)', 28).next_to(line, DOWN, buff=0.68)
        grid = VGroup(*(Line(line.n2p(v), line.n2p(v) + UP * 2.2, color=MUTED, stroke_width=1.2, stroke_opacity=0.22) for v in (-2, -1, 1, 2, 3)))
        zero = DashedLine(line.n2p(0), line.n2p(0) + UP * 2.2, color=INK, stroke_width=2.5, dash_length=0.1)
        at = lambda v: line.n2p(v) + UP * (y - line.get_y())
        head = heading('(a)', 'Port Solvane station after correction')
        source = mono('results.json · trend_corrected', NOTE, MUTED).move_to([-6.6, 2.72, 0], aligned_edge=LEFT)

        def key(symbol, text, x, gap=0.35):
            return VGroup(symbol.move_to([x, 1.98, 0]), words(text, LABEL).next_to([x + gap, 1.98, 0], RIGHT, buff=0.1))
        key_dot = key(Dot(radius=0.13, color=WARM), 'Estimate', -6.35)
        bar = VGroup(Line(LEFT * 0.35, RIGHT * 0.35), Line(UP * 0.12, DOWN * 0.12).shift(LEFT * 0.35), Line(UP * 0.12, DOWN * 0.12).shift(RIGHT * 0.35)).set_stroke(COOL, 6)
        key_bar = key(bar, '95% confidence interval', -3.2, 0.5)

        self.add(backdrop(), head, source, note())
        self.play(Create(line), FadeIn(ticks), FadeIn(name), FadeIn(grid), run_time=0.9)
        dot = Dot(at(VALUE), radius=0.17, color=WARM).set_z_index(3)
        value = words('0.60', 48, WARM, True).next_to(dot, UP, buff=0.28)
        self.until(1.9)
        self.play(FadeIn(dot, shift=DOWN * 0.8), FadeIn(key_dot), run_time=0.6)
        self.play(FadeIn(value, shift=UP * 0.15), run_time=0.5)

        self.at(2)
        self.play(Create(zero), run_time=0.5)
        start, end = self.lines[1][:2]
        cap = lambda v: Line(UP * 0.2, DOWN * 0.2, color=COOL, stroke_width=7).move_to(at(v))
        left, right = Line(at(VALUE), at(LOW), color=COOL, stroke_width=8), Line(at(VALUE), at(HIGH_END), color=COOL, stroke_width=8)
        low, high = (words(t, 38, COOL, True).next_to(at(v), UP, buff=0.34) for t, v in (('−1.02', LOW), ('2.21', HIGH_END)))
        self.until(start + (end - start) * 0.34)
        self.play(Create(left), FadeIn(key_bar), run_time=0.8)
        self.play(FadeIn(cap(LOW)), FadeIn(low), run_time=0.3)
        self.until(start + (end - start) * 0.68)
        self.play(Create(right), run_time=0.8)
        self.play(FadeIn(cap(HIGH_END)), FadeIn(high), run_time=0.3)

        self.at(3)
        years = VGroup(*(Square(0.085, stroke_width=0, fill_color=INK, fill_opacity=0.9) for _ in range(YEARS))).arrange_in_grid(rows=2, buff=0.055)
        count = words('n = 40 years', BODY, INK, True).move_to([6.6, 2.1, 0], aligned_edge=RIGHT)
        years.next_to(count, DOWN, buff=0.2).align_to(count, RIGHT)
        self.play(FadeIn(count), LaggedStart(*(FadeIn(s) for s in years), lag_ratio=0.03), run_time=1.0)


class S18(Shot):
    """The claims keep their place; the column that the voice names appears beside them. At the end the whole table."""

    def play_shot(self):
        self.add(backdrop(), heading('(a)', 'claim_table.csv · Course worksheet only'), note())
        file = mono(RESULTS, 24, MUTED).move_to([-6.6, 2.66, 0], aligned_edge=LEFT)
        y1, y2, yh, x = 0.72, -1.4, 2.05, 0.1
        head = middle(['Claim'], -6.5, yh, 28, color=COOL, bold=True)
        rules = VGroup(rule(1.72, True), rule(-0.45), rule(-2.35))
        claim1 = middle(['Estimated change at this station', 'after correction: +0.60 hot days', 'per decade (−1.02 to 2.21,', 'n = 40 years).'], -6.5, y1, 28)
        claim2 = middle(['We cannot confirm an increase.'], -6.5, y2, 28)
        self.play(FadeIn(head), Create(rules), run_time=0.4)
        self.play(FadeIn(claim1, shift=UP * 0.2), run_time=0.5)
        self.play(FadeIn(claim2, shift=UP * 0.2), run_time=0.5)

        self.at(2)
        h = middle(['Type'], x, yh, 28, color=COOL, bold=True)
        t1, t2 = middle(['Result'], x, y1, 38, color=COOL, bold=True), middle(['Interpretation'], x, y2, 38, bold=True)
        self.play(FadeIn(h), FadeIn(t1, shift=LEFT * 0.2), run_time=0.4)
        self.play(FadeIn(t2, shift=LEFT * 0.2), run_time=0.4)

        self.at(3)
        h2 = VGroup(middle(['Evidence file'], x, yh, 28, color=COOL, bold=True), middle(['Key'], x + 2.65, yh, 28, color=COOL, bold=True))
        files = VGroup(middle(['results.json'], x, y1, 24, font=MONO), middle(['results.json'], x, y2, 24, font=MONO))
        k1 = middle(['trend_corrected.value', 'trend_corrected.ci', 'trend_corrected.n'], x + 2.65, y1, 24, font=MONO, pitch=0.5)
        k2 = middle(['trend_corrected.ci', 'verdicts.HY2'], x + 2.65, y2, 24, font=MONO, pitch=0.5)
        self.play(FadeOut(VGroup(h, t1, t2)), run_time=0.25)
        self.play(FadeIn(h2), FadeIn(files), FadeIn(file), run_time=0.35)
        self.play(FadeIn(k1, shift=LEFT * 0.2), FadeIn(k2, shift=LEFT * 0.2), run_time=0.4)
        self.at(4)
        lock = target_frame(k1, buff=0.14, arm=0.2)
        self.play(FadeIn(lock, scale=1.4), run_time=0.5)
        self.until(self.lines[3][0] + 1.6)
        self.play(on(lock, k2, 0.14), run_time=0.5)

        self.at(5)
        h3 = middle(['Limit'], x, yh, 28, color=COOL, bold=True)
        l1 = middle(['One station only'], x, y1, 30)
        l2 = VGroup(*middle(['Interval includes zero.', 'An increase remains possible.'], x, y2, 30, pitch=0.56))
        self.play(FadeOut(VGroup(h2, files, k1, k2)), run_time=0.25)
        self.play(FadeIn(h3), FadeIn(l1), FadeIn(l2), on(lock, l2[0], 0.14), run_time=0.5)

        self.at(6)
        self.play(FadeOut(VGroup(head, claim1, claim2, rules, h3, l1, l2, lock)), run_time=0.25)
        xs, s = (-6.5, -2.85, -0.5, 1.55, 4.25), NOTE
        rows = VGroup(VGroup(*(middle([t], a, 2.12, NOTE, color=COOL, bold=True) for t, a in zip(('Claim', 'Type', 'Evidence file', 'Key', 'Limit'), xs))))
        ya, yb, yc = 0.86, -0.7, -1.89
        rows.add(VGroup(middle(['Estimated change at', 'this station after', 'correction: +0.60 hot', 'days per decade (−1.02', 'to 2.21, n = 40 years).'], xs[0], ya, s),
                        middle(['Result'], xs[1], ya, s, color=COOL), middle(['results.json'], xs[2], ya, s - 2, font=MONO),
                        middle(['trend_corrected', '  .value', '  .ci', '  .n'], xs[3], ya, s, font=MONO), middle(['One station only'], xs[4], ya, s)))
        rows.add(VGroup(middle(['We cannot confirm', 'an increase.'], xs[0], yb, s), middle(['Interpretation'], xs[1], yb, s),
                        middle(['results.json'], xs[2], yb, s - 2, font=MONO), middle(['trend_corrected', '  .ci', 'verdicts.HY2'], xs[3], yb, s, font=MONO),
                        middle(['Interval includes', 'zero. An increase', 'remains possible.'], xs[4], yb, s)))
        last = VGroup(middle(['Climate warming might', 'explain the increase.'], xs[0], yc, s), middle(['Speculation'], xs[1], yc, s, color=WARM),
                      middle(['not verified'], 0.45, yc, 32, color=WARM, bold=True), middle(['No causes', 'compared.', 'Remove.'], xs[4], yc, s))
        lines = VGroup(rule(1.82, True), rule(-0.1), rule(-1.3), rule(-2.48))
        self.play(FadeIn(rows), FadeIn(lines), FadeIn(last), run_time=0.4)
        self.play(FadeIn(target_frame(last[2], buff=0.13, arm=0.2), scale=1.4), run_time=0.4)
        self.until(self.lines[5][1] + 0.1)
        cut = VGroup(*(Line(t.get_left() + LEFT * 0.05, t.get_right() + RIGHT * 0.05, color=WARM, stroke_width=4) for t in last[0]))
        self.play(LaggedStart(*(Create(c) for c in cut), lag_ratio=0.5), last[0].animate.fade(0.4), run_time=0.7)


class S21(Shot):
    def play_shot(self):
        self.add(backdrop(), note())

        # 1 · the sentence of the manuscript
        head = heading('(a)', 'manuscript.md')
        parts = VGroup(*(words(t, 44, c, b) for t, c, b in (('0.60', INK, True), ('hot days per decade', INK, False), ('(', INK, False), ('-1.02', INK, True), ('to', INK, False),
                                                              ('2.21', INK, True), (',', INK, False), ('n =', INK, False), ('40', INK, True), ('years)', INK, False))))
        for row, y in ((parts[:2], 1.0), (parts[2:], -0.3)):
            x = -5.2
            for t in row:
                symbol = t.original_text
                t.move_to([x, y, 0], aligned_edge=LEFT)
                if symbol == ',':
                    t.set_y(y - 0.24)
                elif symbol == '(':
                    t.set_y(y)
                else:
                    seat(t, y)
                x = t.get_right()[0] + (0.06 if symbol == '(' else 0.32)
        parts[6].shift(LEFT * 0.25)
        VGroup(*parts[7:]).shift(LEFT * 0.2)
        page = box(12.0, 3.4).move_to([0, 0.35, 0])
        self.play(FadeIn(head), FadeIn(page), FadeIn(parts), run_time=0.5)
        lock = target_frame(parts[0], buff=0.14, arm=0.2)
        self.until(1.1)
        self.play(FadeIn(lock, scale=1.6), parts[0].animate.set_color(WARM), run_time=0.35)
        for i in (3, 5, 8):
            self.play(on(lock, parts[i], 0.12), parts[i].animate.set_color(WARM), run_time=0.35)
            self.wait(0.15)

        # 2-4 · one entry
        self.at(2, -0.2)
        self.play(FadeOut(VGroup(head, page, parts, lock)), run_time=0.25)
        head = heading('(b)', 'numbers.json · One entry')
        rows, step = VGroup(), mono('0' * 20, 28).width / 19.9
        for i, (field, value) in enumerate((('"text":', '"0.60",'), ('"file":', f'"{RESULTS}",'), ('"key":', '"trend_corrected.value",'), ('"scale":', '1'))):
            y = 2.05 - i * 0.62
            a = seat(mono(field, 28, MUTED).move_to([-5.8, y, 0], aligned_edge=LEFT), y)
            b = mono(value, 28).move_to([-5.8 + 9 * step, y, 0], aligned_edge=LEFT)
            rows.add(VGroup(a, seat(b, y)))
        brace = VGroup(mono('{', 28, MUTED).move_to([-6.2, 2.05, 0]), mono('}', 28, MUTED).move_to([-5.8 + 11.4 * step, 2.05 - 3 * 0.62, 0]))
        card = box(13.2, 2.75).move_to([0, 1.12, 0])
        self.play(FadeIn(head), FadeIn(card), FadeIn(brace), FadeIn(rows), run_time=0.35)
        shown, stored = words('0.60', 60, INK, True).move_to([3.0, -1.2, 0]), words('0.5957', 60, INK, True).move_to([-3.0, -1.2, 0])
        lock = target_frame(rows[0][1], buff=0.1, arm=0.16)
        self.play(FadeIn(lock, scale=1.4), rows[0][1].animate.set_color(WARM), FadeIn(shown, shift=DOWN * 0.3), run_time=0.45)
        self.at(3)
        self.play(on(lock, VGroup(rows[1][1], rows[2][1]), 0.1), rows[0][1].animate.set_color(INK), VGroup(rows[1][1], rows[2][1]).animate.set_color(WARM), run_time=0.5)
        self.play(FadeIn(stored, shift=DOWN * 0.3), run_time=0.5)
        self.at(4)
        arrow = Arrow([-1.4, -1.2, 0], [1.75, -1.2, 0], buff=0.1, color=COOL, stroke_width=6, max_tip_length_to_length_ratio=0.12)
        units = VGroup(*(words('days per decade', LABEL, MUTED).next_to(m, DOWN, buff=0.22) for m in (stored, shown)))
        self.play(on(lock, rows[3][1], 0.1), VGroup(rows[1][1], rows[2][1]).animate.set_color(INK), rows[3][1].animate.set_color(WARM), run_time=0.45)
        self.play(GrowArrow(arrow), FadeIn(units), run_time=0.6)

        # 5 · the other three numbers
        self.at(5, -0.25)
        self.play(FadeOut(VGroup(head, card, brace, rows, lock, shown, stored, arrow, units)), run_time=0.25)
        head = heading('(c)', 'Same file and scale')
        shared = VGroup(mono(f'"file": "{RESULTS}"', 24), mono('"scale": 1', 24)).arrange(DOWN, buff=0.2, aligned_edge=LEFT).move_to([-6.2, 2.2, 0], aligned_edge=LEFT)
        top = box(13.2, 1.15).move_to([0, 2.2, 0])
        names = VGroup(middle(['text'], -5.2, 1.0, 30, color=COOL, font=MONO, bold=True), middle(['key'], -1.6, 1.0, 30, color=COOL, font=MONO, bold=True))
        self.play(FadeIn(head), FadeIn(top), FadeIn(shared), FadeIn(names), Create(rule(0.6, True)), run_time=0.4)
        for i, (t, k) in enumerate((('-1.02', 'trend_corrected.ci.0'), ('2.21', 'trend_corrected.ci.1'), ('40', 'trend_corrected.n'))):
            y = 0.1 - i * 0.92
            self.play(FadeIn(middle([t], -5.2, y, 38, font=MONO, bold=True), shift=RIGHT * 0.2), FadeIn(middle([k], -1.6, y, 34, font=MONO), shift=RIGHT * 0.2), FadeIn(rule(y - 0.46)), run_time=0.55)
            self.wait(0.12)


class S23(Shot):
    def play_shot(self):
        repo = mono('github.com/lofophil/research', 34, bold=True).move_to([-6.6, 3.36, 0], aligned_edge=LEFT)
        folder = mono('AI_Workflow/06_AI_Paper/templates/', LABEL, COOL).move_to([-6.6, 2.78, 0], aligned_edge=LEFT)
        credit = words('AI Paper by lofophil, https://github.com/lofophil/research · CC BY 4.0', NOTE, MUTED).move_to([-6.6, -2.3, 0], aligned_edge=LEFT)
        self.add(backdrop(), repo, folder, credit, note())

        def node(tag, lines, y, font, color=COOL):
            b = box(4.6, 0.95, color).move_to([-4.3, y, 0])
            return VGroup(b, middle([tag], -6.4, y, LABEL, color=COOL, bold=True), middle(lines, -5.8, y, LABEL, font=font))
        draft, final = node('(a)', ['09_draft.md'], 1.75, MONO), node('(c)', ['11_manuscript.md'], -1.35, MONO)
        review = node('(b)', ['Results review', 'and rerun'], 0.2, FONT, MUTED)
        down = VGroup(*(Arrow([-4.3, a, 0], [-4.3, b, 0], buff=0.06, color=MUTED, stroke_width=5, max_tip_length_to_length_ratio=0.4) for a, b in ((1.27, 0.68), (-0.28, -0.87))))
        self.play(LaggedStart(FadeIn(draft, shift=RIGHT * 0.3), FadeIn(final, shift=RIGHT * 0.3), lag_ratio=0.5), run_time=1.1)
        self.play(FadeIn(review), GrowArrow(down[0]), GrowArrow(down[1]), run_time=0.5)

        pane = box(8.2, 4.05, MUTED, 0.05).move_to([2.5, 0.2, 0])
        x = -1.25

        def file(name, px, y, color=MUTED):
            t = mono(name, LABEL)
            return VGroup(box(3.2, 0.62, color).move_to([px, y, 0]), seat(t.move_to([px, y, 0]), y))

        # 2 · draft while the experiment runs
        self.at(2)
        lock = target_frame(draft, buff=0.08, arm=0.25)
        when = middle(['During the experiment'], x, 1.8, BODY, color=WARM, bold=True)
        label = middle(['Writing materials'], x, 1.12, LABEL, color=MUTED)
        inputs = VGroup(*(file(n, 0.4, 0.45 - i * 0.75) for i, n in enumerate(('review.md', 'references.bib', 'data_card.md'))))
        arrow = Arrow([2.1, -0.3, 0], [3.0, -0.3, 0], buff=0.05, color=COOL, stroke_width=6, max_tip_length_to_length_ratio=0.35)
        product = VGroup(middle(['Introduction', 'and methods'], 3.2, 0.72, 28), file('draft.md', 4.8, -0.3, COOL))
        self.play(FadeIn(lock, scale=1.2), FadeIn(pane), FadeIn(when), run_time=0.5)
        self.play(FadeIn(label), LaggedStart(*(FadeIn(f, shift=RIGHT * 0.2) for f in inputs), lag_ratio=0.3), run_time=0.9)
        self.play(GrowArrow(arrow), FadeIn(product), run_time=0.6)

        # 3 · review and rerun, then the full manuscript
        self.at(3)
        self.play(FadeOut(VGroup(when, label, inputs, arrow, product)), on(lock, review, 0.08), run_time=0.5)
        ways = VGroup(*(VGroup(box(7.5, 1.35, c).move_to([2.5, y, 0]), middle([a], x + 0.2, y + 0.3, LABEL, color=c, bold=True), middle([b], x + 0.2, y - 0.28, BODY))
                        for a, b, y, c in (('Program:', 'automatic rerun', 1.05, COOL), ('Templates:', 'rerun it yourself', -0.65, WARM))))
        self.play(LaggedStart(*(FadeIn(w, shift=UP * 0.2) for w in ways), lag_ratio=0.4), run_time=0.8)
        start, end = self.lines[2][:2]
        self.until(start + (end - start) * 0.56)
        self.play(FadeOut(ways), on(lock, final, 0.08), run_time=0.35)
        inputs = VGroup(*(file(n, 0.4, 1.2 - i * 1.0) for i, n in enumerate(('draft.md', 'results.json', 'analysis.md'))))
        plus = VGroup(*(words('+', 28, MUTED).move_to([0.4, y, 0]) for y in (0.7, -0.3)))
        arrow = Arrow([2.1, 0.2, 0], [3.0, 0.2, 0], buff=0.05, color=COOL, stroke_width=6, max_tip_length_to_length_ratio=0.35)
        paper, register = file('manuscript.md', 4.8, 0.7, COOL), file('numbers.json', 4.8, -0.3, COOL)
        both = words('+', 28, MUTED).move_to([4.8, 0.2, 0])
        self.play(FadeIn(inputs), FadeIn(plus), run_time=0.5)
        self.play(GrowArrow(arrow), FadeIn(paper), FadeIn(register), FadeIn(both), run_time=0.5)

        # 4 · the paper is what has to be checked next
        self.at(4)
        self.play(on(lock, paper, 0.12), VGroup(inputs, plus, arrow, register, both).animate.fade(0.6), paper[0].animate.set_stroke(WARM), run_time=0.6)


class S29(Shot):
    def play_shot(self):
        self.add(backdrop(), note())
        todo = checklist(['Result, interpretation or speculation?', 'Evidence and limit for each claim?', 'File and key for every number?'], 38)
        todo.arrange(DOWN, buff=0.75, aligned_edge=LEFT).move_to([-5.6, 0.35, 0], aligned_edge=LEFT)
        self.add(todo)
        self.at(1)
        head = heading('', 'Your task · Three sentences')
        self.play(FadeIn(head, shift=DOWN * 0.2), run_time=0.6)
        self.at(2)
        lock = target_frame(todo[0], buff=0.2)
        self.play(FadeIn(lock, scale=1.15), run_time=0.4)
        start, end = self.lines[1][:2]
        self.until(start + (end - start) * 0.42)
        self.play(Transform(lock, target_frame(todo[1], buff=0.2)), run_time=0.5)
        self.at(3)
        self.play(Transform(lock, target_frame(todo[2], buff=0.2)), run_time=0.5)

        # the files of this episode as one figure
        self.until(self.lines[2][1] + 0.05)
        self.play(FadeOut(VGroup(todo, head, lock)), run_time=0.25)

        def panel(x, width, tag, title):
            b = box(width, 4.1).move_to([x, 0, 0])
            left = x - width / 2 + 0.22
            return VGroup(b, middle([tag], left, 1.7, LABEL, color=COOL, bold=True), block(title, left + 0.62, 1.7, NOTE, font=MONO, bold=True)), left
        a, xa = panel(-4.1, 3.6, '(a)', ['claim_table.csv'])
        a.add(middle(['Course worksheet only'], xa, 1.2, 20, color=MUTED))
        for i, (t, ok) in enumerate((('Result', True), ('Interpretation', True), ('Speculation', False))):
            y = 0.35 - i * 0.75
            a.add(tick(ok, 0.26).move_to([xa + 0.2, y, 0]), middle([t], xa + 0.55, y, LABEL, color=INK if ok else MUTED))
        b, xb = panel(-0.2, 4.0, '(b)', ['draft.md', '→ manuscript.md'])
        b.add(middle(['After correction,', 'we cannot confirm', 'an increase in', 'hot days at this', 'station.'], xb, -0.4, LABEL, pitch=0.5))
        c, xc = panel(3.9, 4.0, '(c)', ['numbers.json'])
        c.add(middle(['0.60'], xc, 0.75, 44, color=WARM, bold=True), middle(['hot days per decade'], xc, 0.15, LABEL),
              Arrow([xc + 0.3, -0.12, 0], [xc + 0.3, -0.72, 0], buff=0.03, color=COOL, stroke_width=5, max_tip_length_to_length_ratio=0.4),
              middle(['results.json', '→ trend_corrected.value'], xc, -1.2, 20, font=MONO, pitch=0.42))
        plate = figure_plate(7, 'manuscript.md + numbers.json', VGroup(a, b, c), 'Every Number Has an Address')
        frame, tag, content, caption = plate
        self.play(FadeIn(frame), FadeIn(tag), FadeIn(caption), run_time=0.3)
        self.play(LaggedStart(*(FadeIn(p, shift=UP * 0.25) for p in content), lag_ratio=0.3), run_time=0.9)
