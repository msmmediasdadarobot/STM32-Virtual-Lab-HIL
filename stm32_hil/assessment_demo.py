"""Deterministic synthetic campaigns; independent of DUT and connected instruments."""
import json
from . import pwm_assessment as pwm
from . import analog_assessment as analog

from . import bus_assessment as bus

PROFILES = ("TP06", "TP07", "TP08", "TP10", "TP11", "TP12", "TP14")

def make(profile, faulty=False):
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
    return (bus if profile in bus.PROFILES else pwm if profile in pwm.RULES else analog).assess_bytes(raw)
