"""Conditional offline assessment of declared, extracted measurements."""
import argparse
import hashlib
import json
from pathlib import Path
from .blackbox import MAX_BYTES
from .pwm_assessment import _require, _number, save

FORMAT = "stm32-hil-advanced-assessment-v1"
PROFILES = ("TP09", "TP13", "TP15", "TP16")
LIMITATION = ("Évaluation nominale des données déclarées, sans propagation d'incertitude ni "
              "authentification de la source, du stimulus ou de la base de temps. "
              "Aucune qualification HIL–DUT ni validation globale du programme étudiant.")

def fields(obj, keys):
    _require(isinstance(obj, dict) and set(obj)==set(keys), "Champs invalides")

def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi

def number(value, lo, hi):
    return _number(value) and lo <= value <= hi

def indexed(records, keys, index, allowed):
    result={}
    for record in records:
        fields(record,keys)
        key=record[index]
        _require(type(key) is int and key in allowed and key not in result, "Index invalide ou dupliqué")
        result[key]=record
    return result

def row(label, expected, observed, ok, raw=None):
    return dict(label=label,expected=expected,observed=observed,
                status="PASS" if ok else "FAIL",raw=raw)

def curve(label,x,y):
    return dict(label=label,x=x,y=y)

def plot(title,xunit,yunit,series,points=None,limits=None):
    return dict(title=title,xunit=xunit,yunit=yunit,series=series,points=points or [],limits=limits or [])

def dma(ref, records):
    fields(ref,["v1","v2"])
    a,b=ref["v1"],ref["v2"]
    _require(number(a,.2,3) and number(b,.2,3) and a!=b,"Paliers invalides")
    rs=indexed(records,["index","pairs"],"index",range(1,101))
    rows=[]; xs=[]; ys=[[],[]]; refs=[[],[]]; errors=[]
    for i in range(1,101):
        target=(a,b) if ((i-1)//10)%2==0 else (b,a)
        r=rs.get(i)
        if r is None:
            rows.append(row(f"Bloc {i}","32 paires","Absent",False));continue
        pairs=r["pairs"]
        _require(isinstance(pairs,list) and len(pairs)<=32,"Taille de bloc invalide")
        _require(all(isinstance(p,list) and len(p)==2 and all(integer(v,0,4095) for v in p) for p in pairs),"Codes ADC invalides")
        if len(pairs)!=32:
            rows.append(row(f"Bloc {i}","32 paires",f"{len(pairs)} paires",False,r));continue
        means=[sum(p[j] for p in pairs)*3.3/(32*4095) for j in (0,1)]
        error=max(abs(v-t) for v,t in zip(means,target))*1000
        xs.append(i);errors.append(error)
        for j in (0,1):ys[j].append(means[j]);refs[j].append(target[j])
        rows.append(row(f"Bloc {i}",f"{target[0]:.3f} / {target[1]:.3f} V",
                        f"{means[0]:.3f} / {means[1]:.3f} V · écart {error:.3f} mV",error<=60+1e-9,r))
    return rows,{"blocs_fournis":len(rs),"erreur_max_mV":max(errors) if errors else None},[
        plot("Moyennes ADC","Bloc","V",[curve("S1 cible",xs,refs[0]),curve("ADC1",xs,ys[0]),
             curve("S2 cible",xs,refs[1]),curve("ADC2",xs,ys[1])]),
        plot("Erreur maximale","Bloc","mV",[curve("Erreur",xs,errors)],limits=[60])]

def ultrasonic(ref,records):
    fields(ref,[])
    rs=indexed(records,["distance_cm","trigger_us","echo_start_us","echo_end_us","window_us"],"distance_cm",(10,50,100))
    rows=[]; xs=[]; ys=[]; es=[];points=[]
    for d in (10,50,100):
        r=rs.get(d)
        if r is None:
            rows.append(row(f"{d} cm","Écho présent","Absent",False));continue
        t,s,e,w=(r[k] for k in ("trigger_us","echo_start_us","echo_end_us","window_us"))
        _require(number(t,0,30000) and number(w,0,60000),"Durée invalide")
        _require((s is None and e is None) or (number(s,0,60000) and number(e,0,60000) and e>s and s>=t and e<=w),"Fronts incohérents")
        _require(t<=w,"Fenêtre incohérente")
        tol=max(2,.05*d)
        if w<30000:
            item=row(f"{d} cm","Observation 30 ms",f"{w} µs",False,r)
            item["status"]="INCONCLUSIF";rows.append(item);continue
        if s is None:
            rows.append(row(f"{d} cm","Écho avant 30 ms","TIMEOUT",False,r));continue
        measured=(e-s)*343/20000
        error=abs(measured-d)
        ok=10<=t and e<=30000 and error<=tol
        xs.append(d);ys.append(measured);es.append(error)
        item=row(f"{d} cm",f"±{tol:g} cm · trigger ≥10 µs",
                 f"{measured:.3f} cm · écho {e-s:.1f} µs",ok,r)
        rows.append(item);points.append(dict(x=d,y=measured,status=item["status"]))
    return rows,{"distances_mesurees":len(xs),"erreur_max_cm":max(es) if es else None},[
       plot("Distance reconstruite","cm","cm",[curve("Référence",[10,50,100],[10,50,100])],points)]

def pid(ref,records):
    fields(ref,["target_c"])
    _require(number(ref["target_c"],30,60),"Consigne invalide")
    target=ref["target_c"]
    rs=indexed(records,["tick","temperature_c","duty_pct"],"tick",range(601))
    rows=[]; xs=[]; temps=[]; duties=[]
    for i in range(601):
        r=rs.get(i)
        if r is None:
            rows.append(row(f"{i/10:g} s","Échantillon","Absent",False));continue
        v,u=r["temperature_c"],r["duty_pct"]
        _require(number(v,-100,200) and number(u,0,100),"Température ou commande invalide")
        xs.append(i/10);temps.append(v);duties.append(u)
        # The contractual final error applies at 60 s only; overshoot at every point.
        ok=v<=target+10 and (i!=600 or abs(v-target)<=2) and (i!=0 or abs(v-25)<=.5)
        expected="25 ±0,5 °C" if i==0 else f"{target:g} ±2 °C" if i==600 else f"≤{target+10:g} °C"
        rows.append(row(f"{i/10:g} s",expected,f"{v:.3f} °C · {u:.2f} %",ok,r))
    final=abs(rs[600]["temperature_c"]-target) if 600 in rs else None
    over=max(0,max(temps)-target) if temps else None
    settling=None
    if len(rs)==601:
        last_out=max((i for i in range(601) if abs(rs[i]["temperature_c"]-target)>2),default=-1)
        if last_out<600:settling=(last_out+1)/10
    return rows,{"erreur_finale_c":final,"depassement_observe_c":over,"temps_etablissement_observe_s":settling},[
        plot("Température","s","°C",[curve("Consigne",[0,60],[target,target]),curve("Température",xs,temps)],limits=[target-2,target+2,target+10]),
        plot("Commande","s","%",[curve("PWM moyen",xs,duties)])]

def rtos(ref,records):
    fields(ref,["spacing_ms"])
    spacing=ref["spacing_ms"]
    _require(integer(spacing,30,100),"Intervalle événement invalide")
    horizon=5+99*spacing+101
    expected={k:range(1,(horizon-p)//p+2) for k,p in (("TASK10",10),("TASK100",100))}
    expected["EVENT"]=range(1,101)
    rs={}
    for r in records:
        fields(r,["kind","index","time_ms"])
        k,i,t=r["kind"],r["index"],r["time_ms"]
        _require(isinstance(k,str) and k in expected and integer(i,1,len(expected[k])) and (k,i) not in rs,"Job invalide ou dupliqué")
        _require(number(t,0,horizon),"Horodatage invalide")
        rs[k,i]=r
    rows=[]; plots=[]; metrics={}
    for kind,period in (("TASK10",10),("TASK100",100),("EVENT",None)):
        xs=[]; ys=[];points=[];prev=None; deviations=[]
        for i in expected[kind]:
            r=rs.get((kind,i));release=(i-1)*period if period else 5+(i-1)*spacing
            if not r:
                rows.append(row(f"{kind} #{i}","Horodatage","Absent",False));prev=None;continue
            t=r["time_ms"]
            if period:
                start_ok=release<=t<release+period
                val=t-prev if prev is not None else None
                ok=start_ok and (val is None or abs(val-period)<=period*.05+1e-9)
                if val is not None:
                    xs.append(i);ys.append(val);deviations.append(abs(val-period))
                observed=f"Début {t:g} ms"+(f" · période {val:g} ms" if val is not None else "")
                target=f"Début dans période · {period} ms ±5 %"
                prev=t
            else:
                val=t-release;ok=0<=val<=20;xs.append(i);ys.append(val)
                target="Réponse 0–20 ms";observed=f"Latence {val:g} ms"
            item=row(f"{kind} #{i}",target,observed,ok,r);rows.append(item)
            if val is not None:points.append(dict(x=i,y=val,status=item["status"]))
        if period:metrics[f"gigue_max_{kind}_ms"]=max(deviations) if deviations else None
        else:metrics["latence_max_ms"]=max(ys) if ys else None
        plots.append(plot(kind,"Index","ms",[],points,[period*.95,period*1.05] if period else [20]))
    return rows,metrics,plots

def assess(obj):
    fields(obj,["format","profile","source","reference","complete","lost_records","records"])
    p,source=obj["profile"],obj["source"]
    _require(obj["format"]==FORMAT and isinstance(p,str) and p in PROFILES and source in ("SYNTHETIC","EXTERNAL_UNVERIFIED"),"Format, profil ou source invalide")
    _require(type(obj["complete"]) is bool and integer(obj["lost_records"],0,1000000),"État de capture invalide")
    records=obj["records"]
    _require(isinstance(records,list) and len(records)<=2000,"Nombre d'éléments invalide")
    rows,metrics,plots={"TP09":dma,"TP13":ultrasonic,"TP15":pid,"TP16":rtos}[p](obj["reference"],records)
    incomplete=not obj["complete"] or obj["lost_records"]>0
    if incomplete:
        for r in rows:r["status"]="INCONCLUSIF"
        for g in plots:
            for q in g["points"]:q["status"]="INCONCLUSIF"
    status=("INCONCLUSIF" if incomplete else "FAIL" if any(r["status"]=="FAIL" for r in rows)
            else "INCONCLUSIF" if any(r["status"]=="INCONCLUSIF" for r in rows) else "PASS")
    return dict(format=FORMAT+"-result",profile=p,source=source,reference=obj["reference"],
        complete=obj["complete"],lost_records=obj["lost_records"],expected_count=len(rows),observed_count=len(records),
        error_count=sum(r["status"]=="FAIL" for r in rows),status=status,records=rows,metrics=metrics,plots=plots,
        qualified=False,lab_outputs_enabled=False,limitation=LIMITATION)

def assess_bytes(raw):
    _require(len(raw)<=MAX_BYTES,"Fichier trop volumineux")
    def unique(pairs):
        obj={}
        for k,v in pairs:
            _require(k not in obj,"Clé JSON dupliquée");obj[k]=v
        return obj
    result=assess(json.loads(raw,object_pairs_hook=unique))
    result["source_sha256"]=hashlib.sha256(raw).hexdigest()
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description="Évaluation hors ligne TP09/13/15/16")
    p.add_argument("capture",type=Path);p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    try:
        if a.report and a.report.resolve()==a.capture.resolve():raise ValueError("Rapport distinct de la capture requis")
        with a.capture.open("rb") as f:result=assess_bytes(f.read(MAX_BYTES+1))
        if a.report:save(a.report,result)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0 if result["status"]=="PASS" else 2
    except (OSError,ValueError,TypeError) as exc:
        print(f"Capture refusée : {exc}");return 1

if __name__=="__main__":raise SystemExit(main())
