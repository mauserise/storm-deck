# STATE (update after every milestone; keep under 80 lines)

phase: 1
next_action: Phase 1, step 1 (the deck, gate G1). Phase 0 is done: GitHub and the farm both give our picture back.
final_render_route: open. 1 (Super Renders Farm) is capped at 4 frames per job until a purchase of $1, so it serves tests and single repairs only. Next candidate: 2 (GarageFarm), to be tried with the same farm_test.blend before phase 3. Fallback: 3 (this machine)
farm_credit_left_usd: 24.96
github_machine_hours_used: 0.2 of 10
last_good_commit: c574f16

## Measured on the real machines (phase 0 fills this in)
| Where | Cores or GPU | 960x402, 32 samples | 1920x804, 64 samples | Notes |
|---|---|---|---|---|
| Claude Code's machine | 4 cores | 10.0 s | 64.5 s; with rain 79 to 139 s | three giants; full size with motion blur, noise 0.02; setup 6 s; peak RAM 1.5 GB |
| GitHub | 4 cores | 17.1 s | 83.2 s | same scene; a small job is back in under 2 minutes |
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

## Decisions made while working
- GitHub bridge proven on 2026-12-31: 3 renders and 1 shell job, all green at the first try. Frames from there and from here are the same picture (difference 0.00 to 0.03 of 255).
- Farm proven on 2027-01-01, job 2261659: four frames (1, 16, 31, 46) at 256 samples against ours at 64: difference 0.76 to 0.86 of 255, all "same picture"; distance channel, fog, packed texture, rain clock and camera switch are right. The farm drops the underscore: `farmtest0001.exr`.
- The farm's S3 storage works: the three secrets are set, upload proven by the job farm_put_test. `gh.py` hides the keys and the farm folder in reports, because the branch `out` is public.
- `test_trio`: camera moved back, 2.39:1 was cutting the feet. `rain()`: no drops within 2.5 m of a camera, they were thick black bars; use the same `cameras=` argument in the film.

## Open problems (sign, what was tried, next idea)
- Final render: 480 frames would be 120 separate jobs on a free Super Renders account. No purchase and no trick around their limit. GarageFarm, from web search only: $25 or $50 trial, no card, at most 10 machines and 30 jobs, no frame cap mentioned; Blender 5.3 NOT confirmed. Confirm that first, then the user signs up and sends the same farm_test.blend, before phase 3. Fallback, this machine: about 110 s per test frame at 64 samples, so 22 hours for 480 such frames at 96 samples and 44 to 88 hours for finished scenes.
- The farm's form demands an output name: `name_.exr`, no digits in the name, never png or jpg (they lose the fog). EXR headers used to carry the path of the .blend; `raw_output()` switches that off since commit "No file path in raw EXR headers". The first four raw frames still have it, so they are not in the release.
- superrendersfarm.com does not open from this machine (network policy); web search shows its pages.
- The test scenes are far brighter than the reference (mean 106, target 40 to 65). Only test lighting: solve it in phase 1 on the real deck.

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
