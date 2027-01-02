"""Local DAC→ADC analog scope receipt (no DUT, no continuous output)."""
from .safety import require_idle_if_status
import argparse
import csv
import json
import struct
import time
from pathlib import Path
from statistics import mean, median
from .protocol import Decoder, Frame, Kind, ProtocolError

COUNT=1000
PAGE=100
RECORD=struct.Struct("<IH")

def summarize(t,adc):
    if (len(t)!=COUNT or len(adc)!=COUNT or t[0]!=0
        or any(type(v) is not int or not 0<=v<=4095 for v in adc)):
        raise ProtocolError("Échantillons ADC invalides")
    gaps=[b-a for a,b in zip(t,t[1:])]
    if min(gaps)<=0:raise ProtocolError("Horodatages non croissants")
    low=[v for i,v in enumerate(adc) if (i//50)%2==0 and i%50>=3]
    high=[v for i,v in enumerate(adc) if (i//50)%2==1 and i%50>=3]
    rise=[t[i] for i in range(1,COUNT) if adc[i-1]<2048<=adc[i]]
    fall=[t[i] for i in range(1,COUNT) if adc[i-1]>=2048>adc[i]]
    frequency=1e6/median([b-a for a,b in zip(rise,rise[1:])]) if len(rise)>=2 else None
    avg=mean(gaps)
    timing=min(gaps)>=900 and max(gaps)<=1100 and 990<=avg<=1010
    levels=all(abs(v-1024)<=120 for v in low) and all(abs(v-3072)<=120 for v in high)
    wave_ok=len(rise)==10 and len(fall)==9 and frequency is not None and 9.9<=frequency<=10.1
    min_code,max_code=min(adc),max(adc)
    near_low=sum(v<=1 for v in adc);near_high=sum(v>=4094 for v in adc)
    # Raw peak-to-peak is always nonnegative; phase medians describe the
    # commanded DAC windows and need not be ordered if the loopback fails.
    mains_like=(not levels and frequency is not None and
                (49<=frequency<=51 or 59<=frequency<=61) and near_low+near_high>=COUNT//10)
    return dict(sample_count=COUNT,duration_s=t[-1]/1e6,sample_rate_hz_nominal=1e6/avg,
        min_gap_us=min(gaps),mean_gap_us=avg,max_gap_us=max(gaps),timing_ok=timing,
        low_code_median=median(low),high_code_median=median(high),levels_ok=levels,
        low_v_nominal=median(low)*3.3/4095,high_v_nominal=median(high)*3.3/4095,
        sample_min_code=min_code,sample_max_code=max_code,
        sample_min_v_nominal=min_code*3.3/4095,sample_max_v_nominal=max_code*3.3/4095,
        vpp_nominal=(max_code-min_code)*3.3/4095,
        phase_delta_v_nominal=(median(high)-median(low))*3.3/4095,
        near_zero_count=near_low,near_full_scale_count=near_high,
        mains_like_interference=mains_like,
        frequency_hz_nominal=frequency,rising_edges=len(rise),falling_edges=len(fall),
        verdict="PASS" if timing and levels and wave_ok else "FAIL")

def summarize_dc(t,adc,level):
    if level not in ("ground","3v3"):raise ValueError("Référence invalide")
    r=summarize(t,adc)
    target=0 if level=="ground" else 4095
    ok=all(abs(v-target)<=120 for v in adc)
    return dict(sample_count=COUNT,timing_ok=r["timing_ok"],min_code=min(adc),
        median_code=median(adc),max_code=max(adc),median_v_nominal=median(adc)*3.3/4095,
        expected_code=target,levels_ok=ok,verdict="PASS" if ok and r["timing_ok"] else "FAIL")

def capture(port,*,isolated=False,serial_factory=None,timeout=3.0,mode="loopback"):
    if mode not in ("loopback","ground","3v3","dac"):raise ValueError("Mode invalide")
    if isolated is not True:raise ValueError("Confirmer HIL seule, PA4 → 1–4,7 kΩ → PA0")
    if not 1.5<=timeout<=10:raise ValueError("Temporisation invalide")
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    r=dict(mode="hil_analog_scope_"+mode,requested=0 if mode=="dac" else COUNT,completed=0,hil=None,
           time_us=[],adc_raw=[],summary=None,output_released=False,stop_ack=False,error=None,verdict="INCONCLUSIF")
    try:
        with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
            seq=0;last=None
            def exchange(kind,payload,expected):
                nonlocal seq,last
                seq+=1
                raw=Frame.json(kind,seq,payload,flags=1).encode()
                if link.write(raw)!=len(raw):raise ProtocolError("Écriture partielle")
                decoder=Decoder();end=time.monotonic()+timeout
                while time.monotonic()<end:
                    b=link.read(1)
                    if not b:continue
                    n=min(getattr(link,"in_waiting",0),1024)
                    fs=decoder.feed(b+(link.read(n) if n else b""))
                    if decoder.errors:raise ProtocolError("Trame corrompue")
                    if fs:
                        if len(fs)!=1 or decoder.buffer or fs[0].flags!=2:raise ProtocolError("Réponse inattendue")
                        f=fs[0]
                        if f.kind!=expected:raise ProtocolError(f"Réponse {f.kind.name}")
                        if last is not None and f.seq!=(last+1)&0xffffffff:raise ProtocolError("Séquence discontinue")
                        last=f.seq
                        if expected==Kind.ACK:
                            obj=f.object()
                            if obj.get("seq")!=seq or obj.get("code")!="OK":raise ProtocolError("ACK invalide")
                        return f
                raise TimeoutError(f"Aucune réponse à {kind.name}")
            time.sleep(.2);link.reset_input_buffer()
            caps=exchange(Kind.HELLO,{},Kind.CAPS).object()
            if (caps.get("device")!="STM32-Virtual-Lab-HIL" or caps.get("protocol")!=1
                or caps.get("firmware") not in ("0.20.0-analog-scope","0.21.0-analog-dc","0.22.0-universal-diag","0.31.0-universal-status") or caps.get("diagnostic_scope")!="PA4_DAC1_PA0_ADC1_1KHZ"
                or caps.get("qualified") is not False or caps.get("physical_outputs") is not False
                or caps.get("lab_outputs_enabled") is not False or caps.get("channels")!=[]):
                raise ProtocolError("Firmware analogique verrouillé requis ; aucune activation envoyée")
            if mode!="loopback" and (caps.get("firmware") not in ("0.21.0-analog-dc","0.22.0-universal-diag","0.31.0-universal-status") or caps.get("diagnostic_dc") is not True):
                raise ProtocolError("Firmware 0.21.0 ou 0.22.0 requis")
            r["hil"]=caps
            require_idle_if_status(caps)
            try:
                if mode=="dac":
                    f=exchange(Kind.SET,dict(diagnostic="scope_dac_dc",isolated=True),Kind.ACK)
                    if f.object().get("dac_code")!=2048 or f.object().get("duration_ms")!=8000:
                        raise ProtocolError("ACK DAC incohérent")
                    print("Mesurer PA4 / GND maintenant : 1,65 V nominal pendant 8 s.",flush=True)
                    time.sleep(8.3)
                    idle=exchange(Kind.HELLO,{},Kind.CAPS).object()
                    if idle!=caps:raise ProtocolError("Retour au repos non confirmé")
                    r["output_released"]=True
                    r["summary"]=dict(dac_code=2048,expected_v_nominal=2048*3.3/4095,
                        duration_ms=8000,verdict="MESURE_MULTIMETRE_REQUISE")
                else:
                    f=exchange(Kind.SET,dict(diagnostic="scope_loopback" if mode=="loopback" else "scope_adc_dc",isolated=True),Kind.STATUS)
                    if len(f.payload)!=3 or struct.unpack("<HB",f.payload)!=(COUNT,1):
                        raise ProtocolError("Capture incomplète ou DAC non libéré")
                    r["output_released"]=True
                    t=r["time_us"];adc=r["adc_raw"]
                    while len(t)<COUNT:
                        f=exchange(Kind.HELLO,dict(diagnostic="scope_next"),Kind.SAMPLES)
                        if len(f.payload)<4:raise ProtocolError("Page tronquée")
                        first,n=struct.unpack_from("<HH",f.payload)
                        if first!=len(t) or n!=min(PAGE,COUNT-first) or len(f.payload)!=4+n*RECORD.size:
                            raise ProtocolError("Page invalide")
                        for stamp,value in RECORD.iter_unpack(f.payload[4:]):
                            if value>4095 or (t and stamp<=t[-1]) or (not t and stamp):raise ProtocolError("Échantillon invalide")
                            t.append(stamp);adc.append(value)
                        r["completed"]=len(t)
                    r["summary"]=summarize(t,adc) if mode=="loopback" else summarize_dc(t,adc,mode)
            finally:
                try:
                    link.reset_input_buffer()
                    last=None # STOP may follow a lost/invalid response
                    exchange(Kind.STOP,{},Kind.ACK)
                    r["stop_ack"]=True
                except Exception as exc:r["error"]="STOP non confirmé : "+str(exc)
    except Exception as exc:
        r["error"]=str(exc)+(("; "+r["error"]) if r["error"] else "")
    if r["summary"] and r["stop_ack"] and not r["error"]:
        r["verdict"]=r["summary"]["verdict"]
    return r

def write_csv(path,r):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(["time_us","adc_raw","voltage_nominal_v"])
        w.writerows((t,a,a*3.3/4095) for t,a in zip(r["time_us"],r["adc_raw"],strict=True))

def write_json(path,r):
    Path(path).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def main(argv=None):
    p=argparse.ArgumentParser(description="Oscilloscope analogique local PA4→PA0 (HIL seule)")
    p.add_argument("--port",required=True);p.add_argument("--isolated",action="store_true")
    p.add_argument("--report",type=Path);p.add_argument("--csv",type=Path)
    a=p.parse_args(argv)
    if not a.isolated:p.error("--isolated requis : HIL seule, PA4 → résistance → PA0, DUT déconnectée")
    r=capture(a.port,isolated=True)
    if a.report:write_json(a.report,r)
    if a.csv:write_csv(a.csv,r)
    print(json.dumps({k:v for k,v in r.items() if k not in ("time_us","adc_raw")},ensure_ascii=False,indent=2))
    return 0 if r["verdict"]=="PASS" else 1 if r["error"] else 2

if __name__=="__main__":raise SystemExit(main())
