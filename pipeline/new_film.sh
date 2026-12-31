#!/usr/bin/env bash
# Start the next film from this one: copies everything that is not about this story.   bash pipeline/new_film.sh ../next-film "NEXT FILM"
set -euo pipefail
DST=$1; NAME=${2:-NEW FILM}; test ! -e "$DST" || { echo "$DST already exists"; exit 1; }
mkdir -p "$DST/scenes" "$DST/jobs" "$DST/docs"
cp -r .github .gitignore pipeline assets "$DST/"; rm -rf "$DST/assets/giants" "$DST"/pipeline/__pycache__; cp docs/ASSETS.md "$DST/docs/"
cp scenes/__init__.py scenes/looks.py scenes/test_trio.py scenes/test_farm.py "$DST/scenes/"; cp jobs/*.json "$DST/jobs/"; echo "date,job,where,frames,s_per_frame,machine_minutes,farm_credit_usd,note" > "$DST/USAGE.csv"
sed -e "s/^# STORM DECK/# $NAME/" -e '/^<!-- film -->/,/^<!-- end film -->/c\FILL IN: length, story, characters, what must never change.' CLAUDE.md > "$DST/CLAUDE.md"
printf '# STATE\n\nphase: 0\nnext_action: write docs/PLAN.md: story, shot list with frame numbers, one set if possible, gates\nfinal_render_route: see the numbers of the last film below\n\n## Numbers from the last film\n%s\n' "$(sed -n '/^## Measured/,/^## Approvals/p' STATE.md | grep '^|' || true)" > "$DST/STATE.md"
printf '# %s\n\nA film written as code. `docs/PLAN.md` is the plan, `pipeline/` renders, checks and finishes, `scenes/` is the film.\n' "$NAME" > "$DST/README.md"
echo "ready: $DST. Test it with: cd $DST && python -m pipeline.worker jobs/next.json --quick"
