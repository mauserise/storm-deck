"""Fog after the render: 2.2 to 2.5 times faster than a real fog volume, and its strength can be changed without a new render.
While rendering, the alpha channel of every EXR carries the distance to the surface (0 = lens, 1 = `reach` metres). Afterwards the light that
the lamps scatter on the way to each pixel is computed on a coarse 3D grid and read at that distance: lamps glow, far things fade.
What it cannot do is cast shadows inside the fog. A shot that needs a light shaft with a shadow in it (the iron door) also gets a small real volume: bpy53.fog().
python -m pipeline.fog jobs/film.json film.air.json      camera and lamps of every frame, for frames that a farm renders"""
import json, math, sys
import numpy as np

GRID = (120, 52, 48)                                                 # across, down, along the view
FINE = (288, 120, 72)                                                # the same when the scene has mist banks, which need more detail

def use(scene, density=.0055, reach=45., glow=1.):
    """Call once in build(), instead of a fog cube. Lamps that must not light the fog: lamp["no_fog"] = True; weaker in the fog only: lamp["fog"] = .5"""
    from pipeline import bpy53 as b5
    scene['air'] = dict(density=density, reach=reach, glow=glow)
    scene.view_layers[0].use_pass_mist = True
    m = scene.world.mist_settings; m.start, m.depth, m.falloff = 0., reach, 'LINEAR'     # reach = where the fog ends, or thin rain in front of the sky fades away
    g, layers, out = b5.compositor(scene); a = g.nodes.new('CompositorNodeSetAlpha'); a.inputs['Type'].default_value = 'Replace Alpha'
    g.links.new(layers.outputs['Image'], a.inputs['Image']); g.links.new(layers.outputs['Mist'], a.inputs['Alpha']); g.links.new(a.outputs[0], out.inputs[0])
    scene.render.use_compositing = True

def state(scene):
    """Everything the fog needs to know about the current frame. None if the scene has no fog."""
    if 'air' not in scene:
        return None
    cam = scene.camera; m = cam.matrix_world; r = scene.render; lamps = []
    for o in scene.objects:
        if o.type != 'LIGHT' or o.hide_render or o.get('no_fog') or o.data.energy <= 0:
            continue
        l = o.data; w = o.matrix_world
        lamps.append(dict(kind=l.type, at=list(w.translation), axis=list(-w.to_3x3().normalized().col[2]), power=[l.energy * c * 2 ** l.exposure * o.get('fog', 1.) for c in l.color],
                          size=getattr(l, 'size', 0) if l.type == 'AREA' else getattr(l, 'shadow_soft_size', 0), cone=getattr(l, 'spot_size', 0), blend=getattr(l, 'spot_blend', 0)))
    b = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    sky = [] if b is None or b.inputs[0].is_linked else [c * b.inputs[1].default_value for c in b.inputs[0].default_value[:3]]
    sky = list(scene['air'].get('sky', sky or (.013, .02, .027)))        # with a sky picture give its average colour: scene["air"]["sky"]
    banks = np.reshape(list(scene['air'].get('banks', [])), (-1, 7)).tolist()     # thicker places, seven numbers each: x, y, z, three radii, density at the centre
    return dict(banks=banks, density=scene['air']['density'], reach=scene['air']['reach'], glow=scene['air']['glow'], lift=scene['air'].get('lift', 0.), sky=sky, lamps=lamps, eye=list(m.translation),
                right=list(m.to_3x3().col[0]), up=list(m.to_3x3().col[1]), ahead=list(-m.to_3x3().col[2]), half=cam.data.sensor_width / cam.data.lens / 2,
                aspect=r.resolution_y / r.resolution_x, shift=[cam.data.shift_x, cam.data.shift_y])

def puffs(P, seed=4):
    """Smooth 3D cloud pattern, 0 to about 2, the same on every machine: sums of sines in random directions."""
    r = np.random.default_rng(seed); z = np.zeros(P.shape[:-1], 'f'); P = P.astype('f')
    for f, a in ((.35, 1.), (.8, .8), (1.7, .62), (3.4, .42)):
        for _ in range(4):
            d = r.normal(size=3); d /= np.linalg.norm(d); z += a * np.sin(P @ (d * f * 2).astype('f') + np.float32(r.uniform(0, 6.28)) + .9 * np.sin(P @ (r.normal(size=3) * f).astype('f')))
    return np.clip(.75 + .42 * z, 0, 2.4)

def thickness(P, s):
    """Density at every point of the grid: the even fog plus the mist banks."""
    d = np.full(P.shape[:-1], s['density'], 'f')
    if s.get('banks'):
        more = np.zeros_like(d)
        for x, y, z, a, b, c, k in s['banks']:
            more += k * np.exp(-((P[..., 0] - x) / a) ** 2 - ((P[..., 1] - y) / b) ** 2 - ((P[..., 2] - z) / c) ** 2)
        on = more > 1e-4; more[on] *= puffs(P[on]); d += more
    return d

def volume(s, g=.55, white=.5):
    """Light scattered towards the lens up to each depth, and what the banks let through: array (down, across, depth + 1, 4)."""
    W, H, N = FINE if s.get('banks') else GRID; x, y = (np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2; X, Y = np.meshgrid(x, y)
    a = lambda k: np.array(s[k], float)
    d = a('ahead') + ((X + 2 * s['shift'][0]) * s['half'])[..., None] * a('right') + ((Y * s['aspect'] + 2 * s['shift'][1]) * s['half'])[..., None] * a('up')
    long = np.linalg.norm(d, axis=-1, keepdims=True); d /= long
    e = s['reach'] * np.linspace(0, 1, N + 1) ** 2; t, dt = (e[1:] + e[:-1]) / 2, np.diff(e)
    P = a('eye') + d[:, :, None] * t[None, None, :, None]; D = thickness(P, s) * dt; tau = np.cumsum(D, 2); through = np.exp(-(tau - D / 2)) * D * white
    S = np.zeros((H, W, N, 3)) + np.array(s['sky']) * (1 + s.get('lift', 0) * (1 - s['density'] * dt / np.maximum(D, 1e-9)))[..., None]      # thick mist scatters light many times: brighter than thin fog
    phase = lambda c: (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * c) ** 1.5)
    for l in s['lamps']:
        ax = np.array(l['axis'])
        if l['kind'] == 'SUN':
            S += (phase(-(d @ ax)))[:, :, None, None] * np.array(l['power']); continue
        v = P - np.array(l['at']); r2 = (v ** 2).sum(-1) + max(l['size'] / 2, .15) ** 2; u = v / np.sqrt(r2)[..., None]; k = np.full(r2.shape, 1 / (4 * np.pi))
        if l['kind'] == 'AREA':
            k = np.clip(u @ ax, 0, 1) / 4
        elif l['kind'] == 'SPOT':
            edge = math.cos(l['cone'] / 2); k = k * np.clip((u @ ax - edge) / max((1 - edge) * l['blend'], .02), 0, 1)
        S += (k / r2 * phase(-(u * d[:, :, None]).sum(-1)))[..., None] * np.array(l['power'])
    clear = np.concatenate([np.ones((H, W, 1)), np.exp(-(tau - s['density'] * e[1:]))], 2).astype('f')[..., None]
    return np.concatenate([np.concatenate([np.zeros((H, W, 1, 3)), np.cumsum(S * through[..., None], 2)], 2).astype('f') * s['glow'], clear], 3)

def add(rgb, far, s):
    """rgb (H, W, 3) scene linear, far (H, W) 0..1 from the alpha channel. Returns the picture with fog."""
    H, W = far.shape; V = volume(s); h, w, n, _ = V.shape; far = np.clip(far, 0, 1)
    def cut(size, cells):
        p = np.clip((np.arange(size) + .5) / size * cells - .5, 0, cells - 1.001); i = p.astype(int); return i, (p - i).astype('f')
    (y, fy), (x, fx) = cut(H, h), cut(W, w); q = np.clip(np.sqrt(far) * (n - 1), 0, n - 1.001); z = q.astype(int); fz = (q - z).astype('f')[..., None]
    out = np.zeros((H, W, 4), 'f')
    for dy, wy in ((0, 1 - fy), (1, fy)):
        for dx, wx in ((0, 1 - fx), (1, fx)):
            a = V[(y + dy)[:, None], (x + dx)[None], z]; b = V[(y + dy)[:, None], (x + dx)[None], z + 1]
            out += (wy[:, None] * wx[None])[..., None] * (a + (b - a) * fz)
    return rgb * np.exp(-s['density'] * s['reach'] * far)[..., None].astype('f') * out[..., 3:] + out[..., :3]

def table(scene, frames):
    out = {}
    for f in frames:
        scene.frame_set(f); s = state(scene)
        if s is None:
            return {}
        out[str(f)] = s
    return out

if __name__ == '__main__':
    import importlib
    from pipeline import bpy53 as b5, worker
    job = json.load(open(sys.argv[1])); scene = b5.reset(); importlib.import_module('scenes.' + job['scene']).build(job)
    scene.render.resolution_x, scene.render.resolution_y = job.get('size', worker.SIZE)
    json.dump(table(scene, worker.frames_of(job)), open(sys.argv[2], 'w')); print('camera and lamps written:', sys.argv[2])
