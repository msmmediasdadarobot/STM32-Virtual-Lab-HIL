"""Read-only buffered capture of 12,000 simultaneous GPIO snapshots."""
from .safety import require_idle_if_status
import argparse
import csv
import json
import struct
import sys
import time
from pathlib import Path
from statistics import mean
from .protocol import Decoder,Frame,Kind,ProtocolError

COUNT=12000
PAGE=120
RECORD=struct.Struct("<IB")

def summarize(t,bits):
    if len(t)!=COUNT or len(bits)!=COUNT or t[0]!=0 or any(x not in (0,1,2,3) for x in bits):
        raise ProtocolError("Capture tamponnée incohérente")
    gaps=[b-a for a,b in zip(t,t[1:])]
    if min(gaps)<=0:raise ProtocolError("Horodatages non croissants")
    b1=[(x>>1)&1 for x in bits]
    # Ignore short runs (<20 samples) for local button preflight.
    runs=[]
    for level in b1:
        if runs and runs[-1][0]==level:runs[-1][1]+=1
        else:runs.append([level,1])
    stable=[level for level,n in runs if n>=20]
    transitions=sum(a!=b for a,b in zip(stable,stable[1:]))
    avg=mean(gaps)
    timing_ok=min(gaps)>=500 and max(gaps)<=1500 and 990<=avg<=1010
    return dict(sample_count=len(t),duration_s=t[-1]/1e6,sample_rate_hz=1e6/avg,
                min_gap_us=min(gaps),mean_gap_us=avg,max_gap_us=max(gaps),
                timing_ok=timing_ok,b1_stable_transitions=transitions,
                verdict="PASS" if timing_ok and transitions>=2 else "INCONCLUSIF")

class CaptureCancelled(Exception):
    """Host cancelled; any ongoing isolated acquisition stops at its fixed limit."""

def capture(port,*,isolated=False,serial_factory=None,timeout=2.0,poll_interval=.25,on_start=None,on_progress=None,cancelled=None):
    if isolated is not True:raise ValueError("Confirmer HIL seule, sans DUT ni câblage")
    if not 0<timeout<=10 or not 0<=poll_interval<=1:raise ValueError("Temporisation invalide")
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    report={"mode":"hil_buffered_b1","requested":COUNT,"completed":0,"error":None,"hil":None}
    t=[];bits=[];seq=0;last=None
    def check_cancel():
        if cancelled and cancelled():raise CaptureCancelled("Capture PC annulée ; la HIL termine seule sa capture limitée.")
    check_cancel()
    with serial_factory(port,baudrate=115200,timeout=.05,write_timeout=.5) as link:
        def exchange(command,kind):
            nonlocal seq,last
            check_cancel()
            seq+=1
            raw=Frame.json(Kind.HELLO,seq,{"diagnostic":command},flags=1).encode()
            if link.write(raw)!=len(raw):raise ProtocolError("Écriture partielle")
            decoder=Decoder();end=time.monotonic()+timeout
            while time.monotonic()<end:
                check_cancel()
                first=link.read(1)
                if not first:continue
                n=min(getattr(link,"in_waiting",0),1024)
                frames=decoder.feed(first+(link.read(n) if n else b""))
                if decoder.errors:raise ProtocolError("Trame corrompue")
                if frames:
                    if len(frames)!=1 or decoder.buffer or frames[0].kind!=kind or frames[0].flags!=2:
                        raise ProtocolError("Réponse inattendue")
                    f=frames[0]
                    if last is not None and f.seq!=(last+1)&0xffffffff:raise ProtocolError("Séquence discontinue")
                    last=f.seq;return f
            raise TimeoutError("Aucune réponse "+command)
        def status(frame):
            if len(frame.payload)!=3:raise ProtocolError("Longueur STATUS incorrecte")
            state,n=struct.unpack("<BH",frame.payload)
            if state not in (0,1,2) or n>COUNT or (state==2 and n!=COUNT):raise ProtocolError("STATUS incohérent")
            return state,n
        time.sleep(.2);link.reset_input_buffer()
        caps=exchange("buffer_identify",Kind.CAPS).object()
        if (caps.get("device")!="STM32-Virtual-Lab-HIL" or caps.get("protocol")!=1
            or caps.get("firmware") not in ("0.16.0-buffered","0.22.0-universal-diag","0.31.0-universal-status") or caps.get("diagnostic_buffer")!="D1_B1_1KHZ"
            or caps.get("qualified") is not False or caps.get("physical_outputs") is not False
            or caps.get("lab_outputs_enabled") is not False or caps.get("channels")!=[]):
            raise ProtocolError("Firmware tamponné verrouillé requis")
        report["hil"]=caps
        require_idle_if_status(caps)
        state,n=status(exchange("buffer_start",Kind.STATUS))
        if state!=1:raise ProtocolError("Acquisition non démarrée")
        if on_start:on_start()
        if on_progress:on_progress("acquisition",n,COUNT)
        end=time.monotonic()+18
        previous=n
        while state!=2:
            if time.monotonic()>=end:raise TimeoutError("Acquisition tamponnée non terminée")
            time.sleep(poll_interval)
            state,n=status(exchange("buffer_status",Kind.STATUS))
            if state==0 or n<previous:raise ProtocolError("Acquisition interrompue")
            previous=n
            if on_progress:on_progress("acquisition",n,COUNT)
        while len(t)<COUNT:
            f=exchange("buffer_next",Kind.SAMPLES)
            if len(f.payload)<4:raise ProtocolError("Page tronquée")
            start,n=struct.unpack_from("<HH",f.payload)
            if start!=len(t) or n!=min(PAGE,COUNT-start) or len(f.payload)!=4+n*RECORD.size:
                raise ProtocolError("Page manquante, dupliquée ou invalide")
            for stamp,level in RECORD.iter_unpack(f.payload[4:]):
                if level>3 or (t and stamp<=t[-1]) or (not t and stamp!=0):
                    raise ProtocolError("Échantillon invalide")
                t.append(stamp);bits.append(level)
            if on_progress:on_progress("transfert",len(t),COUNT)
    check_cancel()
    report.update(completed=len(t),time_us=t,b1_pc13=[(x>>1)&1 for x in bits],
                  d1_pc7_unconnected=[x&1 for x in bits],summary=summarize(t,bits))
    return report

def write_csv(path,report):
    with Path(path).open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f);writer.writerow(["time_us","b1_pc13","d1_pc7_unconnected"])
        writer.writerows(zip(report["time_us"],report["b1_pc13"],report["d1_pc7_unconnected"],strict=True))

def write_json(path,report):
    Path(path).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

def main(argv=None):
    p=argparse.ArgumentParser(description="Recette tamponnée HIL seule, sans sortie active")
    p.add_argument("--port",required=True);p.add_argument("--isolated",action="store_true")
    p.add_argument("--report",type=Path);p.add_argument("--csv",type=Path)
    a=p.parse_args(argv)
    if not a.isolated:p.error("--isolated requis : HIL seule, DUT et câblage retirés")
    try:
        def started():print("Capture démarrée (12 s) : appuyer et relâcher B1 plusieurs fois.",file=sys.stderr,flush=True)
        r=capture(a.port,isolated=True,on_start=started)
        if a.report:write_json(a.report,r)
        if a.csv:write_csv(a.csv,r)
        print(json.dumps({k:v for k,v in r.items() if k not in ("time_us","b1_pc13","d1_pc7_unconnected")},indent=2))
        return 0 if r["summary"]["verdict"]=="PASS" else 2
    except (OSError,ValueError,TimeoutError) as exc:
        print(json.dumps({"status":"error","error":str(exc)},ensure_ascii=False));return 1
if __name__=="__main__":raise SystemExit(main())
