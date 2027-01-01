# STATE (update after every milestone; keep under 80 lines)

phase: 0
next_action: Phase 0, step 5 (farm), as soon as the user says the three GitHub secrets are in place. Steps 1 to 4 are done. Phase 1 does not depend on the farm and may start first.
final_render_route: 1 = farm (to be proven in phase 0, together with the distance channel)
farm_credit_left_usd: 25 (account not made yet)
github_machine_hours_used: 0.2 of 10
last_good_commit: d2fdcd3

## Measured on the real machines (phase 0 fills this in)
| Where | Cores or GPU | 960x402, 32 samples | 1920x804, 64 samples | Notes |
|---|---|---|---|---|
| Claude Code's machine | 4 cores | 10.0 s | 64.5 s | three giants, no rain; full size with motion blur, noise 0.02; setup 6 s; peak RAM 1.5 GB |
| GitHub | 4 cores | 17.1 s | 83.2 s | same scene; a small job is back in under 2 minutes |
| Farm, 1920x804, 256 samples | RTX 5090 | - | - | $ per frame: |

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
- `farm_test.blend` packs on both machines (1.2 MB), opens with scripts off, and gets fog and bars from `finish.py`. Not yet tested on the farm itself.
- `test_trio`: camera moved back, 2.39:1 was cutting the feet. `rain()`: no drops within 2.5 m of a camera, they were thick black bars; use the same `cameras=` argument in the film.

## Open problems (sign, what was tried, next idea)
- The farm secrets `SRF_KEY_ID`, `SRF_SECRET`, `SRF_DIR` are missing (checked by the job shell_check). The farm's help says the key is made under "Cloud Direct Connect" in the account; Remote Directory = `SRF_DIR`.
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
