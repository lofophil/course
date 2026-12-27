"""The real programs on a very small lesson: Kokoro voices, Manim, FFmpeg, Edge. No AI account is used and nothing is sent.
Takes about a minute. The pictures and moving people are only drawn here; test_6 makes them with the real models of studio/ and
needs the graphics card for about ten minutes, so it only runs when it is named:
    … test_course_real.py <folder> Real.test_6_real_people

Run:  C:\\ProgramData\\miniconda3\\python.exe -I -B 08_AI_Course/engine/test_course_real.py [folder to keep the results]"""
import sys, os, json, shutil, time, unittest, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]
KEEP = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else None
TMP = KEEP or Path(tempfile.mkdtemp(prefix='aiwf_course_'))
import course_media as m
import course_gen as gen
from common import read_json, write_json

CFG = json.loads((HERE.parent / 'config/course.json').read_text(encoding='utf-8'))
RUN, ROOT = 'E-20260101-000000', TMP
THEME = '''from manim import *
BACKGROUND = '#0f1f33'
INK, ACCENT, SECOND = '#f4f7fb', '#ffb454', '#5cc8ff'
'''
SCENES = '''from stage import *
from theme import *

class S02(Shot):
    def play_shot(self):
        title = Text('What is NDVI?', font=FONT, font_size=72, color=INK)
        self.play(Write(title), run_time=1.2)
        self.at(2)
        self.play(title.animate.scale(0.6).to_edge(UP), run_time=0.8)
        leaf = Circle(1.2, color=ACCENT, fill_opacity=0.7)
        self.play(GrowFromCenter(leaf), run_time=self.left(2))

class S03(Shot):
    def play_shot(self):
        axes = Axes(x_range=[0, 4, 1], y_range=[0, 1, 0.5], x_length=8, y_length=4, axis_config=dict(color=INK)).shift(UP * 0.4)
        self.play(Create(axes), FadeIn(numbers(axes.x_axis, [1, 2, 3], color=INK)), run_time=1)
        curve = axes.plot(lambda x: 0.1 + 0.8 / (1 + np.exp(-4 * (x - 2))), color=SECOND)
        self.play(Create(curve), run_time=self.left(1))
        self.at(2)
        word = Text('high near infrared', font=FONT, font_size=36, color=ACCENT).next_to(axes, UP, buff=0.1)
        self.play(FadeIn(word), run_time=0.6)
'''
CAST = ['maya', 'ben']
LESSON = dict(id='ep01', title='What is NDVI', lexicon={'NDVI': 'N D V I'}, chapters=[
    dict(title='Problem', shots=[dict(id='s01', kind='talk', who='maya', set='office', say=['Your field looks green, but it is already thirsty.'], show='Maya 对着镜头说话'),
                                 dict(id='s02', kind='board', who='maya', say=['This episode answers one question: what is NDVI?', 'One number tells you how dense the plants are.'], show='标题，再出现一片叶子')]),
    dict(title='Idea', shots=[dict(id='s03', kind='board', who='ben', say=['A healthy leaf reflects most of the near infrared light.', {'pause': 1.5}, 'So a big difference means dense plants.'], show='反射率曲线'),
                              dict(id='s04', kind='scene', who='ben', set='office', people=['maya', 'ben'], say=['They look at the picture together.'], show='两人看电脑')])])
LOOK = dict(style='Natural cinematic colours, soft contrast, 35 mm lens.',
            people=dict(maya=dict(look='A woman of about 38 with light olive skin, an oval face and shoulder-length dark brown wavy hair.', wear='a plain dark green cotton shirt over a white T-shirt.'),
                        ben=dict(look='A man of about 45 with fair skin, a square face, short grey hair and a trimmed grey beard.', wear='a faded blue denim work shirt.')),
            sets=dict(office=dict(prompt='A small bright office in a farm building with a wooden desk in the middle, a closed laptop on it, shelves with folders at the back and a large window on the left showing green paddocks, morning light.')))
BOARD = dict(id='ep01', shots=[
    dict(id='s01', size='medium close-up', frame='maya sits behind the wooden desk in the centre of the picture, turned slightly to the left, looking at the camera, calm and attentive, hands resting on the desk.', motion='She speaks calmly and tilts her head a little. Static camera.'),
    dict(id='s04', size='medium shot', frame='maya sits on the left side of the desk and ben stands on the right side, both look down at the closed laptop between them.', motion='He points at the laptop and she nods slowly. Slow push-in.')])
VOICE = {v['id']: v for v in CFG['voices']}
VOICES = dict(maya=VOICE['heart'], ben=VOICE['michael'])
QUIET = lambda t: None


def put(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text if isinstance(text, str) else json.dumps(text, ensure_ascii=False), encoding='utf-8')
    return p


class Drawn:
    """Stands in for the graphics card: a coloured picture, and the picture moving for as long as it is asked to."""
    def __init__(self):
        self.made, self.stop = [], lambda: False

    def studio(self):
        return self

    def close(self):
        pass

    def picture(self, prompt, target, width=1280, height=720, seed=1):
        from PIL import Image
        self.made.append(Path(target).name)
        target.parent.mkdir(parents=True, exist_ok=True)
        im = Image.radial_gradient('L').resize((width, height))
        Image.merge('RGB', (im, im.rotate(90).resize((width, height)), Image.new('L', (width, height), seed % 200))).save(target)

    def edit(self, prompt, pictures, target, width=1280, height=720, seed=1):
        assert all(Path(p).is_file() for p in pictures) and 1 <= len(pictures) <= 3 and 'Picture 1 shows' in prompt
        self.picture(prompt, target, width, height, seed)

    def move(self, prompt, picture, sound, seconds, target, width=832, height=480, seed=1, scale=1.0):
        assert m.load_wav(sound).size >= seconds * m.RATE
        self.made.append((Path(picture).stem, scale))
        m.execute([m.tools()['ffmpeg'], '-v', 'error', '-y', '-loop', '1', '-i', picture, '-vf', f'scale={width}:{height},hue=H=t', '-t', str((sum(gen.pieces(seconds)) - gen.OVERLAP * (len(gen.pieces(seconds)) - 1)) / gen.FPS), '-r', '25', '-pix_fmt', 'yuv420p', target], Path(target).parent, 5)


class Real(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        put(f'04_Code/{RUN}/theme.py', THEME)
        put(f'04_Code/{RUN}/scenes/ep01.py', SCENES)
        put(f'09_Documents/{RUN}/episodes/ep01.json', LESSON)
        put(f'09_Documents/{RUN}/look/look.json', LOOK)
        put(f'09_Documents/{RUN}/shots/ep01.json', BOARD)

    @classmethod
    def tearDownClass(cls):
        if not KEEP:
            shutil.rmtree(TMP, ignore_errors=True)

    def test_1_environment(self):
        found = m.environment_check(CFG, ROOT / 'env')
        self.assertEqual([x for x in found if not x['ok']], [])

    def test_2_lesson(self):
        self.assertEqual(m.episode_problems(LESSON, 'ep01', CAST, dict(CFG['limits'], board_share=0.8), seconds=(15, 60), sets=['office']) + m.look_problems(LOOK, CAST) + m.boards_problems(BOARD, 'ep01', LESSON), [])
        t = m.make_voice(ROOT, RUN, 'ep01', VOICES, 'normal')
        self.assertTrue(12 < t['seconds'] < 30, t['seconds'])
        self.assertEqual([len(s['lines']) for s in t['shots']], [1, 2, 2, 1])
        self.assertGreater(t['shots'][2]['lines'][1][0] - t['shots'][2]['lines'][0][1], 1.7)  # the pause is really there
        sub = m.paths(ROOT, RUN, 'ep01')['srt'].read_text(encoding='utf-8')
        self.assertIn('NDVI?', sub)
        self.assertNotIn('N D V I', sub)
        crew = Drawn()
        self.assertEqual(m.make_cast(ROOT, RUN, LOOK, crew) + m.make_keys(ROOT, RUN, 'ep01', CFG, crew), [])
        self.assertEqual(crew.made, ['maya.png', 'ben.png', 'office.png', 's01.png', 's04.png'])
        bad, r = m.make_film(ROOT, RUN, 'ep01', CFG, crew)
        self.assertEqual((bad, crew.made[5:]), ([], [('s01', 1.0), ('s04', 0.0)]))
        self.assertEqual((r['width'], r['height'], r['shots']), (1920, 1080, 4))
        self.assertAlmostEqual(r['loudness'], -16, delta=1.5)
        self.assertAlmostEqual(r['seconds'], t['seconds'], delta=0.3)
        folder = m.paths(ROOT, RUN, 'ep01')['frames']
        self.assertEqual((len(list(folder.glob('s0*.jpg'))), len(list(folder.glob('sheet-*.jpg')))), (len(list(folder.glob('s0*.jpg'))), 1))
        self.assertGreaterEqual(len(list(folder.glob('s0*.jpg'))), 6)
        film, at = m.paths(ROOT, RUN, 'ep01')['film'], time.monotonic()
        mark = film.stat().st_mtime_ns
        self.assertEqual(m.make_voice(ROOT, RUN, 'ep01', VOICES, 'normal'), t)  # nothing changed, nothing is made again
        self.assertEqual(m.make_film(ROOT, RUN, 'ep01', CFG, crew), ([], r))
        self.assertEqual(m.make_cast(ROOT, RUN, LOOK, crew) + m.make_keys(ROOT, RUN, 'ep01', CFG, crew), [])
        self.assertEqual(len(crew.made), 7)
        self.assertEqual(film.stat().st_mtime_ns, mark)
        self.assertLess(time.monotonic() - at, 3)
        put(f'09_Documents/{RUN}/shots/ep01.json', dict(BOARD, shots=[BOARD['shots'][0], dict(BOARD['shots'][1], motion='He points at the laptop and both nod. Static camera.')]))
        self.assertEqual(m.make_film(ROOT, RUN, 'ep01', CFG, crew)[0], [])
        self.assertEqual(crew.made[7:], [('s04', 0.0)])  # only the shot that changed
        spec = {'episode': 'ep01', 'from': 's01', 'to': 's03', 'title': 'One number shows how dense plants are'}
        self.assertEqual(m.short_problems([spec], {'ep01': t}, [5, 60]), [])
        m.make_short(ROOT, RUN, spec, CFG, lambda: False, print if KEEP else lambda t: None)
        v, a, sec = m.probe(ROOT / f'07_Videos/{RUN}/shorts/ep01.mp4')
        self.assertEqual((v['width'], v['height'], a['codec_name']), (1080, 1920, 'aac'))
        picture = next(folder.glob('s02-*.jpg')).name
        put(f'09_Documents/{RUN}/publish/handout.md', f'# What is NDVI\n\n## Idea\n\nHealthy leaves reflect near infrared light.\n\n![Reflectance](../../../05_Images/{RUN}/frames/ep01/{picture})\n\n| Land | NDVI |\n|---|---|\n| Forest | high |\n')
        self.assertEqual(m.handout_problems(ROOT, RUN), [])
        pdf = m.make_pdf(ROOT, RUN, 'What is NDVI', lambda: False, lambda t: None)
        self.assertGreater(pdf.stat().st_size, 20000)

    def test_3_mistakes_are_found(self):
        boards = [dict(LESSON['chapters'][0]['shots'][1], id=f's0{n}') for n in (1, 2, 3)]
        put(f'09_Documents/{RUN}/episodes/ep02.json', dict(LESSON, id='ep02', chapters=[dict(title='One', shots=boards)]))
        t = m.make_voice(ROOT, RUN, 'ep02', dict(maya=VOICE['george']), 'fast')
        wrong = '''from stage import *
from theme import *
class S01(Shot):
    def play_shot(self):
        a, b = Text('很长很长的一行文字会超出画面右边', font=FONT, font_size=60).shift(RIGHT * 5), Text('压到字幕', font=FONT, font_size=40).shift(DOWN * 3.4)
        self.play(FadeIn(a), FadeIn(b))
class S02(Shot):
    def play_shot(self):
        self.play(FadeIn(Text('第一行', font=FONT)), FadeIn(Text('第二行', font=FONT)), FadeIn(Text('小字', font=FONT, font_size=11).shift(UP * 2)))
        self.wait(self.seconds + 2)
class S03(Shot):
    def play_shot(self):
        self.play(FadeIn(Text(没有定义, font=FONT)))
'''
        put(f'04_Code/{RUN}/scenes/ep02.py', wrong)
        bad, _ = m.make_film(ROOT, RUN, 'ep02', CFG, Drawn())
        text = '\n'.join(bad)
        for want in ('超出画面', '压到字幕区', '「第一行」和「第二行」重叠', '太小', '动画比配音长', '渲染失败', '没有定义'):
            self.assertIn(want, text)
        put(f'04_Code/{RUN}/scenes/ep03.py', 'import os\nfrom stage import *\nclass S01(Shot):\n    def construct(self):\n        self.add(MathTex("x")); open("x")\n')
        text = '\n'.join(m.scene_problems(ROOT / f'04_Code/{RUN}/scenes/ep03.py', ['s01', 's02']))
        for want in ('不能导入 os', '没有 LaTeX', '不能使用 open', '缺少镜头 S02', '不要改写 construct'):
            self.assertIn(want, text)

    def test_4_preview(self):
        put(f'09_Documents/{RUN}/episodes/sample.json', dict(LESSON, id='sample'))
        put(f'04_Code/{RUN}/scenes/sample.py', SCENES)
        bad, pictures = m.preview(ROOT, RUN, 'sample', CFG, ['s02'])  # before the voice exists
        self.assertEqual((bad, [p.name for p in pictures]), ([], ['s02.jpg']))
        have = m.voice_samples(ROOT, RUN, CFG, lambda: False, QUIET)
        self.assertEqual(have, [v['id'] for v in CFG['voices'] if not m.available(CFG)[v['id']]])
        self.assertGreaterEqual(len(have), 5)
        with self.assertRaises(m.Failed):
            m.preview(ROOT, RUN, 'sample', CFG, ['s01'])  # people are not drawn by code

    def test_6_real_people(self):
        if not any('test_6' in x for x in sys.argv):
            self.skipTest('only when it is named: needs the graphics card for about ten minutes')
        self.assertIsNone(gen.ready())
        m.make_voice(ROOT, RUN, 'ep01', VOICES, 'normal')
        with gen.Crew(ROOT / 'studio', note=print) as crew:
            self.assertEqual(m.make_cast(ROOT, RUN, LOOK, crew, print) + m.make_keys(ROOT, RUN, 'ep01', CFG, crew, note=print), [])
            bad, r = m.make_film(ROOT, RUN, 'ep01', CFG, crew, note=print)
        self.assertEqual(bad, [])
        print(r)


if __name__ == '__main__':
    unittest.main(verbosity=2)
