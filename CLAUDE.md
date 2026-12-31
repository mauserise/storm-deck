# STORM DECK: rules for every session

<!-- film -->
20-second photorealistic Blender film, 8 shots, one set, picture 1920x804 with cinema bars up to 1920x1080: three muscular AI giants fight on a storm-hit cargo ship, then kneel before a muscular man of ordinary height: one knee down, both hands on the raised knee, heads bowed.
Each giant wears our own emblem (plan, section 3.3), never a real company logo or mascot.
<!-- end film -->
Full plan: `docs/PLAN.md`. Current position: `STATE.md`.

## Start of a session
1. Read `STATE.md`. It names the phase and the next action.
2. Read only that phase in the plan: `grep -n "^## \|^### " docs/PLAN.md`, then the line range. Never print the whole plan.
3. `bash pipeline/setup.sh`, then `. ~/storm/bin/activate`. Under a minute.
4. Say in one Georgian sentence what you will do now, then do it.

## The user
- Answer in Georgian, short and plain. Code, comments and commits are in English.
- Ask only with AskUserQuestion, and put everything needed inside the question itself.
- "კაია" means "fine", not "perfect": still name the weakest point and fix it if the fix is small.
- Never ask them to install a program or to carry files between sites by hand.
- Gates G1 to G5 need their yes. Between gates, work without asking.

## Money and accounts
- No payment card, anywhere, ever. If a page asks for one, stop and take the next route in plan section 2.5.
- One account per service. Never a second one for more free credit.
- Keys live only in GitHub Actions secrets and in the environment's network secrets. Never ask for a key, token or password in chat.

## This repository is public
- Never commit `ref/`, keys, or anything personal. `ref/` missing? Take it from the starter ZIP in the user's Drive folder "STORM DECK (Blender)".
- Work goes to `main`: `git push origin HEAD:main`. The next chat starts from there. Tags cannot be pushed from this machine.

## Tokens (context limit 400,000)
- One phase = one chat, sometimes less. At 150k finish the current item, at 200k hand over and stop.
- Logs go to a file; print the last 25 lines. Look at one contact sheet per round, not at single frames.
- Edit files by small diffs. Do not re-read a file you just wrote.
- Never leave a render running and end the turn: this machine pauses. Long work goes to GitHub.

## Never
- Modal, Colab, Kaggle, Google Flow or any AI video generator. Plan section 1.1 says why.
- Real company logos or mascots.
- Fluid simulation, frame-change handlers, script drivers, or anything whose frame N needs frame N-1. The farm cannot run them.
- EEVEE on these machines; there is no GPU.
- Lowering the width of 1920 to save time. Simplify the scene instead.
- A real fog volume over the whole scene: `fog.use(scene)` does the same in under half the time. Real fog only in a small box where a shadow must show in the air.
- A full-film render on GitHub, more than 10 machines at once, or more than 10 machine-hours per film.
- Deleting anything in Google Drive, or touching files that are not part of this project.

## The loop
Edit `scenes/` -> `python -m pipeline.worker job.json --quick` -> one still at 960x402, 32 samples, here -> `python -m pipeline.levels still.png` -> verdict in `STATE.md` -> next change. Change one thing per round. More than about 6 frames: `jobs/next.json`, commit, `bash pipeline/send.sh`.

## End of a session
Commit, push to `main`, update `STATE.md` (phase, next action, open problems, approvals, machine-minutes, farm credit), then tell the user in Georgian: what is done, what is next, and the line to paste into a new chat.
