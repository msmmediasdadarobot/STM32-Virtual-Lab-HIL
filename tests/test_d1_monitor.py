import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6 import QtWidgets,QtCore
import csv
import pytest
from stm32_hil import d1_monitor as m
@pytest.fixture(scope="module")
def app():return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
def test_live_monitor(app,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"ports",lambda:[("mock","HIL")])
    def capture(port,count,**kw):
        assert port=="mock" and kw["d1"] is True
        t=[1000000,1080000,1160000]
        data=[0,1,0]
        for x,d in zip(t,data):kw["on_sample"](x,d,d)
        return {"requested":count,"completed":3,"error":None,"cancelled":True,
                "d1":{"time_us":t,"samples":data,"reference_samples":data,"verdict":"INCONCLUSIF","agreement_pct":100,"stable_transitions":0}}
    monkeypatch.setattr(m,"probe_many",capture)
    w=m.D1Monitor("mock");w.show();w.start.click()
    timer=QtCore.QElapsedTimer();timer.start()
    while w.worker is not None and timer.elapsed()<2500:
        app.processEvents();QtCore.QThread.msleep(10)
    assert w.worker is None and w.d1==[0,1,0] and w.b1==[0,1,0]
    assert "interrompue" in w.status.text() and w.csv.isEnabled()
    path=tmp_path/"d1.csv";m.write_csv(path,w.report)
    with path.open() as f:r=list(csv.reader(f))
    assert r[0]==["time_hil_us","relative_s","d1_pc7","b1_pc13"] and len(r)==4
    w.close()
def test_port_explicit(app,monkeypatch):
    monkeypatch.setattr(m,"ports",lambda:[("one","HIL"),("two","DUT")])
    w=m.D1Monitor();assert not w.start.isEnabled()
    w.port.setCurrentIndex(0);assert w.start.isEnabled()
    w.close()

def test_dut_mode_guard_and_csv(app,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"ports",lambda:[("mock","HIL")])
    def observe(port,count,**kw):
        assert kw["d1_reference"] is False
        for t,d in [(1000000,1),(1080000,0)]:kw["on_sample"](t,d,None)
        return {"requested":count,"completed":2,"error":None,"d1":{"mode":"dut_observation","time_us":[1000000,1080000],"samples":[1,0],"reference_samples":[],"verdict":"OBSERVATION","stable_transitions":0}}
    monkeypatch.setattr(m,"probe_many",observe)
    w=m.D1Monitor("mock");w.show();w.mode.setCurrentIndex(1)
    assert not w.start.isEnabled() and not w.bcurve.isVisible()
    w.confirm.setChecked(True);assert w.start.isEnabled()
    w.start.click()
    timer=QtCore.QElapsedTimer();timer.start()
    while w.worker is not None and timer.elapsed()<2500:
        app.processEvents();QtCore.QThread.msleep(10)
    assert w.worker is None and w.d1==[1,0] and w.b1==[]
    assert "OBSERVATION" in w.status.text() and "aucun verdict" in w.status.text()
    path=tmp_path/"dut.csv";m.write_csv(path,w.report)
    with path.open() as f:r=list(csv.reader(f))
    assert r[0]==["time_hil_us","relative_s","d1_pc7"]
    w.mode.setCurrentIndex(0);w.mode.setCurrentIndex(1)
    assert not w.confirm.isChecked() and not w.start.isEnabled()
    w.close()

def test_complete_dut_metrics(app,monkeypatch):
    monkeypatch.setattr(m,"ports",lambda:[("mock","HIL")])
    w=m.D1Monitor("mock");w.mode.setCurrentIndex(1)
    t=[i*100000 for i in range(121)]
    v=[int((i%40)<20) for i in range(121)]
    r={"requested":121,"completed":121,"error":None,"d1":{"mode":"dut_observation",
        "time_us":t,"samples":v,"stable_transitions":6}}
    w.capture_done(r)
    assert "0.25000 Hz" in w.metrics.text() and "50.00 %" in w.metrics.text()
    assert r["digital_metrics"]["complete_cycles"]==2
    w.mode.setCurrentIndex(0)
    assert not w.metrics.text()
    w.close()
