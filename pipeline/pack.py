"""Turn a scene built by code into one self-contained .blend that any render farm can open: no scripts, no outside files.
python -m pipeline.pack jobs/final.json out/walkway.blend          write it (refuses if a farm would choke on it)
python -m pipeline.pack --test out/walkway.blend 1 60              open it with scripts OFF and render small frames, as a farm would"""
import importlib, json, pathlib, sys, time

def problems():
    import bpy
    bad = [f'outside image: {i.name}' for i in bpy.data.images if i.source in ('FILE', 'SEQUENCE', 'MOVIE', 'TILED') and i.users and not i.packed_file and not i.packed_files]
    bad += [f'linked library: {l.filepath}' for l in bpy.data.libraries]
    bad += [f'volume file: {v.name}' for v in bpy.data.volumes if v.filepath]
    bad += [f'python handler: {n}' for n in ('frame_change_pre', 'frame_change_post', 'render_pre', 'depsgraph_update_post') for h in getattr(bpy.app.handlers, n) if 'scenes' in getattr(h, '__module__', '')]
    for block in list(bpy.data.objects) + list(bpy.data.materials) + list(bpy.data.node_groups) + [m.node_tree for m in bpy.data.materials if m.node_tree]:
        ad = getattr(block, 'animation_data', None)
        bad += [f'scripted driver: {block.name}' for d in (ad.drivers if ad else []) if d.driver.type == 'SCRIPTED' and not d.driver.is_simple_expression]
    return bad

def pack(job, dst):
    import bpy
    from pipeline import bpy53 as b5, fog, worker
    dst = pathlib.Path(dst).resolve(); dst.parent.mkdir(parents=True, exist_ok=True)
    scene = b5.reset(); importlib.import_module('scenes.' + job['scene']).build(job)
    b5.quality(scene, *job.get('size', worker.SIZE), job.get('samples', 256), job.get('noise', .02), job.get('motion_blur', True))
    scene.cycles.device = 'GPU'; scene.cycles.denoising_use_gpu = True
    frames = worker.frames_of(job); scene.frame_start, scene.frame_end = min(frames), max(frames)
    air = dst.with_suffix('.air.json'); air.write_text(json.dumps(fog.table(scene, frames))); scene.frame_set(scene.frame_start); b5.raw_output(scene)
    scene.render.filepath = '//frames/####'
    bpy.ops.file.pack_all()
    bad = problems()
    if bad:
        raise SystemExit('not ready for a farm:\n' + '\n'.join(bad))
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)
    return dict(file=str(dst), mb=round(dst.stat().st_size / 1e6, 1), frames=[scene.frame_start, scene.frame_end])

def test(path, frames, size=(480, 202), samples=8):
    import bpy
    t = time.time(); bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(path).resolve()), use_scripts=False)
    scene = bpy.context.scene; load = round(time.time() - t, 1)
    scene.cycles.device = 'CPU'; scene.cycles.samples = samples; scene.render.resolution_x, scene.render.resolution_y = size
    out = []
    for f in frames:
        scene.frame_set(f); bpy.ops.render.render(); p = pathlib.Path(path).with_suffix(f'.{f:04d}.exr')
        bpy.data.images['Render Result'].save_render(str(p), scene=scene); out.append(str(p))
    return dict(load_s=load, camera=scene.camera.name, files=out)

if __name__ == '__main__':
    if sys.argv[1] == '--test':
        print(json.dumps(test(sys.argv[2], [int(x) for x in sys.argv[3:]])))
    else:
        print(json.dumps(pack(json.load(open(sys.argv[1])), sys.argv[2])))
