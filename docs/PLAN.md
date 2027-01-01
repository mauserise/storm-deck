# STORM DECK: technical plan

Version 3.0, 2027-01-01. Written for Claude Code. Read `CLAUDE.md` and `STATE.md` first, then only the section you need. New in 3.0, agreed with the user: 20 seconds instead of 30, 8 shots instead of 14, one set instead of two, cinema bars, fog added after the render, a bonus clip about how it was made, and a pipeline that the next film can reuse.

## 1. What is being made and what is already decided

A 20-second film for the user's own enjoyment: photorealistic CGI made in Blender by code, at no cost and without a payment card anywhere. Quality comes before tokens, tokens before render time.

| Decision | Value |
|---|---|
| Length and format | 20.0 s, 480 frames, 24 fps. The picture is 1920x804 (2.39:1); `finish.py` adds black bars, so the file is 1920x1080, 16:9 |
| Look | wet, storm-battered ship deck at the level of `ref/reference_final_version.jpg`: never blocky, flat or toy-like |
| Fighters | Claude = cracked clay, Gemini = blue glass, Astra = black obsidian, all about 5 m tall and visibly muscular |
| Main character | the user: a muscular man of ordinary height, always seen from behind |
| Ending | when he walks in, all three stop and kneel: one knee down, both hands resting on the raised knee, head bowed to the ground |
| Identity | our own glowing emblem on each chest plus the name on screen for one second. The user first asked for company logos; real logos are not reproduced, and this was agreed on 2026-12-31 |
| Voice | none. The story must be clear with the sound off |
| Bonus | a clip of about 11 s that takes two frozen frames apart into seven layers |
| Not allowed | any service that asks for a payment card, Modal, Colab, Kaggle, Google Flow and any other AI video generator, a second account on any service |

### 1.1 Why the old routes are out

Do not suggest them again.

| Route | Reason, checked 2026-12-31 or 2027-01-01 |
|---|---|
| Modal | its billing page says a payment method must be on file before anything runs |
| Colab | does not work for this user |
| Kaggle | its Acceptable Use Policy counts work unrelated to ML and data science as abuse (read 2026-12-31) |
| Google Cloud, AWS, Oracle | card at sign-up (common knowledge, not checked again) |
| Lightning AI | a phone number is required, and sources give between 0 and 5 credits without a card: too little |
| Beam, Cerebrium | the free credit was withdrawn or is no longer listed |
| blender.farm | its free credits work only from the user's own computer, not from a cloud machine, and the laptop has 4 GB of RAM |
| SheepIt as the main route | it runs Blender 5.3, but a project whose owner does not render for others is paused; the client needs 8 GB of RAM and the user has no such computer |

### 1.2 What already works

Tested on 2027-01-01 with bpy 5.3.1 on two CPU cores. The code is in this repository.

| Proven | Where | Result |
|---|---|---|
| Wet deck, corrugated containers, lamps and a 17 m wave made by formula | `scenes/test_deck_wave.py` | works |
| Three muscular giants from free CC0 shapes, three materials | `pipeline/body.py`, `pipeline/giant.py` | works |
| They kneel one after another: feet locked, both hands on the raised knee, head bowed | `kneel()` in `pipeline/giant.py`, `scenes/test_trio.py` | works |
| The muscular main character in a wet T-shirt, from behind | `pipeline/human.py` | first version; hair, better trousers and boots are still to do |
| One keyframed clock that runs, freezes and reverses rain | `rain()` in `scenes/test_farm.py` | works |
| A scene exported to one `.blend`, opened with scripts off and its texture deleted from the disk | `pipeline/pack.py` | four frames with fog, every pixel identical to the direct render |
| Two cameras and a vanishing object inside one file | `scenes/test_farm.py` | works |
| Fog added after the render, lit by the lamps of the scene | `pipeline/fog.py` | close to a real volume at under half the render time, see 1.3 |
| One frame taken apart into seven layers and a wipe clip | `pipeline/breakdown.py` | works |
| Two film files from frames and sound, -14 LUFS | `pipeline/master.sh` | works: measured -14.2 LUFS, peak -2.6 dB |
| An empty project for the next film | `pipeline/new_film.sh` | works: its first test renders |
| A finished giant saved once, loaded into another scene in 0.02 s, still kneels | recipe in phase 3 | works |
| Bloom, AgX and grain added after the render, from EXR files | `pipeline/finish.py` | works |
| The whole GitHub job: split, two machines, sheet, clip, report, refusal of a job that is too big, broken scene | `pipeline/gh.py`, `pipeline/send.sh` | works on one computer against a stand-in for GitHub |
| Packing, upload to and download from the farm's S3 storage | `pipeline/farm.sh` | works against a stand-in for the storage |

**Not proven yet:** the same two bridges on the real GitHub and on the real farm. Phase 0 exists to prove them, before any artistic work.

`docs/img/characters.jpg` and `docs/img/deck.jpg` show the state of 2027-01-01. What the tests still lack, compared with the reference: scanned textures, clouds, cables and small deck objects, foam streaks on the wave, water running over the deck, real surface detail on the bodies. That is the work of phases 1 and 3.

### 1.3 Measured render times

Two cores at 2.3 GHz, simple test scenes, denoising included, full-size rows at noise threshold 0.01. Claude Code's machine and GitHub's machines have four cores, so expect about half of these times. Finished scenes will be two to four times heavier.

| Picture | Samples | Time |
|---|---|---|
| 480x270 check, three giants | 8 | 4 to 5 s |
| 960x540 deck | 64 | 59 s |
| 1920x1080 deck | 32 | 185 s |
| 1920x1080 deck | 64 | 352 s |
| 1920x1080 deck without mist | 64 | 173 s |
| 960x540 three muscular giants with mist | 32 | 61 to 74 s |
| 960x540 deck, two giants, rain, **real fog volume** | 64 | 179 s |
| the same, fog added afterwards | 64 | 73 to 86 s, fog itself under 1 s |
| the same, small real volume near the lens only | 64 | 105 s |
| **1920x804**, the same scene, fog added afterwards | 64 | 252 s |
| close-up of a giant: clay / glass / glass with dispersion | 64 | 53 / 56 / 65 s |

Four lessons. A real fog volume more than doubles the time, so the film uses `fog.use(scene)`; real volume is allowed only in a small box where the door light throws a shadow through the air. Glass is not the expensive part, so do not simplify Gemini to save time; 4 instead of 10 bounces saved nothing. A still at 32 samples is almost the same picture as at 64 after denoising (mean difference 1.5 of 255), so drafts need no more than 32. Extra samples lower flicker only slowly: two frames that differ in nothing but noise still differ by 1.5 of 255 at 32 samples and by 1.3 at 64. Grain hides that; the final gets 256.

## 2. How the work is wired

```
Claude Code's machine    code, single pictures up to 10 minutes, quick checks
GitHub Actions           more than about 6 frames at once, clips, downloads, film assembly
Super Renders Farm       only the final 480 frames, on an RTX 5090
```

All three are free without a card. Claude Code's machine: about 4 vCPU, 16 GB RAM, 30 GB disk, no separate charge. GitHub: standard machines are free and unlimited for public repositories, 4 vCPU and 16 GB each. The farm: a new account gets $25 of credit that does not expire, and its pages say no card is asked at sign-up.

### 2.1 Rules that follow from this

- **The repository is public.** Never commit `ref/` (other people's video), anything personal, or a key. `.gitignore` already blocks `ref/`. If `ref/` is missing in a new chat, take it from the starter ZIP in the user's Drive folder "STORM DECK (Blender)".
- **Work goes to `main`.** A new chat starts from `main`, so anything left on a `claude/...` branch is lost to it. The user's first message allows pushing there: `git push origin HEAD:main`.
- **Tags cannot be pushed** from Claude Code's machine; its GitHub proxy accepts branches only. A locked shot is a commit number written in `STATE.md`.
- **Nothing keeps running after the turn ends.** The machine pauses a few minutes later. Never leave a render in the background and finish the turn; send it to GitHub.

### 2.2 Job file

`jobs/next.json` is the only trigger. One push with a changed file = one job.

| Field | Meaning |
|---|---|
| `id`, `scene` | job name; module in `scenes/` with a `build(job)` function |
| `frames` or `range` | `[1, 26, 60]` or `[start, end, step]` |
| `size`, `samples`, `noise`, `motion_blur` | render quality |
| `uses` | data files the scene reads, for example `look.json`; a change in them starts a new take |
| `parts` | how many machines; default one per 4 frames, never more than 10 |
| `est_s`, `max_min` | expected seconds per frame; the job is refused if it would use more than `max_min` machine-minutes (default 120) |
| `clip`, `sheet`, `cols`, `pngs` | also make `clip.mp4`; number of pictures on the sheet; columns; also bring back up to six full-size frames |
| `keep_exr`, `release` | keep raw frames and store them in the GitHub release of that name |
| `kind: "shell"`, `cmd`, `return` | one bash command on a GitHub machine with open internet and Blender; small files to bring back |

### 2.3 Sending a job and waiting

```
git add -A && git commit -qm "job: deck still" && bash pipeline/send.sh
```

Run it with a 600000 ms timeout. It pushes to `main`, waits up to 9.5 minutes and unpacks the answer into `/tmp/out` (`sheet.jpg`, `clip.mp4`, `report.json`). Exit code 3 means "still running": run it again, it never starts the same job twice. If the job needs more than 20 minutes, end the turn; GitHub goes on alone, and the user writes "შეამოწმე რენდერი" later.

### 2.4 The farm

The farm cannot run our Python, so `pipeline/pack.py` writes one self-contained `.blend` and beside it `<id>.air.json`, the camera and lamps of every frame for the fog. It refuses to write a file with an outside picture, a script driver or a handler. Uploading and downloading are automatic through S3; starting a job is not, because the farm has no public API for it. The user fills that form three times in the whole project: test, price check, final.

All storage work is one script that runs inside a `shell` job, because only there the three secrets exist:

| Command | What it does |
|---|---|
| `bash pipeline/farm.sh put jobs/farm_test.json` | writes `farm/farm_test.blend`, opens it with scripts off, renders one small frame as a check, uploads it |
| `bash pipeline/farm.sh list` | shows the job numbers that have results |
| `bash pipeline/farm.sh get farm_test 7781` | downloads the frames of job 7781 that came from `farm_test.blend`, adds the fog, keeps the raw ones in the GitHub release `raw`, finishes them into `done/` with a sheet |

Example of a job file: `{"id": "get_test", "kind": "shell", "cmd": "bash pipeline/farm.sh get farm_test 7781", "return": ["done/sheet.jpg"]}`.

What the user does in between, in Georgian and word for word: open superrendersfarm.com, New Job, choose the file, engine Cycles, GPU, the frame range and step you give, look at the estimated price, Submit. Sampling, resolution, compositing and output stay as the file says: the alpha channel of each EXR carries the distance that the fog needs. The farm deletes results 14 days after a job and uploads after 45 days, so run `get` the same day. `finish.py` finds the frame number in any file name, so the farm's folder and file names do not matter.

### 2.5 If a route fails

Go down one step, write the reason in `STATE.md`, tell the user in one sentence. Do not look for other providers.

| Step | Final render | What it needs | Time for 480 frames |
|---|---|---|---|
| 1 | Super Renders Farm, GPU, up to 256 samples. **Seen in its form on 2027-01-01: 4 frames per job until a purchase of $1 or more**, so without paying only tests and single repairs | the user's sign-up and one form | 120 jobs: not practical |
| 2 | GarageFarm, GPU: its pages promise $25 to $50 of trial credit without a card | the user's sign-up; upload through its own app or site, so more clicks | hours |
| 3 | Claude Code's machine, CPU, 96 samples, shot by shot, S7 first | nothing from the user except new chats | estimate: 35 to 50 hours of machine time, so many days |
| 4 | SheepIt, volunteers' computers | the user uploads one file in the browser; the project may be paused because the user earns no points | unknown |

**GitHub is not on this list.** Its terms forbid a load out of proportion to the benefit, so our own ceiling is **10 machine-hours per film**: tests, the animatic, stills, single repairs and film assembly. Never a full film. Log every job in `USAGE.csv`. If GitHub sends a warning, stop everything there the same minute; stills and strips then run on Claude Code's machine.

### 2.6 The second film and the ones after it

1. **What is left of the farm credit.** It does not expire. This film needs about a third of the render work of version 2.0, so aim to spend $16 at most and keep the rest.
2. **Another farm's own trial**, one account per service, only if no card is asked at any step. Check on the day: offers change.
3. **Claude Code's machine**, slowly, as in step 3 above. It costs nothing extra and does not run out, but the film has to be small.
4. **SheepIt**, if a computer with 8 GB of RAM or more ever becomes available. Estimate for a film like this one: 14,000 to 29,000 points, which is 6 to 13 hours of rendering for others on an average computer.

There is no free route that is both fast and unlimited. The real protection is a cheap frame: one set, no real fog, 2.39:1, 20 seconds.

## 3. The film

### 3.1 Shot list

Frame numbers are locked after gate G2.

| Shot | Frames | Seconds | Camera | What happens | Main risk | If it fails |
|---|---|---|---|---|---|---|
| S1 | 1-84 | 3.5 | 22 mm, handheld at 1.75 m, walking | Storm on the deck. A huge wave leans over us and freezes in the air at frame 56; drops hang | freeze looks like a paused video | keep the camera, breath fog and lamp flicker moving while the water stands still |
| S2 | 85-132 | 2.0 | 35 mm, low | Astra walks down the frozen wave, black against lightning, raises an arm; three containers lift. Name on screen | black on black | lighter cloud behind, rim light, violet cracks |
| S3 | 133-180 | 2.0 | 28 mm, over Gemini's shoulder, then his front | Astra throws a container. Gemini raises a palm: it stops a metre away, its loose pieces fly back into it, and it returns the way it came. Name on screen | unclear action | hold the stop for 14 frames, one action at a time |
| S4 | 181-228 | 2.0 | 35 mm, Claude from the waist up, 10 m away | Claude draws one amber line in the air with a sweep of the arm; deck plates peel up along it into a wall and the container smashes on it. Name on screen | mechanical motion | stagger by distance, overshoot, dust and water off each plate; fewer, larger plates |
| S5 | 229-276 | 2.0 | 28 mm, wide, low | All three strike; the powers meet in one point; flash; a shock ring opens in the hanging rain | white mess | 4-frame flash, then the ring as a clear shape |
| S6 | 277-324 | 2.0 | 35 mm, wide, the door in the back between the giants | Total silence. The giants are frozen mid-blow; the iron door opens, warm light falls in, three heads turn to it | stiff heads | eyes of light first, then head, then shoulder, 4 to 6 frames apart |
| S7 | 325-420 | 4.0 | 40 mm, behind the human | A muscular man in a soaked T-shirt stands with his back to us, tiny next to the giants. The door light throws his long shadow to their feet. Astra, Gemini and Claude kneel in turn: one knee down, both hands on the raised knee, head bowed to the ground | the key shot looks light | hips lead, knee lands with a shudder and a splash, the hands come to rest one after the other, the head bows last |
| S8 | 421-480 | 2.5 | 24 mm, high, slowly back | Three kneeling giants with bowed heads, one small figure. Rain falls down again. Black from frame 468 | flat wide shot | lit door as the only warm light, layers of fog |

What went from version 2.0: the foot close-up (S02B), Gemini splitting in two (S03B, S03C), the close-up of the clay finger (S04A), the ring in the sea with the whole ship from above (S05B), and the separate shot of turning heads (S06B, now in S6).

**Does it read with the sound off?** Who: three names, one second each, while the emblem faces the camera. What: one power per giant, one shot each (lift, turn back, build). Turning point: the flash, then stillness and the only warm light of the film. Meaning: the long shadow of the smallest figure reaches the three before they kneel. The test in phase 2 decides, not this paragraph.

### 3.2 The set

Units are metres, +Y runs along the ship, the sea is at +X. There is **one set and one file**, `film.blend`:

- Middle deck, 22 x 36 m, open to the sea on the right. The fight, the door and the kneeling all happen here.
- A passage 4.4 m wide between a container wall and the rail leads into it. S1 begins there, as in the reference.
- Bridge at the far end with lit windows, mast, red marker lamp and, at deck level, the iron door.

Shots are frame ranges of one timeline: a camera per shot bound to a timeline marker, and objects that a shot does not see switched off with keyframed `hide_render`. Both are tested in `scenes/test_farm.py`. Everything that hangs in the air (rain, spray, drops) carries `obj["air"] = True` for the breakdown.

**Fog.** `fog.use(scene, density, reach)` once in `build()`. `reach` is where the fog ends, about 45 m; a much larger value makes thin rain vanish in front of the sky. Its strength can be changed after the render: `finish.py --density 1.2`. It casts no shadows, so S6 and S7 also get one small real volume in front of the door (`bpy53.fog`, at most 6 x 8 x 5 m).

### 3.3 Fighters

All three are muscular: broad shoulders, narrow waist, thick chest, arms and thighs, small head. The muscles have to read in the silhouette, so nothing bulky may cover them. Each must also be recognisable as a black silhouette 120 pixels high. Test this before any material work.

| | Claude | Gemini | Astra | The human |
|---|---|---|---|---|
| Shape | widest, heavy round shoulders, chipped clay plates | tallest, lean and cut, long vertical shards, a seam down the middle | angular, sharply cut muscles, high collar of shards, long forearms | 1.82 m, muscular, wide back, always from behind |
| Material | fired clay, amber light deep in part of the cracks | clear and frosted glass, faint blue core | volcanic glass with sharp facets, stars inside the cracks | soaked dark T-shirt that clings to the muscles, work trousers, boots. No coat: it would hide them |
| Emblem | an open scroll | two mirrored crescents | a ring with a dot falling into it | none |
| Power | what he writes becomes real | turns time back: what flies at him returns | gravity | everyone stops |
| Moves | slow, from the shoulder | quick and exact, then perfectly still | floats a little, then lands hard | stands still |

Emblems are geometry, not a texture: 60 cm wide, cut 3 cm deep, glowing from inside. They must differ clearly from any company mark. Names appear in a plain free font for 24 frames: ASTRA at 97, GEMINI at 145, CLAUDE at 193.

The giants are made of separate rigid pieces that hang on bones. There is no skin to deform, the gaps show the inner light, and the look explains itself.

### 3.4 One clock for all effects

Every effect is a formula of a keyframed time value, never a simulation. Freezing is a flat curve, reversing is a falling curve, and any frame can be rendered alone on any machine.

| Clock | Drives | Frames 1-54 | 54-60 | 60-84 | 85-276 | 277-324 | 325-444 | 445-480 |
|---|---|---|---|---|---|---|---|---|
| `T_sea` | wave, spray, foam | runs | slows to zero | stands | stands | stands | stands | runs again, calm |
| `T_rain` | rain, drops | runs | slows to zero | stands | backwards at 0.4 | stands | stands | runs forward again |
| `T_debris` | containers, plates, shards | - | - | - | per shot, backwards in S3 | stands | sinks to the deck by 372 | - |

Kneeling takes 42 frames each and starts at 340 (Astra), 348 (Gemini) and 356 (Claude). From 398 nothing moves but breath and drips.

Drop position: `p0 + v0*T - 4.905*T*T` on the vertical axis. Set the clock through the node group input: `gn_input(modifier, 'T')`, then `.value` and `.keyframe_insert('value', frame=f)`.

### 3.5 Sound map

| Frames | Sound |
|---|---|
| 1-55 | wind, rain on steel, hull groan, wave roar rising |
| 56 | everything cuts to a low 40 Hz tone and one ringing drop |
| 85-132 | heavy glassy steps, rain sucked upward, metal straining |
| 133-180 | container whoosh, sudden stop, the same sound played backwards |
| 181-228 | a pen-like scratch with a warm hum, then steel plates slamming in rhythm |
| 229-276 | three tones clash, one short silence of 6 frames, then a deep boom |
| 277-324 | silence, only the door wheel and hinge |
| 325-420 | three knee impacts, each lower than the one before; still no rain |
| 421-480 | rain returns softly at frame 445, calm sea; one last wave falls in the dark after frame 468 |

## 4. Chats and tokens

The context limit is 400,000 tokens per chat. No phase is planned to go over 180,000.

| Chat | Phase | Token budget | Effort |
|---|---|---|---|
| 1 | 0: prove both bridges | 100k | High |
| 2 | 1: deck look, G1 | 180k | Extra |
| 3 | 2: animatic, G2 | 160k | Extra |
| 4 | 3A: the shared giant system and Claude | 180k | Extra |
| 5 | 3B: Astra and Gemini | 180k | Extra |
| 6 | 3C: the human, the line-up, G3 | 120k | High |
| 7 | 4: hard effects | 180k | High |
| 8, 9 | 5: finishing the shots | 160k each | High |
| 10 | 6: final render, G4 | 80k | High |
| 11 | 7: sound, edit, breakdown, G5, template | 180k | High |

- Every message sends the whole chat again, so a short chat is a cheap chat. Hand over at 200k at the latest.
- Optional safety net in the environment variables: `CLAUDE_CODE_AUTO_COMPACT_WINDOW=250000`.
- A picture costs about width x height / 750 tokens: a 960x540 still about 700, a 1920x1080 sheet about 2,800. Plan 25 to 30 pictures per chat.
- A handover is a push to `main` plus an updated `STATE.md`. The next chat must be able to start from these alone.
- If the Claude plan limit stops a chat, nothing is lost: finished work is in git, and a running GitHub or farm job finishes by itself.
- Use a subagent only to read something long and return one paragraph. Never run two chats on this repository at once.

## 5. Judging a picture

### 5.1 What the reference does

Compare every deck still with `ref/reference_final_version.jpg` on these points:

1. The wave is a dark teal shape against a lighter, textured, streaky sky. Not the reverse.
2. Most of the frame is dark. Bright areas are only lamps, their reflections, foam streaks and lightning.
3. Lamps are visible objects with a small bloom, and each one is reflected in the wet deck.
4. Container walls carry long vertical wet highlights.
5. Cables, stays, a mast, lifebuoys and pipes break up every clean surface.
6. When water hits, the frame fills with white mist and the lamps glow through it. The camera rolls with the hit.

Then measure: `python -m pipeline.levels still.png`. The targets come from four storm frames of the reference, brightness 0 to 255.

| | Reference | Our test of 2027-01-01 |
|---|---|---|
| Mean brightness | 44 to 61, lightning frame 86 | 75 |
| Pixels darker than 40 | about half | 30% |
| Pixels brighter than 160 | 1 to 4% | 7.5% |
| Sky next to the wave | 69 | 100 |
| The wave itself | 24, colour about (12, 27, 35) | 145 |

The last row is the biggest fault of the test: its wave is a white foam slope, six times too bright. It has to be dark teal water with foam only in streaks.

### 5.2 Checklist, 0 to 10 each

Silhouette and bevels. Muscles readable at a glance (characters). True scale. Uneven roughness. Contact with the ground (shadow, puddle, foam line). Every light has a visible reason. Deep blacks and soft highlights. Depth through air. Camera imperfection (focus, blur, grain, slight tilt). No repeated pattern. Readable in one second.

**Pass:** no item under 7 and an average of 8 or more, from Claude and from Gemini separately.

### 5.3 Using Gemini as the second pair of eyes

- The connection already works in the environment "Video": host `generativelanguage.googleapis.com`, key added by the network secret. Models: `gemini-3.8-flash`, then `gemini-3.5-flash-lite` if the limit is reached.
- Calibrate once: send `ref/reference_final_top_first_bottom.jpg` cut into its two halves, without saying which is which. If it does not clearly prefer the final version, do not trust its scores.
- Ask for the three weakest points with their place in the picture, no praise. Send one sheet per request, at most 8 requests per phase. `ref/` pictures may be sent to Gemini but never committed.
- Act on what you can see or measure yourself, or on what it repeats in a second answer.

### 5.4 Judging motion

Neither Claude nor Gemini sees motion well. Use a strip of 8 frames, 6 apart, and measure in Blender without rendering:

| Check | Limit |
|---|---|
| Foot on the ground moves | under 1 cm |
| Lowest point against the deck | between -2 and +1 cm |
| Giants or containers pass through each other | never |
| Camera to nearest surface | over 25 cm |
| Emblem visible in its caption shot | at least 90 px wide for 24 frames |
| Speed of a 5 m giant's hand | under 14 m/s, or it looks small |

## 6. Phases

Work in this order. Each phase ends with a commit on `main`, `STATE.md` and rows in `USAGE.csv`. The animatic now comes before the characters: it shows which parts of each body the camera ever sees, so no time goes into the rest.

### Phase 0. Prove both bridges (chat 1)

The user has made the public repository with a README and given the Claude GitHub app access to it.

1. Unpack the starter ZIP into the repository. `git status` must not list anything from `ref/`. Commit, `git push origin HEAD:main`. This push already starts the first GitHub job: three giants, three machines.
2. `bash pipeline/setup.sh`, `. ~/storm/bin/activate`, `python -m pipeline.worker jobs/next.json --quick`. Expect three figures on the sheet in under a minute. Note the number of cores.
3. `bash pipeline/send.sh` picks up the answer to that first push. Look at `/tmp/out/sheet.jpg`.
4. Render the same job here at full settings, `python -m pipeline.worker jobs/next.json`, and compare one frame: `python -m pipeline.levels /tmp/storm/first_light/*/0001.png /tmp/out/0001.png` must say "same picture".
5. Farm, when the user says the three secrets are in place: a `shell` job with `bash pipeline/farm.sh put jobs/farm_test.json`. Then tell the user: "New Job, ფაილი farm_test.blend, Cycles, GPU, კადრები 1-46, ბიჯი 15. მომწერე, რა ფასს აჩვენებს, და დააჭირე Submit". That is four frames.
6. When they say it is finished, one `shell` job: `bash pipeline/farm.sh list`, then `bash pipeline/farm.sh get farm_test <job>` with `"return": ["done/sheet.jpg"]`. Add `python -m pipeline.finish raw plain --air raw/farm_test.air.json --bloom 0 --grain 0 && python -m pipeline.worker jobs/farm_compare.json && python -m pipeline.finish /tmp/storm/farm_compare/* ours --bloom 0 --grain 0 && python -m pipeline.levels plain/0001.png ours/0001.png` to check that the farm draws the same picture as we do, distance channel included.
7. Write the real numbers into `STATE.md`: seconds per frame here and on GitHub, seconds and dollars per frame on the farm.

**Done when** a changed scene has come back from GitHub twice in a row, and the four farm frames match.

**If GitHub does not work** after 5 failed runs or 60k tokens: stop, write the exact error into `STATE.md`, ask the user one question. **If the farm does not work**, write why and go on to phase 1: the farm is needed only in phase 6, and section 2.5 has more routes.

### Phase 1. The deck (chat 2, gate G1)

First open the network, once: propose to the user a change of this environment that adds `api.polyhaven.com`, `dl.polyhaven.org`, `cdn.polyhaven.com` and `ambientcg.com` to the allowed domains and leaves everything else as it is. They only press accept. If a download is still refused, the error names the host: add it, or fetch the file with a `shell` job, which has open internet.

Build `scenes/set_deck.py`, `sky.py`, `sea.py` and `air.py` and one hero still from S1. Look at `scenes/test_hero.py` first: it shows deck, wave, rain and fog working together. Go in this order and do not skip ahead:

1. **Composition** in plain grey: camera, wave shape, wall, rail, bridge in the distance. No fog.
2. **Light** on grey: cloudy sky from an HDRI, warm lamps, one cold back light, lightning.
3. **Surfaces**: scanned metal, rust and paint; puddles as a roughness mask; streaks running down the walls.
4. **Small things**: cables, lifebuoys, pipes, welds, bolts, mast, red lamp. At least 12 kinds.
5. **Water and air**: dark teal wave with foam streaks, spray, rain, mist, water sheet on the deck.
6. **Lens**: focus and slight tilt in the camera; bloom and grain only in `pipeline/finish.py`, never in the scene.

Textures, HDRIs and models come from Poly Haven (CC0; every API request needs a `User-Agent` header) and ambientCG (CC0). Search by tags, take 2K JPG maps, and 4K only for what comes within 3 m of the camera. Commit only what the film uses into `assets/`, at most 250 MB in total and 90 MB per file, with a row in `docs/ASSETS.md`.

Start values that worked: `fog.use(scene, .0055, 45)`, sky strength 0.22, lamps 800 W at (1.0, 0.56, 0.24), puddle roughness 0.04 to 0.5.

**Done when** the still passes section 5, numbers included. **Gate G1:** show one 1920x804 still with its bars, 128 samples. After the yes, write the light, mist and colour values to `look.json`; later shots may only read them.

### Phase 2. The animatic (chat 3, gate G2)

All 8 shots with final cameras and timing at 480x202, 8 samples, no fog, with the test bodies from `pipeline/giant.py` in plain grey, amber and blue. On twos it is 240 frames: about 12 minutes on this machine, a few minutes on GitHub with `"clip": true`.

- Animate by moving foot and hand targets and by `giant.aim()`. Never key leg bones.
- Weight for a 5 m body: hips start first, 6 to 10 frames of anticipation, contact in 2 frames, 12 to 20 frames to settle. The deck, puddles and cables react to every contact.
- Add temporary sound from section 3.5. Timing is judged with sound.
- Write `pipeline/checks.py` with the limits from section 5.4 and run it on every shot.

**Test with a stranger's eyes:** give Gemini 8 pictures, one per shot, without the story, and ask what happens. If it misses who fights whom or why they kneel, fix the picture, not the explanation.

**Gate G2:** the 20-second grey film with sound. After the yes, frame ranges are locked. Write down for each shot which parts of each giant come closer than 6 m to the camera: only these need fine detail.

### Phase 3. The fighters (chats 4 to 6, gate G3)

Order for each: silhouette, armour pieces, material, emblem, hero still in the G1 light, then two poses (attack and kneel). The first chat builds the system all three share: rig, plates that hang on bones, inner light in the gaps.

- Start from `giant.build()`: it already gives the muscular body. `body.MUSCULAR` holds one weight per muscle group and `BULK` the thickness of each part; change these to tell the three apart, for example Gemini leaner and taller, Claude wider.
- **Real scans make the surface.** Take scanned CC0 rock and clay textures and a few scanned rocks (Poly Haven). Use their height maps as real displacement on the muscles, and put separate plates only on shoulders, forearms, shins and the collar. Plates follow the muscle groups; if a fighter stops looking muscular in silhouette, take plates off. Made-up noise never looks like stone.
- When a fighter is finished, apply all modifiers and save it as `assets/giants/<name>.blend`. Loading it takes a fraction of a second and it still walks and kneels; this was tested. Rebuilding it for every frame would waste farm credit.
- **Clay:** cracks need depth and uneven width, and only part of them glow. Even glowing lines look like neon.
- **Glass:** it is visible only against something. Put a lighter shape behind it, use thick edges, 20 to 30% frosted areas, bubbles and inner cracks, and keep the core weaker than in the test. Blender 5.3 can split light into colours: Principled BSDF, `Transmission Dispersion Scale` about 0.3.
- **Obsidian:** it needs large soft reflections and a rim light from the G1 sky. Stars are small lights inside the cracks.
- **The kneeling pose** is fixed by the user: right knee down, both hands on the raised left knee with the right hand on top, palms down, head bowed to the ground. It is `giant.kneel(a, giant.legs_ik(a), start, end, giant.arms_ik(a))`. Let the fingers curl over the kneecap and check from two sides that hands and knee touch and do not pass through each other.
- **Main character:** start from `pipeline/human.py`. Still to do: short wet hair, a cleaner neckline, looser trousers with real folds, proper boots, water drops on skin and cloth. The warm door light has to catch the shoulders and the back, because that is where the muscles show. The face is never in frame.

**Gate G3:** one line-up picture and one hero still for each. After the yes, one price check on the farm: the heaviest frame of S7 with all three giants, rain and the small fog at the door. It shows now, and not at the end, whether section 7 holds.

### Phase 4. The hard effects (chat 7)

Four short clips at 960x402, 32 samples, `"clip": true`, before any shot is finished:

| Test | Question | If the answer is no after 3 rounds |
|---|---|---|
| E1 freeze (S1) | does time stop, or does the video pause? | freeze later, add moving light and breath |
| E2 clash (S5) | is the ring in the rain clear in one second? | cut away on the flash, show the ring already open |
| E3 kneel (S7) | does it feel like tons? | lower camera, slower landing, more water |
| E4 plates (S4) | do the plates obey the line? | fewer, larger plates |

The rule for all four: simplify the effect and keep the quality.

### Phase 5. Finishing the shots (chats 8 and 9)

In this order, so that the film survives if time or credit runs out: S7, S1, S8, S6, S2, S4, S3, S5.

For each shot: three stills at 1920x804 and 128 samples (first, middle, last frame), two of them here and the last round on GitHub, one motion strip, the numeric checks, at most three rounds, then write the commit number into the shot table of `STATE.md`. A locked shot changes only if the user asks.

### Phase 6. Final render (chat 10, gate G4)

1. **Preflight:** every shot locked; `pack.py` writes `film.blend` without complaint; it is under 500 MB and opens in under 10 seconds, because the farm charges for loading; 24 frames in a row from S1 and S7 at 960x402 for the flicker test.
2. **Gate G4:** tell the user the expected price and time from the price check and wait for "დაიწყე".
3. **Upload** with one `shell` job: `farm.sh put jobs/film.json`. The user fills one form: `film.blend`, frames 1-480, step 1. Only if the price check left less than $5 of room, split it and send the key scenes first: 325-480, then 1-324.
4. **Download the same day** with `farm.sh get film <job>`. The raw frames go to the release `raw`, so fog, bloom, colour and grain can be changed later without a new render. A frame is about 2.5 MB, the film about 1.2 GB.
5. **Check** by script: 480 files, right size, no black or repeated frames, no brightness jump over 6% except in the listed lightning and flash frames, no single bright pixels. Then look at one sheet per shot.
6. **Repair** only the broken frames: on GitHub with twice the samples, then compare with their neighbours; if the difference shows, one more small farm form.

Settings: 256 samples with noise threshold 0.02, OpenImageDenoise with albedo and normal, light tree on, 8 bounces, no caustics, indirect clamp 6, motion blur 0.5, EXR half float DWAA with the distance in alpha, compositing on.

One shot is always rendered by one route. A farm frame between GitHub frames can flicker.

### Phase 7. Sound, edit, breakdown, delivery (chat 11, gate G5)

- Make wind, rain, rumble, hums, impacts and reversed sounds in Python. Take thunder and wave impact only from CC0 or public-domain sources that need no account, and log them. If none fits, make them from filtered noise as well.
- Sync by frame number. Gemini listens for harsh, missing or too loud sounds; it does not judge sync.
- Loudness -14 LUFS, peak under -1 dBTP. Grain and captions come last. Grain also hides the bands that a dark sky gets after compression.
- Assemble in a `shell` job with `pipeline/master.sh`: a 10-bit master and a delivery MP4, both to the release `film`. A branch refuses files over 100 MB; a release takes up to 2 GB each.
- Watch the MP4 at phone brightness. If the dark scenes vanish, lift the shadows in `finish.py` and assemble again; no new render is needed.

**Breakdown.** `python -m pipeline.breakdown jobs/hero.json <frame> out/breakdown` for frame 70 (the frozen wave) and frame 410 (all three on their knees). The frozen moments are chosen on purpose: one frame is enough, a moving breakdown would cost 72 frames or more per layer.

| Layer | How it is made | Measured at 960x402, 2 cores |
|---|---|---|
| 1 mesh | wireframe material on everything, dense meshes thinned | 23 s |
| 2 clay | one grey material, 16 samples | 8 s |
| 3 colour | Cycles passes Diffuse Color, Transmission Color, Emission | layers 3 to 5 together 36 s |
| 4 light and shadow | Diffuse Direct + Indirect | |
| 5 reflections and glass | the full picture without air | |
| 6 fog, rain, spray | the film frame with fog | 57 s |
| 7 final | bloom, AgX, grain | 1 s |

Two frames cost about as much as 4 to 5 film frames, under 1% of the film. The passes add no render time, but a file with them is about fifteen times larger, so the farm never renders them.

**Gate G5:** the finished film and the breakdown clip.

**Then the template.** Run `bash pipeline/new_film.sh ../next-film "NAME"` and check that its first test renders. Offer to save the process as a skill: now it is proven, with real times and prices in it. Update the plan in Google Docs and 00_INDEX, and tell the user they may switch the repository to private.

## 7. Credit and machine time

| Where | Budget | Limit |
|---|---|---|
| Farm credit | test and price check $1, final $15, the rest for repairs and the next film | $25, no card, so nothing can be charged; at zero the job pauses and finished frames stay |
| GitHub | 10 machine-hours for the whole film | our own ceiling, logged in `USAGE.csv` |

An RTX 5090 hour costs $5.17, so $15 is 2.9 hours: **21 seconds per frame, loading included.** Version 2.0 had 17. The real number comes from phase 0 and from the price check after G3.

Render work against version 2.0: 480 frames instead of 720, and a frame without a fog volume takes about 0.4 of the time; with the small real fog in S6 and S7 the whole film is about 0.3. The bars take off another quarter of the pixels.

If frames cost more, go down this list and stop as soon as it fits: 192 samples, then 128; simpler geometry far from the camera; the small real fog out of S6. Width stays 1920.

## 8. Problems and ready answers

### 8.1 Start and access

| Sign | Cause | Answer |
|---|---|---|
| any page asks for a card | policy changed or paid plan | close it; next route in section 2.5 |
| Claude Code cannot open the repository | it is empty, or the app has no access | the user adds a README; github.com/apps/claude, Configure, choose the repository |
| push rejected because of `.github/workflows` | the app may not change workflow files | ask the user once to create that one file on github.com and give them the full text; after that the file never changes, all logic is in `pipeline/` |
| the new chat does not see the last work | it stayed on a `claude/...` branch | `git push origin HEAD:main` in every session |
| a tag push is refused | the proxy accepts branches only | write the commit number into `STATE.md` |
| the ZIP cannot be read from Drive | connector is off in Claude Code | ask the user to attach the ZIP to the chat |
| `403` on a download | the host is not allowed here | the environment change from phase 1, or a `shell` job |
| `import bpy` fails | wrong Python or bare Linux | `bash pipeline/setup.sh`; bpy 5.3.1 needs Python 3.13 exactly |

### 8.2 Claude Code's machine

| Sign | Cause | Answer |
|---|---|---|
| a render vanished | the turn ended and the machine paused | never end a turn with work running; send it to GitHub |
| a command is cut at 10 minutes | limit of one command | split the frames, or GitHub |
| files are gone | the machine was replaced | everything that matters is on `main`; setup takes a minute |
| out of memory | too many 4K maps or faces | 2K maps, instances, `peak_ram_mb` in the report stays under 12,000 |
| two cores instead of four | other machine type | times double; send more to GitHub |

### 8.3 GitHub

| Sign | Cause | Answer |
|---|---|---|
| no run starts | `jobs/next.json` did not change, or Actions are off | change `id`; the user checks Settings, Actions, General |
| runs are slow or minutes are counted | the repository is private: 2 cores, 2,000 minutes a month | the user switches it to public |
| the 10 machine-hours are used up | too many rounds there | stills on Claude Code's machine; tell the user |
| branch `out` is not written, 403 | read-only token | the user sets Settings, Actions, General, Workflow permissions to "Read and write" |
| "refused: about N machine-minutes" | the job is bigger than `max_min` | check `est_s`; raise `max_min` only on purpose |
| some frames are missing | one machine failed | `report.json` lists them; send only those |
| a machine stops after 5 h 40 min | time limit of the job | fewer frames per machine |
| a second job waits or disappears | only one job runs, one waits | send one, wait for its answer |
| Blender does not install | PyPI or network trouble | change `id` and send again; single pictures meanwhile here |
| GitHub warns or switches Actions off | load too high for its rules | stop at once, no second account; go on here and on the farm; the user can write to GitHub support |

### 8.4 The farm

| Sign | Cause | Answer |
|---|---|---|
| no confirmation mail | spam folder, or a slow server | wait 10 minutes, then another address of the user |
| no credit, no GPU or no storage key on a free account | rules changed | without a key: the user uploads the two files in the browser; without GPU or credit: next route |
| "secret ... is missing" or Access Denied | wrong name, or a space was copied | the three names are `SRF_KEY_ID`, `SRF_SECRET`, `SRF_DIR`; the user pastes them again |
| the file is not in the New Job list | page not refreshed, or a ZIP was uploaded | reload; the farm reads only an unpacked `.blend` |
| the scene check fails | outside file or script | `pack.py` names it; fix the scene, never the check |
| pink surfaces | a texture is missing | the same |
| the picture differs from ours | samples or colour overridden in the form | leave sampling, resolution and output as the file says; compare again |
| "the distance channel is missing" | compositing was switched off in the form, or the output was changed to RGB | send the job again with both as the file says; until then the frames can be finished without fog |
| each frame is dear | loading time | smaller file: applied modifiers, 2K maps, instances; ask for more frames per machine if the form offers it |
| the credit ends in the middle | price was higher | the job pauses, frames stay; finish the other shots by the next route in 2.5 |
| wrong range was submitted | typing error | cancel at once, unused credit stays |
| results are gone | the farm deletes them after 14 days | download the same day; the release `raw` keeps them |

### 8.5 Picture

| Sign | Cause | Answer |
|---|---|---|
| toy look | sharp edges, one roughness, wrong scale | bevel everything, scanned maps, real metres, camera at human height |
| grey, washed-out frame | too much fog or sky light | sky strength down first, then `finish.py --density` |
| fog glows where no lamp is seen | an invisible helper lamp lights the air | `lamp["no_fog"] = True` |
| thin rain vanishes in front of the sky | `reach` is much larger than the depth of the scene | 45 m, or the distance to the last visible object |
| no light shaft from the door | the added fog casts no shadows | the small real volume, only in S6 and S7 |
| fog too thin behind Gemini's glass | the distance is measured to the glass, not through it | expected and slight; more frosted areas if it shows |
| glowing square in the real fog | a lamp stands inside the box | move it outside; set `visible_camera = False` |
| wave looks like plastic | no foam, smooth surface | foam streaks along the flow, three sizes of detail, spray at the lip |
| wave looks small | large drops, fast motion | drops under 4 cm, slower fall, mist at its foot |
| rain disappears or smears | the denoiser eats thin streaks | more samples on that shot, longer streaks lit from behind, or a separate rain layer without denoising |
| white dots | tiny bright reflections | indirect clamp 4 to 6, no caustics, larger lamp radius |
| boiling or flicker | noise changes from frame to frame | more samples first; check 24 frames before any long render |
| glass is noisy or black | too few bounces | 10 transmission bounces; measured, they cost almost nothing |
| giants look like people in rubber suits | smooth surface, soft gaps, large head | scanned surface with real displacement, sharper cuts between the muscles, smaller head |
| a frame differs when rendered alone and in a row | old data kept in memory | turn off `use_persistent_data` for that shot |
| bands in the dark sky | 8-bit video of a smooth dark gradient | grain before encoding, 10-bit master, lower CRF |
| white wave | foam everywhere | foam only in streaks; the wave patch must measure about 24 |

### 8.6 Animation

| Sign | Cause | Answer |
|---|---|---|
| arms in a T-pose or twisted | guessed Euler angles; left and right bones roll differently | use `giant.aim()` with a direction |
| knee bends sideways | pole target in the wrong place | keep the knee target 1.2 m in front |
| feet slide | leg bones were keyed | key foot targets only |
| motion is floaty | equal spacing | faster contact, longer settle, the deck reacts |
| no motion blur, or a wrong one | geometry changed in a handler | use bones, object keys or a node clock only |
| the same frame differs between two machines | random numbers without a seed, or a Python `set` of Blender objects, whose order changes from run to run | fixed seed per object; lists or dicts in index order. After every change in geometry code render one frame in two separate runs: `levels` must say 0.00 |
| hands float above the knee or sink into it | other proportions | the resting points in `kneel()` are offsets from the raised knee: change `dx` and `dz` |

### 8.7 Working process

| Sign | Cause | Answer |
|---|---|---|
| same picture after three rounds | small tweaks to a wrong base | stop, list three different approaches, try the boldest at low quality |
| a good look is suddenly lost | shared file changed | return to the commit number in `STATE.md`; `look.json` is frozen after G1, `assets/giants` after G3 |
| context fills up fast | logs, big files, many pictures | section 4 rules; hand over early |
| the new chat repeats old work | thin `STATE.md` | write what was tried and why it was dropped |
| scores rise but the picture is not better | judging your own work | compare side by side with the reference and with the previous round |
| the user says "არ მომწონს" | unclear target | show two clearly different versions and ask one question |
| the Claude plan limit is reached | long chats | everything is pushed; continue when the limit resets, with a fresh chat |
| the user is away for weeks | exams, work | nothing expires: the code is on `main`, the farm credit has no end date |

## 9. Blender 5.3.1 differences

Most Blender code on the web fails here. Checked by running it on 2027-01-01.

| Old way | In 5.3.1 |
|---|---|
| `action.fcurves` | removed; use `bpy53.fcurves(obj)` |
| `modifier["Socket_1"] = 5` | error; use `bpy53.gn_input(mod, "name").value` |
| `scene.node_tree`, Composite node | removed; `scene.compositing_node_group` with a Group Output node |
| `CompositorNodeMixRGB`, `CompositorNodeTexture` | removed; use `ShaderNodeMix` |
| `ShaderNodeTexMusgrave` | removed; Noise texture |
| `mesh.use_auto_smooth` | removed; `bpy.ops.object.shade_auto_smooth()` |
| look `"High Contrast"` | `"AgX - High Contrast"`, and so on |
| sky type `NISHITA` | `SINGLE_SCATTERING` or `MULTIPLE_SCATTERING` |
| Glare settings as node properties | they are inputs: `node.inputs["Strength"]` |
| Cell Fracture add-on | not included; cut pieces with your own Voronoi code |
| `file_format = "FFMPEG"` | set `media_type = "VIDEO"` first; better to use ffmpeg itself |
| default samples 4096, denoising on the CPU | set both every time (`bpy53.quality`, `use_device`) |
| EEVEE without a GPU | runs, but a 96x54 frame took 52 s |
| glass that splits light needed three shaders | Principled BSDF has `Transmission Dispersion Scale` and `Transmission Dispersion Abbe Number` |
| compositor inside the scene | also works alone on EXR files, without rendering 3D: `pipeline/finish.py` |
| path guiding (`use_guiding`) | leave it off: we test on processors and finish on a graphics card, and both must draw the same picture |

## 10. What to cut first

Most cuts are already made. If time or credit still runs short: S3 loses the flying pieces and keeps only stop and return; S5 becomes the flash alone, 24 frames; S6 joins the start of S7. S1, S4, S7 and S8 always stay: they carry the beginning, Claude's power, the kneeling and the last picture.

## 11. Sources

Checked between 2026-12-31 and 2027-01-01.

- Claude Code cloud machines, network, limits: https://code.claude.com/docs/en/cloud-environments.md
- Claude Code in the cloud, branches, compaction: https://code.claude.com/docs/en/claude-code-on-the-web.md
- GitHub machines, free and unlimited for public repositories: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
- GitHub Actions concurrency and time limits: https://docs.github.com/en/actions/reference/usage-limits-billing-and-administration
- GitHub Actions terms: https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features
- What is installed on GitHub's Ubuntu machine: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md
- Super Renders Farm, Blender 5.3, prices: https://superrendersfarm.com/blender-render-farm
- Its credit and what happens at zero: https://superrendersfarm.com/docs/pricing-and-credits
- No card at sign-up: https://superrendersfarm.com/article/what-is-a-cloud-render-farm
- What can be scripted there: https://superrendersfarm.com/article/render-farm-upload-automation-python-2026
- GarageFarm trial: https://garagefarm.net/en/blender-render-farm
- SheepIt, Blender 5.3: https://www.sheepit-renderfarm.com/news/1794399731
- SheepIt, points, pause and 8 GB of RAM: https://sandbox.sheepit-renderfarm.com/faq
- blender.farm, free credits only from one's own computer: https://www.blender.farm/faq
- SheepIt limits: https://www.blender.farm/blog/free-blender-render-farm and https://radarrender.com/rate-and-review-sheepit/
- Modal needs a payment method: https://modal.com/docs/guide/billing
- Kaggle Acceptable Use Policy (read 2026-12-31): https://www.kaggle.com/aup
- MakeHuman body, CC0: https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md
- MakeHuman muscle shapes, CC0: https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.ASSETS.md
- Poly Haven API: https://github.com/Poly-Haven/Public-API
