"""Physical qualification evidence, read-only preflight and offline TP02 review.

No command in this module activates outputs or grants permission to use hardware.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from . import __version__
from .diagnostics import choose
from .safety import classify, STATUS_VERSION
from .serial_link import probe_many

SCHEMA = 1
DIALOGUES = 3
STAGES = ("before", "after")

def utc():
    return datetime.now(timezone.utc).isoformat()

def inventory():
    from serial.tools.list_ports import comports
    output=[]
    for p in comports():
        serial=p.serial_number
        output.append({"port":p.device,"vid":p.vid,"pid":p.pid,
                       "st_candidate":p.vid==0x0483,
                       "usb_serial_sha256":hashlib.sha256(serial.encode()).hexdigest() if serial else None})
    names={p["port"] for p in output}
    return [p for p in output if not (p["port"].startswith("/dev/tty.") and "/dev/cu."+p["port"][9:] in names)]

def preflight(stage,*,port=None,auto=False,scan=inventory,probe=probe_many):
    if stage not in STAGES:raise ValueError("Étape invalide")
    result={"schema":SCHEMA,"kind":"hardware_preflight","source_kind":"new_measurements",
            "stage":stage,"application":__version__,"started_utc":utc(),"verdict":"INCONCLUSIF",
            "qualified":False,"lab_outputs_enabled":False}
    try:
        items=scan()
        selected=choose(items,port,auto)
        entry=next((p for p in items if p["port"]==selected),None)
        if not entry or entry["vid"]!=0x0483:raise ValueError("Port USB ST identifiable requis")
        result["usb"]=entry
        result["campaign"]=probe(selected,DIALOGUES)
        validate_preflight(result,require_pass=False)
        result["verdict"]="PASS_READ_ONLY"
    except Exception as exc:
        result["error"]=str(exc)
    result["finished_utc"]=utc()
    return result

def require(condition,msg):
    if not condition:raise ValueError(msg)

def validate_preflight(r,*,require_pass=True):
    require(r.get("kind")=="hardware_preflight" and r.get("schema")==SCHEMA and
            r.get("source_kind")=="new_measurements" and r.get("stage") in STAGES and
            r.get("qualified") is False and r.get("lab_outputs_enabled") is False,
            "Métadonnées préflight invalides")
    if require_pass:require(r.get("verdict")=="PASS_READ_ONLY" and not r.get("error"),"Préflight non concluant")
    usb=r["usb"]
    require(usb.get("vid")==0x0483 and isinstance(usb.get("port"),str),"Port ST invalide")
    c=r["campaign"]
    require(c.get("requested")==DIALOGUES and c.get("attempted")==DIALOGUES and c.get("completed")==DIALOGUES and
            c.get("error") is None and classify(c.get("hil"))=="SAFE_IDLE","Trois dialogues SAFE_IDLE requis")
    return usb

def instant(s):
    dt=datetime.fromisoformat(s)
    require(dt.tzinfo is not None,"Horodatage UTC requis")
    return dt

def review_tp02(before,pulse,after,*,protection_evidence):
    """Verify report consistency only; human electrical review remains mandatory."""
    a,b=validate_preflight(before),validate_preflight(after)
    require(before["stage"]=="before" and after["stage"]=="after","Ordre des rapports incorrect")
    require(a.get("usb_serial_sha256") and a["usb_serial_sha256"]==b.get("usb_serial_sha256") and
            a.get("pid")==b.get("pid") and a["port"]==b["port"],"Identité USB stable non établie")
    require(before.get("application")==pulse.get("application")==after.get("application")==__version__,
            "Même version PC requise")
    require(pulse.get("kind")=="tp02_protected_pulse" and pulse.get("port")==a["port"] and
            pulse.get("protection_operator_confirmed") is True,"Métadonnées TP02 incohérentes")
    require(instant(before["started_utc"])<=instant(before["finished_utc"])<=instant(pulse["started_utc"])<=
            instant(pulse["finished_utc"])<=instant(after["started_utc"])<=instant(after["finished_utc"]),
            "Chronologie déclarée incohérente")
    require(classify(pulse.get("hil"))=="SAFE_IDLE" and pulse["hil"].get("diagnostic_tp02")=="PC6_PC7" and
            pulse["hil"].get("diagnostic_d1")=="PC7" and pulse["hil"].get("d1_raw")==0,
            "État initial ou firmware de TP02 invalide")
    require(pulse.get("error") is None and pulse.get("requested")==1 and pulse.get("completed")==1 and
            pulse.get("stop_ack") is True,"Impulsion incomplète ou STOP non confirmé")
    obs=pulse.get("observations")
    require(isinstance(obs,list) and len(obs)==3,"Trois observations requises")
    for x,stage,level,active in zip(obs,("before","during","after"),(0,1,0),(False,True,False),strict=True):
        require(x.get("stage")==stage and type(x.get("d1")) is int and x["d1"]==level and
                x.get("g1_active") is active,"Séquence TP02 non conforme")
    pulses=pulse.get("pulses")
    require(isinstance(pulses,list) and len(pulses)==1 and pulses[0].get("index")==1 and
            pulses[0].get("g1_raw")==1 and pulses[0].get("d1_raw")==1 and
            pulses[0].get("auto_released") is True,"Impulsion non concordante")
    require(pulse.get("tp02_observation")=="CONFORME_AUX_3_LECTURES","Verdict source non conforme")
    p=Path(protection_evidence)
    require(p.is_file() and 0<p.stat().st_size<=32*1024*1024,"Dossier électrique non vide requis (32 Mio max)")
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    return {"schema":SCHEMA,"kind":"hardware_tp02_review","result_kind":"reproduced_calculation",
            "source_kind":"new_measurements","application":__version__,"firmware":STATUS_VERSION,
            "verdict":"PASS_TP02_REPORTS","qualified":False,"lab_outputs_enabled":False,
            "sequence":[0,1,0],"stop_ack":True,"postflight":"SAFE_IDLE","protection_evidence_sha256":digest,
            "limitation":"Cohérence des rapports uniquement ; protection, origine, identité et chronologie physiques à vérifier par le responsable."}

def write_report(path,data):
    with Path(path).open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    check=sub.add_parser("preflight",help="HELLO/CAPS seulement")
    check.add_argument("--stage",choices=STAGES,default="before")
    port=check.add_mutually_exclusive_group(required=True)
    port.add_argument("--port");port.add_argument("--auto",action="store_true")
    check.add_argument("--report",type=Path,required=True)
    review=sub.add_parser("review",help="Consolidation hors ligne des rapports TP02")
    for k in ("before","pulse","after","protection-evidence","report"):review.add_argument("--"+k,type=Path,required=True)
    args=p.parse_args(argv)
    if args.report.exists():p.error("Choisir un nouveau fichier de rapport, aucun écrasement")
    if args.command=="preflight":
        result=preflight(args.stage,port=args.port,auto=args.auto)
    else:
        paths=[args.before,args.pulse,args.after]
        try:
            data=[x.read_bytes() for x in paths]
            result=review_tp02(*(json.loads(x) for x in data),protection_evidence=args.protection_evidence)
            result["source_sha256"]={k:hashlib.sha256(x).hexdigest() for k,x in zip(("before","pulse","after"),data,strict=True)}
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            result={"kind":"hardware_tp02_review","verdict":"INCONCLUSIF","qualified":False,"lab_outputs_enabled":False,"error":str(exc)}
    write_report(args.report,result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["verdict"] in ("PASS_READ_ONLY","PASS_TP02_REPORTS") else 2

if __name__=="__main__":raise SystemExit(main())
