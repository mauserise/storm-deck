"""GitHub side of the bridge. Called only by .github/workflows/render.yml, but every step also runs on any computer.
plan    -> how many machines, or a refusal if the job is too big
part    -> one machine renders its frames
shell   -> one command with open internet (downloads, S3 copies, ffmpeg)
collect -> one sheet, one clip, one report for the chat to look at"""
import json, math, os, pathlib, re, shutil, subprocess, sys
from pipeline import worker

MAX_PARTS, DEFAULT_MAX_MIN = 10, 120                    # machines at once; machine-minutes a job may use without saying so

def plan(job):
    kind = job.get('kind', 'render')
    if kind == 'shell':
        return dict(kind=kind, parts='[0]', n=1)
    frames = worker.frames_of(job); minutes = len(frames) * job.get('est_s', 120) / 60
    if minutes > job.get('max_min', DEFAULT_MAX_MIN):
        raise SystemExit(f"refused: about {minutes:.0f} machine-minutes is over max_min={job.get('max_min', DEFAULT_MAX_MIN)}")
    n = min(job.get('parts') or math.ceil(len(frames) / 4), MAX_PARTS, len(frames))
    n = math.ceil(len(frames) / math.ceil(len(frames) / n))          # no empty machines
    return dict(kind=kind, parts=json.dumps(list(range(n))), n=n)

def part(job, k, n):
    out = pathlib.Path('part'); out.mkdir(exist_ok=True)
    try:
        rep = worker.run(job, out, worker.part_of(worker.frames_of(job), k, n))
    except Exception as e:
        rep = dict(error=f'{type(e).__name__}: {e}'[:800])
    if job.get('pngs') and 'error' not in rep:                       # the finished look too: bloom, lens, grain, bars. Raw frames cannot be fetched from Claude Code's machine
        from pipeline import finish
        finish.finish(out, 'finished')
        for f in pathlib.Path('finished').glob('*.png'):
            shutil.copy(f, out / f'done_{f.name}')
    (out / f'report_{k}.json').write_text(json.dumps(rep))
    if not (job.get('keep_exr') or job.get('release')):
        for f in [*out.glob('*.exr'), *out.glob('*.air.json')]:
            f.unlink()
    if 'error' in rep:
        raise SystemExit(rep['error'])

def hide(text):
    """The report goes to a public branch, where GitHub masks nothing: take out the keys, the farm folder and AWS account names."""
    secret = {os.environ.get(k, '').strip() for k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'GH_TOKEN', 'SRF_DIR')}
    folder = ''.join(os.environ.get('SRF_DIR', '').split()).removeprefix('s3://').strip('/')
    secret |= {folder, *(x for x in folder.split('/') if len(x) > 3)}
    for x in sorted(filter(None, secret), key=len, reverse=True):
        text = text.replace(x, '***')
    return re.sub(r'arn:aws\S+', '***', text)

def shell(job):
    out = pathlib.Path('part'); out.mkdir(exist_ok=True)
    r = subprocess.run(['bash', '-eo', 'pipefail', '-c', job['cmd']], capture_output=True, text=True)
    (out / 'report_0.json').write_text(json.dumps(dict(exit=r.returncode, output=hide(r.stdout + r.stderr)[-6000:])))
    for f in job.get('return', []):                                  # small files the chat must see, under 90 MB each
        shutil.copy(f, out)
    raise SystemExit(r.returncode)

def store(parts, job):
    """Raw frames go to a release: artifacts vanish after a day, and files on a branch may not exceed 100 MB."""
    tag, tar = job['release'], f"raw_{job['id']}.tar"
    subprocess.run(['bash', '-ec', f'tar -cf {tar} -C {parts} $(cd {parts} && ls *.exr *.air.json); gh release view {tag} > /dev/null 2>&1 || gh release create {tag} -t {tag} -n "Raw frames."; gh release upload {tag} {tar} --clobber'], check=True)

def collect(job, parts='parts', out='out_local'):
    parts, out = pathlib.Path(parts), pathlib.Path(out); out.mkdir(exist_ok=True); parts.mkdir(exist_ok=True)
    reps = [json.loads(p.read_text()) for p in sorted(parts.glob('report_*.json'))]
    rep = dict(job=job['id'], machines=len(reps), errors=[r['error'] for r in reps if 'error' in r])
    if job.get('kind', 'render') == 'shell':
        rep.update(reps[0] if reps else dict(exit=1, output='no report'))
        for f in parts.iterdir():
            if not f.name.startswith('report_'):
                shutil.copy(f, out)
    else:
        want = worker.frames_of(job); have = [f for f in want if (parts / f'{f:04d}.png').exists()]
        times = [t for r in reps for _, t in r.get('frames', [])]
        rep.update(frames=len(have), missing=[f for f in want if f not in have][:50], s_per_frame=round(sum(times) / max(1, len(times)), 1),
                   machine_minutes=round(sum(r.get('total_s', 0) for r in reps) / 60, 1), cores=[r.get('cores') for r in reps][:1], take=[r.get('take') for r in reps][:1])
        if have:
            k = max(1, len(have) // job.get('sheet', 9))
            worker.sheet([parts / f'{f:04d}.png' for f in have[::k][:job.get('sheet', 9)]], out / 'sheet.jpg', job.get('cols', 3))
        if job.get('pngs'):                                          # full-size frames for close inspection; only for a few
            for f in have[:6]:
                for name in (f'{f:04d}.png', f'done_{f:04d}.png'):
                    if (parts / name).exists():
                        shutil.copy(parts / name, out)
        if job.get('release') and have:
            store(parts, job)
        if job.get('clip') and not rep['missing']:
            hold = [b - a for a, b in zip(have, have[1:])] or [1]; hold.append(hold[-1])         # frames on twos stay on screen twice as long
            lst = parts / 'list.txt'; lst.write_text(''.join(f"file '{f:04d}.png'\nduration {h / 24}\n" for f, h in zip(have, hold)))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-r', '24', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', str(out / 'clip.mp4')], check=True)
    (out / 'report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep)[:3000])
    if rep['errors'] or rep.get('missing') or rep.get('exit'):
        raise SystemExit(1)

if __name__ == '__main__':
    what, job = sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text())
    if what == 'plan':
        print('\n'.join(f'{k}={v}' for k, v in plan(job).items()))
    elif what == 'part':
        part(job, int(sys.argv[3]), int(sys.argv[4]))
    else:
        dict(shell=shell, collect=collect)[what](job)
