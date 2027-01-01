"""Everything between the lens and the ship: rain that can stop in the air, spray torn from the wave, mist banks for the fog pass."""
import math
import bpy, numpy as np
from pipeline import bpy53 as b5, fog
from scenes import kit
from scenes.looks import math as mth

LOOK = dict(density=.0042, reach=62., ambient=(.047, .065, .080), mist=1., rain=15000, spray=1.)
T_RAIN = ((1, 0.), (54, 2.208), (57, 2.30), (60, 2.333), (84, 2.333))   # seconds; flat = frozen. The other shots add their keys in phase 2
SPEED = 9.

def value(keys, f):
    return float(np.interp(f, [k for k, _ in keys], [v for _, v in keys]))

def drop_material():
    m, t, p = b5.material('drops'); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.80, .88, .93, 1), .03; p.inputs['IOR'].default_value = 1.333
    p.inputs['Transmission Weight'].default_value = .6
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (.66, .80, .90, 1), .07; return m

def spray_material():
    """Torn water is white and dull. As glass, drops smaller than a pixel flash, and the denoiser joins the flashes into a net."""
    m, t, p = b5.material('spray'); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = (.66, .69, .70, 1), .8, .1
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (.60, .78, .88, 1), .055; return m       # light from inside the drop, or it is a black dot in front of the sky

def rain(n, area, center, cam, mat, seed=2):
    """Each drop falls by the clock T and comes back at the top. Length = the way it travels while the shutter is open, so a stopped clock leaves hanging drops."""
    r = np.random.default_rng(seed); p = (r.random((n, 3)) - .5) * area; size = r.lognormal(0, .35, n).clip(.5, 2.2)
    o = kit.link(bpy.data.objects.new('rain', bpy.data.meshes.new('rain'))); o.data.from_pydata(p.tolist(), [], []); o.data.attributes.new('size', 'FLOAT', 'POINT').data.foreach_set('value', size.astype('f')); o.location = center; o['air'] = True
    g = bpy.data.node_groups.new('rain', 'GeometryNodeTree'); face, new, link = g.interface, g.nodes.new, g.links.new
    face.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); [face.new_socket(s, in_out='INPUT', socket_type='NodeSocketFloat') for s in ('T', 'Length', 'Width', 'Clear X', 'Clear Y')]; face.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, out, sep, com = new('NodeGroupInput'), new('NodeGroupOutput'), new('ShaderNodeSeparateXYZ'), new('ShaderNodeCombineXYZ'); link(new('GeometryNodeInputPosition').outputs[0], sep.inputs[0])
    t = type('T', (), dict(nodes=g.nodes, links=g.links)); wrap = lambda x, a: mth(t, 'SUBTRACT', mth(t, 'FLOORED_MODULO', mth(t, 'ADD', x, a / 2), a), a / 2)
    px = wrap(mth(t, 'SUBTRACT', sep.outputs[0], mth(t, 'MULTIPLY', i.outputs['T'], SPEED * .20)), area[0]); link(px, com.inputs[0]); link(sep.outputs[1], com.inputs[1]); link(wrap(mth(t, 'SUBTRACT', sep.outputs[2], mth(t, 'MULTIPLY', i.outputs['T'], SPEED)), area[2]), com.inputs[2])
    sp, inst, ball, mt, at = new('GeometryNodeSetPosition'), new('GeometryNodeInstanceOnPoints'), new('GeometryNodeMeshIcoSphere'), new('GeometryNodeSetMaterial'), new('GeometryNodeInputNamedAttribute'); at.data_type = 'FLOAT'; at.inputs['Name'].default_value = 'size'
    ball.inputs['Radius'].default_value, ball.inputs['Subdivisions'].default_value = 1., 2; s = new('ShaderNodeCombineXYZ'); w = mth(t, 'MULTIPLY', at.outputs[0], i.outputs['Width']); link(w, s.inputs[0]); link(w, s.inputs[1]); link(mth(t, 'ADD', mth(t, 'MULTIPLY', w, 1.5), mth(t, 'MULTIPLY', i.outputs['Length'], .5)), s.inputs[2])
    link(i.outputs['Geometry'], sp.inputs['Geometry']); link(com.outputs[0], sp.inputs['Position']); inst.inputs['Rotation'].default_value = (0, math.atan(.20), 0)
    dx, dy = mth(t, 'SUBTRACT', px, i.outputs['Clear X']), mth(t, 'SUBTRACT', sep.outputs[1], i.outputs['Clear Y']); near = mth(t, 'LESS_THAN', mth(t, 'ADD', mth(t, 'MULTIPLY', dx, dx), mth(t, 'MULTIPLY', dy, dy)), 1.3 ** 2)   # a drop right in front of the lens is a thick black bar
    cut = new('GeometryNodeDeleteGeometry'); link(sp.outputs[0], cut.inputs['Geometry']); link(near, cut.inputs['Selection']); link(cut.outputs[0], inst.inputs['Points']); link(ball.outputs['Mesh'], inst.inputs['Instance']); link(s.outputs[0], inst.inputs['Scale'])
    mt.inputs['Material'].default_value = mat; link(inst.outputs[0], mt.inputs['Geometry']); link(mt.outputs[0], out.inputs[0]); mod = o.modifiers.new('rain', 'NODES'); mod.node_group = g
    T, ln, wd = b5.gn_input(mod, 'T'), b5.gn_input(mod, 'Length'), b5.gn_input(mod, 'Width')
    for f, v in T_RAIN:
        T.value = v; T.keyframe_insert('value', frame=f)
    for f, v in ((1, .26), (54, .26), (57, .12), (60, 0.), (84, 0.)):
        ln.value = v; ln.keyframe_insert('value', frame=f)
    for f, v in ((1, .0040), (54, .0040), (60, .0021), (84, .0021)):    # a blurred streak is fainter than a still drop, so it is drawn wider
        wd.value = v; wd.keyframe_insert('value', frame=f)
    b5.gn_input(mod, 'Clear X').value, b5.gn_input(mod, 'Clear Y').value = cam.location.x - center[0], cam.location.y - center[1]; return o

def dots(name, p, r, mat):
    """Hundreds of thousands of drops as true spheres: Cycles draws a point cloud without any mesh."""
    o = kit.link(bpy.data.objects.new(name, bpy.data.meshes.new(name))); me = o.data; me.vertices.add(len(p)); me.vertices.foreach_set('co', p.astype('f').ravel()); me.attributes.new('r', 'FLOAT', 'POINT').data.foreach_set('value', r.astype('f')); me.update(); o['air'] = True
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); new, link = g.nodes.new, g.links.new; g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, out, mp, mt, at = new('NodeGroupInput'), new('NodeGroupOutput'), new('GeometryNodeMeshToPoints'), new('GeometryNodeSetMaterial'), new('GeometryNodeInputNamedAttribute'); at.data_type = 'FLOAT'; at.inputs['Name'].default_value = 'r'
    link(i.outputs[0], mp.inputs['Mesh']); link(at.outputs[0], mp.inputs['Radius']); mt.inputs['Material'].default_value = mat; link(mp.outputs[0], mt.inputs['Geometry']); link(mt.outputs[0], out.inputs[0]); o.modifiers.new('dots', 'NODES').node_group = g; return o

def spray(crest, mat, eye, much=1., seed=3):
    """Ribbons of drops thrown from the lip, a cloud along the crest, and water bursting up where the wave meets the ship's side."""
    r = np.random.default_rng(seed); P, R = [], []
    def ribbons(src, groups, each, v, spread, life, rad):
        a = src[r.integers(0, len(src), groups)]
        for q in a:
            n = int(each * r.lognormal(0, .8)) + 4; vel = np.array(v) * r.lognormal(0, .35) + r.normal(0, 1, 3) * spread; t = life * r.random(n) ** 1.6; p = q + vel * t[:, None] - np.array([0, 0, 4.905]) * t[:, None] ** 2 + r.normal(0, 1, (n, 3)) * (.03 + .32 * t[:, None])
            P.append(p); R.append(rad * r.lognormal(0, .7, n) * (1 - .4 * t / life))
    m = lambda n: int(n * much)
    if len(crest['lip']): ribbons(crest['lip'], m(5200), 74, (-2.4, 0, -.5), (.8, .8, .8), .48, .0062)
    if len(crest['top']): ribbons(crest['top'], m(450), 60, (-1.2, -.4, 1.8), (.8, .7, .7), .5, .006)
    if len(crest['foot']): ribbons(crest['foot'], m(1000), 80, (-.4, 0, 5.2), (.8, .6, 1.8), .8, .0058)
    b = crest['foot']
    for y, k in ((21., 1.), (30., 1.), (12.5, .5)):
        ribbons(b[np.abs(b[:, 1] - y) < 2.2], m(700 * k), 70, (-.7, 0, 7.0), (.9, .8, 1.7), .85, .0058)
    p, q = np.concatenate(P), np.concatenate(R).clip(.002, .026); ok = ~((p[:, 0] < 2.5) & (p[:, 2] < .01)) & (np.hypot(p[:, 0] + .3, p[:, 1]) > 2.2); p, q = p[ok], q[ok]; q = np.minimum(q, .0011 * np.linalg.norm(p - np.array(eye), axis=1)); return dots('spray', p, q, mat)       # no drop wider than about 2.5 pixels: bigger ones look like snow

def build(job, frame, crest, cam):
    L = {**LOOK, **job.get('air', {})}; s = bpy.context.scene; mat = drop_material(); fog.use(s, L['density'], L['reach'])
    if L['rain']:
        rain(L['rain'], (26., 44., 15.), (2., 16., 7.4), cam, mat)
    if L['spray']:
        spray(crest, spray_material(), cam.location, L['spray'])
    b = []
    if L['mist']:
        r = np.random.default_rng(9); k = L['mist']
        for y in np.arange(7, 60, 5.5):                               # where the sea beats against the ship
            b += [4.6 + r.normal(0, .5), y, -.9 + r.normal(0, .5), 2.0, 3.4, 2.5, .13 * k]
        for x, y, z, a, c, h, d in ((3.3, 21., 1.0, 1.3, 2.6, 2.3, 1.05), (3.6, 30., 1.4, 1.6, 3.4, 2.6, .55), (4.4, 12.5, -.2, 1.3, 2.2, 1.4, .50)):   # bursts that come over the rail
            b += [x, y, z, a, c, h, d * k]
        src = crest['top'] if len(crest['top']) else crest['lip']
        for q in src[r.integers(0, len(src), 18)]:                    # blown off the crest
            b += [q[0] - .8, q[1], q[2] + .5, 2.2, 4.0, 1.7, .026 * k]
        b += [-4., 36., .2, 12., 10., .8, .020 * k]                      # a thin layer over the wet deck
    s['air'] = dict(density=L['density'], reach=L['reach'], glow=1., lift=5., sky=list(L['ambient']), banks=[float(x) for x in b])
