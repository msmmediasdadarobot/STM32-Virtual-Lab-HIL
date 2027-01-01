import os, json, csv
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6 import QtCore,QtWidgets
from stm32_hil import analog_monitor as m
from stm32_hil.analog_scope import summarize,COUNT
from stm32_hil.ui import LabWindow

@pytest.fixture(scope="module")
def app():return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

def test_analog_gui(app,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"ports",lambda:[("mock","STM32 STLink"),("dut","DUT")])
    t=[i*1000 for i in range(COUNT)]
    a=[1024 if i//50%2==0 else 3072 for i in range(COUNT)]
    r=dict(time_us=t,adc_raw=a,requested=COUNT,completed=COUNT,summary=summarize(t,a),stop_ack=True,error=None,verdict="PASS")
    def fake(port,**kw):
        assert port=="mock" and kw["isolated"] is True
        return r
    monkeypatch.setattr(m,"capture",fake)
    w=m.AnalogMonitor("mock");assert not w.start.isEnabled()
    w.confirm.setChecked(True);w.port.setCurrentIndex(1);assert not w.start.isEnabled()
    w.port.setCurrentIndex(0);w.confirm.setChecked(True);w.start.click()
    assert not w.start.isEnabled() and not w.json.isEnabled()
    timer=QtCore.QElapsedTimer();timer.start()
    while w.worker is not None and timer.elapsed()<5000:
        app.processEvents();QtCore.QThread.msleep(10)
    assert w.worker is None and "PASS" in w.status.text() and "10.000 Hz" in w.metrics.text()
    assert len(w.curve.getData()[0])==COUNT and not w.start.isEnabled()
    for fmt in ("csv","json"):
        p=tmp_path/f"output.{fmt}"
        monkeypatch.setattr(QtWidgets.QFileDialog,"getSaveFileName",lambda *a:(str(p),fmt))
        getattr(w,fmt).click()
        if fmt=="csv":
            with p.open() as f:assert len(list(csv.reader(f)))==COUNT+1
        else:assert json.loads(p.read_text())==r
    w.close()

def test_mode_guard(app,monkeypatch,tmp_path):
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[("mock","STM32 STLink")])
    w=LabWindow(tmp_path/"db.sqlite3")
    assert not w.analog_measure.isEnabled()
    w.mode.setCurrentIndex(1);assert w.analog_measure.isEnabled() and not w.arm.isEnabled()
    w.close()
