"""Storm sky: a real cloud picture, a cold light behind the wave and lightning. What the lens sees and what lights the ship are set apart."""
import math
import bpy, numpy as np
from mathutils import Vector
from pipeline import bpy53 as b5
from scenes import kit
from scenes.looks import math as mth, node

LOOK = dict(view=.24, light=.15, turn=200., tint=(.68, .88, 1.), contrast=1.45, rim=90000, face=36000, edge=5000,     # the storm without lightning
            flash=0., flash_edge=22000, flash_face=12000, flash_sky=.95, bolt=110., flash_at=(.105, 0., .17))        # flash 0 to 1 adds the rest; only a few frames of the film have it
PICTURE = 'sky/overcast_soil_puresky.hdr'

def world(L):
    b5.world((0, 0, 0), 1.); w = bpy.context.scene.world; t = w.node_tree; back = next(n for n in t.nodes if n.type == 'BACKGROUND'); new = t.nodes.new
    co = new('ShaderNodeTexCoord').outputs['Generated']; m = node(t, 'Mapping', [(co, 'Vector')]); m.inputs['Rotation'].default_value = (0, 0, math.radians(L['turn']))
    e = new('ShaderNodeTexEnvironment'); e.image = kit.image(PICTURE); t.links.new(m.outputs[0], e.inputs[0])
    bw = new('ShaderNodeRGBToBW'); t.links.new(e.outputs[0], bw.inputs[0]); v = mth(t, 'POWER', mth(t, 'DIVIDE', bw.outputs[0], L['mean']), L['contrast'])      # brightness 1 = the average cloud
    sep = new('ShaderNodeSeparateXYZ'); t.links.new(co, sep.inputs[0]); band = kit.noise(t, co, 1., 7., .62, (2.2, 2.2, 15.))       # wind-torn streaks along the horizon
    v = mth(t, 'MULTIPLY', v, kit.ramp(t, band, .32, .68, .62, 1.32)); col = kit.mix(t, 1., L['tint'], kit.ramp_grey(t, v, 0., 1.), 'MULTIPLY')
    d = new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; t.links.new(co, d.inputs[0]); d.inputs[1].default_value = tuple(Vector((L['flash_at'][0], 1., L['flash_at'][2])).normalized())      # clouds lit from inside around the bolt
    near = kit.ramp(t, d.outputs['Value'], 0., .36, 1., 0.); near = mth(t, 'MULTIPLY', mth(t, 'POWER', near, 2.6), kit.ramp(t, kit.noise(t, co, 1., 8., .6, (5., 5., 9.)), .30, .70, .25, 1.5)); core = mth(t, 'POWER', kit.ramp(t, d.outputs['Value'], 0., .36, 1., 0.), 9.); near = mth(t, 'MULTIPLY', mth(t, 'ADD', near, mth(t, 'MULTIPLY', core, .8)), L['flash'] * L['flash_sky'])
    col = kit.mix(t, 1., col, kit.mix(t, 1., (.78, .90, 1.), kit.ramp_grey(t, near, 0., 1.), 'MULTIPLY'), 'ADD')
    lp = new('ShaderNodeLightPath'); t.links.new(kit.mix(t, 0., col, col), back.inputs[0]); t.links.new(kit.ramp(t, mth(t, 'MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Transmission Ray']), 0., 1., L['light'], L['view']), back.inputs[1])

def average():
    a = bpy.data.images.load(str(kit.ASSETS / PICTURE), check_existing=True); w, h = a.size; p = np.empty(w * h * a.channels, 'f'); a.pixels.foreach_get(p); p = p.reshape(h, w, -1)[h // 2:, :, :3]
    c = np.cos(np.linspace(0, math.pi / 2, h - h // 2))[:, None]; return float(((p @ [.2126, .7152, .0722]) * c).sum() / (c.sum() * w))

def bolt(a, b, seed, r=.12, branches=5, power=9.):
    """One lightning flash: a broken line that halves itself, with thinner arms. Far away, so it only has to read as a line."""
    rng = np.random.default_rng(seed); p = Parts_('bolt', power)
    def line(a, b, rough, depth):
        q = [np.array(a, float), np.array(b, float)]
        for i in range(depth):
            n = [q[0]]
            for u, v in zip(q[:-1], q[1:]):
                n += [(u + v) / 2 + rng.normal(0, 1, 3) * np.linalg.norm(v - u) * rough, v]
            q = n
        return q
    main = line(a, b, .085, 7); p.tube([tuple(x) for x in main], [r * (1 - .55 * i / len(main)) for i in range(len(main))], 5)
    for k in range(branches):
        i = int(rng.uniform(.12, .75) * len(main)); s = main[i]; d = (np.array(b, float) - a) * rng.uniform(.12, .30) + rng.normal(0, 1, 3) * np.linalg.norm(np.array(b, float) - a) * .10
        arm = line(s, s + d, .10, 5); p.tube([tuple(x) for x in arm], [r * .45 * (1 - .8 * j / len(arm)) for j in range(len(arm))], 4)
    return p.done()

def Parts_(name, power):
    return kit.Parts(name, kit.glow(name, (.72, .84, 1), power), 0)

def build(job):
    L = {**LOOK, **job.get('sky', {})}; L['mean'] = average(); world(L)
    rim = b5.area_light('sky_rim', (70, 78, 46), (12, 22, 8), L['rim'], (.74, .87, 1), 30); rim['no_fog'] = True
    face = b5.area_light('storm_light', (-58, 4, 25), (13, 27, 6), L['face'] + L['flash'] * L['flash_face'], (.52, .80, 1), 22); face['no_fog'] = True            # the open sky behind the ship: shows the hollow of the wave
    edge = b5.area_light('flash_light', (26, 96, 40), (-2, 6, 4), L['edge'] + L['flash'] * L['flash_edge'], (.70, .86, 1), 16); edge['fog'] = .05                # the lightning itself: long wet highlights on the container wall and the deck
    if L['flash']:
        bolt((72, 420, 200), (52, 400, -4), 3, .15, 5, L['bolt'] * L['flash'])
    return L
