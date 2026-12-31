from stage import *
from theme import *

LEFT_SIDE = LEFT_EDGE + 0.35


# ------------------------------------------------ parts of this episode

def put(mob, x, y):
    """Left edge at x, middle at y; the capitals of a one-line text stand at y."""
    mob.align_to([x, 0, 0], LEFT)
    return level(mob, y) if isinstance(mob, Text) else mob.set_y(y)


def lines(texts, x, y, size=SMALL, color=INK, font=FONT, weight=NORMAL):
    """Lines of text below each other; the first one stands at y."""
    return VGroup(*(put(label(t, size, color, font, weight), x, y - i * (size / 100 + 0.17)) for i, t in enumerate(texts)))


def number(n, size=BODY):
    t = label(str(n), size, weight=BOLD)
    return VGroup(Circle(radius=size / 100 + 0.04, stroke_color=INK, stroke_width=2.5, fill_color=PANEL, fill_opacity=1), level(t, 0))


def count(n, kind, size=SMALL, large=H1):
    """A large count in front of its status."""
    chip = status(kind, size)
    return VGroup(level(label(str(n), large, STATUS[kind], weight=BOLD).next_to(chip, LEFT, buff=0.2), chip.get_y()), chip)


def paper(width=1.3, height=1.6, color=INK, stroke=2.5):
    """A file with a folded corner."""
    c, w, h = 0.3, width / 2, height / 2
    return VGroup(Polygon([-w, h, 0], [w - c, h, 0], [w, h - c, 0], [w, -h, 0], [-w, -h, 0], stroke_color=color, stroke_width=stroke, fill_color=PANEL, fill_opacity=1),
                  VMobject(stroke_color=color, stroke_width=stroke).set_points_as_corners([[w - c, h, 0], [w - c, h - c, 0], [w, h - c, 0]]))


def data_file():
    """A file whose content is a grid of small cells; result[1][i] is one cell."""
    cells = VGroup(*(Square(0.2, stroke_color=LINE, stroke_width=1.5, fill_color=LINE, fill_opacity=0.35) for _ in range(16))).arrange_in_grid(4, 4, buff=0.07)
    return VGroup(paper(), cells.move_to(DOWN * 0.15))


def fingerprint(seed, radius=0.72):
    """Schematic fingerprint: broken rings; another seed gives other gaps."""
    rng, g = np.random.default_rng(seed), VGroup()
    for i in range(1, 6):
        r, a = radius * i / 5, rng.uniform(0, TAU)
        for part in rng.dirichlet([3, 3, 3]) * TAU:
            g.add(Arc(radius=r, start_angle=a, angle=max(part - 0.42 / i ** 0.6, 0.12), stroke_color=INK, stroke_width=4.5))
            a += part
    return g


def folder(name, x, y, size=BODY):
    icon = VGroup(Rectangle(width=0.44, height=0.3, stroke_color=INK, stroke_width=2.5), Line([-0.22, 0.21, 0], [0, 0.21, 0], stroke_color=INK, stroke_width=2.5))
    return VGroup(put(icon, x, y), put(label(name, size, font=MONO, weight=BOLD), x + 0.66, y))


# ------------------------------------------------ shots

class S06(Shot):
    """Three things to look for before anything is published."""

    def play_shot(self):
        self.add(blueprint('Fig. 1'), title('Before you publish'))
        key = VGroup(Circle(radius=0.2), Line([0.2, 0, 0], [0.8, 0, 0]), Line([0.6, 0, 0], [0.6, -0.17, 0]), Line([0.78, 0, 0], [0.78, -0.17, 0]))
        card = VGroup(Rectangle(width=0.95, height=0.66), Circle(radius=0.1).move_to([-0.24, 0.1, 0]), Arc(radius=0.17, start_angle=0, angle=PI).move_to([-0.24, -0.13, 0]), Line([0.08, 0.1, 0], [0.34, 0.1, 0]), Line([0.08, -0.1, 0], [0.34, -0.1, 0]))
        deed = VGroup(Rectangle(width=0.6, height=0.8), Line([-0.17, 0.2, 0], [0.17, 0.2, 0]), Line([-0.17, 0.03, 0], [0.17, 0.03, 0]), Circle(radius=0.1).move_to([0.1, -0.2, 0]))
        rows = VGroup()
        for i, (name, icon) in enumerate((('Keys and passwords', key), ('Personal information', card), ('Third-party licences', deed))):
            y = 1.72 - 1.62 * i
            box = panel(12.9, 1.42).move_to([0, y, 0])
            icon.set_stroke(LINE, 3).move_to([5.45, y, 0])
            rows.add(VGroup(box, put(label(str(i + 1), H1, LINE, weight=BOLD), -5.95, y), put(label(name, H2, LINE, weight=BOLD), -5.0, y), icon))
        self.add(rows)

        def light(row):
            return [row[0].animate.set_stroke(INK, 4), row[1].animate.set_color(INK), row[2].animate.set_color(INK), row[3].animate.set_stroke(INK, 4)]

        self.at(1)
        self.play(*light(rows[0]), run_time=0.5)
        self.at(2)
        self.play(*light(rows[1]), run_time=0.5)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.28)
        detail = put(label('names, e-mail addresses, folder paths', SMALL + 2), -5.0, rows[1][0].get_y() - 0.34)
        self.play(rows[1][2].animate.shift(UP * 0.26), FadeIn(detail), run_time=0.5)
        self.at(3)
        self.play(*light(rows[2]), run_time=0.5)


class S10(Shot):
    """One feature traced to its result, then all nine criteria."""

    def play_shot(self):
        self.add(blueprint('Fig. 2  Illustration. Teaching example, simulated data'), put(label('summary.md', H2, font=MONO, weight=BOLD), LEFT_SIDE, TOP_EDGE - 0.62))
        y, xs = 2.05, (LEFT_SIDE, -1.6, 3.0)
        tags = [put(tag(t, BODY), x, y) for t, x in zip(('F2', 'AC3', 'AT3-02'), xs)]
        notes = [lines(['Find missing and', 'repeated dates'], xs[0], y - 0.72, 28), lines(['Every repeated', 'date is listed'], xs[1], y - 0.72, 28)]
        joins = [Line(a.get_right() + RIGHT * 0.12, b.get_left() + LEFT * 0.12, stroke_color=LINE, stroke_width=4) for a, b in zip(tags, tags[1:])]

        self.at(1)
        self.play(FadeIn(tags[0]), FadeIn(notes[0]), run_time=0.3)
        self.at(2)
        self.play(FadeIn(joins[0]), FadeIn(tags[1]), FadeIn(notes[1]), run_time=0.3)
        a, b, _ = self.lines[1]
        self.at(2, after=(b - a) * 0.66)
        self.play(FadeIn(joins[1]), FadeIn(tags[2]), run_time=0.3)

        def build(n, kind, y):
            t = put(label(f'Build {n}:', 28), xs[2], y)
            return VGroup(t, status(kind).next_to(t, RIGHT, buff=0.25).set_y(y))

        self.at(3)
        self.play(FadeIn(build(2, 'fail', y - 0.85)), run_time=0.3)
        a, b, _ = self.lines[2]
        self.at(3, after=(b - a) * 0.55)
        self.play(FadeIn(build(3, 'pass', y - 1.67)), run_time=0.3)

        self.at(4)
        low = -1.3
        rule = Line([LEFT_SIDE, -0.3, 0], [6.45, -0.3, 0], stroke_color=LINE, stroke_width=2)
        counts = VGroup(count(5, 'pass', BODY), count(0, 'fail', BODY), count(4, 'not verified', BODY)).arrange(RIGHT, buff=0.55).set_y(low).align_to([6.3, 0, 0], RIGHT)
        self.play(FadeIn(rule), FadeIn(put(label('9 criteria', BODY, weight=BOLD), LEFT_SIDE, low)), run_time=0.25)
        a, b, _ = self.lines[3]
        for part, c in zip((0.14, 0.42, 0.64), counts):
            self.at(4, after=(b - a) * part)
            self.play(FadeIn(c), run_time=0.3)
        self.play(lock(target(counts[2], INK, buff=0.16)))


class S16(Shot):
    """The written decision, with everything that is still open."""

    def play_shot(self):
        sheet = panel(12.9, 5.15, INK).move_to([0, 0.02, 0])
        self.add(blueprint('Fig. 3  Teaching example. These 5 cases belong to the 4 criteria not verified'), title('Gate 2 decision: accept, for teaching only'), sheet)
        x = -5.95
        first, second, third, last = (put(label(t, 34, weight=BOLD), x, y) for t, y in (
            ('Released as a teaching example.', 2.08), ('No case failed.', 1.42), ('Five cases are open and listed.', 0.76), ('Do them yourself before you use it for real work.', -2.02)))

        def cases(kind, ids, y):
            chip = put(status(kind), x + 0.5, y)
            return VGroup(chip, put(label(ids, 28, font=MONO), x + 4.6, y))

        self.at(1)
        self.play(Write(first), run_time=self.left(1))
        self.at(2)
        self.play(Write(second), run_time=self.left(2))
        self.at(3)
        self.play(Write(third), run_time=0.6)
        self.play(FadeIn(cases('not verified', 'AT1-03, AT6-02, AT8-05', 0.04)), run_time=0.3)
        self.play(FadeIn(cases('needs a person', 'AT6-03, AT9-02', -0.7)), run_time=0.3)
        self.play(FadeIn(put(label('not done: separate code review', 28), x + 0.5, -1.34)), run_time=0.3)
        self.at(4)
        self.play(Write(last), run_time=0.9)
        self.play(lock(target(last, buff=0.13)))


class S18(Shot):
    """A checksum: another file gives another fingerprint; the same fingerprint means the same file."""

    def play_shot(self):
        self.add(blueprint('Fig. 4  Teaching example'))
        top, low = 2.05, -1.0

        # 1  file -> fingerprint -> 64 characters
        name = put(label('log-checker-1.0.0.zip', SMALL, font=MONO), LEFT_SIDE, top - 1.25)
        source = put(data_file(), LEFT_SIDE, top)
        mark = fingerprint(8).move_to([-2.85, top, 0])
        sums = code(['08e7280ec464b682ae5f3e45e1052b9f', 'b8f65d7daea1c774a174b874ab1546f4'], size=SMALL, numbered=False, head='SHA256SUMS.txt')
        sums.shift(RIGHT * (6.45 - sums.get_right()[0]) + UP * (top - sums.frame.get_y()))
        joins = [arrow(source, mark, color=LINE), arrow(mark, sums.frame, color=LINE)]
        self.at(1)
        self.play(FadeIn(source), FadeIn(name), run_time=0.5)
        a, b, _ = self.lines[0]
        self.at(1, after=(b - a) * 0.3)
        self.play(FadeIn(joins[0]), Create(mark), run_time=0.9)
        self.play(FadeIn(joins[1]), FadeIn(sums), run_time=0.6)

        # 2  a copy with one other cell has another fingerprint
        self.at(2)
        changed = source.copy().set_y(low)
        self.play(TransformFromCopy(source, changed), run_time=0.6)
        spot = target(changed[1][6], buff=0.06, arm=0.1)
        self.play(changed[1][6].animate.set_fill(INK, 1).set_stroke(INK), lock(spot), run_time=0.5)
        other = fingerprint(23).move_to([mark.get_x(), low, 0])
        join = arrow(changed, other, color=LINE)
        self.play(FadeIn(join), Create(other), run_time=0.8)

        # 3  what the user runs
        self.at(3)
        self.play(FadeOut(VGroup(changed, spot, join, other)), run_time=0.3)
        run = code(['Get-FileHash log-checker-1.0.0.zip'], size=28, numbered=False, head='PowerShell')
        run.shift(RIGHT * (LEFT_SIDE - run.get_left()[0]) + UP * (low - 0.05 - run.frame.get_y()))
        self.play(FadeIn(run), FadeIn(put(label('Capital or small letters: no difference', SMALL, MUTED), LEFT_SIDE, low - 0.95)), run_time=0.5)

        # 4  the two fingerprints meet
        self.at(4)
        room = (run.get_right()[0] + 6.45) / 2
        ours, theirs = (mark.copy().scale(0.8).move_to([room + d, low + 0.12, 0]) for d in (0.95, -0.95))
        same = level(label('Match = same file', BODY, weight=BOLD).set_x(room), low - 0.95)
        self.play(TransformFromCopy(mark, ours), FadeIn(theirs, shift=RIGHT * 1.2), run_time=0.8)
        self.play(FadeIn(same), lock(target(VGroup(ours, theirs), buff=0.14)), run_time=0.5)


class S23(Shot):
    """Subtitle Display: released, repaired, and still not verified in seven cases."""

    def play_shot(self):
        self.add(blueprint("Fig. 5  Redrawn example. Counts from the project's records"))
        self.at(1)
        self.play(FadeIn(put(label('github.com/lofophil/software', SMALL, MUTED, MONO), LEFT_SIDE, 3.2)), run_time=0.3)
        self.play(FadeIn(put(label('subtitle-display/CHANGELOG.md', BODY, font=MONO, weight=BOLD), LEFT_SIDE, 2.66)), run_time=0.3)

        y, xs = 1.9, (LEFT_SIDE, -3.1, 0.95, 4.35)
        axis = Line([LEFT_SIDE, y, 0], [6.45, y, 0], stroke_color=LINE, stroke_width=4)
        words = (['1.3.0', 'released'], ['Real use:', 'no captions with', 'direct reading on'], ['Back to', 'development'], ['1.3.1', 'released'])
        for i, (x, w) in enumerate(zip(xs, words)):
            self.at(i + 2)
            dot = Dot([x + 0.14, y, 0], radius=0.14, color=INK)
            texts = lines(w, x, y - 0.52, 30, weight=BOLD if i in (0, 3) else NORMAL)
            self.play(*([FadeIn(axis)] if i == 0 else []), FadeIn(dot), FadeIn(texts), run_time=0.3)

        self.at(6)
        head = put(label('After the revision: 114 cases', BODY, weight=BOLD), LEFT_SIDE, -0.42)
        counts = VGroup(*(count(n, k, 22, 40) for n, k in ((93, 'pass'), (0, 'fail'), (7, 'not verified'), (14, 'needs a person')))).arrange(RIGHT, buff=0.36)
        counts.set_y(-1.24).align_to([LEFT_SIDE, 0, 0], LEFT)
        quote = put(label('"live speech is untested"', BODY), LEFT_SIDE, -2.06)
        self.play(FadeIn(Line([LEFT_SIDE, 0.05, 0], [6.45, 0.05, 0], stroke_color=LINE, stroke_width=2)), FadeIn(head), FadeIn(counts), FadeIn(quote), run_time=0.3)
        self.at(6, after=0.8)
        self.play(lock(target(counts[2], buff=0.13)))


class S25(Shot):
    """Five steps from a reported problem to a new release."""

    def play_shot(self):
        self.add(blueprint('Fig. 6'), title('After a reported problem'))
        steps = VGroup()
        for i, t in enumerate(('Reproduce it', 'Add a test case', 'Develop on a copy', 'Build, test, review', 'New version number + changelog')):
            y = 2.15 - 0.98 * i
            steps.add(VGroup(put(panel(8.7, 0.8), LEFT_SIDE, y), put(number(i + 1, 28), LEFT_SIDE + 0.2, y), put(label(t, BODY), LEFT_SIDE + 1.15, y)))

        self.at(1)
        self.play(FadeIn(steps[0], shift=DOWN * 0.3), run_time=0.5)
        a, b, _ = self.lines[0]
        self.at(1, after=(b - a) * 0.6)
        self.play(FadeIn(steps[1], shift=DOWN * 0.3), run_time=0.5)
        self.at(2)
        self.play(FadeIn(steps[2], shift=DOWN * 0.3), run_time=0.5)
        self.at(3)
        self.play(FadeIn(steps[3], shift=DOWN * 0.3), run_time=0.5)
        self.at(4)
        self.play(FadeIn(steps[4], shift=DOWN * 0.3), run_time=0.5)
        new = VGroup(panel(3.2, 0.8, INK), level(label('New release', 34, weight=BOLD), 0)).move_to([4.85, steps[4][0].get_y(), 0])
        link = arrow(steps[4][0], new[0])
        self.play(FadeIn(link), FadeIn(new), run_time=0.5)
        a, b, _ = self.lines[3]
        self.at(4, after=(b - a) * 0.6)
        old = VGroup(paper(1.1, 1.35, MUTED), lines(['Keep the', 'old download'], 0, 0, 30)).arrange(DOWN, buff=0.25).move_to([4.85, 0.35, 0])
        for t in old[1]:
            t.set_x(4.85)
        self.play(FadeIn(old, shift=DOWN * 0.3), run_time=0.5)


class S27(Shot):
    """What is in the software repository."""

    def play_shot(self):
        self.add(blueprint('Fig. 7  Redrawn'))
        x, inner = LEFT_SIDE, LEFT_SIDE + 0.66
        self.at(1)
        head = put(label('github.com/lofophil/software', H2, font=MONO, weight=BOLD), x, TOP_EDGE - 0.62)
        self.play(FadeIn(head), run_time=0.5)

        self.at(2)
        guide = VGroup(folder('workflow/', x, 2.2), put(label('guide + 9 task templates', BODY), inner, 1.62), put(label('CC BY 4.0: credit AI App by lofophil', 24, MUTED), inner, 1.12))
        self.play(unfold(guide), run_time=1.4)

        self.at(3)
        apps = VGroup(folder('omnideck/', x, 0.34), folder('subtitle-display/', x, -0.32))
        edge = apps.get_right()[0] + 0.3
        brace = VMobject(stroke_color=LINE, stroke_width=3).set_points_as_corners([[edge, 0.54, 0], [edge + 0.2, 0.54, 0], [edge + 0.2, -0.52, 0], [edge, -0.52, 0]])
        self.play(unfold(VGroup(*apps, VGroup(brace, put(label('source code', BODY), edge + 0.45, 0.01)))), run_time=1.4)

        self.at(4)
        box = put(panel(6.5, 1.4, INK), x, -1.65)
        out = VGroup(box, put(label('Releases', BODY, weight=BOLD), x + 0.3, -1.35), put(label('installers + SHA256SUMS.txt', 28), x + 0.3, -1.93))
        self.play(FadeIn(out, shift=DOWN * 0.3), run_time=0.6)
        self.at(4, after=1.6)
        note = lines(['Not digitally signed:', 'Windows may show an', 'unknown publisher'], 1.15, -1.65 + 0.46, 28)
        self.play(FadeIn(Line([box.get_right()[0], -1.65, 0], [0.95, -1.65, 0], stroke_color=LINE, stroke_width=3)), FadeIn(note, shift=DOWN * 0.3), run_time=0.6)


class S30(Shot):
    """The course repository, the channel and the website."""

    def play_shot(self):
        self.add(blueprint('Fig. 8  Redrawn'))
        address = put(label('github.com/lofophil/course', H2, font=MONO, weight=BOLD), LEFT_SIDE, TOP_EDGE - 0.62)
        content = put(label('handouts, exercises, subtitles, scripts', BODY), LEFT_SIDE, 2.4)
        video = put(label('YouTube: PL&RS', H2, weight=BOLD), LEFT_SIDE, 1.45)
        self.at(1)
        self.play(FadeIn(address), run_time=0.5)
        a, b, _ = self.lines[0]
        self.at(1, after=(b - a) * 0.42)
        self.play(FadeIn(content), run_time=0.5)
        self.at(2)
        self.play(FadeIn(video), run_time=0.5)

        self.at(3)
        site = put(label('ozatlas.github.io', H2, font=MONO, weight=BOLD), LEFT_SIDE, 0.28)
        both = level(label('English and Chinese', 28, MUTED).align_to([6.45, 0, 0], RIGHT), 0.28)
        boxes = VGroup()
        for i, (name, what) in enumerate((('Tools', ['free Windows', 'programs']), ('Courses', ['video courses']), ('Research', ['projects and', 'their progress']))):
            left = LEFT_SIDE + i * 4.42
            boxes.add(VGroup(put(panel(4.06, 2.0), left, -1.4), put(label(name, H2, LINE, weight=BOLD), left + 0.3, -0.85), lines(what, left + 0.3, -1.48, 30, LINE)))
        rule = Line([LEFT_SIDE, 0.88, 0], [6.45, 0.88, 0], stroke_color=LINE, stroke_width=2)
        self.play(*(t.animate.set_color(LINE) for t in (address, content, video)), FadeIn(rule), FadeIn(site), FadeIn(both), run_time=0.5)
        self.play(LaggedStart(*(FadeIn(m, shift=DOWN * 0.3) for m in boxes), lag_ratio=0.35), run_time=1.2)

        def light(box):
            return [box[0].animate.set_stroke(INK, 5), box[1].animate.set_color(INK), box[2].animate.set_color(INK)]

        self.at(4)
        self.play(*light(boxes[0]), run_time=0.5)
        a, b, _ = self.lines[3]
        self.at(4, after=(b - a) * 0.48)
        self.play(*light(boxes[1]), run_time=0.5)
        self.at(5)
        self.play(*light(boxes[2]), run_time=0.5)


class S31(Shot):
    """Plate 8: input, three roles, output, and the way back."""

    def play_shot(self):
        self.add(blueprint(), title('Step 8  Accept and release'))
        plate_name = VGroup(Rectangle(width=1.75, height=0.6, stroke_color=INK, stroke_width=2), level(label('Plate 8', SMALL, weight=BOLD), 0)).move_to([5.575, -2.55, 0])
        self.add(plate_name)

        # 1  what goes in
        self.at(1)
        box = put(panel(2.55, 2.5, INK), LEFT_SIDE, 1.25)
        x = box.get_x()
        pile = VGroup(*(paper(0.72, 0.9).shift([0.14 * i, -0.1 * i, 0]) for i in range(3))).move_to([x, 1.8, 0])
        into = lines(['In: files from', 'steps 1 to 7'], 0, 0.85, SMALL)
        for t in into:
            t.set_x(x)
        self.play(FadeIn(VGroup(box, pile, into), shift=DOWN * 0.3), run_time=0.6)

        # 2  who does what, and what comes out
        left, wide = -3.5, 5.0

        def role(texts, y, height):
            b = put(panel(wide, height, INK), left, y)
            top = y + (len(texts) - 1) * 0.215
            return VGroup(b, *(put(label(t, SMALL), left + 0.25, top - i * 0.43) for i, t in enumerate(texts)))

        ai = role(['AI: writes the manual'], 2.15, 0.7)
        program = role(['Program: calculates', 'the checksum'], 1.1, 1.1)
        person = role(['Person: accepts or returns', 'Check: use it for its', 'real purpose'], -0.35, 1.5)
        a, b, _ = self.lines[1]
        self.at(2)
        self.play(FadeIn(ai, shift=DOWN * 0.3), run_time=0.5)
        self.at(2, after=(b - a) * 0.36)
        self.play(FadeIn(program, shift=DOWN * 0.3), run_time=0.5)
        self.at(2, after=(b - a) * 0.72)
        self.play(FadeIn(person, shift=DOWN * 0.3), run_time=0.5)

        rx = 1.85
        sheet = put(panel(4.6, 4.6, INK), rx, 0.2)
        heads = lines(['Out (files named', 'in the templates):'], rx + 0.25, 2.12, SMALL, weight=BOLD)
        names = VGroup(*(put(label(n, SMALL, font=MONO), rx + 0.25, 1.2 - 0.44 * i) for i, n in enumerate(('manual.md', 'README.md', 'CHANGELOG.md', 'summary.md', 'SHA256SUMS.txt'))))
        cut = Line([rx, -1.0, 0], [rx + 4.6, -1.0, 0], stroke_color=LINE, stroke_width=2)
        pack = VGroup(put(label('Package:', SMALL, weight=BOLD), rx + 0.25, -1.3), put(label('log-checker-1.0.0.zip', SMALL, font=MONO), rx + 0.25, -1.75))
        self.play(FadeIn(sheet), FadeIn(heads), LaggedStart(*(FadeIn(m, shift=DOWN * 0.3) for m in (*names, VGroup(cut, pack))), lag_ratio=0.2), run_time=1.0)

        # 3  the way back
        self.at(3)
        px, bottom = person.get_x(), person[0].get_bottom()[1]
        pen = dict(stroke_color=INK, stroke_width=4)
        back = VGroup(Line([px, bottom, 0], [px, -1.45, 0], **pen), Line([px, -1.45, 0], [x, -1.45, 0], **pen),
                      Arrow([x, -1.45, 0], [x, box.get_bottom()[1], 0], buff=0.05, color=INK, stroke_width=4, tip_length=0.2, max_tip_length_to_length_ratio=0.35))
        self.play(LaggedStart(*(Create(m) for m in back), lag_ratio=0.8), run_time=1.0)
        self.play(FadeIn(put(label('If not: name the step', SMALL, weight=BOLD), x + 0.2, -1.8)), run_time=0.4)
        self.play(FadeIn(put(label('Templates: 08_docs.md, 09_release.md', SMALL, MUTED), LEFT_SIDE, -2.55)), run_time=0.4)
