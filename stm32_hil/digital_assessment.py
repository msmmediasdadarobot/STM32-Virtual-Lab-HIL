"""Offline nominal assessment of timestamped digital edges and declared DUT frequency reports."""
import argparse
from bisect import bisect_left, bisect_right
import hashlib
import json
from pathlib import Path
from .blackbox import parse_capture, MAX_BYTES
from .pwm_assessment import _require, _number, save
from .advanced_assessment import fields, row, curve, plot

FORMAT = "stm32-hil-digital-assessment-v1"
PROFILES = ("TP01","TP02","TP03","TP04","TP05")
LIMITATION = ("Verdict nominal sur les fronts et valeurs déclarés ; origine, exhaustivité, "
              "horloge, incertitude et association stimulus/réponse non authentifiées. "
              "Aucune qualification HIL–DUT ni verdict global sur le programme étudiant.")

def _trace(c, channels, title):
    series=[]
    for i,ch in enumerate(channels):
        events=[e for e in c.events if e.channel==ch]
        if not events:continue
        # No assumed initial level. Show completed segments only, then the last edge.
        xs=[(events[0].time_us-c.start_us)/1000];ys=[events[0].level+2*i]
        for e in events[1:]:
            x=(e.time_us-c.start_us)/1000
            xs.extend([x,x]);ys.extend([ys[-1],e.level+2*i])
        xs.append((c.end_us-c.start_us)/1000);ys.append(ys[-1])
        series.append(curve(ch,xs,ys))
    return plot(title,"Temps (ms)","Niveaux décalés",series)

def _cycles(c,ch,target,tolerance,duty,minimum):
    es=[e for e in c.events if e.channel==ch]
    rises=[i for i,e in enumerate(es) if e.level==1]
    rows=[];points=[];duties=[]
    for i,(a,b) in enumerate(zip(rises,rises[1:]),1):
        p=es[b].time_us-es[a].time_us;f=1e6/p
        d=100*(es[a+1].time_us-es[a].time_us)/p
        ok=abs(f-target)<=target*tolerance+1e-12 and (not duty or 45<=d<=55)
        item=row(f"Cycle {i}",f"{target:g} Hz ±{100*tolerance:g} %"+(" · duty 45–55 %" if duty else ""),
                 f"{f:.6g} Hz · {d:.3f} %",ok,dict(period_us=p,frequency_hz=f,duty_pct=d))
        rows.append(item);points.append(dict(x=i,y=f,status=item["status"]))
        if duty:duties.append(dict(x=i,y=d,status=item["status"]))
    if len(rows)<minimum:
        status="FAIL" if c.end_us-c.start_us >= (minimum+1)*1e6/(target*(1-tolerance)) else "INCONCLUSIF"
        item=row("Couverture",f"≥{minimum} cycles",f"{len(rows)} cycles",False);item["status"]=status;rows.append(item)
    graphs=[plot(f"Fréquence {target:g} Hz","Cycle","Hz",[],points,[target*(1-tolerance),target*(1+tolerance)])]
    if duty:graphs.append(plot("Rapport cyclique","Cycle","%",[],duties,[45,55]))
    return rows,graphs

def _responses(c,exti):
    stim=[e for e in c.events if e.channel=="G1" and (not exti or e.level==1)]
    signal="P1" if exti else "D1"
    edges=[e for e in c.events if e.channel==signal]
    resp=[e for e in edges if not exti or e.level==1]
    limit=10000 if exti else 50000
    rows=[];points=[]
    response_times=[r.time_us for r in resp]
    fall_times=[r.time_us for r in edges if r.level==0]
    # Use each stimulus interval independently, so a missing response cannot shift all pairs.
    invalid= len(stim)<20 or (not exti and min(sum(e.level==1 for e in stim),sum(e.level==0 for e in stim))<10)
    invalid=invalid or (bool(stim) and c.end_us<stim[-1].time_us+limit)
    invalid=invalid or any((b.time_us-a.time_us!=100000 if exti else b.time_us-a.time_us<=limit) for a,b in zip(stim,stim[1:]))
    if invalid:
        item=row("Couverture","20 stimuli et fenêtre valide","Scénario insuffisant",False);item["status"]="INCONCLUSIF";rows.append(item)
    if resp and (not stim or resp[0].time_us<stim[0].time_us):
        rows.append(row("Réponse spontanée","Aucune","Front avant stimulus",False))
    for i,e in enumerate(stim):
        end=stim[i+1].time_us if i+1<len(stim) else c.end_us+1
        candidates=resp[bisect_left(response_times,e.time_us):bisect_left(response_times,end)]
        delay=None
        ok=len(candidates)==1
        if ok:
            r=candidates[0];delay=(r.time_us-e.time_us)/1000
            ok=0<=delay<=limit/1000 and (exti or r.level==e.level)
            if exti:
                # Complete high pulse must end before the next stimulus.
                j=bisect_right(fall_times,r.time_us)
                ok=ok and j<len(fall_times) and fall_times[j]<end
        item=row(f"Stimulus {i+1}",f"1 réponse ≤{limit/1000:g} ms"+("" if exti else f" · état {e.level}"),
                 f"{delay:g} ms · état {candidates[0].level}" if delay is not None else f"{len(candidates)} réponse(s)",ok)
        rows.append(item)
        if delay is not None:points.append(dict(x=i+1,y=delay,status=item["status"]))
    if exti and edges and (edges[0].level!=1 or edges[-1].level!=0):
        rows.append(row("Intégrité impulsions","Montant puis descendant","Impulsion non terminée ou orpheline",False))
    # Invalid stimulus procedure invalidates nominal comparisons.
    if invalid:
        for r in rows:r["status"]="INCONCLUSIF"
        for p in points:p["status"]="INCONCLUSIF"
    return rows,[plot("Latence","Stimulus","ms",[],points,[limit/1000]),_trace(c,["G1",signal],"Chronogramme")]

def _scenario(profile,obj):
    keys=["start_us","end_us","lost_events","events"]
    if profile=="TP05":keys+=["reference_hz","reported_hz"]
    fields(obj,keys)
    # Existing edge parser enforces ordering, channels, alternating transitions and integer timestamps.
    events=obj["events"]
    _require(isinstance(events,list) and len(events)<=5000,"Maximum 5000 fronts par scénario")
    if profile=="TP05":
        _require(isinstance(events,list),"Liste de fronts invalide")
        converted=[]
        for e in events:
            fields(e,["time_us","channel","level"])
            _require(e["channel"]=="G3","Seul G3 est attendu")
            converted.append(dict(e,channel="P1"))
        events=converted
    c=parse_capture(dict(profile="TP04" if profile=="TP05" else profile,
        start_us=obj["start_us"],end_us=obj["end_us"],lost_events=obj["lost_events"],events=events))
    allowed={"TP01":{"D1"},"TP02":{"G1","D1"},"TP03":{"G1","P1"},"TP04":{"P1"},"TP05":{"P1"}}[profile]
    _require(all(e.channel in allowed for e in c.events),"Canal étranger au TP")
    if profile in ("TP02","TP03"):
        rows,graphs=_responses(c,profile=="TP03")
    else:
        target=1 if profile=="TP01" else 1000 if profile=="TP04" else obj["reference_hz"]
        if profile=="TP05":_require(type(target) is int and target in (100,500,1000),"Consigne TP05 invalide")
        rows,graphs=_cycles(c,"D1" if profile=="TP01" else "P1",target,
                           .05 if profile=="TP01" else .01,profile=="TP01",100 if profile=="TP04" else 10)
        if profile=="TP05":
            reports=obj["reported_hz"]
            _require(isinstance(reports,list) and len(reports)<=1000 and all(_number(v) and 0<=v<=1e6 for v in reports),"Rapports fréquence invalides")
            stimulus_ok=all(r["status"]=="PASS" for r in rows)
            points=[]
            for i,f in enumerate(reports,1):
                item=row(f"Rapport {i}",f"{target} Hz ±2 %",f"{f:g} Hz",abs(f-target)<=target*.02)
                if not stimulus_ok:item["status"]="INCONCLUSIF"
                rows.append(item);points.append(dict(x=i,y=f,status=item["status"]))
            if len(reports)<10:
                item=row("Couverture rapports","≥10 rapports",str(len(reports)),False);item["status"]="INCONCLUSIF";rows.append(item)
            if not stimulus_ok:
                for r in rows:r["status"]="INCONCLUSIF"
                for g in graphs:
                    for q in g["points"]:q["status"]="INCONCLUSIF"
            graphs.append(plot(f"Lecture DUT {target} Hz","Rapport","Hz",[],points,[target*.98,target*1.02]))
            for r in rows:r["label"]=f"{target} Hz · "+r["label"]
        else:graphs.append(_trace(c,sorted(allowed),"Chronogramme"))
    if c.lost_events:
        for r in rows:r["status"]="INCONCLUSIF"
        for g in graphs:
            for p in g["points"]:p["status"]="INCONCLUSIF"
    return rows,graphs,c.lost_events

def assess(obj):
    fields(obj,["format","profile","source","scenarios"])
    profile,source=obj["profile"],obj["source"]
    _require(obj["format"]==FORMAT and isinstance(profile,str) and profile in PROFILES and source in ("SYNTHETIC","EXTERNAL_UNVERIFIED"),"Format, profil ou source invalide")
    scenarios=obj["scenarios"]
    _require(isinstance(scenarios,list) and 1<=len(scenarios)<=(3 if profile=="TP05" else 1),"Scénarios invalides")
    rows=[];graphs=[];lost=0;seen=set()
    for s in scenarios:
        r,g,n=_scenario(profile,s)
        if profile=="TP05":
            target=s["reference_hz"];_require(target not in seen,"Consigne dupliquée");seen.add(target)
        rows.extend(r);graphs.extend(g);lost+=n
    if profile=="TP05":
        for target in sorted({100,500,1000}-seen):
            item=row("Couverture",f"{target} Hz","Consigne absente",False);item["status"]="INCONCLUSIF";rows.append(item)
    status="FAIL" if any(r["status"]=="FAIL" for r in rows) else "INCONCLUSIF" if not rows or any(r["status"]=="INCONCLUSIF" for r in rows) else "PASS"
    return dict(format=FORMAT+"-result",profile=profile,source=source,reference={},status=status,
        records=rows,metrics={},plots=graphs,lost_records=lost,observed_count=sum(len(s["events"]) for s in scenarios),
        expected_count=None,error_count=sum(r["status"]=="FAIL" for r in rows),qualified=False,
        lab_outputs_enabled=False,limitation=LIMITATION,scenarios=scenarios)

def assess_bytes(raw):
    _require(len(raw)<=MAX_BYTES,"Fichier trop volumineux")
    def unique(pairs):
        out={}
        for k,v in pairs:
            _require(k not in out,"Clé JSON dupliquée");out[k]=v
        return out
    result=assess(json.loads(raw,object_pairs_hook=unique))
    result["source_sha256"]=hashlib.sha256(raw).hexdigest()
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description="Évaluation hors ligne TP01–TP05")
    p.add_argument("capture",type=Path);p.add_argument("--report",type=Path);a=p.parse_args(argv)
    try:
        if a.report and a.report.resolve()==a.capture.resolve():raise ValueError("Rapport distinct requis")
        with a.capture.open("rb") as f:r=assess_bytes(f.read(MAX_BYTES+1))
        if a.report:save(a.report,r)
        print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
        return 0 if r["status"]=="PASS" else 2
    except (OSError,ValueError,TypeError) as exc:print(f"Capture refusée : {exc}");return 1

if __name__=="__main__":raise SystemExit(main())
