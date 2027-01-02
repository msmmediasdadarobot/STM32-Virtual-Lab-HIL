"""Offline evaluation of ordered, externally extracted bus symbols (not sampled voltages)."""
import argparse
import hashlib
import json
from pathlib import Path
from .blackbox import MAX_BYTES
from .pwm_assessment import _require, save

FORMAT = "stm32-hil-bus-assessment-v1"
PROFILES = ("TP10", "TP11", "TP12")
LIMITATION = ("Évaluation des symboles fournis : ordre, exhaustivité, alignement TX/RX et consignes "
              "déclarés, origine non authentifiée. Aucun contrôle des timings électriques, "
              "de la vitesse réelle ou du mode SPI réel ; aucune qualification HIL–DUT.")

def _integer(x, low, high):
    return type(x) is int and low <= x <= high

def _fields(obj, keys):
    _require(isinstance(obj, dict) and set(obj) == set(keys), "Champs invalides")

def _bits(value, size):
    _require(isinstance(value, str) and len(value) == size and set(value) <= {"0", "1"},
             f"Mot binaire invalide : {size} bits attendus")
    return value

def uart_frame(value):
    return "0" + f"{value:08b}"[::-1] + "1"

def _uart_decode(s):
    _bits(s, 10)
    return int(s[1:9][::-1], 2), s[0] == "0" and s[9] == "1"

def _i2c_word(byte, ack):
    return f"{byte:08b}{ack}"

def _spi_word(values):
    return "".join(f"{v:08b}" for v in values)

def expected_records(profile, reference):
    if profile == "TP10":
        _fields(reference, ["seed"])
        _require(_integer(reference["seed"], 0, 255), "Graine UART invalide")
        return [{"tx": uart_frame((reference["seed"]+i)%256),
                 "rx": uart_frame((reference["seed"]+i)%256)} for i in range(1000)]
    if profile == "TP11":
        _fields(reference, ["temperature_centi"])
        _require(_integer(reference["temperature_centi"], -4000, 12500), "Température invalide")
        msb, lsb = reference["temperature_centi"].to_bytes(2, "big", signed=True)
        return [{"event": e} if e in ("START", "RESTART", "STOP") else {"event": "BYTE", "bits": e}
                for e in ["START", _i2c_word(0x90,0), _i2c_word(0,0), "RESTART",
                          _i2c_word(0x91,0), _i2c_word(msb,0), _i2c_word(lsb,1), "STOP"]]
    _fields(reference, ["address", "data"])
    a, d = reference["address"], reference["data"]
    _require(_integer(a,0,255) and _integer(d,0,255), "Adresse ou donnée SPI invalide")
    return [{"mosi": _spi_word([2,a,d]), "miso": "0"*24},
            {"mosi": _spi_word([3,a,0]), "miso": _spi_word([0,0,d])}]

def describe(profile, record):
    if profile == "TP10":
        _fields(record, ["tx", "rx"])
        tx, tx_ok = _uart_decode(record["tx"])
        rx, rx_ok = _uart_decode(record["rx"])
        return f"TX {tx:02X} / RX {rx:02X}" + ("" if tx_ok and rx_ok else " · erreur START/STOP")
    if profile == "TP11":
        _require(isinstance(record,dict) and record.get("event") in ("START","RESTART","STOP","BYTE"),
                 "Événement I²C invalide")
        if record["event"] == "BYTE":
            _fields(record, ["event", "bits"])
            bits = _bits(record["bits"],9)
            return f"0x{int(bits[:8],2):02X} · " + ("ACK" if bits[8]=="0" else "NACK")
        _fields(record, ["event"])
        return record["event"]
    _fields(record, ["mosi","miso"])
    def hexword(s):
        _bits(s,24)
        return " ".join(f"{int(s[i:i+8],2):02X}" for i in range(0,24,8))
    return f"MOSI {hexword(record['mosi'])} / MISO {hexword(record['miso'])}"

def assess(obj):
    _fields(obj, ["format","profile","source","reference","complete","lost_records","records"])
    profile, source = obj["profile"], obj["source"]
    _require(obj["format"] == FORMAT and isinstance(profile,str) and profile in PROFILES
             and source in ("SYNTHETIC","EXTERNAL_UNVERIFIED"), "Format, profil ou source invalide")
    _require(type(obj["complete"]) is bool and _integer(obj["lost_records"],0,1_000_000),
             "État de capture invalide")
    actual = obj["records"]
    _require(isinstance(actual,list) and len(actual)<=2000, "Nombre de symboles invalide")
    expected = expected_records(profile,obj["reference"])
    # Validate every record even if capture is incomplete.
    display = [describe(profile,r) for r in actual]
    items = []
    for i in range(max(len(expected),len(actual))):
        ref = expected[i] if i<len(expected) else None
        obs = actual[i] if i<len(actual) else None
        if ref is None or obs is None:
            status = "FAIL" if obj["complete"] and not obj["lost_records"] else "INCONCLUSIF"
        elif profile == "TP12":
            # MISO during write and first two read bytes is unspecified.
            status = "PASS" if obs["mosi"]==ref["mosi"] and (i==0 or obs["miso"][-8:]==ref["miso"][-8:]) else "FAIL"
        else:
            status = "PASS" if obs==ref else "FAIL"
        if obj["lost_records"] or not obj["complete"]:
            status = "INCONCLUSIF"  # positional comparisons unreliable
        items.append(dict(index=i+1, expected=describe(profile,ref) if ref else "—",
                          observed=display[i] if obs else "—", raw=obs, status=status))
    status = ("INCONCLUSIF" if obj["lost_records"] or not obj["complete"] else
              "FAIL" if any(r["status"]=="FAIL" for r in items) else "PASS")
    return dict(format=FORMAT+"-result",profile=profile,source=source,reference=obj["reference"],
                complete=obj["complete"],lost_records=obj["lost_records"],expected_count=len(expected),
                observed_count=len(actual),error_count=sum(r["status"]=="FAIL" for r in items),
                status=status,records=items,qualified=False,lab_outputs_enabled=False,
                limitation=LIMITATION)

def assess_bytes(raw):
    _require(len(raw)<=MAX_BYTES,"Fichier trop volumineux")
    def unique(pairs):
        obj={}
        for k,v in pairs:
            _require(k not in obj,"Clé JSON dupliquée")
            obj[k]=v
        return obj
    result=assess(json.loads(raw,object_pairs_hook=unique))
    result["source_sha256"]=hashlib.sha256(raw).hexdigest()
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description="Évaluation hors ligne UART/I²C/SPI")
    p.add_argument("capture",type=Path)
    p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    try:
        if a.report and a.report.resolve()==a.capture.resolve():
            raise ValueError("Le rapport doit être distinct de la capture")
        with a.capture.open("rb") as f:
            result=assess_bytes(f.read(MAX_BYTES+1))
        if a.report: save(a.report,result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result["status"]=="PASS" else 2
    except (ValueError,OSError,TypeError) as exc:
        print(f"Capture refusée : {exc}")
        return 1

if __name__=="__main__":
    raise SystemExit(main())
