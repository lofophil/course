"""Speaks sentences in Phil's own voice with Qwen3-TTS, offline, in voices/clone/env. Only for recordings of the person who runs this program.

    python clone.py <job.json> with {model, ref: {path, text, lang}, lang, items: [{text, path}]}"""
import sys, os, json, wave
from pathlib import Path

NAMES = dict(en='English', zh='Chinese')
PACE = dict(en=(7, 24), zh=(2.3, 7.5))  # letters or characters a second; outside of it the model skipped, repeated or stalled


def weight(text, lang):
    """Length for the ear: a digit is about a character in Chinese and about four letters in English."""
    if lang == 'zh':
        return sum(1 if '\u4e00' <= c <= '\u9fff' or c.isdigit() else 0.35 if c.isalpha() else 0 for c in text)
    return sum(4 if c.isdigit() else 3 if c.isupper() and text[max(i - 1, 0)].isupper() else 1 for i, c in enumerate(text))


def save(x, a, rate):
    import numpy as np
    peak = float(np.abs(a).max())
    a = a * min(0.9 / peak, 3) if peak else a
    tmp = x['path'] + '.tmp'
    with wave.open(tmp, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
    os.replace(tmp, x['path'])


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    import warnings
    warnings.filterwarnings('ignore')
    import numpy as np, torch
    from qwen_tts import Qwen3TTSModel
    if not torch.cuda.is_available():
        raise RuntimeError('没有找到可用的显卡')
    model = Qwen3TTSModel.from_pretrained(job['model'], device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
    ref = job['ref']
    text = (ref.get('text') or '').strip()
    prompt = model.create_voice_clone_prompt(ref_audio=ref['path'], ref_text=text or None, x_vector_only_mode=not text)
    lang, best, todo = job['lang'], {}, list(range(len(job['items'])))
    for turn in range(4):
        torch.manual_seed(job.get('seed', 20) + turn)
        again = []
        for k in range(0, len(todo), 8):
            group = todo[k:k + 8]
            texts = [job['items'][i]['text'] for i in group]
            sounds, rate = model.generate_voice_clone(text=texts, language=[NAMES[lang]] * len(group), voice_clone_prompt=prompt, max_new_tokens=int(min(max(max(weight(t, lang) for t in texts) / PACE[lang][0], 3) * 12.5 + 40, 2000)))
            for i, a in zip(group, sounds):
                a = np.asarray(a, 'float32').reshape(-1)
                loud = np.where(np.abs(a) > 0.012)[0]
                a = a[max(loud[0] - rate // 20, 0):loud[-1] + rate // 10] if len(loud) else a[:0]
                w = weight(job['items'][i]['text'], lang)
                pace = w / max(len(a) / rate, 0.01)
                lo, hi = PACE[lang]
                off = 0 if lo <= pace <= hi or w < 6 and 0.2 < len(a) / rate < 4 else max(lo / pace, pace / hi)
                if i not in best or off < best[i][0]:
                    best[i] = off, a, rate
                if off:
                    again.append(i)
                else:
                    save(job['items'][i], a, rate)  # kept at once, so that a stop loses little
        todo = again
        if not todo:
            break
    bad = [i for i in todo if best[i][0] > 1.25]
    if bad:
        raise ValueError(f'{len(bad)} 句的长度不正常，例如：' + job['items'][bad[0]]['text'][:80])
    for i in todo:
        save(job['items'][i], *best[i][1:])
    print(json.dumps(dict(mb=round(torch.cuda.max_memory_allocated() / 2**20), again=len(todo))))


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as e:
        print(f'{type(e).__name__}: {e}'[:1500], file=sys.stderr)
        raise SystemExit(1)
