from stage import *
from theme import *

# ------------------------------------------------ parts of this episode

SITE = 'ozatlas.github.io'
MENU = (1600, 8, 2340, 92)          # menu of every page of the website, in screenshot pixels
ITEMS = dict(research=(1726, 30, 1820, 72), software=(1850, 30, 1908, 72), courses=(1939, 30, 2023, 72), news=(2054, 30, 2114, 72))


def corner(field):
    """Icon and name of the field at the top left."""
    b = badge(field, 44, 0.85)
    return b.move_to([LEFT_EDGE + 0.3 + b.width / 2, TOP_EDGE - 0.65, 0])


def address_bar():
    label = code(SITE, 32)
    bar = RoundedRectangle(width=12, height=0.68, corner_radius=0.3, color=SOFT, stroke_width=2, fill_color=PANEL, fill_opacity=1)
    label.move_to(bar.get_left() + RIGHT * (0.4 + label.width / 2))
    return VGroup(bar, label).move_to([0, 3.25, 0])


def source():
    t = words('Source: OzAtlas, own website', 22, SOFT)
    return t.move_to([6.0 - t.width / 2, -2.72, 0])


def rim(picture):
    """Thin edge, so that a dark screenshot stands out from the dark background."""
    return Rectangle(width=picture.width, height=picture.height, color=SOFT, stroke_width=2).move_to(picture)


def menu(name, y):
    p = page(asset(f'ep01/{name}.png'), MENU, 12).move_to([0, y, 0])
    return p, rim(p)


def dashed_step(text, width, height=1.05, size=30, color=INK):
    box = RoundedRectangle(width=width, height=height, corner_radius=0.14, color=PANEL, stroke_width=0, fill_color=PANEL, fill_opacity=1)
    edge = DashedVMobject(RoundedRectangle(width=width, height=height, corner_radius=0.14, color=color, stroke_width=4), num_dashes=46)
    return VGroup(box, edge, words(text, size).move_to(box))


# ------------------------------------------------ boards

class S07(Shot):
    """Two names: the channel and the website."""

    def play_shot(self):
        title = heading('Two names')
        boxes = VGroup(*(RoundedRectangle(width=6.1, height=3.7, corner_radius=0.18, color=SOFT, stroke_width=3, fill_color=PANEL, fill_opacity=1) for _ in range(2)))
        boxes.arrange(RIGHT, buff=0.6).move_to(UP * 0.2)

        def inside(box, name, what, where):
            return VGroup(words(name, 68, bold=True), words(what, 36, SOFT), code(where, 32)).arrange(DOWN, buff=0.42).move_to(box)
        channel = inside(boxes[0], 'PL&RS', 'YouTube channel', 'youtube.com/@Phil_RS')
        website = inside(boxes[1], 'OzAtlas', 'Website', SITE)
        self.play(FadeIn(title), LaggedStart(*(FadeIn(b, shift=UP * 0.2) for b in boxes), lag_ratio=0.3), run_time=0.9)
        self.at(2)
        self.play(FadeIn(channel[0], shift=UP * 0.15), boxes[0].animate.set_stroke(INK, 5), run_time=0.5)
        self.at(2, after=1.1)
        self.play(FadeIn(channel[1:], shift=UP * 0.15), run_time=0.5)
        self.at(3)
        self.play(FadeIn(website[0], shift=UP * 0.15), boxes[1].animate.set_stroke(INK, 5), boxes[0].animate.set_stroke(SOFT, 3), run_time=0.5)
        self.at(3, after=0.7)
        self.play(FadeIn(website[1:], shift=UP * 0.15), run_time=0.5)
        self.at(3, after=1.6)
        self.play(boxes[1].animate.set_stroke(SOFT, 3), run_time=0.3)


class S13(Shot):
    """Research: from a question to a draft that can be checked."""

    def play_shot(self):
        c = tint('research')
        top = corner('research')
        question, draft = step('Question', 3.2, 1.3, 36), step('Paper draft you can check', 7.2, 1.3, 36)
        VGroup(question, draft).arrange(RIGHT, buff=1.4).move_to(UP * 1.25)
        arrow = link(question, draft, c)
        label = stamp('No paper accepted yet', 32).next_to(draft, DOWN, buff=0.35)
        small = VGroup(step('Steps', 2.6, 1.0, 34), step('Templates', 3.0, 1.0, 34)).arrange(RIGHT, buff=0.5)
        where = words('Public on GitHub', 34, c, bold=True)
        row = VGroup(small, where).arrange(RIGHT, buff=0.7).move_to(DOWN * 1.95)
        self.play(FadeIn(top), FadeIn(question, shift=UP * 0.2), run_time=0.7)
        self.at(1, after=1.2)
        self.play(GrowArrow(arrow), FadeIn(draft, shift=RIGHT * 0.2), run_time=0.8)
        self.at(1, after=2.4)
        self.play(FadeIn(label), run_time=0.5)
        self.at(2)
        self.play(FadeIn(small[0], shift=UP * 0.2), run_time=0.4)
        self.play(FadeIn(where), run_time=0.5)
        self.at(2, after=1.4)
        self.play(FadeIn(small[1], shift=UP * 0.2), run_time=0.5)


class S17(Shot):
    """Software: from an idea to a tested tool, and where to get it."""

    def play_shot(self):
        c = tint('software')
        top = corner('software')
        idea, tool = step('Idea', 2.8, 1.3, 36), step('Tested Windows tool', 5.8, 1.3, 36)
        VGroup(idea, tool).arrange(RIGHT, buff=1.8).move_to(UP * 1.0)
        arrow = link(idea, tool, c)
        free = words('Free to download', 40, bold=True).move_to(DOWN * 0.75)
        where = VGroup(words('OzAtlas', 44), words('→', 44, SOFT), words('Tools', 44, bold=True)).arrange(RIGHT, buff=0.6).move_to(DOWN * 2.0)
        box = RoundedRectangle(width=where[2].width + 0.6, height=1.0, corner_radius=0.12, color=c, stroke_width=6).move_to(where[2])
        self.play(FadeIn(top), FadeIn(idea, shift=UP * 0.2), run_time=0.7)
        self.at(1, after=1.0)
        self.play(GrowArrow(arrow), FadeIn(tool, shift=RIGHT * 0.2), run_time=0.8)
        self.at(2)
        self.play(FadeIn(free, shift=UP * 0.2), run_time=0.5)
        self.at(2, after=1.5)
        self.play(FadeIn(where, shift=UP * 0.2), run_time=0.5)
        self.play(Create(box), where[2].animate.set_color(c), run_time=0.5)


class S20(Shot):
    """News: three questions about every event; the last answer is only a possibility."""

    def play_shot(self):
        c = tint('news')
        top = corner('news')
        big = badge('news', 72, 1.7).move_to(UP * 0.5)
        what, why = step('What happened', 4.2, 1.5, 34), step('Why', 2.2, 1.5, 34)
        lead = dashed_step('Where it may lead', 4.8, 1.5, 34)
        VGroup(what, why, lead).arrange(RIGHT, buff=0.85).move_to(UP * 0.55)
        first, second = link(what, why, c), link(why, lead, c)
        tongues = VGroup(*(VGroup(RoundedRectangle(width=2.9, height=0.95, corner_radius=0.45, color=c, stroke_width=4), words(t, 36)) for t in ('English', 'Chinese'))).arrange(RIGHT, buff=0.6).move_to(DOWN * 1.75)
        tongues[1][1].align_to(tongues[0][1], UP)      # both words on one line
        self.play(FadeIn(big, scale=0.9), run_time=0.6)
        self.at(1, after=1.5)
        self.play(ReplacementTransform(big, top), run_time=0.6)
        self.play(FadeIn(what, shift=UP * 0.2), run_time=0.4)
        self.at(1, after=3.0)
        self.play(GrowArrow(first), FadeIn(why, shift=UP * 0.2), run_time=0.4)
        self.at(1, after=3.6)
        self.play(GrowArrow(second), FadeIn(lead, shift=UP * 0.2), run_time=0.5)
        self.at(2)
        self.play(LaggedStart(*(FadeIn(t, shift=UP * 0.2) for t in tongues), lag_ratio=0.7), run_time=self.left(2) * 0.8)


class S22(Shot):
    """Courses now, micro videos next; where today's short videos come from."""

    def play_shot(self):
        y, pink = tint('courses'), tint('micro')
        left = corner('courses')
        parts = VGroup(*(step(t, 4.6, 1.05, 36) for t in ('Video lessons', 'Handouts', 'Exercises'))).arrange(DOWN, buff=0.35)
        parts.move_to([LEFT_EDGE + 0.3 + 2.3, 0.1, 0])
        wall = Line([-0.9, 3.5, 0], [-0.9, -2.7, 0], color=SOFT, stroke_width=2)
        right = badge('micro', 44, 0.85)
        right.move_to([-0.2 + right.width / 2, left.get_y(), 0])
        soon = stamp('Coming next', 34)
        soon.move_to([-0.2 + soon.width / 2, 1.75, 0])
        now = step('Short videos now', 4.6, 1.05, 36).move_to([3.1, -2.1, 0])
        book, globe = icon('courses', 0.8).move_to([1.7, -0.05, 0]), icon('news', 0.85).move_to([4.5, -0.05, 0])
        arrows = [Arrow(i.get_bottom(), [x, now.get_top()[1], 0], buff=0.12, color=k, stroke_width=6, tip_length=0.22, max_stroke_width_to_length_ratio=20, max_tip_length_to_length_ratio=0.5) for i, x, k in ((book, 1.7, y), (globe, 4.5, tint('news')))]
        self.play(FadeIn(left), run_time=0.6)
        for n, after in enumerate((1.6, 2.7, 3.5)):
            self.at(1, after=after)
            self.play(FadeIn(parts[n], shift=UP * 0.2), run_time=0.4)
        self.at(2)
        self.play(Create(wall), FadeIn(right), run_time=0.5)
        self.at(2, after=0.9)
        self.play(FadeIn(soon), run_time=0.4)
        self.at(3)
        self.play(FadeIn(now, shift=UP * 0.2), run_time=0.5)
        self.at(3, after=1.2)
        self.play(FadeIn(book), GrowArrow(arrows[0]), run_time=0.45)
        self.at(3, after=1.8)
        self.play(FadeIn(globe), GrowArrow(arrows[1]), run_time=0.45)


class S26(Shot):
    """The whole process, the two decisions of a person, and the separate way of the news."""

    def play_shot(self):
        green = tint('news')
        title = heading('How we check it')
        question, plan, make, check, publish = steps = VGroup(*(step(t) for t in ('Question', 'Plan', 'Make', 'Check', 'Publish')))
        steps.arrange(RIGHT, buff=0.65).move_to(UP * 0.56)
        links = [link(a, b) for a, b in zip(steps[:-1], steps[1:])]
        approve, accept = gate('Person approves', links[1], 0.75), gate('Person accepts', links[3], 0.75)
        fields = VGroup(words('Research', NOTE, tint('research')), words('·', NOTE), words('Software', NOTE, tint('software')), words('·', NOTE), words('Courses', NOTE, tint('courses')))
        fields.arrange(RIGHT, buff=0.14).move_to([links[1].get_center()[0] - 0.2, -0.44, 0])
        base = check.get_bottom()[1]
        checks = VGroup(words('Programs', 28), words('Separate AI', 28)).arrange(DOWN, buff=0.17, aligned_edge=LEFT)
        checks.move_to([check.get_right()[0] - 0.36 - checks.width / 2, base - 0.2 - checks.height / 2, 0])

        # the way of the news: below the second decision, from Check to Publish
        x0, x1, low = check.get_right()[0] - 0.14, publish.get_x(), -1.97
        way = VMobject(color=green, stroke_width=7).set_points_as_corners([[x0, base, 0], [x0, low, 0], [x1, low, 0], [x1, base - 0.2, 0]])
        tip = Triangle(color=green, fill_opacity=1, stroke_width=0).scale_to_fit_width(0.3).move_to([x1, base - 0.17, 0])
        text = VGroup(words('News: automatic', NOTE, green, bold=True), words('if every check passes', NOTE, green)).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
        text.move_to([6.75 - text.width / 2, low - 0.14 - text.height / 2, 0])
        sign = icon('news', 0.85).move_to([(x0 + x1) / 2, -1.0, 0])

        # a problem: the news waits for a person
        label = words('Waits for a person', NOTE, BACKGROUND, bold=True)
        plate = RoundedRectangle(width=label.width + 0.4, height=0.56, corner_radius=0.12, color=INK, fill_opacity=1, stroke_width=0)
        plate.move_to([0.75 - plate.width / 2, low, 0])
        wait = VGroup(plate, label.move_to(plate), person().next_to(plate, LEFT, buff=0.18))
        side = DashedLine([x0, low, 0], [plate.get_right()[0] + 0.3, low, 0], color=green, stroke_width=6, dash_length=0.14)
        side_tip = Triangle(color=green, fill_opacity=1, stroke_width=0).rotate(PI / 2).scale_to_fit_height(0.3).move_to([plate.get_right()[0] + 0.2, low, 0])
        problem = words('Problem found', NOTE).move_to([(x0 + plate.get_right()[0]) / 2 + 0.05, low + 0.33, 0])

        self.play(FadeIn(title), FadeIn(question, shift=UP * 0.2), run_time=0.7)
        self.at(1, after=1.3)
        self.play(GrowArrow(links[0]), FadeIn(plan, shift=UP * 0.2), run_time=0.7)
        self.at(2)
        self.play(FadeIn(fields), GrowArrow(links[1]), run_time=0.7)
        self.at(2, after=1.8)
        self.play(FadeIn(approve, shift=DOWN * 0.3), run_time=0.7)
        self.at(3)
        self.play(FadeIn(make, shift=UP * 0.2), run_time=0.5)
        self.at(3, after=1.2)
        self.play(GrowArrow(links[2]), FadeIn(check, shift=UP * 0.2), run_time=0.5)
        self.play(FadeIn(checks[0], shift=DOWN * 0.15), run_time=0.4)
        self.at(3, after=2.3)
        self.play(FadeIn(checks[1], shift=DOWN * 0.15), run_time=0.4)
        self.at(4)
        self.play(GrowArrow(links[3]), FadeIn(accept, shift=DOWN * 0.3), run_time=0.7)
        self.at(4, after=1.6)
        self.play(FadeIn(publish, shift=UP * 0.2), run_time=0.5)
        self.at(5)
        self.play(FadeIn(sign), run_time=0.4)
        self.at(5, after=1.2)
        self.play(Create(way), run_time=1.2)
        self.play(FadeIn(tip), FadeIn(text), run_time=0.5)
        self.at(6)
        self.play(Create(side), FadeIn(problem), run_time=0.5)
        self.play(FadeIn(side_tip), FadeIn(wait, shift=LEFT * 0.2), run_time=0.5)


class S31(Shot):
    """Website, part 1: Research, Tools, and a limit that is written on the page."""

    def play_shot(self):
        bar, note = address_bar(), source()
        m, edge = menu('site_research', 1.6)
        box = target(m, ITEMS['research'], tint('research'))
        self.play(FadeIn(bar), FadeIn(note), FadeIn(m), FadeIn(edge), run_time=0.5)
        self.play(Create(box), run_time=0.5)

        project = page(asset('ep01/site_research.png'), (74, 1120, 614, 1436), 7.6).move_to([0, 0.1, 0])
        rim_1 = rim(project)
        box_1 = target(project, (98, 1198, 588, 1266), tint('research'))
        self.at(1, after=1.7)
        self.play(FadeOut(m), FadeOut(edge), FadeOut(box), FadeIn(project), FadeIn(rim_1), run_time=0.4)
        self.play(Create(box_1), run_time=0.5)

        self.at(2, after=-0.15)
        m, edge = menu('site_tools', 1.6)
        box = target(m, ITEMS['software'], tint('software'))
        self.play(FadeOut(project), FadeOut(rim_1), FadeOut(box_1), FadeIn(m), FadeIn(edge), FadeIn(box), run_time=0.35)
        button = page(asset('ep01/site_tools.png'), (1226, 1818, 1600, 1910), 7).move_to([0, -0.75, 0])
        rim_2 = rim(button)
        box_2 = target(button, (1388, 1838, 1543, 1893), tint('software'), 0.08)
        self.at(2, after=0.7)
        self.play(FadeIn(button), FadeIn(rim_2), run_time=0.3)
        self.play(Create(box_2), run_time=0.35)

        self.at(3)
        name = page(asset('ep01/site_tools.png'), (1230, 1166, 1740, 1272), 7).move_to([-2.5, 1.85, 0])
        text = page(asset('ep01/site_tools.png'), (1232, 1402, 1724, 1520), 12).move_to([0, -0.8, 0])
        k, corner_ = text.width / (1724 - 1232), text.get_corner(UL)

        def at(x, y):
            return corner_ + RIGHT * (x - 1232) * k + DOWN * (y - 1402) * k
        # from "Live speech" in the first line to "equipment." in the last
        around = Polygon(at(1330, 1405), at(1716, 1405), at(1716, 1481), at(1364, 1481), at(1364, 1517), at(1236, 1517), at(1236, 1442), at(1330, 1442), color=tint('software'), stroke_width=7)
        self.play(*(FadeOut(x) for x in (m, edge, box, button, rim_2, box_2)), FadeIn(name), FadeIn(text), run_time=0.4)
        self.at(3, after=1.3)
        self.play(Create(around), run_time=1.0)


class S33(Shot):
    """Website, part 2: Courses, News, and the GitHub page."""

    def play_shot(self):
        bar, note = address_bar(), source()
        m, edge = menu('site_courses', 1.6)
        box = target(m, ITEMS['courses'], tint('courses'))
        line = page(asset('ep01/site_courses.png'), (62, 386, 598, 440), 12).move_to([0, -0.7, 0])
        edge_2 = rim(line)
        self.play(FadeIn(bar), FadeIn(note), FadeIn(m), FadeIn(edge), run_time=0.5)
        self.play(Create(box), run_time=0.5)
        self.at(1, after=1.3)
        self.play(FadeIn(line, shift=UP * 0.2), FadeIn(edge_2, shift=UP * 0.2), run_time=0.5)

        self.at(2, after=-0.28)
        self.play(FadeOut(line), FadeOut(edge_2), Transform(box, target(m, ITEMS['news'], tint('news'))), run_time=0.35)

        daily = page(asset('ep01/site_news_list_hidden.png'), (0, 0, 888, 784), 6.1).move_to([-2.95, 0.05, 0])
        edge_3 = rim(daily)
        box_3 = target(daily, (24, 22, 290, 48), tint('news'), 0.07)
        day = page(asset('ep01/site_news_list_hidden.png'), (14, 18, 300, 52), 5.5).move_to([3.19, 1.2, 0])
        edge_4 = Rectangle(width=day.width + 0.12, height=day.height + 0.12, color=tint('news'), stroke_width=5).move_to(day)
        zoom = VMobject(color=tint('news'), stroke_width=4).set_points_as_corners([box_3.get_right(), [3.19, box_3.get_y(), 0], edge_4.get_top()])
        self.at(2, after=0.5)
        self.play(*(FadeOut(x) for x in (m, edge, box)), FadeIn(daily), FadeIn(edge_3), run_time=0.3)
        self.play(FadeIn(box_3), Create(zoom), FadeIn(day), FadeIn(edge_4), run_time=0.35)

        self.at(3, after=0.35)
        place = code('github.com/lofophil', 60).move_to(UP * 0.7)
        what = words('Code and templates', 44, SOFT).move_to(DOWN * 0.6)
        self.play(*(FadeOut(x) for x in (daily, edge_3, box_3, zoom, day, edge_4, bar, note)), run_time=0.3)
        self.play(FadeIn(place, shift=UP * 0.2), FadeIn(what, shift=UP * 0.2), run_time=0.4)


class S37(Shot):
    """Last screen: the three places to go."""

    def play_shot(self):
        cards = VGroup(
            card('Full videos', 'YouTube: PL&RS', 'youtube.com/@Phil_RS', height=1.8),
            card('Short videos', 'YouTube Shorts · TikTok', more='Instagram · Facebook · X', height=1.8),
            card('Software, handouts', 'OzAtlas', SITE, height=1.8)).arrange(DOWN, buff=0.3).move_to(UP * 0.42)
        self.play(FadeIn(cards, shift=UP * 0.15), run_time=0.6)
        for n in (1, 2, 3):
            self.at(n, after=0.6 if n == 1 else 0)
            others = [cards[n - 2][0].animate.set_stroke(SOFT, 3)] if n > 1 else []
            self.play(cards[n - 1][0].animate.set_stroke(INK, 8), *others, run_time=0.4)
        self.at(3, after=2.3)
        self.play(*(c[0].animate.set_stroke(INK, 5) for c in cards), run_time=0.4)
