"""Look of all teaching boards of the series.

Five colours, each with one meaning and one shape, so nobody has to rely on colour alone:
    BACKGROUND  dark navy
    INK         warm white   text, arrows
    PERSON      amber        what a person decides: diamonds, person icon, the one word to look at
    MACHINE     sky blue     what AI and programs do: rounded boxes, files
    QUIET       grey blue    secondary text, frames, things that are over
A problem is shown by cross() or a dashed frame, never by a new colour.

Sizes: H1 title, H2 heading, BODY normal text, NOTE labels and sources (the smallest)."""
from stage import *

BACKGROUND = '#13202F'
INK = '#F8F4EA'
PERSON = '#FFB84D'
MACHINE = '#62BDF5'
QUIET = '#A3B4C4'
H1, H2, BODY, NOTE = 44, 36, 32, 24


# ------------------------------------------------ text

def words(text, size=BODY, color=INK, bold=False, width=None):
    """One line (or lines split by \\n) of text; `width` shrinks it only if it is too wide."""
    t = Text(text, font=FONT, font_size=size, color=color, weight=BOLD if bold else NORMAL, line_spacing=0.9)
    if width and t.width > width:
        t.scale_to_fit_width(width)
    return t


def seat(t, y, x=None):
    """Put the baseline of t (its last line) at height y, and its left edge at x. Texts seated at the same y look level;
    texts that are only centred do not, because letters like g and p move the centre."""
    probe = Text('x' + t.original_text.split('\n')[-1].strip(), font=t.font, font_size=t.font_size, weight=t.weight)
    below = probe[0].get_bottom()[1] - probe.get_bottom()[1]
    t.shift(UP * (y - below - t.get_bottom()[1]))
    return t if x is None else t.set_x(x, LEFT)


def title(text):
    """Title of a board, top left, with a short amber bar."""
    bar = Rectangle(width=0.12, height=0.62, stroke_width=0, fill_color=PERSON, fill_opacity=1).move_to([-6.54, 3.3, 0])
    return VGroup(bar, seat(words(text, H1, bold=True, width=12.6), 3.08, -6.23))


def note(text):
    """Source, date or 'Teaching example', in the lower left corner above the subtitles."""
    return words(text, NOTE, QUIET, width=13).move_to([-6.6, -2.7, 0], aligned_edge=LEFT)


def bullets(items, size=BODY, gap=0.42):
    """Short lines with a square in front. Returns a group of rows: show them one by one."""
    rows = VGroup()
    for item in items:
        dot = Square(0.16, stroke_width=0, fill_color=PERSON, fill_opacity=1)
        y = -len(rows) * (size * 0.0105 + gap)
        rows.add(VGroup(dot.move_to([0, y + size * 0.0045, 0]), seat(words(item, size), y, 0.4)))
    return rows.move_to(ORIGIN)


def formula(*parts, size=48):
    """A formula from pieces: formula('trust', '=', ('evidence', PERSON)). A tuple gives a piece its colour."""
    row = VGroup(*(words(p, size) if isinstance(p, str) else words(p[0], size, p[1], bold=True) for p in parts)).arrange(RIGHT, buff=0.28)
    for t in row:
        if any(c.isalnum() for c in t.original_text):   # signs such as = stay in the middle
            seat(t, -size * 0.0045)
    return row


def code(text, size=28, width=12.4):
    """A command or a small file in a dark panel. Lines starting with # are quiet."""
    rows = VGroup(*(Text(line or ' ', font=MONO, font_size=size, color=QUIET if line.lstrip().startswith('#') else INK) for line in text.split('\n')))
    pitch, indent = size / 48 * 0.75, size / 48 * 0.36
    for i, (row, line) in enumerate(zip(rows, text.split('\n'))):
        if line.strip():
            seat(row, -i * pitch, (len(line) - len(line.lstrip())) * indent)
    if rows.width > width - 0.7:
        rows.scale_to_fit_width(width - 0.7)
    panel = RoundedRectangle(corner_radius=0.12, width=rows.width + 0.7, height=rows.height + 0.6, stroke_color=QUIET, stroke_width=2, fill_color=BLACK, fill_opacity=0.35)
    return VGroup(panel, rows.move_to(panel))


# ------------------------------------------------ workflow parts

def step(name, width=2.1, height=1.1, color=MACHINE, size=BODY):
    """A step done by AI or a program: rounded box."""
    box = RoundedRectangle(corner_radius=0.16, width=width, height=height, stroke_color=color, stroke_width=4, fill_color=color, fill_opacity=0.14)
    return VGroup(box, words(name, size, bold=True, width=width - 0.3).move_to(box))


def gate(name, size=2.1):
    """A decision of a person: filled amber diamond with dark text."""
    d = Square(size / np.sqrt(2), stroke_width=0, fill_color=PERSON, fill_opacity=1).rotate(PI / 4)
    return VGroup(d, words(name, 28, BACKGROUND, bold=True, width=size * 0.66).move_to(d))


def person(height=0.9, color=PERSON):
    """Icon of a person: head and shoulders."""
    head = Circle(0.23, stroke_width=0, fill_color=color, fill_opacity=1)
    body = AnnularSector(inner_radius=0, outer_radius=0.42, angle=PI, stroke_width=0, fill_color=color, fill_opacity=1).next_to(head, DOWN, buff=0.06)
    return VGroup(head, body).scale_to_fit_height(height)


def file(name, height=1.2, color=MACHINE):
    """A file with a folded corner and its name below."""
    w, h, c = height * 0.76, height, height * 0.24
    page = Polygon([0, 0, 0], [w, 0, 0], [w, h - c, 0], [w - c, h, 0], [0, h, 0], stroke_color=color, stroke_width=4, fill_color=color, fill_opacity=0.14)
    fold = VMobject(stroke_color=color, stroke_width=4).set_points_as_corners([[w - c, h, 0], [w - c, h - c, 0], [w, h - c, 0]])
    lines = VGroup(*(Line([w * 0.2, h * k, 0], [w * 0.8, h * k, 0], stroke_color=color, stroke_width=3) for k in (0.22, 0.38, 0.54)))
    icon = VGroup(page, fold, lines)
    return VGroup(icon, words(name, NOTE).next_to(icon, DOWN, buff=0.15))


def arrow(a, b, color=INK, side=RIGHT, dashed=False):
    """Straight arrow from the `side` of a to the opposite side of b."""
    start, end = a.get_edge_center(side) + side * 0.08, b.get_edge_center(-side) - side * 0.08
    line = Line(start, end, stroke_color=color, stroke_width=5)
    if dashed:
        line = DashedLine(start, end, stroke_color=color, stroke_width=5, dash_length=0.14)
    tip = Triangle(stroke_width=0, fill_color=color, fill_opacity=1).scale_to_fit_height(0.24).rotate(angle_of_vector(end - start) - PI / 2).move_to(end - normalize(end - start) * 0.1)
    return VGroup(line, tip)


# ------------------------------------------------ marks

def tick(size=0.5, color=INK):
    return VMobject(stroke_color=color, stroke_width=8).set_points_as_corners([[-0.5, 0, 0], [-0.12, -0.4, 0], [0.55, 0.45, 0]]).scale_to_fit_height(size)


def cross(size=0.5, color=INK):
    return VGroup(Line(UL, DR, stroke_color=color, stroke_width=8), Line(UR, DL, stroke_color=color, stroke_width=8)).scale_to_fit_height(size)


def callout(target, text, side=UP, gap=0.7, size=NOTE + 4):
    """A label with a thin line to `target`."""
    t = words(text, size, PERSON, bold=True).next_to(target, side, buff=gap)
    return VGroup(Line(t.get_edge_center(-side) - side * 0.08, target.get_edge_center(side) + side * 0.08, stroke_color=PERSON, stroke_width=3), t)


def frame(target, color=PERSON, buff=0.18, dashed=False):
    """A frame around what is being talked about."""
    box = RoundedRectangle(corner_radius=0.12, width=target.width + 2 * buff, height=target.height + 2 * buff, stroke_color=color, stroke_width=4).move_to(target)
    return DashedVMobject(box, num_dashes=48) if dashed else box


# ------------------------------------------------ tables, comparisons, axes, timelines

def table(rows, widths, size=26, height=0.72):
    """rows[0] is the head. Returns a group of rows: show them one by one. `widths` in units, together at most 13.2."""
    out = VGroup()
    for i, row in enumerate(rows):
        line, x = VGroup(), 0
        back = Rectangle(width=sum(widths), height=height, stroke_width=0, fill_color=MACHINE, fill_opacity=0.22 if i == 0 else 0.07 * (i % 2 == 0))
        line.add(back)
        for cell, w in zip(row, widths):
            t = words(cell, size, bold=i == 0, width=w - 0.4)
            line.add(seat(t, -size * 0.005, x - sum(widths) / 2 + 0.2))
            x += w
        out.add(line.shift(DOWN * i * (height + 0.06)))
    return out.move_to(ORIGIN)


def compare(left, right, width=6.2):
    """Two panels side by side; each is (heading, [lines]). Returns VGroup(left panel, right panel)."""
    out, bodies = VGroup(), [bullets(lines, 28) for _, lines in (left, right)]
    for b in bodies:
        if b.width > width - 0.7:
            b.scale_to_fit_width(width - 0.7)
    height = max(b.height for b in bodies) + 2.0
    for (heading, _), body, color in zip((left, right), bodies, (QUIET, PERSON)):
        box = RoundedRectangle(corner_radius=0.16, width=width, height=height, stroke_color=color, stroke_width=4)
        top = box.get_top()[1]
        h = seat(words(heading, H2, color, bold=True, width=width - 0.6), top - 0.8)
        dot = body[0][0]   # the first square, so that the first lines of both panels are level
        body.shift(UP * (top - 1.45 - dot.get_y())).set_x(box.get_left()[0] + 0.35, LEFT)
        out.add(VGroup(box, h, body))
    return out.arrange(RIGHT, buff=0.5).move_to([0, 0.2, 0])


def axes(x_range, y_range, x_label, y_label, width=10, height=4, x_text=str, y_text=str):
    """Axes with numbers and labels. Ranges are (first, last, step). Returns (group, Axes): plot with the second."""
    ax = Axes(x_range=x_range, y_range=y_range, x_length=width, y_length=height, tips=False, axis_config=dict(color=QUIET, stroke_width=3))
    xs, ys = (np.arange(r[0], r[1] + r[2] / 2, r[2]).round(6) for r in (x_range, y_range))
    plain = lambda f: (lambda v: f(int(v) if float(v).is_integer() else float(v)))
    nx = numbers(ax.x_axis, xs, NOTE, INK, DOWN, plain(x_text))
    ny = numbers(ax.y_axis, ys, NOTE, INK, LEFT, plain(y_text))
    lx = words(x_label, NOTE, QUIET).next_to(nx, DOWN, buff=0.15)
    ly = words(y_label, NOTE, QUIET).next_to(ax.y_axis, UP, buff=0.25).align_to(ny, LEFT)
    return VGroup(ax, nx, ny, lx, ly), ax


def timeline(marks, width=12):
    """A line with marks [(position 0–1, label), …], labels in turn above and below. Returns (line, group of marks)."""
    line = Line(LEFT * width / 2, RIGHT * width / 2, stroke_color=QUIET, stroke_width=6)
    out = VGroup()
    for i, (at, label) in enumerate(marks):
        dot = Dot(line.point_from_proportion(at), radius=0.13, color=PERSON)
        out.add(VGroup(dot, words(label, NOTE + 2).next_to(dot, DOWN if i % 2 else UP, buff=0.3)))
    return line, out
