"""Read-only local VCP detection / HELLO-CAPS probe for the HIL board."""
import argparse
import json
import sys
from pathlib import Path
from .serial_link import probe, probe_many, led_test
from .safety import classify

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

def run(argv=None, *, scan=inventory, probe_fn=probe, repeat_fn=probe_many, led_fn=led_test):
    parser=argparse.ArgumentParser(description="STM32 Virtual Lab HIL — diagnostic USB, sans activation")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--port",help="Port HIL explicitement identifié")
    group.add_argument("--auto",action="store_true",help="Tester seulement si un seul candidat USB ST")
    active=parser.add_mutually_exclusive_group()
    active.add_argument("--g1-test",action="store_true",help="Boucle locale PC6 vers PC7 via résistance, HIL seule, DUT déconnectée")
    active.add_argument("--dac-test",action="store_true",help="DAC1_CH1 vers ADC2_IN17, boucle interne, HIL seule")
    active.add_argument("--pwm-test",action="store_true",help="PWM TIM2/LD2 25/50/75 %, HIL seule")
    active.add_argument("--led-test",action="store_true",help="Trois impulsions LD2/PA5, HIL seule")
    parser.add_argument("--isolated",action="store_true",help="Confirmer HIL seule sans DUT ni shield (boucle locale résistive uniquement pour --g1-test)")
    parser.add_argument("--d1-test",action="store_true",help="Pré-recette D1 PC7 relié à B1/PC13 via résistance sur HIL seule")
    parser.add_argument("--adc-test",action="store_true",help="Lire ADC1_IN0 VREFINT (sans fils)")
    parser.add_argument("--button",action="store_true",help="Échantillonner PC13/B1 en lecture seule avec firmware GPIO 0.4")
    parser.add_argument("--safety",action="store_true",help="Lire et classifier SAFE/FAULT, sans activation")
    parser.add_argument("--repeat",type=int,default=1,help="Nombre de dialogues HELLO/CAPS (1–1000)")
    parser.add_argument("--report",type=Path,help="Enregistrer le résultat JSON localement")
    args=parser.parse_args(argv)
    active_test=args.led_test or args.pwm_test or args.dac_test or args.g1_test
    if args.safety and (active_test or args.button or args.d1_test or args.adc_test or args.repeat!=1 or not (args.port or args.auto)):parser.error("--safety nécessite --port ou --auto, sans autre test")
    if active_test and (not args.isolated or not args.port or args.button or args.adc_test or args.d1_test or args.repeat!=1):parser.error("Le test actif nécessite --isolated et --port, sans --button ni --repeat")
    if args.isolated and not active_test:parser.error("--isolated nécessite --led-test, --pwm-test, --dac-test ou --g1-test")
    if not 1<=args.repeat<=1000:parser.error("--repeat doit être compris entre 1 et 1000")
    if args.d1_test and (args.adc_test or args.button or args.repeat<6 or not args.port):parser.error("--d1-test nécessite --port et --repeat (au moins 6), sans autres tests")
    if args.adc_test and (args.button or args.repeat<2 or not args.port):parser.error("--adc-test nécessite --port et --repeat (au moins 2), sans --button")
    if args.button and args.repeat<2:parser.error("--button nécessite --repeat (au moins 2)")
    if args.repeat>1 and not (args.port or args.auto):parser.error("--repeat nécessite --port ou --auto")
    report={"status":"inventory","ports":[],"hil":None}
    code=0
    try:
        items=scan();report["ports"]=items
        port=choose(items,args.port,args.auto)
        if port:
            report["selected_port"]=port
            if active_test:
                campaign=led_fn(port,g1=True) if args.g1_test else led_fn(port,dac=True) if args.dac_test else (led_fn(port,pwm=True) if args.pwm_test else led_fn(port))
                report["campaign"]=campaign
                report["hil"]=campaign["hil"]
                if campaign["error"] or campaign["completed"]!=campaign["requested"] or not campaign["stop_ack"]:
                    raise ValueError(campaign["error"] or "Test LD2 incomplet")
                if args.dac_test:
                    report["status"]="hil_dac_test_ok" if campaign["dac_verdict"]=="PASS" else "hil_dac_test_inconclusive"
                    if report["status"]!="hil_dac_test_ok":code=2
                else:report["status"]="hil_g1_test_ok" if args.g1_test else ("hil_pwm_test_ok" if args.pwm_test else "hil_led_test_ok")
                caps=campaign["hil"]
            elif args.repeat>1:
                campaign=repeat_fn(port,args.repeat,d1=True) if args.d1_test else (repeat_fn(port,args.repeat,adc=True) if args.adc_test else (repeat_fn(port,args.repeat,gpio=True) if args.button else repeat_fn(port,args.repeat)))
                report["campaign"]=campaign
                report["hil"]=campaign["hil"]
                if campaign["error"] is not None or campaign["completed"]!=args.repeat:
                    raise ValueError(campaign["error"] or "Campagne incomplète")
                caps=campaign["hil"]
            else:
                caps=probe_fn(port)
                report["hil"]=caps
            if args.safety:
                report["safety"]=classify(caps)
                report["status"]="hil_safety_idle" if report["safety"]=="SAFE_IDLE" else "hil_safety_not_ready"
                code=0 if report["safety"]=="SAFE_IDLE" else 2
            elif caps.get("qualified") is not False or caps.get("physical_outputs") is not False:
                raise ValueError("CAPS non conforme au diagnostic verrouillé (aucune activation envoyée)")
            if args.safety or active_test:pass
            elif args.d1_test:
                report["status"]="hil_d1_preflight_ok" if campaign["d1"]["verdict"]=="PASS" else "hil_d1_preflight_inconclusive"
                if report["status"]!="hil_d1_preflight_ok":code=2
            elif args.adc_test:
                report["status"]="hil_adc_test_ok" if campaign["adc"]["verdict"]=="PASS" else "hil_adc_test_inconclusive"
                if report["status"]!="hil_adc_test_ok":code=2
            elif args.button:
                report["status"]="hil_gpio_input_ok" if campaign["gpio"]["verdict"]=="PASS" else "hil_gpio_input_inconclusive"
                if report["status"]!="hil_gpio_input_ok":code=2
            else:report["status"]="hil_diagnostic_ok"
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
