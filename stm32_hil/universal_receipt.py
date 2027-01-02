"""Offline review of the 0.31.0 local diagnostic regression campaign."""
import argparse
import hashlib
import json
from pathlib import Path
from .safety import classify, STATUS_VERSION
from .buffered_capture import summarize as summarize_buffer, COUNT as BUFFER_COUNT
from .analog_scope import summarize as summarize_analog, COUNT as ANALOG_COUNT

MODES = ("safety_before", "buffer_before", "pwm", "analog", "buffer_after", "safety_after")

def _require(condition, message):
    if not condition:
        raise ValueError(message)

def _count(report, expected):
    _require(type(report.get("requested")) is int and report["requested"] == expected
             and type(report.get("completed")) is int and report["completed"] == expected,
             "Nombre de mesures incomplet")

def _bits(values, count):
    _require(isinstance(values, list) and len(values) == count and
             all(type(x) is int and x in (0, 1) for x in values), "Niveaux logiques invalides")
    return values

def _times(values, count):
    _require(isinstance(values, list) and len(values) == count and
             all(type(x) is int and 0 <= x <= 0xffffffff for x in values), "Horodatages invalides")
    return values

def review_one(role, r):
    _require(isinstance(r, dict), "Rapport JSON objet requis")
    _require(classify(r.get("hil")) == "SAFE_IDLE", "CAPS 0.31.0 SAFE_IDLE requise")
    _require(r.get("error") is None, "Erreur dans le rapport source")
    if role.startswith("safety"):
        _require(r.get("status") == "hil_safety_idle" and r.get("safety") == "SAFE_IDLE",
                 "Diagnostic de sécurité incomplet")
        return {"safe_state": "SAFE", "physical_outputs": False}
    if role.startswith("buffer"):
        _require(r.get("mode") == "hil_buffered_b1" and r["hil"].get("diagnostic_buffer") == "D1_B1_1KHZ",
                 "Rapport B1 requis")
        _count(r, BUFFER_COUNT)
        t = _times(r.get("time_us"), BUFFER_COUNT)
        b1 = _bits(r.get("b1_pc13"), BUFFER_COUNT)
        d1 = _bits(r.get("d1_pc7_unconnected"), BUFFER_COUNT)
        s = summarize_buffer(t, [(b << 1) | d for b, d in zip(b1, d1, strict=True)])
        _require(r.get("summary") == s and s["verdict"] == "PASS", "Recette B1 incohérente ou non concluante")
        return s
    if role == "pwm":
        _require(r.get("mode") == "hil_pwm_capture_loopback" and
                 r["hil"].get("diagnostic_pwm_capture") == "PA5_TIM2_PA8_TIM1" and
                 r.get("verdict") == "PASS" and r.get("stop_ack") is True, "Recette PWM ou STOP non conforme")
        _count(r, 3)
        m = r.get("measurements")
        _require(isinstance(m, list) and len(m) == 3, "Trois mesures PWM requises")
        results = []
        for duty, row in zip((25, 50, 75), m, strict=True):
            _require(isinstance(row, dict), "Mesure PWM invalide")
            p, h = row.get("period_ticks"), row.get("high_ticks")
            _require(type(p) is int and type(h) is int and 0 < h < p and 990 <= p <= 1010,
                     "Période/temps haut hors tolérance")
            ratio = 100*h/p
            _require(abs(ratio-duty) <= 1 and row.get("duty_reference_pct") == duty and
                     row.get("output_released") is True and row.get("verdict") == "PASS" and
                     row.get("duty_measured_pct") == ratio and row.get("frequency_hz_nominal") == 1e6/p,
                     "Mesure PWM incohérente ou sortie non libérée")
            results.append({"reference_pct": duty, "measured_pct": ratio, "frequency_hz_nominal": 1e6/p})
        return {"measurements": results, "stop_ack": True}
    if role == "analog":
        _require(r.get("mode") == "hil_analog_scope_loopback" and
                 r["hil"].get("diagnostic_scope") == "PA4_DAC1_PA0_ADC1_1KHZ" and
                 r.get("output_released") is True and r.get("stop_ack") is True and r.get("verdict") == "PASS",
                 "Recette analogique ou STOP non conforme")
        _count(r, ANALOG_COUNT)
        t = _times(r.get("time_us"), ANALOG_COUNT)
        adc = r.get("adc_raw")
        _require(isinstance(adc, list), "Échantillons ADC requis")
        s = summarize_analog(t, adc)
        _require(r.get("summary") == s and s["verdict"] == "PASS", "Mesures analogiques incohérentes ou non conformes")
        return s
    raise ValueError("Type de rapport inconnu")

def review(paths):
    """Recalculate evidence. Never opens a serial port or grants qualification."""
    result = {"mode": "offline_universal_local_receipt", "firmware": STATUS_VERSION,
              "qualified": False, "lab_outputs_enabled": False, "checks": [],
              "verdict": "INCONCLUSIF",
              "limitation": "Cohérence des fichiers uniquement ; identité physique, chronologie, câblage et origine des fichiers non authentifiés."}
    hashes = set()
    for role in MODES:
        item = {"role": role, "verdict": "INCONCLUSIF"}
        try:
            path = Path(paths[role])
            item["file"] = path.name
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            item["sha256"] = digest
            # Identical idle snapshots are expected; two B1 acquisitions must be distinct.
            source = json.loads(data)
            item["summary"] = review_one(role, source)
            if role.startswith("buffer"):
                signal_digest = hashlib.sha256(json.dumps([source["time_us"], source["b1_pc13"]], separators=(",", ":")).encode()).hexdigest()
                _require(signal_digest not in hashes, "Deux captures B1 distinctes requises")
                hashes.add(signal_digest)
            item["verdict"] = "PASS"
        except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
            item["error"] = str(exc)
        result["checks"].append(item)
    if all(c["verdict"] == "PASS" for c in result["checks"]):
        result["verdict"] = "PASS_LOCAL_REPORTS"
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyse hors ligne des recettes locales HIL 0.31.0")
    for role in MODES:
        parser.add_argument("--"+role.replace("_", "-"), type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    paths = {role: getattr(args, role) for role in MODES}
    if args.report.resolve() in {p.resolve() for p in paths.values()}:
        parser.error("Le rapport consolidé doit être distinct des sources")
    result = review(paths)
    data = json.dumps(result, ensure_ascii=False, indent=2)
    args.report.write_text(data+"\n", encoding="utf-8")
    print(data)
    return 0 if result["verdict"] == "PASS_LOCAL_REPORTS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
