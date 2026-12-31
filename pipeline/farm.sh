#!/usr/bin/env bash
# The render farm's storage. Runs only inside a `shell` job on GitHub, where the three secrets are.
#   farm.sh put jobs/farm_test.json [more.json]   pack each job into farm/<id>.blend, open it with scripts off, upload it
#   farm.sh list                                  jobs that have results on the farm, with the number of files
#   farm.sh get farm_test 7781 [7782 ...]         download the results of that .blend, keep the raw frames in the release "raw", finish them into done/
set -euo pipefail
: "${AWS_ACCESS_KEY_ID:?GitHub secret SRF_KEY_ID is missing}" "${AWS_SECRET_ACCESS_KEY:?GitHub secret SRF_SECRET is missing}" "${SRF_DIR:?GitHub secret SRF_DIR is missing}"
SRF_DIR=$(echo "$SRF_DIR" | tr -d '[:space:]'); ROOT="s3://${SRF_DIR#s3://}"; ROOT="${ROOT%/}"; WHAT=$1; shift
case "$WHAT" in
  put)
    for j in "$@"; do
      read -r ID FIRST < <(python -c "import json,sys; from pipeline import worker; d=json.load(open(sys.argv[1])); print(d['id'], worker.frames_of(d)[0])" "$j")
      python -m pipeline.pack "$j" "farm/$ID.blend"; python -m pipeline.pack --test "farm/$ID.blend" "$FIRST"
    done
    aws s3 sync farm "$ROOT/storm_deck/" --exclude "*" --include "*.blend" --include "*.air.json" --no-progress; aws s3 ls "$ROOT/storm_deck/" ;;
  list)
    for j in $(aws s3 ls "$ROOT/SuperRendersOutput/" | awk '{print $2}' | tr -d / | sort -V); do echo "$j: $(aws s3 ls --recursive "$ROOT/SuperRendersOutput/$j/" | wc -l) files"; done ;;
  get)
    ID=$1; shift; mkdir -p raw; aws s3 cp "$ROOT/storm_deck/$ID.air.json" "raw/$ID.air.json" --only-show-errors      # camera and lamps for the fog
    for j in "$@"; do
      aws s3 sync "$ROOT/SuperRendersOutput/$j/" "raw/$j" --only-show-errors; tar -cf "raw_$j.tar" -C raw "$j" "$ID.air.json"
      if [ -n "${GH_TOKEN:-}" ]; then
        gh release view raw > /dev/null 2>&1 || gh release create raw -t raw -n "Raw frames, kept so that the look can be changed later."
        gh release upload raw "raw_$j.tar" --clobber
      fi
    done
    python -m pipeline.finish raw done --air "raw/$ID.air.json"
    python -c "import pathlib; from pipeline import worker; f=sorted(pathlib.Path('done').glob('*.png')); worker.sheet(f[::max(1, len(f)//9)][:9], 'done/sheet.jpg'); print(len(f), 'finished frames')" ;;
esac
