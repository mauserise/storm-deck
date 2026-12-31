"""The deck, the frozen wave, two giants and rain in one picture. Used to measure fog, breakdown and render time."""
import bpy
from pipeline import giant
from scenes import looks, test_deck_wave, test_farm

def build(job):
    test_deck_wave.build(job)
    for n, x, y, kw in (('gemini', .55, 9, dict(mat=looks.glass(), core=looks.glass_core())), ('astra', -.75, 17, dict(mat=looks.obsidian(), facet=True))):
        a = giant.build(n, height=5.0, **kw); a.location = (x, y, 0)
        for s, side in (('l', 1), ('r', -1)):
            giant.aim(a, s + 'uarm', (side * .42, .05, -1)); giant.aim(a, s + 'farm', (side * .16, -.42, -1))
    test_farm.rain(n=9000, area=(16., 40., 14.), center=(0, 14, 6))
