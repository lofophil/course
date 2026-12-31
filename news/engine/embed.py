"""Turns texts of any language into vectors with the local model paraphrase-multilingual-MiniLM-L12-v2 (Apache-2.0). Runs in the media environment, offline.

    python embed.py <texts.json> <vectors.npy>"""
import sys, os, json
from pathlib import Path


def main(src, dest):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    import numpy as np, torch
    from transformers import PreTrainedTokenizerFast, AutoModel
    from transformers.utils import cached_file
    torch.set_num_threads(24)
    name = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
    # The automatic choice reads this model with a word list of another kind and turns most words into <unk>.
    tok = PreTrainedTokenizerFast(tokenizer_file=cached_file(name, 'tokenizer.json'), unk_token='<unk>', pad_token='<pad>', cls_token='<s>', sep_token='</s>')
    if tok.unk_token_id in tok('Russia and Ukraine exchange prisoners 俄乌交换战俘')['input_ids']:
        raise ValueError('分词器加载不正确')
    model = AutoModel.from_pretrained(name).eval()
    texts = json.loads(Path(src).read_text(encoding='utf-8'))
    order, out = sorted(range(len(texts)), key=lambda i: len(texts[i])), np.zeros((len(texts), 384), 'float32')
    with torch.inference_mode():
        for i in range(0, len(order), 128):
            part = order[i:i + 128]
            x = tok([texts[k] for k in part], padding=True, truncation=True, max_length=96, return_tensors='pt')
            h, m = model(**x).last_hidden_state, x['attention_mask'].unsqueeze(-1)
            v = (h * m).sum(1) / m.sum(1)
            out[part] = torch.nn.functional.normalize(v, dim=1).numpy()
    np.save(dest, out)


if __name__ == '__main__':
    main(*sys.argv[1:3])
