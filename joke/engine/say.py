"""Speaks the lines of several people, in English and Mandarin, each in a fixed voice, with Qwen3-TTS. Offline; runs in the voice environment of AI News.
Taken over from clone.py of AI News and extended to several voices and both languages in one go.

    python say.py <job.json> with {model, refs: {name: {path, text}}, items: [{text, lang, ref, path}], seed}"""
import sys, os, json, wave
from pathlib import Path

NAMES = dict(en='English', zh='Chinese')
PACE = dict(en=(6, 25), zh=(2, 8))  # letters or characters a second; outside of it the model skipped, repeated or stalled


def weight(text, lang):
    if lang == 'zh':
        return sum(1 if '\u4e00' <= c <= '\u9fff' or c.isdigit() else .35 if c.isalpha() else 0 for c in text)
    return sum(4 if c.isdigit() else 1 for c in text)


def save(path, a, rate):
    import numpy as np
    peak = float(np.abs(a).max())
    a = a * min(.9 / peak, 3) if peak else a
    with wave.open(path + '.tmp', 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
    os.replace(path + '.tmp', path)


def main(job):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    import warnings
    warnings.filterwarnings('ignore')
    import numpy as np, torch
    from qwen_tts import Qwen3TTSModel
    if not torch.cuda.is_available():
        raise RuntimeError('没有找到可用的显卡')
    model = Qwen3TTSModel.from_pretrained(job['model'], device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
    items, best, left = job['items'], {}, 0
    for ref, lang in sorted({(x['ref'], x['lang']) for x in items}):
        r = job['refs'][ref]
        prompt = model.create_voice_clone_prompt(ref_audio=r['path'], ref_text=r['text'], x_vector_only_mode=False)
        todo = sorted((i for i, x in enumerate(items) if (x['ref'], x['lang']) == (ref, lang)), key=lambda i: len(items[i]['text']))
        for turn in range(4):
            torch.manual_seed(job.get('seed', 20) + turn)
            again = []
            for k in range(0, len(todo), 8):
                group = todo[k:k + 8]
                texts = [items[i]['text'] for i in group]
                sounds, rate = model.generate_voice_clone(text=texts, language=[NAMES[lang]] * len(group), voice_clone_prompt=prompt, max_new_tokens=int(min(max(max(weight(t, lang) for t in texts) / PACE[lang][0], 2.5) * 12.5 + 30, 1000)))
                for i, a in zip(group, sounds):
                    a = np.asarray(a, 'float32').reshape(-1)
                    loud = np.where(np.abs(a) > .012)[0]
                    a = a[max(loud[0] - rate // 20, 0):loud[-1] + rate // 10] if len(loud) else a[:0]
                    w, sec = weight(items[i]['text'], lang), max(len(a) / rate, .01)
                    lo, hi = PACE[lang]
                    short = w < (14 if lang == 'en' else 5)  # one or two words: any length that a person might need
                    off = 0 if .15 < sec < 2.2 and short or not short and lo <= w / sec <= hi else max(lo / (w / sec), (w / sec) / hi, 1.01)
                    if i not in best or off < best[i][0]:
                        best[i] = off, a, rate
                    if off:
                        again.append(i)
            todo = again
            if not todo:
                break
        left += len(todo)
    if bad := [i for i, (off, a, _) in best.items() if off > 1.4 or not len(a)]:
        raise ValueError(f'{len(bad)} 句的长度不正常，例如：' + items[bad[0]]['text'][:80])
    for i, (_, a, rate) in best.items():
        save(items[i]['path'], a, rate)
    print(json.dumps(dict(mb=round(torch.cuda.max_memory_allocated() / 2**20), odd=left)))


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as e:
        print(f'{type(e).__name__}: {e}'[:1500], file=sys.stderr)
        raise SystemExit(1)
