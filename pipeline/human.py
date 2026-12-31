"""The main character: a muscular man of ordinary height in a wet T-shirt, trousers and boots, seen from behind.
Same free CC0 body as the giants. The shirt and trousers are MakeHuman's own clothing layer, so they follow every muscle."""
import math
import bpy, numpy as np
from pipeline import body as mh, bpy53 as b5, giant
from scenes import looks

SHAPE = dict(mh.MUSCULAR)

def cloth(name, color, rough, scale, strength):
    m, t, p = b5.material(name); co = looks.coords(t)
    folds = looks.node(t, 'TexNoise', [(co, 'Vector')], Scale=scale, Detail=5., Distortion=1.2)
    weave = looks.node(t, 'TexNoise', [(co, 'Vector')], Scale=420., Detail=1.)
    b1 = looks.node(t, 'Bump', [(folds.outputs[0], 'Height')], Strength=strength, Distance=.02); b2 = looks.node(t, 'Bump', [(weave.outputs[0], 'Height'), (b1.outputs[0], 'Normal')], Strength=.12, Distance=.002)
    t.links.new(b2.outputs[0], p.inputs['Normal']); p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .10, .25
    return m

def skin():
    m, t, p = b5.material('skin'); co = looks.coords(t); looks.bump(t, p, co, 60, .18, .004)
    for k, v in (('Base Color', (.36, .2, .14, 1)), ('Roughness', .34), ('Subsurface Weight', .12), ('Coat Weight', .3)):
        p.inputs[k].default_value = v
    return m

def hem(me):
    """Turn the zigzag border of a cut-out piece of clothing into a clean line."""
    use = {}
    for f in me.polygons:
        for e in f.edge_keys: use[e] = use.get(e, 0) + 1
    near = {}
    for (a, b), n in sorted(use.items()):
        if n == 1: near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    co = np.array([x.co[:] for x in me.vertices])
    for _ in range(14):
        new = {i: co[i] * .4 + co[n].mean(0) * .6 for i, n in near.items()}
        for i, c in new.items(): co[i] = c
    me.vertices.foreach_set('co', co.ravel().astype('f')); me.update()

def piece(name, v, faces, mat, push=0., arm=None, thick=0.):
    ids = sorted({i for f in faces for i in f}); r = {x: k for k, x in enumerate(ids)}
    me = bpy.data.meshes.new(name); me.from_pydata(v[ids].tolist(), [], [[r[i] for i in f] for f in faces]); me.shade_smooth(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    hem(me)
    if push:
        n = np.array([x.normal[:] for x in me.vertices]); co = np.array([x.co[:] for x in me.vertices]) + n * push; me.vertices.foreach_set('co', co.ravel()); me.update()
    if arm:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    if thick:
        s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness, s.offset = thick, 1
    o.modifiers.new('smooth', 'SUBSURF').render_levels = 1
    return o

def build(height=1.82, shirt=(.018, .02, .024), trousers=(.03, .028, .024)):
    v, g = mh.load(SHAPE); _, _, head, tail, _, _ = giant.load(); a = giant.rig('human', head, tail)
    mid = lambda f: v[f].mean(0); tights = g['helper-tights']; at = {b[0]: i for i, b in enumerate(giant.BONES)}; sh, el = head[at['luarm']], tail[at['luarm']]
    down_arm = lambda c: float((np.array([abs(c[0]), c[1], c[2]]) - sh) @ (el - sh) / ((el - sh) @ (el - sh)))      # 0 at the shoulder, 1 at the elbow
    arm_side = lambda c: abs(c[0]) > sh[0]
    top = [f for f in tights if .93 < mid(f)[2] < 1.50 and not (arm_side(mid(f)) and down_arm(mid(f)) > .60)]; low = [f for f in tights if .10 < mid(f)[2] <= 1.0 and abs(mid(f)[0]) < .32]
    boots = [f for f in g['body'] if mid(f)[2] < .20 and abs(mid(f)[0]) < .5]
    piece('skin', v, [f for f in g['body'] if mid(f)[2] > .20], skin(), 0, a)
    piece('shirt', v, top, cloth('shirt', shirt, .5, 9., .6), .005, a, .003); piece('trousers', v, low, cloth('trousers', trousers, .68, 6., 1.), .02, a, .005)
    piece('boots', v, boots, cloth('boots', (.012, .011, .01), .3, 14., .3), .014, a, .004)
    a.scale = (height / 1.75,) * 3
    for s, side in (('l', 1), ('r', -1)):
        giant.aim(a, s + 'uarm', (side * .30, .04, -1)); giant.aim(a, s + 'farm', (side * .10, -.16, -1))
    return a
