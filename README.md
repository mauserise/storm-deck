# Storm Deck

A 20-second photorealistic film written as code. Python scripts build every set, body, wave and camera in Blender 5.3; GitHub Actions renders and tests the frames that this code produces.

Story: three giants (clay, glass, obsidian) fight on a cargo ship in a storm, until a man of ordinary height walks in and all three kneel.

- `scenes/` sets, characters and shots
- `pipeline/` rendering, checks, export and finishing
- `docs/PLAN.md` the full technical plan
- `pipeline/new_film.sh` starts an empty project for another film

Quick look on any computer with Python 3.13: `bash pipeline/setup.sh`, then `python -m pipeline.worker jobs/next.json --quick`.

Code: MIT licence. Third-party assets and their licences: `docs/ASSETS.md`. This is a fan film; it is not connected with the companies whose products inspired the characters.
