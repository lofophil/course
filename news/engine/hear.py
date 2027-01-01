"""Writes down what is said in sound files, offline, with faster-whisper-medium in the media environment.

    python hear.py <job.json> with {model, lang, files: [...], out}. Every file: its text, and every word with its time."""
import sys, os, json, warnings
from pathlib import Path


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1')
    warnings.filterwarnings('ignore')
    from faster_whisper import WhisperModel
    m = None
    if job.get('cuda') and Path(job['cuda']).is_dir():  # the graphics libraries of the voice environment
        os.environ['PATH'] = job['cuda'] + os.pathsep + os.environ['PATH']
        os.add_dll_directory(job['cuda'])
        try:
            m = WhisperModel(job['model'], device='cuda', compute_type='int8_float16')
            import numpy as np
            list(m.transcribe(np.zeros(16000, 'float32'), language=job['lang'])[0])
        except (RuntimeError, ValueError):
            m = None
    m = m or WhisperModel(job['model'], device='cpu', compute_type='int8', cpu_threads=8)
    hint = dict(zh='以下是普通话新闻，使用简体中文和标点符号。常见词：遥感、地理信息系统。', en=None)[job['lang']]
    out = {}
    for f in job['files']:
        parts = list(m.transcribe(f, language=job['lang'], initial_prompt=hint, beam_size=5, temperature=0, word_timestamps=True, condition_on_previous_text=False)[0])
        out[f] = dict(text=''.join(s.text for s in parts).strip(), words=[[round(w.start, 3), round(w.end, 3), w.word] for s in parts for w in s.words or []])
    Path(job['out']).write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as e:
        print(f'{type(e).__name__}: {e}'[:1500], file=sys.stderr)
        raise SystemExit(1)
