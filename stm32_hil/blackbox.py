"""Independent black-box verdicts on timestamped logic events.
No DUT binary, code, private variables or simulated model is consulted.
Imported data provenance is not authenticated; a verdict is about the trace.
"""
from dataclasses import dataclass
import json
from pathlib import Path

@dataclass(frozen=True)
class Event:
    time_us: int
    channel: str
    level: int

@dataclass(frozen=True)
class Capture:
    profile: str
    start_us: int
    end_us: int
    lost_events: int
    events: tuple[Event,...]

@dataclass(frozen=True)
class Verdict:
    status: str
    detail: str
    count: int=0

CHANNELS={"G1","D1","P1"}
MAX_EVENTS=100_000
MAX_BYTES=10_000_000

def _uint(x):
    return type(x) is int and 0<=x<=2**63-1

def parse_capture(obj):
    if not isinstance(obj,dict) or set(obj)!={"profile","start_us","end_us","lost_events","events"}:
        raise ValueError("Champs de capture invalides")
    p,start,end,lost,rows=(obj[k] for k in ("profile","start_us","end_us","lost_events","events"))
    if p not in ("TP01","TP02","TP03","TP04") or not all(_uint(x) for x in (start,end,lost)) or end<=start:
        raise ValueError("Profil ou fenêtre invalide")
    if not isinstance(rows,list) or len(rows)>MAX_EVENTS:
        raise ValueError("Nombre d'événements invalide")
    events=[]; previous={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"time_us","channel","level"}:
            raise ValueError("Événement invalide")
        t,ch,level=(row[k] for k in ("time_us","channel","level"))
        if not _uint(t) or not start<=t<=end or not isinstance(ch,str) or ch not in CHANNELS or type(level) is not int or level not in (0,1):
            raise ValueError("Temps, canal ou niveau invalide")
        if events and t<events[-1].time_us:
            raise ValueError("Capture non chronologique")
        if ch in previous and (t<=previous[ch].time_us or level==previous[ch].level):
            raise ValueError("Transitions incohérentes")
        e=Event(t,ch,level);events.append(e);previous[ch]=e
    return Capture(p,start,end,lost,tuple(events))

def load_capture(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Fichier trop volumineux")
    return parse_capture(json.loads(raw))

def _periodic(capture,channel,target,count,tolerance,duty_check):
    e=[e for e in capture.events if e.channel==channel]
    rise=[i for i,event in enumerate(e) if event.level==1]
    if len(rise)<count+1:
        status="FAIL" if capture.end_us-capture.start_us >= (count+1)*1_000_000/(target*(1-tolerance)) else "INCONCLUSIF"
        return Verdict(status,f"{max(0,len(rise)-1)}/{count} périodes complètes",max(0,len(rise)-1))
    for a,b in zip(rise,rise[1:]):
        us=e[b].time_us-e[a].time_us
        f=1_000_000/us
        if abs(f-target)>target*tolerance:
            return Verdict("FAIL",f"Fréquence hors tolérance : {f:.3f} Hz",len(rise)-1)
        if duty_check:
            if b!=a+2:
                return Verdict("FAIL","Front descendant manquant",len(rise)-1)
            duty=100*(e[a+1].time_us-e[a].time_us)/us
            if abs(duty-50)>5:
                return Verdict("FAIL",f"Rapport cyclique hors tolérance : {duty:.2f} %",len(rise)-1)
    return Verdict("PASS",f"{len(rise)-1} périodes, fréquence conforme"+(" et duty 50 ±5 points" if duty_check else ""),len(rise)-1)

def _response(capture,exti):
    stim=[e for e in capture.events if e.channel=="G1" and (not exti or e.level==1)]
    signal="P1" if exti else "D1"
    resp=[e for e in capture.events if e.channel==signal]
    limit=10_000 if exti else 50_000
    if len(stim)<20 or (not exti and (sum(e.level==1 for e in stim)<10 or sum(e.level==0 for e in stim)<10)):
        return Verdict("INCONCLUSIF","Nombre de stimuli insuffisant",len(stim))
    if exti and any(b.time_us-a.time_us!=100_000 for a,b in zip(stim,stim[1:])):
        return Verdict("INCONCLUSIF","Scénario EXTI : fronts espacés de 100 ms requis",len(stim))
    if capture.end_us<stim[-1].time_us+limit:
        return Verdict("INCONCLUSIF","Fenêtre insuffisante après le dernier stimulus",len(stim))
    if not exti and any(b.time_us-a.time_us<limit for a,b in zip(stim,stim[1:])):
        return Verdict("INCONCLUSIF","Stimuli GPIO trop rapprochés",len(stim))
    if exti and (not resp or resp[0].level!=1 or resp[-1].level!=0):
        return Verdict("FAIL","Impulsion non terminée",len(stim))
    candidate=[e for e in resp if not exti or e.level==1]
    if len(candidate)!=len(stim):
        return Verdict("FAIL",f"{len(candidate)} réponses pour {len(stim)} stimuli",len(stim))
    for request,response in zip(stim,candidate):
        delay=response.time_us-request.time_us
        if not 0<=delay<=limit or (not exti and request.level!=response.level):
            return Verdict("FAIL",f"Réponse incorrecte : délai {delay/1000:.3f} ms",len(stim))
    return Verdict("PASS",f"{len(stim)} réponses conformes (≤ {limit/1000:g} ms)",len(stim))

def evaluate(capture: Capture):
    if capture.lost_events:
        return Verdict("INCONCLUSIF",f"{capture.lost_events} événements perdus")
    if capture.profile=="TP01":
        return _periodic(capture,"D1",1,10,.05,True)
    if capture.profile=="TP04":
        return _periodic(capture,"P1",1000,100,.01,False)
    if capture.profile=="TP02":
        return _response(capture,False)
    if capture.profile=="TP03":
        return _response(capture,True)
    return Verdict("INCONCLUSIF","Profil non pris en charge")
