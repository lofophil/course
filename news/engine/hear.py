"""Writes down what is said in sound files, offline, with faster-whisper-medium in the media environment.

    python hear.py <job.json> with {model, lang, files: [...], out}. Every file: its text, and every word with its time."""
import sys, os, json, warnings
from pathlib import Path


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1')
    warnings.filterwarnings('ignore')
    from faster_whisper import WhisperModel, BatchedInferencePipeline, decode_audio
    import numpy as np
    m = None
    if job.get('cuda') and Path(job['cuda']).is_dir():  # the graphics libraries of the voice environment
        os.environ['PATH'] = job['cuda'] + os.pathsep + os.environ['PATH']
        os.add_dll_directory(job['cuda'])
        try:
            m = WhisperModel(job['model'], device='cuda', compute_type='float16')
            list(m.transcribe(np.zeros(16000, 'float32'), language=job['lang'], beam_size=1, temperature=0, max_new_tokens=2)[0])  # does the card work? In silence the model invents words, so two are enough
        except (RuntimeError, ValueError):
            m = None
    m = m or WhisperModel(job['model'], device='cpu', compute_type='int8', cpu_threads=8)
    hint = dict(zh='以下是普通话新闻，使用简体中文和标点符号。常见词：遥感、地理信息系统。', en=None)[job['lang']]
    out = {}
    sound = {f: decode_audio(f) for f in job['files']}
    short = [f for f in job['files'] if 0 < len(sound[f]) <= 29 * 16000]  # the model hears 30 seconds at a time; many such pieces at once are ten times faster
    if short:
        at = np.cumsum([0] + [len(sound[f]) for f in short]) / 16000
        found = BatchedInferencePipeline(m).transcribe(np.concatenate([sound[f] for f in short]), language=job['lang'], initial_prompt=hint, beam_size=5, temperature=0, word_timestamps=True, condition_on_previous_text=False,
                                                       without_timestamps=True, vad_filter=False, clip_timestamps=[dict(start=float(a), end=float(b)) for a, b in zip(at, at[1:])], batch_size=8)[0]
        out = {f: dict(text='', words=[]) for f in short}
        for s in found:
            k = min(int(np.searchsorted(at, (s.start + s.end) / 2, 'right')) - 1, len(short) - 1)
            out[short[k]]['text'] = (out[short[k]]['text'] + s.text).strip()
            out[short[k]]['words'] += [[round(float(w.start - at[k]), 3), round(float(w.end - at[k]), 3), w.word] for w in s.words or []]
    for f in (f for f in job['files'] if f not in out):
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
