"""Deterministic synthetic campaigns; independent of DUT and connected instruments."""
import json
from . import pwm_assessment as pwm
from . import analog_assessment as analog

from . import bus_assessment as bus
from . import advanced_assessment as adv

PROFILES = ("TP06", "TP07", "TP08", "TP09", "TP10", "TP11", "TP12", "TP13", "TP14", "TP15", "TP16")

def make(profile, faulty=False):
    if profile in adv.PROFILES:
        records=[]
        if profile=="TP09":
            reference={"v1":.5,"v2":2.5}
            for i in range(1,101):
                if faulty and i==50:continue
                v=(.5,2.5) if ((i-1)//10)%2==0 else (2.5,.5)
                pair=[round(x*4095/3.3) for x in v]
                records.append(dict(index=i,pairs=[pair.copy() for _ in range(32)]))
        elif profile=="TP13":
            reference={}
            for d in (10,50,100):
                s=200 if not (faulty and d==50) else None
                records.append(dict(distance_cm=d,trigger_us=10,echo_start_us=s,
                    echo_end_us=s+round(2*d/100/343*1e6) if s is not None else None,window_us=30000))
        elif profile=="TP15":
            from .advanced import pid_campaign
            reference={"target_c":50}
            r=pid_campaign(50,faulty)
            records=[dict(tick=i,temperature_c=float(v)*100/3.3,duty_pct=min(100.,max(0.,float(u)*100/3.3)))
                     for i,(v,u) in enumerate(zip(r.traces["PID_SENSOR"],r.traces["PID_PWM_AVG"]))]
        else:
            # Synthetic periodic job starts; event finish times from the reference scheduler.
            from .advanced import rtos_campaign
            reference={"spacing_ms":37}
            horizon=5+99*37+101
            for kind,period,delay in (("TASK10",10,0),("TASK100",100,1)):
                for i in range(1,(horizon-period)//period+2):
                    records.append(dict(kind=kind,index=i,time_ms=(i-1)*period+delay))
            r=rtos_campaign(37,faulty)
            records.extend(dict(kind="EVENT",index=i,time_ms=end) for i,_,end,_,_ in r.records)
        return dict(format=adv.FORMAT,profile=profile,source="SYNTHETIC",reference=reference,
                    complete=True,lost_records=0,records=records)
    if profile in bus.PROFILES:
        reference = {"TP10":{"seed":85}, "TP11":{"temperature_centi":-525},
                     "TP12":{"address":42,"data":165}}[profile]
        records = bus.expected_records(profile, reference)
        if faulty:
            if profile=="TP10":
                records[500]["rx"] = bus.uart_frame((reference["seed"]+500)%256 ^ 1)
            elif profile=="TP11":
                records[1]["bits"] = "100100001"  # address NACK
                records = records[:2]+[{"event":"STOP"}]
            else:
                records[1]["mosi"] = "000000110010101100000000"  # wrong read address
        return dict(format=bus.FORMAT,profile=profile,source="SYNTHETIC",reference=reference,
                    complete=True,lost_records=0,records=records)
    if profile in pwm.RULES:
        rows = []
        for j, ref in enumerate(pwm.RULES[profile]["targets"]):
            period = 1000 if profile == "TP06" else 20000
            high = round(period*ref/3.3) if profile == "TP06" else round(1000+1000*ref/180)
            events = []
            for i in range(13):
                events.append(dict(time_us=i*period, channel="P1", level=1))
                if i < 12:
                    width = (800 if profile == "TP06" else 2500) if faulty and j == 1 and i == 4 else high
                    events.append(dict(time_us=i*period+width, channel="P1", level=0))
            rows.append(dict(reference=ref, start_us=0, end_us=12*period, lost_events=0, events=events))
        return dict(format=pwm.FORMAT, profile=profile, source="SYNTHETIC", edge_uncertainty_us=1, scenarios=rows)
    if profile not in analog.TARGETS:
        raise ValueError("Profil de démonstration inconnu")
    rows = []
    for j, ref in enumerate(analog.TARGETS[profile]):
        volts = [ref+(i%3-1)*.001 for i in range(12)]
        if faulty and j == 1:
            volts[4] = ref+.2
        samples = [round(v*4095/3.3) for v in volts] if profile == "TP07" else volts
        rows.append(dict(reference_v=ref, lost_samples=0, samples=samples))
    return dict(format=analog.FORMAT, profile=profile, source="SYNTHETIC", error_uncertainty_v=.002, scenarios=rows)

def evaluate_demo(profile, faulty=False):
    obj = make(profile, faulty)
    raw = json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    return (adv if profile in adv.PROFILES else bus if profile in bus.PROFILES else pwm if profile in pwm.RULES else analog).assess_bytes(raw)
