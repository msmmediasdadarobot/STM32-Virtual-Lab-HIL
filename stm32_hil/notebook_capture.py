"""Bounded, simulation-only evidence; metrics computed before graph rendering."""
import math
import numpy as np
from .simulation import State
from .measurement import measure
from .pedagogy import PROFILES

ANALOG={"S1","A1","S1_V","S2_V","ADC1_V","ADC2_V","PID_SENSOR","PID_PWM_AVG"}
MAX_SAMPLES=100000
MAX_BYTES=4*1024*1024
MAX_ITEMS=16

def capture_simulation(sim,shot):
    profile=sim.profile.id
    if profile not in PROFILES or sim.state!=State.RUNNING or shot.state!=State.RUNNING:
        raise ValueError("Capture réservée au TP de référence en simulation active")
    x=np.asarray(shot.time_axis,dtype=float)
    if len(x)<2 or len(x)>MAX_SAMPLES or not np.all(np.isfinite(x)) or not np.all(np.diff(x)>0):
        raise ValueError("Fenêtre sans échantillons temporels exploitables")
    if sim.t<=0 and sim.bus_result is None:
        raise ValueError("Laisser évoluer la simulation avant la capture")
    traces={}; metrics={}; comparisons=[]
    for channel,data in shot.traces.items():
        y=np.asarray(data,dtype=float)
        if y.shape!=x.shape or np.any(np.isinf(y)):raise ValueError("Trace invalide")
        traces[channel]=[float(v) if math.isfinite(v) else None for v in y]
        m=measure(x,y)
        if m is not None:
            metrics[channel]={"min":m.min_v,"max":m.max_v,"mean":m.mean_v,"rms":m.rms_v,
                              "frequency":m.frequency_hz if channel not in ANALOG else None,
                              "duty":m.duty_pct if channel not in ANALOG else None}
    if not any(v is not None for y in traces.values() for v in y):
        raise ValueError("Aucun signal disponible ; exécuter le scénario si nécessaire")
    # Reference comparison only for quantities sharing a time basis. For changing
    # periodic stimuli, avoid comparing a whole window to the final setpoint.
    constant=all(v==sim.value for t,v in sim._timeline if t>=x[0]) and float(sim._values(np.array([x[0]]))[0])==sim.value
    def compare(label,target,observed,unit):
        if observed is not None:
            comparisons.append(dict(label=label,target=float(target),observed=float(observed),unit=unit,error=float(observed-target)))
    if profile in ("TP01","TP04","TP05") and constant:
        ch={"TP01":"D1","TP04":"P1","TP05":"G3"}[profile]
        m=metrics.get(ch,{})
        compare("Fréquence",sim.value,m.get("frequency"),"Hz")
        compare("Rapport cyclique",50,m.get("duty"),"points %")
    if profile=="TP06":
        m=metrics.get("P1",{})
        compare("Fréquence PWM",1000,m.get("frequency"),"Hz")
        # Constant actual input for the whole window, not just final setpoint.
        s=traces.get("S1",[])
        if s and None not in s and max(s)-min(s)<1e-9:
            compare("Rapport cyclique PWM",100*s[0]/3.3,m.get("duty"),"points %")
    if profile=="TP07" and traces.get("S1"):
        compare("Tension ADC reconstruite (dernier point)",traces["S1"][-1],shot.measurements["Tension reconstruite"][0],"V")
    if profile=="TP08":
        compare("Tension DAC (dernier point)",sim.value,traces["A1"][-1],"V")
    result=sim.bus_result
    m=shot.measurements
    if profile=="TP13" and "Distance lue" in m:
        compare("Distance",m["Distance de référence"][0],m["Distance lue"][0],"cm")
    if profile=="TP14" and "Impulsion" in m:
        compare("Durée haute",1000+1000*m["Angle de référence"][0]/180,m["Impulsion"][0],"µs")
    if profile=="TP15" and "Température finale" in m:
        compare("Température finale",m["Consigne"][0],m["Température finale"][0],"°C")
    return dict(profile=profile,source="SIMULATION_REFERENCE",duration=float(sim.t),
                stimulus=[float(sim.value),sim.profile.unit],times=x.tolist(),traces=traces,
                metrics=metrics,measurements={k:[float(v),u] for k,(v,u) in shot.measurements.items() if math.isfinite(float(v))},
                comparisons=comparisons,expected=sim.profile.expected,
                scenario=dict(status=result.status,summary=result.summary,headings=list(result.headings),
                              rows=[list(map(str,r)) for r in result.rows]) if result is not None else None)

def plot_envelope(times,values,width=760):
    """Yield min/max and first/last for each horizontal bin; gaps never bridged."""
    start,end=times[0],times[-1]
    bins={}
    for t,v in zip(times,values):
        col=min(width-1,max(0,int((t-start)/(end-start)*width)))
        if v is None:
            bins.setdefault(col,[]).append(None)
        else:
            bins.setdefault(col,[]).append(v)
    for col,vs in sorted(bins.items()):
        valid=[v for v in vs if v is not None]
        if valid:yield col,min(valid),max(valid),valid[0],valid[-1],None not in vs
        else:yield col,None,None,None,None,False
