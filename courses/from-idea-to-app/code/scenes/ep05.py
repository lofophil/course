from stage import *
from theme import *


# ------------------------------------------------ parts used only in this episode

X0 = LEFT_EDGE + 0.35


def into(shot, n, share):
    """Wait until this share of sentence n has been spoken."""
    a, b, _ = shot.lines[n - 1]
    shot.at(n, after=(b - a) * share)


def left_at(mob, x, y=None):
    """Left edge at x, and the capitals of a text at height y."""
    mob.align_to([x, 0, 0], LEFT)
    if y is None:
        return mob
    return level(mob, y) if isinstance(mob, Text) else mob.set_y(y)


def result(kind, text, size=BODY):
    """Icon of a status with a longer text in the same colour."""
    icon = status(kind, size)[1][0]
    word = label(text, size, STATUS[kind], weight=BOLD)
    word.next_to(icon, RIGHT, buff=0.22)
    return VGroup(icon, level(word, icon.get_y()))


def folder_icon():
    return Rectangle(width=0.42, height=0.3, stroke_color=LINE, stroke_width=3)


def file_icon():
    return Rectangle(width=0.28, height=0.38, stroke_color=INK, stroke_width=2.5)


class S08(Shot):
    """One task from the list becomes one message to the AI."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-1  Teaching example'))
        x = -2.75
        heads = VGroup(left_at(label('Task list', H2, weight=BOLD), X0, 3.0), left_at(label('Message to the AI', H2, weight=BOLD), x, 3.0))
        side = panel(3.2, 4.85).move_to([X0 + 1.6, 0.05, 0])
        rows = VGroup(*(left_at(label(f'T{i}', BODY, font=MONO), X0 + 0.45, 2.02 - 0.655 * (i - 1)) for i in range(1, 8)))
        feature = tag('F3', SMALL).move_to([X0 + 2.2, rows[2].get_y(), 0])
        paper = panel(6.45 - x, 4.85, INK).move_to([(6.45 + x) / 2, 0.05, 0])
        text = ['Do task T3 only: the temperature range.', 'Limits: −10 to 45 °C, after conversion to °C.', 'Write a unit test for it.',
                'Run the tests. Show the complete output.', 'Stop and wait for me.']
        lines = VGroup(*(left_at(label(s, 30, weight=BOLD if i == 2 else NORMAL), x + 0.35, 1.8 - 0.875 * i) for i, s in enumerate(text)))
        self.add(heads, side, rows, paper)

        self.play(lock(target(VGroup(rows[2], feature), buff=0.07)), FadeIn(feature), run_time=0.5)
        self.play(FadeIn(lines[0], shift=UP * 0.1), run_time=0.4)
        into(self, 1, 0.55)
        self.play(FadeIn(lines[1], shift=UP * 0.1), run_time=0.4)

        self.at(2)
        self.play(FadeIn(lines[2], shift=UP * 0.1), run_time=0.5)

        self.at(3)
        self.play(FadeIn(lines[3], shift=UP * 0.1), run_time=0.4)
        into(self, 3, 0.7)
        self.play(FadeIn(lines[4], shift=UP * 0.1), run_time=0.4)


class S14(Shot):
    """The new test fails first; the code is unchanged."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-2  Teaching example. This early error was left in on purpose'))
        head = title('New unit test', 'AC4')
        box = panel(6.3, 3.6, INK).move_to([0, 0.25, 0])
        x = box.get_left()[0] + 0.4
        name = left_at(label('test_77_f_is_in_range', BODY, font=MONO, weight=BOLD), x, 1.5)
        rule = Line([box.get_left()[0], 1.0, 0], [box.get_right()[0], 1.0, 0], stroke_color=LINE, stroke_width=2)
        given = left_at(label('Input: 77.0 F', BODY), x, 0.5)
        expect = left_at(label('Expected: in range', BODY), x, -0.25)
        same = left_at(label('Code: unchanged', BODY, MUTED), x, -1.05)
        card = VGroup(box, name, rule, given, expect, same)

        self.play(FadeIn(head), FadeIn(box), FadeIn(rule), FadeIn(name), run_time=0.6)
        into(self, 1, 0.55)
        self.play(FadeIn(same), run_time=0.5)

        self.at(2)
        self.play(FadeIn(given, shift=UP * 0.1), run_time=0.5)
        into(self, 2, 0.55)
        self.play(FadeIn(expect, shift=UP * 0.1), run_time=0.5)

        self.at(3)
        out = code(['Ran 11 tests', 'FAILED (failures=1)'], numbered=False, head='Output', width=5.9)
        out.align_to([6.45, 0, 0], RIGHT)
        out.shift(UP * (box.get_top()[1] - out.frame.get_top()[1]))
        chip = status('fail', H2).next_to(out.frame, DOWN, buff=0.5).align_to(out.frame, LEFT)
        self.play(card.animate.align_to([X0, 0, 0], LEFT), FadeIn(out, shift=LEFT * 0.3), run_time=0.7)
        into(self, 3, 0.48)
        self.play(FadeIn(chip), run_time=0.3)
        self.play(lock(target(out.line(2), FAIL)), run_time=0.4)


class S20(Shot):
    """77 is outside the Celsius limits, but 77 °F is 25 °C."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-3  Teaching example'))
        axis = NumberLine(x_range=[-20, 90, 10], length=12, color=LINE, stroke_width=4, include_tip=False).move_to([0, -1.2, 0])
        band = Rectangle(width=axis.n2p(45)[0] - axis.n2p(-10)[0], height=0.62, stroke_color=INK, stroke_width=3, fill_color=INK, fill_opacity=0.22)
        band.move_to([(axis.n2p(45)[0] + axis.n2p(-10)[0]) / 2, -1.2, 0])
        ends = VGroup(*(label(t, BODY).move_to([axis.n2p(v)[0], -1.85, 0]) for v, t in ((-10, '−10'), (45, '45'))))
        self.add(title('Limits: −10 to 45 °C'), axis, band, ends)

        def pin(v, color=INK):
            tip = axis.n2p(v) + UP * 0.38
            return Polygon(tip, tip + UP * 0.36 + LEFT * 0.2, tip + UP * 0.36 + RIGHT * 0.2, stroke_width=0, fill_color=color, fill_opacity=1)

        wrong = pin(77)
        wrong_no = label('77', BODY, weight=BOLD).move_to([axis.n2p(77)[0], -1.85, 0])
        seen = label('What the code saw', SMALL).next_to(wrong, UP, buff=0.2)
        self.play(FadeIn(wrong, shift=DOWN * 0.4), FadeIn(wrong_no), FadeIn(seen), run_time=0.7)
        into(self, 1, 0.78)
        self.play(lock(target(ends[1], buff=0.12)), run_time=0.5)

        self.at(2)
        steps = label('(77 − 32) × 5/9 = 25', H1).move_to([0, 1.75, 0])
        self.play(FadeIn(steps, shift=UP * 0.15), run_time=0.6)
        into(self, 2, 0.24)
        right, ghost = pin(25), pin(77, LINE)
        self.add(ghost)
        self.play(Transform(wrong, right, path_arc=0.9), wrong_no.animate.set_color(MUTED), seen.animate.set_color(MUTED), run_time=0.9)
        no = label('25', BODY, weight=BOLD).move_to([axis.n2p(25)[0], -1.85, 0])
        same = label('77 °F = 25 °C', H2, weight=BOLD).next_to(right, UP, buff=0.2)
        self.play(FadeIn(no), FadeIn(same), run_time=0.5)


class S21(Shot):
    """The code changes, the test does not."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-4  Teaching example'))
        before = code(['if not LOW_C <= value <= HIGH_C:'], numbered=False, width=12.9)
        after = code(['if not LOW_C <= to_celsius(value, unit) <= HIGH_C:'], numbered=False, width=12.9)
        before.move_to([0, 2.3, 0])
        after.move_to([0, 0.65, 0])
        names = [left_at(label(s, SMALL, MUTED), X0, m.get_top()[1] + 0.3) for s, m in (('Before', before), ('After', after))]
        self.play(FadeIn(names[0]), FadeIn(before), run_time=0.5)
        into(self, 1, 0.25)
        self.play(FadeIn(names[1]), FadeIn(after, shift=DOWN * 0.2), run_time=0.5)
        self.play(lock(target(after.part(1, 'to_celsius(value, unit)'))), run_time=0.5)

        self.at(2)
        name = left_at(label('test_77_f_is_in_range', BODY, font=MONO, weight=BOLD), X0, -0.95)
        same = left_at(label('Test: unchanged', BODY), X0, -1.65)
        self.play(FadeIn(name), FadeIn(same), run_time=0.5)
        into(self, 2, 0.55)
        out = code(['Ran 11 tests', 'OK'], numbered=False, head='Output', width=3.7)
        out.align_to([4.05, 0, 0], RIGHT)
        out.shift(DOWN * (2.42 + out.get_bottom()[1]))
        chip = status('pass', BODY).align_to([6.45, 0, 0], RIGHT).set_y(out.frame.get_y())
        self.play(FadeIn(out, shift=UP * 0.1), run_time=0.4)
        self.play(FadeIn(chip), run_time=0.4)


class S22(Shot):
    """Four of the seven flagged lines were good Fahrenheit values."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-5  Teaching example, simulated data'), title('station_log.csv: out of range'))
        text = ['line 28   99.9 C', 'line 35   77.0 F', 'line 36   86.9 F', 'line 46  −40.0 C', 'line 70   78.1 F', 'line 71   88.2 F', 'line 79   58.2 C']
        box = panel(6.2, 4.75).move_to([X0 + 3.1, -0.05, 0])
        rows = VGroup(*(left_at(label(s, 34, font=MONO), X0 + 0.6, 1.92 - 0.655 * i) for i, s in enumerate(text)))
        self.add(box, rows)
        fahrenheit = [1, 2, 4, 5]

        into(self, 1, 0.3)
        x = 1.3
        old = left_at(label('Before: 7', 60, weight=BOLD), x, 0.95)
        self.play(FadeIn(old, shift=UP * 0.15), run_time=0.6)
        into(self, 1, 0.73)
        marks = VGroup(*(target(VGroup(rows[i], rows[i + 1]), buff=0.14) for i in (1, 4)))
        self.play(*(lock(m) for m in marks), *(rows[i].animate.set_color(WHITE) for i in fahrenheit), run_time=0.6)

        self.at(2)
        strikes = VGroup(*(Line(rows[i].get_left() + LEFT * 0.12, rows[i].get_right() + RIGHT * 0.12, stroke_color=MUTED, stroke_width=4) for i in fahrenheit))
        new = left_at(label('After: 3', 60, weight=BOLD), x, -0.75)
        self.play(FadeOut(marks), *(rows[i].animate.set_color(LINE) for i in fahrenheit), *(Create(s) for s in strikes),
                  old.animate.set_color(MUTED), FadeIn(new, shift=UP * 0.15), run_time=0.8)


class S25(Shot):
    """The page was corrected, the limit stayed."""

    def play_shot(self):
        self.add(blueprint("Fig. 5-6  Redrawn example, from the project's records"), title('OmniDeck: memory in a 2-hour test'))
        base, scale, x0, x1 = -1.15, 3.1 / 25, -5.5, 3.4

        def h(v):
            return base + (v - 90) * scale

        axes = VGroup(Line([x0, base, 0], [x1, base, 0], stroke_color=LINE, stroke_width=3), Line([x0, base, 0], [x0, h(114), 0], stroke_color=LINE, stroke_width=3))
        ticks = VGroup(*(VGroup(Line([x0 - 0.12, h(v), 0], [x0, h(v), 0], stroke_color=LINE, stroke_width=3), label(str(v), SMALL).next_to([x0 - 0.12, h(v), 0], LEFT, buff=0.12)) for v in (90, 100, 110)))
        name = left_at(label('% of early level', SMALL, MUTED), X0, 2.32)
        note = left_at(label('Axis starts at 90%', 24, MUTED), x1 + 0.2, base)
        limit = DashedLine([x0, h(110), 0], [x1, h(110), 0], stroke_color=INK, stroke_width=4, dash_length=0.16)
        limit_name = left_at(label('Limit 110%', BODY, weight=BOLD), x1 + 0.2, h(110))
        self.play(FadeIn(axes), FadeIn(ticks), FadeIn(name), FadeIn(note), Create(limit), FadeIn(limit_name), run_time=0.9)

        def bar(v, x):
            b = Rectangle(width=2.1, height=h(v) - base, stroke_color=INK, stroke_width=2, fill_color=LINE, fill_opacity=0.75)
            return b.move_to([x, (h(v) + base) / 2, 0])

        def grow(b, value):
            return [GrowFromEdge(b, DOWN), FadeIn(value)]

        xa, xb = -3.5, 1.9
        page_a = level(label('Old web page', BODY).move_to([xa, 0, 0]), -1.5)
        page_b = level(label('New web page', BODY).move_to([xb, 0, 0]), -1.5)
        a, b = bar(111.0, xa), bar(101.4, xb)
        va = label('111.0%', H2, weight=BOLD).next_to(a, UP, buff=0.12)
        vb = label('101.4%', H2, weight=BOLD).next_to(b, UP, buff=0.12)
        ca = status('fail').move_to([xa, base + 0.7, 0])
        cb = status('pass').move_to([xb, base + 0.7, 0])
        into(self, 1, 0.62)
        for m in (limit, ca, cb):
            m.set_z_index(2)
        self.play(*grow(a, va), FadeIn(page_a), run_time=0.8)
        self.play(FadeIn(ca), run_time=0.4)

        self.at(2)
        cause = level(label('Cause: mainly the web page', SMALL).move_to([xa, 0, 0]), -2.15)
        self.play(FadeIn(cause, shift=UP * 0.1), run_time=0.6)

        self.at(3)
        self.play(FadeIn(page_b), run_time=0.4)
        into(self, 3, 0.36)
        kept = left_at(label('Limit unchanged', SMALL), x1 + 0.2, h(110) - 0.55)
        self.play(FadeIn(kept), run_time=0.4)
        into(self, 3, 0.58)
        self.play(*grow(b, vb), run_time=0.6)
        told = level(label('Reason written, person told', SMALL).move_to([xb, 0, 0]), -2.15)
        self.play(FadeIn(cb), FadeIn(told, shift=UP * 0.1), run_time=0.4)


class S26(Shot):
    """Three things are needed before a test may change."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-7'))
        head = title('Change a test?', size=H1)
        frames = VGroup(*(panel(4.15, 3.0) for _ in range(3))).arrange(RIGHT, buff=0.225).move_to([0, 0.65, 0])
        self.play(FadeIn(head), FadeIn(frames), run_time=0.5)

        chart_icon = VGroup(Line([-0.65, -0.5, 0], [0.65, -0.5, 0]), *(Rectangle(width=0.26, height=q).move_to([p, -0.5 + q / 2, 0]) for p, q in ((-0.4, 0.45), (0, 0.75), (0.4, 1.05))))
        page = VGroup(Rectangle(width=0.95, height=1.15), *(Line([-0.28, y, 0], [r, y, 0]) for y, r in ((0.28, 0.28), (0.02, 0.28), (-0.24, 0.05))))
        for g in (chart_icon, page):
            g.set_stroke(INK, 4)
        person = status('needs a person', H2)[1][0].copy().scale(2.0)
        names = ['1  Evidence', '2  Written reason', '3  A person knows']
        modules = []
        for f, icon, n in zip(frames, (chart_icon, page, person), names):
            icon.move_to(f.get_center() + UP * 0.42)
            t = label(n, 28, weight=BOLD).move_to([f.get_x(), 0, 0])
            modules.append(VGroup(icon, level(t, f.get_bottom()[1] + 0.55)))
        for m, share in zip(modules, (0.27, 0.51, 0.71)):
            into(self, 1, share)
            self.play(FadeIn(m, shift=DOWN * 0.3), run_time=0.5)

        self.at(2)
        end = label('One missing? Keep the test', H1, weight=BOLD).move_to([0, -1.75, 0])
        self.play(FadeIn(end, shift=UP * 0.15), run_time=0.6)


class S28(Shot):
    """Where OmniDeck's own tests are, and what one name says."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-8  Redrawn folder view'))
        repo = left_at(label('github.com/lofophil/software', H2, weight=BOLD), X0, 3.0)
        self.play(FadeIn(repo), run_time=0.5)

        y, path = 2.0, 'omnideck/tests/OmniDeck.Tests/'
        icon = folder_icon().move_to([X0 + 0.21, y, 0])
        line = left_at(label(path, H2, font=MONO), X0 + 0.7, y)
        a, b = path.index('tests/'), path.index('OmniDeck.Tests/')
        into(self, 1, 0.19)
        self.play(FadeIn(icon), FadeIn(line[:a]), run_time=0.5)
        into(self, 1, 0.42)
        self.play(FadeIn(line[a:b]), run_time=0.5)
        into(self, 1, 0.68)
        self.play(FadeIn(line[b:]), run_time=0.5)
        self.remove(*line)
        self.add(line)

        def row(icon, text, depth, y):
            x = X0 + 0.7 * depth
            icon.move_to([x + 0.21, y, 0])
            elbow = VMobject(stroke_color=LINE, stroke_width=3).set_points_as_corners([[x - 0.49, y + 0.5, 0], [x - 0.49, y, 0], [x - 0.08, y, 0]])
            return VGroup(elbow, icon, left_at(label(text, BODY, font=MONO), x + 0.65, y))

        self.at(2)
        self.play(FadeIn(row(folder_icon(), 'Settings', 1, 1.2)), run_time=0.4)
        self.play(FadeIn(row(file_icon(), 'SettingsRuleTests.cs', 2, 0.45)), run_time=0.4)
        box = panel(12.9, 1.55, INK).move_to([0, -1.2, 0])
        test = label('Settings_UnknownValuesCountAsDefaults', 40, font=MONO, weight=BOLD).move_to(box)
        self.play(FadeIn(VGroup(box, test)), run_time=0.5)
        into(self, 2, 0.5)
        self.play(lock(target(test, buff=0.18, arm=0.3)), run_time=0.6)


class S29(Shot):
    """Checklist before the code is handed over."""

    def play_shot(self):
        self.add(blueprint('Fig. 5-9'))
        head = title('Development checklist', size=H1)
        text = ['One task at a time', 'A unit test for each core feature', 'A failing test before every fix', 'No test changed just to pass']
        ys = [1.95 - 0.9 * i for i in range(4)]
        boxes = VGroup(*(Rectangle(width=0.5, height=0.5, stroke_color=INK, stroke_width=4, fill_color=PANEL, fill_opacity=1).move_to([X0 + 0.45, y, 0]) for y in ys))
        rows = [left_at(label(s, 40), X0 + 1.1, y) for s, y in zip(text, ys)]
        self.play(FadeIn(head), run_time=0.4)
        self.play(unfold(boxes, run_time=1.0))
        for i, (n, share) in enumerate(((2, 0), (2, 0.42), (3, 0), (3, 0.52))):
            into(self, n, share)
            self.play(FadeIn(rows[i], shift=DOWN * 0.15), run_time=0.5)
        into(self, 3, 0.8)
        rule = Line([X0, -1.4, 0], [6.45, -1.4, 0], stroke_color=LINE, stroke_width=2)
        end = left_at(label('One missing? Keep correcting', H2, weight=BOLD), X0 + 0.2, -1.95)
        self.play(FadeIn(rule), FadeIn(end), run_time=0.5)


class S32(Shot):
    """Sheet 05: what this episode hands over."""

    def play_shot(self):
        self.add(blueprint('Teaching example'), title('Sheet 05  Station Log Checker'))
        body = panel(12.9, 4.95, INK).move_to([0, 0, 0])
        x = X0 + 0.4

        def cell(text, width, at, y):
            box = Rectangle(width=width, height=0.8, stroke_color=INK, stroke_width=2).move_to([at + width / 2, y, 0])
            return box, level(label(text, BODY, font=MONO).move_to([at + width / 2, y, 0]), y)

        paths = VGroup(left_at(label('04_Code/log-checker/src/', 28, MUTED, MONO), x, 2.02), left_at(label('04_Code/log-checker/', 28, MUTED, MONO), x, 0.3))
        cells = [cell('log_core.py, app.py', 5.6, x, 1.25), cell('test_log_core.py', 5.0, x + 6.0, 1.25), cell('build.json', 5.6, x, -0.47)]
        template = left_at(label('Template: workflow/templates/04_develop.md', 22, MUTED), x, -1.95)
        self.play(FadeIn(body), FadeIn(paths), *(FadeIn(c[0]) for c in cells), FadeIn(template), run_time=0.5)
        for (box, text), share in zip(cells, (0.14, 0.38, 0.55)):
            into(self, 1, share)
            self.play(FadeIn(text, shift=DOWN * 0.35), run_time=0.5)

        self.at(2)
        w, right, low = 5.1, body.get_right()[0], body.get_bottom()[1]
        rows = []
        for i, (kind, text) in enumerate((('not verified', 'Software: not verified'), ('pass', 'Unit tests: 11 pass'))):
            box = Rectangle(width=w, height=1.0, stroke_color=INK, stroke_width=2).move_to([right - w / 2, low + 0.5 + i, 0])
            rows.append(VGroup(box, left_at(result(kind, text, SMALL), right - w + 0.3, box.get_y())))
        self.play(FadeIn(rows[1]), run_time=0.5)
        into(self, 2, 0.43)
        self.play(FadeIn(rows[0]), run_time=0.5)
