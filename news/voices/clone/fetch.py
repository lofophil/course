"""One-time download of the two voice models Phil agreed to, checked against the checksums of Hugging Face:

    python fetch.py clone    Qwen3-TTS-12Hz-1.7B-Base, Apache-2.0, 4.54 GB, to voices/clone/model
    python fetch.py hear     faster-whisper-medium, MIT, 1.53 GB, to voices/hear"""
import hashlib, sys
from pathlib import Path
import requests
HERE = Path(__file__).resolve().parent
WHAT = dict(clone=('Qwen/Qwen3-TTS-12Hz-1.7B-Base', HERE / 'model'), hear=('Systran/faster-whisper-medium', HERE.parent / 'hear'))
repo, OUT = WHAT[sys.argv[1]]
API = 'https://huggingface.co/api/models/' + repo
rev = requests.get(API, timeout=60).json()['sha']
for f in requests.get(f'{API}/tree/{rev}?recursive=true', timeout=60).json():
    if f['type'] != 'file' or f['path'].startswith('.git'):
        continue
    path, want = OUT / f['path'], (f.get('lfs') or {}).get('oid')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size == f['size']:
        print('have', f['path'])
        continue
    part, h = path.with_name(path.name + '.part'), hashlib.sha256()
    with requests.get(f'https://huggingface.co/{repo}/resolve/{rev}/{f["path"]}', stream=True, timeout=120) as r, open(part, 'wb') as o:
        r.raise_for_status()
        for b in r.iter_content(4 << 20):
            o.write(b)
            h.update(b)
    if part.stat().st_size != f['size'] or (want and h.hexdigest() != want):
        sys.exit('checksum or size differs: ' + f['path'])
    part.replace(path)
    print('ok', f['path'], f['size'], flush=True)
(OUT / 'revision.txt').write_text(rev + '\n')
print('done', rev)
