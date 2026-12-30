from stage import *
from theme import *


# ------------------------------------------------ parts of this episode

QUESTION = ['After removing the effect of the new thermometer,', 'did the number of hot days per year',
            'at the Port Solvane station', 'increase from 1986 to 2025?']


def plain(text, size=BODY, color=INK, bold=False, **kw):
    """words() without ligatures, so that letters can be counted."""
    return words(text, size, color, bold, disable_ligatures=True, **kw)


def mono(text, size=28, color=INK, bold=False):
    return Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL)


def piece(text, phrase):
    """The letters of a phrase inside a plain() text (its spaces count as letters too)."""
    k = text.original_text.index(phrase)
    return VGroup(*(m for c, m in zip(phrase, text[k:k + len(phrase)]) if not c.isspace()))


def level(text, y):
    """Put a one-line text with its base line where theme.seat() would put it, also for plain()."""
    letters = [c for c in text.original_text if len(text.submobjects) == len(text.original_text) or not c.isspace()]
    for c, m in zip(letters, text.submobjects):
        if c.isalnum() and c not in 'gjpqyQJ':
            return text.shift(UP * (y - 0.0051 * text.font_size - m.get_bottom()[1]))
    return text.set_y(y)


def under(text, phrase, color=COOL, width=5, buff=0.09):
    """A line under a phrase; all phrases of one text line get the same height."""
    p = piece(text, phrase)
    y = text.get_bottom()[1] - buff
    return Line([p.get_left()[0], y, 0], [p.get_right()[0], y, 0], color=color, stroke_width=width)


def tagged(tag, text, corner, size=30):
    """Small panel heading: letter and title, left end at the corner."""
    row = VGroup(plain(tag, size, COOL, True), plain(text, size, INK, True)).arrange(RIGHT, buff=0.18)
    row.move_to([corner[0], corner[1], 0], aligned_edge=LEFT)
    for t in row:
        level(t, corner[1])
    return row


def left_at(mob, x, y):
    return mob.move_to([x, y, 0], aligned_edge=LEFT)


def sheet(target, color=COOL):
    """A tilted layer that unfolds into the panel `target` (a RoundedRectangle)."""
    x, y, w, h = target.get_x(), target.get_y(), target.width / 2, target.height / 2
    return Polygon([x - w * 0.62, y + h * 0.35, 0], [x + w * 0.92, y + h * 0.35, 0], [x + w * 0.62, y - h * 0.35, 0], [x - w * 0.92, y - h * 0.35, 0],
                   color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.14)


def folder(color=COOL, size=0.36):
    tab = Polygon([0, 0, 0], [0, 0.78, 0], [0.38, 0.78, 0], [0.48, 0.66, 0], [1, 0.66, 0], [1, 0, 0], color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.35)
    return tab.scale_to_fit_height(size)


def page(color=INK, size=0.42):
    p = Polygon([0, 0, 0], [0, 1, 0], [0.5, 1, 0], [0.75, 0.75, 0], [0.75, 0, 0], color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.12)
    rows = VGroup(*(Line([0.16, y, 0], [0.59, y, 0], color=color, stroke_width=2) for y in (0.55, 0.37, 0.19)))
    return VGroup(p, rows).scale_to_fit_height(size)


class Lesson(Shot):
    def on(self, n, part):
        """Wait until a part (0 to 1) of sentence n has been spoken."""
        a, b = self._line(n)[:2]
        self.until(a + part * (b - a))


# ------------------------------------------------ shots

class S02(Lesson):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, min(self.left(1) * 0.9, 3.1))
        head, city, source = scene
        channel = words('PL&RS', LABEL, MUTED, True).move_to([RIGHT_EDGE - 0.2, 3.32, 0], aligned_edge=RIGHT)
        self.play(FadeIn(channel), run_time=0.2)

        self.at(2)
        x = 4.35
        term_ = plain('Hot day =', BODY, COOL, True)
        text = plain('daily maximum\ntemperature\nat or above\na set limit', 25, line_spacing=0.9)
        later = plain('The limit is set\nin Episode 2', NOTE, MUTED, line_spacing=0.9)
        definition = VGroup(term_, text, later).arrange(DOWN, buff=0.28, aligned_edge=LEFT)
        left_at(definition, x, 0.35)
        self.play(city.animate.shift(LEFT * 1.3), source.animate.move_to([x, NOTE_Y, 0], aligned_edge=LEFT), run_time=0.6)
        lock = target_frame(city.station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.5), run_time=0.4)
        self.play(FadeIn(VGroup(term_, text), shift=LEFT * 0.2), run_time=0.4)
        self.play(FadeIn(later), run_time=0.3)


class S07(Lesson):
    def play_shot(self):
        self.add(backdrop())
        head = tagged('(a)', 'Broad topic', (-6.6, 3.28), 36)
        topic = plain('How does\nclimate change\naffect my city?', 34, line_spacing=1.0)
        card = box(4.0, 4.6, MUTED).move_to([-4.6, 0.35, 0])
        topic.move_to(card)
        x0, x1, top, step = -2.2, 6.6, 2.65, 1.15
        head2 = tagged('(b)', 'Four-part test', (x0, 3.28), 36)
        frame = box(x1 - x0, 4 * step, COOL, 0.05).move_to([(x0 + x1) / 2, top - 2 * step, 0])
        rules = VGroup(*(Line([x0, top - i * step, 0], [x1, top - i * step, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.6) for i in (1, 2, 3)))
        source = note('Source: GETTING_STARTED.md, lofophil/research')
        self.play(FadeIn(head), FadeIn(card), FadeIn(topic), FadeIn(source), run_time=0.5)
        self.play(FadeIn(head2), Create(frame), Create(rules), run_time=max(self.left(1) * 0.7, 0.6))

        rows = VGroup()
        for i, name in enumerate(['Place', 'Period', 'Comparison', 'What would prove it wrong']):
            rows.add(level(left_at(plain(name, 30, INK, True), x0 + 0.35, 0), top - (i + 0.5) * step))
        for i, part in enumerate((0.0, 0.2, 0.4, 0.68)):
            self.on(2, part)
            glow = Rectangle(width=x1 - x0, height=step, stroke_width=0, fill_color=COOL, fill_opacity=0.28).move_to([(x0 + x1) / 2, top - (i + 0.5) * step, 0])
            self.play(FadeIn(rows[i], shift=RIGHT * 0.2), FadeIn(glow), run_time=0.3)
            self.play(glow.animate.set_fill(opacity=0), run_time=0.3)
            self.remove(glow)

        self.at(3)
        beam = Line([-6.6, 2.65, 0], [-6.6, -1.95, 0], color=WARM, stroke_width=4)
        self.add(beam)
        self.play(beam.animate.move_to([4.4, 0.35, 0]), run_time=0.8, rate_func=linear)
        states = VGroup()
        for i in range(4):
            y = top - (i + 0.5) * step
            states.add(VGroup(mark('ring', WARM, 0.12).move_to([4.8, y, 0]), level(left_at(plain('missing', LABEL, WARM), 5.05, 0), y)))
        self.play(LaggedStart(*(FadeIn(s) for s in states), lag_ratio=0.4), FadeOut(beam), run_time=max(self.left(3), 0.8))


class S11(Lesson):
    def play_shot(self):
        self.add(backdrop())
        # 1-2 · the whole question, its parts underlined as they are read
        head, source = heading('(a)', 'Main question'), note()
        back = box(13.2, 5.15, COOL, 0.05).move_to([0, 0.2, 0])
        lay = sheet(back)
        self.play(FadeIn(lay, shift=UP * 0.4), FadeIn(head), FadeIn(source), run_time=0.6)
        self.play(Transform(lay, back), run_time=max(self.left(1), 0.5))
        lines = VGroup(*(level(left_at(plain(t, 35), -6.0, 0), 2.05 - 1.15 * i) for i, t in enumerate(QUESTION)))
        self.at(2)
        marks = VGroup()

        def label(line, phrase, name):
            rule = under(line, phrase)
            marks.add(VGroup(rule, plain(name, 24, COOL, True).next_to(rule, DOWN, buff=0.1).align_to(rule, RIGHT if name == 'Period' else LEFT)))
            return marks[-1]

        self.play(FadeIn(lines[0], shift=UP * 0.2), run_time=0.5)
        self.on(2, 0.38)
        self.play(FadeIn(lines[1], shift=UP * 0.2), run_time=0.4)
        self.play(FadeIn(label(lines[1], 'hot days per year', 'Comparison')), run_time=0.4)
        self.on(2, 0.58)
        self.play(FadeIn(lines[2], shift=UP * 0.2), run_time=0.3)
        self.play(FadeIn(label(lines[2], 'at the Port Solvane station', 'Place')), run_time=0.4)
        self.on(2, 0.70)
        self.play(FadeIn(lines[3], shift=UP * 0.2), run_time=0.3)
        self.play(FadeIn(label(lines[3], 'increase', 'Comparison')), run_time=0.3)
        self.on(2, 0.80)
        self.play(FadeIn(label(lines[3], 'from 1986 to 2025', 'Period')), run_time=0.4)

        # 3 · the question moves to the top; the two recording periods below
        self.at(3)
        small = VGroup(*(level(left_at(plain(t, 24), -5.95, 0), y) for t, y in
                         (('After removing the effect of the new thermometer, did the number of', 3.32), ('hot days per year at the Port Solvane station increase from 1986 to 2025?', 2.82))))
        tag = level(left_at(plain('(a)', 30, COOL, True), -6.6, 0), 3.32)
        top = VGroup(tag, small)
        back2 = box(13.2, 4.6, COOL, 0.05).move_to([0, 0.02, 0])
        head2 = tagged('(b)', 'Station record', (-6.3, 1.92))
        year = lambda v: -5.75 + (v - 1985.5) * 11.5 / 40
        axis = Line([year(1985.5), -1.35, 0], [year(2025.5), -1.35, 0], color=MUTED, stroke_width=2.5)
        shown = (1986, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025)
        ticks = VGroup(*(Line([year(v), -1.35, 0], [year(v), -1.45, 0], color=MUTED, stroke_width=2.5) for v in shown))
        dates = VGroup(*(words(str(v), NOTE, MUTED).move_to([year(v), -1.65, 0]) for v in shown))
        name = words('Year', LABEL).move_to([0, -2.03, 0])

        def bar(a, b, y, h, color):
            return Rectangle(width=year(b + 0.5) - year(a - 0.5), height=h, color=color, stroke_width=3, fill_color=color, fill_opacity=0.3).move_to([(year(a - 0.5) + year(b + 0.5)) / 2, y, 0])

        old, new = bar(1986, 2006, 0.25, 0.62, COOL), bar(2005, 2025, -0.6, 0.62, WARM)
        old_name = level(plain('Old thermometer, 1986–2006', LABEL), 0.25).set_x(year(1995))
        new_name = level(plain('New thermometer, 2005–2025', LABEL), -0.6).set_x(year(2016))
        self.play(FadeOut(VGroup(lines, marks, head)), Transform(lay, back2), FadeIn(top), run_time=0.7)
        self.play(FadeIn(VGroup(head2, axis, ticks, dates, name)), run_time=0.4)
        self.play(GrowFromEdge(old, LEFT), FadeIn(old_name), run_time=0.7)
        self.play(GrowFromEdge(new, LEFT), FadeIn(new_name), run_time=0.7)
        window = Rectangle(width=year(2006.5) - year(2004.5), height=2.35, color=INK, stroke_width=3, fill_color=INK, fill_opacity=0.10).move_to([year(2005.5), -0.17, 0])
        both = plain('Parallel period: both ran side by side', LABEL, INK, True).next_to(window, UP, buff=0.12)
        both.align_to([RIGHT_EDGE - 0.6, 0, 0], RIGHT)
        self.play(FadeIn(window), FadeIn(both), run_time=0.5)

        # 4-7 · the record folds up; the three sub-questions unfold
        self.at(4)
        back3 = box(13.2, 1.95, COOL, 0.05).move_to([0, 1.35, 0])
        head3 = tagged('(b)', 'Station record', (-6.35, 2.02), LABEL)
        old3, new3 = bar(1986, 2006, 1.50, 0.38, COOL), bar(2005, 2025, 1.06, 0.38, WARM)
        old3_name = level(plain('Old thermometer, 1986–2006', NOTE), 1.50).set_x(year(1995))
        new3_name = level(plain('New thermometer, 2005–2025', NOTE), 1.06).set_x(year(2016))
        window3 = Rectangle(width=window.width, height=0.98, color=INK, stroke_width=3, fill_color=INK, fill_opacity=0.10).move_to([year(2005.5), 1.28, 0])
        both3 = plain('Parallel period: both ran side by side', NOTE, INK).move_to([RIGHT_EDGE - 0.4, 2.02, 0], aligned_edge=RIGHT)
        ends = VGroup(*(words(str(v), NOTE, MUTED).move_to([year(v), 0.56, 0]) for v in (1986, 2005, 2025)))
        self.play(FadeOut(VGroup(head2, axis, ticks, dates, name, old_name, new_name, both)), Transform(lay, back3),
                  Transform(old, old3), Transform(new, new3), Transform(window, window3), run_time=0.6)
        back4 = box(13.2, 2.72, COOL, 0.05).move_to([0, -1.12, 0])
        lay4 = sheet(back4)
        head4 = tagged('(c)', 'Sub-questions', (-6.35, -0.08))
        self.play(FadeIn(VGroup(head3, old3_name, new3_name, both3, ends)), FadeIn(lay4, shift=UP * 0.3), run_time=0.4)
        self.play(Transform(lay4, back4), FadeIn(head4), run_time=0.5)
        asks = ['How far apart are the two thermometers in the parallel period?', 'How much does the correction change the trend?', 'Is there still an increase after the correction?']
        for i, t in enumerate(asks):
            self.at(5 + i)
            y = -0.64 - 0.5 * i
            row = VGroup(level(left_at(plain(f'Q{i + 1}', LABEL, COOL, True), -6.0, 0), y), level(left_at(plain(t, LABEL), -5.1, 0), y))
            self.play(FadeIn(row, shift=UP * 0.25), run_time=0.45)
            if i == 1:
                meaning = plain('Correction = removing the gap between the thermometers', NOTE, MUTED)
                self.play(FadeIn(level(left_at(meaning, -5.1, 0), -2.16)), run_time=0.4)


class S17(Lesson):
    ROWS = [('HY1', 'The new thermometer\nreads higher than\nthe old one', 'average gap (new − old)\nclearly below 0.2 °C', (-0.4, 0.8), 0.2, (0, 0.2), '°C'),
            ('HY2', 'Hot days still increase\nafter the correction', 'trend clearly below\n0 days per decade', (-1.2, 2), 0, (0,), 'days/decade'),
            ('HY3', 'The gap is larger\non hot days', 'extra gap on hot days\nclearly below 0.2 °C', (-0.4, 0.8), 0.2, (0, 0.2), '°C')]

    def ruler(self, y, ends, limit, ticks, unit):
        """Number axis with the decision line and the side that proves the hypothesis wrong. No result is drawn."""
        x0, x1 = 3.65, 6.6
        at = lambda v: x0 + (v - ends[0]) / (ends[1] - ends[0]) * (x1 - x0)
        base = y - 0.08
        zone = Rectangle(width=at(limit) - x0, height=0.5, stroke_width=0, fill_color=WARM, fill_opacity=0.28).move_to([(x0 + at(limit)) / 2, base + 0.25, 0])
        axis = Line([x0, base, 0], [x1, base, 0], color=MUTED, stroke_width=2.5)
        marks = VGroup(*(Line([at(v), base, 0], [at(v), base - 0.09, 0], color=MUTED, stroke_width=2.5) for v in ticks))
        text = VGroup(*(words(f'{v:g}', NOTE, INK if v == limit else MUTED).move_to([at(v), base - 0.28, 0]) for v in ticks))
        name = words(unit, 20, MUTED)
        name.move_to([x1 + 0.05, base - 0.28, 0], aligned_edge=RIGHT)
        wall = Line([at(limit), base, 0], [at(limit), base + 0.62, 0], color=INK, stroke_width=5)
        wrong = words('wrong', NOTE, WARM, True).move_to([(x0 + at(limit)) / 2, base + 0.25, 0])
        return VGroup(axis, marks, text, name, zone, wall, wrong)

    def play_shot(self):
        self.add(backdrop())
        top, step, xs = 2.85, 1.42, (-6.6, -1.2)
        heads = VGroup(level(left_at(plain('Hypothesis', BODY + 2, COOL, True), xs[0], 0), 3.28), level(left_at(plain('Proved wrong if', BODY + 2, WARM, True), xs[1], 0), 3.28))
        rules = VGroup(*(Line([-6.7, top - i * step, 0], [6.7, top - i * step, 0], color=MUTED, stroke_width=3 if i == 0 else 1.5, stroke_opacity=1 if i == 0 else 0.5) for i in range(4)))
        tags = VGroup(*(level(left_at(plain(r[0], BODY, COOL, True), xs[0], 0), top - (i + 0.5) * step) for i, r in enumerate(self.ROWS)))
        foot = VGroup(*(words(t, NOTE, MUTED).move_to([-6.6, y, 0], aligned_edge=LEFT) for t, y in
                        ((SIMULATED, NOTE_Y), ('HY = hypothesis. In the repository, H1 and H2 mean two human decisions.', -2.33))))
        self.play(FadeIn(heads), Create(rules), FadeIn(tags), FadeIn(foot), run_time=0.8)
        self.on(1, 0.45)
        lock = target_frame(heads[1], buff=0.13, arm=0.2)
        self.play(FadeIn(lock, scale=1.8), run_time=0.5)
        for i, (tag, claim, wrong, *axis) in enumerate(self.ROWS):
            y = top - (i + 0.5) * step
            self.at(2 + 2 * i)
            self.play(FadeIn(left_at(plain(claim, 28, line_spacing=0.45 if claim.count('\n') > 1 else 0.7), xs[0] + 1.0, y), shift=RIGHT * 0.2), Indicate(tags[i], color=INK, scale_factor=1.12), run_time=0.6)
            self.at(3 + 2 * i)
            cell = left_at(plain(wrong, 28, line_spacing=0.7), xs[1], y)
            self.play(FadeIn(cell, shift=RIGHT * 0.2), Transform(lock, target_frame(cell, buff=0.13, arm=0.2)), run_time=0.5)
            ruler = self.ruler(y, *axis)
            self.play(FadeIn(ruler[:4]), Create(ruler[5]), run_time=0.4)
            self.play(GrowFromEdge(ruler[4], RIGHT), FadeIn(ruler[6]), run_time=0.4)
            if i == 0:
                self.play(FadeIn(words('A gap under 0.2 °C is too small to count here. Our choice, not an official value.', NOTE, INK).move_to([-6.6, -1.94, 0], aligned_edge=LEFT)), run_time=0.4)


class S22(Lesson):
    PLACES = [('(a)', 'github.com/\nlofophil/research', 'github.com/lofophil/research'), ('(b)', 'github.com/\nlofophil/course', 'github.com/lofophil/course'), ('(c)', 'ozatlas.github.io', 'ozatlas.github.io')]

    def chip(self, tag, address, x, y):
        back = box(4.1, 1.15, COOL).move_to([x, y, 0])
        a = left_at(plain(tag, 30, COOL, True), x - 1.85, y)
        return VGroup(back, a, left_at(Text(address, font=MONO, font_size=22, color=INK, line_spacing=0.7), x - 1.15, y))

    def tree(self, rows):
        """rows: (indent, icon, text)"""
        out = VGroup()
        for i, (k, icon, text) in enumerate(rows):
            y = 0.35 - 0.8 * i
            pic = icon.move_to([-5.7 + 0.9 * k, y, 0])
            out.add(VGroup(pic, left_at(text, -5.35 + 0.9 * k, y)))
        links = VGroup()
        for i, (k, *_) in enumerate(rows):
            if k:
                j = max(n for n in range(i) if rows[n][0] < k)
                x = -5.7 + 0.9 * (k - 1)
                links.add(VMobject(color=MUTED, stroke_width=2.5).set_points_as_corners([[x, 0.35 - 0.8 * j - 0.26, 0], [x, 0.35 - 0.8 * i, 0], [x + 0.6, 0.35 - 0.8 * i, 0]]))
        return VGroup(out, links)

    def play_shot(self):
        self.add(backdrop())
        foot = VGroup(note('Redrawn diagram'), words('YouTube: PL&RS', NOTE, MUTED).move_to([RIGHT_EDGE - 0.2, NOTE_Y, 0], aligned_edge=RIGHT))
        arc = Arc(radius=15, start_angle=PI / 2 + 0.5, angle=-1.0, color=COOL, stroke_width=2.5).move_to([0, 0.55, 0])
        chips = VGroup(*(self.chip(t, a, x, y) for (t, a, _), x, y in zip(self.PLACES, (-4.55, 0, 4.55), (0.55, 1.2, 0.55))))
        for c in chips:
            c[0].set_fill(BACKGROUND, 1)
        self.play(Create(arc), FadeIn(foot), run_time=0.5)
        self.play(LaggedStart(*(FadeIn(c, scale=0.7) for c in chips), lag_ratio=0.35), run_time=0.9)

        def light(k):
            """Only the frame shows which card is open; the text of the others stays readable."""
            return [c[0].animate.set_stroke(COOL if i == k else MUTED, 5 if i == k else 1.5) for i, c in enumerate(chips)]

        panel = box(13.2, 4.45, COOL, 0.05).move_to([0, -0.12, 0])

        def title(k):
            tag, _, full = self.PLACES[k]
            return VGroup(plain(tag, 34, COOL, True), mono(full, 34, INK, True)).arrange(RIGHT, buff=0.3).move_to([-6.2, 1.5, 0], aligned_edge=LEFT)

        # (a) grows out of its card
        self.on(1, 0.5)
        rows = self.tree([(0, folder(), mono('AI_Workflow/06_AI_Paper/', 32)), (1, page(), mono('GETTING_STARTED.md', 32)), (1, folder(), mono('templates/', 32))])
        self.play(*(c.animate.move_to([c.get_x(), 3.0, 0]) for c in chips), FadeOut(arc), run_time=0.5)
        name = title(0)
        self.play(ReplacementTransform(chips[0][0].copy(), panel), FadeIn(name), *light(0), run_time=0.5)
        self.play(FadeIn(rows), run_time=0.4)

        self.at(2)
        def shine(row):
            return SurroundingRectangle(row, buff=0.14, color=WARM, stroke_width=4, corner_radius=0.08, fill_color=WARM, fill_opacity=0.16)
        ring = shine(rows[0][1])
        self.play(FadeIn(ring), run_time=0.4)
        self.on(2, 0.62)
        self.play(Transform(ring, shine(rows[0][2])), run_time=0.4)

        # (b)
        self.at(3)
        rows_b = self.tree([(0, folder(), mono('courses/', 32)), (1, folder(), mono('<course>/', 32, MUTED)), (2, page(), plain('handout', BODY)), (2, page(), plain('exercises', BODY))])
        rows_b.shift(UP * 0.25)
        name_b = title(1)
        self.play(FadeOut(VGroup(rows, ring, name)), *light(1), run_time=0.35)
        self.play(FadeIn(name_b), FadeIn(rows_b[0][:2]), FadeIn(rows_b[1][0]), run_time=0.4)
        self.on(3, 0.55)
        self.play(FadeIn(rows_b[0][2]), Create(rows_b[1][1]), run_time=0.4)
        self.on(3, 0.8)
        self.play(FadeIn(rows_b[0][3]), Create(rows_b[1][2]), run_time=0.4)

        # (c)
        self.at(4)
        name_c = title(2)
        self.play(FadeOut(VGroup(rows_b, name_b)), *light(2), run_time=0.35)
        self.play(FadeIn(name_c), run_time=0.3)
        icons = [VGroup(Line([-0.5, -0.4, 0], [0.55, -0.4, 0], color=COOL, stroke_width=4), Line([-0.5, -0.4, 0], [-0.5, 0.45, 0], color=COOL, stroke_width=4),
                        VMobject(color=COOL, stroke_width=4).set_points_as_corners([[-0.35, -0.2, 0], [-0.05, 0.1, 0], [0.15, -0.05, 0], [0.5, 0.4, 0]])),
                 VGroup(*(Square(0.36, color=COOL, stroke_width=4).move_to([a, b, 0]) for a in (-0.25, 0.25) for b in (-0.25, 0.25))),
                 VGroup(Circle(0.48, color=COOL, stroke_width=4), Polygon([-0.14, 0.22, 0], [-0.14, -0.22, 0], [0.25, 0, 0], color=COOL, fill_color=COOL, fill_opacity=1, stroke_width=0))]
        for i, (t, icon, part) in enumerate(zip(('Research', 'Tools', 'Courses'), icons, (0.42, 0.62, 0.82))):
            self.on(4, part)
            b = box(3.9, 2.35, COOL).move_to([-4.3 + 4.3 * i, -0.78, 0])
            col = VGroup(b, icon.move_to(b).shift(UP * 0.35), level(plain(t, 34, INK, True).move_to(b), -1.45))
            self.play(FadeIn(col, shift=UP * 0.2), run_time=0.4)


class S23(Lesson):
    def play_shot(self):
        self.add(backdrop())
        parts, line = ['projects/', '05_C_Factor/', 'README.md'], VGroup()
        full = mono(''.join(parts), 32, INK, True)
        full.move_to([-6.1, 3.25, 0], aligned_edge=LEFT)
        k = 0
        for t in parts:
            line.add(full[k:k + len(t)])
            k += len(t)
        bar = box(8.2, 0.75, COOL).move_to([-6.6, 3.25, 0], aligned_edge=LEFT)
        rights = VGroup(note('View only. All rights reserved.'), words('Waiting for human acceptance. Not published.', NOTE, MUTED).move_to([RIGHT_EDGE - 0.2, NOTE_Y, 0], aligned_edge=RIGHT))
        for t in rights:
            t.set_color(INK)
        translated = words('Translated from Chinese', LABEL, MUTED).move_to([RIGHT_EDGE - 0.2, 3.25, 0], aligned_edge=RIGHT)
        self.play(FadeIn(bar), FadeIn(rights), run_time=0.4)
        for i, t in enumerate(line):
            self.on(1, 0.18 + 0.2 * i)
            self.play(FadeIn(t, shift=RIGHT * 0.25), run_time=0.4)
        sheet_ = box(13.2, 4.95, MUTED, 0.06).move_to([0, 0.15, 0])
        self.play(GrowFromEdge(sheet_, UP), FadeIn(translated), run_time=0.4)

        self.at(2)
        head = plain('Hypothesis 3', 36, COOL, True).move_to([-6.2, 2.05, 0], aligned_edge=LEFT)
        claim = plain('A change in resolution changes\nthe area and location of\nhigh-erosion zones.', 28, line_spacing=1.1)
        claim.move_to([-6.2, 1.45, 0], aligned_edge=UL)
        meaning = plain('Resolution = the ground size\nof one map cell', LABEL, MUTED, line_spacing=0.9).move_to([-6.2, -1.6, 0], aligned_edge=LEFT)
        reject = plain('Rejected if the change is\nno larger than the difference\nbetween the old and new\nversions of the reference data.', 28, line_spacing=1.1)
        reject.move_to([0.65, 1.45, 0], aligned_edge=UL).set_opacity(0.5)
        self.play(FadeIn(head), FadeIn(claim), run_time=0.5)
        self.play(FadeIn(meaning), FadeIn(reject), run_time=0.5)

        self.at(3)
        beam = Line([-6.45, 2.45, 0], [-6.45, -2.15, 0], color=WARM, stroke_width=5)
        self.add(beam)
        self.play(beam.animate.move_to([0.3, 0.15, 0]), run_time=0.9, rate_func=rate_functions.ease_out_quad)
        self.play(reject.animate.set_opacity(1), piece(reject, 'Rejected if').animate.set_color(WARM).set_opacity(1), run_time=0.4)


class S29(Lesson):
    def play_shot(self):
        self.add(backdrop())
        title = heading('Plate 1.', 'question_card.md')
        # (a) the filled card
        card = box(8.0, 4.05, COOL, 0.05).move_to([-6.7, 0.875, 0], aligned_edge=LEFT)
        head_a = tagged('(a)', 'Question card', (-6.5, 2.66), LABEL)
        kw = dict(line_spacing=0.45)
        ask = plain('After removing the effect of the new\nthermometer, did the number of hot\ndays per year at the Port Solvane\nstation increase from 1986 to 2025?', NOTE, **kw)
        subs = plain('Q1 How far apart?\nQ2 How much does the trend change?\nQ3 Still an increase?', NOTE, **kw)
        wrong = plain('HY1 gap clearly below 0.2 °C\nHY2 trend clearly below 0 days/decade\nHY3 extra gap clearly below 0.2 °C', NOTE, **kw)
        names = [plain('Main\nquestion', NOTE, COOL, True, **kw), plain('Q1–Q3', NOTE, COOL, True), plain('HY1–HY3 +\nproved\nwrong if', NOTE, COOL, True, **kw)]
        rows = VGroup(*(VGroup(left_at(n, -6.5, y), left_at(t, -4.6, y)) for n, t, y in zip(names, (ask, subs, wrong), (1.66, 0.42, -0.64))))
        # (b) the three checks
        x = 1.9
        check = box(4.8, 4.05, COOL, 0.05).move_to([x, 0.875, 0], aligned_edge=LEFT)
        head_b = tagged('(b)', 'Checklist', (x + 0.2, 2.66), LABEL)
        items = VGroup()
        for t, y in zip(('Place, period and\ncomparison named', 'Three sub-questions\nor fewer', 'Every hypothesis\nhas a result that\nwould prove it wrong'), (1.72, 0.6, -0.52)):
            items.add(VGroup(Square(0.4, color=MUTED, stroke_width=3).move_to([x + 0.42, y, 0]), left_at(plain(t, 24, line_spacing=0.5), x + 0.8, y)))
        # (c) the step
        head_c = tagged('(c)', 'This step', (-6.5, -1.42), 24)
        steps = VGroup()
        for t in ('Input:\na broad topic', 'Who: you propose,\nAI rewords, you choose', 'Output:\nquestion_card.md', 'If not passed:\nrewrite the question'):
            text = plain(t, NOTE, line_spacing=0.4)
            steps.add(VGroup(box(text.width + 0.3, 0.78, COOL), text))
        steps.arrange(RIGHT, buff=0.4).move_to([0, -2.03, 0])
        links = VGroup(*(Arrow(a.get_right(), b.get_left(), buff=0.05, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.45) for a, b in zip(steps, steps[1:])))
        foot = VGroup(note('Course worksheet, not in the research repository. It feeds plan.md, sections 1 and 4.'),
                      words(SIMULATED, NOTE, MUTED).move_to([RIGHT_EDGE - 0.1, 3.3, 0], aligned_edge=RIGHT))
        self.play(FadeIn(VGroup(title, card, head_a, rows, check, head_b, items, foot)), run_time=0.4)
        self.play(FadeIn(VGroup(head_c, steps, links)), run_time=0.3)

        # 1-3 · one part of the card and one check at a time
        lock = None
        for i in range(3):
            self.at(i + 1, 0.5 if i == 0 else 0)
            goal = target_frame(rows[i], buff=0.06, arm=0.2)
            if lock is None:
                lock = goal
                self.play(FadeIn(lock, scale=1.3), items[i][1].animate.set_color(WARM), run_time=0.35)
            else:
                self.play(Transform(lock, goal), items[i - 1][1].animate.set_color(INK), items[i][1].animate.set_color(WARM), run_time=0.4)
            if i == 0:
                spots = VGroup(*(Line(q.get_corner(DL) + DOWN * 0.04, q.get_corner(DR) + DOWN * 0.04, color=WARM, stroke_width=3)
                                 for q in (piece(ask, t) for t in ('Port Solvane', 'increase', '1986 to 2025'))))
                self.play(LaggedStart(*(Create(q) for q in spots), lag_ratio=0.5), run_time=0.7)
            self.on(i + 1, 0.72)
            self.play(Create(tick(True, 0.3).move_to(items[i][0])), run_time=0.35)

        # 4 · not passed: back to the main question
        self.at(4)
        self.play(FadeOut(lock), items[2][1].animate.set_color(INK), run_time=0.25)
        last = steps[3]
        back = VMobject(color=WARM, stroke_width=5).set_points_as_corners([[last.get_x(), last.get_top()[1], 0], [last.get_x(), -1.4, 0], [1.68, -1.4, 0], [1.68, 1.66, 0], [1.55, 1.66, 0]])
        tip = Triangle(color=WARM, fill_opacity=1, stroke_width=0).rotate(PI / 2).scale_to_fit_height(0.26).move_to([1.45, 1.66, 0])
        self.play(last[0].animate.set_stroke(WARM, 5).set_fill(WARM, 0.25), run_time=0.35)
        self.play(Create(back), run_time=0.8)
        self.play(FadeIn(tip), Indicate(names[0], color=WARM, scale_factor=1.1), run_time=0.5)
