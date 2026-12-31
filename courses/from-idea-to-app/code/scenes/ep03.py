from stage import *
from theme import *

X0 = LEFT_EDGE + 0.35          # left margin of every board
X1 = -X0


# ------------------------------------------------ parts of this episode

def left_at(m, x, y=None):
    m.align_to([x, 0, 0], LEFT)
    return m if y is None else (level(m, y) if isinstance(m, Text) else m.set_y(y))


def mini(kind, width=3.7, height=2.5):
    """Small outline of the window in one state, without words. [0] is the outer frame."""
    body = panel(width, height, INK)
    top, left = body.get_top()[1], body.get_left()[0]
    pen = dict(stroke_color=INK, stroke_width=2)
    g = VGroup(body, Line([left, top - height * .13, 0], [-left, top - height * .13, 0], **pen))
    for i in range(2):
        g.add(Rectangle(width=width * .24, height=height * .12, **pen).move_to([left + width * (.18 + .29 * i), top - height * .27, 0]))
    if kind == 'normal':
        for i in range(4):
            y = top - height * (.45 + .13 * i)
            g.add(*(Line([left + width * a, y, 0], [left + width * b, y, 0], stroke_color=MUTED, stroke_width=4) for a, b in ((.07, .34), (.4, .62), (.68, .92))))
    elif kind == 'empty':
        g.add(Line([-width * .25, top - height * .62, 0], [width * .25, top - height * .62, 0], stroke_color=MUTED, stroke_width=4))
    else:
        y = top - height * .5
        g.add(Triangle(stroke_color=MUTED, stroke_width=3).scale_to_fit_height(height * .2).move_to([0, y - height * .02, 0]),
              Line([0, y - height * .01, 0], [0, y - height * .08, 0], stroke_color=MUTED, stroke_width=3),
              Line([-width * .25, y - height * .26, 0], [width * .25, y - height * .26, 0], stroke_color=MUTED, stroke_width=4))
    return g


def buttons(win, y, size=SMALL):
    b = VGroup(button('Open CSV', size), button('Export report', size)).arrange(RIGHT, buff=0.3)
    return b.set_y(y).align_to(win[0].get_left() + RIGHT * 0.3, LEFT)


def folder(size=0.5):
    w, h = size * 1.3, size
    return VMobject(stroke_color=LINE, stroke_width=3, fill_color=PANEL, fill_opacity=1).set_points_as_corners(
        [[0, 0, 0], [w, 0, 0], [w, h * .8, 0], [w * .5, h * .8, 0], [w * .4, h, 0], [0, h, 0], [0, 0, 0]])


def sheet_icon(marks, width=1.45, height=1.75):
    """A page. marks: 'list' for tasks, 'sign' for a decision with a signature line."""
    p = Rectangle(width=width, height=height, stroke_color=INK, stroke_width=2.5)
    g = VGroup(p)
    for i in range(4 if marks == 'list' else 2):
        y = height * (.32 - .2 * i)
        g.add(Square(0.13, stroke_color=MUTED, stroke_width=2).move_to([-width * .34, y, 0]), Line([-width * .2, y, 0], [width * .36, y, 0], stroke_color=MUTED, stroke_width=4))
    if marks == 'sign':
        man = person(0.55).move_to([-width * .24, -height * .24, 0])
        g.add(man, Line([0, -height * .33, 0], [width * .38, -height * .33, 0], stroke_color=INK, stroke_width=3))
    return g


def person(size=0.8):
    return status('needs a person')[1][0].copy().scale_to_fit_height(size)


# ------------------------------------------------ shots

class S07(Shot):
    """One window, three states; then the normal state in detail."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-1  Illustration. Teaching example, simulated data'))

        # 1  three outlines
        names = ['Normal', 'Empty', 'Error']
        trio = VGroup(*(VGroup(label(n, H2, weight=BOLD), mini(n.lower())) for n in names))
        for i, g in enumerate(trio):
            g[1].move_to([(i - 1) * 4.45, 0.1, 0])
            level(g[0].set_x(g[1].get_x()), 1.95)
        self.play(unfold(trio), run_time=1.5)

        # 2  the normal state
        self.at(2)
        win = window(10.3, 5.05)
        win.align_to([X0, 0, 0], LEFT).align_to([0, 2.72, 0], UP)
        tools = buttons(win, 1.76)
        rows = [['Problem', 'Date', 'Lines', 'Detail'],
                ['missing date', '2026-01-19', VectorizedPoint(), VectorizedPoint()],
                ['repeated date', '2026-01-12', '13 14', VectorizedPoint()],
                ['out of range', '2026-01-27', '28', '99.9 C'],
                ['different unit', '2026-02-03', '35', '77.0 F']]
        grid = table(rows, [3.1, 2.7, 1.8, 2.1], size=30, row_height=0.58)
        grid.shift([win[0].get_x() - grid[0][0].get_x(), 1.36 - grid[0][0].get_top()[1], 0])
        head = title('Normal')
        self.play(FadeOut(trio[1], trio[2], trio[0][1][1:]), ReplacementTransform(trio[0][0], head[0]),
                  ReplacementTransform(trio[0][1][0], win[0]), run_time=0.8)
        self.play(FadeIn(win[1:], tools, grid[0], grid[1][0]), run_time=0.6)

        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.6)
        for r in range(1, 5):
            self.play(FadeIn(VGroup(*(c for c in grid[1][r] if isinstance(c, Text))), shift=RIGHT * 0.15), run_time=0.4)
        found = left_at(label('4 problems found', 30, weight=BOLD), grid[0][0].get_left()[0] + 0.2, -1.95)
        ac = tag('AC1', H2)
        ac.move_to([5.65, grid[0][0].get_y(), 0])
        join = Line([win[0].get_right()[0] + 0.1, ac.get_y(), 0], [ac.get_left()[0] - 0.1, ac.get_y(), 0], stroke_color=INK, stroke_width=2.5)
        self.play(FadeIn(found), Create(join), FadeIn(ac), run_time=0.5)


class S08(Shot):
    """The empty state says what to do; the error state says why."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-2  Illustration. Teaching example'))

        def state(name, lines, x):
            win = window(6.2, 3.9)
            win.align_to([x, 0, 0], LEFT).align_to([0, 2.4, 0], UP)
            msg = VGroup(*(label(s, 30) for s in lines))
            for i, m in enumerate(msg):
                level(m.set_x(win[0].get_x()), -0.2 + 0.56 * ((len(lines) - 1) / 2 - i))
            return VGroup(label(name, H2, weight=BOLD).align_to(win, LEFT).set_y(2.95), win, buttons(win, 1.42), msg)

        # 1  nothing is open yet
        empty = state('Empty', ['Open a CSV file with', 'the columns date,', 'temperature and unit.'], X0)
        level(empty[0], 2.95)
        note = left_at(label('CSV = a table saved as plain text', SMALL, MUTED), X0, -2.05)
        self.play(FadeIn(empty[:3]), run_time=0.7)
        self.play(FadeIn(empty[3]), run_time=0.5)
        frame = target(empty[3], buff=0.16).set_z_index(5)       # stays above the windows that come later
        self.play(lock(frame))
        self.play(FadeIn(note), run_time=0.5)

        # 2  the file cannot be checked
        self.at(2)
        error = state('Error', ['Cannot check this file.', 'The file is empty.'], 0.25)
        level(error[0], 2.95)
        dim = [m.animate.fade(0.65) for m in (empty, note)]
        self.play(*dim, FadeIn(error), run_time=0.7)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.6)
        self.play(Transform(frame, target(error[3][1], buff=0.12).set_z_index(5)), run_time=0.7)

        # 3  the criterion
        self.at(3)
        win = error[1][0]
        ac = tag('AC8', H2).move_to([win.get_x(), -2.2, 0])
        join = Line(win.get_bottom() + DOWN * 0.05, ac.get_top() + UP * 0.05, stroke_color=INK, stroke_width=2.5)
        self.play(Create(join), FadeIn(ac, shift=DOWN * 0.15), run_time=0.6)


class S13(Shot):
    """The checks are in one file, the window in another."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-3  Teaching example'))

        def module(name, text, x):
            p = panel(5.3, 4.7, INK).move_to([x, 0.6, 0])
            n = level(label(name, H2, font=MONO, weight=BOLD).set_x(x), 2.4)
            t = level(label(text, 28).set_x(x), 1.65)
            rule = Line([x - 2.65, 1.2, 0], [x + 2.65, 1.2, 0], stroke_color=LINE, stroke_width=2)
            return VGroup(p, n, t, rule)

        # 1  the core
        core = module('log_core.py', 'Core: the checks', X0 + 2.65)
        checks = VGroup()
        for i, s in enumerate(['dates', 'range', 'units']):
            y = 0.6 - 0.85 * i
            checks.add(VGroup(panel(3.4, 0.66).move_to([core[0].get_x(), y, 0]), level(label(s, BODY).set_x(core[0].get_x()), y)))
        self.play(FadeIn(core, shift=DOWN * 0.3), run_time=0.7)
        self.play(unfold(checks), run_time=1.2)

        # 2  the window
        self.at(2)
        app = module('app.py', 'Window: buttons and list', X1 - 2.65)
        view = mini('normal', 3.4, 2.36).move_to([app[0].get_x(), -0.25, 0])
        self.play(FadeIn(app, shift=DOWN * 0.3), run_time=0.7)
        self.play(FadeIn(view, shift=DOWN * 0.3), run_time=0.5)

        # 3  ask and answer
        self.at(3)
        x0, x1 = core[0].get_right()[0], app[0].get_left()[0]
        pen = dict(buff=0.12, color=INK, stroke_width=6, tip_length=0.28)
        ask, answer = Arrow([x1, 1.0, 0], [x0, 1.0, 0], **pen), Arrow([x0, -0.6, 0], [x1, -0.6, 0], **pen)
        words = [level(label(s, BODY, weight=BOLD).set_x((x0 + x1) / 2), y) for s, y in (('ask', 1.45), ('answer', -0.15))]
        self.play(GrowArrow(ask), FadeIn(words[0]), run_time=0.7)
        a, b, _ = self.lines[2]
        self.at(3, after=(b - a) * 0.5)
        self.play(GrowArrow(answer), FadeIn(words[1]), run_time=0.7)


class S15(Shot):
    """Seven tasks in order, each with the feature it serves."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-4  Teaching example'))
        self.add(title('Task list in design.md'))
        tasks = [('T1', 'Read the file, messages for bad files', 'F1'), ('T2', 'Missing and repeated dates', 'F2'), ('T3', 'Temperature range', 'F3'),
                 ('T4', 'Mixed units', 'F4'), ('T5', 'Report', 'F5'), ('T6', 'Window and command line', 'F1, F5'), ('T7', 'Zip and start check', 'F1')]
        rows, marks = VGroup(), VGroup()
        for i, (t, text, f) in enumerate(tasks):
            y = 2.25 - 0.71 * i
            rows.add(VGroup(left_at(label(t, BODY, font=MONO, weight=BOLD), X0 + 0.25, y), left_at(label(text, BODY), X0 + 1.35, y)))
            if i < 6:
                rows[i].add(Line([X0, y - 0.355, 0], [X1, y - 0.355, 0], stroke_color=LINE, stroke_width=1))
            marks.add(left_at(label(f, BODY, font=MONO, weight=BOLD), 4.6, y))

        # 1  the tasks in order
        self.at(1)
        self.play(LaggedStart(*(FadeIn(r, shift=RIGHT * 0.2) for r in rows), lag_ratio=0.3), run_time=1.2)

        # 2  the feature numbers
        self.at(2)
        self.play(FadeIn(marks, shift=LEFT * 0.2), run_time=0.7)

        # 3  T2 serves F2
        self.at(3)
        others = [m for i in range(7) if i != 1 for m in (rows[i], marks[i])]
        y = marks[1].get_y()
        frame = target(Rectangle(width=X1 - X0 - 0.1, height=0.6).move_to([0, rows[1][0].get_y(), 0]), buff=0)
        self.play(lock(frame), *(m.animate.fade(0.3) for m in others), run_time=0.7)
        a, b, _ = self.lines[2]
        self.at(3, after=(b - a) * 0.7)
        link = Arrow([rows[1][1].get_right()[0] + 0.2, y, 0], [marks[1].get_left()[0] - 0.2, y, 0], buff=0, color=INK, stroke_width=4, tip_length=0.22)
        self.play(GrowArrow(link), run_time=0.6)


class S18(Shot):
    """A real program with the same split."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-5  Redrawn folder view'))

        # 1  the way to the folder
        repo = left_at(label('github.com/lofophil/software', H2, font=MONO, weight=BOLD), X0, 3.0)
        rule = Line([X0, 2.5, 0], [X1, 2.5, 0], stroke_color=LINE, stroke_width=2)
        icon = folder(0.55).align_to([X0, 0, 0], LEFT).set_y(1.75)
        src = left_at(label('omnideck/src/', H2, font=MONO), X0 + 1.05, 1.75)
        self.play(FadeIn(repo, rule), run_time=0.7)
        self.play(FadeIn(icon, src, shift=DOWN * 0.3), run_time=0.7)

        # 2  the two folders
        def entry(name, text, y):
            elbow = VMobject(stroke_color=LINE, stroke_width=3).set_points_as_corners([[X0 + 0.35, 1.4, 0], [X0 + 0.35, y, 0], [X0 + 1.0, y, 0]])
            f = folder(0.55).align_to([X0 + 1.15, 0, 0], LEFT).set_y(y)
            return VGroup(elbow, f, left_at(label(name, H2, font=MONO), X0 + 2.2, y), left_at(label(text, H2, weight=BOLD), 1.6, y))

        self.at(2)
        core, app = entry('OmniDeck.Core', 'logic', 0.6), entry('OmniDeck.App', 'windows', -0.55)

        def box(e):
            return target(Rectangle(width=9.8, height=0.85).align_to([X0 + 1.0, 0, 0], LEFT).set_y(e[1].get_y()), buff=0)

        self.play(FadeIn(core), run_time=0.6)
        frame = box(core)
        self.play(lock(frame))
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.52)
        self.play(FadeIn(app), run_time=0.6)
        self.play(Transform(frame, box(app)), run_time=0.6)

        # 3  the language
        self.at(3)
        lang = label('C# and .NET', H2, weight=BOLD)
        chip = VGroup(panel(lang.width + 0.7, 0.85, INK), level(lang, 0))
        chip.shift([X0 - chip.get_left()[0], -1.8, 0])
        self.play(FadeOut(frame), FadeIn(chip, shift=UP * 0.15), run_time=0.7)


class S22(Shot):
    """Gate 1: a person looks at the drawings, reads the text and decides."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-6  Gate 1'))
        cy = 0.85

        def box(text, x, y, width, font=FONT, size=BODY):
            t = Text(text, font=font, font_size=size, color=INK, line_spacing=0.8)
            return VGroup(panel(width, t.height + 0.6), t).move_to([x, y, 0])

        # 1  the gate
        gx = 0.2
        gate = panel(4.0, 4.3, PERSON).move_to([gx, cy, 0])
        gate.set_stroke(width=5)
        man = person(0.75).move_to([gx, 2.45, 0])
        name = level(label('Gate 1 (H1)', H2, weight=BOLD).set_x(gx), 1.65)
        who = level(label('A person decides', 30, PERSON).set_x(gx), 1.05)
        self.play(FadeIn(gate, man, name), run_time=0.7)
        self.play(FadeIn(who), run_time=0.5)

        # 2  what comes in, what is looked at
        self.at(2)
        lx = X0 + 1.7
        plan = box('plan.md,\nplan.json', lx, 2.42, 3.2, MONO, 30)
        draft = box('AI drafts\nthe design', lx, cy - 0.75, 3.2)
        down = arrow(plan, draft, DOWN)
        into = Arrow([draft.get_right()[0], draft.get_y(), 0], [gate.get_left()[0], draft.get_y(), 0], buff=0.08, color=INK, stroke_width=4, tip_length=0.2)
        self.play(FadeIn(plan), run_time=0.4)
        self.play(GrowArrow(down), FadeIn(draft), run_time=0.5)
        self.play(GrowArrow(into), run_time=0.4)
        a, b, _ = self.lines[1]
        for text, y, part in (('1  Drawings', 0.2, 0.42), ('2  Text', -0.65, 0.76)):
            step = VGroup(panel(3.5, 0.68, INK).move_to([gx, y, 0]), left_at(label(text, BODY, weight=BOLD), gx - 1.45, y))
            self.at(2, after=(b - a) * part)
            self.play(FadeIn(step, shift=DOWN * 0.2), run_time=0.5)

        # 3  two ways out
        self.at(3)
        code_box = box('Tests\nand code', X1 - 1.1, cy, 2.2, size=28)
        go = Arrow([gate.get_right()[0], cy, 0], [code_box.get_left()[0], cy, 0], buff=0.08, color=INK, stroke_width=5, tip_length=0.22)
        yes = level(label('Approve', 28, weight=BOLD).set_x(go.get_x()), cy + 0.4)
        self.play(GrowArrow(go), FadeIn(yes), FadeIn(code_box), run_time=0.6)
        self.at(3, after=0.8)
        low = -2.05
        back = VMobject(stroke_color=INK, stroke_width=5).set_points_as_corners([[gx, gate.get_bottom()[1] - 0.05, 0], [gx, low, 0], [lx, low, 0]])
        up = Arrow([lx, low, 0], [lx, draft.get_bottom()[1], 0], buff=0, color=INK, stroke_width=5, tip_length=0.22).shift(DOWN * 0.04)
        no = level(label('Return with comments', SMALL, weight=BOLD), low + 0.33)
        no.align_to([lx + 0.3, 0, 0], LEFT)
        self.play(Create(back), FadeIn(no), run_time=0.5)
        self.play(GrowArrow(up), run_time=0.3)


class S24(Shot):
    """Two decisions, each with a reason, and the two open decisions."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-7  Teaching example'))
        self.add(left_at(label('decisions.md', H2, font=MONO, weight=BOLD), X0, TOP_EDGE - 0.62))

        def record(head, reason, top):
            p = panel(X1 - X0, 1.62, INK).align_to([0, top, 0], UP)
            return VGroup(p, left_at(label(head, 34, weight=BOLD), X0 + 0.35, top - 0.4), left_at(label(reason, 30), X0 + 0.35, top - 1.15))

        # 1  returned
        first = record('Design 1: Returned', 'Reason: no empty or error state. AC8 has no drawing.', 2.62)
        self.play(FadeIn(first[:2]), run_time=0.7)
        a, b, _ = self.lines[0]
        self.at(1, after=(b - a) * 0.45)
        self.play(FadeIn(first[2]), run_time=0.4)
        frame = target(first[2], buff=0.1).set_z_index(5)
        self.play(lock(frame))

        # 2  approved
        self.at(2)
        second = record('Design 2: Approved', 'Reason: three states drawn, a feature number on every task.', 0.84)
        self.play(FadeIn(second[:2]), run_time=0.7)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.27)
        self.play(FadeIn(second[2]), Transform(frame, target(second[2], buff=0.1).set_z_index(5)), run_time=0.7)

        # 3  the open decisions
        self.at(3)
        self.play(FadeOut(frame), run_time=0.4)
        a, b, _ = self.lines[2]
        for number, text, y, part in (('D1', 'Limits: \u221210 to 45 \u00b0C', -1.3, 0.35), ('D2', 'Main unit: the unit most lines use', -2.07, 0.7)):
            t = tag(number, BODY)
            t.shift([X0 - t.get_left()[0], y - t.get_y(), 0])
            row = VGroup(t, left_at(label(text, BODY), X0 + 1.2, y))
            self.at(3, after=(b - a) * part)
            self.play(FadeIn(row, shift=RIGHT * 0.2), run_time=0.5)


class S26(Shot):
    """Four things to check at Gate 1."""

    def play_shot(self):
        self.add(blueprint('Fig. 3-8'))
        head = title('Gate 1 checklist', size=H1)
        texts = ['Normal, empty and error states', 'Checks apart from the window', 'A feature number on every task', 'Every open decision answered']
        ys = [2.0 - 0.95 * i for i in range(4)]
        boxes = VGroup(*(Square(0.52, stroke_color=INK, stroke_width=4).move_to([X0 + 0.3, y, 0]) for y in ys))

        # 1  four empty boxes
        self.play(FadeIn(head), run_time=0.5)
        self.play(unfold(boxes), run_time=1.0)

        # 2  one line after another
        a, b, _ = self.lines[1]
        for s, y, part in zip(texts, ys, (0, 0.17, 0.35, 0.64)):
            self.at(2, after=(b - a) * part)
            self.play(FadeIn(left_at(label(s, H2), X0 + 1.0, y), shift=DOWN * 0.2), run_time=0.5)
        self.at(2, after=(b - a) * 0.8)
        y = -2.0
        back = VGroup(Arc(radius=0.27, start_angle=-PI / 2, angle=PI, stroke_color=INK, stroke_width=5),
                      Line([0, -0.27, 0], [-0.45, -0.27, 0], stroke_color=INK, stroke_width=5),
                      Arrow([0.02, 0.27, 0], [-0.6, 0.27, 0], buff=0, color=INK, stroke_width=5, tip_length=0.22, max_tip_length_to_length_ratio=0.6))
        back.move_to([X0 + 0.45, y, 0])
        rule = Line([X0, -1.45, 0], [X1, -1.45, 0], stroke_color=LINE, stroke_width=2)
        self.play(FadeIn(rule, back, left_at(label('One missing? Return + reason', H2, weight=BOLD), X0 + 1.2, y)), run_time=0.5)


class S28(Shot):
    """Drawing plate of the episode."""

    def play_shot(self):
        self.add(blueprint('Teaching example'))
        self.add(title('Sheet 03  Station Log Checker'))
        body = Rectangle(width=X1 - X0, height=5.0, stroke_color=INK, stroke_width=2, fill_color=PANEL, fill_opacity=1).align_to([0, 2.6, 0], UP)
        floor = -0.5
        cuts = [X0, X0 + 5.5, X0 + 9.2, X1]
        rules = VGroup(Line([X0, floor, 0], [X1, floor, 0], stroke_color=INK, stroke_width=2),
                       *(Line([x, 2.6, 0], [x, floor, 0], stroke_color=INK, stroke_width=2) for x in cuts[1:3]))
        self.play(FadeIn(body, rules), run_time=0.5)

        # 1  three files
        pictures = [VGroup(*(mini(k, 1.55, 1.3) for k in ('normal', 'empty', 'error'))).arrange(RIGHT, buff=0.18), sheet_icon('list'), sheet_icon('sign')]
        a, b, _ = self.lines[0]
        for i, (pic, name, part) in enumerate(zip(pictures, ['mockups/*.svg', 'design.md', 'decisions.md'], (0.2, 0.42, 0.68))):
            x = (cuts[i] + cuts[i + 1]) / 2
            cell = VGroup(pic.move_to([x, 1.4, 0]), level(label(name, 30, font=MONO, weight=BOLD).set_x(x), -0.02))
            self.at(1, after=(b - a) * part)
            self.play(FadeIn(cell, shift=DOWN * 0.3), run_time=0.5)
        top, low = floor, body.get_bottom()[1]
        mid = (top + low) / 2
        head = left_at(label('Template on GitHub:', BODY, weight=BOLD), X0 + 0.25, (top + mid) / 2)
        path = VGroup(head, left_at(label('workflow/templates/02_design.md', 30, font=MONO), head.get_right()[0] + 0.3, (top + mid) / 2))
        self.play(FadeIn(path), run_time=0.4)

        # 2  the title block
        self.at(2)
        x0 = -0.05
        block = VGroup(Line([X0, mid, 0], [X1, mid, 0], stroke_color=INK, stroke_width=2), Line([x0, mid, 0], [x0, low, 0], stroke_color=INK, stroke_width=2))
        gate = left_at(label('Gate 1: approved', BODY, weight=BOLD), X0 + 0.25, (mid + low) / 2)
        self.play(FadeIn(block, gate), run_time=0.6)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.5)
        y = (mid + low) / 2
        soft = left_at(label('Software:', BODY, weight=BOLD), x0 + 0.3, y)
        chip = status('not verified', 30)
        chip.shift([soft.get_right()[0] + 0.25 - chip.get_left()[0], y - chip[0].get_y(), 0])
        self.play(FadeIn(soft, chip), run_time=0.6)
