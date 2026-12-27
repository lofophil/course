"""Turns sentences into 24 kHz mono WAV files with the open Kokoro-82M model, offline, in the media environment.

    python speak.py <job.json> with {rate, items: [{text, path, voice}]}; voice is a name of Kokoro or the path of a voice file"""
import sys, os, json, wave
from pathlib import Path

PACE = dict(slow=0.88, normal=1.0, fast=1.12)


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    import warnings
    warnings.filterwarnings('ignore')
    import numpy as np
    from kokoro import KPipeline
    pipes = {}
    for x in job['items']:
        lang = Path(x['voice']).name[0]  # a American, b British
        if lang not in pipes:
            pipes[lang] = KPipeline(lang_code=lang, repo_id='hexgrad/Kokoro-82M', model=next(iter(pipes.values())).model if pipes else True)
        parts = [r.audio.numpy() for r in pipes[lang](x['text'], voice=x['voice'], speed=PACE[job['rate']]) if r.audio is not None]
        if not parts:
            raise ValueError('没有生成声音：' + x['text'][:60])
        data = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype('<i2')
        with wave.open(x['path'], 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(24000)
            f.writeframes(data.tobytes())


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as e:
        print(f'{type(e).__name__}: {e}'[:1500], file=sys.stderr)
        raise SystemExit(1)
