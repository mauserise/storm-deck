"""The ship: a passage between a container wall and the rail, the middle deck behind it and the bridge at its end.
Metres, +Y along the ship, the sea at +X. The passage is y -14..14, the middle deck y 14..50, the iron door is at (-8.8, 50)."""
import math
import bpy, numpy as np
from mathutils import Euler, Matrix, Vector
from pipeline import bpy53 as b5
from scenes import kit
from scenes.kit import Parts
from scenes.looks import node, math as mth

RAIL, WALL, LEFT, Y0, Y1, Y2 = 2.2, -2.3, -19.8, -14., 14.1, 50.
WARM = (1, .50, .19)
LAMPS = (1.0, 6.8, 12.4)                                             # the three flood lamps of the passage

def deck_metal():
    """Painted steel under water: a scan below, standing puddles and a thin moving film above it."""
    m, t, p = b5.material('deck'); co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    col, nor, rgh = kit.scan(t, 'metal_plate_02', 2.6, co)
    low = kit.noise(t, co, .42, 4., .5); fine = kit.noise(t, co, 3.1, 8., .62)
    pud = kit.ramp(t, mth(t, 'ADD', low, mth(t, 'MULTIPLY', mth(t, 'SUBTRACT', fine, .5), .22)), .34, .47)
    worn = kit.ramp(t, kit.noise(t, co, .8, 9., .68), .52, .66)
    base = kit.mix(t, worn, kit.mix(t, 1., col, (.060, .070, .074), 'MULTIPLY'), kit.mix(t, 1., col, (.12, .085, .060), 'MULTIPLY'))
    t.links.new(kit.mix(t, kit.ramp(t, pud, 0., 1., 0., .55), base, (.006, .008, .009)), p.inputs['Base Color'])
    # thin foam left by the last wave, and rings where rain hits standing water
    w = node(t, 'TexNoise', [(co, 'Vector')], Scale=.8, Detail=5.); sh = t.nodes.new('ShaderNodeVectorMath'); sh.operation = 'MULTIPLY_ADD'; t.links.new(w.outputs['Color'], sh.inputs[0]); sh.inputs[1].default_value = (1.1, 1.1, 0); t.links.new(co, sh.inputs[2])
    line = mth(t, 'ABSOLUTE', mth(t, 'SUBTRACT', kit.noise(t, sh.outputs[0], 1.5, 8., .6, (.55, 1.2, 1.)), .5), 0); where = kit.ramp(t, kit.noise(t, co, .33, 5., .6), .50, .68)
    foam = mth(t, 'MULTIPLY', kit.ramp(t, line, .005, .040, 1., 0.), where)
    vo = node(t, 'TexVoronoi', [(co, 'Vector')], Scale=5.5); rnd = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(vo.outputs['Color'], rnd.inputs[0]); R = mth(t, 'ADD', mth(t, 'MULTIPLY', rnd.outputs[0], .34), .06)
    off = mth(t, 'DIVIDE', mth(t, 'SUBTRACT', vo.outputs['Distance'], R), .035); ring = mth(t, 'MULTIPLY', mth(t, 'COSINE', mth(t, 'MULTIPLY', off, 2.2), 0), mth(t, 'EXPONENT', mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', off, off), -.5), 0))
    b = p.inputs['Base Color'].links[0].from_socket; t.links.new(kit.mix(t, mth(t, 'MULTIPLY', foam, .5), b, (.36, .40, .41)), p.inputs['Base Color'])
    t.links.new(mth(t, 'MULTIPLY', rgh, .7), p.inputs['Roughness']); p.inputs['Metallic'].default_value = .15
    t.links.new(node(t, 'NormalMap', [(nor, 'Color')], Strength=1.).outputs[0], p.inputs['Normal'])
    t.links.new(kit.ramp(t, pud, 0., 1., .8, 1.), p.inputs['Coat Weight']); t.links.new(kit.ramp(t, pud, 0., 1., .19, .03), p.inputs['Coat Roughness']); p.inputs['Coat IOR'].default_value = 1.33
    rip = kit.noise(t, co, 1., 3., .5, (17., 6., 10.)); roll = kit.noise(t, co, 1., 2., .5, (3.2, 1.9, 1.)); h = mth(t, 'ADD', mth(t, 'ADD', mth(t, 'MULTIPLY', rip, kit.ramp(t, pud, 0., 1., .5, .22)), mth(t, 'MULTIPLY', roll, 1.3)), mth(t, 'MULTIPLY', fine, kit.ramp(t, pud, 0., 1., .9, 0.)))
    h = mth(t, 'ADD', h, mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', ring, .22), pud)); h = mth(t, 'ADD', h, mth(t, 'MULTIPLY', foam, .25))
    t.links.new(node(t, 'Bump', [(h, 'Height')], Strength=.5, Distance=.016).outputs[0], p.inputs['Coat Normal'])
    return m

def materials():
    k = {}
    for n, c in (('red', (.34, .060, .030)), ('brown', (.20, .075, .035)), ('blue', (.030, .085, .17)), ('green', (.035, .12, .085)), ('grey', (.30, .30, .28)), ('ochre', (.42, .17, .035))):
        k[n] = c
    M = dict(deck=deck_metal(), steel=kit.metal('steel', (.75, .72, .70), 'rusty_metal_04', 1.5, .55), rail=kit.metal('rail', (.80, .84, .80), 'rusty_metal_03', .9, .72, wet=.9, run=False),
             white=kit.metal('bridge', (1, 1, 1), 'rusty_metal_02', 2.6, .55, rust=(.36, .40, .42), rusty=-.20, streak=1.7), red=kit.metal('redpipe', (1, 1, 1), 'rusty_metal_02', 1.1, .75, rust=(.46, .030, .018), run=False),
             dark=kit.metal('darksteel', (.45, .46, .48), 'green_metal_rust', 1.2, .5, run=False), wire=kit.metal('wire', (.8, .8, .8), 'green_metal_rust', .5, .6, metallic=.6, run=False),
             lamp=kit.glow('lampglass', (1, .60, .26), 42), window=kit.glow('window', (1, .64, .31), 2.3, True), dim=kit.glow('dimwindow', (.75, .85, 1), .22), redglow=kit.glow('redglow', (1, .035, .015), 34))
    m, t, p = b5.material('hole'); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.002, .002, .002, 1), .6; M['hole'] = m
    m, t, p = b5.material('rope'); co = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']; n = kit.noise(t, co, 60., 4.)
    t.links.new(kit.mix(t, n, (.05, .035, .02), (.24, .17, .10)), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .55; M['rope'] = m
    for c, rgb in k.items():
        for mark in ('long_a', 'long_b', 'long_c', 'short_a', 'short_b', None):
            M[c, mark] = lambda c=c, rgb=rgb, mark=mark: kit.metal(f'box_{c}_{mark}', (1, 1, 1), 'rusty_metal_02', 2.9, .62, rust=rgb, rusty=-.05, mark=mark and f'marks/{mark}.png')
    return M

class Boxes:
    """Shipping containers, 2.44 x 2.59 m, with real corrugation, posts, castings and doors."""
    def __init__(s, M):
        s.M, s.cache, s.frames = M, {}, {}; s.cast = Parts('castings', M['steel'], .008); s.hole = Parts('holes', M['hole'], 0); s.rods = Parts('doorbars', M['steel'], .003)
    def mat(s, c, mark):
        k = c, mark
        if k not in s.cache:
            s.cache[k] = s.M[k]()
        return s.cache[k]
    def frame(s, c):
        if c not in s.frames:
            s.frames[c] = Parts('frames_' + c, s.mat(c, None), .012)
        return s.frames[c]
    def panel(s, o, along, out, length, z0, z1, mat, uv=None, depth=.036):
        """One corrugated sheet. o: lower corner, along and out: directions."""
        a = []; x = 0.
        while x < length:
            a += [(x, 0), (x + .072, 0), (x + .140, -depth), (x + .210, -depth)]; x += .278
        a = [(min(x, length), d) for x, d in a] + [(length, 0)]; n = len(a); al, ou = Vector(along), Vector(out)
        v = [Vector(o) + al * x + ou * d + Vector((0, 0, z)) for z in (z0, z1) for x, d in a]
        flip = al.cross(Vector((0, 0, 1))).dot(ou) < 0
        q = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1) if a[i + 1][0] > a[i][0] or a[i + 1][1] != a[i][1]]
        w = None if uv is None else [(uv(x), z / 2.591) for z in (z0, z1) for x, d in a]
        ob = kit.mesh('sheet', v, [f[::-1] for f in q] if flip else q, mat, uv=w); b = ob.modifiers.new('bevel', 'BEVEL'); b.width, b.segments, b.limit_method = .012, 2, 'ANGLE'
    def add(s, x, y, z, L, c, mark=None, side=True, north=None, south=None):
        """x: the face towards the passage, y: near end, z: floor."""
        W, H = 2.438, 2.591; f = s.frame(c); m = s.mat(c, mark)
        f.box((x - W / 2, y + L / 2, z + H / 2), (W - .12, L - .12, H - .06))
        for yy in (y + .07, y + L - .07):
            for xx in (x - .06, x - W + .06):
                f.box((xx, yy, z + H / 2), (.12, .14, H - .2))
                for zz in (z + .059, z + H - .059):
                    s.cast.box((xx - math.copysign(.02, xx - x + W / 2), yy, zz), (.166, .182, .122))
                    s.hole.box((x + .003 if xx > x - W / 2 else x - W - .003, yy, zz), (.004, .085, .052))
                    s.hole.box((xx, y - .0215 if yy < y + L / 2 else y + L + .0215, zz), (.060, .004, .052))
        if side:
            f.box((x - .035, y + L / 2, z + H - .055), (.07, L - .3, .075)); f.box((x - .03, y + L / 2, z + .085), (.06, L - .3, .15))
            s.panel((x - .012, y + .14, z), (0, 1, 0), (1, 0, 0), L - .28, .155, H - .09, m, lambda d: (d + .14) / L)
        for end, yy, o in ((south, y, -1), (north, y + L, 1)):
            if end == 'sheet':
                s.panel((x - .12, yy - o * .012, z), (-1, 0, 0), (0, o, 0), W - .24, .15, H - .12, s.mat(c, None))
            if end == 'doors':
                for k in (0, 1):
                    f.box((x - .66 - k * 1.12, yy - o * .005, z + H / 2), (1.09, .05, H - .28)); cx = x - .66 - k * 1.12
                    for dz in (.55, 1.0, 1.55, 2.0):
                        f.box((cx, yy + o * .022, z + dz), (.98, .02, .05))
                    for dx in (-.3, .22):
                        s.rods.rod((cx + dx, yy + o * .055, z + .12), (cx + dx, yy + o * .055, z + H - .12), .017, 8); s.rods.box((cx + dx, yy + o * .06, z + 1.12), (.03, .03, .1)); s.rods.box((cx + dx + .16, yy + o * .075, z + 1.1), (.34, .014, .035))
                        for dz in (.16, .9, 1.7, H - .16):
                            s.rods.box((cx + dx, yy + o * .045, z + dz), (.09, .05, .06))
    def done(s):
        for p in [s.cast, s.hole, s.rods, *s.frames.values()]:
            p.done()

def stacks(M):
    b = Boxes(M); r = np.random.default_rng(5); near = lambda: float(r.normal(0, .012))
    rows = (((-22.6, 12.19, 'brown', 'long_b'), (-10.35, 12.19, 'red', 'long_c'), (1.90, 12.19, 'brown', 'long_c')),
            ((-22.6, 12.19, 'grey', 'long_a'), (-10.35, 6.06, 'blue', 'short_a'), (-4.22, 6.06, 'brown', 'short_b'), (1.90, 6.06, 'red', 'short_a'), (8.03, 6.06, 'blue', 'short_b')),
            ((-22.6, 12.19, 'red', 'long_a'), (-10.35, 12.19, 'green', 'long_b'), (1.90, 12.19, 'red', 'long_a')))
    for tier, row in enumerate(rows):
        for y, L, c, mark in row:
            b.add(WALL + near(), y, tier * 2.605, L, c, mark, north='doors' if y + L > 13 else None, south='sheet' if y < -20 else None)
    cs = ['red', 'brown', 'blue', 'green', 'grey', 'ochre', 'brown', 'red']
    for j in range(1, 7):                                             # the other rows: only their ends look at the middle deck
        for tier in range(3 if j not in (3,) else 2):
            b.add(WALL - j * 2.52 + near(), 1.9, tier * 2.605, 12.19, cs[(j * 3 + tier * 5) % 8], None, side=False, north='doors' if (j + tier) % 3 else 'sheet')
    for i in range(3):                                                # the far left side of the middle deck
        for tier in range(3 if i != 1 else 2):
            b.add(LEFT + near(), Y1 + .3 + i * 12.3, tier * 2.605, 12.19, cs[(i * 2 + tier * 3 + 1) % 8], ('long_a', 'long_b')[(i + tier) % 2], north='sheet', south='sheet')
    b.done()

def plates(M):
    """The steel floor with weld seams, the ship's side, drains and lashing eyes."""
    kit.mesh('floor', [(WALL - .1, Y0, 0), (2.42, Y0, 0), (2.42, Y2 + .2, 0), (WALL - .1, Y2 + .2, 0), (LEFT, Y1 - .1, 0), (WALL - .1, Y1 - .1, 0), (LEFT, Y2 + .2, 0)], [(0, 1, 2, 3), (4, 5, 3, 6)], M['deck'])
    p = Parts('seams', M['deck'], 0); s = Parts('side', M['dark'], .01); e = Parts('eyes', M['steel'], .005)
    for i in range(27):
        y = Y0 + .6 + i * 2.43; p.rod((WALL if y < Y1 else LEFT, y, -.004), (2.4, y, -.004), .0105, 6)
    for x in (-.55, 1.35):
        p.rod((x, Y0, -.005), (x, Y2, -.005), .0105, 6)
    for x in (-5.4, -8.8, -12.2, -15.6):
        p.rod((x, Y1, -.005), (x, Y2, -.005), .0105, 6)
    s.box((2.47, (Y0 + Y2) / 2 + 5, -4.1), (.1, Y2 - Y0 + 12, 8.2)); s.box((2.45, (Y0 + Y2) / 2, .07), (.02, Y2 - Y0, .16)); s.box((2.50, (Y0 + Y2) / 2, .155), (.13, Y2 - Y0, .018))
    for i in range(20):
        y = -10 + i * 3.05; e.box((2.0, y, .012), (.16, .12, .02)); e.ring((2.0, y, .055), .045, .011, 'y', 14, 6)
        e.box((-1.72, y + .9, .012), (.16, .12, .02)); e.ring((-1.72, y + .9, .055), .045, .011, 'x', 14, 6)
    for y in (2.9, 9.4, 19., 27., 36.):                               # drains
        e.box((1.72, y, .006), (.34, .44, .014)); h = Parts('drain', M['hole'], 0)
        for k in range(7):
            h.box((1.72, y - .18 + k * .06, .0135), (.28, .026, .003))
        h.done()
    for q in (p, s, e):
        q.done()

def rails(M):
    r = Parts('rail', M['rail'], .006); w = Parts('railsteel', M['steel'], .005); y = Y0
    while y <= Y2 + .1:
        lean = .012 * math.sin(y * 3.7); r.beam((RAIL, y, 0), (RAIL + lean, y, 1.10), .062, .018); r.box((RAIL, y, .012), (.15, .11, .022)); r.beam((RAIL + .02, y, .62), (RAIL + .23, y, .02), .04, .012)
        for dy in (-.035, .035):
            w.rod((RAIL - .055, y + dy, .02), (RAIL - .055, y + dy, .042), .011, 6)
        y += 1.52
    n = 60
    for z, rad in ((1.12, .030), (.76, .019), (.42, .019)):           # slightly bent: old ship
        r.tube([(RAIL + .010 * math.sin(t * .9 + z * 9), t, z + .006 * math.sin(t * 1.7 + z * 5)) for t in np.linspace(Y0, Y2, n * 2)], rad, 12)
    r.done(); w.done()

def flood(M, at, aim, P, power=700):
    """A flood lamp one can look at: housing, visor, glass, bolts. The light itself is a cone in front of the glass."""
    at, aim = Vector(at), Vector(aim); q = (aim - at).to_track_quat('-Z', 'Y').to_matrix(); o = lambda x, y, z: at + q @ Vector((x, y, z))
    P['dark'].box(o(0, 0, .06), (.36, .26, .13), q); P['dark'].box(o(0, .145, -.03), (.38, .012, .20), q)
    for x in (-.185, .185):
        P['dark'].box(o(x, 0, -.02), (.012, .28, .10), q)
    for k in range(6):
        P['dark'].box(o(-.15 + k * .06, 0, .15), (.012, .22, .06), q)
    P['lamp'].box(o(0, 0, -.012), (.30, .20, .012), q); kit.spot(o(0, 0, -.05), aim, power, WARM, 2.5, .10, .6)

def fittings(M):
    """Everything that breaks a clean surface. Sizes are real."""
    P = {k: Parts('fit_' + k, M[k], b) for k, b in (('steel', .005), ('dark', .004), ('red', .006), ('wire', 0), ('white', .01), ('lamp', .002), ('rail', .004), ('rope', 0), ('hole', 0), ('redglow', 0))}
    st, dk, wi = P['steel'], P['dark'], P['wire']
    for y in LAMPS + (-5.2, 20.5, 29.5, 39.):                         # posts with a brace, an arm and a flood lamp
        if y < Y1:
            for dx, w, d in ((0, .012, .15), (-.07, .16, .012), (.07, .16, .012)):
                st.box((WALL + .19 + dx, y, 2.75), (d if dx == 0 else .012, w if dx == 0 else .16, 5.5))
            st.box((WALL + .19, y, .015), (.34, .30, .03)); st.beam((WALL + .2, y, 4.55), (-1.22, y, 3.52), .07); st.beam((WALL + .2, y, 3.46), (-1.02, y, 3.46), .08, .08)
            st.beam((WALL + .2, y + .02, 2.6), (-1.5, y + .02, 3.42), .05); flood(M, (-1.16, y, 3.30), (.35, y - 1.7, 0), P)
            wi.rope((-1.16, y - .04, 3.40), (WALL + .22, y - .1, 2.98), .12, .011); dk.box((WALL + .31, y, 2.1), (.12, .22, .30)); wi.tube([(WALL + .31, y, 2.25), (WALL + .30, y, 2.85)], .012, 6)
        else:                                                        # middle deck: on the far left stack
            st.beam((LEFT - .1, y, 6.4), (LEFT + .95, y, 6.4), .08); st.beam((LEFT, y, 5.6), (LEFT + .8, y, 6.35), .05); flood(M, (LEFT + .95, y, 6.25), (LEFT + 6, y, 0), P, 1500)
    for z, r, m in ((2.86, .042, 'steel'), (2.97, .026, 'dark'), (3.04, .018, 'wire'), (.30, .075, 'red'), (.50, .03, 'steel')):     # pipes along the wall
        P[m].rod((WALL + .15, Y0, z), (WALL + .15, Y1 - .25, z), r, 14)
        for i in range(19):
            y = Y0 + .8 + i * 1.5; P['steel'].box((WALL + .11, y, z), (.10, .05, r * 2 + .035))
    for y in (-8., -2.4, 3.9, 9.9):                                   # flanges, a hydrant branch with its wheel
        for d in (-.016, .016):
            P['red'].rod((WALL + .15, y + d - .012, .30), (WALL + .15, y + d + .012, .30), .135, 20)
        for k in range(8):
            a = k * math.pi / 4; st.rod((WALL + .15 + .108 * math.cos(a), y - .05, .30 + .108 * math.sin(a)), (WALL + .15 + .108 * math.cos(a), y + .05, .30 + .108 * math.sin(a)), .009, 6)
        v = y + 1.3; P['red'].rod((WALL + .15, v, .3), (WALL + .15, v, .95), .05, 12); P['red'].rod((WALL + .15, v, .92), (WALL + .15, v, 1.0), .09, 14); P['red'].rod((WALL + .15, v, .86), (WALL + .38, v, .86), .045, 12)
        P['red'].rod((WALL + .36, v, .86), (WALL + .42, v, .86), .065, 12); st.rod((WALL + .15, v, 1.), (WALL + .15, v, 1.16), .014, 8); P['red'].ring((WALL + .15, v, 1.16), .11, .013, 'z', 20, 8)
        for a in (0, 2.09, 4.19):
            P['red'].rod((WALL + .15, v, 1.16), (WALL + .15 + .11 * math.cos(a), v + .11 * math.sin(a), 1.16), .008, 6)
    for y, side in ((1.84, 0), (7.98, 1), (14.0, 0), (-4.3, 1)):      # lashing wires with turnbuckles from the stack down to the deck
        for up, dy in ((5.1, 1.5), (2.55, -1.1)):
            a, b = Vector((WALL + .03, y, up)), Vector((-1.72, y + dy, .07)); wi.rod(a, b, .0125, 8); d = (b - a).normalized()
            dk.rod(b - d * .72, b - d * .30, .030, 8); st.rod(b - d * .30, b, .014, 8); st.rod(b - d * .95, b - d * .72, .016, 8)
    wi.rope((WALL + .1, -2., 6.5), (-1.3, 12.4, 5.6), .5, .014); wi.rope((-1.16, 1., 3.5), (-1.16, 6.8, 3.5), .32, .010); wi.rope((-1.16, 6.8, 3.5), (-1.16, 12.4, 3.5), .40, .010)     # festoon between the lamps
    wi.rope((WALL + .1, 13.8, 7.6), (-2.2, 50., 14.), 1.6, .016); wi.rope((WALL + .1, 13.8, 7.3), (1.6, 50., 11.2), 2.2, .013)
    for z in np.arange(.35, 7.7, .30):                                # a ladder on the stack
        st.rod((WALL + .17, 4.55, z), (WALL + .17, 4.95, z), .011, 8)
    for y in (4.55, 4.95):
        st.rod((WALL + .17, y, .1), (WALL + .17, y, 8.3), .019, 8)
    for y in (17.2, 44.):                                             # bitts with a mooring line, ventilators
        for d in (0, .62):
            dk.rod((1.25, y + d, 0), (1.25, y + d, .62), .13, 20); dk.rod((1.25, y + d, .60), (1.25, y + d, .66), .165, 20)
        dk.box((1.25, y + .31, .03), (.5, 1.2, .06))
        P['rope'].tube([(1.25 + (.155 + .004 * (k % 3)) * math.cos(k * .5) * (1 if (k // 13) % 2 == 0 else 1), y + (.62 if (k // 13) % 2 else 0) + .155 * math.sin(k * .5), .12 + k * .0042) for k in range(90)], .022, 7)
    for x, y in ((1.35, 10.9), (-3.4, 16.4), (-16.5, 16.2)):
        P['white'].rod((x, y, 0), (x, y, .72), .15, 20); P['white'].tube([(x, y, .66), (x, y, .74), (x, y, .86), (x, y, .92)], [.30, .31, .22, .05], 20)
    for cx, cy, n, R in ((1.28, 5.2, 7, .36), (-1.45, 9.0, 6, .30)):    # coiled ropes
        r = np.random.default_rng(int(cy * 10)); k = np.linspace(0, n * 2 * math.pi, n * 26); wob = r.normal(0, .006, len(k))
        P['rope'].tube([(cx + (R - .05 * ((a / 6.283) % 3) + w) * math.cos(a), cy + (R - .05 * ((a / 6.283) % 3) + w) * math.sin(a), .025 + .034 * (a / 6.283 // 1.5) + .003 * math.sin(a * 5)) for a, w in zip(k, wob)] + [(cx + R + .3, cy + .5, .022), (cx + R + .25, cy + 1.1, .022)], .019, 7)
    for p in P.values():
        p.done()
    for y, turn in ((4.06, .1), (11.66, -.2), (23.9, .15), (35.8, 0)):
        kit.model('lifebuoy', (RAIL - .10, y + .76, .66), (0, turn, math.pi / 2), 1.)
    for y in (7.10, 14.7, 22.3, 31.4, 40.5):                          # bulkhead lamps at the foot of the rail, as in the reference
        kit.model('industrial_wall_lamp', (RAIL - .02, y, .60), (0, 0, -math.pi / 2), 1.); kit.bulb((RAIL - .17, y, .60), 42, WARM, .07)
        kit.Parts('bulbglass', M['lamp'], 0); g = Parts('glass', M['lamp'], .01); g.box((RAIL - .105, y, .60), (.05, .11, .17)); g.done()
    for at, turn, s in (((-1.72, 13.2, 0), 0, 1.), ((-1.70, 12.52, 0), 1.3, 1.)):
        kit.model('barrel_03', at, (0, 0, turn), s)
    kit.model('utility_box_01', (WALL + .30, 5.75, 0), (0, 0, math.pi / 2), 1.05); kit.model('fire_hydrant', (1.62 - .30, 15.9, 0), (0, 0, 0), 1., None)
    kit.model('garden_hose_wall_mounted_01', (WALL + .12, 8.9, 1.45), (0, 0, math.pi / 2), 1.3, None, .28)
    kit.model('old_tyre', (RAIL + .27, 9.2, .35), (0, 0, math.pi / 2), 1.25); kit.model('old_tyre', (RAIL + .27, 19.3, .30), (.1, 0, math.pi / 2), 1.25)

def bridge(M):
    """Superstructure, wheelhouse with a lit row of windows over the rail, mast, red lamp and the iron door."""
    w, st, dk, win, dim, red = Parts('bridge', M['white'], .03), Parts('bridge_steel', M['steel'], .01), Parts('bridge_dark', M['dark'], .01), Parts('windows', M['window'], 0), Parts('windows_dim', M['dim'], 0), Parts('red', M['redglow'], .01)
    hole, rail = Parts('bridge_holes', M['hole'], 0), Parts('bridge_rail', M['white'], 0); r = np.random.default_rng(11); cx = (LEFT + RAIL) / 2; X0, X1 = LEFT, RAIL
    door = (-9.45, -8.15, 2.25)
    for a, b, lo, hi in ((X0, door[0], 0, 2.8), (door[1], X1, 0, 2.8), (door[0], door[1], door[2], 2.8)):     # the lowest storey leaves the door open
        w.box(((a + b) / 2, Y2 + 5, (lo + hi) / 2), (b - a, 10, hi - lo))
    w.box((cx, Y2 + 5.2, 7.0), (X1 - X0 - .1, 9.6, 8.4)); dk.box((cx, Y2 + 9, 1.4), (4, .1, 2.8))
    for z in (2.8, 5.6, 8.4, 11.2):                                   # galleries with their rails
        w.box((cx, Y2 - .1, z), (X1 - X0 + .1, 1.3, .12)); dk.box((cx, Y2 - .76, z - .02), (X1 - X0 + .1, .04, .22))
        for h in (.38, .72, 1.06):
            rail.rod((X0, Y2 - .7, z + h), (X1, Y2 - .7, z + h), .022, 6)
        for i in range(16):
            rail.rod((X1 - i * 1.466, Y2 - .7, z), (X1 - i * 1.466, Y2 - .7, z + 1.06), .022, 6)
    for z in (.9, 3.9, 6.7, 9.4):                                     # cabin windows, a few lit
        for i in range(9):
            x = X1 - 1.5 - i * 2.35
            if z < 1 and door[0] - 1 < x < door[1] + 1:
                continue
            lit = r.random() < .20; (win if lit else hole).box((x, Y2 + .395 if z > 2.8 else Y2 - .005, z + .55), (.46, .02, .62)); w.box((x, Y2 + .40 if z > 2.8 else Y2, z + .92), (.66, .10, .05)); w.box((x, Y2 + .40 if z > 2.8 else Y2, z + .18), (.66, .10, .05))
    zb = 11.9; wx0, wx1 = X0 - 2.6, X1 + 2.6; y0 = Y2 - 1.9             # wheelhouse and wings
    w.box(((wx0 + wx1) / 2, y0 + 4, zb + .35), (wx1 - wx0, 8, .9)); w.box(((wx0 + wx1) / 2, y0 + 4, zb + 2.62), (wx1 - wx0 + .5, 8.6, .42)); dk.box(((wx0 + wx1) / 2, y0 + 4.2, zb + 1.6), (wx1 - wx0 - .3, 7.4, 1.7))
    n = 23
    for i in range(n):
        x = wx1 - .62 - i * (wx1 - wx0 - 1.24) / (n - 1); lit = i in (1, 2, 3, 5, 6, 10, 11, 12, 17); (win if lit else dim).box((x, y0 + .10, zb + 1.55), (.92, .02, 1.02)); w.box((x + .585, y0 + .06, zb + 1.6), (.17, .16, 1.6))
    w.box((wx1 - .05, y0 + 4, zb + 1.2), (.1, 8, .9)); w.box(((wx0 + wx1) / 2, y0 + .05, zb + .98), (wx1 - wx0, .16, .12)); w.box(((wx0 + wx1) / 2, y0 + .05, zb + 2.13), (wx1 - wx0, .16, .12))
    for x in (wx1 - .3, X1 - .3):                                     # brackets under the wing
        w.beam((x, Y2 + .5, zb - 1.9), (x if x < X1 else x, y0 + .8, zb), .16)
    w.beam((X1 - .1, Y2 + 2, 9.2), (wx1 - .2, Y2 + 2, zb), .22); w.beam((X1 - .1, Y2 + 5, 9.2), (wx1 - .2, Y2 + 5, zb), .22)
    zt = zb + 2.84
    for x0 in np.arange(wx0, wx1 + .1, 1.83):
        rail.rod((x0, y0 - .1, zt), (x0, y0 - .1, zt + 1.05), .022, 6)
    for h in (.4, .72, 1.05):
        rail.rod((wx0, y0 - .1, zt + h), (wx1, y0 - .1, zt + h), .022, 6)
    mx, my = -1.9, Y2 + 2.2                                           # mast
    st.tube([(mx, my, zt), (mx, my, zt + 5.2), (mx, my, zt + 9.4)], [.20, .15, .06], 14); st.beam((mx - 1.7, my, zt + 4.3), (mx + 1.7, my, zt + 4.3), .09); st.beam((mx - 1.1, my, zt + 6.4), (mx + 1.1, my, zt + 6.4), .07)
    st.beam((mx - 1.5, my + 1.6, zt), (mx, my, zt + 4.1), .07); st.beam((mx + 1.5, my + 1.6, zt), (mx, my, zt + 4.1), .07); w.box((mx, my - .3, zt + 3.2), (.5, .5, .35)); w.box((mx, my - .3, zt + 3.5), (2.5, .16, .14)); w.box((mx + .1, my - .25, zt + 5.3), (1.5, .12, .10))
    for x, z, h in ((-1.6, 4.3, 1.6), (1.6, 4.3, 2.2), (-1.0, 6.4, 1.1), (1.0, 6.4, .8), (.4, 9.2, .6)):
        st.rod((mx + x, my, zt + z), (mx + x, my, zt + z + h), .016, 6)
    for x, y, z in ((wx1 - .4, y0 + .4, zt), (-6.5, y0 + 1, zt), (X0, Y2 + 5, zt), (mx, my + 6, zt)):
        dk.rod((mx, my, zt + 6.2), (x, y, z), .012, 6)
    for x, h in ((2.9, 3.4), (1.2, 2.5), (-4.6, 3.0), (-12., 4.)):
        rail.rod((x, y0 + 1.2, zt), (x, y0 + 1.2, zt + h), .018, 6)
    w.tube([(1.0, y0 + 2.4, zt), (1.0, y0 + 2.4, zt + .5), (1.0, y0 + 2.4, zt + 1.0), (1.0, y0 + 2.4, zt + 1.3), (1.0, y0 + 2.4, zt + 1.42)], [.3, .62, .62, .4, .05], 18)
    for x, y, z in ((mx, my - .25, zt + 5.9), (mx - 1.7, my, zt + 4.45), (mx + 1.7, my, zt + 4.45)):
        red.rod((x, y, z), (x, y, z + .16), .07, 10)
    red.box((-.9, Y2 - .06, 2.35), (.34, .12, .16)); dk.box((-.9, Y2 - .03, 2.47), (.46, .2, .05)); kit.bulb((-.9, Y2 - .35, 2.3), 120, (1, .04, .02), .1)
    for x in (1.35, -4.4, -6.6, -11.):                                # working lights under the gallery
        kit.Parts('x', M['lamp'], 0); red_ = Parts('deckhead', M['lamp'], .01); red_.box((x, Y2 - .45, 2.66), (.24, .14, .06)); red_.done(); kit.spot((x, Y2 - .45, 2.6), (x, Y2 - 1.6, 0), 260, WARM, 2.5, .08)
    for z in np.arange(3.1, 11.1, .3):                                # ladder with its cage, air units, pipes
        st.rod((.55, Y2 + .18, z), (1.0, Y2 + .18, z), .014, 6)
    for x in (.55, 1.0):
        st.rod((x, Y2 + .18, 2.9), (x, Y2 + .18, 11.6), .024, 6)
    for x, rad in ((1.75, .07), (1.93, .04), (-3.1, .09), (-13.6, .08)):
        st.rod((x, Y2 + .25, 0), (x, Y2 + .25, 11.2), rad, 10)
    kit.model('exterior_aircon_unit', (-2.3, Y2 + .15, 4.1), (0, 0, 0), 1.); kit.model('exterior_aircon_unit', (-5.3, Y2 + .15, 6.9), (0, 0, 0), 1.)
    fx, f = (door[0] + door[1]) / 2, Parts('doorframe', M['steel'], .012)                 # the iron door: hinge at its left side, still shut
    for x in (door[0], door[1]):
        f.box((x, Y2 - .04, 1.12), (.12, .22, 2.3))
    f.box((fx, Y2 - .04, 2.27), (1.42, .22, .12)); f.box((fx, Y2 - .04, .09), (1.42, .22, .18)); f.done()
    leaf = Parts('iron_door', M['red'], .012); leaf.box((0.6, 0, 1.18), (1.16, .07, 1.98)); leaf.box((.6, -.045, 1.18), (.86, .03, 1.66))
    for z in (.5, 1.18, 1.86):
        leaf.box((.6, -.07, z), (1.02, .03, .07)); leaf.box((0.02, -.05, z), (.14, .05, .1))
    leaf.ring((.6, -.19, 1.18), .21, .018, 'y', 28, 8); leaf.rod((.6, 0, 1.18), (.6, -.2, 1.18), .03, 10)
    for a in range(4):
        leaf.rod((.6, -.19, 1.18), (.6 + .21 * math.cos(a * math.pi / 2), -.19, 1.18 + .21 * math.sin(a * math.pi / 2)), .012, 8)
    o = leaf.done(); o.location = (door[0] + .05, Y2 - .08, 0)
    for p in (w, st, dk, win, dim, red, hole, rail):
        p.done()

def build():
    M = materials(); plates(M); rails(M); stacks(M); fittings(M); bridge(M); return M
