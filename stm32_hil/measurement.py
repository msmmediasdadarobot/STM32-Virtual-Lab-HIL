"""Measured-sample metrics; do not infer missing transitions."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Metrics:
    min_v: float
    max_v: float
    mean_v: float
    rms_v: float
    frequency_hz: float | None
    duty_pct: float | None

def measure(times, values, threshold=1.65):
    x=np.asarray(times,dtype=float)
    y=np.asarray(values,dtype=float)
    if len(x)!=len(y) or len(y)<2 or not np.all(np.isfinite(y)) or not np.all(np.isfinite(x)) or not np.all(np.diff(x)>0):
        return None
    high=y>=threshold
    rising=np.flatnonzero(~high[:-1]&high[1:])+1
    fall=np.flatnonzero(high[:-1]&~high[1:])+1
    freq=duty=None
    if len(rising)>=2:
        durations=np.diff(x[rising])
        freq=1/float(np.mean(durations))
        ratios=[]
        for a,b in zip(rising[:-1],rising[1:]):
            f=fall[(fall>a)&(fall<b)]
            if len(f):
                ratios.append((x[f[0]]-x[a])/(x[b]-x[a]))
        if ratios:
            duty=100*float(np.mean(ratios))
    return Metrics(float(y.min()),float(y.max()),float(y.mean()),
                   float(np.sqrt(np.mean(y*y))),freq,duty)
