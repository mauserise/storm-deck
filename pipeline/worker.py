"""One job in, pictures and a report out. The same code runs on the Claude Code machine and on GitHub's machines (both CPU).
Fast check:   python -m pipeline.worker jobs/next.json --quick
Real still:   python -m pipeline.worker jobs/next.json"""
import ast, hashlib, importlib, json, math, os, pathlib, resource, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIZE = [1920, 804]                                                   # 2.39:1; finish.py adds the bars up to 1920x1080
NOT_LOOK = ('id', 'kind', 'frames', 'range', 'force', 'parts', 'est_s', 'max_min', 'cols', 'sheet', 'clip', 'keep_exr', 'release', 'pngs')   # fields that do not change the picture

def frames_of(job):
    if job.get('frames'):
        return job['frames']
    a, b, step = job['range']
    return list(range(a, b + 1, step))

def part_of(frames, k, n):
    """Consecutive frames for machine k of n (k starts at 0): neighbours share the loaded scene."""
    size = math.ceil(len(frames) / n)
    return frames[k * size:(k + 1) * size]

def code_of(path, seen=None):
    """The scene file and every module of ours that it imports, directly or not."""
    seen = {} if seen is None else seen
    if path in seen or not (ROOT / path).exists():
        return seen
    seen[path] = (ROOT / path).read_bytes()
    for n in ast.walk(ast.parse(seen[path])):
        names = [n.module] + [f'{n.module}.{a.name}' for a in n.names] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names] if isinstance(n, ast.Import) else []
        for m in names:
            if m and m.split('.')[0] in ('scenes', 'pipeline'):
                code_of(m.replace('.', '/') + '.py', seen)
    return seen

def take(job):
    """Folder key: settings + code + the files named in job["uses"]. Same key = safe to resume.
    Anything changed = new folder, so frames of an older version can never slip into the film."""
    h = hashlib.sha1(json.dumps({k: v for k, v in job.items() if k not in NOT_LOOK}, sort_keys=True).encode())
    for _, code in sorted(code_of(f"scenes/{job['scene']}.py").items()):
        h.update(code)
    for f in job.get('uses', []):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:8]

def run(job, out, frames=None):
    import bpy
    from pipeline import bpy53 as b5, finish, fog
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    frames = frames_of(job) if frames is None else frames
    todo = [f for f in frames if job.get('force') or not (out / f'{f:04d}.png').exists()]
    rep = dict(job=job['id'], scene=job['scene'], take=take(job), cores=os.cpu_count(), frames=[], skipped=len(frames) - len(todo))
    if todo:
        t0 = time.time()
        scene = b5.reset()
        importlib.import_module('scenes.' + job['scene']).build(job)
        b5.quality(scene, *job.get('size', [960, 402]), job.get('samples', 64), job.get('noise', .05), job.get('motion_blur', False))
        b5.use_device(scene, 'CPU')
        if job.get('border'):                                       # only a part of the picture, at full size: left, right, bottom, top, 0 to 1
            r = scene.render; r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = job['border']
        rep['build_s'] = round(time.time() - t0, 1)
        for f in todo:
            t = time.time()
            scene.frame_set(f)
            bpy.ops.render.render()
            tmp = out / f'tmp_{f:04d}'
            b5.save_exr(scene, f'{tmp}.exr'); air = fog.state(scene)
            (out / f'{f:04d}.air.json').write_text(json.dumps(air)); finish.quick(f'{tmp}.exr', f'{tmp}.png', air, scene)
            os.replace(f'{tmp}.exr', out / f'{f:04d}.exr')
            os.replace(f'{tmp}.png', out / f'{f:04d}.png')          # written last: a PNG means the frame is complete
            rep['frames'].append([f, round(time.time() - t, 1)])
            print('frame', f, rep['frames'][-1][1], 's', flush=True)
        rep['total_s'] = round(time.time() - t0, 1)
    rep['peak_ram_mb'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    return rep

def sheet(files, dst, cols=3, width=1920):
    from PIL import Image, ImageDraw
    cols = min(cols, len(files)); w = min(width // cols, 960); ims = [Image.open(f).convert('RGB') for f in files]
    h = round(w * ims[0].height / ims[0].width); rows = -(-len(ims) // cols)
    s = Image.new('RGB', (w * cols, h * rows))
    for i, (im, f) in enumerate(zip(ims, files)):
        im = im.resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((8, 6), pathlib.Path(f).stem, fill=(255, 220, 90))
        s.paste(im, (i % cols * w, i // cols * h))
    s.save(dst, quality=88)

if __name__ == '__main__':
    job = json.load(open(sys.argv[1]))
    if '--quick' in sys.argv:
        w, h = job.get('size', SIZE); job.update(size=[480, round(480 * h / w / 2) * 2], samples=8, noise=.2)
    out = pathlib.Path('/tmp/storm') / job['id'] / take(job)
    rep = run(job, out)
    sheet([out / f'{f:04d}.png' for f in frames_of(job)][:9], out / 'sheet.jpg')
    print(json.dumps(rep), '\n', out / 'sheet.jpg')
