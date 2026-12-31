"""Blueprint theme of the course boards.

Rules: one idea per screen; one effect per screen (scan, unfold or lock); at most 8 lines of code;
the four status colours mean only a status, never decoration. Everything else is INK, MUTED or LINE.

    self.add(blueprint('Fig. 1  Teaching example, simulated data'))   # grid, frame, caption at the bottom left
    head = title('Test case', 'AT3-02')          # heading with a number tag, top left
    box = code(['date,temp,unit', '2026-03-01,4.1,C'])   # box.line(2) is line 2, box.part(2, '4.1') a piece of it
    self.play(lock(target(box.line(2))))         # target frame closes on it
    chip = status('fail')                        # pass, fail, not verified, needs a person: icon + word + colour
"""
from manim import *
from stage import FONT, MONO, LEFT_EDGE, RIGHT_EDGE, TOP_EDGE, BOTTOM_EDGE, numbers

BACKGROUND = '#071A2B'
INK = '#F2F7FA'          # text
PASS, FAIL, UNVERIFIED, PERSON = '#2CC5A0', '#FF6B4A', '#FFE066', '#7FA8FF'
MUTED, LINE, GRID, PANEL = '#A9C1D3', '#5F86A3', '#0E2A42', '#0C2439'      # shades of the paper, not extra colours
H1, H2, BODY, SMALL, NOTE = 48, 38, 32, 26, 22       # font sizes
STATUS = {'pass': PASS, 'fail': FAIL, 'not verified': UNVERIFIED, 'needs a person': PERSON}


# ------------------------------------------------ text

def label(text, size=BODY, color=INK, font=FONT, weight=NORMAL):
    return Text(text, font=font, font_size=size, color=color, weight=weight)


def level(t, y=None):
    """Put the capitals of a one-line text at height y (default: where it is), so 'pass' and 'fail' stand on one line."""
    size, font = t.font_size, t.font
    y = t.get_y() if y is None else y
    flat = [m.get_bottom()[1] for m, c in zip(t.submobjects, t.text) if c.isalnum() and c not in 'gjpqyQJ' and len(m.points)]
    if not flat:
        return t.set_y(y)
    return t.shift(UP * (y - Text('H', font=font, font_size=size).height / 2 - min(flat)))


def tag(text, size=SMALL, color=INK):
    """Number of a feature, criterion or test case: F2, AC3, AT3-02."""
    t = Text(text, font=MONO, font_size=size, color=color, weight=BOLD)
    return VGroup(Rectangle(width=t.width + 0.36, height=size / 100 + 0.26, stroke_color=color, stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to(t), t)


def title(text, number=None, size=H2):
    """Heading at the top left, with an optional number tag in front."""
    t = label(text, size, weight=BOLD)
    g = VGroup(tag(number, size - 8), t).arrange(RIGHT, buff=0.3) if number else VGroup(t)
    level(t, g[0].get_y())
    g.align_to([LEFT_EDGE + 0.35, 0, 0], LEFT)
    g[0].set_y(TOP_EDGE - 0.62)
    level(t, TOP_EDGE - 0.62)
    return g


def formula(*parts, size=H1):
    """Formula from pieces: formula('77 °F', '=', '25 °C'). A piece can be (text, colour)."""
    g = VGroup(*(label(p, size) if isinstance(p, str) else label(p[0], size, p[1]) for p in parts)).arrange(RIGHT, buff=0.28)
    for t in g:
        if any(c.isalnum() for c in t.text):
            level(t, g.get_y())
    return g


# ------------------------------------------------ paper and frames

def blueprint(caption=None):
    """Fine grid, outer frame and caption. Add it first; it stays for the whole shot."""
    g = VGroup(*(Line([x / 2, -4, 0], [x / 2, 4, 0], stroke_color=GRID, stroke_width=2 if x % 4 == 0 else 1) for x in range(-14, 15)),
               *(Line([-7.11, y / 2, 0], [7.11, y / 2, 0], stroke_color=GRID, stroke_width=2 if y % 4 == 0 else 1) for y in range(-8, 9)))
    g.add(target(Rectangle(width=13.7, height=7.5), LINE, buff=0, arm=0.35, width=2.5))
    if caption:
        g.add(label(caption, NOTE, MUTED).move_to([0, BOTTOM_EDGE + 0.17, 0]).align_to([LEFT_EDGE + 0.35, 0, 0], LEFT))
    return g


def panel(width, height, color=LINE):
    return Rectangle(width=width, height=height, stroke_color=color, stroke_width=2, fill_color=PANEL, fill_opacity=1)


def target(mob, color=INK, buff=0.1, arm=0.2, width=4):
    """Target frame: four corners around a thing."""
    x0, x1, y0, y1 = mob.get_left()[0] - buff, mob.get_right()[0] + buff, mob.get_bottom()[1] - buff, mob.get_top()[1] + buff
    a = min(arm, (x1 - x0) / 3, (y1 - y0) / 3)

    def corner(x, y, sx, sy):
        return VMobject(stroke_color=color, stroke_width=width).set_points_as_corners([[x + sx * a, y, 0], [x, y, 0], [x, y + sy * a, 0]])

    return VGroup(corner(x0, y1, 1, -1), corner(x1, y1, -1, -1), corner(x0, y0, 1, 1), corner(x1, y0, -1, 1))


def callout(text, mob, direction=RIGHT, distance=0.9, size=SMALL, color=INK):
    """Note joined to a thing by a thin line."""
    t = label(text, size, color).next_to(mob, direction, buff=distance)
    return VGroup(Line(mob.get_edge_center(direction) + direction * 0.1, t.get_edge_center(-direction) - direction * 0.12, stroke_color=color, stroke_width=2.5), t)


# ------------------------------------------------ status

def status(kind, size=SMALL, on=True):
    """Icon, word and colour of a result. on=False gives a grey one for 'possible, but not chosen'."""
    c = STATUS[kind] if on else LINE
    r = size / 100
    dot = Circle(radius=r * 0.75, stroke_color=c, stroke_width=3, fill_color=c, fill_opacity=0)
    pen = dict(stroke_color=c, stroke_width=4)
    if kind == 'pass':
        mark = VMobject(**pen).set_points_as_corners([[-r * .36, 0, 0], [-r * .08, -r * .28, 0], [r * .38, r * .3, 0]])
    elif kind == 'fail':
        mark = VGroup(Line([-r * .3, -r * .3, 0], [r * .3, r * .3, 0], **pen), Line([-r * .3, r * .3, 0], [r * .3, -r * .3, 0], **pen))
    elif kind == 'not verified':
        mark = Line([-r * .36, 0, 0], [r * .36, 0, 0], **pen)
    else:
        mark = VGroup(Circle(radius=r * .2, **pen).shift(UP * r * .22), Arc(radius=r * .36, start_angle=0.25, angle=PI - 0.5, **pen).move_to(DOWN * r * .3))
    word = label(kind, size, c if on else MUTED, weight=BOLD if on else NORMAL)
    row = VGroup(VGroup(dot, mark), word).arrange(RIGHT, buff=0.18)
    level(word, row[0].get_y())
    return VGroup(RoundedRectangle(corner_radius=0.08, width=row.width + 0.44, height=size / 100 * 1.5 + 0.28, stroke_color=c, stroke_width=3 if on else 1.5, fill_color=PANEL, fill_opacity=1).move_to([row.get_x(), row[0].get_y(), 0]), row)


# ------------------------------------------------ code, files, tables

class CodeBox(VGroup):
    def __init__(self, lines, size=BODY, numbered=True, head=None, width=None):
        super().__init__()
        if len(lines) > 8:
            raise ValueError('at most 8 lines of code on one screen')
        self.rows = [(f'{i}  ' if numbered else '') + s for i, s in enumerate(lines, 1)]
        self.numbered = numbered
        self.body = Text('\n'.join(self.rows), font=MONO, font_size=size, color=INK, line_spacing=0.75, disable_ligatures=True)
        if numbered:
            for i in range(1, len(lines) + 1):
                a = self._start(i)
                self.body[a:a + len(str(i))].set_color(MUTED)
        self.frame = panel(max(self.body.width + 0.7, width or 0), self.body.height + 0.6)
        self.body.move_to(self.frame).align_to(self.frame.get_left() + RIGHT * 0.35, LEFT)
        self.add(self.frame, self.body)
        if head:
            self.head = label(head, SMALL, MUTED).next_to(self.frame, UP, buff=0.16).align_to(self.frame, LEFT)
            self.add(self.head)

    def _start(self, n):
        return sum(len(r) + 1 for r in self.rows[:n - 1])        # Text keeps one entry for each space and line break

    def _seen(self, a, b):
        return VGroup(*(m for m in self.body[a:b] if len(m.points) and m.width > 1e-3))

    def line(self, n):
        """Line n without its number."""
        a = self._start(n)
        return self._seen(a + (len(str(n)) if self.numbered else 0), a + len(self.rows[n - 1]))

    def part(self, n, piece):
        """A piece of line n."""
        row, skip = self.rows[n - 1], len(str(n)) + 2 if self.numbered else 0
        a = self._start(n) + row.index(piece, skip)
        return self._seen(a, a + len(piece))


def code(lines, size=BODY, numbered=True, head=None, width=None):
    """Code, a data file or program output. Text stays INK; mark lines with target() or a status colour."""
    return CodeBox(lines, size, numbered, head, width)


def files(names, size=BODY):
    """File list: names in reading order, two spaces at the start for each level; folders end with /."""
    rows = VGroup()
    for i, n in enumerate(names):
        depth = (len(n) - len(n.lstrip())) // 2
        icon = Rectangle(width=0.36, height=0.26, stroke_color=LINE, stroke_width=2.5) if n.rstrip().endswith('/') else Rectangle(width=0.24, height=0.32, stroke_color=INK, stroke_width=2)
        row = VGroup(icon, label(n.strip(), size, font=MONO)).arrange(RIGHT, buff=0.22)
        level(row[1], icon.get_y())
        rows.add(row.shift(RIGHT * (0.6 * depth - row.get_left()[0]) + DOWN * (i * (size / 100 + 0.32) + icon.get_y())))
    return rows.center()


def table(rows, widths, size=SMALL, row_height=0.62):
    """Table; the first row is the head. A cell is a text or a mobject such as status('pass'). result[1][r][c] is a cell."""
    w, h = sum(widths), row_height * len(rows)
    rules, cells = VGroup(panel(w, h)), VGroup()
    for r, row in enumerate(rows):
        y = h / 2 - row_height * (r + 0.5)
        if r:
            rules.add(Line([-w / 2, y + row_height / 2, 0], [w / 2, y + row_height / 2, 0], stroke_color=LINE, stroke_width=3 if r == 1 else 1))
        x, line = -w / 2, VGroup()
        for cell, cw in zip(row, widths):
            m = label(cell, size, MUTED if r == 0 else INK) if isinstance(cell, str) else cell
            m.move_to([0, y, 0]).align_to([x + 0.2, 0, 0], LEFT)
            line.add(level(m, y) if isinstance(m, Text) else m)
            x += cw
        cells.add(line)
    return VGroup(rules, cells)


# ------------------------------------------------ drawings

def flow(items, size=SMALL, buff=0.75, direction=RIGHT):
    """Steps joined by arrows. result[0][i] is box i, result[1][i] the arrow after it."""
    boxes = VGroup()
    for s in items:
        t = label(s, size)
        boxes.add(VGroup(panel(t.width + 0.5, size / 100 + 0.5), level(t, 0)))
    boxes.arrange(direction, buff=buff)
    return VGroup(boxes, VGroup(*(arrow(a, b, direction) for a, b in zip(boxes, boxes[1:]))))


def arrow(a, b, direction=RIGHT, color=INK):
    return Arrow(a.get_edge_center(direction), b.get_edge_center(-direction), buff=0.08, color=color, stroke_width=4, tip_length=0.2, max_tip_length_to_length_ratio=0.35)


def window(width=6, height=3.8, name='Station Log Checker'):
    """Wireframe of an app window. Place the parts over it; write 'Illustration' in the caption."""
    body = panel(width, height, INK)
    bar = Line(body.get_corner(UL) + DOWN * 0.55, body.get_corner(UR) + DOWN * 0.55, stroke_color=INK, stroke_width=2)
    return VGroup(body, bar, label(name, NOTE).move_to(body.get_top() + DOWN * 0.28))


def button(text, size=SMALL):
    t = label(text, size)
    return VGroup(RoundedRectangle(corner_radius=0.08, width=t.width + 0.5, height=size / 100 + 0.34, stroke_color=INK, stroke_width=2), level(t, 0))


def compare(left, right, left_name, right_name, gap=0.9):
    """Two things side by side with a name above each, for example before and after."""
    pair = VGroup(*(VGroup(label(n, BODY, MUTED), m).arrange(DOWN, buff=0.3) for n, m in ((left_name, left), (right_name, right))))
    pair.arrange(RIGHT, buff=gap, aligned_edge=UP)
    x = pair[0].get_right()[0] + gap / 2
    return VGroup(pair, DashedLine([x, pair.get_top()[1], 0], [x, pair.get_bottom()[1], 0], stroke_color=LINE))


def chart(x_range, y_range, x_name, y_name, width=9, height=4, x_values=(), y_values=()):
    """Axes with numbers and names; result[0] is the Axes for c2p and plot."""
    ax = Axes(x_range=x_range, y_range=y_range, x_length=width, y_length=height, axis_config=dict(color=LINE, stroke_width=3, include_tip=False))
    nx, ny = numbers(ax.x_axis, x_values, NOTE, INK), numbers(ax.y_axis, y_values, NOTE, INK, LEFT)
    return VGroup(ax, nx, ny, label(x_name, SMALL, MUTED).next_to(VGroup(ax, nx), DOWN, buff=0.15), label(y_name, SMALL, MUTED).next_to(VGroup(ax, ny), UP, buff=0.15).align_to(ax, LEFT))


def plate(filename, lines, episode, size=BODY):
    """Closing drawing plate of an episode: the file it delivers, with a title block at the bottom right.
    It is already in place below title(); up to 5 lines."""
    body = panel(11.6, 4.5, INK)
    pitch = size / 100 + 0.36
    text = VGroup(*(level(label(s, size).align_to(body.get_left() + RIGHT * 0.5, LEFT), 0.4 + pitch * ((len(lines) - 1) / 2 - i)) for i, s in enumerate(lines)))

    def cell(s, least, font):
        t = label(s, SMALL, font=font)
        return VGroup(Rectangle(width=max(least, t.width + 0.4), height=0.62, stroke_color=INK, stroke_width=2), level(t, 0))

    block = VGroup(cell(episode, 1.6, FONT), cell(filename, 3, MONO)).arrange(RIGHT, buff=0)
    return VGroup(body, text, block.align_to(body, DR)).shift(UP * 0.1)


# ------------------------------------------------ the three effects: use one kind per screen

def lock(frame, run_time=0.6):
    """Target frame closes on a thing: self.play(lock(target(x)))."""
    return FadeIn(frame, scale=1.6, run_time=run_time)


def unfold(group, run_time=1.2):
    """Modules open one after another."""
    return LaggedStart(*(FadeIn(m, shift=DOWN * 0.3) for m in group), lag_ratio=0.35, run_time=run_time)


def scan(scene, mob, run_time=1.0):
    """A scan line passes from top to bottom and shows the thing. Plays by itself: scan(self, box)."""
    bar = Line([mob.get_left()[0] - 0.2, mob.get_top()[1], 0], [mob.get_right()[0] + 0.2, mob.get_top()[1], 0], stroke_color=INK, stroke_width=4)
    scene.add(bar)
    scene.play(FadeIn(mob), bar.animate.set_y(mob.get_bottom()[1]), run_time=run_time)
    scene.play(FadeOut(bar), run_time=0.2)
