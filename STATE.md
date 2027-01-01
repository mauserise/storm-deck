# STATE (update after every milestone; keep under 80 lines)

phase: 1, built; waiting for gate G1
next_action: If G1 is a yes: copy the LOOK values of `scenes/sky.py`, `scenes/sea.py`, `scenes/air.py` and the bloom .8 into `look.json` and let the scenes read them from there. Then phase 2, the animatic.
final_render_route: open. 1 (Super Renders Farm) is capped at 4 frames per job until a purchase of $1, so it serves tests and single repairs only. Next candidate: 2 (GarageFarm), to be tried with the same farm_test.blend before phase 3. Fallback: 3 (this machine)
farm_credit_left_usd: 24.96
github_machine_hours_used: 0.8 of 10
last_good_commit: c574f16

## Measured on the real machines (phase 0 fills this in)
| Where | Cores or GPU | 960x402, 32 samples | 1920x804, 64 samples | Notes |
|---|---|---|---|---|
| Claude Code's machine | 4 cores | 10.0 s | 64.5 s; with rain 79 to 139 s | three giants; full size with motion blur, noise 0.02; setup 6 s; peak RAM 1.5 GB |
| GitHub | 4 cores | 17.1 s | 83.2 s | same scene; a small job is back in under 2 minutes |
| GitHub, the real deck | 4 cores | 45 s here at 24 samples | 790 s at 128 samples, noise 0.02 | frame 60 with lightning, no giants yet |
| Farm, 1920x804, 256 samples | RTX 5090 | - | - | 2.0 to 2.6 s of rendering, $0.0079 per frame with loading ($0.0316 for 4) |

## Approvals
| Gate | What | Date | User's words |
|---|---|---|---|
| Story | kneeling ending | 2026-12-31 | კაია |
| Bodies and pose | all four muscular; kneeling with hands on the knee and head bowed | 2027-01-01 | asked for by the user |
| Version 3.0 | 20 s, 8 shots, bars, Gemini turns time back without splitting | 2027-01-01 | დაამტკიცე, განაახლე |
| G1 | deck still | - | |
| G2 | animatic: movement and tempo | - | |
| G3 | characters | - | |
| G4 | permission for the final render | - | |
| G5 | finished film | - | |

## Locked (do not change without asking the user)
- 480 frames, 24 fps, 1920x804 in a 1920x1080 file, AgX + "AgX - Medium High Contrast"
- Claude = clay, Gemini = glass, Astra = obsidian; own emblems, no real logos
- The three giants and the main character are muscular; kneeling = one knee down, both hands on the raised knee, head bowed to the ground

## The set (phase 1)
- `scenes/film.py` builds everything: `sky.py`, `set_deck.py`, `sea.py`, `air.py`; helpers in `kit.py`. Job fields: `"sky": {"flash": 1.0}` = lightning frame (0 = plain storm), `"cam": [[place],[target],lens]` = look from anywhere, `"border": [left,right,bottom,top]` = only a part at full size, `"draft": true` = coarse water, `"grey": true` = clay.
- Measured at 960x402 (reference in brackets): plain storm mean 47 (44 to 61), sky next to the wave 78 (69), wave 28 (24), half the pixels dark. With lightning: mean 55 to 57, all five levels inside the targets or at their edge.
- The wave is `sea.shape(t)`: t from 0 to 1 makes it rise, lean and throw its lip. Phase 2 has to turn t into keyed shapes (shape keys from a few t values) on the clock T_sea. Spray and mist banks stand still so far and need the same clock.
- Rain already follows its clock: streaks until frame 54, hanging drops from frame 60.
- Mist is not rendered: `scene["air"]["banks"]` (seven numbers per bank) is added by `fog.py` after the render, so it can be tuned in seconds on a finished EXR.

- G1 still: job deck_g1_c, frame 60, finished levels: mean 58.7, median 46.8 (target to 45), dark 44.8% (target from 45), bright 2.9%, white 0.5%. Gemini (gemini-3.8-flash) gave an earlier round 5.4 of 10 on average, so its half of the "pass" in plan 5.2 is NOT met; its two repeated points (glow of the lightning, hard wave lip) were changed afterwards and it was not asked again (limit of 8 requests reached).
- Raw frames in GitHub artifacts cannot be fetched from Claude's machine. Since this phase a job with "pngs" also brings back `done_XXXX.png`: bloom, lens, grain, bars.

## Decisions made while working
- GitHub bridge proven on 2026-12-31: 3 renders and 1 shell job, all green at the first try. Frames from there and from here are the same picture (difference 0.00 to 0.03 of 255).
- Farm proven on 2027-01-01, job 2261659: four frames (1, 16, 31, 46) at 256 samples against ours at 64: difference 0.76 to 0.86 of 255, all "same picture"; distance channel, fog, packed texture, rain clock and camera switch are right. The farm drops the underscore: `farmtest0001.exr`.
- The farm's S3 storage works: the three secrets are set, upload proven by the job farm_put_test. `gh.py` hides the keys and the farm folder in reports, because the branch `out` is public.
- `test_trio`: camera moved back, 2.39:1 was cutting the feet. `rain()`: no drops within 2.5 m of a camera, they were thick black bars; use the same `cameras=` argument in the film.

## Open problems (sign, what was tried, next idea)
- Final render: 480 frames would be 120 separate jobs on a free Super Renders account. No purchase and no trick around their limit. GarageFarm, from web search only: $25 or $50 trial, no card, at most 10 machines and 30 jobs, no frame cap mentioned; Blender 5.3 NOT confirmed. Confirm that first, then the user signs up and sends the same farm_test.blend, before phase 3. Fallback, this machine: about 110 s per test frame at 64 samples, so 22 hours for 480 such frames at 96 samples and 44 to 88 hours for finished scenes.
- The farm's form demands an output name: `name_.exr`, no digits in the name, never png or jpg (they lose the fog). EXR headers used to carry the path of the .blend; `raw_output()` switches that off since commit "No file path in raw EXR headers". The first four raw frames still have it, so they are not in the release.
- superrendersfarm.com does not open from this machine (network policy); web search shows its pages.
- A finished frame is heavy for processors: about 220,000 samples per second on 4 cores, so 1920x804 at 64 samples needs 5 to 8 minutes. 480 frames here or on GitHub would be 40 to 80 hours. Few lights, fewer bounces and less noise detail save only 2 to 8%. The final needs a graphics card: settle the farm route before phase 3.
- Seen from above (S8) the deck foam is too even and one container roof shines white (reflection of `sky_rim`). Fix with the camera of S8 in phase 2 or 5.
- Ideas from Gemini for phase 5: water drops on the lens, more froth in the wave.

## Shot status (Locked = commit number)
| Shot | Frames | Animatic | Effect test | Stills | Locked | Rendered |
|---|---|---|---|---|---|---|
| S1 wave freezes | 1-84 | | E1 | | | |
| S2 Astra | 85-132 | | | | | |
| S3 Gemini | 133-180 | | | | | |
| S4 Claude | 181-228 | | E4 | | | |
| S5 clash | 229-276 | | E2 | | | |
| S6 door | 277-324 | | | | | |
| S7 kneeling | 325-420 | | E3 | | | |
| S8 last picture | 421-480 | | | | | |
