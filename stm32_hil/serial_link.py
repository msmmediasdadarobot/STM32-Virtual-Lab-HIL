"""Real mode L1: diagnostic handshake only, no ARM/START/SET operations."""
import time
from .protocol import Decoder, Frame, Kind, ProtocolError
from .safety import require_idle_if_status, STATUS_VERSION

def ports():
    from serial.tools import list_ports
    return [(p.device,p.description) for p in list_ports.comports()]

def probe(port: str, timeout=2.0, serial_factory=None):
    """HELLO/CAPS, no signal generation. Close after probe, no heartbeat needed."""
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    codec=Decoder()
    with serial_factory(port, baudrate=115200, timeout=.1, write_timeout=.5) as link:
        link.write(Frame.json(Kind.HELLO,1,{"client":"STM32 Virtual Lab HIL","version":1},flags=1).encode())
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            for frame in codec.feed(link.read(256)):
                if frame.kind==Kind.CAPS:
                    obj=frame.object()
                    if obj.get("device")!="STM32-Virtual-Lab-HIL" or obj.get("protocol")!=1:
                        raise ProtocolError("Le périphérique n'est pas une HIL v1 compatible")
                    return obj
    raise TimeoutError("Aucune réponse CAPS compatible (liaison fermée).")

def probe_many(port: str, count=100, timeout=2.0, serial_factory=None, interval=.05, gpio=False, adc=False, d1=False, on_sample=None, cancelled=None, d1_reference=True):
    """Sequential read-only HELLO/CAPS checks on one connection; no automatic retries.
    The v1 CAPS transmitter counter is independent of the HELLO request counter.
    """
    from statistics import mean
    if type(count) is not int or not 1<=count<=1000:
        raise ValueError("Nombre de dialogues hors plage (1–1000)")
    if not 0<timeout<=10 or not 0<=interval<=1:
        raise ValueError("Temporisation hors plage")
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    report={"requested":count,"attempted":0,"completed":0,"hil":None,
            "roundtrip_ms":None,"error":None}
    times=[]; previous_seq=None
    if sum(map(bool,(gpio,adc,d1)))>1:raise ValueError("Un seul diagnostic à la fois")
    if d1:report["d1"]={"pin":"PC7","mode":"preflight" if d1_reference else "dut_observation","reference_pin":"PC13" if d1_reference else None,"samples":[],"reference_samples":[],"time_us":[],"mismatches":0 if d1_reference else None,"stable_transitions":0,"verdict":"INCONCLUSIF"}
    if adc:report["adc"]={"channel":"ADC1_IN0_VREFINT","raw":[],"calibration":None,"vref_plus_mv":[],"verdict":"INCONCLUSIF"}
    if gpio:report["gpio"]={"pin":"PC13","samples":[],"transitions":0,"stable_transitions":0,"verdict":"INCONCLUSIF"}
    try:
        with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
            link.reset_input_buffer()
            codec=Decoder()
            for n in range(1,count+1):
                if cancelled is not None and cancelled():
                    report["cancelled"]=True
                    break
                report["attempted"]=n
                start=time.monotonic()
                request={"diagnostic":"d1_input"} if d1 else ({"diagnostic":"adc_vrefint"} if adc else ({"diagnostic":"gpio_input"} if gpio else {"client":"STM32 Virtual Lab HIL","version":1}))
                payload=Frame.json(Kind.HELLO,n,request,flags=1).encode()
                if link.write(payload)!=len(payload):
                    raise ProtocolError("Écriture série partielle")
                answer=None
                while time.monotonic()-start<timeout:
                    first=link.read(1)
                    if not first:continue
                    pending=min(getattr(link,"in_waiting",0),1024)
                    frames=codec.feed(first+(link.read(pending) if pending else b""))
                    if codec.errors:
                        raise ProtocolError("Trame de réponse corrompue")
                    if frames:
                        if len(frames)!=1 or frames[0].kind!=Kind.CAPS or frames[0].flags!=2:
                            raise ProtocolError("Réponse inattendue")
                        answer=frames[0];break
                if answer is None:
                    raise TimeoutError(f"CAPS manquante au dialogue {n}")
                caps=answer.object()
                if (caps.get("device")!="STM32-Virtual-Lab-HIL" or caps.get("protocol")!=1
                    or caps.get("qualified") is not False or caps.get("physical_outputs") is not False):
                    raise ProtocolError("CAPS non conforme au diagnostic verrouillé")
                if previous_seq is not None and answer.seq!=((previous_seq+1)&0xffffffff):
                    raise ProtocolError("Séquence CAPS discontinue (doublon ou perte)")
                if gpio:
                    raw=caps.pop("gpio_raw",None)
                    if caps.get("diagnostic_gpio")!="PC13" or type(raw) is not int or raw not in (0,1):
                        raise ProtocolError("Firmware GPIO v0.4 requis ; échantillon PC13 absent ou invalide")
                    levels=report["gpio"]["samples"]
                    if levels and levels[-1]!=raw:report["gpio"]["transitions"]+=1
                    levels.append(raw)
                if d1:
                    raw=caps.pop("d1_raw",None);ref=caps.pop("b1_raw",None)
                    if (caps.get("firmware") not in ("0.9.0-d1-input","0.22.0-universal-diag","0.31.0-universal-status") or caps.get("diagnostic_d1")!="PC7"
                        or caps.get("diagnostic_gpio")!="PC13" or caps.get("lab_outputs_enabled") is not False
                        or type(raw) is not int or raw not in (0,1) or type(ref) is not int or ref not in (0,1)):
                        raise ProtocolError("D1 : firmware ou échantillon invalide")
                    d=report["d1"]
                    if d["time_us"] and answer.time_us<d["time_us"][-1]:raise ProtocolError("Horloge HIL non monotone")
                if adc:
                    raw=caps.pop("adc_raw",None);cal=caps.pop("vrefint_cal",None)
                    if (caps.get("firmware")!="0.7.0-adc" or caps.get("diagnostic_adc")!="ADC1_IN0_VREFINT"
                        or caps.get("lab_outputs_enabled") is not False or caps.get("adc_error") is not None
                        or type(raw) is not int or not 1<=raw<=4095
                        or type(cal) is not int or not 1400<=cal<=1850):
                        raise ProtocolError("ADC VREFINT : échantillon ou calibration invalide")
                    a=report["adc"]
                    if a["calibration"] not in (None,cal):raise ProtocolError("Calibration VREFINT modifiée")
                    a["calibration"]=cal;a["raw"].append(raw);a["vref_plus_mv"].append(round(3000*cal/raw,2))
                if report["hil"] is not None and caps!=report["hil"]:
                    raise ProtocolError("CAPS modifiée pendant la campagne")
                if d1:
                    d["samples"].append(raw);d["time_us"].append(answer.time_us)
                    if d1_reference:
                        d["reference_samples"].append(ref);d["mismatches"]+=int(raw!=ref)
                previous_seq=answer.seq
                report["hil"]=caps
                report["completed"]=n
                times.append((time.monotonic()-start)*1000)
                if d1 and on_sample is not None:on_sample(answer.time_us,raw,ref if d1_reference else None)
                if n<count:time.sleep(interval)
    except (OSError,ValueError,TimeoutError) as exc:
        report["error"]=str(exc)
    if gpio:
        from itertools import groupby
        valid_runs=[level for level,group in groupby(report["gpio"]["samples"]) if sum(1 for _ in group)>=3]
        report["gpio"]["stable_transitions"]=sum(a!=b for a,b in zip(valid_runs,valid_runs[1:]))
        if report["completed"]==count and report["error"] is None and report["gpio"]["stable_transitions"]>=2:
            report["gpio"]["verdict"]="PASS"
    if d1:
        from itertools import groupby
        d=report["d1"]
        def stable_edges(values):
            runs=[level for level,group in groupby(values) if sum(1 for _ in group)>=3]
            return sum(a!=b for a,b in zip(runs,runs[1:]))
        d["stable_transitions"]=stable_edges(d["samples"])
        if d1_reference:
            d["reference_transitions"]=stable_edges(d["reference_samples"])
            d["agreement_pct"]=round(100*(len(d["samples"])-d["mismatches"])/len(d["samples"]),2) if d["samples"] else None
            if (report["completed"]==count and report["error"] is None and d["stable_transitions"]>=2
                and d["reference_transitions"]>=2 and d["agreement_pct"]>=95):
                d["verdict"]="PASS"
        else:
            d["reference_transitions"]=None;d["agreement_pct"]=None
            if report["completed"]==count and report["error"] is None:d["verdict"]="OBSERVATION"
    if adc and report["adc"]["vref_plus_mv"]:
        a=report["adc"];v=a["vref_plus_mv"]
        a["summary_mv"]={"min":min(v),"mean":round(mean(v),2),"max":max(v),"span":round(max(v)-min(v),2)}
        if report["completed"]==count and report["error"] is None and all(2800<=x<=3600 for x in v) and max(v)-min(v)<=50:
            a["verdict"]="PASS"
    if times:
        report["roundtrip_ms"]={k:round(v,3) for k,v in (("min",min(times)),("mean",mean(times)),("max",max(times)))}
    return report

def led_test(port, *, count=3, serial_factory=None, delay=.8, timeout=2.0, pwm=False, dac=False, g1=False, tp02=False, protected_verified=False, on_sample=None):
    """Fixed onboard LD2 test, HIL isolated. No arbitrary channel command."""
    if type(count) is not int or not 1<=count<=5 or not .6<=delay<=2 or not 0<timeout<=10:
        raise ValueError("Paramètres de test LED hors limites")
    if sum(map(bool,(pwm,dac,g1,tp02)))>1:raise ValueError("Un seul diagnostic actif à la fois")
    if dac and count!=3:raise ValueError("Trois codes DAC fixes requis")
    if tp02 and (protected_verified is not True or count!=1):raise ValueError("TP02 : confirmation électrique et une impulsion requises")
    if g1 or tp02:delay=max(delay,1.5)
    if pwm:
        if count!=3:raise ValueError("Trois rapports cycliques fixes requis")
        delay=max(delay,1.5)
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    report={"requested":count,"completed":0,"hil":None,"pulses":[],"error":None,"stop_ack":False,"hello_attempts":0}
    if tp02:
        from datetime import datetime, timezone
        from . import __version__
        report.update(kind="tp02_protected_pulse", application=__version__,port=port,
                      protection_operator_confirmed=protected_verified,started_utc=datetime.now(timezone.utc).isoformat())
    seq=0;previous=None
    def exchange(link,kind,payload=None):
        nonlocal seq,previous
        seq+=1
        frame=Frame.json(kind,seq,payload,flags=1) if payload is not None else Frame(kind,seq,flags=1)
        raw=frame.encode()
        if link.write(raw)!=len(raw):raise ProtocolError("Écriture partielle")
        codec=Decoder();deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            first=link.read(1)
            if not first:continue
            pending=min(getattr(link,"in_waiting",0),1024)
            frames=codec.feed(first+(link.read(pending) if pending else b""))
            if codec.errors:raise ProtocolError("Trame corrompue")
            if frames:
                if len(frames)!=1 or frames[0].flags!=2 or codec.buffer:
                    raise ProtocolError("Réponse inattendue")
                f=frames[0]
                if previous is not None and f.seq!=((previous+1)&0xffffffff):
                    raise ProtocolError("Séquence CAPS/ACK discontinue")
                previous=f.seq;obj=f.object()
                if kind==Kind.HELLO and f.kind==Kind.CAPS:return obj
                if f.kind==Kind.ACK and obj.get("seq")==seq and obj.get("code")=="OK":return obj
                raise ProtocolError("Commande refusée ou réponse non corrélée")
        raise TimeoutError("Aucune réponse à "+kind.name)
    def verify_caps(c,active=False):
        if not active:require_idle_if_status(c)
        elif c.get("firmware")==STATUS_VERSION and (c.get("safe_state")!="SAFE" or c.get("buffer_busy") is not False):raise ProtocolError("État actif incohérent")
        if tp02:
            if (c.get("device")!="STM32-Virtual-Lab-HIL" or c.get("protocol")!=1
                or c.get("firmware") not in ("0.14.0-tp02-pulse","0.22.0-universal-diag","0.31.0-universal-status") or c.get("diagnostic_tp02")!="PC6_PC7"
                or c.get("diagnostic_d1")!="PC7" or c.get("qualified") is not False
                or c.get("lab_outputs_enabled") is not False or c.get("channels")!=[]
                or c.get("physical_outputs") is not active or c.get("g1_idle") is not (not active)
                or type(c.get("d1_raw")) is not int or c["d1_raw"] not in (0,1)):
                raise ProtocolError("CAPS TP02 ou état de sortie non conforme")
            return
        if (c.get("device")!="STM32-Virtual-Lab-HIL" or c.get("protocol")!=1
            or c.get("firmware") not in (("0.13.0-g1-loopback",) if g1 else ("0.8.0-dac",) if dac else ("0.6.0-pwm","0.22.0-universal-diag","0.31.0-universal-status") if pwm else ("0.5.0-led-pulse","0.22.0-universal-diag","0.31.0-universal-status"))
            or c.get("diagnostic_g1" if g1 else ("diagnostic_dac" if dac else ("diagnostic_pwm" if pwm else "diagnostic_led")))!=("PC6_PC7" if g1 else ("DAC1_CH1_ADC2_IN17" if dac else ("TIM2_CH1_PA5" if pwm else "PA5")))
            or c.get("qualified") is not False or c.get("lab_outputs_enabled") is not False
            or c.get("physical_outputs") is not False or (g1 and c.get("g1_idle") is not True)):
            raise ProtocolError("Firmware diagnostic attendu, HIL inactive et isolée")
    try:
        with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
            # Allow the ST-LINK VCP to settle. Retry only the initial read-only
            # HELLO on timeout; never replay SET after any failed response.
            time.sleep(.2)
            hello={"diagnostic":"d1_input"} if tp02 else {"client":"STM32 Virtual Lab HIL","version":1}
            for attempt in range(1,4):
                report["hello_attempts"]=attempt
                link.reset_input_buffer()
                try:
                    caps=exchange(link,Kind.HELLO,hello)
                    break
                except TimeoutError:
                    if attempt==3:raise
                    previous=None
                    time.sleep(.2)
            verify_caps(caps);report["hil"]=caps
            def observe(stage,c):
                entry={"stage":stage,"d1":c["d1_raw"],"g1_active":c["physical_outputs"]}
                report.setdefault("observations",[]).append(entry)
                if on_sample is not None:on_sample(entry)
            if tp02:observe("before",caps)
            try:
                for i in range(count):
                    if tp02:
                        ack=exchange(link,Kind.SET,{"diagnostic":"tp02_pulse","protected_verified":True})
                        if ack.get("g1_raw")!=1 or ack.get("duration_ms")!=1200:
                            raise ProtocolError("Impulsion G1 non confirmée")
                        time.sleep(.15)
                        during=exchange(link,Kind.HELLO,hello);verify_caps(during,active=True);observe("during",during)
                        pulse={"index":i+1,"g1_raw":1,"d1_raw":during["d1_raw"]}
                    elif g1:
                        ack=exchange(link,Kind.SET,{"diagnostic":"g1_loopback","isolated":True})
                        if ack.get("g1_raw")!=1 or ack.get("d1_raw")!=1 or ack.get("duration_ms")!=1200:
                            raise ProtocolError("Relecture boucle locale PC6/PC7 non conforme")
                        pulse={"index":i+1,"g1_raw":1,"d1_raw":1}
                    elif dac:
                        code=(1024,2048,3072)[i]
                        ack=exchange(link,Kind.SET,{"diagnostic":"dac_loopback","dac_code":code,"isolated":True})
                        raw=ack.get("adc_raw")
                        if (ack.get("dac_code")!=code or type(raw) is not int or not 0<=raw<=4095
                            or ack.get("dac_disabled") is not True):
                            raise ProtocolError("Relecture ADC ou arrêt DAC non conforme")
                        pulse={"index":i+1,"dac_code":code,"adc_raw":raw,"error_lsb":raw-code,"dac_disabled":True}
                    elif pwm:
                        duty=(25,50,75)[i]
                        ack=exchange(link,Kind.SET,{"diagnostic":"pwm_led","duty_pct":duty,"isolated":True})
                        if (ack.get("duty_pct")!=duty or ack.get("frequency_hz_nominal")!=1000
                            or ack.get("duration_ms")!=1200 or ack.get("registers_ok") is not True):
                            raise ProtocolError("Registres TIM2 non conformes")
                        pulse={"index":i+1,"duty_pct":duty,"frequency_hz_nominal":1000,"registers_ok":True}
                    else:
                        ack=exchange(link,Kind.SET,{"diagnostic":"led_pulse","isolated":True})
                        if ack.get("led_raw")!=1 or ack.get("duration_ms")!=500:
                            raise ProtocolError("Lecture PA5 non conforme")
                        pulse={"index":i+1,"led_raw":1}
                    if not dac:time.sleep(delay)
                    after=exchange(link,Kind.HELLO,hello);verify_caps(after)
                    if tp02:observe("after",after)
                    report["pulses"].append(dict(pulse,auto_released=True))
                    report["completed"]=i+1
                    if i+1<count:time.sleep(.3)
            finally:
                # STOP must still be attempted even if a response was missing.
                # Drop prior seq expectation; STOP itself remains correlated by request seq.
                previous=None
                try:exchange(link,Kind.STOP);report["stop_ack"]=True
                except (OSError,ValueError,TimeoutError) as exc:report["error"]=f"STOP non confirmé : {exc}"
    except (OSError,ValueError,TimeoutError) as exc:
        report["error"]=str(exc)+(f"; {report['error']}" if report["error"] else "")
    if tp02:
        report["finished_utc"]=datetime.now(timezone.utc).isoformat()
        expected=[0,1,0]
        observed=[x["d1"] for x in report.get("observations",[])]
        report["tp02_observation"]="CONFORME_AUX_3_LECTURES" if (observed==expected and report["completed"]==1 and not report["error"] and report["stop_ack"]) else "INCONCLUSIF_OU_NON_CONFORME"
    if dac:
        p=report["pulses"]
        report["dac_verdict"]="PASS" if (report["completed"]==count and report["error"] is None and report["stop_ack"]
            and all(abs(x["error_lsb"])<=100 for x in p)
            and all(a["adc_raw"]<b["adc_raw"] for a,b in zip(p,p[1:]))) else "INCONCLUSIF"
    return report
