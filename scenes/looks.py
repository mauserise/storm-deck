"""Starting materials for the three characters and the wet deck. Proven to read apart from each other; not final quality."""
import bpy
from pipeline import bpy53 as b5

def node(t, kind, links=(), **values):
    n = t.nodes.new('ShaderNode' + kind)
    for k, v in values.items():
        n.inputs[k.replace('_', ' ')].default_value = v
    for out, name in links:
        t.links.new(out, n.inputs[name])
    return n

def math(t, op, a, b):
    n = t.nodes.new('ShaderNodeMath'); n.operation = op
    for i, x in enumerate((a, b)):
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            t.links.new(x, n.inputs[i])
    return n.outputs[0]

def coords(t):
    return t.nodes.new('ShaderNodeTexCoord').outputs['Object']

def cracks(t, p, co, scale, width, color, power, cover):
    """Glowing cracks with a wobbly path, on only part of the body. Even, unbroken lines look like neon, not like clay."""
    wob = node(t, 'TexNoise', [(co, 'Vector')], Scale=scale * 1.7, Detail=6.)
    mv = t.nodes.new('ShaderNodeVectorMath'); mv.operation = 'MULTIPLY_ADD'
    t.links.new(wob.outputs['Color'], mv.inputs[0]); mv.inputs[1].default_value = (.11,) * 3; t.links.new(co, mv.inputs[2])
    vo = node(t, 'TexVoronoi', [(mv.outputs[0], 'Vector')], Scale=scale); vo.feature = 'DISTANCE_TO_EDGE'
    line = node(t, 'MapRange', [(vo.outputs[0], 'Value')], From_Min=0., From_Max=width, To_Min=1., To_Max=0.).outputs[0]
    part = node(t, 'TexNoise', [(co, 'Vector')], Scale=2.6, Detail=3.)
    mask = node(t, 'MapRange', [(part.outputs[0], 'Value')], From_Min=.94 - cover, From_Max=1.1 - cover).outputs[0]
    p.inputs['Emission Color'].default_value = (*color, 1)
    t.links.new(math(t, 'MULTIPLY', math(t, 'MULTIPLY', line, mask), power), p.inputs['Emission Strength'])
    return line

def bump(t, p, co, scale, strength, dist, minus=None):
    no = node(t, 'TexNoise', [(co, 'Vector')], Scale=scale, Detail=12., Roughness=.62)
    h = no.outputs[0] if minus is None else math(t, 'SUBTRACT', no.outputs[0], minus)
    b = node(t, 'Bump', [(h, 'Height')], Strength=strength, Distance=dist)
    t.links.new(b.outputs[0], p.inputs['Normal'])
    return no.outputs[0]

def clay():
    m, t, p = b5.material('clay'); co = coords(t)
    line = cracks(t, p, co, 6.5, .05, (1, .30, .05), 14, .46)
    n = bump(t, p, co, 7, .9, .03, line)
    r = t.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].color, e[0].position, e[1].color, e[1].position = (.09, .032, .016, 1), .33, (.42, .19, .10, 1), .68
    t.links.new(n, r.inputs[0]); t.links.new(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .48
    return m

def glass():
    m, t, p = b5.material('glass'); bump(t, p, coords(t), 5, .35, .02)
    for k, v in (('Base Color', (.55, .78, 1, 1)), ('Transmission Weight', 1), ('Roughness', .12), ('IOR', 1.45)):
        p.inputs[k].default_value = v
    return m

def glass_core():
    m, t, p = b5.material('core')
    for k, v in (('Base Color', (0, 0, 0, 1)), ('Emission Color', (.12, .42, 1, 1)), ('Emission Strength', 3.5)):
        p.inputs[k].default_value = v
    return m

def obsidian():
    m, t, p = b5.material('obsidian'); co = coords(t)
    line = cracks(t, p, co, 5, .035, (.62, .45, 1), 16, .40)
    bump(t, p, co, 3.2, .7, .035, line)
    for k, v in (('Base Color', (.006, .006, .009, 1)), ('Roughness', .14), ('Coat Weight', .6)):
        p.inputs[k].default_value = v
    return m

def wet(name, color, metallic, scale=1.3, bump_strength=.25):
    """Puddles are a roughness mask: .04 where water stands, .5 where the metal is only damp."""
    m, t, p = b5.material(name); co = coords(t)
    n = node(t, 'TexNoise', [(co, 'Vector')], Scale=scale, Detail=10.)
    r = node(t, 'MapRange', [(n.outputs[0], 'Value')], From_Min=.42, From_Max=.60, To_Min=.04, To_Max=.5)
    t.links.new(r.outputs[0], p.inputs['Roughness'])
    b = node(t, 'Bump', [(n.outputs[0], 'Height')], Strength=bump_strength, Distance=.05); t.links.new(b.outputs[0], p.inputs['Normal'])
    p.inputs['Base Color'].default_value, p.inputs['Metallic'].default_value = (*color, 1), metallic
    return m
