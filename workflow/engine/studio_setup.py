"""Downloads and checks the local film studio (ComfyUI and models) listed in config/studio.json. Every file has a fixed version
and is only used after its SHA-256 is right. Interrupted downloads continue.

    python studio_setup.py          # download, check, unpack what is missing
    python studio_setup.py check    # only say what is there"""
import sys, json, time, shutil, hashlib, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HOME = Path(__file__).resolve().parents[1]
STUDIO = HOME / 'studio'
LIST = json.loads((HOME / 'config/studio.json').read_text(encoding='utf-8'))


def good(path, item):
    """The mark next to a file says that this exact file was checked; size and time have to be the same still."""
    mark = path.with_name(path.name + '.ok')
    if not path.is_file() or path.stat().st_size != item['size']:
        return False
    seen = f'{item["sha256"]} {path.stat().st_mtime_ns}'
    if mark.is_file() and mark.read_text() == seen:
        return True
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while part := f.read(1 << 24):
            h.update(part)
    if h.hexdigest() != item['sha256']:
        return False
    mark.write_text(seen)
    return True


def fetch(item, path):
    if good(path, item):
        return f'已有 {path.name}'
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.part')
    for n in range(12):
        if not part.is_file() or part.stat().st_size < item['size']:
            subprocess.run(['curl.exe', '-sS', '-L', '--fail', '--proto', '=https', '-A', 'generic-client', '--speed-limit', '20000', '--speed-time', '60', '-C', '-', '-o', str(part), item['url']], check=False)
        if part.is_file() and part.stat().st_size >= item['size']:
            break
        time.sleep(5 + 5 * n)
    if not part.is_file():
        raise SystemExit(f'下载失败：{path.name}')
    part.replace(path)
    if not good(path, item):
        path.replace(part.with_suffix('.bad'))
        raise SystemExit(f'校验值不对，没有使用：{path.name}')
    return f'完成 {path.name} {item["size"] / 1e9:.2f} GB'


def unpack():
    """The archive becomes studio/ComfyUI_windows_portable. An older copy is only replaced when it came from another archive."""
    item, home = LIST['program'], STUDIO / 'ComfyUI_windows_portable'
    mark = home / 'unpacked.txt'
    if mark.is_file() and mark.read_text() == item['sha256']:
        return '程序已解压'
    exe = next((p for p in (Path('C:/Program Files/7-Zip/7z.exe'), Path('C:/Windows/System32/tar.exe')) if p.is_file()))
    work = STUDIO / 'unpack.part'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    subprocess.run([str(exe), 'x', '-y', f'-o{work}', str(STUDIO / item['file'])] if exe.stem == '7z' else [str(exe), '-xf', str(STUDIO / item['file']), '-C', str(work)], check=True, stdout=subprocess.DEVNULL)
    made = next(p.parent.parent for p in work.glob('*/ComfyUI/main.py'))
    if home.exists():
        shutil.rmtree(home)
    made.replace(home)
    shutil.rmtree(work, ignore_errors=True)
    mark.write_text(item['sha256'])
    return '程序已解压'


def state():
    items = [(LIST['program'], STUDIO / LIST['program']['file'])] + [(m, STUDIO / m['to']) for m in LIST['models']]
    return [dict(use=i.get('use', '程序'), name=p.name, size=i['size'], ok=p.is_file() and p.stat().st_size == i['size'] and p.with_name(p.name + '.ok').is_file()) for i, p in items]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:] == ['check']:
        for x in state():
            print('有' if x['ok'] else '缺', x['use'], x['name'], f'{x["size"] / 1e9:.2f} GB')
        return
    jobs = [(LIST['program'], STUDIO / LIST['program']['file'])] + [(m, STUDIO / m['to']) for m in sorted(LIST['models'], key=lambda m: m['size'])]
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(lambda j: fetch(*j), jobs):
            print(r, flush=True)
    print(unpack(), flush=True)
    print('ALL-DONE', flush=True)


if __name__ == '__main__':
    main()
