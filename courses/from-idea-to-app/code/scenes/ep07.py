from stage import *
from theme import *

LEFT_X = LEFT_EDGE + 0.35


def cue(shot, n, words):
    """Seconds from the start of sentence n until these words are spoken, estimated from their place in it."""
    a, b, text = shot.lines[n - 1]
    return (b - a) * text.index(words) / len(text)


def left_at(mob, x, y=None):
    mob.align_to([x, 0, 0], LEFT)
    return mob if y is None else mob.set_y(y)


def named(name, value, size=BODY):
    """A small grey name with its value below."""
    return VGroup(label(name, SMALL, MUTED), label(value, size)).arrange(DOWN, buff=0.16, aligned_edge=LEFT)


def box(text, size=SMALL, width=None, height=0.78):
    t = label(text, size)
    return VGroup(panel(width or t.width + 0.5, height), level(t, 0))


def route(*points):
    """Line with corners that ends in an arrow head."""
    pts = [np.array([x, y, 0.0]) for x, y in points]
    end = Arrow(pts[-2], pts[-1], buff=0, color=INK, stroke_width=4, tip_length=0.2, max_tip_length_to_length_ratio=0.6, max_stroke_width_to_length_ratio=30)
    if len(pts) == 2:
        return VGroup(end)
    return VGroup(VMobject(stroke_color=INK, stroke_width=4).set_points_as_corners(pts[:-1]), end)


class S04(Shot):
    """AT3-02: expected against actual."""

    def play_shot(self):
        self.add(blueprint('Fig. 1  Teaching example, simulated data'), title('Repeated date, lines apart', 'AT3-02'))
        data = code(['date,temperature,unit', '2026-01-01,24.0,C', '2026-01-02,25.5,C', '2026-01-03,23.8,C', '2026-01-04,24.4,C', '2026-01-02,25.5,C'], head='repeat_apart.csv')
        left_at(data, LEFT_X).set_y(0.25)
        self.play(FadeIn(data), run_time=0.5)

        self.at(1, cue(self, 1, 'January'))
        self.play(*(lock(target(data.line(n))) for n in (3, 6)))

        x = data.get_right()[0] + 0.55
        expect = left_at(named('Expected', '2026-01-02, lines 3 and 6'), x).align_to(data, UP)
        actual = left_at(named('Actual (build 2)', 'nothing listed'), x).next_to(expect, DOWN, buff=0.5, aligned_edge=LEFT)
        self.at(2)
        self.play(FadeIn(expect), run_time=0.5)
        self.at(3)
        self.play(FadeIn(actual), run_time=0.5)

        self.at(4)
        chip = left_at(status('fail', BODY), x).next_to(actual, DOWN, buff=0.6, aligned_edge=LEFT)
        proof = named('Evidence', 'saved program output', 25).next_to(chip, RIGHT, buff=0.3)
        self.play(FadeIn(chip), run_time=0.4)
        self.at(4, cue(self, 4, 'the saved'))
        self.play(FadeIn(proof), run_time=0.5)


class S07(Shot):
    """groupby only groups neighbours, so the two equal dates stay apart."""

    def play_shot(self):
        self.add(blueprint('Fig. 2  Teaching example, simulated data'), title('Build 2: neighbours only'))
        source = code(['for day, group in groupby(rows, key=lambda row: row[1]):'], size=28, numbered=False).move_to([0, 1.98, 0])
        self.play(FadeIn(source), run_time=0.5)

        groups = VGroup()
        for i, day in enumerate(['01-01', '01-02', '01-03', '01-04', '01-02']):
            x = -5.2 + 2.6 * i
            frame = panel(2.25, 2.0).move_to([x, 0, 0])
            tile = Rectangle(width=1.75, height=1.0, stroke_color=INK, stroke_width=2, fill_color=GRID, fill_opacity=1).move_to([x, -0.32, 0])
            groups.add(VGroup(frame, label(f'Group {i + 1}', SMALL, MUTED).move_to([x, 0.62, 0]), tile,
                              label(f'Line {i + 2}', NOTE, MUTED).move_to([x, -0.07, 0]), label(day, BODY, weight=BOLD).move_to([x, -0.52, 0])))
        self.at(2)
        self.play(unfold(groups, self.left(2)))

        self.at(3)
        same, others = (groups[1], groups[4]), (groups[0], groups[2], groups[3])
        one = VGroup(*(label('1 line', BODY, weight=BOLD).move_to([g.get_x(), -1.36, 0]) for g in same))
        note = label('Early error, left in on purpose', SMALL, MUTED).move_to([0, -2.08, 0])
        self.play(*(g[0].animate.set_stroke(INK, 5) for g in same), *(g[2].animate.set_fill(LINE) for g in same), *(g[3].animate.set_color(INK) for g in same),
                  *(g.animate.set_opacity(0.4) for g in others), FadeIn(one), FadeIn(note), run_time=0.6)


class S13(Shot):
    """The four results."""

    def play_shot(self):
        self.add(blueprint('Fig. 3  In the files: pass, fail, unverified, manual'), title('Four results'))
        rows = [('pass', 'It ran, it matched, evidence kept'), ('fail', 'It ran, the result was wrong'),
                ('not verified', 'Nobody ran it, or no evidence'), ('needs a person', 'Planned for a human')]
        for i, (kind, words) in enumerate(rows):
            y = 1.9 - 1.2 * i
            chip = left_at(status(kind, 31), LEFT_X, y)
            text = level(left_at(label(words, 36), -1.5), chip[1][0].get_y())
            self.at(i + 1)
            self.play(FadeIn(VGroup(chip, text), shift=DOWN * 0.3), run_time=0.6)


class S15(Shot):
    """The four counts add up to the number of cases."""

    def play_shot(self):
        self.add(blueprint('Fig. 4  Teaching example, simulated data'), title('Build 2'))
        y, size = 0.95, 86
        items = [('19', 'pass', -5.67, 'Nineteen'), ('1', 'fail', -3.85, 'one'), ('3', 'not verified', -1.48, 'three'), ('2', 'needs a person', 1.8, 'two')]
        for i, (n, kind, x, words) in enumerate(items):
            part = VGroup(level(label(n, size, STATUS[kind], weight=BOLD).set_x(x), y), status(kind, 22).move_to([x, -0.45, 0]))
            if i:
                part.add(label('+', 60, MUTED).move_to([(-4.5, -2.65, 0.16)[i - 1], y, 0]))
            self.at(1, cue(self, 1, words))
            self.play(FadeIn(part), run_time=0.4)

        self.at(2)
        total = level(label('25', size, weight=BOLD).set_x(5.55), y)
        self.play(FadeIn(label('=', 60, MUTED).move_to([3.75, y, 0])), FadeIn(total), run_time=0.4)
        self.at(2, cue(self, 2, 'the same'))
        self.play(FadeIn(label('Cases written: 25', H1, weight=BOLD).move_to([0, -1.75, 0])), lock(target(total, buff=0.2, arm=0.3)))


class S22(Shot):
    """Where a failed result goes back to."""

    def play_shot(self):
        self.add(blueprint('Fig. 5  Return path'), title('Where a fail goes back to'))
        mid = 0.55
        found = VGroup(box('Test results', width=2.3).move_to([-5.3, mid + 0.6, 0]), box('Review', width=2.3).move_to([-5.3, mid - 0.6, 0]))
        dev = panel(3.5, 2.6).move_to([-1.35, mid, 0])
        name = level(label('Development', 28, weight=BOLD).set_x(-1.35), mid + 0.98)
        test, fix = (box(t, width=2.9, height=0.62).move_to([-1.35, mid + dy, 0]) for t, dy in (('Failing unit test', 0.36), ('Fix', -0.86)))
        build, again = box('Build', width=1.6).move_to([2.2, mid, 0]), box('Test + review', width=2.5).move_to([5.1, mid, 0])
        x0, x1 = found.get_right()[0], dev.get_left()[0]
        joint = (x0 + x1) / 2
        merge = VGroup(*(VMobject(stroke_color=INK, stroke_width=4).set_points_as_corners([[x0, b.get_y(), 0], [joint, b.get_y(), 0], [joint, mid, 0]]) for b in found), route((joint, mid), (x1, mid)))

        self.play(unfold(found, 0.9))
        self.at(1, cue(self, 1, 'go back'))
        self.play(FadeIn(merge), FadeIn(VGroup(dev, name), shift=DOWN * 0.3), run_time=0.7)

        self.at(2, cue(self, 2, 'a unit test'))
        self.play(FadeIn(test, shift=DOWN * 0.3), run_time=0.5)
        self.at(2, cue(self, 2, 'then'))
        self.play(FadeIn(VGroup(route((-1.35, test.get_bottom()[1]), (-1.35, fix.get_top()[1])), fix), shift=DOWN * 0.3), run_time=0.5)

        self.at(3)
        self.play(FadeIn(VGroup(route((dev.get_right()[0], mid), (build.get_left()[0], mid)), build), shift=DOWN * 0.3), run_time=0.4)
        self.at(3, cue(self, 3, 'test'))
        self.play(FadeIn(VGroup(route((build.get_right()[0], mid), (again.get_left()[0], mid)), again), shift=DOWN * 0.3), run_time=0.4)
        back = route((again.get_x(), again.get_top()[1]), (again.get_x(), 2.35), (-1.35, 2.35), (-1.35, dev.get_top()[1]))
        self.at(3, cue(self, 3, 'again'))
        self.play(FadeIn(back), FadeIn(label('at most 2 rounds', SMALL).move_to([2.0, 2.0, 0])), run_time=0.5)

        self.at(4)
        y = -1.8
        root = box('Root cause?', width=2.3).move_to([-5.3, y, 0])
        down = route((again.get_x(), again.get_bottom()[1]), (again.get_x(), -1.1), (-5.3, -1.1), (-5.3, root.get_top()[1]))
        causes = VGroup(*(box(t, width=2.0) for t in ('Code', 'Design', 'Plan', 'Test'))).arrange(RIGHT, buff=0.3).move_to([1.35, y, 0])
        self.play(FadeIn(VGroup(down, root), shift=DOWN * 0.15), run_time=0.6)
        for i, words in enumerate(('the code', 'the design', 'the plan', 'or the test')):
            self.at(4, cue(self, 4, words))
            piece = VGroup(causes[i])
            if not i:
                piece.add(route((root.get_right()[0], y), (causes.get_left()[0], y)))
            self.play(FadeIn(piece, shift=DOWN * 0.15), run_time=0.4)


class S23(Shot):
    """Build 2 and build 3 side by side."""

    @staticmethod
    def counts(values, total):
        g = VGroup()
        for i, (n, c) in enumerate(zip(values, (PASS, FAIL, UNVERIFIED, PERSON))):
            if i:
                g.add(label('+', 28, MUTED))
            g.add(label(n, 32, c, weight=BOLD))
        g.add(label('=', 28, MUTED), label(total, 32, weight=BOLD)).arrange(RIGHT, buff=0.12)
        for t in g:
            if t.text.isalnum():
                level(t, 0)
        return g

    def play_shot(self):
        self.add(blueprint('Fig. 6  Teaching example, simulated data. Separate review: not done yet'), title('Same cases, run again'))
        grid = table([['Case', 'Build 2', 'Build 3'],
                      [label('AT3-02', 30, font=MONO, weight=BOLD), status('fail', 28), status('pass', 28)],
                      [label('Planted problems found', 26), label('11 of 12', BODY), label('12 of 12', BODY, weight=BOLD)],
                      [label('Results', 28), self.counts(('19', '1', '3', '2'), '25'), self.counts(('20', '0', '3', '2'), '25')]],
                     [4.7, 4.1, 4.1], size=28, row_height=0.95).move_to([0, 0.5, 0])
        rules, cells = grid
        self.add(rules, cells[0][1:])
        self.at(1, cue(self, 1, 'AT3-02'))
        self.play(FadeIn(cells[1]), run_time=0.5)
        self.at(1, cue(self, 1, 'passes'))
        self.play(lock(target(cells[1][2])))
        self.at(1, cue(self, 1, 'the station'))
        self.play(FadeIn(cells[2]), run_time=0.5)

        self.at(2)
        key = VGroup(*(status(k, 24) for k in STATUS)).arrange(RIGHT, buff=0.4).move_to([0, -2.05, 0])
        self.play(FadeIn(cells[3]), FadeIn(key), run_time=0.6)


class S26(Shot):
    """14 pass, 0 fail, 20 not verified."""

    @staticmethod
    def cell(kind):
        c, r = STATUS[kind], 0.18
        pen = dict(stroke_color=c, stroke_width=3.5)
        mark = VMobject(**pen).set_points_as_corners([[-r * .6, 0, 0], [-r * .15, -r * .45, 0], [r * .65, r * .5, 0]]) if kind == 'pass' else Line([-r * .6, 0, 0], [r * .6, 0, 0], **pen)
        return VGroup(Square(0.35, stroke_color=c, stroke_width=2.5, fill_color=c, fill_opacity=0.12), mark)

    def play_shot(self):
        self.add(blueprint("Fig. 7  Redrawn example, from the project's records"), title('OmniDeck, first hands-on test'))
        rows = VGroup()
        for kind, n, y in (('pass', 14, 1.15), ('fail', 0, 0.05), ('not verified', 20, -1.05)):
            count = level(label(str(n), 54, STATUS[kind], weight=BOLD).align_to([-5.35, 0, 0], RIGHT), y)
            row = VGroup(count, left_at(status(kind, 24), -5.05, y))
            if n:
                row.add(left_at(VGroup(*(self.cell(kind) for _ in range(n))).arrange(RIGHT, buff=0.065), -1.85, y))
            rows.add(row)
        self.add(left_at(label('34 cases for the AI tester', BODY, MUTED), LEFT_X, 2.25))
        self.play(FadeIn(rows), run_time=0.5)

        self.at(2)
        self.play(FadeIn(left_at(label('Main reason: remote desktop disconnected', BODY), LEFT_X, -2.05)), run_time=0.5)

        self.at(2, self.lines[1][1] - self.lines[1][0])
        open_cases = rows[2][2]
        x0, x1, y = open_cases.get_left()[0] - 0.1, open_cases.get_right()[0] + 0.1, open_cases.get_y()
        bar = Line([x0, y - 0.45, 0], [x0, y + 0.45, 0], stroke_color=INK, stroke_width=5)
        self.add(bar)
        self.play(bar.animate(rate_func=linear).set_x(x1), LaggedStart(*(c[0].animate.set_fill(UNVERIFIED, 0.35) for c in open_cases), lag_ratio=0.3), run_time=1.0)
        self.play(FadeOut(bar), run_time=0.2)


class S28(Shot):
    """Three checks from the test template."""

    def play_shot(self):
        self.add(blueprint('Fig. 8  Checklist, reworded from the template'))
        repo = left_at(label('github.com/lofophil/software', SMALL, MUTED, MONO), LEFT_X, 3.15)
        path = left_at(label('workflow/templates/06_test.md', H2, font=MONO, weight=BOLD), LEFT_X, 2.6)
        quote = label('Never write "pass" for a case that nobody has run.', 30)
        frame = VGroup(panel(quote.width + 0.8, 0.95), quote)
        left_at(frame, LEFT_X, 1.55)
        self.add(repo, path)
        self.play(FadeIn(frame), run_time=0.5)

        for i, words in enumerate(('Four results = total', 'Open three pieces of evidence', 'Unverified cases first')):
            y = 0.45 - 0.85 * i
            tick = left_at(Square(0.46, stroke_color=INK, stroke_width=3), LEFT_X + 0.1, y)
            text = level(left_at(label(f'{i + 1}  {words}', 38), LEFT_X + 0.95), y)
            self.at(i + 2)
            self.play(FadeIn(VGroup(tick, text), shift=DOWN * 0.3), run_time=0.5)
        self.at(4, cue(self, 4, 'unverified'))
        self.play(FadeIn(left_at(label('Next file: 07_review.md', SMALL, MUTED, MONO), LEFT_X + 0.1, -2.15)), run_time=0.4)


class S30(Shot):
    """The file this episode hands over."""

    def play_shot(self):
        self.add(blueprint('Fig. 9  Teaching example. Separate review: not done'), title('Test results, build 3'))
        sheet = plate('test_results.json', ['Input: acceptance_tests.json, release/, source code', 'Who: AI tester with you; a new AI chat reviews',
                                            'Check: 20 + 0 + 3 + 2 = 25, evidence for every pass', 'If it fails: back to development, at most 2 rounds',
                                            'Not verified: AT1-03, AT6-02, AT8-05', 'Needs a person: AT6-03, AT9-02'], 'Ep 07', size=30)
        lines = sheet[1]
        for i, line in enumerate(lines):  # six lines: closer together than in plate(), with room for the frame around the last two
            level(line, sheet[0].get_top()[1] - 0.42 - 0.54 * i - (0.18 if i > 3 else 0))
        self.play(FadeIn(sheet), run_time=0.6)
        self.at(2, cue(self, 2, 'but'))
        self.play(lock(target(VGroup(lines[4], lines[5]), buff=0.12)))
