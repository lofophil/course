"""Speaks sentences with the open Kokoro models, offline, in the media environment: English with Kokoro-82M, Chinese with Kokoro-82M-v1.1-zh.

    python speak.py <job.json> with {lang, voice, voices, speed, items: [{text, path}]}"""
import sys, os, json, re, wave
from pathlib import Path


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    import warnings
    warnings.filterwarnings('ignore')
    here = Path(job['voices'])
    sys.path.insert(0, str(here / 'lib'))
    import numpy as np, torch
    from kokoro import KModel, KPipeline
    torch.set_num_threads(8)
    if job['lang'] == 'zh':
        repo = 'hexgrad/Kokoro-82M-v1.1-zh'
        model = KModel(repo_id=repo, config=str(here / 'zh/config.json'), model=str(here / 'zh/kokoro-v1_1-zh.pth')).eval()
        english = KPipeline(lang_code='a', repo_id=repo, model=False)
        pipe, voice = KPipeline(lang_code='z', repo_id=repo, model=model, en_callable=lambda s: next(english(s)).phonemes), str(here / f'zh/{job["voice"]}.pt')
    else:
        pipe, voice = KPipeline(lang_code=job['voice'][0], repo_id='hexgrad/Kokoro-82M'), job['voice']
    for x in job['items']:
        parts = [r.audio.numpy() for r in pipe(x['text'], voice=voice, speed=job['speed']) if r.audio is not None]
        if not parts:
            raise ValueError('没有生成声音：' + x['text'][:60])
        a = np.concatenate(parts)
        loud = np.where(np.abs(a) > 0.008)[0]  # the model leaves silence of different length around a sentence
        a = a[max(loud[0] - 1200, 0):loud[-1] + 2400] if len(loud) else a
        with wave.open(x['path'], 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(24000)
            f.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as e:
        print(f'{type(e).__name__}: {e}'[:1500], file=sys.stderr)
        raise SystemExit(1)
