from stage import *
from theme import *

FIGURE = 'Teaching example, simulated data'
REAL = 'Real output. ' + FIGURE        # the runs are real, only the data are simulated
LEFT_X = LEFT_EDGE + 0.35
FULL = 12.9                     # width of a full-width panel


def left(mob, x=LEFT_X):
    return mob.align_to([x, 0, 0], LEFT)


class S08(Shot):
    """A sentence is not a record; the exit code is a number a command returns."""

    def play_shot(self):
        self.add(blueprint('Fig. 1  A sentence and an exit code'))

        # 1  the message on the left, the command and its number on the right
        paper = panel(5.0, 2.9)
        name, said, chip = label('AI message', SMALL, MUTED), label('All tests passed', H2), status('not verified', BODY)
        VGroup(name, said, chip).arrange(DOWN, buff=0.38).move_to(paper)
        message = left(VGroup(paper, name, said, chip)).set_y(1.75)
        self.play(FadeIn(message, shift=UP * 0.2), run_time=0.7)

        t = level(label('Command', BODY), 0)
        command = VGroup(panel(t.width + 0.6, 0.95), t).move_to([0.75, 2.65, 0])
        number = left(level(label('Exit code', H1, weight=BOLD), 2.65), 3.3)
        a, b, _ = self.lines[0]
        self.at(1, after=(b - a) * 0.3)
        self.play(FadeIn(command), run_time=0.5)
        self.at(1, after=(b - a) * 0.6)
        way = Arrow([command.get_right()[0], 2.65, 0], [3.2, 2.65, 0], buff=0.08, color=INK, stroke_width=4, tip_length=0.22)
        self.play(GrowArrow(way), FadeIn(number, shift=RIGHT * 0.2), run_time=0.7)

        # 2, 3  what the number means: words only, no status colours
        x = command.get_left()[0]
        self.at(2)
        self.play(FadeIn(level(left(label('0 = success', H1), x), 1.5), shift=UP * 0.2), run_time=0.6)
        self.at(3)
        self.play(FadeIn(level(left(label('not 0 = failure', H1), x), 0.62), shift=UP * 0.2), run_time=0.6)

        # 4  how to see it
        self.at(4)
        box = left(panel(FULL, 1.9)).set_y(-1.35)
        rows = VGroup()
        for shell, text, y in (('PowerShell', '$LASTEXITCODE', -0.93), ('bash', 'echo $?', -1.77)):
            rows.add(level(left(label(shell, BODY, MUTED), LEFT_X + 0.45), y), level(left(label(text, H2, font=MONO), LEFT_X + 3.4), y))
        self.play(FadeIn(box), FadeIn(rows), run_time=0.7)


class S11(Shot):
    """Three commands in order, their real output and their exit codes."""

    def play_shot(self):
        self.add(blueprint('Fig. 2  ' + REAL))
        top, high, split = 2.0, 1.45, 4.3          # split: left side of the exit code column
        frame = panel(FULL, 3 * high)
        frame.move_to([0, top - frame.height / 2, 0])
        x0, x1 = frame.get_left()[0], frame.get_right()[0]
        middle = (split + x1) / 2
        rules = VGroup(*(Line([x0, top - high * i, 0], [x1, top - high * i, 0], stroke_color=LINE, stroke_width=1.5) for i in (1, 2)),
                       Line([split, top, 0], [split, frame.get_bottom()[1], 0], stroke_color=LINE, stroke_width=1.5))
        heading = VGroup(panel(x1 - split, 0.62).move_to([middle, top + 0.31, 0]), level(label('Exit code', SMALL, MUTED), top + 0.31).set_x(middle))

        def row(i, command, output):
            y = top - high * (i + 0.5)

            def entry(name, text, at):
                return VGroup(level(left(label(name, 24, MUTED), x0 + 0.25), at), level(left(label(text, 28, font=MONO), x0 + 2.15), at))

            return entry('Command', command, y + 0.32), entry('Output', output, y - 0.32), level(label('0', 60, font=MONO, weight=BOLD), y).set_x(middle)

        rows = [row(0, 'python -m py_compile app.py log_core.py', '(nothing)'),
                row(1, 'python -m unittest -v', 'Ran 11 tests, OK'),
                row(2, 'python package.py', 'Packaged 4 files: log-checker-1.0.0.zip')]

        self.play(FadeIn(frame), FadeIn(rules), FadeIn(heading), FadeIn(rows[0][0]), run_time=0.7)

        # 2  no output: only the exit code answers
        self.at(2)
        self.play(FadeIn(rows[0][1]), run_time=0.5)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.42)
        first = target(rows[0][2], buff=0.16)
        self.play(FadeIn(rows[0][2]), lock(first), run_time=0.6)

        # 3, 4  the other two; from the second on, the output is shortened
        note = level(label('Key lines only', H2, weight=BOLD).align_to([split - 0.3, 0, 0], RIGHT), 2.6)
        for n, i in ((3, 1), (4, 2)):
            self.at(n)
            self.play(FadeIn(rows[i][0]), *([FadeOut(first)] if i == 1 else []), run_time=0.5)
            a, b, _ = self.lines[n - 1]
            self.at(n, after=(b - a) * 0.45)
            self.play(FadeIn(rows[i][1]), FadeIn(rows[i][2]), *([FadeIn(note)] if i == 1 else []), run_time=0.5)

        # 5  three zeros, then the date
        self.at(5)
        self.play(*(lock(target(r[2], buff=0.16)) for r in rows), run_time=0.7)
        a, b, _ = self.lines[4]
        self.at(5, after=(b - a) * 0.72)
        self.play(FadeIn(level(left(label('30 December 2026', H2, weight=BOLD)), 2.6), shift=DOWN * 0.15), run_time=0.6)


class S17(Shot):
    """The package starts from an empty folder. That proves the start and nothing more."""

    def play_shot(self):
        self.add(blueprint('Fig. 3  Illustration. ' + FIGURE))

        # 1  everything in the project, four files in the package
        def folder(name, width, x):
            return VGroup(left(panel(width, 5.3), x).set_y(0.5), level(left(label(name, H2, weight=BOLD), x + 0.35), 2.65))

        def listing(items, size):
            return VGroup(*(row[1] for row in files(items, size)))

        old = folder('Project folder', 5.6, LEFT_X)
        names = left(listing(['app.py', 'log_core.py', 'test_log_core.py', 'package.py', 'build.json', 'README.txt', 'station_log.csv'], 26), LEFT_X + 0.35).set_y(0.2)
        VGroup(old[1], names).set_color(MUTED)
        new = folder('Empty folder', 6.9, -0.45)
        packed = level(left(label('from log-checker-1.0.0.zip', SMALL, MUTED, MONO), -0.1), 1.95)
        inside = left(listing(['app.py', 'log_core.py', 'README.txt', 'station_log.csv'], H2), -0.1).set_y(-0.2)
        self.play(FadeIn(old), FadeIn(names), FadeIn(new), FadeIn(packed), run_time=0.6)
        self.play(unfold(inside, run_time=min(self.left(1), 2.2)))

        # 2  the window that the program saw
        self.at(2)
        body = panel(7.8, 2.5, INK)
        bar = Line(body.get_corner(UL) + DOWN * 0.9, body.get_corner(UR) + DOWN * 0.9, stroke_color=INK, stroke_width=2)
        name = level(label('Station Log Checker 1.0.0', H2), body.get_top()[1] - 0.45)
        view = VGroup(body, bar, name).scale(1.35).move_to([0, 0.6, 0])
        self.play(FadeOut(VGroup(old, names, new, packed, inside)), run_time=0.5)
        self.play(FadeIn(view, shift=DOWN * 0.3), run_time=0.8)

        # 3  the number
        self.at(3)
        small = left(view.copy().scale(1 / 1.35)).set_y(2.05)
        self.play(Transform(view, small), FadeIn(level(left(label('Exit code 0', H1, weight=BOLD), 2.1), 2.05), shift=DOWN * 0.3), run_time=0.7)

        # 4  what this proves, and what it does not
        self.at(4)
        paper = left(panel(FULL, 2.5)).set_y(-0.95)
        middle = Line([LEFT_X, -0.95, 0], [LEFT_X + FULL, -0.95, 0], stroke_color=LINE, stroke_width=1.5)
        starts = VGroup(left(tag('AT9-01', BODY), LEFT_X + 0.4).set_y(-0.33), level(left(label('It starts', H2), LEFT_X + 2.9), -0.33), left(status('pass', BODY), 2.3).set_y(-0.33))
        clicks = VGroup(level(left(label('The buttons work', H2), LEFT_X + 2.9), -1.57), left(status('not verified', BODY), 2.3).set_y(-1.57))
        self.play(FadeIn(paper), FadeIn(middle), FadeIn(starts, shift=DOWN * 0.3), run_time=0.6)
        a, b, _ = self.lines[3]
        self.at(4, after=(b - a) * 0.62)
        self.play(FadeIn(clicks, shift=DOWN * 0.3), run_time=0.6)


class S21(Shot):
    """A failed run goes back to development with every line of its output."""

    def play_shot(self):
        self.add(blueprint('Fig. 4  ' + REAL))

        # 1  key lines of the real failed run; the exit code is not part of the printed text
        box = left(code(['FAIL: test_77_f_is_in_range', 'Ran 11 tests', 'FAILED (failures=1)'], size=30, numbered=False)).set_y(1.0)
        number = level(left(label('Exit code 1', H1, weight=BOLD), LEFT_X + 0.35), -1.0)
        self.play(FadeIn(box), FadeIn(number), run_time=0.7)

        # 2  test name, count, exit code
        a, b, _ = self.lines[1]
        frame = target(box.part(1, 'test_77_f_is_in_range'))
        self.at(2)
        self.play(lock(frame), run_time=0.5)
        self.at(2, after=(b - a) * 0.36)
        self.play(Transform(frame, target(box.part(3, 'failures=1'))), run_time=0.5)
        self.at(2, after=(b - a) * 0.68)
        self.play(Transform(frame, target(number, buff=0.16)), run_time=0.5)

        # 3  not enough to send
        self.at(3)
        note = left(label('Key lines only', H2, weight=BOLD).next_to(box, UP, buff=0.3))
        self.play(FadeIn(note, shift=UP * 0.2), FadeOut(frame), run_time=0.5)

        # 4  complete output to development, then build again
        self.at(4)

        def step(text, y):
            return VGroup(panel(3.4, 1.0, INK), level(label(text, BODY), 0)).move_to([4.75, y, 0])

        def way(x, y0, y1):
            return Arrow([x, y0, 0], [x, y1, 0], buff=0.08, color=INK, stroke_width=5, tip_length=0.24)

        build, develop = step('Build', 2.4), step('Development', -1.4)
        down = way(4.05, build.get_bottom()[1], develop.get_top()[1])
        up = way(5.45, develop.get_top()[1], build.get_bottom()[1])
        sent = label('complete\noutput', BODY, weight=BOLD).next_to(down, LEFT, buff=0.2)
        self.play(FadeIn(build), FadeIn(develop), run_time=0.5)
        self.play(GrowArrow(down), FadeIn(sent), run_time=0.7)
        a, b, _ = self.lines[3]
        self.at(4, after=(b - a) * 0.75)
        self.play(GrowArrow(up), run_time=0.7)


class S26(Shot):
    """The task template in the public repository: input, who, output."""

    def play_shot(self):
        self.add(blueprint('Fig. 5  Redrawn from the public repository'))

        def put(text, x, y, size=34, color=INK, font=MONO, weight=NORMAL):
            return level(left(label(text, size, color, font, weight), x), y)

        # 1  where it is
        where = VGroup(left(panel(FULL, 1.95)).set_y(2.4), put('github.com/lofophil/software', LEFT_X + 0.4, 2.85, BODY, MUTED),
                       put('workflow/templates/05_build.md', LEFT_X + 0.4, 2.02, 42, weight=BOLD))
        scan(self, where, run_time=1.2)

        # 2 to 4  what goes in, who works, what comes out
        x, (y1, y2, y3) = LEFT_X + 3.0, (0.7, -0.6, -1.9)
        rules = [Line([LEFT_X, y, 0], [LEFT_X + FULL, y, 0], stroke_color=LINE, stroke_width=1.5) for y in (0.05, -1.25)]
        heads = [put(t, LEFT_X + 0.4, y, H2, MUTED, FONT) for t, y in (('Input', y1), ('Who', y2), ('Output', y3))]

        source = put('04_Code/log-checker/', x, y1)
        plus = put('+', source.get_right()[0] + 0.4, y1)
        self.at(2)
        self.play(FadeIn(heads[0]), FadeIn(source), FadeIn(plus), FadeIn(put('build.json', plus.get_right()[0] + 0.4, y1)), run_time=0.6)

        self.at(3)
        self.play(FadeIn(rules[0]), FadeIn(heads[1]), FadeIn(put('You and your computer', x, y2, H2, font=FONT)), run_time=0.6)

        self.at(4)
        self.play(FadeIn(rules[1]), FadeIn(heads[2]), run_time=0.4)
        a, b, _ = self.lines[3]
        for name, part in (('report.md', 0.18), ('result.json', 0.42), ('release/', 0.74)):
            made = put(name, x, y3)
            x = made.get_right()[0] + 0.75
            self.at(4, after=(b - a) * part)
            self.play(FadeIn(made), run_time=0.4)


class S28(Shot):
    """Drawing plate of the episode: the build report, which is also the checklist."""

    def play_shot(self):
        self.add(blueprint('Fig. 6  ' + FIGURE))
        lines = ['30 December 2026', '3 commands: exit codes 0, 0, 0', 'Complete output: saved', 'Empty folder: it starts, exit code 0']
        body, text, block = plate('report.md', lines, 'Episode 6', size=36)
        rows = VGroup()
        for i, t in enumerate(text):
            y = 1.65 - 0.85 * i
            level(t.shift(RIGHT * 0.75), y)
            box = Square(0.42, stroke_color=INK, stroke_width=3)
            tick = VMobject(stroke_color=INK, stroke_width=5).set_points_as_corners([[-0.13, 0, 0], [-0.03, -0.1, 0], [0.14, 0.12, 0]])
            rows.add(VGroup(VGroup(box, tick).move_to([body.get_left()[0] + 0.72, y, 0]), t))

        self.play(FadeIn(title('Build report')), FadeIn(body), FadeIn(block), run_time=0.8)
        a, b, _ = self.lines[1]
        self.at(2)
        self.play(FadeIn(rows[0], shift=DOWN * 0.3), run_time=0.5)
        self.at(2, after=(b - a) * 0.38)
        self.play(FadeIn(rows[1], shift=DOWN * 0.3), run_time=0.5)
        for n in (3, 4):
            self.at(n)
            self.play(FadeIn(rows[n - 1], shift=DOWN * 0.3), run_time=0.5)
