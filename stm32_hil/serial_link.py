"""Real mode L1: diagnostic handshake only, no ARM/START/SET operations."""
import time
from .protocol import Decoder, Frame, Kind, ProtocolError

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

def probe_many(port: str, count=100, timeout=2.0, serial_factory=None, interval=.05, gpio=False):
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
    if gpio:report["gpio"]={"pin":"PC13","samples":[],"transitions":0,"stable_transitions":0,"verdict":"INCONCLUSIF"}
    try:
        with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
            link.reset_input_buffer()
            codec=Decoder()
            for n in range(1,count+1):
                report["attempted"]=n
                start=time.monotonic()
                request={"diagnostic":"gpio_input"} if gpio else {"client":"STM32 Virtual Lab HIL","version":1}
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
                if report["hil"] is not None and caps!=report["hil"]:
                    raise ProtocolError("CAPS modifiée pendant la campagne")
                previous_seq=answer.seq
                report["hil"]=caps
                report["completed"]=n
                times.append((time.monotonic()-start)*1000)
                if n<count:time.sleep(interval)
    except (OSError,ValueError,TimeoutError) as exc:
        report["error"]=str(exc)
    if gpio:
        from itertools import groupby
        valid_runs=[level for level,group in groupby(report["gpio"]["samples"]) if sum(1 for _ in group)>=3]
        report["gpio"]["stable_transitions"]=sum(a!=b for a,b in zip(valid_runs,valid_runs[1:]))
        if report["completed"]==count and report["error"] is None and report["gpio"]["stable_transitions"]>=2:
            report["gpio"]["verdict"]="PASS"
    if times:
        report["roundtrip_ms"]={k:round(v,3) for k,v in (("min",min(times)),("mean",mean(times)),("max",max(times)))}
    return report
