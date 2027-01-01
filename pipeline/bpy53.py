"""Helpers checked against bpy 5.3.1 (2027-01-01). Use these instead of older Blender API calls."""
import bpy, math
from mathutils import Vector
from bpy_extras import anim_utils

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def material(name):
    m = bpy.data.materials.new(name)
    t = m.node_tree                                   # exists from the start in 5.x
    return m, t, next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')

def fcurves(id_data):
    """action.fcurves is gone in 5.x: curves live in the channelbag of the action slot."""
    ad = id_data.animation_data
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bag.fcurves

def gn_input(modifier, socket_name):
    """modifier["Socket_1"] is gone in 5.3: returns an object with .value and .keyframe_insert('value', frame=f)."""
    ident = next(i.identifier for i in modifier.node_group.interface.items_tree
                 if i.item_type == 'SOCKET' and i.in_out == 'INPUT' and i.name == socket_name)
    return getattr(modifier.properties.inputs, ident)

def compositor(scene):
    """scene.node_tree and the Composite node are gone: use a node group that ends in Group Output."""
    g = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    scene.compositing_node_group = g
    scene.render.compositor_device = 'CPU'            # no EGL errors on machines without a display
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    return g, g.nodes.new('CompositorNodeRLayers'), g.nodes.new('NodeGroupOutput')

def use_device(scene, want='GPU', order=('OPTIX', 'CUDA')):
    """Returns (backend, device name). Raises if a GPU was asked for and Cycles would silently use the CPU."""
    if want == 'CPU':
        scene.cycles.device = 'CPU'
        return 'CPU', 'cpu'
    p = bpy.context.preferences.addons['cycles'].preferences
    for backend in order:
        try:
            p.compute_device_type = backend
        except TypeError:
            continue
        p.get_devices()
        gpus = [d for d in p.devices if d.type == backend]
        if gpus:
            for d in p.devices:
                d.use = d.type == backend
            scene.cycles.device = 'GPU'
            scene.cycles.denoising_use_gpu = True
            return backend, gpus[0].name
    raise RuntimeError('No GPU visible to Cycles: stop, do not render on the CPU at GPU prices')

def quality(scene, w=960, h=540, samples=64, noise=0.05, motion_blur=False):
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, 24
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, noise
    c.use_denoising, c.denoiser, c.denoising_input_passes, c.denoising_prefilter = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 8, 8, 16, 0
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 6.0, False, False
    c.use_animated_seed = True
    r.use_persistent_data = True                      # keeps the scene on the GPU between frames
    r.use_motion_blur, r.motion_blur_shutter = motion_blur, 0.5
    v = scene.view_settings
    v.view_transform, v.look = 'AgX', 'AgX - Medium High Contrast'   # look names carry the "AgX - " prefix

def area_light(name, loc, target, energy, color, size):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy, d.color, d.size = energy, color, size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False                          # otherwise the lamp shows as a glowing rectangle
    bpy.context.scene.collection.objects.link(o)
    return o

def camera(loc, target, lens=30, roll=0.0):
    d = bpy.data.cameras.new('cam'); d.lens = lens
    o = bpy.data.objects.new('cam', d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.rotation_euler.rotate_axis('Z', roll)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o

def fog(center, size, density, anisotropy=0.55):
    """A real volume: only for a light shaft with a shadow in it, and small. Everywhere else fog.use(scene)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.object; o.scale = size; o.name = 'fog'
    m = bpy.data.materials.new('fog'); t = m.node_tree
    for n in [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED']:
        t.nodes.remove(n)
    v = t.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value, v.inputs['Anisotropy'].default_value = density, anisotropy
    t.links.new(v.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Volume'])
    o.data.materials.append(m)
    return o

def world(color, strength):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w
    b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    b.inputs[0].default_value, b.inputs[1].default_value = (*color, 1), strength

def raw_output(scene):
    """Half-float EXR, scene linear. The alpha channel carries the distance for pipeline/fog.py."""
    s = scene.render.image_settings
    s.media_type, s.file_format, s.color_mode, s.color_depth, s.exr_codec = 'IMAGE', 'OPEN_EXR', 'RGBA', '16', 'DWAA'
    scene.render.use_stamp_filename = False          # raw frames go to a public release: no path of the farm account in the header

def save_exr(scene, path):
    raw_output(scene); bpy.data.images['Render Result'].save_render(str(path), scene=scene)
