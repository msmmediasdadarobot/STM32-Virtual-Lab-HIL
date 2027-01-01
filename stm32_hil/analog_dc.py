"""Separated DC diagnosis, HIL only, no DUT."""
import argparse
import json
from pathlib import Path
from .analog_scope import capture,write_json

def main(argv=None):
    p=argparse.ArgumentParser(description="Diagnostic analogique DC séparé (HIL seule)")
    p.add_argument("--port",required=True)
    p.add_argument("--mode",choices=("ground","3v3","dac"),required=True)
    p.add_argument("--isolated",action="store_true")
    p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    if not a.isolated:p.error("HIL seule, DUT et boucle PA4–PA0 retirées ; --isolated requis")
    instructions={"ground":"PA0 → 1 kΩ → GND HIL","3v3":"PA0 → 1 kΩ → 3,3 V HIL (jamais 5 V)","dac":"PA4 libre, multimètre V DC rouge PA4/noir GND"}
    print(instructions[a.mode],flush=True)
    r=capture(a.port,isolated=True,mode=a.mode)
    if a.report:write_json(a.report,r)
    print(json.dumps({k:v for k,v in r.items() if k not in ("time_us","adc_raw")},ensure_ascii=False,indent=2))
    return 0 if r["verdict"] in ("PASS","MESURE_MULTIMETRE_REQUISE") else 1
if __name__=="__main__":raise SystemExit(main())
