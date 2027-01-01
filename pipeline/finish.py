"""Raw frames in, finished frames out: fog, lens, bloom, AgX look, grain, cinema bars. No 3D and no farm involved, so the look can be changed as often as wanted.
python -m pipeline.finish raw_dir out_dir [--air film.air.json] [--bloom .4] [--grain .012] [--density 1.0] [--no-bars]"""
import argparse, json, pathlib, re, time
import bpy, numpy as np
from pipeline import bpy53 as b5, fog

HEIGHT = 1080 / 1920                                                 # the finished file is 16:9; the picture inside may be wider

def numbered(folder, ext='exr'):
    """{frame number: file}, whatever the farm calls its files and folders: the last number in the name counts."""
    out = {}
    for p in sorted(pathlib.Path(folder).rglob(f'*.{ext}')):
        n = re.findall(r'\d+', p.stem)
        if n:
            out[int(n[-1])] = p
    return dict(sorted(out.items()))

def read(path):
    """EXR -> (rgb, distance 0..1), top row first."""
    i = bpy.data.images.load(str(path)); i.alpha_mode = 'CHANNEL_PACKED'; w, h = i.size
    a = np.empty(w * h * i.channels, 'f'); i.pixels.foreach_get(a); a = a.reshape(h, w, -1)[::-1]; bpy.data.images.remove(i)
    return a[..., :3].copy(), (a[..., 3].copy() if a.shape[2] == 4 else np.ones((h, w), 'f'))

def picture(rgb, name='frame'):
    h, w, _ = rgb.shape; i = bpy.data.images.new(name, w, h, float_buffer=True)
    i.pixels.foreach_set(np.dstack([rgb, np.ones((h, w), 'f')])[::-1].astype('f').ravel()); i.update(); return i

def with_air(path, s, density=1.):
    rgb, far = read(path)
    if s is None:
        return rgb
    if far.min() > .999:
        raise SystemExit(f'{path}: the distance channel is missing. The farm must keep compositing switched on and the output RGBA.')
    return fog.add(rgb, far, dict(s, density=s['density'] * density, banks=[b[:6] + [b[6] * density] for b in s.get('banks', [])]))

def write(image, path, scene, depth='16'):
    s = scene.render.image_settings; s.media_type, s.file_format, s.color_mode, s.color_depth = 'IMAGE', 'PNG', 'RGB', depth
    image.save_render(str(path), scene=scene)

def quick(exr, png, s, scene):
    """Draft picture for the worker: fog and AgX only."""
    i = picture(with_air(exr, s)); write(i, png, scene); bpy.data.images.remove(i)

def lens(rgb, fringe=.0007, dark=.22):
    """A real lens: red and blue a hair apart towards the edges, corners a little darker. Scene linear, before the AgX look."""
    h, w, _ = rgb.shape; y, x = np.meshgrid(np.linspace(-1, 1, h, dtype='f') * h / w, np.linspace(-1, 1, w, dtype='f'), indexing='ij'); r2 = x * x + y * y; out = rgb.copy()
    for c, k in ((0, 1 - fringe), (2, 1 + fringe)):
        v, u = np.clip((y * k * w / h + 1) / 2 * (h - 1), 0, h - 1.001), np.clip((x * k + 1) / 2 * (w - 1), 0, w - 1.001); j, i = v.astype(int), u.astype(int); a, b = v - j, u - i; z = rgb[..., c]
        out[..., c] = (z[j, i] * (1 - a) + z[j + 1, i] * a) * (1 - b) + (z[j, i + 1] * (1 - a) + z[j + 1, i + 1] * a) * b
    return (out * (1 - dark * r2)[..., None]).astype('f')

def setup(bloom):
    scene = b5.reset(); v = scene.view_settings
    v.view_transform, v.look = 'AgX', 'AgX - Medium High Contrast'
    g, layers, out = b5.compositor(scene); g.nodes.remove(layers)
    src = g.nodes.new('CompositorNodeImage'); last = src.outputs['Image']
    if bloom:
        gl = g.nodes.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value, gl.inputs['Strength'].default_value, gl.inputs['Size'].default_value = 1.0, bloom, .7
        g.links.new(last, gl.inputs['Image']); last = gl.outputs['Image']
    g.links.new(last, out.inputs[0])
    return scene, src

def last_touch(path, frame, amount, bars):
    """Grain: new on every frame, repeatable, weaker in bright areas; it also hides banding in the dark sky. Then black bars up to 16:9."""
    i = bpy.data.images.load(str(path)); i.colorspace_settings.name = 'Non-Color'; w, h = i.size
    a = np.empty(len(i.pixels), 'f'); i.pixels.foreach_get(a); a = a.reshape(h, w, -1)[..., :3]; bpy.data.images.remove(i)
    n = np.random.default_rng(frame).normal(0, amount, (h, w, 1)).astype('f') if amount else 0
    a = np.clip(a + n * (1 - a.mean(2, keepdims=True) * .6), 0, 1); full = round(w * HEIGHT)
    if bars and h < full:
        top = (full - h) // 2; a = np.pad(a, ((top, full - h - top), (0, 0), (0, 0)))
    o = bpy.data.images.new('done', w, a.shape[0], float_buffer=True); o.colorspace_settings.name = 'Non-Color'; o.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2], 'f')]).astype('f').ravel())
    raw = bpy.data.scenes.get('raw') or bpy.data.scenes.new('raw'); raw.view_settings.view_transform = 'Raw'; write(o, path, raw); bpy.data.images.remove(o)

def finish(src_dir, out_dir, air=None, bloom=.4, grain=.012, density=1., bars=True):
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    (scene, node), t = setup(bloom), time.time(); files = numbered(src_dir); states = json.loads(pathlib.Path(air).read_text()) if air else {}
    for f, p in files.items():
        one = p.with_suffix('.air.json'); s = states.get(str(f)) or (json.loads(one.read_text()) if one.exists() else None)
        img = picture(lens(with_air(p, s, density))); node.image = img
        r = scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage = img.size[0], img.size[1], 100
        bpy.ops.render.render(scene=scene.name); dst = out_dir / f'{f:04d}.png'
        write(bpy.data.images['Render Result'], dst, scene); bpy.data.images.remove(img); last_touch(dst, f, grain, bars)
    return dict(frames=len(files), first=min(files, default=None), last=max(files, default=None), s_per_frame=round((time.time() - t) / max(1, len(files)), 1))

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('src'); p.add_argument('out'); p.add_argument('--air'); p.add_argument('--bloom', type=float, default=.4)
    p.add_argument('--grain', type=float, default=.012); p.add_argument('--density', type=float, default=1.); p.add_argument('--no-bars', action='store_true'); a = p.parse_args()
    print(finish(a.src, a.out, a.air, a.bloom, a.grain, a.density, not a.no_bars))
