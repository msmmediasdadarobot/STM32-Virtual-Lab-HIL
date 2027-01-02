"""Offline assessment of externally supplied PWM edge campaigns, never serial I/O."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from .blackbox import parse_capture, MAX_BYTES

FORMAT = "stm32-hil-pwm-assessment-v1"
RULES = {
    "TP06": dict(targets=(0.5, 1.5, 2.5), unit="V", period=(1e6/1010, 1e6/990), min_cycles=10),
    "TP14": dict(targets=(0, 90, 180), unit="deg", period=(19000., 21000.), min_cycles=10),
}
LIMITATION = ("Évaluation des fronts fournis, conditionnelle à leur exhaustivité, à la consigne et à "
              "l'incertitude déclarées. Origine, stimulus, étalonnage et câblage non authentifiés ; "
              "aucune qualification HIL–DUT ni verdict global sur le programme étudiant.")

def _require(condition, message):
    if not condition:
        raise ValueError(message)

def _number(value):
    return type(value) in (int, float) and -1e9 <= value <= 1e9 and math.isfinite(value)

def _interval_status(bounds, allowed):
    if bounds[1] < allowed[0] or bounds[0] > allowed[1]:
        return "FAIL"
    if bounds[0] >= allowed[0] and bounds[1] <= allowed[1]:
        return "PASS"
    return "INCONCLUSIF"

def _combine(statuses):
    if "FAIL" in statuses:
        return "FAIL"
    if statuses and all(s == "PASS" for s in statuses):
        return "PASS"
    return "INCONCLUSIF"

def assess(obj):
    _require(isinstance(obj, dict) and set(obj) == {"format", "profile", "source", "edge_uncertainty_us", "scenarios"},
             "Champs de campagne invalides")
    _require(obj["format"] == FORMAT and isinstance(obj["profile"], str) and obj["profile"] in RULES
             and obj["source"] in ("SYNTHETIC", "EXTERNAL_UNVERIFIED"), "Format, profil ou source invalide")
    profile = obj["profile"]
    rule = RULES[profile]
    u = obj["edge_uncertainty_us"]
    _require(_number(u) and 0 <= u <= 10000 and (u > 0 or obj["source"] == "SYNTHETIC"),
             "Incertitude absolue par front invalide (strictement positive pour source externe)")
    scenarios = obj["scenarios"]
    _require(isinstance(scenarios, list) and 0 < len(scenarios) <= len(rule["targets"]), "Scénarios invalides")
    result = dict(format=FORMAT+"-result", profile=profile, source=obj["source"], edge_uncertainty_us=u,
                  status="INCONCLUSIF", criteria=dict(reference_targets=list(rule["targets"]), reference_unit=rule["unit"],
                  period_us=list(rule["period"]), min_complete_cycles=rule["min_cycles"],
                  duty_tolerance_points=3 if profile=="TP06" else None,
                  pulse_tolerance_us=50 if profile=="TP14" else None),
                  scenarios=[], qualified=False, lab_outputs_enabled=False, limitation=LIMITATION)
    seen = set()
    for row in scenarios:
        _require(isinstance(row, dict) and set(row) == {"reference","start_us","end_us","lost_events","events"},
                 "Champs de scénario invalides")
        reference = row["reference"]
        _require(_number(reference) and reference in rule["targets"] and reference not in seen, "Consigne inconnue ou dupliquée")
        seen.add(reference)
        capture = parse_capture({"profile":"TP04", **{k:v for k,v in row.items() if k!="reference"}})
        _require(all(e.channel == "P1" for e in capture.events), "Seuls les fronts P1 sont autorisés")
        if profile=="TP06":
            target=100*reference/3.3; quantity="duty_pct"; allowed=(target-3,target+3)
        else:
            target=1000+1000*reference/180; quantity="high_us"; allowed=(target-50,target+50)
        item=dict(reference=reference,quantity=quantity,target=target,allowed=list(allowed),
                  complete_cycles=0,cycles=[],status="INCONCLUSIF",detail="")
        result["scenarios"].append(item)
        if capture.lost_events:
            item["detail"]=f"{capture.lost_events} événements perdus déclarés"
            continue
        e=capture.events
        for a,f,b in zip(e,e[1:],e[2:]):
            if (a.level,f.level,b.level)!=(1,0,1):
                continue
            p=b.time_us-a.time_us; h=f.time_us-a.time_us
            if min(p-2*u,h-2*u,p-h-2*u)<=0:
                item["cycles"].append(dict(index=len(item["cycles"])+1,status="INCONCLUSIF",detail="Fronts non résolus"))
                continue
            pb=[p-2*u,p+2*u]; hb=[h-2*u,h+2*u]
            qb=[100*hb[0]/pb[1],min(100.,100*hb[1]/pb[0])] if profile=="TP06" else hb
            status=_combine([_interval_status(pb,rule["period"]),_interval_status(qb,allowed)])
            item["cycles"].append(dict(index=len(item["cycles"])+1,period_us=p,high_us=h,
                 frequency_hz_nominal=1e6/p,duty_pct=100*h/p,period_bounds_us=pb,quantity_bounds=qb,status=status))
        item["complete_cycles"]=len(item["cycles"])
        statuses=[c["status"] for c in item["cycles"]]
        item["status"]=_combine(statuses+([] if len(statuses)>=rule["min_cycles"] else ["INCONCLUSIF"]))
        item["detail"]=(f"{len(statuses)} cycles complets / minimum {rule['min_cycles']}")
    result["missing_references"]=[x for x in rule["targets"] if x not in seen]
    result["status"]=_combine([s["status"] for s in result["scenarios"]]+
                              (["INCONCLUSIF"] if result["missing_references"] else []))
    return result

def assess_bytes(raw):
    _require(len(raw)<=MAX_BYTES,"Fichier trop volumineux")
    result=assess(json.loads(raw))
    result["source_sha256"]=hashlib.sha256(raw).hexdigest()
    return result

def load(path):
    with Path(path).open("rb") as stream:
        return assess_bytes(stream.read(MAX_BYTES+1))

def save(path,result):
    Path(path).write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def main(argv=None):
    p=argparse.ArgumentParser(description="Évaluation PWM hors ligne TP06/TP14")
    p.add_argument("capture",type=Path);p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    try:
        if a.report and a.report.resolve()==a.capture.resolve():
            raise ValueError("Le rapport doit être distinct du fichier source")
        result=load(a.capture)
        if a.report:save(a.report,result)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0 if result["status"]=="PASS" else 2
    except (ValueError,OSError,TypeError) as exc:
        print(f"Capture refusée : {exc}")
        return 1

if __name__=="__main__":raise SystemExit(main())
