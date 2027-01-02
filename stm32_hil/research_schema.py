"""Strict aggregate contract. Reject unknown fields, labels and arbitrary free text."""
import math
import re
from datetime import datetime

METRO_UNITS={"Frequence":"Hz","Rapport_cyclique":"points de %","Tension_DC":"V","Amplitude":"Vpp","Periode":"µs","Impulsion":"µs"}
METRO_NOTE="Écart relatif observé seulement ; traçabilité, étalonnage et incertitude combinée non établis."
PED_NOTE="Le document qualifie explicitement les données de générées/fictives. Ne démontre pas un effet réel."
PED_NOTE_PAIRED="Annexes et doubles corrections identiques à la source explicitement synthétique ; réponses binaires manquantes du pilote reprises de cette source. Ne démontre pas un effet réel."
KAPPA_ABSENT="Scores diagnostic individuels de B absents ; matrice agrégée de la figure 8 disponible séparément."
KAPPA_NOTE="Scores B individuels absents ; bootstrap par binômes non reproductible."
ARB_NOTE="Annexe Arb. ; pas de reconstitution des notes B par dimension."
METHOD="OLS, cluster CR1 by binôme, Student G-1"

def _fail():
    raise ValueError("Agrégat scientifique invalide ou champ non autorisé")

def _object(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys.split()):_fail()

def _number(x,lo=None,hi=None,nullable=False):
    if nullable and x is None:return
    if type(x) not in (int,float) or not math.isfinite(x) or (lo is not None and x<lo) or (hi is not None and x>hi):_fail()

def _count(x,hi=None):
    if type(x) is not int:_fail()
    _number(x,0,hi)

def _vector(x,n,lo=None,hi=None):
    if type(x) is not list or len(x)!=n:_fail()
    for v in x:_number(v,lo,hi)

def _enum(x,*values):
    if x not in values:_fail()

def validate_aggregate(r):
    """Accept only the two known analysis result shapes, including legacy v0.43."""
    if type(r) is not dict:_fail()
    common="sha256 analysis_utc result_kind study source_kind historical_version"
    study=r.get("study")
    if study=="metrologie":
        _object(r,common+" threshold_percent metrics conformity note")
    elif study=="pedagogie":
        _object(r,common+" source_note groups post retention arbitrated interaction icc kappa content_validity pilot arbitration_source"+(" synthetic_reference_sha256" if "synthetic_reference_sha256" in r else ""))
    else:_fail()
    if not isinstance(r["sha256"],str) or not re.fullmatch("[a-f0-9]{64}",r["sha256"]):_fail()
    try:
        date=datetime.fromisoformat(r["analysis_utc"])
        if date.tzinfo is None:_fail()
    except (ValueError,TypeError):_fail()
    _enum(r["result_kind"],"reproduced_calculation")
    _enum(r["historical_version"],None)
    if study=="metrologie":
        _enum(r["source_kind"],"historical_reported_measurements","synthetic_test")
        _enum(r["note"],METRO_NOTE);_enum(r["conformity"],"INDETERMINATE")
        _number(r["threshold_percent"],0,100)
        if r["threshold_percent"]==0:_fail()
        _object(r["metrics"]," ".join(METRO_UNITS))
        for key,m in r["metrics"].items():
            _object(m,"unit n bias rmse max_relative_percent relative_n n_above_threshold incomplete missing_instrument missing_proof reported_uncertainty_n")
            _enum(m["unit"],METRO_UNITS[key]);_count(m["n"]);_count(m["incomplete"])
            for k in ("relative_n","missing_instrument","missing_proof","reported_uncertainty_n"):_count(m[k],m["n"])
            _count(m["n_above_threshold"],m["relative_n"])
            for key,lo,has_values in [("bias",None,m["n"]),("rmse",0,m["n"]),("max_relative_percent",0,m["relative_n"])]:
                _number(m[key],lo,nullable=not has_values)
                if not has_values and m[key] is not None:_fail()
    else:
        _enum(r["source_kind"],"synthetic_test");_enum(r["arbitration_source"],ARB_NOTE)
        if "synthetic_reference_sha256" in r:
            if not isinstance(r["synthetic_reference_sha256"],str) or not re.fullmatch("[a-f0-9]{64}",r["synthetic_reference_sha256"]):_fail()
            _enum(r["source_note"],PED_NOTE_PAIRED)
        else:_enum(r["source_note"],PED_NOTE)
        _object(r["groups"],"conventionnel hil")
        for m in r["groups"].values():
            _object(m,"n pre_mean post_mean retention_mean pre_sd post_sd retention_sd gain_mean time_mean successes aids_mean errors_mean competence_means")
            _enum(m["n"],30)
            for k in ("pre_mean","post_mean","retention_mean"):_number(m[k],0,100)
            for k in ("pre_sd","post_sd","retention_sd","aids_mean","errors_mean"):_number(m[k],0)
            _number(m["gain_mean"],-100,100);_number(m["time_mean"],0,60);_count(m["successes"],30)
            _vector(m["competence_means"],5,0,25)
        for key in ("post","retention","arbitrated","interaction"):
            m=r[key];_object(m,"effect se ci95 p n clusters df method")
            _number(m["effect"]);_number(m["se"],0);_vector(m["ci95"],2);_number(m["p"],0,1)
            if m["ci95"][0]>m["ci95"][1] or m["se"]==0:_fail()
            for k,v in (("n",60),("clusters",30),("df",29)):_enum(m[k],v)
            _enum(m["method"],METHOD)
        m=r["icc"];_object(m,"estimate ci95_bootstrap_clusters seed valid_replicates n")
        _number(m["estimate"],-1,1,nullable=True);_vector(m["ci95_bootstrap_clusters"],2,-1,1);_enum(m["seed"],4762026);_enum(m["n"],18);_count(m["valid_replicates"],5000)
        m=r["kappa"]
        if type(m) is not dict:_fail()
        if m.get("statut")=="non_reproduit":
            _object(m,"statut raison");_enum(m["raison"],KAPPA_ABSENT)
        else:
            _object(m,"statut estimate matrix exact_agreement ci95 raison")
            _enum(m["statut"],"recalcule_sur_matrice_agregee_transcrite")
            _enum(m["raison"],KAPPA_NOTE);_enum(m["ci95"],None);_number(m["estimate"],-1,1,nullable=True);_number(m["exact_agreement"],0,1)
            if type(m["matrix"]) is not list or len(m["matrix"])!=4:_fail()
            for row in m["matrix"]:
                _vector(row,4,0,18)
                for c in row:_count(c)
            if sum(map(sum,m["matrix"]))!=18:_fail()
        m=r["content_validity"];_object(m,"i_cvi s_cvi_ave");_vector(m["i_cvi"],5,0,1);_number(m["s_cvi_ave"],0,1)
        m=r["pilot"];_object(m,"n mean_score mean_time successes clear");_enum(m["n"],8);_number(m["mean_score"],0,100);_number(m["mean_time"],0,60);_count(m["successes"],8);_count(m["clear"],8)
    return r
