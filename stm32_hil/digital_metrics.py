"""Digital timing estimates from samples, not hardware edge timestamps."""
from statistics import mean

def measure_digital(time_us, samples):
    """Return estimates from midpoint-bracketed edges and full observed cycles.

    Timing bounds assume one transition between unlike adjacent samples and
    no undetected transitions. They do not include clock or electrical error.
    """
    if len(time_us) != len(samples) or len(samples) < 2:
        raise ValueError("Au moins deux échantillons synchronisés requis")
    if any(type(t) is not int for t in time_us) or any(v not in (0,1) for v in samples):
        raise ValueError("Échantillons numériques invalides")
    gaps = [(b-a)/1e6 for a,b in zip(time_us,time_us[1:])]
    if min(gaps) <= 0:
        raise ValueError("Horodatages non croissants")
    origin = time_us[0]
    edges = [((time_us[i-1]-origin)/1e6,(time_us[i]-origin)/1e6,samples[i])
             for i in range(1,len(samples)) if samples[i] != samples[i-1]]
    midpoint = lambda e: (e[0]+e[1])/2
    rises = [e for e in edges if e[2] == 1]
    high = [midpoint(b)-midpoint(a) for a,b in zip(edges,edges[1:]) if a[2]==1]
    low = [midpoint(b)-midpoint(a) for a,b in zip(edges,edges[1:]) if a[2]==0]
    periods=[]; duties=[]
    for a,b in zip(rises,rises[1:]):
        fall=next((e for e in edges if e[2]==0 and a[1]<=e[0] and e[1]<=b[0]),None)
        if fall is None:
            continue
        period=midpoint(b)-midpoint(a)
        periods.append(period)
        duties.append(100*(midpoint(fall)-midpoint(a))/period)
    period=mean(periods) if periods else None
    bounds=None
    if periods:
        # Adjacent periods telescope; only end brackets bound their mean.
        a,b=rises[0],rises[-1]
        bounds=[(b[0]-a[1])/len(periods),(b[1]-a[0])/len(periods)]
    return dict(method="sample_midpoint_estimate",sample_count=len(samples),
                duration_s=(time_us[-1]-origin)/1e6,sample_rate_hz=1/mean(gaps),
                min_gap_s=min(gaps),max_gap_s=max(gaps),
                observed_transitions=len(edges),complete_cycles=len(periods),
                period_s=period,period_mean_bracket_s=bounds,
                frequency_hz=1/period if period else None,
                duty_pct=mean(duties) if duties else None,
                high_s=mean(high) if high else None,low_s=mean(low) if low else None)
