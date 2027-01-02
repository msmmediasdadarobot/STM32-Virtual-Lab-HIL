"""Offline conditional assessment of sampled D1 (never exact edge verdicts)."""
import argparse
import json
from pathlib import Path
from .digital_metrics import measure_digital

REFERENCES={
    "qualification": {"label":"Qualification lente 0,25 Hz","frequency_hz":.25,"min_cycles":4},
    "tp01": {"label":"TP01 contractuel 1 Hz","frequency_hz":1.0,"min_cycles":10},
}
LIMITATION=("Évaluation conditionnelle des cycles observés : fronts non détectés possibles, horloge non étalonnée, "
            "origine du fichier non authentifiée. Aucun verdict global sur le programme étudiant.")
MAX_BYTES=1_000_000

def read_report(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Rapport D1 trop volumineux")
    return json.loads(raw)

def validate_report(obj,reference="tp01"):
    if reference not in REFERENCES:raise ValueError("Référence inconnue")
    if not isinstance(obj,dict):raise ValueError("Rapport invalide")
    d=obj.get("d1"); h=obj.get("hil")
    if not isinstance(d,dict) or d.get("mode")!="dut_observation" or d.get("pin")!="PC7":
        raise ValueError("Capture DUT D1 requise, hors pré-recette B1")
    if not isinstance(h,dict) or (h.get("device"),h.get("protocol"),h.get("diagnostic_d1"))!=("STM32-Virtual-Lab-HIL",1,"PC7") or h.get("firmware") not in ("0.9.0-d1-input","0.22.0-universal-diag","0.31.0-universal-status") or h.get("physical_outputs") is not False or h.get("qualified") is not False or h.get("lab_outputs_enabled") is not False:
        raise ValueError("Identité déclarée et état du firmware D1 non conformes")
    t=d.get("time_us"); v=d.get("samples")
    if not isinstance(t,list) or not isinstance(v,list) or not 2<=len(t)<=1000 or len(t)!=len(v) or any(type(x) is not int or x<0 or x>2**63-1 for x in t) or any(type(x) is not int or x not in (0,1) for x in v):
        raise ValueError("Horodatages ou niveaux invalides")
    metrics=measure_digital(t,v)
    rules=REFERENCES[reference]
    result={"reference":reference,"criteria":dict(rules,frequency_tolerance_pct=5,duty_target_pct=50,duty_tolerance_points=5),
            "metrics":metrics,"cycles":[],"status":"INCONCLUSIF","detail":"","limitation":LIMITATION}
    if (obj.get("error") is not None or obj.get("cancelled") is True or d.get("verdict")!="OBSERVATION"
        or any(type(obj.get(k)) is not int or obj[k]!=len(t) for k in ("requested","attempted","completed"))):
        result["detail"]="Capture incomplète, interrompue ou non conforme";return result
    f_lo=rules["frequency_hz"]*.95; f_hi=rules["frequency_hz"]*1.05
    # Edges constrained to the actual adjacent sample brackets; never convert
    # an uncertain crossing to a precise event for the blackbox evaluator.
    edges=[((t[i-1]-t[0])/1e6,(t[i]-t[0])/1e6,v[i]) for i in range(1,len(v)) if v[i]!=v[i-1]]
    for a,f,b in zip(edges,edges[1:],edges[2:]):
        if (a[2],f[2],b[2])!=(1,0,1):continue
        p_min=b[0]-a[1];p_max=b[1]-a[0]
        if p_min<=0:
            result["cycles"].append({"index":len(result["cycles"])+1,"status":"INCERTAIN","frequency_bounds_hz":None,"duty_bounds_pct":None});continue
        fb=[1/p_max,1/p_min]
        db=[100*(f[0]-a[1])/(b[1]-a[1]),100*(f[1]-a[0])/(b[0]-a[0])]
        outside=fb[1]<f_lo or fb[0]>f_hi or db[1]<45 or db[0]>55
        inside=fb[0]>=f_lo and fb[1]<=f_hi and db[0]>=45 and db[1]<=55
        result["cycles"].append({"index":len(result["cycles"])+1,"status":"HORS_TOLERANCE" if outside else ("COMPATIBLE" if inside else "INCERTAIN"),"frequency_bounds_hz":fb,"duty_bounds_pct":db})
    rows=result["cycles"]
    if len(rows)<rules["min_cycles"]:
        result["detail"]=f"{len(rows)}/{rules['min_cycles']} cycles complets observés : fenêtre insuffisante"
    elif any(x["status"]=="HORS_TOLERANCE" for x in rows):
        result.update(status="HORS_TOLERANCE",detail="Au moins un intervalle de cycle est entièrement hors tolérance")
    elif all(x["status"]=="COMPATIBLE" for x in rows):
        result.update(status="COMPATIBLE",detail="Tous les intervalles des cycles observés sont dans les tolérances (sous hypothèses)")
    else:result["detail"]="Les intervalles d'incertitude recouvrent une limite de tolérance ; acquisition plus rapide requise"
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description="Évaluer hors ligne un export D1, sans hardware")
    p.add_argument("capture",type=Path);p.add_argument("--reference",choices=REFERENCES,default="tp01")
    p.add_argument("--report",type=Path);a=p.parse_args(argv)
    try:
        result=validate_report(read_report(a.capture),a.reference)
        data=json.dumps(result,ensure_ascii=False,indent=2)
        if a.report:a.report.write_text(data+"\n",encoding="utf-8")
        print(data)
        return 0 if result["status"]=="COMPATIBLE" else 2
    except (ValueError,OSError,TypeError) as exc:
        print(f"Capture refusée : {exc}");return 1

if __name__=="__main__":raise SystemExit(main())
