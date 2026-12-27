"""AI Course · pictures and moving shots of realistic people, made on this computer with ComfyUI and open models.

A course needs three things from here:
    person  a portrait of a fictional character                       (Z-Image-Turbo)
    place   an empty set                                              (Z-Image-Turbo)
    key     the first picture of a shot: these people in this place   (Qwen-Image-Edit)
    move    the shot itself: speaking to a voice, or silent action    (Wan 2.1 with InfiniteTalk)

ComfyUI is started for the work and ended afterwards, listens only on this computer and loads nothing from the internet.
One job at a time uses the graphics card."""
import sys, os, json, time, uuid, random, shutil, subprocess, urllib.request, urllib.error, urllib.parse
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / '00_Platform/06_Python_Workers')]
import agent_cli as cli
from common import file_lock, read_json

STUDIO = Path(os.environ.get('COURSE_STUDIO') or HERE.parent / 'studio')
APP = STUDIO / 'ComfyUI_windows_portable'
PORT = 8199  # not the usual 8188, so that a ComfyUI of Phil's is never touched
FPS = 25     # InfiniteTalk listens to 25 pictures per second
CHUNK, OVERLAP = 81, 9
VERSION = 1    # raise it when the models or graphs change: everything is then made again
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
Z = dict(unet='z_image_turbo_int8_convrot.safetensors', clip='qwen_3_4b_fp8_mixed.safetensors', vae='ae.safetensors')
Q = dict(unet='qwen_image_edit_2511_int8_convrot.safetensors', clip='qwen_2.5_vl_7b_fp8_scaled.safetensors', vae='qwen_image_vae.safetensors', lora='Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors')
W = dict(unet='Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors', clip='umt5_xxl_fp8_e4m3fn_scaled.safetensors', vae='Wan2_1_VAE_bf16.safetensors', lora='lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors',
         patch='wan2.1_infiniteTalk_single_fp16.safetensors', audio='wav2vec2-chinese-base_fp16.safetensors', vision='clip_vision_h.safetensors')


class Broken(cli.Paused):
    """The film studio could not work; the text says why."""


def ready():
    """None when every approved file is there, otherwise what is missing."""
    import studio_setup
    missing = [x for x in studio_setup.state() if not x['ok']] if STUDIO == HERE.parent / 'studio' else []
    if missing:
        return f'真人画面的模型还缺 {len(missing)} 个文件，请运行 studio_setup.py'
    return None if (APP / 'ComfyUI/main.py').is_file() else 'ComfyUI 还没有解压，请运行 studio_setup.py'


# ---------------------------------------------------------------- graphs (nodes as in the official ComfyUI templates)

def graph_picture(prompt, width, height, seed, prefix):
    """Text to picture with Z-Image-Turbo."""
    return {
        'unet': dict(class_type='UNETLoader', inputs=dict(unet_name=Z['unet'], weight_dtype='default')),
        'clip': dict(class_type='CLIPLoader', inputs=dict(clip_name=Z['clip'], type='lumina2', device='default')),
        'vae': dict(class_type='VAELoader', inputs=dict(vae_name=Z['vae'])),
        'text': dict(class_type='CLIPTextEncode', inputs=dict(clip=['clip', 0], text=prompt)),
        'none': dict(class_type='ConditioningZeroOut', inputs=dict(conditioning=['text', 0])),
        'size': dict(class_type='EmptySD3LatentImage', inputs=dict(width=width, height=height, batch_size=1)),
        'model': dict(class_type='ModelSamplingAuraFlow', inputs=dict(model=['unet', 0], shift=3)),
        'draw': dict(class_type='KSampler', inputs=dict(model=['model', 0], positive=['text', 0], negative=['none', 0], latent_image=['size', 0], seed=seed, steps=8, cfg=1, sampler_name='res_multistep', scheduler='simple', denoise=1)),
        'image': dict(class_type='VAEDecode', inputs=dict(samples=['draw', 0], vae=['vae', 0])),
        'save': dict(class_type='SaveImage', inputs=dict(images=['image', 0], filename_prefix=prefix))}


def graph_edit(prompt, pictures, width, height, seed, prefix):
    """One to three reference pictures and an instruction become a new picture with Qwen-Image-Edit 2511."""
    g = {
        'unet': dict(class_type='UNETLoader', inputs=dict(unet_name=Q['unet'], weight_dtype='default')),
        'clip': dict(class_type='CLIPLoader', inputs=dict(clip_name=Q['clip'], type='qwen_image', device='default')),
        'vae': dict(class_type='VAELoader', inputs=dict(vae_name=Q['vae'])),
        'flow': dict(class_type='ModelSamplingAuraFlow', inputs=dict(model=['unet', 0], shift=3.1)),
        'norm': dict(class_type='CFGNorm', inputs=dict(model=['flow', 0], strength=1, pre_cfg=False)),
        'fast': dict(class_type='LoraLoaderModelOnly', inputs=dict(model=['norm', 0], lora_name=Q['lora'], strength_model=1)),
        'size': dict(class_type='EmptySD3LatentImage', inputs=dict(width=width, height=height, batch_size=1)),
        'draw': dict(class_type='KSampler', inputs=dict(model=['fast', 0], positive=['yes2', 0], negative=['no2', 0], latent_image=['size', 0], seed=seed, steps=4, cfg=1, sampler_name='euler', scheduler='simple', denoise=1)),
        'image': dict(class_type='VAEDecode', inputs=dict(samples=['draw', 0], vae=['vae', 0])),
        'save': dict(class_type='SaveImage', inputs=dict(images=['image', 0], filename_prefix=prefix))}
    links = {}
    for n, name in enumerate(pictures[:3], 1):
        g[f'load{n}'] = dict(class_type='LoadImage', inputs=dict(image=name))
        g[f'fit{n}'] = dict(class_type='FluxKontextImageScale', inputs=dict(image=[f'load{n}', 0]))
        links[f'image{n}'] = [f'fit{n}', 0]
    for k, text in (('yes', prompt), ('no', '')):
        g[k] = dict(class_type='TextEncodeQwenImageEditPlus', inputs=dict(clip=['clip', 0], vae=['vae', 0], prompt=text, **links))
        g[k + '2'] = dict(class_type='FluxKontextMultiReferenceLatentMethod', inputs=dict(conditioning=[k, 0], reference_latents_method='index_timestep_zero'))
    return g


def graph_move(prompt, picture, sound, lengths, width, height, seed, prefix, scale=1.0, steps=4):
    """A picture moves to a sound. Long shots are made in pieces that continue each other; every piece sees the first picture."""
    g = {
        'unet': dict(class_type='UNETLoader', inputs=dict(unet_name=W['unet'], weight_dtype='default')),
        'clip': dict(class_type='CLIPLoader', inputs=dict(clip_name=W['clip'], type='wan', device='default')),
        'vae': dict(class_type='VAELoader', inputs=dict(vae_name=W['vae'])),
        'fast': dict(class_type='LoraLoaderModelOnly', inputs=dict(model=['unet', 0], lora_name=W['lora'], strength_model=1)),
        'patch': dict(class_type='ModelPatchLoader', inputs=dict(name=W['patch'])),
        'ears': dict(class_type='AudioEncoderLoader', inputs=dict(audio_encoder_name=W['audio'])),
        'eyes': dict(class_type='CLIPVisionLoader', inputs=dict(clip_name=W['vision'])),
        'first': dict(class_type='LoadImage', inputs=dict(image=picture)),
        'sound': dict(class_type='LoadAudio', inputs=dict(audio=sound)),
        'heard': dict(class_type='AudioEncoderEncode', inputs=dict(audio_encoder=['ears', 0], audio=['sound', 0])),
        'seen': dict(class_type='CLIPVisionEncode', inputs=dict(clip_vision=['eyes', 0], image=['first', 0], crop='center')),
        'text': dict(class_type='CLIPTextEncode', inputs=dict(clip=['clip', 0], text=prompt)),
        'none': dict(class_type='ConditioningZeroOut', inputs=dict(conditioning=['text', 0])),
        'way': dict(class_type='KSamplerSelect', inputs=dict(sampler_name='euler'))}
    last = None
    for n, length in enumerate(lengths):
        g[f'talk{n}'] = dict(class_type='WanInfiniteTalkToVideo', inputs={
            'mode': 'single_speaker', 'model': ['fast', 0], 'model_patch': ['patch', 0], 'positive': ['text', 0], 'negative': ['none', 0], 'vae': ['vae', 0], 'width': width, 'height': height, 'length': length,
            'clip_vision_output': ['seen', 0], 'start_image': ['first', 0], 'audio_encoder_output_1': ['heard', 0], 'motion_frame_count': OVERLAP, 'audio_scale': scale, **({'previous_frames': last} if last else {})})
        g[f'guide{n}'] = dict(class_type='CFGGuider', inputs=dict(model=[f'talk{n}', 0], positive=[f'talk{n}', 1], negative=[f'talk{n}', 2], cfg=1))
        g[f'plan{n}'] = dict(class_type='BasicScheduler', inputs=dict(model=[f'talk{n}', 0], scheduler='normal', steps=steps, denoise=1))
        g[f'noise{n}'] = dict(class_type='RandomNoise', inputs=dict(noise_seed=seed + n))
        g[f'draw{n}'] = dict(class_type='SamplerCustomAdvanced', inputs=dict(noise=[f'noise{n}', 0], guider=[f'guide{n}', 0], sampler=['way', 0], sigmas=[f'plan{n}', 0], latent_image=[f'talk{n}', 3]))
        g[f'image{n}'] = dict(class_type='VAEDecode', inputs=dict(samples=[f'draw{n}', 0], vae=['vae', 0]))
        if last is None:
            last = [f'image{n}', 0]
        else:
            g[f'new{n}'] = dict(class_type='ImageFromBatch', inputs=dict(image=[f'image{n}', 0], batch_index=OVERLAP, length=length - OVERLAP))
            g[f'all{n}'] = dict(class_type='ImageBatch', inputs=dict(image1=last, image2=[f'new{n}', 0]))
            last = [f'all{n}', 0]
    g['video'] = dict(class_type='CreateVideo', inputs=dict(images=last, fps=FPS))
    g['save'] = dict(class_type='SaveVideo', inputs={'video': ['video', 0], 'filename_prefix': prefix, 'format': 'mp4', 'format.codec': 'h264'})
    return g


def pieces(seconds):
    """Lengths of the pieces that cover this time. Every piece after the first repeats the last pictures of the one before; the
    last piece is only as long as needed. The model wants 4n + 1 pictures and moves badly in very short pieces."""
    left, out = int(seconds * FPS + 0.999), []
    while left > 0:
        n = min(left + (OVERLAP if out else 0), CHUNK)
        out.append(max((n + 2) // 4 * 4 + 1, 33))
        left -= out[-1] - (OVERLAP if out[1:] else 0)
    return out


# ---------------------------------------------------------------- the local ComfyUI

class Studio:
    """with Studio(work, stop, note) as studio: studio.picture(…). Ends the program it started, and only that."""

    def __init__(self, work, stop=lambda: False, note=lambda t: None):
        self.work, self.stop, self.note = Path(work), stop, note
        self.process = self.lock = None

    def __enter__(self):
        if why := ready():
            raise Broken(why)
        self.note('等待显卡')
        while True:
            self.lock = file_lock(STUDIO / 'card.lock', timeout=1)
            try:
                self.lock.__enter__()
                break
            except TimeoutError:
                if self.stop():
                    self.lock = None
                    raise cli.Swapped() from None
        try:
            self.start()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def start(self):
        used, total = memory()
        if total - used < 15000:
            raise Broken(f'显卡只剩 {(total - used) / 1000:.0f} GB 显存，其他程序正在使用。请关闭后重试')
        if self.answers():
            raise Broken(f'端口 {PORT} 已被其他程序占用')
        for d in ('in', 'out', 'temp', 'user'):
            shutil.rmtree(self.work / d, ignore_errors=True)
            (self.work / d).mkdir(parents=True)
        self.note('启动本机生成程序')
        places = self.work / 'models.yaml'
        places.write_text('studio:\n  base_path: ' + json.dumps(str(STUDIO / 'models')) + '\n' + ''.join(f'  {k}: {k}\n' for k in ('diffusion_models', 'text_encoders', 'vae', 'loras', 'model_patches', 'audio_encoders', 'clip_vision')), encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PYTHON', 'CONDA', 'VIRTUAL_ENV'))}
        env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', DO_NOT_TRACK='1', PYTHONIOENCODING='utf-8')
        self.log = open(self.work / 'comfy.log', 'wb')
        self.process = subprocess.Popen([str(APP / 'python_embeded/python.exe'), '-s', str(APP / 'ComfyUI/main.py'), '--windows-standalone-build', '--listen', '127.0.0.1', '--port', str(PORT), '--disable-auto-launch', '--disable-all-custom-nodes', '--disable-api-nodes',
                                         '--extra-model-paths-config', str(places), '--input-directory', str(self.work / 'in'), '--output-directory', str(self.work / 'out'), '--temp-directory', str(self.work / 'temp'), '--user-directory', str(self.work / 'user')],
                                        cwd=str(APP), env=env, stdin=subprocess.DEVNULL, stdout=self.log, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        until = time.monotonic() + 240
        while not self.answers():
            if self.process.poll() is not None or time.monotonic() > until:
                raise Broken('本机生成程序没有启动：' + self.tail())
            if self.stop():
                raise cli.Swapped()
            time.sleep(1)

    def __exit__(self, *_):
        if self.process and self.process.poll() is None:
            cli._kill(self.process)
            try:
                self.process.wait(30)
            except subprocess.TimeoutExpired:
                pass
        if self.process:
            self.log.close()
        if self.lock:
            self.lock.__exit__(None, None, None)
        self.process = self.lock = None

    def tail(self, size=900):
        self.log.flush()
        return (self.work / 'comfy.log').read_bytes()[-size:].decode('utf-8', 'replace').strip()

    def ask(self, path, body=None, timeout=30):
        r = urllib.request.Request(f'http://127.0.0.1:{PORT}{path}', data=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=timeout) as f:
            raw = f.read()
        return json.loads(raw) if raw else {}

    def answers(self):
        try:
            return bool(self.ask('/api/system_stats', timeout=2))
        except (OSError, ValueError):
            return False

    def give(self, path):
        """Copy a file to where ComfyUI may read it."""
        name = f'{uuid.uuid4().hex}{Path(path).suffix.lower()}'
        shutil.copy2(path, self.work / 'in' / name)
        return name

    def run(self, graph, target, minutes):
        try:
            job = self.ask('/api/prompt', dict(prompt=graph, client_id=uuid.uuid4().hex))['prompt_id']
        except urllib.error.HTTPError as e:
            raise Broken('生成程序不接受这个任务：' + e.read().decode('utf-8', 'replace')[:900]) from None
        until = time.monotonic() + minutes * 60
        while True:
            if self.stop():
                raise cli.Swapped()
            if self.process.poll() is not None:
                raise Broken('生成程序意外结束：' + self.tail())
            if time.monotonic() > until:
                raise Broken(f'超过 {minutes:.0f} 分钟没有生成完，已停止')
            try:
                done = self.ask(f'/api/history/{job}').get(job)
            except (OSError, ValueError):  # busy
                done = None
            if done:
                break
            time.sleep(0.7)
        if done['status'].get('status_str') != 'success':
            bad = next((m[1] for m in done['status'].get('messages', []) if m[0] == 'execution_error'), {})
            raise Broken(f'生成失败（{bad.get("node_type")}）：{str(bad.get("exception_message"))[:600]}')
        files = [x for o in done['outputs'].values() for k in ('images', 'video', 'videos', 'gifs') for x in o.get(k) or [] if isinstance(x, dict) and x.get('type') == 'output']
        if not files:
            raise Broken('生成程序没有给出文件')
        made = (self.work / 'out' / files[0].get('subfolder', '') / files[0]['filename']).resolve()
        if not made.is_relative_to((self.work / 'out').resolve()):
            raise Broken('生成程序给出了无效的位置')
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(made), str(target))
        return target

    def check(self):
        """Every node, input name and model file used here is known to the installed ComfyUI. Makes nothing."""
        known, bad = self.ask('/api/object_info', timeout=120), []
        for g in (graph_picture('a', 1280, 720, 1, 'c'), graph_edit('a', ['a.png'] * 3, 1280, 720, 1, 'c'), graph_move('a', 'a.png', 'a.wav', [81, 41], 832, 480, 1, 'c')):
            for node in g.values():
                kind = known.get(node['class_type'])
                if not kind:
                    bad.append('没有节点 ' + node['class_type'])
                    continue
                spec = {**kind['input'].get('required', {}), **kind['input'].get('optional', {})}
                for k, v in node['inputs'].items():
                    options = (spec.get(k) or [None])[0]
                    options = options if isinstance(options, list) else ((spec.get(k) or [0, {}])[1:] or [{}])[0].get('options')
                    if '.' not in k and k not in spec:
                        bad.append(f'{node["class_type"]} 没有输入 {k}')
                    elif isinstance(v, str) and v.endswith('.safetensors') and v not in (options or []):
                        bad.append(f'找不到模型 {v}')
        if bad:
            raise Broken('；'.join(dict.fromkeys(bad))[:600])

    def picture(self, prompt, target, width=1280, height=720, seed=1):
        return self.run(graph_picture(prompt, width, height, seed, 'p'), target, 15)

    def edit(self, prompt, pictures, target, width=1280, height=720, seed=1):
        return self.run(graph_edit(prompt, [self.give(p) for p in pictures], width, height, seed, 'e'), target, 20)

    def move(self, prompt, picture, sound, seconds, target, width=832, height=480, seed=1, scale=1.0, steps=4):
        n = pieces(seconds)
        return self.run(graph_move(prompt, self.give(picture), self.give(sound), n, width, height, seed, 'v', scale, steps), target, 15 + 12 * len(n))


class Crew:
    """The studio is opened when the first picture is needed, and closed when nothing more is to be made."""

    def __init__(self, work, stop=lambda: False, note=lambda t: None):
        self.work, self.stop, self.note, self.open = Path(work), stop, note, None

    def studio(self):
        if not self.open:
            self.open = Studio(self.work, self.stop, self.note).__enter__()
        return self.open

    def close(self):
        if self.open:
            self.open.__exit__(None, None, None)
            self.open = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def memory():
    """(used, total) megabytes of the graphics card."""
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20, creationflags=NO_WINDOW).stdout
        return tuple(int(x) for x in out.strip().splitlines()[0].split(','))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        raise Broken('没有找到可用的 NVIDIA 显卡') from None
