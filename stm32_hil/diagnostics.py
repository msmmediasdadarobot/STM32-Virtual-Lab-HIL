"""Read-only local VCP detection / HELLO-CAPS probe for the HIL board."""
import argparse
import json
import sys
from pathlib import Path
from .serial_link import probe

def inventory(comports=None):
    if comports is None:
        from serial.tools.list_ports import comports
    items=[]
    for p in comports():
        items.append(dict(port=p.device,description=p.description,
                          vid=p.vid,pid=p.pid,st_candidate=p.vid==0x0483))
    # macOS often shows both /dev/tty.* and /dev/cu.*; prefer callout.
    names={item["port"] for item in items}
    return [item for item in items if not (item["port"].startswith("/dev/tty.") and
            "/dev/cu."+item["port"][9:] in names)]

def choose(items, explicit=None, auto=False):
    if explicit:
        if not any(x["port"]==explicit for x in items):
            raise ValueError("Port absent de la liste locale")
        return explicit
    if auto:
        candidates=[x["port"] for x in items if x["st_candidate"]]
        if len(candidates)!=1:
            raise ValueError(f"{len(candidates)} port(s) ST détecté(s) : utiliser --port sur la HIL identifiée")
        return candidates[0]
    return None

def run(argv=None, *, scan=inventory, probe_fn=probe):
    parser=argparse.ArgumentParser(description="STM32 Virtual Lab HIL — diagnostic USB, sans activation")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--port",help="Port HIL explicitement identifié")
    group.add_argument("--auto",action="store_true",help="Tester seulement si un seul candidat USB ST")
    parser.add_argument("--report",type=Path,help="Enregistrer le résultat JSON localement")
    args=parser.parse_args(argv)
    report={"status":"inventory","ports":[],"hil":None}
    code=0
    try:
        items=scan();report["ports"]=items
        port=choose(items,args.port,args.auto)
        if port:
            report["selected_port"]=port
            caps=probe_fn(port)
            report["hil"]=caps
            if caps.get("qualified") is not False or caps.get("physical_outputs") is not False:
                raise ValueError("CAPS non conforme au diagnostic verrouillé (aucune activation envoyée)")
            report["status"]="hil_diagnostic_ok"
    except Exception as exc:
        report["status"]="error";report["error"]=str(exc);code=1
    data=json.dumps(report,ensure_ascii=False,indent=2)
    print(data)
    if args.report:
        try:args.report.write_text(data+"\n",encoding="utf-8")
        except OSError as exc:
            print(f"Rapport non enregistré : {exc}",file=sys.stderr);return 1
    return code

if __name__=="__main__":
    raise SystemExit(run())
