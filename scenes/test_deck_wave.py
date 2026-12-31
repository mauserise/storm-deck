"""First-person view of a wet deck under a frozen 17 m wave. The wave is one mesh made by formula: no simulation, any frame renders alone."""
import math
import bpy, numpy as np
from mathutils import Vector
from pipeline import bpy53 as b5, fog
from scenes import looks

def fbm(x, y, octaves, scale, seed):
    r = np.random.default_rng(seed); z = np.zeros_like(x); a = 1.
    for i in range(octaves):
        for _ in range(5):
            th, f = r.uniform(0, 2 * np.pi), scale * 2 ** i * r.uniform(.8, 1.25)
            z += a * np.sin((x * np.cos(th) + y * np.sin(th)) * f * np.pi + r.uniform(0, 6.28)) / 5
        a *= .52
    return z

def wave(height=17., center_y=6., nu=700, nv=520):
    s, y = np.meshgrid(np.linspace(0, 60, nu), np.linspace(-45, 45, nv), indexing='ij')
    env = np.exp(-((y - center_y) / 30) ** 2); h = height * env + 1.5
    rise, back = 1 / (1 + np.exp(-(s - 26) / 4.2)), 1 / (1 + np.exp((s - 44) / 3.5))
    z = h * rise * back + fbm(s, y, 7, .05, 1) * (.7 + .9 * rise)
    x = 5 + s - 14.3 * env * (rise * back) ** 3 + .6 * fbm(s + 50, y, 5, .09, 2) * rise      # the lip leans over the deck
    foam = np.clip((z / (h + .01) - .72) * 3.2 + fbm(s, y, 6, .22, 7) * .9, 0, 1) * back + np.clip(fbm(s * 1.6, y * .35, 6, .16, 9) * 1.6 - .55, 0, 1) * .7
    co = np.stack([x, y + .5 * fbm(s, y + 80, 5, .08, 4), z - 2.6], -1).reshape(-1, 3)
    i = np.arange(nu * nv).reshape(nu, nv); quads = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('wave'); me.from_pydata(co.tolist(), [], quads.tolist()); me.shade_smooth()
    me.attributes.new('foam', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(foam, 0, 1).ravel().astype('f'))
    m, t, p = b5.material('water'); a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'foam'
    mix = t.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value, mix.inputs[7].default_value = (.004, .03, .038, 1), (.62, .68, .7, 1)
    t.links.new(a.outputs['Fac'], mix.inputs[0]); t.links.new(mix.outputs[2], p.inputs['Base Color'])
    r = looks.node(t, 'MapRange', [(a.outputs['Fac'], 'Value')], To_Min=.07, To_Max=.75); t.links.new(r.outputs[0], p.inputs['Roughness'])
    looks.bump(t, p, looks.coords(t), 1.1, .55, .35); p.inputs['IOR'].default_value = 1.333; me.materials.append(m)
    o = bpy.data.objects.new('wave', me); bpy.context.scene.collection.objects.link(o)
    crest = np.where((foam.ravel() > .6) & (z.ravel() > h.ravel() * .62))[0]
    return o, co[crest]

def spray(points, n=16000, seed=3):
    r = np.random.default_rng(seed); pk = points[r.choice(len(points), n)] + r.normal(size=(n, 3)) * [1.8, 1.8, 1.2] + [-1.4, 0, .5]
    me = bpy.data.meshes.new('spray'); me.from_pydata(pk.tolist(), [], []); o = bpy.data.objects.new('spray', me); bpy.context.scene.collection.objects.link(o)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.035); d = bpy.context.object
    m, t, p = b5.material('drop'); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.8, .85, .88, 1), .2
    d.data.materials.append(m); d.parent = o; o.instance_type = 'VERTS'; o['air'] = True

def corrugated(x, y0, y1, h, mat, pitch=.28, depth=.045):
    """Trapezoid container wall as one strip: shape is real geometry, so edges catch light."""
    ys, xs, y = [], [], y0
    while y < y1:
        for dy, dx in ((0, 0), (.09, 0), (.13, depth), (.23, depth)):
            ys.append(y + dy); xs.append(x - dx)
        y += pitch
    n = len(ys); v = [(xs[i], ys[i], z) for z in (0, h) for i in range(n)]
    me = bpy.data.meshes.new('wall'); me.from_pydata(v, [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]); me.materials.append(mat)
    o = bpy.data.objects.new('wall', me); bpy.context.scene.collection.objects.link(o)

def box(p, size, mat, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True, location=False, rotation=False)
    b = o.modifiers.new('bevel', 'BEVEL'); b.width, b.segments = bevel, 2; o.data.materials.append(mat)

def build(job):
    deck, rust, paint = looks.wet('deck', (.05, .045, .04), .7), looks.wet('rust', (.16, .06, .025), .35), looks.wet('paint', (.07, .035, .025), .3, .9)
    box((0, 20, -.1), (4.4, 60, .2), deck)
    for k in range(4):
        corrugated(-2.25, -8 + k * 12.3, -8 + k * 12.3 + 12.1, 2.6, paint); corrugated(-2.32, -8 + k * 12.3, -8 + k * 12.3 + 12.1, 5.3, rust)
    for h in (.55, 1.1):
        box((2.1, 20, h), (.06, 60, .06), rust)
    for i in range(30):
        box((2.1, -6 + i * 1.9, .55), (.06, .06, 1.1), rust)
    for i in range(6):
        l = bpy.data.lights.new('lamp', 'SPOT'); l.energy, l.color, l.spot_size, l.shadow_soft_size = 800, (1, .56, .24), 2.4, .08
        o = bpy.data.objects.new('lamp', l); o.location, o.rotation_euler = (-1.9, 2 + i * 6.5, 3.3), (0, math.radians(28), 0); bpy.context.scene.collection.objects.link(o)
    spray(wave()[1])
    b5.world((.06, .09, .125), .22)
    b5.area_light('sky_rim', (52, 62, 44), (14, 14, 8), 60000, (.6, .75, 1), 18)
    fog.use(bpy.context.scene, .0055, 45)
    b5.camera((-.4, -3, 1.75), (3.2, 14, 3.4), 22, roll=.05)
