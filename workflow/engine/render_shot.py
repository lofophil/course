"""Renders one shot with Manim. Runs in the media environment: python render_shot.py <job.json> <shot> <folder with stage.py, theme.py, scenes/>"""
import sys, os, json, importlib, traceback
from pathlib import Path


def main():
    job_file, shot, code = sys.argv[1:4]
    os.environ['COURSE_JOB'] = job_file
    job = json.loads(Path(job_file).read_text(encoding='utf-8'))
    sys.path[:0] = [str(Path(code)), str(Path(code) / 'scenes')]
    out = Path(job['out']) / shot
    out.mkdir(parents=True, exist_ok=True)
    from manim import config
    config.update(dict(pixel_width=job['width'], pixel_height=job['height'], frame_rate=job['fps'], frame_height=8.0, frame_width=8.0 * job['width'] / job['height'],
                       media_dir=str(out / 'media'), disable_caching=True, verbosity='ERROR', progress_bar='none', write_to_movie=True, output_file=shot))
    import theme
    config.background_color = getattr(theme, 'BACKGROUND', '#101826')
    module = importlib.import_module(job['module'])
    scene = getattr(module, shot.upper(), None)
    if scene is None:
        raise ValueError(f'{job["module"]}.py 中没有类 {shot.upper()}')
    s = scene()
    s.render()
    Path(s.renderer.file_writer.movie_file_path).replace(out / 'shot.mp4')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        last = [l for l in traceback.format_exc().splitlines() if l.strip(' ^~')]
        # the part of the trace that lies in the course's own files is what the animator needs
        mine = [i for i, l in enumerate(last) if 'scenes' in l or 'theme.py' in l]
        print('\n'.join(last[max(mine[0] - 1, 0):] if mine else last[-12:])[-3000:], file=sys.stderr)
        raise SystemExit(1)
