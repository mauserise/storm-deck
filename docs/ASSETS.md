# Assets and licences

Only CC0, public-domain or MIT assets. Add a row for every file that comes from outside.

| Asset | Where it is used | Source | Licence |
|---|---|---|---|
| MakeHuman base mesh and muscle shapes (`assets/makehuman/`) | bodies of the giants and of the main character | https://github.com/makehumancommunity/makehuman, folder `makehuman/data`, licence file `LICENSE.ASSETS.md` | CC0 |
| Scanned metal: metal_plate, metal_plate_02, rusty_metal_02, rusty_metal_03, rusty_metal_04, green_metal_rust (`assets/surfaces/`, 2K) | deck, containers, rail, bridge, pipes | https://polyhaven.com/a/ + name | CC0 |
| Cloud picture overcast_soil_puresky (`assets/sky/`, 4K) | sky and light of the whole film | https://polyhaven.com/a/overcast_soil_puresky | CC0 |
| Objects: lifebuoy, barrel_03, industrial_wall_lamp, utility_box_01, old_tyre, fire_hydrant, garden_hose_wall_mounted_01, exterior_aircon_unit (`assets/objects/`, 1K) | small things on the deck | https://polyhaven.com/a/ + name | CC0 |
| Container lettering (`assets/marks/`) | container walls | our own, drawn by `pipeline/fetch.py`; the names are invented | ours |

`python -m pipeline.fetch` downloads all of them again.
