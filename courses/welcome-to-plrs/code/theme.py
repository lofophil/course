"""Shared look of the teaching screens: dark navy, white text, one colour and one icon per field.

Rules for every screen
- Field colours mean the field and nothing else; every field also has its own icon and its name, so colour is never the only cue.
- Solid white = a person decides. Outlined box = a step of the work.
- One idea per screen. Body text 32 or larger, side notes 26 or larger.

    heading('Two names')                       title at the top left
    words('Free Windows tools', 36)            plain text
    icon('courses')                            line icon, about 1 unit high
    badge('courses')                           icon and name in the field colour
    step('Plan')                               outlined box of a flow chart
    link(a, b, color)                          arrow from box a to box b
    gate('approves', link)                     person marker above an arrow
    stamp('not verified')                      dashed label
    page(asset('ep01/site_tools.png'), (0, 0, 2400, 900), 12)    part of a screenshot, 12 units wide
    target(page, (1840, 20, 1920, 75), color)  box around a place on that screenshot, in screenshot pixels
    card('Full videos', 'YouTube: PL&RS', 'youtube.com/@Phil_RS')    entry on the last screen
    card('Short videos', 'YouTube Shorts · TikTok', more='Instagram · Facebook · X')
"""
from manim import *

from stage import FONT, LEFT_EDGE, MONO, TOP_EDGE

BACKGROUND = '#07111F'
INK = '#F4F7FB'       # text, and the decisions of a person
SOFT = '#9FB0C6'      # outlines and side notes
PANEL = '#12233A'     # inside of boxes

# Okabe-Ito colours: they stay apart for colour-blind viewers
FIELDS = dict(
    research=('Research', '#56B4E9'),
    software=('Software', '#E69F00'),
    news=('News', '#1FBF92'),
    courses=('Courses', '#F0E442'),
    micro=('Micro videos', '#DD8FBC'),
)
TITLE, BODY, NOTE = 44, 34, 26


def tint(field):
    return FIELDS[field][1]


def words(text, size=BODY, color=INK, bold=False, font=FONT):
    return Text(text, font=font, font_size=size, color=color, weight=BOLD if bold else NORMAL)


def heading(text, size=TITLE):
    t = words(text, size, bold=True)
    return t.move_to([LEFT_EDGE + 0.3 + t.width / 2, TOP_EDGE - 0.55, 0])


def code(text, size=30, color=INK):
    """Addresses and commands, in a fixed-width font."""
    return words(text, size, color, font=MONO)


# ------------------------------------------------ icons

def icon(field, height=1.0, color=None):
    c = color or tint(field)
    line = dict(color=c, stroke_width=5)
    if field == 'research':      # magnifying glass
        g = VGroup(Circle(0.34, **line), Line([0.25, -0.25, 0], [0.56, -0.56, 0], color=c, stroke_width=9))
    elif field == 'software':    # program window
        g = VGroup(RoundedRectangle(width=1.25, height=0.95, corner_radius=0.1, **line), Line([-0.62, 0.2, 0], [0.62, 0.2, 0], **line),
                   Dot([-0.44, 0.34, 0], 0.045, color=c), Dot([-0.28, 0.34, 0], 0.045, color=c))
    elif field == 'news':        # globe
        g = VGroup(Circle(0.5, **line), Ellipse(width=0.44, height=1.0, **line), Line([-0.5, 0, 0], [0.5, 0, 0], **line))
    elif field == 'courses':     # open book
        left = Polygon([0, 0.3, 0], [-0.62, 0.45, 0], [-0.62, -0.3, 0], [0, -0.45, 0], **line)
        g = VGroup(left, left.copy().flip(UP).move_to([0.31, 0, 0]))
    elif field == 'micro':       # upright screen with a play sign
        g = VGroup(RoundedRectangle(width=0.66, height=1.05, corner_radius=0.1, **line),
                   Polygon([-0.1, 0.17, 0], [-0.1, -0.17, 0], [0.19, 0, 0], color=c, fill_opacity=1, stroke_width=0))
    else:
        raise ValueError(f'No such field: {field}')
    return g.scale_to_fit_height(height).move_to(ORIGIN)


def badge(field, size=36, height=0.8):
    return VGroup(icon(field, height), words(FIELDS[field][0], size, tint(field), bold=True)).arrange(RIGHT, buff=0.3)


def person(height=0.7, color=INK):
    head = Circle(0.17, color=color, fill_opacity=1, stroke_width=0)
    body = Intersection(Circle(0.34), Rectangle(width=1, height=0.4).shift(UP * 0.2), color=color, fill_opacity=1, stroke_width=0)
    return VGroup(head, body.next_to(head, DOWN, buff=0.05)).scale_to_fit_height(height)


# ------------------------------------------------ flow chart

def step(text, width=2.16,height=1.05, size=30):
    box = RoundedRectangle(width=width, height=height, corner_radius=0.14, color=SOFT, stroke_width=3, fill_color=PANEL, fill_opacity=1)
    return VGroup(box, words(text, size).move_to(box))


def link(a, b, color=SOFT):
    return Arrow(a.get_right(), b.get_left(), buff=0.08, color=color, stroke_width=6, tip_length=0.22, max_stroke_width_to_length_ratio=20, max_tip_length_to_length_ratio=0.5)


def gate(text, over, rise=1.0):
    """A decision of a person, standing on the arrow `over`."""
    foot = over.get_center() + UP * 0.12
    pole = Line(foot, foot + UP * rise, color=INK, stroke_width=4)
    label = words(text, NOTE, BACKGROUND, bold=True)
    plate = RoundedRectangle(width=label.width + 0.4, height=0.56, corner_radius=0.12, color=INK, fill_opacity=1, stroke_width=0)
    plate.next_to(pole, UP, buff=0)
    return VGroup(pole, plate, label.move_to(plate), person().next_to(plate, UP, buff=0.12))


def stamp(text, size=BODY):
    label = words(text, size, bold=True)
    return VGroup(DashedVMobject(RoundedRectangle(width=label.width + 0.6, height=label.height + 0.5, corner_radius=0.12, color=INK, stroke_width=4), num_dashes=44), label)


# ------------------------------------------------ screenshots and addresses

def page(path, part, width):
    """The part (left, top, right, bottom) of a screenshot, in pixels of the original file."""
    whole = ImageMobject(path)
    x0, y0, x1, y1 = part
    shown = ImageMobject(whole.pixel_array[y0:y1, x0:x1]).scale_to_fit_width(width)
    shown.part = part
    return shown


def target(shown, area, color=INK, room=0.1):
    """A box around `area` (same pixels as in page()). Call it after the page is in its final place."""
    x0, y0, x1, y1 = shown.part
    k = shown.width / (x1 - x0)
    a, b, c, d = area
    box = RoundedRectangle(width=(c - a) * k + 2 * room, height=(d - b) * k + 2 * room, corner_radius=0.08, color=color, stroke_width=7)
    return box.move_to(shown.get_corner(UL) + RIGHT * ((a + c) / 2 - x0) * k + DOWN * ((b + d) / 2 - y0) * k)


def card(what, where, address='', more='', color=SOFT, width=12.8, height=1.6):
    """What you find, where it is, and an address or a second line of names. Keep `what` under 20 letters, `where` under 30."""
    box = RoundedRectangle(width=width, height=height, corner_radius=0.16, color=color, stroke_width=3, fill_color=PANEL, fill_opacity=1)
    first = words(what, 30, SOFT)
    first.move_to(box.get_left() + RIGHT * (0.4 + first.width / 2))
    rest = VGroup(words(where, 32, bold=True))
    if more:
        rest.add(words(more, 32, bold=True))
    if address:
        rest.add(code(address, 28))
    rest.arrange(DOWN, buff=0.2, aligned_edge=LEFT).move_to(box)
    rest.shift(RIGHT * (box.get_left()[0] + 5.0 - rest.get_left()[0]))
    return VGroup(box, first, rest)
