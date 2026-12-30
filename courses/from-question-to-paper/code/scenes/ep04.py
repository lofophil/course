from stage import *
from theme import *


# ------------------------------------------------ parts used only in this episode

def mono(text, size=26, color=INK, bold=False, **kw):
    return Text(text, font=MONO, font_size=size, color=color, weight=BOLD if bold else NORMAL, **kw)


def padlock(size=0.5, color=WARM):
    body = RoundedRectangle(width=0.8, height=0.62, corner_radius=0.08, stroke_width=0, fill_color=color, fill_opacity=1)
    shackle = VGroup(Arc(radius=0.25, start_angle=0, angle=PI, color=color, stroke_width=6),
                     Line([-0.25, 0, 0], [-0.25, -0.2, 0], color=color, stroke_width=6), Line([0.25, 0, 0], [0.25, -0.2, 0], color=color, stroke_width=6))
    shackle.next_to(body, UP, buff=-0.05)
    hole = Dot(body.get_center(), radius=0.08, color=BACKGROUND)
    return VGroup(shackle, body, hole).scale_to_fit_height(size)


def sheets(front, color=COOL, n=2, step=0.14):
    """Empty sheets behind a box: a folder with several layers."""
    back = [front.copy().set_stroke(color, 2, 0.6 - 0.2 * k).set_fill(BACKGROUND, 1).shift((UP + RIGHT) * step * (k + 1)) for k in reversed(range(n))]
    return VGroup(*back, front.copy().set_stroke(width=0).set_fill(BACKGROUND, 1)).set_z_index(-2)


def panel(tag, text, size=BODY):
    row = VGroup(words(tag, size, COOL, True), words(text, size, INK, True)).arrange(RIGHT, buff=0.2)
    for t in row:
        seat(t, 0)
    return row


def link(a, b, color=MUTED, width=4):
    return Arrow(a, b, buff=0.08, color=color, stroke_width=width, tip_length=0.22, max_tip_length_to_length_ratio=0.6, max_stroke_width_to_length_ratio=20)


# ------------------------------------------------ shots

class S02(Shot):
    def play_shot(self):
        self.add(backdrop())

        # 1 · Earth to the city
        scene = earth_zoom(self, 2.65)
        lock = target_frame(scene[1].station, buff=0.12, arm=0.16)
        self.play(FadeIn(lock, scale=2.4), run_time=0.3)

        # 2 · the two files and the years they cover
        self.at(2)
        head, source = heading('(b)', 'Daily maximum temperature'), note(SIMULATED)
        old = file_card('thermometer_old.csv', color=COOL, width=5.7).move_to([-3.25, 1.75, 0])
        new = file_card('thermometer_new.csv', color=WARM, width=5.7).move_to([3.25, 1.75, 0])
        axis = NumberLine(x_range=[1985, 2027, 5], length=12.2, color=MUTED, stroke_width=2.5, include_ticks=False).move_to([0, -1.55, 0])
        years = [1990, 2000, 2010, 2020]
        ticks = VGroup(*(Line(axis.n2p(y) + UP * 0.08, axis.n2p(y) + DOWN * 0.08, color=MUTED, stroke_width=2.5) for y in years))
        labels = numbers(axis, years, NOTE, MUTED)
        name = words('Year', LABEL).next_to(axis.n2p(2027), DOWN, buff=0.2).align_to(axis, RIGHT)

        def span(a, b, y, color):
            x0, x1 = axis.n2p(a)[0], axis.n2p(b + 1)[0]
            bar = Rectangle(width=x1 - x0, height=0.62, color=color, stroke_width=3, fill_color=color, fill_opacity=0.28).move_to([(x0 + x1) / 2, y, 0])
            return VGroup(bar, words(f'{a}–{b}', BODY, INK, True).move_to(bar))

        one, two = span(1986, 2006, 0.05, COOL), span(2005, 2025, -0.85, WARM)
        stem1 = DashedLine(old.get_bottom(), [old.get_x(), one[0].get_top()[1], 0], color=COOL, stroke_width=3)
        stem2 = DashedLine(new.get_bottom(), [new.get_x(), two[0].get_top()[1], 0], color=WARM, stroke_width=3)
        self.play(FadeOut(scene), FadeOut(lock), FadeIn(head), FadeIn(source), FadeIn(old, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.6)
        self.play(FadeIn(VGroup(axis, ticks, labels, name)), Create(stem1), Create(stem2),
                  GrowFromEdge(one[0], LEFT), GrowFromEdge(two[0], LEFT), FadeIn(one[1]), FadeIn(two[1]), run_time=max(self.left(2) - 0.2, 0.8))

        # 3 · which one?
        self.at(3)
        self.play(old[0].animate.set_stroke(width=7), new[0].animate.set_stroke(width=7), rate_func=there_and_back_with_pause, run_time=self.left(3))


class S06(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))

        # 1 · originals against the log
        head = heading('(a)', 'Before processing')
        front = box(5.4, 3.3, COOL).move_to([-3.75, 0.55, 0])
        folder = mono('01_Raw_Data/port_solvane/', 26, MUTED).next_to(front.get_corner(UL), DR, buff=0.3)
        files = VGroup(*(VGroup(box(4.7, 0.8, COOL, 0.22), mono(t, 28, INK, True)).move_to([-3.75, y, 0]) for t, y in (('thermometer_old.csv', 0.7), ('thermometer_new.csv', -0.4))))
        back = sheets(front)
        log = file_card('download_log.json', color=INK, width=4.6).move_to([4.2, 0.15, 0])
        ask = words('Compare SHA-256 checksums', LABEL, WARM).move_to([4.2, 1.0, 0])
        wires = VGroup(*(DashedLine(f.get_right(), log.get_left() + UP * d, color=WARM, stroke_width=4) for f, d in zip(files, (0.14, -0.14))))
        self.play(FadeIn(head), FadeIn(front), FadeIn(folder), FadeIn(files, shift=UP * 0.2), run_time=0.6)
        self.play(FadeIn(back, shift=(UP + RIGHT) * 0.14), FadeIn(log, shift=LEFT * 0.3), run_time=0.6)
        self.play(Create(wires[0]), Create(wires[1]), FadeIn(ask), run_time=1.2)

        # 2 · read only
        self.at(2)
        lock = padlock(0.5).move_to([-5.0, -1.65, 0])
        only = words('Read only', BODY, WARM, True).next_to(lock, RIGHT, buff=0.25)
        seat(only, lock[1].get_y())
        self.play(FadeIn(lock, scale=1.6), FadeIn(only), front.animate.set_stroke(WARM, 5), run_time=0.6)

        # 3 · plan -> script
        self.at(3)
        head2 = heading('(b)', 'Processing')
        plan = file_card('protocol.json', color=INK, width=3.5).move_to([1.7, 2.05, 0])
        script = VGroup(box(3.0, 1.5, WARM, 0.14), VGroup(words('R3 · AI drafts', LABEL, INK, True), words('the script', LABEL, INK, True)).arrange(DOWN, buff=0.14)).move_to([1.7, 0.15, 0])
        down = link(plan.get_bottom(), script.get_top(), INK)
        self.play(FadeOut(VGroup(head, log, ask, wires)), FadeIn(head2), FadeIn(plan, shift=DOWN * 0.2), run_time=0.6)
        self.play(GrowArrow(down), FadeIn(script, shift=DOWN * 0.3), run_time=0.8)

        # 4 · outputs go to another folder
        self.at(4)
        into = link([front.get_right()[0], 0.15, 0], script.get_left(), INK)
        out = box(2.6, 1.5, COOL).move_to([5.2, 0.15, 0])
        rows = VGroup(*(Line([4.3, y, 0], [4.3 + w, y, 0], color=COOL, stroke_width=7, stroke_opacity=0.5) for y, w in ((0.5, 1.8), (0.15, 1.8), (-0.2, 1.3))))
        outbox = VGroup(sheets(out), out, rows, mono('02_Processed_Data/', 24, INK, True).move_to([6.8, 1.42, 0], aligned_edge=RIGHT))
        onward = link(script.get_right(), out.get_left(), INK)
        runs = words('Program runs it', LABEL, COOL, True).next_to(script, DOWN, buff=0.35)
        self.play(GrowArrow(into), FadeIn(runs), run_time=0.5)
        self.play(GrowArrow(onward), FadeIn(outbox, shift=RIGHT * 0.3), run_time=0.8)

        # 5 · back to the originals
        self.at(5)
        head3 = heading('(c)', 'After processing')
        again = VGroup(*(link(log.get_left() + UP * d, f.get_right(), WARM) for f, d in zip(files, (0.14, -0.14))))
        say = VGroup(words('Recheck both originals', LABEL, WARM), words('against the log', LABEL, WARM)).arrange(DOWN, buff=0.12).move_to([4.2, 1.2, 0])
        self.play(FadeOut(VGroup(head2, plan, script, down, into, outbox, onward, runs)), FadeIn(head3), FadeIn(log), FadeIn(say), run_time=0.5)
        self.play(GrowArrow(again[0]), GrowArrow(again[1]), run_time=0.6)


class S09(Shot):
    @staticmethod
    def card(x, tag, name, date, iso, color):
        b = box(6.1, 2.1, color).move_to([x, -0.05, 0])
        t = panel(tag, name).move_to([x - 2.75, 0.6, 0], aligned_edge=LEFT)
        return VGroup(b, t, seat(words(date, TITLE, color, True).move_to([x, 0, 0]), -0.02), mono(iso, 34, INK).move_to([x, -0.68, 0]))

    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))

        # 1 · the text in the file and a first guess
        head = heading('(a)', 'Old file')
        chars = VGroup(*(mono(t, 72, INK, True) for t in ('03', '/', '07', '/', '1998'))).arrange(RIGHT, buff=0.12).move_to([0, 2.3, 0])
        wrong = self.card(-3.35, '(b)', 'Month first', '7 March 1998', '1998-03-07', WARM)
        self.play(FadeIn(head), FadeIn(chars), run_time=0.3)
        self.play(FadeIn(wrong, shift=DOWN * 0.25), run_time=0.6)

        # 2 · the format of the old file
        self.at(2)
        rule = VGroup(*(mono(t, 40, COOL if t == 'DD' else MUTED, t == 'DD') for t in ('DD', '/', 'MM', '/', 'YYYY')))
        for r, c in zip(rule, chars):
            r.move_to([c.get_x(), 1.5, 0])
        lock = target_frame(chars[0], COOL, buff=0.12, arm=0.2)
        self.play(FadeIn(rule, shift=UP * 0.15), FadeIn(lock, scale=1.8), chars[0].animate.set_color(COOL), run_time=0.7)

        # 3 · the right date
        self.at(3)
        right = self.card(3.35, '(c)', 'Day first', '3 July 1998', '1998-07-03', COOL)
        self.play(FadeIn(right, shift=DOWN * 0.25), run_time=0.6)

        # 4 · a program raises no error
        self.at(4)
        ok = VGroup(*(words('Program accepts it', LABEL, INK).move_to([x, -1.42, 0]) for x in (-3.35, 3.35)))
        moved = words('2,772 dates moved in the old file', BODY, WARM, True).move_to([0, -2.05, 0])
        self.play(FadeIn(ok, shift=UP * 0.15), run_time=0.45)
        self.play(FadeIn(moved, shift=UP * 0.15), run_time=0.45)


class S12(Shot):
    @staticmethod
    def strip(y, lo, hi, step, name):
        """One horizontal axis; the two readings of July sit above it."""
        line = NumberLine(x_range=[lo, hi, step], length=10.6, color=MUTED, stroke_width=2.5, tick_size=0.07, include_numbers=False).move_to([0.2, y, 0])
        at = np.arange(lo, hi + step / 2, step)
        rules = VGroup(*(Line(line.n2p(v), line.n2p(v) + UP * 1.1, stroke_width=1.2, color=MUTED, stroke_opacity=0.25) for v in at))
        return line, VGroup(line, numbers(line, at, NOTE, MUTED, text=lambda v: f'{v:g}'), rules, words(name, LABEL).next_to(line, DOWN, buff=0.5))

    @staticmethod
    def pair(line, right, wrong):
        a, b = line.n2p(right) + UP * 0.4, line.n2p(wrong) + UP * 0.4
        good, bad = mark('circle', COOL, 0.15).move_to(a), mark('square', WARM, 0.15).move_to(b)
        return good, bad, link(a + LEFT * 0.1, b + RIGHT * 0.1, INK), words(f'{right:g}', BODY, COOL, True).next_to(good, UP, buff=0.12), words(f'{wrong:g}', BODY, WARM, True).next_to(bad, UP, buff=0.12)

    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))

        # 1 · record and legend
        head = heading('', 'Old thermometer · 1986–2006')
        key = VGroup(legend([('Day first', COOL, 'circle')], NOTE), legend([('Misread where possible', WARM, 'square')], NOTE))
        key.arrange(DOWN, buff=0.14, aligned_edge=LEFT).move_to([6.6, 3.2, 0], aligned_edge=RIGHT)
        ta = panel('(a)', 'July mean daily maximum', LABEL).move_to([-6.6, 2.5, 0], aligned_edge=LEFT)
        la, fa = self.strip(1.2, 26, 34, 2, 'Temperature (°C)')
        self.play(FadeIn(head), run_time=0.4)
        self.play(FadeIn(key), FadeIn(ta), run_time=0.6)
        tb = panel('(b)', 'July hot days', LABEL).move_to([-6.6, -0.05, 0], aligned_edge=LEFT)
        lb, fb = self.strip(-1.4, 0, 150, 25, 'Total days at or above 35 °C')
        self.play(FadeIn(fa), run_time=0.5)
        self.play(FadeIn(tb), FadeIn(fb), run_time=0.5)

        # 2 · July looks cooler
        self.at(2)
        good, bad, arrow, n1, n2 = self.pair(la, 32.4, 28.5)
        self.play(FadeIn(good, scale=1.6), FadeIn(n1), run_time=0.6)
        self.play(GrowArrow(arrow), run_time=1.0)
        self.play(FadeIn(bad, scale=1.6), FadeIn(n2), run_time=0.5)

        # 3 · and loses hot days
        self.at(3)
        good, bad, arrow, n1, n2 = self.pair(lb, 134, 92)
        self.play(FadeIn(good, scale=1.6), FadeIn(n1), run_time=0.4)
        self.play(GrowArrow(arrow), FadeIn(bad), FadeIn(n2), run_time=0.6)
        jan = words('January gained 11 hot days', LABEL, WARM).move_to([lb.n2p(6)[0], -0.85, 0], aligned_edge=LEFT)
        self.play(FadeIn(jan), run_time=0.3)

        # 4 · the yearly check sees nothing
        self.at(4)
        same = plate_label('Annual trends unchanged', LABEL, INK).move_to([6.6, 0.0, 0], aligned_edge=RIGHT)
        same[0].set_stroke(INK, 2)
        self.play(FadeIn(same, shift=LEFT * 0.2), run_time=0.5)


class S16(Shot):
    X = (-3.35, 3.35)

    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))

        # 1 · the code, in both files
        head = heading('(a)', 'Missing readings')
        cols, codes, gone = VGroup(), VGroup(), VGroup()
        for x, c, t in zip(self.X, (COOL, WARM), ('Old · tmax_f (°F)', 'New · tmax_c (°C)')):
            top = VGroup(Rectangle(width=6.0, height=0.7, stroke_width=0, fill_color=c, fill_opacity=0.28), words(t, BODY, INK, True)).move_to([x, 2.3, 0])
            cells = VGroup(*(Rectangle(width=6.0, height=0.7, color=MUTED, stroke_width=2).move_to([x, y, 0]) for y in (1.6, 0.9, 0.2)))
            other = VGroup(*(Line([x - 0.6, y, 0], [x + 0.6, y, 0], color=MUTED, stroke_width=8, stroke_opacity=0.45) for y in (1.6, 0.2)))
            cols.add(VGroup(top, cells, other))
            codes.add(mono('-9999.0', 38, INK, True).move_to([x, 0.9, 0]))
            hatch = VGroup(*(Line([x - 3.0 + k * 0.3, 0.55, 0], [x - 2.7 + k * 0.3, 1.25, 0], color=MUTED, stroke_width=2, stroke_opacity=0.35) for k in range(20)))
            empty = plate_label('missing', BODY, INK).move_to([x, 0.9, 0])
            empty[0].set_fill(opacity=1)
            gone.add(VGroup(hatch, empty))
        self.play(FadeIn(head), FadeIn(cols), run_time=0.4)
        lock = VGroup(*(target_frame(m, INK, buff=0.1, arm=0.18) for m in codes))
        self.play(FadeIn(codes), FadeIn(lock, scale=1.5), run_time=0.6)

        # 2 · flag it
        self.at(2)
        rule = mono('-9999.0 → missing', 32, INK, True).move_to([0, -0.7, 0])
        self.play(FadeIn(rule), run_time=0.35)
        self.play(FadeOut(codes), FadeOut(lock), FadeIn(gone), run_time=0.6)

        # 3 · leave the gap
        self.at(3)
        leave = words('No filling · exclude from averages', BODY).move_to([0, -1.35, 0])
        count = words('Missing days · old 88 / new 80', LABEL).move_to([0, -1.98, 0])
        self.play(FadeIn(leave), FadeIn(count), run_time=0.5)

        # 4 · one unit
        self.at(4)
        head2 = heading('(b)', 'Daily maximum')
        first = VGroup(words('Old · °F → °C', BODY, COOL, True).move_to([-3.35, 2.25, 0]), words('New · already °C', BODY, WARM, True).move_to([3.35, 2.25, 0]))
        for t in first:
            seat(t, 2.25)
        law = words('T_C = (T_F − 32) × 5/9', 44, INK, True).move_to([0, 1.35, 0])
        self.play(FadeOut(VGroup(head, cols, gone, rule, leave, count)), FadeIn(head2), FadeIn(first), run_time=0.6)
        self.play(Write(law), run_time=1.0)

        # one scale with two units: the ticks sit at the same temperature
        line = NumberLine(x_range=[0, 45, 10], length=10.5, color=MUTED, stroke_width=3, include_ticks=False).move_to([0.2, -0.95, 0])
        ticks, up, low = VGroup(), VGroup(), VGroup()
        for c in (0, 10, 20, 30, 40):
            p = line.n2p(c)
            ticks.add(Line(p + UP * 0.1, p + DOWN * 0.1, color=MUTED, stroke_width=3))
            up.add(words(f'{c * 9 / 5 + 32:g}', LABEL, MUTED).next_to(p, UP, buff=0.2))
            low.add(words(f'{c:g}', LABEL, MUTED).next_to(p, DOWN, buff=0.2))
        units = VGroup(words('°F', LABEL, COOL, True).move_to([-5.9, up[0].get_y(), 0]), words('°C', LABEL, WARM, True).move_to([-5.9, low[0].get_y(), 0]))
        self.play(FadeIn(VGroup(line, ticks, up, low, units)), run_time=0.6)

        # 5 · the cutoff
        self.at(5)
        p = line.n2p(35)
        pin = Line(p + UP * 0.62, p + DOWN * 0.62, color=INK, stroke_width=5)
        same = plate_label('95 °F = 35 °C', BODY).next_to(pin, UP, buff=0.06)
        self.play(Create(pin), FadeIn(same), run_time=0.5)
        self.at(5, 1.1)
        hot = Line(p, line.n2p(45), color=WARM, stroke_width=12)
        cut = plate_label('Hot day ≥ 35.0 °C', BODY, WARM).next_to(pin, DOWN, buff=0.1)
        self.play(Create(hot), FadeIn(cut), run_time=0.6)

        # 6 · one date format
        self.at(6)
        head3 = heading('(c)', 'Date')
        rows = VGroup()
        for y, n, f, c in ((1.75, 'Old ·', 'DD/MM/YYYY', COOL), (0.75, 'New ·', 'YYYY-MM-DD', WARM)):
            a = seat(words(n, TITLE, c, True).move_to([-3.9, y, 0], aligned_edge=LEFT), y)
            rows.add(VGroup(a, seat(mono(f, 44, INK, True).move_to([-1.75, y, 0], aligned_edge=LEFT), y)))
        frame = box(10.6, 1.5, COOL).move_to([0, -1.05, 0])
        change = VGroup(mono('03/07/1998', 46, INK, True), words('→', 46, MUTED), mono('1998-07-03', 46, COOL, True)).arrange(RIGHT, buff=0.35).move_to(frame)
        self.play(FadeOut(VGroup(head2, first, law, line, ticks, up, low, units, pin, hot, same, cut)), FadeIn(head3), FadeIn(rows), run_time=0.5)
        self.play(FadeIn(frame), FadeIn(change[0]), run_time=0.35)
        self.play(FadeIn(change[1:], shift=RIGHT * 0.3), run_time=0.5)


class S23(Shot):
    def play_shot(self):
        self.add(backdrop(), note(SIMULATED))
        half, y = 6.0, 1.75

        def year(x, color, job, pairs):
            area = Rectangle(width=half, height=1.5, color=color, stroke_width=3, fill_color=color, fill_opacity=0.20).move_to([x, y, 0])
            return VGroup(area, VGroup(words(job, BODY, INK, True), words(pairs, LABEL)).arrange(DOWN, buff=0.2).move_to(area))

        # 1 · two whole years, one job each
        head = heading('(a)', 'Parallel period · 24 months')
        first, second = year(-half / 2, COOL, '2005 · Estimate', '358 valid pairs'), year(half / 2, WARM, '2006 · Check', '359 valid pairs')
        months = VGroup(*(Line([-half + k * half / 12, y - 0.75, 0], [-half + k * half / 12, y - (0.98 if k % 12 == 0 else 0.87), 0], color=MUTED, stroke_width=2.5) for k in range(25)))
        name = words('Year', LABEL, MUTED).move_to([6.45, y - 0.95, 0])
        blank = Rectangle(width=half, height=1.5, color=MUTED, stroke_width=2).move_to([half / 2, y, 0])
        self.play(FadeIn(head), FadeIn(months), FadeIn(name), FadeIn(blank), run_time=0.5)
        self.play(GrowFromEdge(first[0], LEFT), run_time=1.0)
        self.play(FadeIn(first[1]), run_time=0.5)

        # 2 · only 2005 feeds the bias
        self.at(2)
        small = box(8.0, 1.9, COOL).move_to([-2.4, -1.2, 0])
        tag = panel('(b)', 'Bias (°C)').move_to([-6.05, -0.65, 0], aligned_edge=LEFT)
        law = words('b = mean(T_new − T_old) in 2005', BODY, INK, True).move_to([-2.4, -1.55, 0])
        feed = link([-3.0, y - 0.8, 0], [-3.0, small.get_top()[1], 0], COOL, 6)
        self.play(GrowArrow(feed), run_time=0.5)
        self.play(FadeIn(small), FadeIn(tag), run_time=0.4)
        self.play(Write(law), run_time=max(self.left(2) - 0.1, 0.8))

        # 3 · locked, then compared with 2006
        self.at(3)
        lock = padlock(0.62).move_to([1.05, -0.7, 0])
        fix = VGroup(words('Fix b before', LABEL, WARM, True), words('the 2006 check', LABEL, WARM, True)).arrange(DOWN, buff=0.12, aligned_edge=LEFT).move_to([3.4, -0.45, 0], aligned_edge=LEFT)
        self.play(FadeIn(lock, scale=1.8), small.animate.set_stroke(WARM, 5), run_time=0.6)
        self.play(FadeIn(fix), run_time=0.4)
        self.at(3, 1.4)
        test = VGroup(Line([small.get_right()[0], -1.2, 0], [3.0, -1.2, 0], color=WARM, stroke_width=6), link([3.0, -1.25, 0], [3.0, y - 0.72, 0], WARM, 6))
        self.play(Create(test[0]), run_time=0.3)
        self.play(GrowArrow(test[1]), run_time=0.4)
        self.play(FadeOut(blank), FadeIn(second), run_time=0.6)


class S24(Shot):
    def play_shot(self):
        self.add(backdrop())
        site = path('github.com/lofophil/research', 28).move_to([6.6, 3.32, 0], aligned_edge=RIGHT)

        # 1 · the template
        head = heading('(a)', 'Processing task')
        where = mono('AI_Workflow/06_AI_Paper/templates/', 28, MUTED).move_to([-6.6, 2.35, 0], aligned_edge=LEFT)
        page = box(8.4, 2.9, COOL).move_to([-2.4, 0.45, 0])
        bar = Rectangle(width=8.4, height=0.75, stroke_width=0, fill_color=COOL, fill_opacity=0.28).align_to(page, UP).set_x(-2.4)
        name = mono('06_data.md', 32, INK, True).move_to(bar).align_to(page, LEFT).shift(RIGHT * 0.35)
        faint = VGroup(*(Line([-6.2, yy, 0], [-6.2 + w, yy, 0], color=MUTED, stroke_width=7, stroke_opacity=0.28) for yy, w in ((0.78, 5.4), (-0.7, 6.3))))
        side = VGroup(box(3.7, 2.9, MUTED, 0.05), VGroup(words('Port Solvane', BODY, INK, True), words('Teaching example,\nsimulated data', NOTE, MUTED, line_spacing=0.9)).arrange(DOWN, buff=0.25)).move_to([4.75, 0.45, 0])
        use = link(page.get_right(), side.get_left(), INK)
        self.play(FadeIn(head), FadeIn(site), FadeIn(where), run_time=0.5)
        self.play(FadeIn(VGroup(page, bar, name, faint), shift=UP * 0.2), run_time=0.6)
        self.play(GrowArrow(use), FadeIn(side), run_time=0.5)

        # 2 · the manual check
        self.at(2)
        ask = fit(words('Compare sample rows with the originals by hand.', LABEL, INK, True), 7.6).move_to([-2.4, 0.05, 0])
        lock = target_frame(ask, buff=0.14, arm=0.22)
        credit = VGroup(words('Adapted under CC BY 4.0', NOTE, MUTED), words('AI Paper by lofophil, https://github.com/lofophil/research', NOTE, MUTED)).arrange(DOWN, buff=0.14, aligned_edge=LEFT).move_to([-6.6, -1.8, 0], aligned_edge=LEFT)
        self.play(FadeIn(ask), FadeIn(lock, scale=1.3), FadeIn(credit), run_time=0.6)

        # 3 · the real script of Case B: names only
        self.at(3)
        head2 = heading('(b)', 'Case B')
        parts = ['projects/', '05_C_Factor/', 'code/', 'R-20261220-225634/', 'data/', 'checks.py']
        rows, elbows = VGroup(), VGroup()
        for i, t in enumerate(parts):
            x, yy, last = -5.6 + i * 0.85, 2.2 - i * 0.8, i == len(parts) - 1
            rows.add(mono(t, 40 if last else 32, WARM if last else INK, last).move_to([x, yy, 0], aligned_edge=LEFT))
            if i:
                elbows.add(VMobject(color=MUTED, stroke_width=2.5).set_points_as_corners([[x - 0.55, yy + 0.5, 0], [x - 0.55, yy, 0], [x - 0.12, yy, 0]]))
        lock2 = padlock(0.55).next_to(rows[-1], RIGHT, buff=0.4)
        view = words('View only', BODY, WARM, True).next_to(lock2, RIGHT, buff=0.25)
        self.play(FadeOut(VGroup(head, where, page, bar, name, faint, side, use, ask, lock, credit)), FadeIn(head2), FadeIn(rows[0]), run_time=0.45)
        self.play(LaggedStart(*(FadeIn(VGroup(e, r), shift=DOWN * 0.2) for e, r in zip(elbows, rows[1:])), lag_ratio=0.5), run_time=1.3)
        self.play(FadeIn(lock2, scale=1.4), FadeIn(view), run_time=0.4)


class S28(Shot):
    def play_shot(self):
        self.add(backdrop())
        left, col = -6.0, -3.25

        def put(m, x, y):
            m.move_to([x, y, 0], aligned_edge=LEFT)
            for t in ([m] if isinstance(m, Text) else m):
                seat(t, y)
            return m

        def block(x, text, color):
            area = box(4.5, 0.62, color, 0.2).move_to([x, -0.42, 0], aligned_edge=LEFT)
            return VGroup(area, seat(words(text, 24).move_to(area), -0.42))

        def steps(names):
            boxes = VGroup(*(VGroup(box(t.width + 0.3, 0.62, COOL), seat(t, 0)) for t in (words(n, 22) for n in names))).arrange(RIGHT, buff=0.4)
            return VGroup(boxes, *(link(p.get_right(), q.get_left()) for p, q in zip(boxes, boxes[1:])))

        # (a) where the readings come from · (b) what was done · (c) what was set aside
        a = VGroup(put(panel('(a)', 'Source', LABEL), left, 2.55),
                   put(words('Port Solvane · generated · make_data.py · seed 20261228', 24), col, 2.55),
                   put(words('Version and publication licence · not verified', 24, WARM), col, 2.05))
        b = VGroup(put(panel('(b)', 'Processing', LABEL), left, 1.15),
                   steps(['Flag gaps', 'convert °F to °C', 'align dates', 'pair by day']).move_to([col, 1.15, 0], aligned_edge=LEFT),
                   put(words('7,670 rows per file', 24), col, 0.38),
                   put(words('Missing days · old 88 / new 80', 24), col + 3.6, 0.38))
        c = VGroup(put(panel('(c)', 'Bias check', LABEL), left, -0.42), block(col, '2005 · estimate (358 pairs)', COOL), block(col + 4.75, '2006 · check (359 pairs)', WARM))
        limit = put(words('Limit · one station cannot represent the city', LABEL, INK, True), col, -1.3)
        rules = VGroup(*(Line([left, y, 0], [6.0, y, 0], color=MUTED, stroke_width=1.2, stroke_opacity=0.5) for y in (1.7, 0.05, -0.88)))

        frame = box(12.6, 5.5, MUTED, 0.05).move_to([0, 0.95, 0])
        tag = mono('data_card.md', 30, COOL, True).next_to(frame.get_corner(UL), DR, buff=0.24)
        cap = VGroup(words('Fig. 4', LABEL, COOL, True), words('What we kept, changed and set aside', LABEL)).arrange(RIGHT, buff=0.25).align_to(frame, LEFT)
        for t in cap:
            seat(t, -2.2)

        # 1 · the card, layer by layer
        self.play(FadeIn(frame), FadeIn(tag), FadeIn(note(SIMULATED)), run_time=0.4)
        self.play(FadeIn(a, shift=UP * 0.2), FadeIn(rules[0]), run_time=0.7)
        self.play(FadeIn(b, shift=UP * 0.2), FadeIn(rules[1]), run_time=0.8)
        self.play(FadeIn(c, shift=UP * 0.2), FadeIn(rules[2]), run_time=0.7)

        # 2 · what it cannot answer
        self.at(2)
        lock = target_frame(limit, buff=0.14, arm=0.2)
        self.play(FadeIn(limit), run_time=0.4)
        self.play(FadeIn(lock, scale=1.4), run_time=0.5)

        # 3 · the finished plate
        self.at(3)
        self.play(FadeOut(lock), FadeIn(cap, shift=UP * 0.15), frame.animate.set_stroke(COOL, 4), run_time=0.8)
