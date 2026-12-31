"""How it was made: one frozen frame of the film taken apart into seven layers, then a clip that wipes from one to the next.
python -m pipeline.breakdown jobs/hero.json 60 out/breakdown         three extra renders of one frame; clay and wire are cheap
Rain, spray and everything else that hangs in the air must carry obj["air"] = True: it appears together with the fog."""
import importlib, json, pathlib, subprocess, sys, time
import numpy as np

LAYERS = ('1 mesh', '2 clay', '3 colour', '4 light and shadow', '5 reflections and glass', '6 fog, rain, spray', '7 final')
PASSES = ('diffuse_direct', 'diffuse_indirect', 'diffuse_color', 'transmission_color', 'emit', 'environment')

def load(job, frame, samples):
    from pipeline import bpy53 as b5, worker
    s = b5.reset(); importlib.import_module('scenes.' + job['scene']).build(job)
    b5.quality(s, *job.get('size', worker.SIZE), samples, job.get('noise', .02), job.get('motion_blur', True)); b5.use_device(s, 'CPU'); s.frame_set(frame); return s

def hide_air(scene):
    for o in scene.objects:
        if o.get('air'):
            o.hide_render = True
            for c in o.children: c.hide_render = True

def passes(scene, tmp):
    """The film's own picture without anything in the air, split by Cycles itself. Read back through the compositor-free multilayer file."""
    import bpy
    from pipeline import finish
    v = scene.view_layers[0]; g = scene.compositing_node_group; got = {}
    for p in PASSES: setattr(v, 'use_pass_' + p, True)
    bpy.ops.render.render(); q = scene.render.image_settings
    q.media_type, q.file_format, q.color_mode, q.color_depth, q.exr_codec = 'MULTI_LAYER_IMAGE', 'OPEN_EXR_MULTILAYER', 'RGBA', '16', 'ZIP'
    bpy.data.images['Render Result'].save_render(str(tmp), scene=scene)
    if g: scene.compositing_node_group = None
    import OpenEXR
    for part in OpenEXR.File(str(tmp)).parts:
        name = part.header['name'].split('.', 1)[-1]; ch = {k.split('.')[-1]: c.pixels for k, c in part.channels.items()}
        a = np.stack([ch[k] for k in ch], -1) if len(ch) > 1 else next(iter(ch.values())); got[name] = a.astype('f') if a.ndim == 3 else np.repeat(a[..., None], 3, 2).astype('f')
    return {k: a[..., :3] for k, a in got.items()}

def flat(scene, kind):
    """One material for everything: grey clay, or the mesh itself."""
    import bpy
    from pipeline import bpy53 as b5
    m, t, p = b5.material(kind); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.35, .35, .35, 1), .8
    if kind == 'wire':
        w = t.nodes.new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = .7; t.links.new(w.outputs[0], p.inputs['Emission Strength'])
        p.inputs['Base Color'].default_value, p.inputs['Emission Color'].default_value = (.012, .016, .02, 1), (.3, .7, 1, 1)
        d = bpy.context.evaluated_depsgraph_get()
        for o in [o for o in scene.objects if o.type == 'MESH']:         # a dense mesh would be one solid patch of lines
            n = len(o.evaluated_get(d).data.polygons); most = 260 if o.parent and o.parent.type == 'ARMATURE' else 5000
            if n > most * 1.5:
                o.modifiers.new('fewer lines', 'DECIMATE').ratio = most / n
    b = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if kind == 'clay' and b: b.inputs[1].default_value *= 4
    scene.view_layers[0].material_override = m; bpy.ops.render.render()

def layers(job, frame, out):
    import bpy
    from pipeline import bpy53 as b5, finish, fog
    out = pathlib.Path(out).resolve(); out.mkdir(parents=True, exist_ok=True); clock, spent = time.time(), {}
    def done(n):
        nonlocal clock; spent[n] = round(time.time() - clock, 1); clock = time.time()
    pics = {}
    for i, kind in ((0, 'wire'), (1, 'clay')):
        s = load(job, frame, 16); hide_air(s); flat(s, kind); b5.save_exr(s, out / 'x.exr'); pics[i] = finish.read(out / 'x.exr')[0]; done(kind)
    s = load(job, frame, job.get('samples', 128)); hide_air(s); g = passes(s, out / 'x.exr'); done('split')
    glow = g.get('Emission', g.get('Emit', 0))
    pics[2], pics[3], pics[4] = g['Diffuse Color'] + g['Transmission Color'] * .35 + glow * .2, (g['Diffuse Direct'] + g['Diffuse Indirect']) * .35, g['Combined']
    s = load(job, frame, job.get('samples', 128)); bpy.ops.render.render(); b5.save_exr(s, out / 'x.exr'); air = fog.state(s); pics[5] = finish.with_air(out / 'x.exr', air); done('film frame')
    raw = out / 'raw'; raw.mkdir(exist_ok=True); (out / 'x.exr').replace(raw / f'{frame:04d}.exr'); (raw / f'{frame:04d}.air.json').write_text(json.dumps(air))
    for i, a in pics.items():
        im = finish.picture(a); finish.write(im, out / f'{i + 1}.png', s); bpy.data.images.remove(im); finish.last_touch(out / f'{i + 1}.png', 0, 0, True)
    finish.finish(raw, out / 'last'); (out / 'last' / f'{frame:04d}.png').replace(out / '7.png'); return spent

def clip(out, hold=1.3, wipe=.6):
    """Seven pictures, a line that wipes from left to right, the layer's name in the lower bar."""
    from PIL import Image, ImageDraw, ImageFont
    out = pathlib.Path(out)
    for i, name in enumerate(LAYERS, 1):
        im = Image.open(out / f'{i}.png').convert('RGB'); w, h = im.size; ImageDraw.Draw(im).text((w * .03, h * .935), name, font=ImageFont.load_default(h * .03), fill=(225, 230, 235)); im.save(out / f'c{i}.png')
    n = len(LAYERS); cmd = ['ffmpeg', '-v', 'error', '-y']
    for i in range(1, n + 1): cmd += ['-loop', '1', '-framerate', '24', '-t', str(hold + wipe + (1 if i == n else 0)), '-i', str(out / f'c{i}.png')]
    last, graph = '0:v', []
    for i in range(1, n): graph.append(f'[{last}][{i}:v]xfade=transition=wiperight:duration={wipe}:offset={round(i * hold, 2)}[v{i}]'); last = f'v{i}'
    subprocess.run(cmd + ['-filter_complex', ';'.join(graph), '-map', f'[{last}]', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', str(out / 'breakdown.mp4')], check=True)
    return str(out / 'breakdown.mp4')

if __name__ == '__main__':
    spent = layers(json.load(open(sys.argv[1])), int(sys.argv[2]), sys.argv[3]); print(json.dumps(dict(seconds=spent, clip=clip(sys.argv[3]))))
