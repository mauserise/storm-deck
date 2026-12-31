"""Three muscular giants side by side on a wet deck, then all three kneel: hands on the raised knee, heads bowed (frames 1-60)."""
import bpy
from pipeline import bpy53 as b5, fog, giant
from scenes import looks

def build(job):
    for i, (n, x, y, rz, kw) in enumerate((('claude', -3.6, 0, .25, dict(mat=looks.clay())),
                                           ('gemini', 0, 1.1, 0, dict(mat=looks.glass(), core=looks.glass_core())),
                                           ('astra', 3.6, 0, -.25, dict(mat=looks.obsidian(), facet=True)))):
        a = giant.build(n, height=5.0, **kw); a.location = (x, y, 0); a.rotation_euler.z = rz
        for s, side in (('l', 1), ('r', -1)):                         # arms down, elbows slightly bent forward
            giant.aim(a, s + 'uarm', (side * .42, .05, -1)); giant.aim(a, s + 'farm', (side * .16, -.42, -1))
        giant.kneel(a, giant.legs_ik(a), 1 + 6 * i, 42 + 6 * i, giant.arms_ik(a))
    bpy.ops.mesh.primitive_plane_add(size=120); bpy.context.object.data.materials.append(looks.wet('deck', (.045, .047, .05), .6, .7))
    b5.world((.05, .08, .12), .14)
    b5.area_light('key', (-9, -4, 8), (0, 0, 2.6), 1000, (1, .55, .24), .9)
    b5.area_light('rim', (2, 13, 8), (0, 0, 2.6), 5200, (.5, .7, 1), 6)
    b5.area_light('rim_r', (11, 5, 7.5), (3.6, 0, 2.6), 2600, (.55, .7, 1), 2.4)
    fog.use(bpy.context.scene, .013, 25)
    b5.camera((.45, -12.4, 1.0), (0, 0, 2.45), 30)     # far enough for 2.39:1: heads and feet both inside
