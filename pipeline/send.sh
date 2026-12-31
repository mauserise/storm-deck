#!/usr/bin/env bash
# Send jobs/next.json to GitHub's machines and wait for the answer, at most 9.5 minutes per call.
# Run it again to go on waiting: it recognises its own job by the checksum of the job file and never starts it twice.
# Exit code: 0 = pictures are in /tmp/out, 1 = the job failed (read the report it prints), 3 = still running.
set -uo pipefail
JOB=$(sha1sum < jobs/next.json | cut -c1-40)
git push -q origin HEAD:main || { echo "push was refused: commit first, or run: git pull --rebase origin main"; exit 1; }
for _ in $(seq "${TRIES:-28}"); do
  if git fetch -q origin out 2>/dev/null && git show FETCH_HEAD:STATUS 2>/dev/null | grep -q "$JOB"; then
    rm -rf /tmp/out; mkdir -p /tmp/out; git archive FETCH_HEAD | tar -x -C /tmp/out
    cat /tmp/out/STATUS; head -c 1800 /tmp/out/report.json; echo; ls -la /tmp/out | tail -n +4
    grep -q ^success /tmp/out/STATUS; exit $?
  fi
  sleep "${PAUSE:-20}"
done
echo "still running. Runs: gh api 'repos/{owner}/{repo}/actions/runs?per_page=3' --jq '.workflow_runs[]|[.status,.conclusion,.html_url]|@tsv'"; exit 3
