from stage import *
from theme import *

X0, X1 = LEFT_EDGE + 0.35, RIGHT_EDGE - 0.35      # left and right margin of the boards


# ------------------------------------------------ parts used only in this episode

def cue(shot, n, share):
    """Wait until a share of sentence n has been spoken."""
    a, b, _ = shot.lines[n - 1]
    shot.at(n, after=(b - a) * share)


def left_at(mob, x, y=None):
    mob.align_to([x, 0, 0], LEFT)
    return mob if y is None else level(mob, y) if isinstance(mob, Text) else mob.set_y(y)


def para(lines, size=BODY, color=INK, font=FONT, gap=0.23):
    """Lines of text with an even pitch, aligned left."""
    pitch = size / 100 + gap
    return VGroup(*(level(label(s, size, color, font).align_to(ORIGIN, LEFT), -i * pitch) for i, s in enumerate(lines)))


def piece(t, words):
    """The letters of some words in a one-line text."""
    text = t.original_text
    a = text.index(words)
    b = a + len(words)
    if len(t.submobjects) != len(text):       # spaces have no entry of their own
        a, b = (len(text[:i].replace(' ', '')) for i in (a, b))
    return VGroup(*(m for m in t.submobjects[a:b] if len(m.points)))


def person(size=0.42, color=INK):
    head = Circle(radius=size * 0.23, stroke_color=color, stroke_width=3.5).shift(UP * size * 0.27)
    body = ArcBetweenPoints([size * 0.42, -size * 0.48, 0], [-size * 0.42, -size * 0.48, 0], angle=PI * 0.95, stroke_color=color, stroke_width=3.5)
    return VGroup(head, body)


def gear(size=0.42, color=INK):
    """Sign for an automatic check."""
    r = size * 0.33
    teeth = VGroup(*(Line(r * np.array([np.cos(a), np.sin(a), 0]), size * 0.5 * np.array([np.cos(a), np.sin(a), 0]), stroke_color=color, stroke_width=4.5) for a in np.arange(8) * PI / 4))
    return VGroup(teeth, Circle(radius=r, stroke_color=color, stroke_width=3.5), Circle(radius=size * 0.09, stroke_color=color, stroke_width=3))


def with_icon(icon, text, size=SMALL, color=INK):
    t = label(text, size, color)
    g = VGroup(icon, t).arrange(RIGHT, buff=0.18)
    level(t, icon.get_y())
    return g


def checkbox(size=0.4):
    return Square(side_length=size, stroke_color=INK, stroke_width=3)


def sheet(width, height):
    """File outline with a folded corner."""
    f, w, h = 0.4, width / 2, height / 2
    edge = Polygon([-w, h, 0], [w - f, h, 0], [w, h - f, 0], [w, -h, 0], [-w, -h, 0], stroke_color=INK, stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
    fold = VMobject(stroke_color=INK, stroke_width=2.5).set_points_as_corners([[w - f, h, 0], [w - f, h - f, 0], [w, h - f, 0]])
    return VGroup(edge, fold)


# ------------------------------------------------ boards

class S10(Shot):
    """Condition, action, result: one sentence that can pass or fail."""

    def play_shot(self):
        self.add(blueprint('Fig. 1  Teaching example'))
        wish = title('Stable')
        strike = Line(wish.get_left() + LEFT * 0.12, wish.get_right() + RIGHT * 0.12, stroke_color=INK, stroke_width=5)
        gap, y = 0.3, 0.55
        cells = VGroup(*(panel(w, 2.6) for w in (3.55, 3.55, 5.2))).arrange(RIGHT, buff=gap).move_to([0, y, 0])
        number = left_at(tag('AC8', 28), X0, cells.get_top()[1] + 0.42)
        self.add(wish, strike, number, cells)

        # 1-3  the three parts
        parts = [('Condition', ['Given an', 'empty file']), ('Action', ['When you', 'open it']), ('Result', ['A message appears', 'and the program', 'does not crash'])]
        words = VGroup()
        for n, (name, lines) in enumerate(parts, 1):
            c = cells[n - 1]
            head = level(label(name, SMALL, MUTED).align_to(c.get_left() + RIGHT * 0.3, LEFT), c.get_top()[1] - 0.38)
            text = para(lines, 34).align_to(head, LEFT)
            text.shift(UP * (c.get_top()[1] - 0.72 - text.get_top()[1]))
            words.add(VGroup(head, text))
            self.at(n)
            self.play(FadeIn(words[-1], shift=DOWN * 0.15), c.animate.set_stroke(INK), run_time=0.6)

        # 4-5  one statement with a name
        self.at(4)
        head = title('Acceptance criterion', 'AC8')
        self.play(FadeOut(wish), FadeOut(strike), run_time=0.35)
        shift = [ORIGIN, LEFT * gap, LEFT * gap * 2]
        self.play(ReplacementTransform(number, head[0]), FadeIn(head[1]),
                  *(VGroup(c, t).animate.shift(s + UP * 0.4) for c, t, s in zip(cells, words, shift)), run_time=0.9)
        cue(self, 4, 0.55)
        self.play(lock(target(cells, buff=0.12, arm=0.35)))

        # 6  the same verdict from both
        self.at(6)
        body = panel(2.5, 1.45, INK)
        bar = Line(body.get_corner(UL) + DOWN * 0.32, body.get_corner(UR) + DOWN * 0.32, stroke_color=INK, stroke_width=2)
        blank = left_at(VGroup(body, bar), X0, -1.55)
        name = left_at(label('Blank window', BODY), blank.get_right()[0] + 0.3, -1.55)
        both = VGroup()
        for who, yy in (('Claire:', -1.1), ('Ethan:', -2.0)):
            both.add(VGroup(left_at(person(0.5), 1.0, yy), left_at(label(who, BODY), 1.75, yy), left_at(status('fail', 28), 3.35, yy)))
        go = Arrow([name.get_right()[0] + 0.1, -1.55, 0], [0.8, -1.55, 0], buff=0.08, color=INK, stroke_width=4, tip_length=0.2, max_tip_length_to_length_ratio=0.35)
        self.play(FadeIn(blank), FadeIn(name), run_time=0.5)
        cue(self, 6, 0.4)
        self.play(GrowArrow(go), FadeIn(both), run_time=0.6)


class S18(Shot):
    """Every criterion belongs to a feature."""

    TREE = [('F1', ['Open and list'], [('AC1', 'Problems are listed'), ('AC8', 'Bad file: message, no crash'), ('AC9', 'Starts in an empty folder')]),
            ('F2', ['Missing and', 'repeated dates'], [('AC2', 'Every missing date'), ('AC3', 'Every repeated date, all line numbers')]),
            ('F3', ['Out of range'], [('AC4', 'Every temperature outside the limits')]),
            ('F4', ['Mixed units'], [('AC5', 'Every line in a different unit')]),
            ('F5', ['Export report'], [('AC6', 'Report equals the list'), ('AC7', 'Original file unchanged')])]

    def play_shot(self):
        self.add(blueprint('Fig. 2  Teaching example'))

        # final places
        features, criteria, links, y = {}, {}, {}, 3.2
        for f, name, items in self.TREE:
            ys = [y - 0.6 * i for i in range(len(items))]
            y = ys[-1] - 0.77
            mid = (ys[0] + ys[-1]) / 2
            t = left_at(tag(f, 24), X0, mid)
            features[f] = VGroup(t, left_at(para(name, SMALL) if len(name) > 1 else label(name[0], SMALL), t.get_right()[0] + 0.2, mid))
            for (a, phrase), yy in zip(items, ys):
                t = left_at(tag(a, 24), -1.05, yy)
                criteria[a] = VGroup(t, left_at(label(phrase, SMALL), t.get_right()[0] + 0.2, yy))
                links[a] = Line([features[f].get_right()[0] + 0.15, mid, 0], [-1.13, yy, 0], stroke_color=LINE, stroke_width=2.5)

        # 1  AC3 gets its number
        phrase = para(['Every repeated date,', 'all line numbers'], 40)
        big = VGroup(tag('AC3', 40), phrase).arrange(RIGHT, buff=0.4).move_to([0, 0.5, 0])
        self.play(FadeIn(phrase), run_time=0.6)
        cue(self, 1, 0.6)
        self.play(FadeIn(big[0], scale=1.3), run_time=0.5)

        # 2  it belongs to F2
        self.at(2)
        self.play(big.animate.align_to([X1, 0, 0], RIGHT), run_time=0.6)
        name = para(['Missing and', 'repeated dates'], 36)
        home = left_at(VGroup(tag('F2', 40), name).arrange(RIGHT, buff=0.3), X0, 0.5)
        join = Line([home.get_right()[0] + 0.15, 0.5, 0], [big.get_left()[0] - 0.1, 0.5, 0], stroke_color=INK, stroke_width=4)
        self.play(FadeIn(home), run_time=0.5)
        self.play(Create(join), run_time=0.5)

        # 3  the whole plan
        self.at(3)
        f2, c3 = features['F2'], criteria['AC3']
        moves = [(home[0], f2[0]), (name[0], f2[1][0]), (name[1], f2[1][1]), (big[0], c3[0]), (phrase[0], piece(c3[1], 'Every repeated date,')), (phrase[1], piece(c3[1], 'all line numbers')), (join, links['AC3'])]
        self.play(*(Transform(a, b.copy()) for a, b in moves), run_time=0.8)
        self.remove(*(a for a, _ in moves), home, big, name, phrase)
        self.add(f2, c3, links['AC3'])
        self.play(LaggedStart(*(FadeIn(features[f]) for f in features if f != 'F2'), lag_ratio=0.25), run_time=0.7)
        rest = [a for _, _, items in self.TREE for a, _ in items if a != 'AC3']
        self.play(LaggedStart(*(AnimationGroup(Create(links[a]), FadeIn(criteria[a])) for a in rest), lag_ratio=0.35), run_time=max(self.left(3) - 0.6, 1.0))
        self.play(links['AC3'].animate.set_stroke(INK, 5), lock(target(f2, buff=0.08)), lock(target(c3, buff=0.08)), run_time=0.5)


class S20(Shot):
    """The plan says how each criterion will be checked. No results here."""

    def play_shot(self):
        self.add(blueprint('Fig. 3  Teaching example: planned checks, no results yet'))
        ys = [2.62 - 0.6 * i for i in range(9)]
        cards = VGroup(*(left_at(tag(f'AC{i + 1}', 24), X0, y) for i, y in enumerate(ys)))
        x_auto, x_person, x_note = -4.75, -1.75, 0.75
        self.add(cards)

        # 1  a column for the check
        self.at(1)
        head = left_at(label('How to check', H2, weight=BOLD), x_auto, 3.27)
        slots = VGroup(*(Line([x_auto, y - 0.2, 0], [x_auto + 2.4, y - 0.2, 0], stroke_color=LINE, stroke_width=2) for y in ys))
        cue(self, 1, 0.4)
        self.play(FadeIn(head), Create(slots), run_time=0.8)

        # 2  nine automatic, two also by a person
        self.at(2)
        auto = VGroup(*(left_at(with_icon(gear(0.38), 'automatic', SMALL), x_auto, y) for y in ys))
        self.play(FadeOut(slots), LaggedStart(*(FadeIn(m) for m in auto), lag_ratio=0.2), run_time=1.5)
        cue(self, 2, 0.6)
        people = {n: left_at(with_icon(person(0.38), 'person', SMALL), x_person, ys[n - 1]) for n in (6, 9)}
        self.play(*(FadeIn(m) for m in people.values()), run_time=0.6)

        # 3-4  what the person does
        notes = {6: ['Open the report in your', 'spreadsheet program'], 9: ['Start the tool on', 'your own computer']}
        frame = None
        for s, n in ((3, 6), (4, 9)):
            self.at(s)
            wide = people[n].get_right()[0] + 0.2 - (X0 - 0.12)
            row = target(left_at(Rectangle(width=wide, height=0.6), X0 - 0.12, ys[n - 1]), buff=0)
            if frame is None:
                frame = row
                self.play(lock(frame))
            else:
                self.play(Transform(frame, row), run_time=0.7)
            text = para(notes[n], 34)
            left_at(text, x_note, ys[n - 1] + (0.2 if n == 9 else 0))
            self.play(FadeIn(text), run_time=0.5)


class S22(Shot):
    """OmniDeck 1.0.0: 12 criteria, 41 test cases, 34 automatic and 7 for a person."""

    def play_shot(self):
        self.add(blueprint("Fig. 4  Redrawn example, from the project's records"))
        big = label('OmniDeck 1.0.0', 60, weight=BOLD).move_to([0, 0.5, 0])
        self.play(FadeIn(big), run_time=0.6)
        cue(self, 1, 0.5)
        self.play(ReplacementTransform(big, title('OmniDeck 1.0.0')), run_time=0.6)

        def count(number, word, x):
            n = label(number, 96, weight=BOLD)
            t = label(word, H2)
            g = VGroup(n, t).arrange(RIGHT, buff=0.3)
            level(n, 1.35)
            t.shift(UP * (n.get_bottom()[1] - level(t, 1.35)[0].get_bottom()[1]))
            return left_at(g, x)

        twelve, cases = count('12', 'criteria', X0), count('41', 'test cases', 0.75)
        go = Arrow([twelve.get_right()[0] + 0.15, 1.35, 0], [0.6, 1.35, 0], buff=0.08, color=INK, stroke_width=5, tip_length=0.25, max_tip_length_to_length_ratio=0.35)
        cue(self, 1, 0.65)
        self.play(FadeIn(twelve), run_time=0.5)
        cue(self, 1, 0.8)
        step = (X1 - X0 - 0.3) / 41
        cells = VGroup(*(Rectangle(width=step - 0.06, height=0.75, stroke_color=INK, stroke_width=2, fill_color=PANEL, fill_opacity=1).move_to([X0 + 0.15 + step * (i + 0.5), -0.55, 0]) for i in range(41)))
        self.play(GrowArrow(go), FadeIn(cases), LaggedStart(*(FadeIn(c) for c in cells), lag_ratio=0.05), run_time=0.9)

        # 2  split in the ratio 34 : 7
        self.at(2)
        auto = with_icon(gear(0.55), '34 automatic', H2)
        human = with_icon(person(0.55), '7 person', H2)
        a, b = cells[:34], cells[34:]
        self.play(a.animate.shift(LEFT * 0.15).set_fill(LINE, 1), b.animate.shift(RIGHT * 0.15), run_time=0.8)
        self.play(FadeIn(left_at(auto, a.get_left()[0], -1.65)), run_time=0.5)
        cue(self, 2, 0.55)
        human.set_y(-1.65).align_to([X1, 0, 0], RIGHT)
        self.play(FadeIn(human), run_time=0.5)


class S25(Shot):
    """Two open decisions with options; every box stays empty."""

    def play_shot(self):
        self.add(blueprint('Fig. 5  Teaching example. These limits are not a standard.'))
        self.play(FadeIn(title('Decisions for a person')), run_time=0.5)
        cards = []
        for n, y in ((1, 1.35), (2, -1.2)):
            box = panel(X1 - X0, 2.35, INK).move_to([0, y, 0])
            top = box.get_top()[1] - 0.48
            number = left_at(tag(f'D{n}', 30), X0 + 0.3, top)
            chip = status('needs a person').set_y(top).align_to([X1 - 0.3, 0, 0], RIGHT)
            cards.append((box, number, chip, top))
        cue(self, 1, 0.3)
        self.play(LaggedStart(*(FadeIn(VGroup(*c[:3])) for c in cards), lag_ratio=0.4), run_time=1.0)

        def option(letter, text, y):
            return VGroup(left_at(checkbox(), X0 + 0.35, y), left_at(label(letter, BODY, weight=BOLD), X0 + 1.1, y), left_at(label(text, BODY), X0 + 1.7, y))

        rows = [(2, 'Temperature limits', '−10 to 45 °C, limits included', 'Your own limits', 0.1, 0.72),
                (3, 'Main unit of the file', 'The unit most lines use; if equal, C', 'Always C', 0.42, 0.78)]
        for (s, name, a, b, ta, tb), (box, number, _, top) in zip(rows, cards):
            self.at(s)
            self.play(FadeIn(left_at(label(name, 34, weight=BOLD), number.get_right()[0] + 0.3, top)), run_time=0.4)
            cue(self, s, ta)
            self.play(FadeIn(option('A', a, top - 0.72)), run_time=0.5)
            cue(self, s, tb)
            self.play(FadeIn(option('B', b, top - 1.38)), run_time=0.5)


class S27(Shot):
    """The real template: what goes in, who does what, what comes out."""

    def play_shot(self):
        self.add(blueprint('Fig. 6  Quoted from AI App by lofophil, CC BY 4.0'))
        site = left_at(label('github.com/lofophil/software', 28, MUTED, MONO), X0, 3.2)
        path = left_at(label('workflow/templates/01_plan.md', 40, font=MONO, weight=BOLD), X0, 2.6)
        quote = para(['"Words such as fast, stable or easy need', 'a number or an observable result."'], 34, gap=0.36)
        paper = panel(X1 - X0, 1.75).move_to([0, -1.53, 0])
        left_at(quote, X0 + 0.35, -1.53)
        self.play(FadeIn(site), FadeIn(path), run_time=0.6)
        cue(self, 1, 0.4)
        self.play(FadeIn(paper), FadeIn(quote), run_time=0.7)

        # 2  input and work
        y = 0.55

        def step(name, lines, width, x, font):
            box = panel(width, 1.4, INK).move_to([x + width / 2, y, 0])
            text = para(lines, 28 if font == MONO else 32, font=font).move_to(box)
            head = level(label(name, SMALL, MUTED).align_to(box, LEFT), box.get_top()[1] + 0.3) if name else VGroup()
            return VGroup(box, text, head)

        given = step('Input', ['requirement_card.md'], 4.6, X0, MONO)
        work = step('', ['AI drafts,', 'you decide'], 3.0, -0.85, FONT)
        out = step('Output', ['plan.md', 'plan.json'], 3.1, X1 - 3.1, MONO)
        self.at(2)
        self.play(FadeIn(given), run_time=0.6)
        cue(self, 2, 0.5)
        self.play(GrowArrow(arrow(given[0], work[0])), FadeIn(work), run_time=0.7)

        # 3  output
        self.at(3)
        self.play(GrowArrow(arrow(work[0], out[0])), FadeIn(out[0]), FadeIn(out[2]), FadeIn(out[1][0]), run_time=0.7)
        cue(self, 3, 0.45)
        self.play(FadeIn(out[1][1]), run_time=0.5)
        cue(self, 3, 0.8)
        self.play(lock(target(quote[1], buff=0.12)))


class S29(Shot):
    """Checklist of the episode; the boxes are empty for the viewer."""

    def play_shot(self):
        self.add(blueprint('Fig. 7'))

        def row(text, y):
            return VGroup(left_at(checkbox(0.5), X0 + 0.1, y), left_at(label(text, 40), X0 + 1.0, y))

        ys = [2.1, 1.2, 0.3, -0.6]
        texts = ['Same verdict from two people', 'At most 12 criteria', 'Feature number + how to check', 'Every open decision has options']
        rows = [row(t, y) for t, y in zip(texts, ys)]
        words = label('If not: change the plan', 34, weight=BOLD)
        back = VGroup(panel(words.width + 0.7, 0.85, INK), level(words, 0))
        left_at(back, X0 + 0.1, -1.85)
        self.play(FadeIn(title('Checklist: plan')), FadeIn(rows[0]), run_time=0.5)
        cue(self, 1, 0.5)
        self.play(FadeIn(back), run_time=0.5)
        self.at(2)
        for r, share in zip(rows[1:], (0.08, 0.35, 0.72)):
            cue(self, 2, share)
            self.play(FadeIn(r, shift=DOWN * 0.15), run_time=0.5)


class S31(Shot):
    """Closing plate: the plan as two files."""

    def play_shot(self):
        self.add(blueprint())
        frame = panel(X1 - X0, 6.05, INK).move_to([0, 0.35, 0]).set_fill(opacity=0)

        def cell(text):
            t = label(text, SMALL)
            return VGroup(Rectangle(width=t.width + 0.5, height=0.66, stroke_color=INK, stroke_width=2), level(t, 0))

        block = VGroup(cell('Sheet 2  Plan'), cell('Station Log Checker')).arrange(RIGHT, buff=0).align_to(frame, DR)
        w, h = 6.0, 4.7
        papers = VGroup(*(sheet(w, h).move_to([s * (w / 2 + 0.15), 0.83, 0]) for s in (-1, 1)))
        top = papers.get_top()[1]
        names = VGroup(*(level(label(n, H2, font=MONO, weight=BOLD).align_to(p.get_left() + RIGHT * 0.4, LEFT), top - 0.55) for n, p in zip(('plan.md', 'plan.json'), papers)))
        rules = VGroup(*(Line([p.get_left()[0] + 0.4, top - 1.0, 0], [p.get_right()[0] - 0.4, top - 1.0, 0], stroke_color=LINE, stroke_width=2) for p in papers))

        def line(text, i, chip=False):
            g, y = VGroup(), top - 1.5 - 0.82 * i
            for p in papers:
                t = level(label(text, 36).align_to(p.get_left() + RIGHT * 0.4, LEFT), y)
                g.add(VGroup(t, status('needs a person', 24).set_y(y).align_to(p.get_right() + LEFT * 0.25, RIGHT)) if chip else t)
            return g

        self.play(FadeIn(frame), FadeIn(block), FadeIn(papers), FadeIn(names), FadeIn(rules), run_time=0.6)
        for i, (text, share) in enumerate((('F1–F5', 0.33), ('AC1–AC9', 0.55), ('How to check', 0.76))):
            cue(self, 1, share)
            self.play(FadeIn(line(text, i), shift=DOWN * 0.2), run_time=0.45)
        self.at(2)
        self.play(FadeIn(line('D1, D2', 3, chip=True), shift=DOWN * 0.2), run_time=0.6)
