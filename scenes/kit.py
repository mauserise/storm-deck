"""Building blocks of the set: many small parts in one mesh, scanned surfaces with water on them, imported small objects."""
import math, pathlib
import bpy, numpy as np
from mathutils import Matrix, Vector
from pipeline import bpy53 as b5
from scenes.looks import node, math as mth

ASSETS = pathlib.Path(__file__).resolve().parents[1] / 'assets'

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def mesh(name, v, f, mat=None, smooth=False, uv=None):
    """Arrays in, object out. f: list of tuples, or an (n, 4) array (fast, for big grids)."""
    me = bpy.data.meshes.new(name); v = np.asarray(v, 'f')
    if isinstance(f, np.ndarray):
        n = len(f); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(n * 4); me.loops.foreach_set('vertex_index', f.astype('i').ravel())
        me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 4, 4, 'i')); me.update(calc_edges=True)
    else:
        me.from_pydata(v.tolist(), [], f)
    if uv is not None:
        idx = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', idx); me.uv_layers.new(name='mark').data.foreach_set('uv', np.asarray(uv, 'f')[idx].ravel())
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))

class Parts:
    """Hundreds of boxes, rods and tubes of one material become one object. World coordinates, so scanned surfaces never repeat from part to part."""
    def __init__(s, name, mat, bevel=.006, smooth=True):
        s.name, s.mat, s.bevel, s.v, s.f, s.smooth = name, mat, bevel, [], [], smooth
    def add(s, v, f):
        n = len(s.v); s.v += [tuple(p) for p in v]; s.f += [tuple(i + n for i in q) for q in f]
    def box(s, at, size, rot=None):
        m = (rot.to_matrix() if rot is not None and not isinstance(rot, Matrix) else rot) or Matrix.Identity(3); at = Vector(at)
        v = [at + m @ Vector((x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        s.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    def beam(s, a, b, w, h=None):
        """A square bar from a to b."""
        a, b = Vector(a), Vector(b); d = b - a; s.box((a + b) / 2, (w, h or w, d.length), d.to_track_quat('Z', 'Y').to_matrix())
    def tube(s, pts, r, sides=10, cap=True):
        pts = [Vector(p) for p in pts]; up = Vector((.03, .02, 1)).normalized(); v, f = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); x = d.cross(up if abs(d.dot(up)) < .95 else Vector((1, 0, 0))).normalized(); y = d.cross(x)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            v += [p + (x * math.cos(a) + y * math.sin(a)) * rr for a in (2 * math.pi * k / sides for k in range(sides))]
        for i in range(len(pts) - 1):
            f += [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for k in range(sides)]
        if cap:
            f += [tuple(range(sides))[::-1], tuple(range(len(v) - sides, len(v)))]
        s.add(v, f)
    def rod(s, a, b, r, sides=10):
        s.tube([a, b], r, sides)
    def rope(s, a, b, sag, r, sides=6, n=18):
        a, b = Vector(a), Vector(b); s.tube([a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (i / n for i in range(n + 1))], r, sides)
    def ring(s, at, R, r, axis='x', n=28, sides=8, turn=1.):
        ax = {'x': lambda c, q: (0, c, q), 'y': lambda c, q: (c, 0, q), 'z': lambda c, q: (c, q, 0)}[axis]
        s.tube([Vector(at) + Vector(ax(math.cos(a), math.sin(a))) * R for a in (2 * math.pi * turn * i / n for i in range(n + 1))], r, sides, cap=False)
    def done(s):
        if not s.v:
            return None
        o = mesh(s.name, s.v, s.f, s.mat, s.smooth)
        if s.smooth:
            o.data.set_sharp_from_angle(angle=math.radians(38))
        if s.bevel:
            b = o.modifiers.new('bevel', 'BEVEL'); b.width, b.segments, b.limit_method, b.angle_limit, b.harden_normals = s.bevel, 2, 'ANGLE', math.radians(50), s.smooth
        return o

def image(path, colour=True):
    i = bpy.data.images.load(str(ASSETS / path), check_existing=True)
    if not colour:
        i.colorspace_settings.name = 'Non-Color'
    return i

def scan(t, name, size, co, kinds=('col', 'nor', 'rough')):
    """A scanned surface laid on from three sides, `size` metres per picture."""
    m = node(t, 'Mapping', [(co, 'Vector')], Scale=(1 / size,) * 3); out = []
    for k in kinds:
        n = t.nodes.new('ShaderNodeTexImage'); n.image = image(f'surfaces/{name}_{k}.jpg', k == 'col'); n.projection, n.projection_blend = 'BOX', .25
        t.links.new(m.outputs[0], n.inputs[0]); out.append(n.outputs[0])
    return out

def ramp(t, x, a, b, lo=0., hi=1.):
    return node(t, 'MapRange', [(x, 'Value')], From_Min=a, From_Max=b, To_Min=lo, To_Max=hi).outputs[0]

def mix(t, fac, a, b, how='MIX'):
    n = t.nodes.new('ShaderNodeMix'); n.data_type, n.blend_type = 'RGBA', how
    for i, x in ((0, fac), (6, a), (7, b)):
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        elif isinstance(x, tuple): n.inputs[i].default_value = (*x, 1) if len(x) == 3 else x
        else: t.links.new(x, n.inputs[i])
    return n.outputs[2]

def noise(t, co, scale, detail=6., rough=.55, stretch=None):
    if stretch:
        co = node(t, 'Mapping', [(co, 'Vector')], Scale=stretch).outputs[0]
    return node(t, 'TexNoise', [(co, 'Vector')], Scale=scale, Detail=detail, Roughness=rough).outputs[0]

def metal(name, tint=(1, 1, 1), surface='rusty_metal_04', size=1.6, dark=.5, rust=None, wet=.75, run=True, metallic=.0, normal=.8, mark=None, rusty=.0, streak=.7):
    """Scanned metal under running water. `rust` = (colour of the paint): the scan gives the rust, the paint colour is ours.
    The water is a clear coat of its own: sharp where it runs, dull where the metal is only damp."""
    m, t, p = b5.material(name); geo = t.nodes.new('ShaderNodeNewGeometry'); co = geo.outputs['Position']
    col, nor, rgh = scan(t, surface, size, co)
    if rust is not None:
        hsv = t.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; t.links.new(col, hsv.inputs[0])
        big = noise(t, co, .9, 5.); edge = mth(t, 'ADD', hsv.outputs[1], mth(t, 'MULTIPLY', mth(t, 'SUBTRACT', big, .5), .9))
        runs = noise(t, co, 1., 5., .6, (3.2, 3.2, .22)); edge = mth(t, 'ADD', edge, mth(t, 'MULTIPLY', mth(t, 'SUBTRACT', runs, .5), streak)); mask = ramp(t, edge, .46 - rusty, .68 - rusty); shade = mix(t, 1., rust, ramp_grey(t, hsv.outputs[2], .55, 1.05), 'MULTIPLY')
        col = mix(t, mask, shade, mix(t, 1., col, (.42, .30, .26), 'MULTIPLY'))
    if mark:
        uv = t.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'mark'; im = t.nodes.new('ShaderNodeTexImage'); im.image = image(mark, False); im.extension = 'CLIP'; t.links.new(uv.outputs[0], im.inputs[0])
        worn = ramp(t, noise(t, co, 5., 9., .7), .40, .52); col = mix(t, mth(t, 'MULTIPLY', im.outputs[0], worn), col, (.34, .33, .31))
    t.links.new(mix(t, 1., col, tuple(dark * c for c in tint), 'MULTIPLY'), p.inputs['Base Color'])
    t.links.new(mth(t, 'MULTIPLY', rgh, .8), p.inputs['Roughness']); p.inputs['Metallic'].default_value = metallic
    nm = node(t, 'NormalMap', [(nor, 'Color')], Strength=normal); dent = node(t, 'Bump', [(noise(t, co, 1.3, 3., .5), 'Height'), (nm.outputs[0], 'Normal')], Strength=.5, Distance=.05); t.links.new(dent.outputs[0], p.inputs['Normal'])      # nothing on an old ship is flat
    if wet:
        s = noise(t, co, 1., 7., .6, (9., 9., .55) if run else (3., 3., 3.))
        t.links.new(ramp(t, s, .36, .60, .25 * wet, wet), p.inputs['Coat Weight']); t.links.new(ramp(t, s, .40, .62, .34, .05), p.inputs['Coat Roughness'])
        b = node(t, 'Bump', [(s, 'Height')], Strength=.55, Distance=.02); t.links.new(b.outputs[0], p.inputs['Coat Normal']); p.inputs['Coat IOR'].default_value = 1.33
    return m

def ramp_grey(t, x, lo, hi):
    v = ramp(t, x, 0., 1., lo, hi); c = t.nodes.new('ShaderNodeCombineColor')
    for i in range(3):
        t.links.new(v, c.inputs[i])
    return c.outputs[0]

def glow(name, color, power, room=False):
    m, t, p = b5.material(name); p.inputs['Base Color'].default_value = (.02, .02, .02, 1)
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (*color, 1), power
    if room:                                                        # a lit room behind dirty glass: ceiling brighter than floor, things standing in it
        co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']; a = noise(t, co, 1., 4., .6, (1.1, 1., .5)); b = noise(t, co, 1., 2., .5, (4.5, 1., 1.2))
        t.links.new(mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', ramp(t, a, .36, .64, .25, 1.3), ramp(t, b, .40, .52, .45, 1.)), power), p.inputs['Emission Strength'])
    return m

def spot(at, target, power, color=(1, .56, .24), cone=2.4, size=.08, blend=.5):
    l = bpy.data.lights.new('lamp', 'SPOT'); l.energy, l.color, l.spot_size, l.shadow_soft_size, l.spot_blend = power, color, cone, size, blend
    o = link(bpy.data.objects.new('lamp', l)); o.location, o.visible_camera = at, False; o['fog'] = .5
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return o

def bulb(at, power, color=(1, .56, .24), size=.06):
    l = bpy.data.lights.new('bulb', 'POINT'); l.energy, l.color, l.shadow_soft_size = power, color, size
    o = link(bpy.data.objects.new('bulb', l)); o.location, o.visible_camera = at, False; o['fog'] = .4; return o

_models = {}
def model(name, at, turn=(0, 0, 0), scale=1., only=None, damp=.45):
    """A scanned object from assets/objects. Loaded once; every further copy shares the mesh. `damp` darkens it: wet things are darker."""
    key = (name, bpy.context.scene.as_pointer())
    if key not in _models:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ASSETS / 'objects' / name / f'{name}.gltf')); new = [o for o in bpy.data.objects if o not in old]
        keep = []
        for o in sorted(new, key=lambda o: o.name):
            if o.type == 'MESH':
                keep.append((o.name, o.data, o.matrix_world.copy()))
                for m in o.data.materials:
                    wet_down(m, damp)
        for o in new:
            bpy.data.objects.remove(o)
        _models[key] = keep
    M = Matrix.Translation(at) @ Matrix.Rotation(turn[2], 4, 'Z') @ Matrix.Rotation(turn[1], 4, 'Y') @ Matrix.Rotation(turn[0], 4, 'X') @ Matrix.Scale(scale, 4); out = []
    for n, me, mw in _models[key]:
        if only is None or any(w == n for w in only):
            o = link(bpy.data.objects.new(n, me)); base = mw if only is None or len(only) > 1 else Matrix.Identity(4); o.matrix_world = M @ base; out.append(o)
    return out

def wet_down(m, damp):
    if m is None or m.get('damp'):
        return
    m['damp'] = True; t = m.node_tree; p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if p is None:
        return
    i = p.inputs['Base Color']
    if i.is_linked:
        src = i.links[0].from_socket; t.links.new(mix(t, 1., src, (damp,) * 3, 'MULTIPLY'), i)
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value, p.inputs['Coat IOR'].default_value = .8, .08, 1.33
