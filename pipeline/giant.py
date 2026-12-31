"""Muscular rigid-segment giant built by code from the MakeHuman body (CC0). No skin weights, so nothing can deform badly."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from pipeline import body as mh

# How much each part is thickened. The waist stays narrow and the head small: that is what makes a body look strong and huge, not fat.
BULK = dict(uarm=1.22, farm=1.25, hand=1.3, thigh=1.16, shin=1.2, foot=1.3, chest=1.14, spine=1.02, hips=1.04, clav=1.25, neck=1.35, head=.88)
BONES = [('hips', 'spine-4', 'spine-3', None), ('spine', 'spine-3', 'spine-1', 'hips'), ('chest', 'spine-1', 'neck', 'spine'),
         ('neck', 'neck', 'head', 'chest'), ('head', 'head', 'head-2', 'neck')]
for s in 'lr':
    BONES += [(s + 'clav', s + '-clavicle', s + '-shoulder', 'chest'), (s + 'uarm', s + '-shoulder', s + '-elbow', s + 'clav'),
              (s + 'farm', s + '-elbow', s + '-hand', s + 'uarm'), (s + 'hand', s + '-hand', s + '-finger-3-1', s + 'farm'),
              (s + 'thigh', s + '-upper-leg', s + '-knee', 'hips'), (s + 'shin', s + '-knee', s + '-ankle', s + 'thigh'),
              (s + 'foot', s + '-ankle', s + '-foot-1', s + 'shin')]
    BONES += [(f'{s}f{k}', f'{s}-finger-{k}-1', f'{s}-finger-{k}-4', s + 'hand') for k in range(1, 6)]

def load():
    v, groups = mh.load()
    body = groups['body']                                                       # skip helper-* geometry
    joints = {g[6:]: v[sorted({i for f in fs for i in f})].mean(0) for g, fs in groups.items() if g.startswith('joint-')}
    head = np.array([joints[b[1]] for b in BONES]); tail = np.array([joints[b[2]] for b in BONES])
    tail[4][2] += .18
    d = tail - head
    c = np.array([v[f].mean(0) for f in body])
    t = np.clip(((c[:, None] - head) * d).sum(2) / (d ** 2).sum(1), 0, 1)
    dist = np.linalg.norm(c[:, None] - (head + t[..., None] * d), axis=2)
    reach = np.array([1.9 if b[0] in ('chest', 'hips', 'spine') else 1.35 if b[0].endswith('thigh') else .01 if b[0].endswith('clav') else 1.25 if b[0].endswith('uarm') else 1.7 if b[0] == 'head' else .75 if b[0] == 'neck' else 1. for b in BONES])   # the collar bones carry no piece of their own
    return v, body, head, tail, d, (dist / reach).argmin(1)

def rig(name, head, tail):
    arm = bpy.data.armatures.new(name); a = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(a); bpy.context.view_layer.objects.active = a
    bpy.ops.object.mode_set(mode='EDIT')
    for b, h, t in zip(BONES, head, tail):
        e = arm.edit_bones.new(b[0]); e.head, e.tail = h, t
    for b in BONES:
        if b[3]:
            arm.edit_bones[b[0]].parent = arm.edit_bones[b[3]]
    bpy.ops.object.mode_set(mode='OBJECT')
    return a

def close(bm):
    """Smooth every open border and close it with a low dome. The voxel remesh needs a watertight piece, and a bent joint must not show ragged edges.
    Everything goes in index order: a Python set of Blender objects changes its order from run to run, and two machines would build two slightly different giants."""
    bm.verts.index_update(); bm.edges.index_update()
    inside = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    left = {e.index: e for e in bm.edges if e.is_boundary}
    while left:
        ring, todo = {}, [left.pop(min(left))]
        while todo:
            e = todo.pop(); ring[e.index] = e
            todo += [left.pop(n.index) for v in e.verts for n in v.link_edges if n.index in left]
        pts = {v.index: v for k in sorted(ring) for v in ring[k].verts}
        near = {i: [e.other_vert(v) for e in v.link_edges if e.index in ring] for i, v in pts.items()}
        for _ in range(12):
            new = {i: v.co * .4 + sum((n.co for n in near[i]), Vector()) * (.6 / len(near[i])) for i, v in pts.items()}
            for i, co in new.items():
                pts[i].co = co
        c = sum((v.co for v in pts.values()), Vector()) / len(pts); r = sum((v.co - c).length for v in pts.values()) / len(pts)
        mid = bm.verts.new(c + (c - inside).normalized() * r * .45)
        for k in sorted(ring):
            loop = ring[k].link_loops[0]
            bm.faces.new((loop.link_loop_next.vert, loop.vert, mid))         # opposite direction, so the new faces look outwards

def build(name, mat, height=5.0, facet=False, core=None, bulk=BULK, voxel=.008):
    """Returns the armature object. Everything is modelled at 1.75 m, then the armature is scaled to `height`."""
    v, body, head, tail, d, owner = load()
    a = rig(name, head, tail)
    for i, b in enumerate(BONES):
        faces = [body[k] for k in np.where(owner == i)[0]]
        if len(faces) < 4:
            continue
        ids = sorted({x for f in faces for x in f}); remap = {x: k for k, x in enumerate(ids)}
        axis = d[i] / np.linalg.norm(d[i]); rel = v[ids] - head[i]; along = (rel @ axis)[:, None] * axis
        g = bulk.get(b[0], bulk.get(b[0][1:], 1.3))
        co = head[i] + along * (1 if b[0] == 'head' else .965) + (rel - along) * g     # .965 leaves the gap between segments
        for k, m, vox in ((1, mat, voxel), (.42, core, .02)):
            if m is None:
                continue
            ctr = co.mean(0); me = bpy.data.meshes.new(f'{name}_{b[0]}')
            me.from_pydata((ctr + (co - ctr) * k).tolist(), [], [[remap[x] for x in f] for f in faces])
            bm = bmesh.new(); bm.from_mesh(me)
            close(bm)
            bm.to_mesh(me); bm.free(); me.materials.append(m)
            o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o)
            r = o.modifiers.new('solid', 'REMESH'); r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', vox, not facet
            if facet:
                o.modifiers.new('facets', 'DECIMATE').ratio = .07
            o.parent, o.parent_type, o.parent_bone = a, 'BONE', b[0]
            bone = a.data.bones[b[0]]
            o.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
    a.scale = (height / 1.75,) * 3
    return a

def legs_ik(a):
    """Foot and knee targets as empties in rig space. Key the targets, never the leg bones: feet then cannot slide."""
    out = {}
    for s, x in (('l', .22), ('r', -.22)):
        for part, loc in (('foot', (x, 0, .07)), ('knee', (x * .75, -1.4, .5))):
            e = bpy.data.objects.new(f'{a.name}_{s}{part}', None); e.parent = a; e.location = loc
            bpy.context.scene.collection.objects.link(e); out[s + part] = e
        c = a.pose.bones[s + 'shin'].constraints.new('IK')
        c.chain_count, c.target, c.pole_target, c.pole_angle = 2, out[s + 'foot'], out[s + 'knee'], math.radians(-90)
    for n in ('chest', 'neck'):
        a.pose.bones[n].rotation_mode = 'XYZ'
    return out

def aim(a, bone, direction, frame=None):
    """Point a bone along a direction in rig space (x = its left, -y = forward, z = up). Do not guess Euler angles:
    bone rolls differ left and right, and the arms end up in a T-pose."""
    bpy.context.view_layer.update()
    b = a.pose.bones[bone]; head = b.matrix.translation.copy(); rot = b.matrix.to_3x3().normalized()
    turn = (rot @ Vector((0, 1, 0))).rotation_difference(Vector(direction).normalized())
    m = (turn.to_matrix() @ rot).to_4x4(); m.translation = head
    b.rotation_mode = 'QUATERNION'; b.matrix = m
    if frame is not None:
        b.keyframe_insert('rotation_quaternion', frame=frame)

def arms_ik(a):
    """Wrist and elbow targets with an influence of 0: the arms follow their own keys until a shot hands them over to the targets."""
    out = {}
    for s, x in (('l', .3), ('r', -.3)):
        for part, loc in (('hand', (x, -.2, .8)), ('elbow', (x * 3, .5, .8))):
            e = bpy.data.objects.new(f'{a.name}_{s}{part}', None); e.parent = a; e.location = loc
            bpy.context.scene.collection.objects.link(e); out[s + part] = e
        c = a.pose.bones[s + 'farm'].constraints.new('IK')
        c.chain_count, c.target, c.pole_target, c.influence = 2, out[s + 'hand'], out[s + 'elbow'], 0.
        out[s + 'arm'] = c
    return out

def lay_hand(a, s, along, frame=None):
    """Palm down, fingers pointing along a direction in rig space, thumb towards the middle of the body."""
    bpy.context.view_layer.update(); rest = lambda n: a.data.bones[n].head_local
    def frame_of(x, side):
        x = Vector(x).normalized(); side = Vector(side); y = (side - x * side.dot(x)).normalized()
        return Matrix((x, y, x.cross(y))).transposed()
    was = frame_of(rest(s + 'f3') - rest(s + 'hand'), rest(s + 'f2') - rest(s + 'f5'))
    now = frame_of(along, (-1 if s == 'l' else 1, 0, 0)); b = a.pose.bones[s + 'hand']
    m = (now @ was.transposed() @ b.bone.matrix_local.to_3x3()).to_4x4(); m.translation = b.matrix.translation
    b.rotation_mode = 'QUATERNION'; b.matrix = m
    if frame is not None:
        b.keyframe_insert('rotation_quaternion', frame=frame)

def kneel(a, ctl, f0, f1, arms=None):
    """Stand -> right knee down, both hands on the raised left knee, head bowed to the ground.
    Order matters for weight: foot back, hips drop, knee lands, chest settles, hands come to rest, head bows last."""
    n = f1 - f0; key = lambda p: round(f0 + n * p); scene = bpy.context.scene
    hips = a.pose.bones['hips']
    down = hips.bone.matrix_local.to_3x3().inverted() @ Vector((0, .02, -.42))
    for p, loc in ((.10, Vector()), (.30, down * .12), (.72, down * 1.03), (.85, down)):
        hips.location = loc; hips.keyframe_insert('location', frame=key(p))
    for p, y, z in ((0, 0, .07), (.12, .20, .16), (.24, .42, .09)):
        ctl['rfoot'].location = (-.18, y, z); ctl['rfoot'].keyframe_insert('location', frame=key(p))
    for p, y in ((0, 0), (.10, -.2), (.22, -.38)):
        ctl['lfoot'].location = (.2, y, .07 if p != .10 else .13); ctl['lfoot'].keyframe_insert('location', frame=key(p))
    for p, z in ((.2, .5), (.72, -.3)):
        ctl['rknee'].location = (-.16, -1.2, z); ctl['rknee'].keyframe_insert('location', frame=key(p))
    for bone, keys in (('spine', ((.25, 0), (.82, 14), (.95, 12))), ('chest', ((.25, 0), (.80, 24), (.95, 21))), ('neck', ((.60, 0), (1.0, 18))), ('head', ((.66, 0), (1.06, 38)))):
        for p, deg in keys:
            a.pose.bones[bone].rotation_mode = 'XYZ'; a.pose.bones[bone].rotation_euler = (math.radians(deg), 0, 0)
            a.pose.bones[bone].keyframe_insert('rotation_euler', frame=key(p))
    if arms:
        now = scene.frame_current; scene.frame_set(key(1)); knee = a.pose.bones['lshin'].head.copy()      # where the raised knee ends up
        for s, dx, dz, p in (('l', .035, .075, .90), ('r', -.045, .115, .96)):                             # left hand first, right hand on top of it
            rest = knee + Vector((dx, .10, dz)); ctrl = arms[s + 'hand']; side = 1 if s == 'l' else -1
            ctrl.location = rest + Vector((side * .10, -.02, .16)); ctrl.keyframe_insert('location', frame=key(p - .30))
            ctrl.location = rest; ctrl.keyframe_insert('location', frame=key(p))
            arms[s + 'elbow'].location = (knee.x + side * .75, .15, knee.z + .15)
            arms[s + 'arm'].influence = 0.; arms[s + 'arm'].keyframe_insert('influence', frame=key(p - .45))
            arms[s + 'arm'].influence = 1.; arms[s + 'arm'].keyframe_insert('influence', frame=key(p))
        scene.frame_set(key(1))
        for s in 'lr':
            a.pose.bones[s + 'hand'].rotation_mode = 'QUATERNION'; a.pose.bones[s + 'hand'].keyframe_insert('rotation_quaternion', frame=key(.55))
            lay_hand(a, s, (-.25 if s == 'l' else .35, -1, -.55), key(1))                                  # palms over the kneecap
        scene.frame_set(now)
