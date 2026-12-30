from stage import *
from theme import *


# ------------------------------------------------ parts used only in this episode

def at_left(mob, x, y, size=None):
    """One line of text (or a row) with its left end at x and its capitals centred on y."""
    mob.move_to([x, y, 0], aligned_edge=LEFT)
    return seat(mob, y, size) if isinstance(mob, Text) else mob


def mono(text, size=LABEL, color=INK, bold=False):
    return Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL)


def pieces(texts, x, y, size=LABEL, color=INK, buff=0.28, bold=False):
    """a | b | c on one line, each part on its own so that it can appear or be framed alone. Odd items are the bars."""
    row = VGroup()
    for i, t in enumerate(texts):
        if i:
            row.add(words('|', size, MUTED))
        row.add(words(t, size, color, bold))
    row.arrange(RIGHT, buff=buff).move_to([x, y, 0], aligned_edge=LEFT)
    for t in row:
        if t.original_text != '|':
            seat(t, y)
        else:
            t.set_y(y)
    return row


def footer():
    """Left: what is on the screen is real. Right, small and grey: the simulated project of the course. On from the first frame to the last."""
    y = -2.64
    real = seat(words('Real NOAA source', LABEL, COOL, True).move_to([-6.4, y, 0], aligned_edge=LEFT), y)
    plate = Rectangle(width=real.width + 0.4, height=0.5, color=COOL, stroke_width=2, fill_color=COOL, fill_opacity=0.14).move_to([-6.6, y, 0], aligned_edge=LEFT)
    row = VGroup(words('Port Solvane', 20, MUTED, True), words(SIMULATED, 20, MUTED)).arrange(RIGHT, buff=0.25).move_to([6.6, y, 0], aligned_edge=RIGHT)
    for t in row:
        seat(t, y)
    return VGroup(plate, real, row)


def panel(x0, x1, y0, y1, color=COOL, fill=0.07):
    return box(x1 - x0, y1 - y0, color, fill).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def sheet(height=1.0, color=COOL, rows=3):
    """A small page with a folded corner."""
    w, h, k = height * 0.76, height, height * 0.22
    page = Polygon([0, 0, 0], [w, 0, 0], [w, h - k, 0], [w - k, h, 0], [0, h, 0], color=color, stroke_width=3, fill_color=color, fill_opacity=0.12)
    fold = VMobject(color=color, stroke_width=3).set_points_as_corners([[w - k, h, 0], [w - k, h - k, 0], [w, h - k, 0]])
    text = VGroup(*(Line([w * 0.18, h * (0.62 - i * 0.18), 0], [w * (0.82 if i % 2 == 0 else 0.62), h * (0.62 - i * 0.18), 0], color=MUTED, stroke_width=3) for i in range(rows)))
    return VGroup(page, fold, text).move_to(ORIGIN)


# ------------------------------------------------ 1 · Can we share it?

class S02(Shot):
    def play_shot(self):
        self.add(backdrop())
        scene = earth_zoom(self, max(self.left(1) * 0.92, 1.8), '(a)', 'Port Solvane')
        head, city, source = scene
        sim = plate_label(SIMULATED, NOTE, INK)
        x, y, w, h = city.box
        sim.move_to([x + w - 0.12, y + h - 0.36, 0], aligned_edge=RIGHT)
        self.play(FadeIn(sim), run_time=0.2)

        # 2 · two open questions in the free space on the right
        self.at(2, -0.15)
        title = at_left(words('(b) Before sharing', 26, COOL, True), 3.5, 1.15)
        one = at_left(words('Which version?', 28), 3.7, 0.2)
        two = at_left(words('May we share it?', 28), 3.7, -0.95)
        lock = target_frame(one, buff=0.2)
        self.play(Group(city, sim).animate.scale(0.92).move_to([-6.7, 0.25, 0], aligned_edge=LEFT), FadeIn(title), FadeIn(one), run_time=0.45)
        self.play(FadeIn(lock, scale=1.4), run_time=0.3)
        self.at(2, 0.95)
        self.play(FadeIn(two), Transform(lock, target_frame(two, buff=0.2)), run_time=0.4)


# ------------------------------------------------ 2 · Follow the link back to the source

class S05(Shot):
    def play_shot(self):
        self.add(backdrop(), footer())
        head = heading('(a)', 'Real source check  |  Daily station records')
        area = panel(-6.6, 6.6, -2.1, 2.75)
        xs, ys = (-6.1, -5.5, -4.9), (2.1, 1.1, 0.1)
        names = ('National Oceanic and Atmospheric Administration (NOAA)',
                 'National Centers for Environmental Information (NCEI)',
                 'Global Historical Climatology Network daily (GHCN-Daily)')
        rows = [at_left(words(t, 28), x, y) for t, x, y in zip(names, xs, ys)]
        elbow = lambda x, y, y0: VMobject(color=MUTED, stroke_width=3).set_points_as_corners([[x, y0 - 0.32, 0], [x, y, 0], [x + 0.32, y, 0]])
        joints = [elbow(xs[0] + 0.15, ys[1], ys[0]), elbow(xs[1] + 0.15, ys[2], ys[1])]
        self.play(FadeIn(area), FadeIn(head), FadeIn(rows[0], shift=RIGHT * 0.2), run_time=0.6)
        self.at(1, 1.6)
        self.play(Create(joints[0]), FadeIn(rows[1], shift=RIGHT * 0.2), run_time=0.5)

        # 2 · the product
        self.at(2)
        self.play(Create(joints[1]), FadeIn(rows[2], shift=RIGHT * 0.2), VGroup(rows[0], rows[1]).animate.set_color(MUTED), run_time=0.6)

        # 3 · where the version is
        self.at(3)
        link = at_left(words('Updates → version number', BODY, INK, True), -4.1, -1.15)
        down = elbow(xs[2] + 0.15, -1.15, ys[2])
        self.play(Create(down), FadeIn(link, shift=RIGHT * 0.2), run_time=0.5)
        lock = target_frame(link, buff=0.24)
        self.play(FadeIn(lock, scale=1.4), run_time=0.4)

        # 4 · the file that was really downloaded
        self.at(4, -0.15)
        head2 = heading('(b)', 'Version file only')
        icon = sheet(1.2, rows=1).move_to([-5.75, 1.75, 0])
        url = at_left(fit(mono('https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-version.txt', 30), 10.9), -4.95, 1.75)
        facts = pieces(['Downloaded 2026-12-28','270 bytes', 'No sign-in'], -4.95, 0.75, BODY)
        self.play(FadeOut(VGroup(*rows, *joints, down, link, lock, head)), FadeIn(head2), FadeIn(icon), FadeIn(url), run_time=0.5)
        self.play(FadeIn(facts, shift=UP * 0.15), run_time=0.4)

        # 5 · the number of that day
        self.at(5)
        version = mono('3.35-upd-2026122618', 54, INK, True).move_to([0, -0.72, 0])
        self.play(Write(version), run_time=0.9)
        started = seat(words('Update started 2026-12-26, 18:00 UTC', 24).move_to([0, -1.7, 0]), -1.7)      # upd-yyyymmddhh, UTC
        self.play(FadeIn(target_frame(version, buff=0.32), scale=1.3), FadeIn(started), run_time=0.4)


class S07(Shot):
    def play_shot(self):
        self.add(backdrop())
        head = heading('(a)', 'NCEI  |  Inventory')
        left, right = -6.6, 6.6
        area = panel(left, right, 0.75, 2.8)
        cols = dict(id=-6.25, item=-3.85, first=2.75, last=4.75)
        y = 2.35
        sid = at_left(words('Station ID', LABEL, INK, True), cols['id'], y)
        plus = words('+', LABEL, MUTED).move_to([-4.2, y, 0])
        item = VGroup(at_left(words('TMAX', LABEL, INK, True), cols['item'], y))
        item.add(at_left(words('(daily maximum temperature)', 22), item[0].get_right()[0] + 0.18, y))
        years = VGroup(at_left(words('First year', LABEL, INK, True), cols['first'], y), at_left(words('Last year', LABEL, INK, True), cols['last'], y))
        rule = Line([left + 0.25, 2.0, 0], [right - 0.25, 2.0, 0], color=MUTED, stroke_width=2.5)
        blank = VGroup()                                                    # rows of a list, without any station data
        for k, yy in enumerate((1.72, 1.4, 1.08)):
            for c, w in ((cols['id'], 1.5), (cols['item'], 0.9), (cols['first'], 0.8), (cols['last'], 0.8)):
                blank.add(RoundedRectangle(width=w, height=0.13, corner_radius=0.06, stroke_width=0, fill_color=MUTED, fill_opacity=0.45).move_to([c, yy, 0], aligned_edge=LEFT))
        self.play(FadeIn(head), FadeIn(area), FadeIn(sid), FadeIn(plus), FadeIn(item), FadeIn(years), Create(rule), run_time=0.5)
        self.play(LaggedStart(*(FadeIn(b) for b in blank), lag_ratio=0.08), run_time=0.7)

        # the plan that the years are compared with
        plan = panel(0.9, right, -2.35, -0.35, MUTED, 0.10)
        plan_text = VGroup(words('(b) Port Solvane  |  Planned period', 22, INK, True).move_to([3.75, -0.7, 0]),
                           words('1986–2025', TITLE, INK, True).move_to([3.75, -1.34, 0]),
                           words(SIMULATED, NOTE, MUTED).move_to([3.75, -1.98, 0]))
        self.play(FadeIn(plan), FadeIn(plan_text), run_time=0.5)

        # 2 · station first, then the measured item
        self.at(2)
        lock = target_frame(sid, buff=0.14, arm=0.2)
        self.play(FadeIn(lock, scale=1.4), run_time=0.35)
        self.at(2, 1.1)
        self.play(Transform(lock, target_frame(item, buff=0.14, arm=0.2)), VGroup(blank[5], blank[4]).animate.set_fill(COOL, 1), run_time=0.45)

        # 3 · years against the plan
        self.at(3)
        link = DoubleArrow([4.55, 0.72, 0], [4.55, -0.32, 0], buff=0.04, color=WARM, stroke_width=5, tip_length=0.2)
        gaps = words('First and last years do not show gaps', LABEL, WARM).move_to([4.25, 0.2, 0], aligned_edge=RIGHT)
        self.play(Transform(lock, target_frame(years, buff=0.14, arm=0.2)), VGroup(blank[6], blank[7]).animate.set_fill(COOL, 1), GrowFromCenter(link), FadeIn(gaps), run_time=0.45)
        status = panel(left, 0.7, -2.35, -0.35)
        rows = VGroup(at_left(words('Station file access', 24, COOL, True), -6.3, -0.69),
                      at_left(words('one file tested 2026-12-28, no sign-in', 24), -6.3, -1.1),
                      at_left(words('Station period', 24, COOL, True), -6.3, -1.63),
                      at_left(words('check against your plan', 24), -6.3, -2.04))
        self.play(FadeIn(status), FadeIn(rows), run_time=0.4)


class S10(Shot):
    def play_shot(self):
        self.add(backdrop(), footer())

        # 1 · the direct copy
        a = panel(-6.6, -1.55, -0.55, 3.55)
        a_head = at_left(words('(a) Direct from NCEI', 28, COOL, True), -6.25, 3.1)
        pages = VGroup(sheet(1.0), sheet(1.0)).arrange(RIGHT, buff=0.35).move_to([-4.08, 1.95, 0])
        a_text = words('Product page + readme.txt', 25).move_to([-4.08, 0.95, 0])
        none = words('Licence not stated', BODY, WARM, True).move_to([-4.08, 0.1, 0])
        self.play(FadeIn(a), FadeIn(a_head), run_time=0.4)
        self.play(FadeIn(pages, shift=UP * 0.2), FadeIn(a_text), run_time=0.5)
        self.at(1, 1.7)
        self.play(FadeIn(none, scale=1.1), run_time=0.4)

        # 2 · the other channel
        self.at(2)
        b = panel(-0.1, 6.6, -0.55, 3.55)
        b_head = words('(b) NOAA Open Data\nDissemination on AWS', 28, COOL, True, line_spacing=0.8)
        b_head.move_to([0.25, 2.88, 0], aligned_edge=LEFT)
        url = at_left(fit(mono('https://registry.opendata.aws/noaa-ghcn/', 26), 6.1), 0.25, 1.9)
        terms = pieces(['CC0 1.0', 'Credit requested'], 0.25, 1.0, BODY, bold=True)
        account = at_left(words('No AWS account required', 28), 0.25, 0.1)
        self.play(FadeIn(b), FadeIn(b_head), FadeIn(url), run_time=0.5)
        self.play(FadeIn(terms, shift=UP * 0.15), run_time=0.35)
        self.play(FadeIn(account, shift=UP * 0.15), run_time=0.35)

        # 3 · only the gap between them is marked
        self.at(3)
        mark_ = words('?', 64, WARM, True).move_to([-0.82, 1.0, 0])
        lock = target_frame(mark_, buff=0.22, arm=0.2)
        ask = words('Same terms for a direct copy?', 36, WARM, True).move_to([0, -1.45, 0])
        self.play(FadeIn(mark_, scale=0.6), FadeIn(lock, scale=1.5), run_time=0.45)
        self.play(FadeIn(ask, shift=UP * 0.2), run_time=0.45)


# ------------------------------------------------ 3 · Would you catch one changed digit?

class S15(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))
        cx = (-3.45, 3.45)
        cards = [panel(x - 3.15, x + 3.15, 0.35, 3.6) for x in cx]
        heads = [at_left(words(t, 30, COOL, True), x - 2.85, 3.15) for t, x in zip(('(a) thermometer_old.csv', '(b) Temporary copy'), cx)]
        kinds = [seat(words(t, LABEL, MUTED).move_to([x, 2.5, 0]), 2.5) for t, x in zip(('Original', 'One edit'), cx)]
        value = [words('58.7 °F', 60, INK, True).move_to([x, 1.72, 0]) for x in cx]
        self.play(FadeIn(cards[0]), FadeIn(heads[0]), FadeIn(kinds[0]), FadeIn(value[0]), run_time=0.5)
        self.play(FadeIn(cards[1]), FadeIn(heads[1]), TransformFromCopy(value[0], value[1]), run_time=0.6)
        self.at(1, 1.25)
        changed = words('58.1 °F', 60, INK, True).move_to(value[1], aligned_edge=LEFT)
        changed[3].set_color(WARM)
        lock = target_frame(changed[3], buff=0.07, arm=0.14)
        self.play(ReplacementTransform(value[1], changed), FadeIn(lock, scale=1.6), FadeIn(kinds[1]), run_time=0.6)

        # 2 · the size stays
        self.at(2)
        size = [words('123,044 bytes', BODY).move_to([x, 0.8, 0]) for x in cx]
        same = words('=', 48, COOL, True).move_to([0, 0.8, 0])
        self.play(*(FadeIn(s, shift=UP * 0.15) for s in size), run_time=0.4)
        self.play(FadeIn(same, scale=0.5), run_time=0.35)

        # 3 · the calculated string does not
        self.at(3)
        c_head = seat(words('(c) Same size, different contents', 30, COOL, True), -1.4)
        # first 8 characters of the real values: sha_before and sha_after in demos.json
        codes = [seat(mono(t, 48, COOL, True).move_to([x, -0.62, 0]), -0.62) for t, x in zip(('6150deb8…', 'f593a1a6…'), cx)]
        arrows = [Arrow([x, 0.33, 0], [x, -0.24, 0], buff=0, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.35) for x in cx]
        self.play(FadeIn(c_head), *(GrowArrow(a) for a in arrows), run_time=0.5)
        self.play(*(LaggedStart(*(FadeIn(k) for k in c), lag_ratio=0.3) for c in codes), run_time=1.4)
        differ = words('≠', 56, WARM, True).move_to([0, -0.62, 0])
        end = pieces(['Checksum', 'SHA-256', 'Mismatch'], 0, -2.05, BODY, buff=0.45, bold=True)
        end.set_x(0)
        end[4].set_color(WARM)
        self.play(FadeIn(differ, scale=0.5), FadeIn(end[4]), run_time=0.45)

        # 4 · its name   5 · the method
        self.at(4)
        self.play(FadeIn(end[0], shift=UP * 0.2), Indicate(VGroup(*codes),scale_factor=1.06, color=INK), run_time=0.9)
        self.at(5)
        self.play(FadeIn(end[1]), FadeIn(end[2], shift=UP * 0.2), FadeIn(end[3]), run_time=0.6)


VALUE = '5CD38D49B448F66E81D593CE271820C96181BB44802DAC76445C680B27FC795E'


def two_lines(y):
    """The 64 characters, broken after 32 so that both values break at the same place."""
    return VGroup(*(at_left(mono(VALUE[i:i + 32], 38), -6.2, y - k * 0.5) for k, i in enumerate((0, 32))))


class S19(Shot):
    def play_shot(self):
        self.add(backdrop(), footer())
        head = heading('(a)', 'ghcnd-version.txt  |  SHA-256')
        rule = at_left(words('Compare all 64 characters', 30, INK, True), -6.6, 2.6)
        case = words('Upper or lower case does not matter', 24, MUTED)
        case.move_to([6.6, 2.6, 0], aligned_edge=RIGHT)
        self.play(FadeIn(head), FadeIn(rule), run_time=0.5)
        self.play(FadeIn(case), run_time=0.3)

        # 2 · the value kept after the download
        self.at(2)
        top = panel(-6.6, 6.6, 0.65, 2.25)
        saved = pieces(['Saved locally', '2026-12-28'], -6.2, 1.95, 24, COOL, bold=True)
        first = two_lines(1.45)
        self.play(FadeIn(top), FadeIn(saved), run_time=0.35)
        self.play(LaggedStart(*(FadeIn(c) for t in first for c in t), lag_ratio=0.04), run_time=1.4)

        # 3 · calculated again from the same local file
        self.at(3)
        low = panel(-6.6, 6.6, -1.1, 0.5)
        again = at_left(words('(b) Local recheck', 24, COOL, True), -6.2, 0.2)
        second = two_lines(-0.3)
        self.play(FadeIn(low), FadeIn(again), run_time=0.25)
        self.play(LaggedStart(*(FadeIn(c) for t in second for c in t), lag_ratio=0.04), run_time=0.8)
        ok = VGroup(tick(True), words('Match since download', 28, COOL, True)).arrange(RIGHT, buff=0.22).move_to([-6.3, -1.72, 0], aligned_edge=LEFT)
        self.play(first.animate.set_color(COOL), second.animate.set_color(COOL), FadeIn(ok), FadeIn(target_frame(ok, buff=0.12, arm=0.18), scale=1.2), run_time=0.45)

        # 4 · what it does not show
        self.at(4, 0.4)
        ask = pieces(['Complete at first download?', 'not verified'], 0, -1.72, 26, INK)
        ask.remove(ask[1])
        ask[1].set_color(WARM)
        ask.arrange(RIGHT, buff=0.3).move_to([6.6, -1.72, 0], aligned_edge=RIGHT)
        for t in ask:
            seat(t, -1.72)
        self.play(FadeIn(ask, shift=UP * 0.15), run_time=0.5)


# ------------------------------------------------ 4 · Open the download list on GitHub

def file_box(names, x0, x1, y, color=COOL, size=24, height=0.72):
    t = mono(names, size).move_to([(x0 + x1) / 2, y, 0])
    return VGroup(panel(x0, x1, y - height / 2, y + height / 2, color), t)


class S22(Shot):
    def play_shot(self):
        self.add(backdrop())
        credit = VGroup(words(SIMULATED, 20, MUTED).move_to([-6.6, -2.72, 0], aligned_edge=LEFT),
                        words('AI Paper by lofophil, https://github.com/lofophil/research', 20, MUTED).move_to([6.6, -2.72, 0], aligned_edge=RIGHT))
        repo = path('github.com/lofophil/research', 30).move_to([-6.6, 3.3, 0], aligned_edge=LEFT)
        way = at_left(mono('AI_Workflow/06_AI_Paper/templates/05_sources.md', 28, INK, True), -6.0, 2.45)
        joint = VMobject(color=MUTED, stroke_width=3).set_points_as_corners([[-6.35, 2.95, 0], [-6.35, 2.45, 0], [-6.1, 2.45, 0]])
        page = sheet(2.6, INK, 4).move_to([0, 0.1, 0])
        self.play(FadeIn(repo), FadeIn(credit), run_time=0.4)
        self.play(Create(joint), FadeIn(way, shift=RIGHT * 0.2), run_time=0.45)
        name = way[-13:]
        lock = target_frame(name, buff=0.05, arm=0.14)
        self.play(FadeIn(lock, scale=1.4), GrowFromPoint(page, name.get_center()), run_time=0.6)

        # 2 · three groups of files go in
        self.at(2, -0.1)
        left = (-6.6, -1.5)
        a_head = at_left(words('(a) Inputs after Gate 1', 28, COOL, True), left[0], 1.6)
        ys = (0.92, 0.1, -1.0)
        inputs = [file_box('plan.md  +  plan.json', *left, ys[0], height=0.62), file_box('protocol.json', *left, ys[1], height=0.62),
                  file_box('source_check.json  +\nsource_check.md', *left, ys[2], height=1.18)]
        into = [Arrow([left[1] + 0.05, y, 0], [-0.62, -0.2 + (y + 0.2) * 0.45, 0], buff=0.05, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.25) for y in ys]
        self.play(page.animate.scale(0.62).move_to([0.25, -0.2, 0]), FadeIn(a_head), run_time=0.45)
        for k, wait in enumerate((0.75, 1.55, 2.35)):
            self.at(2, wait)
            self.play(FadeIn(inputs[k], shift=RIGHT * 0.2), GrowArrow(into[k]), run_time=0.45)

        # 3 · two drafts come out
        self.at(3)
        right = (2.3, 6.6)
        b_head = at_left(words('(b) AI drafts', 28, COOL, True), right[0], 1.6)
        drafts = [file_box('downloads.json', *right, 0.55, WARM, 28, 0.85), file_box('data_sources.md', *right, -0.75, WARM, 28, 0.85)]
        out = [Arrow([1.05, -0.2 + (y + 0.2) * 0.35, 0], [right[0], y, 0], buff=0.08, color=MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.25) for y in (0.55, -0.75)]
        self.play(FadeIn(b_head), GrowArrow(out[0]), FadeIn(drafts[0], shift=RIGHT * 0.2), run_time=0.5)
        self.at(3, 1.15)
        self.play(GrowArrow(out[1]), FadeIn(drafts[1], shift=RIGHT * 0.2), run_time=0.45)

        # 4 · nothing that Gate 1 did not approve
        self.at(4)
        keep = VGroup(tick(True), words('Approved data only', 26, INK, True)).arrange(RIGHT, buff=0.22).move_to([4.45, -1.95, 0])
        self.play(Transform(lock, target_frame(VGroup(*drafts), buff=0.16)), FadeIn(keep, shift=UP * 0.15), run_time=0.6)


class S24(Shot):
    def play_shot(self):
        self.add(backdrop())
        # 1 · what you save yourself
        a = panel(-6.6, -1.2, -2.35, 3.6, MUTED, 0.08)
        a_head = at_left(words('(a) Template route', 28, COOL, True), -6.25, 3.15)
        log = file_card('download_log.json', color=COOL, width=4.7).move_to([-3.9, 2.35, 0])
        fields = [at_left(words(t, 30), -5.65, y) for t, y in zip(('Address', 'Size in bytes', 'Date', 'SHA-256'), (1.35, 0.6, -0.15, -0.9))]
        dots = [mark('square', COOL, 0.07).move_to([-6.0, f.get_y(), 0]) for f in fields]
        for d, y in zip(dots, (1.35, 0.6, -0.15, -0.9)):
            d.set_y(y)
        sim = words(SIMULATED, NOTE, MUTED).move_to([-3.9, -1.9, 0])
        self.play(FadeIn(a), FadeIn(a_head), FadeIn(log), FadeIn(sim), run_time=0.45)
        self.play(LaggedStart(*(FadeIn(VGroup(d, f), shift=RIGHT * 0.2) for d, f in zip(dots, fields)), lag_ratio=0.35), run_time=max(self.left(1) - 0.1, 0.9))

        # 2 · the program in the repository
        self.at(2, -0.1)
        b = panel(-0.9, 6.6, -2.35, 3.6)
        b_head = at_left(words('(b) Installed workflow  |  Code overview', 28, COOL, True), -0.55, 3.15)
        fit(b_head, 6.9).align_to([-0.55, 0, 0], LEFT)
        where = VGroup(at_left(mono('github.com/lofophil/research', 24, MUTED), -0.55, 2.5),
                       at_left(mono('AI_Workflow/00_Platform/', 26), -0.55, 2.0),
                       at_left(mono('06_Python_Workers/downloader.py', 26, INK, True), -0.55, 1.55))
        self.play(FadeIn(b), FadeIn(b_head), FadeIn(where), run_time=0.5)
        rules = [VGroup(tick(True, 0.36).move_to([-0.2, y, 0]), at_left(words(t, 36, INK, True), 0.35, y)) for t, y in zip(('HTTPS only', 'No keys in links', 'SHA-256'), (0.5, -0.55, -1.6))]
        self.at(2, 1.3)
        lock = target_frame(rules[0], buff=0.2)
        self.play(FadeIn(rules[0], shift=RIGHT * 0.2), FadeIn(lock, scale=1.3), run_time=0.5)

        # 3 · the other two checks
        self.at(3)
        self.play(FadeIn(rules[1], shift=RIGHT * 0.2), Transform(lock, target_frame(rules[1], buff=0.2)), run_time=0.5)
        self.at(3, 1.9)
        self.play(FadeIn(rules[2], shift=RIGHT * 0.2), Transform(lock, target_frame(rules[2], buff=0.2)), run_time=0.5)


# ------------------------------------------------ 5 · Check one source of your own

class S30(Shot):
    def play_shot(self):
        self.add(backdrop())
        plate = panel(-6.6, 6.6, -2.3, 3.65, MUTED, 0.05)
        name = at_left(words('Port Solvane  |  hot-days', 30, COOL, True), -6.25, 3.2)
        caption = VGroup(words('Fig. 3', LABEL, COOL, True), words(SIMULATED, LABEL)).arrange(RIGHT, buff=0.25).move_to([-6.6, -2.66, 0], aligned_edge=LEFT)
        for t in caption:
            seat(t, -2.66)
        folder = mono('08_Results/hot-days/data/', 26, INK, True).move_to([6.25, 3.2, 0], aligned_edge=RIGHT)
        cx = (-4.2, 0, 4.2)
        cards = VGroup()
        for x, n, t in zip(cx, 'abc', ('downloads.json', 'data_sources.md', 'download_log.json')):
            icon = sheet(0.78).move_to([x - 1.58, 2.1, 0])
            label = VGroup(words(f'({n})', LABEL, COOL, True), mono(t, 22, INK, True)).arrange(DOWN, buff=0.16, aligned_edge=LEFT).move_to([x - 1.13, 2.1, 0], aligned_edge=LEFT)
            cards.add(VGroup(panel(x - 2.0, x + 2.0, 1.5, 2.7), icon, label))
        self.play(FadeIn(plate), FadeIn(name), FadeIn(caption), FadeIn(folder), run_time=0.45)
        self.play(LaggedStart(*(FadeIn(c, shift=UP * 0.2) for c in cards), lag_ratio=0.25), run_time=0.8)
        origin = pieces(['generated', 'make_data.py', 'seed 20261228'], 0, 0.78, 30, INK, buff=0.4, bold=True).set_x(0)
        lock = target_frame(origin, buff=0.2)
        self.play(FadeIn(origin, shift=UP * 0.15), FadeIn(lock, scale=1.2), run_time=0.5)

        # 2 · the two originals wait for the next episode
        self.at(2, -0.2)
        raw = panel(-6.2, 6.2, -2.15, 0.2, WARM, 0.06)
        raw_dir = at_left(mono('01_Raw_Data/port_solvane/', 24, WARM, True), -5.9, -0.12)
        files = VGroup(*(at_left(mono(t, 26), -5.9, y) for t, y in (('thermometer_old.csv  |  123,044 bytes', -0.62), ('thermometer_new.csv  |  122,821 bytes', -1.06))))
        self.play(FadeIn(raw), FadeIn(raw_dir), FadeIn(files), run_time=0.5)
        self.at(2, 1.3)
        check = at_left(words('Check SHA-256 before and after cleaning', 28, INK, True), -5.9, -1.78)
        self.play(Transform(lock, target_frame(files, buff=0.12, arm=0.2)), FadeIn(check, shift=UP * 0.1), run_time=0.5)
