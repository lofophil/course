from stage import *
from theme import *

LEFT_X = LEFT_EDGE + 0.35


def part_of(shot, n, share):
    """Wait until the given share of sentence n has been spoken."""
    a, b, _ = shot.lines[n - 1]
    shot.at(n, after=(b - a) * share)


def left_at(mob, x, y):
    return mob.move_to([0, y, 0]).align_to([x, 0, 0], LEFT)


class S07(Shot):
    """Three kinds of test case; each one points back to a criterion."""

    def play_shot(self):
        self.add(blueprint('Fig. 1  Teaching example, simulated data'))
        widths = [2.1, 1.78, 1.72, 3.88, 3.72]
        heights = [0.62, 1.15, 2.65, 1.15]
        w, top = sum(widths), 3.4
        xs = [-w / 2 + sum(widths[:i]) + 0.22 for i in range(5)]
        ys, y = [], top
        for h in heights:
            ys.append(y - h / 2)
            y -= h

        rules = VGroup(panel(w, sum(heights)).move_to([0, top - sum(heights) / 2, 0]))
        y = top
        for i, h in enumerate(heights[:-1]):
            y -= h
            rules.add(Line([-w / 2, y, 0], [w / 2, y, 0], stroke_color=LINE, stroke_width=3 if i == 0 else 1.5))
        names = ['Kind', 'Case', 'Criterion', 'Steps', 'Expected result']
        head = VGroup(*(level(left_at(label(t, SMALL, MUTED), x, ys[0]), ys[0]) for t, x in zip(names, xs)))

        row_y = [ys[1], ys[2] + 0.72, ys[3]]
        data = [
            ('normal', 'AT3-01', 'AC3', 'Open a file with one\ndate on lines 3 and 4', 'The date is listed\nwith lines 3 and 4'),
            ('boundary', 'AT4-03', 'AC4', 'Check -10.1, -10.0,\n45.0 and 45.1 °C', 'Only -10.1 and 45.1\nare listed'),
            ('error', 'AT8-01', 'AC8', 'Open an empty file', 'A message\nappears, no crash'),
        ]
        rows = []
        for (kind, case, crit, steps, expect), yy in zip(data, row_y):
            k = level(left_at(label(kind, 26, weight=BOLD), xs[0], yy), yy)
            rows.append((k, left_at(tag(case, 24), xs[1] - 0.05, yy), left_at(tag(crit, 24), xs[2], yy),
                         left_at(Text(steps, font=FONT, font_size=26, color=INK, line_spacing=0.7), xs[3], yy),
                         left_at(Text(expect, font=FONT, font_size=26, color=INK, line_spacing=0.7), xs[4], yy)))

        # 1  the head and the three criteria
        self.play(FadeIn(rules), FadeIn(head), run_time=0.5)
        self.play(unfold(VGroup(*(r[2] for r in rows)), run_time=1.2))

        # 2  normal
        def open_row(n, row, steps_at, expect_at):
            self.at(n)
            self.play(unfold(VGroup(row[0], row[1]), run_time=0.8))
            part_of(self, n, steps_at)
            self.play(unfold(VGroup(row[3]), run_time=0.6))
            part_of(self, n, expect_at)
            self.play(unfold(VGroup(row[4]), run_time=0.6))

        open_row(2, rows[0], 0.48, 0.76)

        # 3  boundary, with a short temperature axis (not to scale: the break marks say so)
        self.at(3)
        self.play(unfold(VGroup(rows[1][0], rows[1][1]), run_time=0.8))
        ay = ys[2] - 0.62
        x = {'-10.1': -3.9, '-10.0': -2.5, '45.0': 2.5, '45.1': 3.9}
        base = VGroup(Line([-5.0, ay, 0], [-0.12, ay, 0], stroke_color=LINE, stroke_width=3), Line([0.12, ay, 0], [5.0, ay, 0], stroke_color=LINE, stroke_width=3),
                      *(Line([s - 0.07, ay - 0.16, 0], [s + 0.07, ay + 0.16, 0], stroke_color=INK, stroke_width=3) for s in (-0.12, 0.12)))
        band = VGroup(Line([x['-10.0'], ay, 0], [-0.12, ay, 0], stroke_color=INK, stroke_width=9), Line([0.12, ay, 0], [x['45.0'], ay, 0], stroke_color=INK, stroke_width=9))
        limits = label('Limits: -10 to 45 °C, limits included', 24).move_to([0, ay + 0.42, 0])

        def point(v, inside):
            d = Circle(radius=0.12, stroke_color=INK, stroke_width=3.5, fill_color=INK if inside else PANEL, fill_opacity=1).move_to([x[v], ay, 0])
            return VGroup(d, level(label(v, 26, weight=BOLD if inside else NORMAL).move_to([x[v], ay - 0.42, 0]), ay - 0.42))

        part_of(self, 3, 0.2)
        self.play(unfold(VGroup(base, VGroup(band, limits)), run_time=0.8))
        part_of(self, 3, 0.36)
        self.play(unfold(VGroup(rows[1][3], VGroup(point('-10.0', True), point('45.0', True))), run_time=0.8))
        part_of(self, 3, 0.72)
        self.play(unfold(VGroup(VGroup(point('-10.1', False), point('45.1', False)), rows[1][4]), run_time=0.8))

        # 4  error
        open_row(4, rows[2], 0.42, 0.62)


class S10(Shot):
    """A tiny file whose right answer is known before any program runs."""

    def play_shot(self):
        self.add(blueprint('Fig. 2  Teaching example, simulated data'))
        tags = VGroup(tag('AT3-02', BODY), tag('AC3', BODY)).arrange(RIGHT, buff=0.3)
        left_at(tags, LEFT_X, TOP_EDGE - 0.65)
        data = code(['date,temperature,unit', '2026-01-01,24.0,C', '2026-01-02,25.5,C', '2026-01-03,23.8,C', '2026-01-04,24.4,C', '2026-01-02,25.5,C'], size=34, head='repeat_apart.csv')
        data.move_to([0, 0.15, 0]).align_to([LEFT_X, 0, 0], LEFT)

        # 1  the file
        self.play(FadeIn(tags), FadeIn(data), run_time=0.8)

        # 2  the question; a thin line runs out during the pause
        x0, x1 = data.get_right()[0] + 0.55, RIGHT_EDGE - 0.35
        box = panel(x1 - x0, data.frame.height).move_to([(x0 + x1) / 2, data.frame.get_y(), 0])
        name = label('Expected result', SMALL, MUTED).set_y(data.head.get_y()).align_to(box, LEFT)
        ask = label('?', 120, weight=BOLD).move_to(box)
        self.at(2)
        self.play(FadeIn(box), FadeIn(name), FadeIn(ask), run_time=0.6)
        self.at(2, after=self.lines[1][1] - self.lines[1][0])
        y = box.get_bottom()[1] + 0.35
        clock = Line([x0 + 0.35, y, 0], [x1 - 0.35, y, 0], stroke_color=INK, stroke_width=4)
        self.play(FadeIn(clock), run_time=0.2)
        self.play(clock.animate(rate_func=linear).put_start_and_end_on([x0 + 0.35, y, 0], [x0 + 0.37, y, 0]), run_time=max(self.lines[2][0] - self.now - 0.05, 0.5))

        # 3  the answer
        self.at(3)
        self.play(FadeOut(clock), run_time=0.2)
        part_of(self, 3, 0.4)
        self.play(lock(target(data.line(3))), run_time=0.4)
        part_of(self, 3, 0.64)
        self.play(lock(target(data.line(6))), run_time=0.4)
        answer = Text('2026-01-02\nis listed once,\nwith lines 3 and 6', font=FONT, font_size=H2, color=INK, line_spacing=0.8).move_to(box)
        self.play(FadeOut(ask), run_time=0.25)
        self.play(FadeIn(answer), run_time=0.4)

        # 4  known in advance
        self.at(4)
        self.play(box.animate.set_stroke(INK, 8), name.animate.set_color(INK), run_time=0.8)


def planted_icon(kind):
    """Small drawings in one ink colour; the words beside them say the same."""
    pen = dict(stroke_color=INK, stroke_width=3)
    if kind == 'missing date':
        return VGroup(Square(0.3, fill_color=INK, fill_opacity=0.8, **pen).shift(LEFT * 0.36), DashedVMobject(Square(0.3, **pen), num_dashes=10), Square(0.3, fill_color=INK, fill_opacity=0.8, **pen).shift(RIGHT * 0.36))
    if kind == 'repeated date':
        return VGroup(Square(0.32, fill_color=PANEL, fill_opacity=1, **pen).shift(UL * 0.09), Square(0.32, fill_color=INK, fill_opacity=0.8, **pen).shift(DR * 0.09))
    if kind == 'out of range':
        return VGroup(*(Line([-0.45, y, 0], [0.45, y, 0], **pen) for y in (-0.2, 0.08)), Dot([0.1, 0.27, 0], radius=0.08, color=INK))
    return VGroup(*(VGroup(Line([x, -0.26, 0], [x, 0.26, 0], **pen), *(Line([x, -0.26 + 0.52 * i / n, 0], [x + 0.16, -0.26 + 0.52 * i / n, 0], **pen) for i in range(n + 1))) for x, n in ((-0.3, 2), (0.12, 5))))


class S13(Shot):
    """A made log with planted problems: the answer is known by construction."""

    def play_shot(self):
        self.add(blueprint('Fig. 3  Teaching example, simulated data'))

        # 1  90 days, 12 problems
        name = label('station_log.csv', H2, font=MONO, weight=BOLD)
        left_at(name, LEFT_X, TOP_EDGE - 0.62)
        days = label('90 days', H2, weight=BOLD)
        level(days.align_to([RIGHT_EDGE - 0.35, 0, 0], RIGHT), TOP_EDGE - 0.62)
        cell = (RIGHT_EDGE - LEFT_EDGE - 0.7) / 90
        strip = VGroup(*(Rectangle(width=cell * 0.72, height=0.42, stroke_width=0, fill_color=MUTED, fill_opacity=0.9).move_to([LEFT_X + cell * (i + 0.5), 2.3, 0]) for i in range(90)))
        span = label('2026-01-01 to 2026-03-31', SMALL, MUTED).move_to([0, 1.82, 0]).align_to([LEFT_X, 0, 0], LEFT)
        self.play(FadeIn(name), run_time=0.4)
        self.play(LaggedStart(*(FadeIn(c, shift=DOWN * 0.15) for c in strip), lag_ratio=0.03, run_time=1.2), FadeIn(span), FadeIn(days))
        part_of(self, 1, 0.55)
        known = label('Planted problems = the known answer', 28)
        level(known.align_to([LEFT_X, 0, 0], LEFT), 1.12)
        total = label('12', 64, weight=BOLD).move_to([5.2, 1.12, 0])
        self.play(unfold(VGroup(known, total), run_time=0.8))

        # 2  four kinds, in the order they are named
        rows = VGroup()
        for i, (kind, n) in enumerate((('missing date', '3'), ('repeated date', '2'), ('out of range', '3'), ('different unit', '4'))):
            y = 0.33 - 0.72 * i
            icon = planted_icon(kind).move_to([LEFT_X + 0.55, y, 0])
            word = label(kind, BODY)
            level(word.align_to([LEFT_X + 1.35, 0, 0], LEFT), y)
            count = level(label(n, H2, weight=BOLD).move_to([-1.0, y, 0]), y)
            rows.add(VGroup(icon, word, count))
        for row, share in zip(rows, (0.08, 0.27, 0.45, 0.72)):
            part_of(self, 2, share)
            self.play(unfold(VGroup(row), run_time=0.5))
        self.at(2, after=self.lines[1][1] - self.lines[1][0] - 0.9)
        total_line = level(label('3 + 2 + 3 + 4 = 12', 36, weight=BOLD).move_to([3.3, 1.12, 0]), 1.12)
        total_line.align_to([RIGHT_EDGE - 0.35, 0, 0], RIGHT)
        self.play(FadeOut(total), run_time=0.2)
        self.play(unfold(VGroup(total_line), run_time=0.5))

        # 3  the seed
        def sheet():
            page = Polygon([-0.4, -0.52, 0], [-0.4, 0.52, 0], [0.16, 0.52, 0], [0.4, 0.28, 0], [0.4, -0.52, 0], stroke_color=INK, stroke_width=3, fill_color=PANEL, fill_opacity=1)
            return VGroup(page, *(Line([-0.24, y, 0], [0.24, y, 0], stroke_color=MUTED, stroke_width=3) for y in (0.12, -0.1, -0.32)))

        seed = level(label('Seed: 2026', H2, weight=BOLD).move_to([3.4, 0.2, 0]), 0.2)
        pair = VGroup(sheet(), label('=', H1), sheet()).arrange(RIGHT, buff=0.4).move_to([3.4, -0.85, 0])
        same = level(label('same seed = same file', BODY).move_to([3.4, -1.83, 0]), -1.83)
        self.at(3)
        self.play(unfold(VGroup(seed), run_time=0.6))
        part_of(self, 3, 0.62)
        self.play(unfold(VGroup(*pair, same), run_time=1.2))


class S19(Shot):
    """Which steps run at the same time, and which must wait."""

    def play_shot(self):
        self.add(blueprint('Fig. 4  Same time or wait'))
        mid, up, low = 0.3, 1.75, -1.15

        def box(text, y, size=BODY):
            t = Text(text, font=FONT, font_size=size, color=INK, line_spacing=0.6)
            b = panel(t.width + 0.45, 0.8 if '\n' not in text else 1.2, INK)
            return VGroup(b, t if '\n' in text else level(t, 0)).set_y(y)

        plan, design, gate1 = box('Plan', up), box('Design', mid), box('Gate 1', low)
        cases, dev, build = box('Test cases', up), box('Development', low), box('Build', low)
        hands, review = box('Hands-on\ntest', up), box('Code\nreview', low)
        manual, gate2 = box('Manual', mid), box('Gate 2', low)
        columns = [(plan, design, gate1), (dev, cases), (build,), (hands, review), (manual, gate2)]
        wide = [max(m.width for m in c) for c in columns]
        gap = (RIGHT_EDGE - LEFT_EDGE - 0.5 - sum(wide)) / 4
        x = LEFT_EDGE + 0.25
        for c, w in zip(columns, wide):
            for m in c:
                m.set_x(x + w / 2)
            x += w + gap

        def link(a, b, start=RIGHT, end=LEFT):
            return Arrow(a.get_edge_center(start), b.get_edge_center(end), buff=0.07, color=MUTED, stroke_width=4, tip_length=0.18, max_tip_length_to_length_ratio=0.45)

        rise = Arrow(build.get_top(), hands.get_corner(DL) + RIGHT * 0.3, buff=0.07, color=MUTED, stroke_width=4, tip_length=0.18, max_tip_length_to_length_ratio=0.45)
        links = VGroup(link(plan, design, DOWN, UP), link(design, gate1, DOWN, UP), link(gate1, cases), link(gate1, dev), link(dev, build), link(cases, hands),
                       rise, link(build, review), link(hands, manual), link(review, manual), link(manual, gate2, DOWN, UP))
        boxes = VGroup(plan, design, gate1, cases, dev, build, hands, review, manual, gate2)
        self.play(FadeIn(links), FadeIn(boxes), run_time=0.8)

        def note(text, mob, side=UP):
            return label(text, BODY, weight=BOLD).next_to(mob, side, buff=0.34)

        both, tested = VGroup(cases, dev), VGroup(hands, review)
        part_of(self, 1, 0.3)
        frame = target(both, buff=0.14, arm=0.3, width=6)
        self.play(lock(frame), FadeIn(note('same time', both)), run_time=0.7)
        for n, mob, word, side, share in ((2, build, 'wait', DOWN, 0.1), (3, tested, 'same time', UP, 0.3), (4, manual, 'wait', UP, 0.05)):
            part_of(self, n, share)
            self.play(Transform(frame, target(mob, buff=0.14, arm=0.3, width=6)), FadeIn(note(word, mob, side)), run_time=0.7)

        # pause: the whole diagram with its four notes
        self.at(4, after=self.lines[3][1] - self.lines[3][0])
        self.play(FadeOut(frame), run_time=0.4)


class S21(Shot):
    """The template for this step: where it is, what goes in, what comes out."""

    def play_shot(self):
        self.add(blueprint('Fig. 5  Redrawn file list'))

        # 1  the way to the file
        address = label('github.com/lofophil/software', H2, font=MONO, weight=BOLD)
        left_at(address, LEFT_X, TOP_EDGE - 0.62)
        tree = files(['workflow/', '  templates/', '    03_cases.md'], size=46).move_to([0, 0.4, 0]).align_to([LEFT_X + 1.6, 0, 0], LEFT)
        part_of(self, 1, 0.1)
        self.play(unfold(VGroup(address), run_time=0.6))
        for row, share in zip(tree, (0.52, 0.64, 0.76)):
            part_of(self, 1, share)
            self.play(unfold(VGroup(row), run_time=0.5))

        # 2  and 3  the task card
        self.at(2)
        small = files(['workflow/', '  templates/', '    03_cases.md'], size=28)
        small.move_to([0, 1.3, 0]).align_to([LEFT_X, 0, 0], LEFT)
        self.play(ReplacementTransform(tree, small), run_time=0.7)
        x = small.get_right()[0] + 0.55
        cards = VGroup()
        for i, (key, value) in enumerate((('Input', 'plan, design, mock-ups, decisions'), ('Who', 'an AI chat that has not\nseen the code'), ('Output', 'acceptance_tests.json'),
                                          ('Check', 'every criterion has a case,\nat least one uses wrong input'), ('If it fails', 'add cases'))):
            y, h = 2.0 - 0.99 * i, 0.89
            body = panel(RIGHT_EDGE - 0.35 - x, h).move_to([(x + RIGHT_EDGE - 0.35) / 2, y, 0])
            k = level(left_at(label(key, 28, MUTED), x + 0.25, y), y)
            v = Text(value, font=MONO if key == 'Output' else FONT, font_size=26, color=INK, line_spacing=0.5)
            left_at(v, x + 1.95, y)
            cards.add(VGroup(body, k, v if '\n' in value else level(v, y)))
        # the chat is named first, then the files it receives
        part_of(self, 2, 0.16)
        self.play(unfold(VGroup(cards[1]), run_time=0.6))
        part_of(self, 2, 0.6)
        self.play(unfold(VGroup(cards[0]), run_time=0.6))
        for card, share in zip(cards[2:], (0.05, 0.5, 0.8)):
            part_of(self, 3, share)
            self.play(unfold(VGroup(card), run_time=0.6))


class S24(Shot):
    """Closing plate: the file of this episode. Open boxes: nothing has been run yet."""

    def play_shot(self):
        self.add(blueprint())
        checks = ['Every criterion has a case', 'Wrong input is covered', 'Every expected result is clear']
        sheet = plate('acceptance_tests.json', ['9 criteria, 25 cases'] + checks, 'Ep 04', size=36)
        sheet.shift(DOWN * 0.15)
        lines = sheet[1]
        for i, t in enumerate(lines):
            level(t, sheet[0].get_top()[1] - 0.65 - 0.84 * i)
        items = VGroup()
        for t in lines[1:]:
            t.shift(RIGHT * 0.65)
            mark = Square(0.34, stroke_color=LINE, stroke_width=3.5)
            mark.move_to([sheet[0].get_left()[0] + 0.67, sheet[0].get_top()[1] - 0.65 - 0.84 * (len(items) + 1), 0])
            t.set_color(LINE)
            items.add(VGroup(mark, t))
        whole = VGroup(title('Test cases'), sheet, VGroup(*(i[0] for i in items)))
        scan(self, whole, run_time=1.0)

        for item, share in zip(items, (0.12, 0.42, 0.66)):
            part_of(self, 2, share)
            self.play(item[0].animate.set_stroke(INK), item[1].animate.set_color(INK), run_time=0.5)
