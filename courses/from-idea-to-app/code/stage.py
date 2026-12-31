"""AI Course · base class of every shot. The program copies this file next to the scenes; do not edit the copy.

Each shot of the script is one class named after it (s03 -> S03) with a method play_shot():

    from stage import *
    from theme import *

    class S03(Shot):
        def play_shot(self):
            title = Text('NDVI', font=FONT, font_size=60)
            self.play(Write(title))            # starts with the shot
            self.at(2)                         # waits until sentence 2 begins
            self.play(title.animate.shift(UP * 2), run_time=self.left(2))   # lasts as long as sentence 2

Sentences are counted from 1. Never write absolute seconds: the voice decides them. What is on the screen when
play_shot() ends stays until the shot is over."""
import json, os, random
from pathlib import Path
import numpy as np
from manim import *

JOB = json.loads(Path(os.environ['COURSE_JOB']).read_text(encoding='utf-8'))
FONT, MONO = 'Microsoft YaHei', 'Consolas'
WIDE, HIGH = 14.222, 8.0
LEFT_EDGE, RIGHT_EDGE, TOP_EDGE = -6.8, 6.8, 3.75
BOTTOM_EDGE = -2.95        # below this line are the subtitles
SMALLEST = 20              # font size that can still be read on a phone


def asset(name):
    """Path of a picture in 05_Images/<run>/assets."""
    p = Path(JOB['assets'], name).resolve()
    if not p.is_relative_to(Path(JOB['assets']).resolve()) or not p.is_file():
        raise ValueError(f'没有这个素材：{name}')
    return str(p)


def numbers(line, values, font_size=24, color=WHITE, direction=None, text=str):
    """Labels for a NumberLine or an axis. There is no LaTeX here, so include_numbers cannot be used."""
    return VGroup(*(Text(text(v), font=FONT, font_size=font_size, color=color).next_to(line.n2p(v), DOWN if direction is None else direction, buff=0.18) for v in values))


class Shot(Scene):
    def setup(self):
        self.shot = type(self).__name__.lower()
        info = JOB['shots'][self.shot]
        self.seconds, self.lines = info['seconds'], info['lines']   # lines: [[start, end, text], …]
        random.seed(7)
        np.random.seed(7)
        self.found, self.last = {}, set()
        self.still = self.rest = 0.0

    def play_shot(self):
        raise NotImplementedError(f'{type(self).__name__} 没有写 play_shot()')

    def construct(self):
        self.play_shot()
        end = self.now
        if self.now < self.seconds - 1e-3:
            self.wait(self.seconds - self.now)
        if end > self.seconds + 0.4:
            self.found['late'] = f'动画比配音长 {end - self.seconds:.1f} 秒'
        if not self.mobjects:
            self.found['empty'] = '镜头结束时画面是空的'
        Path(JOB['reports'], self.shot + '.json').write_text(json.dumps(dict(end=round(end, 2), seconds=self.seconds, still=round(self.still, 1), problems=list(self.found.values())), ensure_ascii=False), encoding='utf-8')

    # ------------------------------------------------ time

    @property
    def now(self):
        return float(self.renderer.time)

    def until(self, t):
        if t - self.now > 1 / config.frame_rate:
            self.wait(t - self.now)

    def _line(self, n):
        if not 1 <= n <= len(self.lines):
            raise ValueError(f'{self.shot} 只有 {len(self.lines)} 句，没有第 {n} 句')
        return self.lines[n - 1]

    def at(self, n, after=0.0):
        """Wait until sentence n begins (and `after` seconds more)."""
        self.until(self._line(n)[0] + after)

    def left(self, n=None, least=0.3):
        """Seconds until sentence n ends; without n until the shot ends. For run_time."""
        return max((self._line(n)[1] if n else self.seconds) - self.now, least)

    # ------------------------------------------------ what a viewer could not read

    def play(self, *args, **kw):
        if args and all(isinstance(a, Wait) for a in args):  # wait() comes through here too
            return super().play(*args, **kw)
        self.rest = 0.0
        super().play(*args, **kw)
        self.inspect()

    def wait(self, *args, **kw):
        begin = self.now
        super().wait(*args, **kw)
        self.rest = 0.0 if any(getattr(m, 'updaters', None) for top in self.mobjects for m in top.get_family()) else self.rest + self.now - begin
        self.still = max(self.still, self.rest)
        self.inspect(rest=True)

    def _texts(self):
        out, seen = [], set()
        for top in self.mobjects:
            for m in top.get_family():
                if id(m) in seen or not isinstance(m, (Text, MarkupText)):
                    continue
                seen.update(id(x) for x in m.get_family())
                shown = [x for x in m.get_family() if len(x.points) and max(x.get_fill_opacity(), x.get_stroke_opacity() if x.get_stroke_width() else 0) > 0.35]
                if not shown:
                    continue
                pts = np.concatenate([x.points for x in shown])
                out.append((m, str(getattr(m, 'original_text', None) or m.text)[:24], pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()))
        return out

    def _note(self, key, text):
        self.found.setdefault(key, f'{self.now:.1f} 秒：{text}')

    def inspect(self, rest=False):
        texts, near = self._texts(), set()
        for m, t, x0, x1, y0, y1 in texts:
            if x0 < -WIDE / 2 or x1 > WIDE / 2 or y1 > HIGH / 2 or y0 < -HIGH / 2:
                self._note(('out', t), f'文字「{t}」超出画面')
            elif y0 < BOTTOM_EDGE - 0.05:
                self._note(('low', t), f'文字「{t}」压到字幕区（下边缘 {y0:.2f}，应高于 {BOTTOM_EDGE}）')
            size = getattr(m, 'font_size', None)
            if size and size < SMALLEST - 0.5:
                self._note(('small', t), f'文字「{t}」太小（{size:.0f}，至少 {SMALLEST}）')
        for i, (a, t, ax0, ax1, ay0, ay1) in enumerate(texts):
            for b, u, bx0, bx1, by0, by1 in texts[i + 1:]:
                if t == u:
                    continue
                shared = max(min(ax1, bx1) - max(ax0, bx0), 0) * max(min(ay1, by1) - max(ay0, by0), 0)
                least = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                if least > 1e-4 and shared / least > 0.3:
                    near.add((t, u))
        for t, u in near & self.last if not rest else near:   # still there after the next movement, or while the picture rests
            self._note(('over', t, u), f'文字「{t}」和「{u}」重叠')
        self.last = near
