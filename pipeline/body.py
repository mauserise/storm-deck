"""Muscular bodies from free data: the MakeHuman base mesh plus its muscle shapes, all CC0.
A shape file is a list of "vertex dx dy dz"; adding it with a weight between 0 and 1.5 gives more or less of that muscle."""
import pathlib, urllib.request
import numpy as np

RAW = 'https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/'
STORE = pathlib.Path(__file__).resolve().parents[1] / 'assets' / 'makehuman'          # the files in use are part of this repository
SIDES = lambda name, w: {f'armslegs/{s}-{name}': w for s in 'lr'}
MUSCULAR = {'macrodetails/caucasian-male-young': 1., 'macrodetails/universal-male-young-maxmuscle-averageweight': 1.,
            'macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions': 1.,
            'torso/torso-vshape-incr': .8, 'torso/torso-muscle-pectoral-incr': .8, 'torso/torso-muscle-dorsi-incr': 1., 'stomach/stomach-tone-incr': 1.,
            **SIDES('upperarm-muscle-incr', .8), **SIDES('upperarm-shoulder-muscle-incr', 1.), **SIDES('lowerarm-muscle-incr', .7),
            **SIDES('upperleg-muscle-incr', .7), **SIDES('lowerleg-muscle-incr', .7)}

def fetch(path):
    f = STORE / path
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(RAW + path, f)
    return f

def load(shape=MUSCULAR):
    """Vertices (metres, z up, facing -y, feet at 0) and the faces of every group of the mesh, `body` and `joint-*` among them."""
    v, groups, cur = [], {}, None
    for line in open(fetch('3dobjs/base.obj')):
        if line.startswith('v '):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('g '):
            cur = line.split()[1]
        elif line.startswith('f '):
            groups.setdefault(cur, []).append([int(t.split('/')[0]) - 1 for t in line.split()[1:]])
    v = np.array(v)
    for name, w in (shape or {}).items():
        d = np.loadtxt(fetch(f'targets/{name}.target'), comments='#'); v[d[:, 0].astype(int)] += d[:, 1:4] * w
    v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1                      # file is Y-up in decimetres
    v[:, 2] -= v[sorted({i for f in groups['body'] for i in f}), 2].min()
    return v, groups
