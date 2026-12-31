"""Everything a render farm could choke on, in one small scene: rigs with IK, a node clock, a picture from disk,
an animated lamp, an object that disappears and two cameras that switch on frame 31. If this file renders there, the film will too."""
import math, os
import bpy, numpy as np
from pipeline import bpy53 as b5
from scenes import looks, test_trio

def rain(n=3000, area=(26., 22., 12.), center=(0, -2, 6), speed=9., seed=5, cameras=((.45, -12.4), (-6.5, -7.5)), clear=2.5):
    """Rain is a formula of the clock T: T grows = falls, T stands = frozen, T shrinks = rises. Any frame renders alone."""
    p = np.random.default_rng(seed).uniform(-.5, .5, (n, 3)) * area
    for x, y in cameras:                                          # a drop right in front of the lens is a thick black bar
        p = p[np.hypot(p[:, 0] + center[0] - x, p[:, 1] + center[1] - y) > clear]
    me = bpy.data.meshes.new('rain'); me.from_pydata(p.tolist(), [], [])
    o = bpy.data.objects.new('rain', me); o.location = center; o['air'] = True; bpy.context.scene.collection.objects.link(o)
    g = bpy.data.node_groups.new('rain', 'GeometryNodeTree'); face, new, link = g.interface, g.nodes.new, g.links.new
    face.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); face.new_socket('T', in_out='INPUT', socket_type='NodeSocketFloat')
    face.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, out = new('NodeGroupInput'), new('NodeGroupOutput'); pos, sep, com = new('GeometryNodeInputPosition'), new('ShaderNodeSeparateXYZ'), new('ShaderNodeCombineXYZ')
    def m(op, a, b):
        n = new('ShaderNodeMath'); n.operation = op
        for k, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[k].default_value = x
            else: link(x, n.inputs[k])
        return n.outputs[0]
    link(pos.outputs[0], sep.inputs[0])
    z = m('SUBTRACT', m('FLOORED_MODULO', m('ADD', m('SUBTRACT', sep.outputs[2], m('MULTIPLY', i.outputs['T'], speed)), area[2] / 2), area[2]), area[2] / 2)
    link(sep.outputs[0], com.inputs[0]); link(sep.outputs[1], com.inputs[1]); link(z, com.inputs[2])
    sp, inst, cyl, mat = new('GeometryNodeSetPosition'), new('GeometryNodeInstanceOnPoints'), new('GeometryNodeMeshCylinder'), new('GeometryNodeSetMaterial')
    cyl.inputs['Vertices'].default_value, cyl.inputs['Radius'].default_value, cyl.inputs['Depth'].default_value = 5, .004, .34
    link(i.outputs['Geometry'], sp.inputs['Geometry']); link(com.outputs[0], sp.inputs['Position'])
    link(sp.outputs[0], inst.inputs['Points']); link(cyl.outputs['Mesh'], inst.inputs['Instance'])
    w, t, b = b5.material('rain'); b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (.8, .88, .95, 1), .1
    mat.inputs['Material'].default_value = w
    link(inst.outputs[0], mat.inputs['Geometry']); link(mat.outputs[0], out.inputs[0])
    mod = o.modifiers.new('rain', 'NODES'); mod.node_group = g; clock = b5.gn_input(mod, 'T')
    for f, v in ((1, 0.), (24, 1.), (36, 1.), (60, .2)):
        clock.value = v; clock.keyframe_insert('value', frame=f)

def picture(path='/tmp/storm_test_texture.png'):
    """A texture that exists only on this disk: the export has to pack it, or the farm shows pink."""
    from PIL import Image
    a = np.zeros((256, 256, 3), 'u1'); a[..., 0], a[..., 1] = 200, np.arange(256)[:, None] // 2; a[::32] = 255; Image.fromarray(a).save(path)
    m, t, p = b5.material('poster'); im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(path); t.links.new(im.outputs[0], p.inputs['Base Color'])
    bpy.ops.mesh.primitive_plane_add(size=2.4, location=(-7.2, 1.5, 1.6), rotation=(math.radians(90), 0, .5)); bpy.context.object.data.materials.append(m)
    return bpy.context.object

def build(job):
    test_trio.build(job); rain(); poster = picture()
    for f, gone in ((1, False), (31, True)):                      # how one file holds sets that are not seen together
        poster.hide_render = gone; poster.keyframe_insert('hide_render', frame=f)
    first = bpy.context.scene.camera; second = b5.camera((-6.5, -7.5, 5.5), (0, 0, 2), 32)
    for f, c in ((1, first), (31, second)):
        k = bpy.context.scene.timeline_markers.new(f'cam{f}', frame=f); k.camera = c
    lamp = bpy.data.objects['key'].data
    for f, e in ((1, 1000), (30, 1000), (31, 2600), (60, 1000)):
        lamp.energy = e; lamp.keyframe_insert('energy', frame=f)
