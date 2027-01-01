import pytest
from stm32_hil.sampled_validation import validate_report

def capture(period=1.0,dt=.01,duty=.5,n=12):
    ts=[round(i*dt*1e6) for i in range(min(1000,int(n*period/dt)+1))]
    p=round(period*1e6);high=round(duty*p)
    vals=[int((t%p)<high) for t in ts]
    return dict(requested=len(ts),attempted=len(ts),completed=len(ts),error=None,
        hil=dict(device="STM32-Virtual-Lab-HIL",protocol=1,firmware="0.9.0-d1-input",
            diagnostic_d1="PC7",qualified=False,physical_outputs=False,lab_outputs_enabled=False),
        d1=dict(mode="dut_observation",pin="PC7",verdict="OBSERVATION",time_us=ts,samples=vals))

def test_fast_capture_compatible():
    r=validate_report(capture(dt=.02))
    assert r["status"]=="COMPATIBLE" and len(r["cycles"])>=10
    assert all(x["frequency_bounds_hz"][0]<=1<=x["frequency_bounds_hz"][1] for x in r["cycles"])

def test_timing_uncertainty_blocks_false_accept():
    r=validate_report(capture(dt=.083))
    assert r["status"]=="INCONCLUSIF" and len(r["cycles"])>=10

def test_wrong_signal_detected():
    assert validate_report(capture(period=.5,dt=.01))["status"]=="HORS_TOLERANCE"
    assert validate_report(capture(duty=.7,dt=.02))["status"]=="HORS_TOLERANCE"

def test_slow_reference_separate():
    c=capture(period=4,dt=.08,n=6)
    assert validate_report(c,"qualification")["status"]=="COMPATIBLE"
    assert validate_report(c,"tp01")["status"]=="INCONCLUSIF"

def test_incomplete_and_constant():
    c=capture(dt=.02);c["completed"]-=1
    assert validate_report(c)["status"]=="INCONCLUSIF"
    c=capture(dt=.02);c["d1"]["samples"]=[0]*len(c["d1"]["samples"])
    assert validate_report(c)["status"]=="INCONCLUSIF"

def test_preflight_and_bad_times_rejected():
    c=capture(dt=.02);c["d1"]["mode"]="preflight"
    with pytest.raises(ValueError):validate_report(c)
    c=capture(dt=.02);c["d1"]["time_us"][1]=c["d1"]["time_us"][0]
    with pytest.raises(ValueError):validate_report(c)
    c=capture(dt=.02);c["hil"]["physical_outputs"]=True
    with pytest.raises(ValueError):validate_report(c)

def test_ignores_embedded_fake_metrics():
    c=capture(dt=.083);c["digital_metrics"]={"frequency_hz":1,"duty_pct":50}
    assert validate_report(c)["status"]=="INCONCLUSIF"

def test_review_dialog():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    from PySide6 import QtWidgets
    from stm32_hil.sampled_review import SampledReview
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=SampledReview(capture(period=4,dt=.08,n=6))
    assert dialog.result["status"]=="INCONCLUSIF"
    dialog.ref.setCurrentIndex(0)
    assert dialog.result["status"]=="COMPATIBLE" and dialog.table.rowCount()>=4
    dialog.close()
