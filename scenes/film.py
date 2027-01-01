"""The film: one set, one timeline. Phase 1 holds the deck and the camera of S1; the other shots join in phase 2."""
import json, pathlib
import bpy
from pipeline import bpy53 as b5, fog
from scenes import air, sea, set_deck, sky

def camera_s1(frame):
    """Handheld at eye height, walking towards the bridge; the exact sway comes with the animatic."""
    k = (frame - 1) / 83; at = (-.42 + .18 * k, -3.6 + 3.4 * k, 1.75); c = b5.camera(at, (at[0] + 2.30, at[1] + 9, at[2] + .68), 22, roll=.035)
    d = c.data.dof; d.use_dof, d.focus_distance, d.aperture_fstop = True, 14., 2.4; return c

def build(job):
    f = job.get('frames', [60])[0]; scene = bpy.context.scene; scene.frame_set(f); cam = b5.camera(*job['cam']) if job.get('cam') else camera_s1(f)        # job["cam"]: [place, target, lens], to look at the set from anywhere
    sky.build(job); set_deck.build(); crest = sea.build(job, f); air.build(job, f, crest, cam)
    scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 2, 3
    if job.get('grey'):
        m, t, p = b5.material('grey'); p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.35, .35, .35, 1), .7; scene.view_layers[0].material_override = m
