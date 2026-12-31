from stage import *
from theme import *

LEFT_X = LEFT_EDGE + 0.35


# ------------------------------------------------ parts of this episode

def rows_of(texts, size=BODY, color=INK, pitch=None, weight=NORMAL):
    """Lines of one text, left-aligned with equal distances between the baselines."""
    pitch = pitch or size / 100 + 0.2
    g = VGroup(*(level(label(s, size, color, weight=weight).align_to(ORIGIN, LEFT), -i * pitch) for i, s in enumerate(texts)))
    return g


def put(mob, x, y):
    """Left edge at x, middle at y."""
    return mob.move_to([0, y, 0]).align_to([x, 0, 0], LEFT)


def put_line(text, x, y):
    return level(text.align_to([x, 0, 0], LEFT), y)


def strike(mob, color=INK):
    return Line(mob.get_left() + LEFT * 0.12, mob.get_right() + RIGHT * 0.12, stroke_color=color, stroke_width=4)


def no_entry(radius=0.24):
    """Circle with a bar: the software will not do this. In the ink colour, because it is not a test result."""
    ring = Circle(radius=radius, stroke_color=INK, stroke_width=4)
    d = radius * 0.7
    return VGroup(ring, Line([-d, d, 0], [d, -d, 0], stroke_color=INK, stroke_width=4))


def check_box(side=0.36):
    return Square(side_length=side, stroke_color=INK, stroke_width=3)


def bent_arrow(*points, color=INK):
    """Line with corners and an arrow head at its end."""
    pts = [np.array([x, y, 0.0]) for x, y in points]
    way = pts[-1] - pts[-2]
    way = way / np.linalg.norm(way)
    line = VMobject(stroke_color=color, stroke_width=4).set_points_as_corners([*pts[:-1], pts[-1] - way * 0.12])
    tip = Triangle(fill_color=color, fill_opacity=1, stroke_width=0).scale(0.13).rotate(np.arctan2(way[1], way[0]) - PI / 2)
    return VGroup(line, tip.move_to(pts[-1] - way * 0.1))


class Board(Shot):
    def part(self, n, share):
        """Wait until this share of sentence n has been said."""
        a, b, _ = self._line(n)
        self.at(n, after=(b - a) * share)


# ------------------------------------------------ shots

class S07(Board):
    """A claim with nothing to check it against."""

    def play_shot(self):
        self.add(blueprint('Fig. 1  A claim with nothing to check it against'))

        def card(name, text, x):
            box = panel(5.6, 1.9).move_to([x, 1.75, 0])
            return VGroup(box, level(label(name, SMALL, MUTED).move_to([x, 2.3, 0]), 2.3), level(label(text, H2, weight=BOLD).move_to([x, 1.5, 0]), 1.5))

        request, answer = card('Request', 'Make a good tool.', -3.6), card('AI answer', 'Done.', 3.6)
        self.play(FadeIn(request, shift=UP * 0.2), run_time=0.6)
        self.part(1, 0.5)
        self.play(GrowArrow(arrow(request[0], answer[0])), run_time=0.4)
        self.play(FadeIn(answer), run_time=0.4)

        self.at(2)
        empty = DashedVMobject(Rectangle(width=6.6, height=1.9, stroke_color=LINE, stroke_width=3), num_dashes=60).move_to([0, -1.0, 0])
        name = label('Check against', SMALL, MUTED).move_to([0, -0.43, 0])
        mark = label('?', 56, weight=BOLD).move_to([0, -1.25, 0])
        way = bent_arrow((3.75, 0.72), (3.75, -1.0), (3.42, -1.0))
        self.play(FadeIn(way), FadeIn(empty), FadeIn(name), run_time=0.7)
        self.play(FadeIn(mark), run_time=0.5)

        self.at(3)
        self.play(FadeOut(mark), lock(target(empty, buff=0.12, arm=0.4)), run_time=0.5)
        self.play(FadeIn(level(label('Nothing written down', H2, weight=BOLD).move_to([0, -1.25, 0]), -1.25)), run_time=0.5)


class S14(Board):
    """The core problem: who is doing what, and what goes wrong."""

    def play_shot(self):
        self.add(blueprint('Fig. 2  Teaching example, simulated data'))
        x = -2.75

        before = put_line(label('Before', SMALL, MUTED), LEFT_X, 3.15)
        old = put_line(label('Make a good tool.', SMALL, MUTED), x, 3.15)
        head = put_line(label('Core problem', H2, weight=BOLD), LEFT_X, 2.4)
        self.add(before, old)
        self.play(Create(strike(old, MUTED)), run_time=0.4)

        who = VGroup(put_line(label('The person who checks', BODY), x, 1.7), put_line(label('the daily temperature log', BODY), x, 1.2))
        what = put_line(label('looks by hand for', BODY), x, 0.4)
        wrong = put_line(label('and can miss some.', BODY), x, -1.95)
        kinds = VGroup()
        for text, px, py, w in (('missing dates', x, -0.4, 3.5), ('repeated dates', x + 3.75, -0.4, 3.5),
                                ('impossible temperatures', x, -1.17, 5.7), ('mixed units', x + 5.95, -1.17, 2.9)):
            box = put(panel(w, 0.62), px, py)
            t = level(label(text, BODY).move_to(box), py)
            kinds.add(VGroup(box.set_stroke(opacity=0.4), t.set_opacity(0.4)))
        self.play(FadeIn(head), FadeIn(who), FadeIn(what), FadeIn(kinds), FadeIn(wrong), run_time=0.7)

        for i, k in enumerate(kinds):
            self.part(1, 0.52 + 0.09 * i)
            box, t = k
            self.play(box.animate.set_stroke(INK, 3, 1), t.animate.set_opacity(1), run_time=0.3)

        # the three parts of a core problem
        for share, name, words in ((0.42, 'Who', who), (0.53, 'Doing what', what), (0.74, 'What goes wrong', wrong)):
            self.part(2, share)
            y = words.get_y()
            note = put_line(label(name, SMALL, weight=BOLD), LEFT_X, y)
            frame = target(words, buff=0.1)
            line = Line([note.get_right()[0] + 0.15, y, 0], [frame.get_left()[0] - 0.1, y, 0], stroke_color=INK, stroke_width=2.5)
            self.play(lock(frame), FadeIn(note), FadeIn(line), run_time=0.35)


class S17(Board):
    """Five numbered features; ideas that do not serve the core problem go."""

    def play_shot(self):
        self.add(blueprint('Fig. 3  Teaching example, simulated data'))
        self.add(title('Features'))
        right = 1.95
        side = panel(6.45 - right, 4.85).move_to([(6.45 + right) / 2, 0.15, 0])
        ideas_head = put_line(label('Ideas', H2, weight=BOLD), right, 3.13)
        ideas = VGroup(*(put_line(label(s, BODY), right + 0.3, y) for s, y in (('Charts', 1.95), ('Forecast', 1.2), ('Phone alerts', 0.45))))
        self.add(side, ideas_head, ideas)

        def feature(number, texts, y):
            t = rows_of(texts, BODY, pitch=0.5)
            mark = put(tag(number, BODY - 4), LEFT_X, y)
            if len(texts) == 1:
                put_line(t[0], LEFT_X + 1.1, y)
            else:
                t.align_to([LEFT_X + 1.1, 0, 0], LEFT)
                level(t[0], y)
                level(t[1], y - 0.5)
            return VGroup(mark, t)

        rows = [feature('F1', ['Open a CSV file', 'and list the problems'], 2.2),
                feature('F2', ['Find missing and repeated dates'], 0.8),
                feature('F3', ['Find temperatures out of range'], -0.1),
                feature('F4', ['Find mixed units'], -1.0),
                feature('F5', ['Export a report'], -1.9)]
        self.at(1)
        self.play(FadeIn(rows[0], shift=RIGHT * 0.2), run_time=0.5)
        self.at(2)
        self.play(FadeIn(rows[1], shift=RIGHT * 0.2), run_time=0.5)
        self.at(3)
        self.play(FadeIn(rows[2], shift=RIGHT * 0.2), run_time=0.5)
        self.part(3, 0.6)
        self.play(FadeIn(rows[3], shift=RIGHT * 0.2), run_time=0.5)
        self.at(4)
        self.play(FadeIn(rows[4], shift=RIGHT * 0.2), run_time=0.5)

        self.at(5)
        frame = target(ideas, buff=0.17, arm=0.3)
        self.play(lock(frame), run_time=0.6)
        ask = rows_of(['Does it help solve', 'the core problem?'], BODY, pitch=0.52)
        ask.align_to([right + 0.3, 0, 0], LEFT)
        level(ask[0], -0.95)
        level(ask[1], -1.47)
        self.part(5, 0.5)
        self.play(FadeIn(ask), run_time=0.5)

        self.at(6)
        gone = VGroup(*(level(label('Deleted', NOTE, weight=BOLD).align_to([6.32, 0, 0], RIGHT), t.get_y()) for t in ideas))
        self.play(FadeOut(frame), *(Create(strike(t)) for t in ideas), *(t.animate.set_color(LINE) for t in ideas), FadeIn(gone), run_time=0.6)


class S19(Board):
    """The fence: statements that somebody can check."""

    def play_shot(self):
        self.add(blueprint('Fig. 4  Teaching example, simulated data'))
        self.add(title('Will not do'))
        rows = VGroup()
        for s, y in (('Change the original file', 1.95), ('Draw charts', 0.85), ('Make forecasts', -0.25), ('Use the internet', -1.35)):
            rows.add(VGroup(put(no_entry(), LEFT_X, y), put_line(label(s, H2), LEFT_X + 0.85, y)))
        self.at(1)
        self.play(FadeIn(rows[0], shift=RIGHT * 0.2), run_time=0.5)
        for row, share in zip(rows[1:], (0.15, 0.42, 0.7)):
            self.part(2, share)
            self.play(FadeIn(row, shift=RIGHT * 0.2), run_time=0.4)

        self.at(3)
        box = panel(4.7, 1.9).move_to([4.1, 0.3, 0])
        head = label('Too vague', SMALL, MUTED).move_to([4.1, 0.85, 0])
        words = level(label('Keep it simple', H2).move_to([4.1, 0, 0]), 0)
        self.play(FadeIn(box), FadeIn(head), FadeIn(words), run_time=0.5)
        self.part(3, 0.55)
        self.play(Create(strike(words)), words.animate.set_color(MUTED), run_time=0.5)


class S21(Board):
    """Where the real files are."""

    def play_shot(self):
        self.add(blueprint('Fig. 5  Redrawn illustration'))

        # 1  the file
        paper = VGroup(Rectangle(width=0.62, height=0.8, stroke_color=INK, stroke_width=3),
                       *(Line([-0.18, y, 0], [0.18, y, 0], stroke_color=INK, stroke_width=3) for y in (0.18, 0, -0.18)))
        name = VGroup(paper, label('workflow/README.md', H1, font=MONO, weight=BOLD)).arrange(RIGHT, buff=0.4)
        place = label('github.com/lofophil/software', BODY, MUTED, font=MONO)
        top = panel(12.2, 2.2).move_to([0, 1.75, 0])
        name.move_to([0, 2.12, 0])
        place.move_to([0, 1.18, 0])
        file = VGroup(top, name, place)
        scan(self, file, run_time=0.9)

        # 2  its question
        self.part(2, 0.3)
        quote = VGroup(label('When the AI says "done",', H2), label('how do you know that the software works?', H2)).arrange(DOWN, buff=0.28).move_to([0, -0.9, 0])
        self.play(FadeIn(quote[0]), run_time=0.5)
        self.part(2, 0.56)
        self.play(FadeIn(quote[1]), run_time=0.5)

        # 3, 4  the addresses
        def card(address, text, y):
            box = panel(12.2, 1.45).move_to([0, y, 0])
            return VGroup(box, put_line(label(address, 36, font=MONO, weight=BOLD), -5.7, y + 0.3), put_line(label(text, 30, MUTED), -5.7, y - 0.36))

        cards = [card('github.com/lofophil/software', 'Guide, 9 task templates, real software', 2.35),
                 card('github.com/lofophil/course', 'Course files', 0.6),
                 card('ozatlas.github.io', 'Tools  |  Courses  |  Research', -1.15)]
        self.at(3)
        self.play(FadeOut(quote), FadeOut(file), run_time=0.3)
        self.play(FadeIn(cards[0]), run_time=0.4)
        self.part(3, 0.35)
        self.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.5)
        self.at(4)
        self.play(FadeIn(cards[2], shift=UP * 0.2), run_time=0.5)


class S27(Board):
    """One step of the workflow: input, who, output, check, and what to do if the check fails."""

    def play_shot(self):
        self.add(blueprint('Fig. 6  Card made for this course'))
        head = title('Requirement card')
        self.add(head)

        def step(name, texts, x0, width, font=FONT, size=28):
            x = x0 + width / 2
            box = panel(width, 1.55).move_to([x, 1.75, 0])
            t = VGroup(*(label(s, size, font=font) for s in texts))
            for i, m in enumerate(t):
                level(m.move_to([x, 0, 0]), 1.5 + 0.21 * (len(texts) - 1) - 0.42 * i)
            return VGroup(box, level(label(name, SMALL - 2, MUTED).move_to([x, 0, 0]), 2.27), t)

        a = step('Input', ['Your idea in', 'one sentence'], -6.45, 3.4)
        b = step('Who', ['You (the AI may', 'ask questions)'], -2.3, 3.5)
        c = step('Output', ['requirement_card.md'], 1.95, 4.5)
        self.at(1)
        self.play(FadeIn(a), run_time=0.4)
        self.part(1, 0.28)
        self.play(FadeIn(arrow(a[0], b[0])), FadeIn(b), run_time=0.4)
        self.part(1, 0.58)
        self.play(FadeIn(arrow(b[0], c[0])), FadeIn(c), run_time=0.4)

        items = VGroup()
        for s, y in (('One core problem', 0.4), ('One kind of user', -0.33), ('At most 5 features, all serve the problem', -1.06), ('At least 2 things it will not do', -1.79)):
            items.add(VGroup(put(check_box(), LEFT_X + 0.1, y), put_line(label(s, 30), LEFT_X + 0.75, y)))
        for item, share in zip(items, (0.12, 0.27, 0.43, 0.68)):
            self.part(2, share)
            self.play(FadeIn(item, shift=RIGHT * 0.2), run_time=0.4)

        self.at(3)
        start = items[2].get_right()[0] + 0.25
        back = bent_arrow((start, -1.06), (5.2, -1.06), (5.2, 0.9))
        note = level(label('If not: change the card', SMALL - 2).align_to([6.45, 0, 0], RIGHT), -1.55)
        self.play(Create(back[0]), FadeIn(note), run_time=0.7)
        self.play(FadeIn(back[1]), run_time=0.2)

        self.at(4)
        self.play(FadeOut(head), run_time=0.25)
        self.play(FadeIn(title('Your turn')), lock(target(items, buff=0.16, arm=0.3)), run_time=0.5)


class S29(Board):
    """The file of this episode as a drawing plate."""

    def play_shot(self):
        self.add(blueprint('Made for this course'))
        self.add(title('Station Log Checker'))
        sheet = plate('requirement_card.md', [], 'Sheet 1 of 8')
        key_x, x = -5.45, -3.05

        def row(name, value, y):
            return VGroup(put_line(label(name, SMALL, MUTED), key_x, y), value)

        problem = VGroup(put_line(label('Problems in the log are found by hand,', 30), x, 1.85), put_line(label('and some can be missed', 30), x, 1.36))
        user = put_line(label('The one person who checks the log', 30), x, 0.6)
        features = put(VGroup(*(tag(f'F{i}', 28) for i in range(1, 6))).arrange(RIGHT, buff=0.3), x, -0.2)
        fence = put_line(label('Change the file, charts, forecasts, internet', 30), x, -1.0)
        rows = [row('Problem', problem, 1.85), row('User', user, 0.6), row('Features', features, -0.2), row('Will not do', fence, -1.0)]
        for r in rows:
            r.set_opacity(0.4)
        scan(self, VGroup(sheet, *rows), run_time=0.95)

        for r, share in zip(rows, (0.0, 0.2, 0.4, 0.64)):
            self.part(2, share)
            mark = Line([key_x - 0.17, r.get_top()[1], 0], [key_x - 0.17, r.get_bottom()[1], 0], stroke_color=INK, stroke_width=5)
            self.play(r.animate.set_opacity(1), FadeIn(mark), run_time=0.35)
