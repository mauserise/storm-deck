"""The sea and the one big wave. Shape by formula in numpy, so it is the same on every machine: a swell that steepens, leans and throws its lip over the deck."""
import math
import bpy, numpy as np
from pipeline import bpy53 as b5
from scenes import kit
from scenes.looks import math as mth, node

BASE = -3.4                                                          # mean sea level under the deck
SWELL = [(-1.9, 0), (-1.1, .03), (-.7, .12), (-.42, .33), (-.24, .58), (-.12, .80), (-.05, .92), (0, .97), (.08, .98), (.35, .88), (.9, .55), (1.7, .2), (3.2, 0)]
BREAK = [(-1.9, 0), (-1.1, .0), (-.52, .08), (-.14, .30), (.0, .60), (-.12, .87), (-.42, .95), (-.74, .84), (-.55, 1.02), (.06, 1.08), (.75, .74), (1.7, .25), (3.2, 0)]
LOOK = dict(height=15.5, center=13., near=40., far=24., x=13.2, away=.30, lean=1.)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def spline(p, n, dense=None):
    """Smooth curve through the points; returns (n, 2) samples and the curve parameter."""
    p = np.array(p, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); m = len(p) - 3
    k = np.linspace(0, m, 4000) if dense is None else dense(np.linspace(0, 1, 4000)) * m; w = np.ones(4000)
    q = np.cumsum(np.interp(k, [0, 1.5, 2.5, 8.5, 10, m], [.5, .8, 2.2, 2.2, .7, .35])); k = np.interp(np.linspace(q[0], q[-1], n), q, k)      # more rows on the face and the lip
    i = np.minimum(k.astype(int), m - 1); t = (k - i)[:, None]; a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3), k

_tiles = {}
def tile(seed, lo, hi, n=1024, slope=-2.1):
    """A seamless square of wind waves with wavelengths from lo to hi (as a part of its side), average 0, deviation 1."""
    if (seed, lo, hi) not in _tiles:
        r = np.random.default_rng(seed); f = np.fft.fftfreq(n, 1 / n); kx, ky = np.meshgrid(f, f, indexing='ij'); k = np.hypot(kx, ky); k[0, 0] = 1
        amp = np.where((k > 1 / hi) & (k < 1 / lo), k ** slope, 0); z = np.fft.ifft2(amp * np.exp(2j * np.pi * r.random((n, n)))).real; z /= z.std(); _tiles[seed, lo, hi] = z.astype('f')
    return _tiles[seed, lo, hi]

def sample(z, u, v):
    n = len(z); u, v = (u % 1) * n, (v % 1) * n; i, j = u.astype(int) % n, v.astype(int) % n; a, b = u - np.floor(u), v - np.floor(v); i1, j1 = (i + 1) % n, (j + 1) % n
    return (z[i, j] * (1 - a) + z[i1, j] * a) * (1 - b) + (z[i, j1] * (1 - a) + z[i1, j1] * a) * b

def crested(z):
    """Water has sharp crests and round troughs."""
    return 1.2 - np.abs(z) * 1.5

def shape(t=1., draft=False, L=LOOK):
    """The wave at growth t (0 = far swell, 1 = thrown over the deck). Returns points (rows up the face, columns along the ship), foam, and where the water flows."""
    nu, ny = (380, 480) if draft else (1150, 1500)
    q = np.linspace(0, 1, 3000); ys = np.interp(q, [0, .10, .86, 1], [-26, 2, 52, 130]); y = np.interp(np.linspace(0, 1, ny), q, ys)
    a, k = spline(SWELL, nu); b, _ = spline(BREAK, nu); d = y - L['center']; h = (L['height'] - 5) * np.exp(-(d / np.where(d > 0, L['far'], L['near'])) ** 2) * (.45 + .55 * t) + 4.2
    big = lambda s, f, am: am * np.sin(y * f + s) + am * .6 * np.sin(y * f * 2.3 + s * 3 + .8 * np.sin(y * f * .7)); h = h * (1 + big(1., .21, .022)); lean = L['lean'] * t * smooth(50, 21, y) * (1 + big(4., .5, .03))
    px = (a[:, :1] * (1 - lean) + b[:, :1] * lean) * h; pz = (a[:, 1:] * (1 - lean) + b[:, 1:] * lean) * h; cx = L['x'] + L['away'] * np.logaddexp(0, (y - 8) / 3) * 3 + big(2., .16, .4); Y = np.repeat(y[None], nu, 0); X, Z = px + cx, pz + BASE
    step = np.hypot(np.diff(X, axis=0), np.diff(Z, axis=0)); s = np.vstack([np.zeros((1, ny)), np.cumsum(step, 0)]); s -= s[np.argmin(np.abs(k - 3.))]       # metres up the face
    K = k[:, None]; lip = np.exp(-((K - 7.) / 1.05) ** 2) * lean; face = smooth(1.5, 3, K) * smooth(8.6, 7., K); back = smooth(7.5, 9., K)
    # detail: wind waves everywhere, long ridges up the face, a torn edge at the lip
    w1 = sample(tile(1, .03, .5), s / 47, Y / 47); w2 = crested(sample(tile(2, .012, .25), s / 15.7 + .3, Y / 15.7)); w3 = crested(sample(tile(3, .008, .12), s / 6.1, Y / 6.1 + .4)); up = sample(tile(4, .01, .35), s / 62, Y / 13.) ; up2 = sample(tile(5, .01, .2), s / 21, Y / 5.3)
    calm = 1 - .85 * lip; n = calm * (.46 * w1 * (1 - .75 * face) + .13 * w2 * (1 - .75 * face) + .040 * w3 * (1 - .5 * face) + face * (.15 * up + .04 * up2))
    gx, gz = np.gradient(X, axis=0), np.gradient(Z, axis=0); ln = np.hypot(gx, gz) + 1e-6; X2, Z2 = X + gz / ln * -n, Z + gx / ln * n
    edge = np.interp(y, y, sample(tile(6, .004, .2), y / 23., y * 0 + .37)); edge2 = sample(tile(7, .003, .06), y / 23., y * 0 + .71)
    X2 -= lip * (.42 * edge + .22 * np.abs(edge2)); Z2 -= lip * (.30 * edge + .16 * edge2)
    Y2 = Y + .17 * w1 * (1 - face) + lip * .25 * sample(tile(8, .004, .1), y / 19., y * 0 + .1)
    hull = smooth(8.5, 2.6, X2) * smooth(5., .5, Z2 - BASE)
    foam = np.clip(.92 * np.exp(-((K - 7.35) / .62) ** 2) * (.35 + .65 * lean) + .30 * smooth(4.6, 7., K) * smooth(8., 7., K) * lean + (.20 + .16 * smooth(3., 7., K)) * face + .78 * hull + back * (.10 + .30 * smooth(.9, 1.9, w1)) + .34 * smooth(.9, 1.6, w1) * (1 - face), 0, 1)
    return np.stack([X2, Y2, Z2], -1), foam, np.stack([Y, s, K + 0 * Y], -1), lip

def water():
    """Dark teal water; foam is a net of thin streaks that follows the flow and closes up where there is much of it."""
    m, t, p = b5.material('water'); new = t.nodes.new
    def attr(n):
        a = new('ShaderNodeAttribute'); a.attribute_name = n; return a
    flow, fo, lip = attr('flow').outputs['Vector'], attr('foam').outputs['Fac'], attr('lip').outputs['Fac']
    wob = node(t, 'TexNoise', [(flow, 'Vector')], Scale=.55, Detail=5.); off = new('ShaderNodeVectorMath'); off.operation = 'MULTIPLY_ADD'; t.links.new(wob.outputs['Color'], off.inputs[0]); off.inputs[1].default_value = (1.5, 1.5, 0); t.links.new(flow, off.inputs[2]); co = off.outputs[0]
    def net(scale, stretch, width, detail):
        n = kit.noise(t, co, scale, detail, .55, stretch); d = mth(t, 'ABSOLUTE', mth(t, 'SUBTRACT', n, .5), 0); w = mth(t, 'ADD', mth(t, 'MULTIPLY', fo, width), .0015)
        return kit.ramp(t, mth(t, 'DIVIDE', d, w), .55, 1.15, 1., 0.)
    a = net(.62, (1., .22, 1.), .085, 7.); b = net(1.9, (1., .30, 1.), .080, 6.); part = kit.ramp(t, mth(t, 'ADD', kit.noise(t, flow, .16, 5., .6, (1., .6, 1.)), mth(t, 'MULTIPLY', fo, .55)), .50, .74)
    full = kit.ramp(t, mth(t, 'ADD', fo, mth(t, 'MULTIPLY', mth(t, 'SUBTRACT', kit.noise(t, co, 1.1, 10., .68, (1., .5, 1.)), .5), 1.25)), .70, .92)
    mask = mth(t, 'MAXIMUM', mth(t, 'MULTIPLY', mth(t, 'MAXIMUM', mth(t, 'MULTIPLY', a, .55), mth(t, 'MULTIPLY', b, .30)), part), full)
    deep = kit.mix(t, kit.ramp(t, lip, .15, 1., 0., 1.), (.009, .046, .055), (.024, .15, .15)); t.links.new(kit.mix(t, mask, deep, (.42, .50, .52)), p.inputs['Base Color'])
    t.links.new(kit.ramp(t, mask, 0., 1., .085, .7), p.inputs['Roughness']); p.inputs['IOR'].default_value = 1.333
    thin = mth(t, 'MULTIPLY', kit.ramp(t, lip, .05, 1., 0., 1.), kit.ramp(t, kit.noise(t, flow, .5, 6., .6, (1., .22, 1.)), .35, .70, .15, 1.3))      # light that comes through the thin lip
    p.inputs['Emission Color'].default_value = (.06, .42, .44, 1); t.links.new(mth(t, 'MULTIPLY', thin, .045), p.inputs['Emission Strength'])
    h = mth(t, 'ADD', mth(t, 'ADD', mth(t, 'MULTIPLY', kit.noise(t, co, 2.2, 9., .62, (1., .45, 1.)), .16), mth(t, 'MULTIPLY', kit.noise(t, flow, 11., 5., .6), .020)), mth(t, 'MULTIPLY', mask, .035))
    t.links.new(node(t, 'Bump', [(h, 'Height')], Strength=.8, Distance=1.).outputs[0], p.inputs['Normal']); return m

def grid(nu, nv):
    i = np.arange(nu * nv).reshape(nu, nv); return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)

def put(name, P, foam, flow, lip, mat):
    o = kit.mesh(name, P.reshape(-1, 3), grid(*P.shape[:2]), mat, smooth=True); at = o.data.attributes
    at.new('foam', 'FLOAT', 'POINT').data.foreach_set('value', foam.ravel().astype('f')); at.new('lip', 'FLOAT', 'POINT').data.foreach_set('value', lip.ravel().astype('f')); at.new('flow', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', flow.ravel().astype('f')); return o

def far_sea(mat, draft):
    """Open water to the horizon; it dips under the big wave so that the two never cut each other in sight."""
    n = 300 if draft else 900; u = np.linspace(0, 1, n); x = 2.6 + 620 * u ** 2.2; y = np.interp(u, [0, .08, 1], [-60, 0, 1]); y = np.where(u < .08, y, 900 * (np.maximum(u - .08, 0) / .92) ** 1.9); X, Y = np.meshgrid(x, y, indexing='ij')
    w = sample(tile(1, .03, .5), X / 83, Y / 83); w2 = sample(tile(9, .02, .5), X / 260 + .2, Y / 260); w3 = crested(sample(tile(2, .012, .25), X / 21, Y / 21)); r = np.hypot(X, Y); fade = np.exp(-r / 260)
    Z = BASE + 1.0 * w * (.4 + .6 * fade) + .55 * w2 + .16 * w3 * fade - 5. * smooth(80, 55, X) * smooth(140, 118, Y)
    foam = np.clip(.6 * smooth(.8, 2., w + .5 * w2) + .12, 0, 1); return put('far_sea', np.stack([X, Y, Z], -1), foam, np.stack([X, Y, 0 * X], -1), 0 * X, mat)

def build(job, frame=60):
    L = {**LOOK, **job.get('sea', {})}; mat = water(); P, foam, flow, lip = shape(L.get('t', 1.), job.get('draft'), L); put('wave', P, foam, flow, lip, mat); far_sea(mat, job.get('draft'))
    k = flow[..., 2]; hot = (np.abs(k - 7.2) < .7) & (lip > .25); foot = (P[..., 0] > 2.7) & (P[..., 0] < 5.5) & (k < 3) & (P[..., 1] > 2) & (P[..., 1] < 60); top = (np.abs(k - 7.8) < .8) & (P[..., 1] > 20) & (P[..., 1] < 75)
    return dict(lip=P[hot], foot=P[foot], top=P[top])
