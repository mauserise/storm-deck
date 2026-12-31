"""Numbers instead of impressions.
python -m pipeline.levels still.png          is the frame as dark as the reference?
python -m pipeline.levels a.png b.png        are two frames the same picture? (this machine against GitHub or the farm)"""
import sys
import numpy as np
from PIL import Image

TARGET = {'mean': (40, 65), 'median': (30, 45), 'dark % (under 40)': (45, 60), 'bright % (over 160)': (1, 5), 'white % (over 220)': (0, 1)}   # four storm frames of the reference, no lightning

def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(float)

def levels(p):
    y = load(p) @ [.2126, .7152, .0722]
    return {'mean': y.mean(), 'median': np.median(y), 'dark % (under 40)': 100 * (y < 40).mean(), 'bright % (over 160)': 100 * (y > 160).mean(), 'white % (over 220)': 100 * (y > 220).mean()}

if __name__ == '__main__':
    if len(sys.argv) == 2:
        for k, v in levels(sys.argv[1]).items():
            lo, hi = TARGET[k]; print(f"{k:22s}{v:7.1f}   target {lo}-{hi}   {'ok' if lo <= v <= hi else 'TOO LOW' if v < lo else 'TOO HIGH'}")
    else:
        d = np.abs(load(sys.argv[1]) - load(sys.argv[2])); m = d.mean()
        print(f"mean difference {m:.2f} of 255, worst 1% over {np.percentile(d, 99):.0f}: {'same picture' if m < 2 else 'NOT the same: check samples, colour and missing files'}")
