"""Offline ADC/DAC trace assessment; no serial communication or hardware control."""
import argparse
import hashlib
import json
from pathlib import Path
from .blackbox import MAX_BYTES
from .pwm_assessment import _require, _number, _combine, _interval_status, save

FORMAT = "stm32-hil-analog-assessment-v1"
TARGETS = {"TP07": (.3, 1.5, 2.8), "TP08": (.5, 1.5, 2.5)}
TOLERANCE = .060
MIN_SAMPLES = 10
VREF = 3.3
FULL_SCALE = 4095
LIMITATION = ("Évaluation conditionnelle des données fournies ; consigne, origine, tension de référence, "
              "incertitude et câblage non authentifiés. Aucun verdict global sur le programme étudiant "
              "ni qualification HIL–DUT.")

def assess(obj):
    _require(isinstance(obj, dict) and set(obj) ==
             {"format", "profile", "source", "error_uncertainty_v", "scenarios"}, "Champs de campagne invalides")
    profile, source, u = obj["profile"], obj["source"], obj["error_uncertainty_v"]
    _require(obj["format"] == FORMAT and isinstance(profile, str) and profile in TARGETS
             and source in ("SYNTHETIC", "EXTERNAL_UNVERIFIED"), "Format, profil ou source invalide")
    _require(_number(u) and 0 <= u <= VREF and (u > 0 or source == "SYNTHETIC"),
             "Incertitude absolue de l'erreur invalide")
    rows = obj["scenarios"]
    _require(isinstance(rows, list) and 0 < len(rows) <= 3, "Scénarios invalides")
    result = dict(format=FORMAT+"-result", profile=profile, source=source, error_uncertainty_v=u,
                  criteria=dict(reference_targets=list(TARGETS[profile]), tolerance_v=TOLERANCE,
                                min_samples=MIN_SAMPLES, nominal_vref=VREF, adc_full_scale=FULL_SCALE),
                  scenarios=[], qualified=False, lab_outputs_enabled=False, limitation=LIMITATION)
    seen = set()
    for row in rows:
        _require(isinstance(row, dict) and set(row) == {"reference_v", "lost_samples", "samples"},
                 "Champs de scénario invalides")
        ref, lost, samples = row["reference_v"], row["lost_samples"], row["samples"]
        _require(_number(ref) and ref in TARGETS[profile] and ref not in seen, "Consigne inconnue ou dupliquée")
        seen.add(ref)
        _require(type(lost) is int and 0 <= lost <= 1_000_000 and isinstance(samples, list)
                 and len(samples) <= 10_000, "Nombre d'échantillons invalide")
        if profile == "TP07":
            _require(all(type(x) is int and 0 <= x <= FULL_SCALE for x in samples), "Code ADC invalide")
            volts = [x*VREF/FULL_SCALE for x in samples]
        else:
            _require(all(_number(x) and 0 <= x <= VREF for x in samples), "Tension DAC invalide")
            volts = samples
        item = dict(reference_v=ref, sample_count=len(samples), lost_samples=lost, samples=[],
                    status="INCONCLUSIF")
        result["scenarios"].append(item)
        for index, (raw, v) in enumerate(zip(samples, volts), 1):
            error = v-ref
            bounds = [error-u, error+u]
            item["samples"].append(dict(index=index, raw=raw, voltage_v=v, error_v=error,
                                        error_lsb_equivalent=error*FULL_SCALE/VREF, error_bounds_v=bounds,
                                        status=_interval_status([round(b,12) for b in bounds], (-TOLERANCE, TOLERANCE))))
        if volts:
            mean = sum(volts)/len(volts)
            item.update(mean_v=mean, min_v=min(volts), max_v=max(volts), mean_error_v=mean-ref,
                        max_abs_error_v=max(abs(v-ref) for v in volts),
                        mean_relative_error_pct=100*(mean-ref)/ref,
                        near_rail_count=sum(v <= .01 or v >= VREF-.01 for v in volts))
        if not lost:
            statuses = [s["status"] for s in item["samples"]]
            item["status"] = _combine(statuses + ([] if len(samples) >= MIN_SAMPLES else ["INCONCLUSIF"]))
        item["detail"] = f"{len(samples)} échantillons ; {lost} perdus"
    missing = [v for v in TARGETS[profile] if v not in seen]
    result["missing_references"] = missing
    result["status"] = _combine([s["status"] for s in result["scenarios"]] +
                                (["INCONCLUSIF"] if missing else []))
    usable = [s for s in result["scenarios"] if s["sample_count"] >= MIN_SAMPLES and not s["lost_samples"]]
    if len(usable) == 3:
        xs = [s["reference_v"] for s in usable]; ys = [s["mean_v"] for s in usable]
        xm = sum(xs)/3; ym = sum(ys)/3
        gain = sum((x-xm)*(y-ym) for x,y in zip(xs,ys))/sum((x-xm)**2 for x in xs)
        result["transfer_estimate"] = dict(gain=gain, gain_error_pct=100*(gain-1), offset_v=ym-gain*xm)
    else:
        result["transfer_estimate"] = None
    return result

def assess_bytes(raw):
    _require(len(raw) <= MAX_BYTES, "Fichier trop volumineux")
    result = assess(json.loads(raw))
    result["source_sha256"] = hashlib.sha256(raw).hexdigest()
    return result

def load(path):
    with Path(path).open("rb") as stream:
        return assess_bytes(stream.read(MAX_BYTES+1))

def main(argv=None):
    parser = argparse.ArgumentParser(description="Évaluation ADC/DAC hors ligne")
    parser.add_argument("capture", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.report and args.report.resolve() == args.capture.resolve():
            raise ValueError("Le rapport doit être distinct de la capture")
        result = load(args.capture)
        if args.report:
            save(args.report, result)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result["status"] == "PASS" else 2
    except (ValueError, OSError, TypeError) as exc:
        print(f"Capture refusée : {exc}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
