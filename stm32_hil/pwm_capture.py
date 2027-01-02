"""Fixed local PWM loopback preflight; not a general signal generator."""
from .safety import require_idle_if_status
import argparse
import json
import time
from pathlib import Path
from .protocol import Decoder, Frame, Kind, ProtocolError

DUTIES=(25,50,75)

def measure(port,*,isolated=False,serial_factory=None,timeout=2.0):
    if isolated is not True:
        raise ValueError("Confirmer HIL seule, PA5 vers PA8 via 1–4,7 kΩ, DUT déconnectée")
    if not 0<timeout<=10: raise ValueError("Temporisation invalide")
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    report=dict(mode="hil_pwm_capture_loopback",requested=3,completed=0,hil=None,
                measurements=[],stop_ack=False,error=None,verdict="INCONCLUSIF")
    try:
        with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
            seq=0
            def exchange(kind,payload,expected):
                nonlocal seq
                seq+=1
                frame=Frame.json(kind,seq,payload,flags=1).encode()
                if link.write(frame)!=len(frame): raise ProtocolError("Écriture partielle")
                decoder=Decoder();end=time.monotonic()+timeout
                while time.monotonic()<end:
                    b=link.read(1)
                    if not b:continue
                    n=min(getattr(link,"in_waiting",0),1024)
                    frames=decoder.feed(b+(link.read(n) if n else b""))
                    if decoder.errors:raise ProtocolError("Trame corrompue")
                    if frames:
                        if len(frames)!=1 or decoder.buffer or frames[0].flags!=2:raise ProtocolError("Réponse inattendue")
                        f=frames[0];obj=f.object()
                        if f.kind!=expected:raise ProtocolError(f"Réponse {f.kind.name} : {obj.get('code','inconnue')}")
                        if expected==Kind.ACK and (obj.get("seq")!=seq or obj.get("code")!="OK"):raise ProtocolError("ACK invalide")
                        return obj
                raise TimeoutError(f"Aucune réponse à {kind.name}")
            time.sleep(.2);link.reset_input_buffer()
            caps=exchange(Kind.HELLO,{},Kind.CAPS)
            if (caps.get("device")!="STM32-Virtual-Lab-HIL" or caps.get("protocol")!=1
                or caps.get("firmware") not in ("0.18.0-pwm-capture","0.22.0-universal-diag","0.31.0-universal-status") or caps.get("diagnostic_pwm_capture")!="PA5_TIM2_PA8_TIM1"
                or caps.get("qualified") is not False or caps.get("physical_outputs") is not False
                or caps.get("lab_outputs_enabled") is not False or caps.get("channels")!=[]):
                raise ProtocolError("Firmware 0.18.0 ou 0.22.0 verrouillé requis ; aucune activation envoyée")
            report["hil"]=caps
            require_idle_if_status(caps)
            try:
                for duty in DUTIES:
                    obj=exchange(Kind.SET,dict(diagnostic="pwm_capture",duty_pct=duty,isolated=True),Kind.ACK)
                    p,h=obj.get("period_ticks"),obj.get("high_ticks")
                    if (obj.get("duty_pct")!=duty or obj.get("output_released") is not True
                        or type(p) is not int or type(h) is not int or not 0<h<p<=65535):
                        raise ProtocolError("Capture PWM invalide")
                    measured=100*h/p
                    report["measurements"].append(dict(duty_reference_pct=duty,period_ticks=p,high_ticks=h,
                        period_us_nominal=p,high_us_nominal=h,frequency_hz_nominal=1e6/p,duty_measured_pct=measured,
                        output_released=True,verdict="PASS" if 990<=p<=1010 and abs(measured-duty)<=1 else "FAIL"))
                    report["completed"]+=1
            finally:
                try:
                    link.reset_input_buffer()
                    exchange(Kind.STOP,{},Kind.ACK)
                    report["stop_ack"]=True
                except Exception as exc:
                    report["error"]="STOP non confirmé : "+str(exc)
    except Exception as exc:
        report["error"]=str(exc)+(("; "+report["error"]) if report["error"] else "")
    if not report["error"] and report["completed"]==3 and report["stop_ack"]:
        report["verdict"]="PASS" if all(x["verdict"]=="PASS" for x in report["measurements"]) else "FAIL"
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description="Recette locale PA5 vers PA8 via résistance (HIL seule)")
    p.add_argument("--port",required=True);p.add_argument("--isolated",action="store_true")
    p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    if not a.isolated:p.error("--isolated requis : HIL seule, PA5 → 1–4,7 kΩ → PA8, DUT déconnectée")
    r=measure(a.port,isolated=True)
    data=json.dumps(r,ensure_ascii=False,indent=2)
    print(data)
    if a.report:a.report.write_text(data+"\n",encoding="utf-8")
    return 0 if r["verdict"]=="PASS" else 1 if r["error"] else 2

if __name__=="__main__":raise SystemExit(main())
