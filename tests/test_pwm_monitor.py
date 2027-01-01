import os
import json
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6 import QtCore,QtWidgets
from stm32_hil import pwm_monitor as m
from stm32_hil.ui import LabWindow

@pytest.fixture(scope="module")
def app():return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

def result():
    return dict(requested=3,completed=3,verdict="PASS",stop_ack=True,error=None,measurements=[
        dict(duty_reference_pct=d,period_us_nominal=1000,high_us_nominal=d*10,
             duty_measured_pct=d,frequency_hz_nominal=1000,verdict="PASS") for d in (25,50,75)])

def wait(app,w):
    timer=QtCore.QElapsedTimer();timer.start()
    while w.worker is not None and timer.elapsed()<5000:
        app.processEvents();QtCore.QThread.msleep(10)
    assert w.worker is None

def test_measure_and_export(app,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"ports",lambda:[("mock","STM32 STLink"),("other","DUT")])
    def fake(port,**kw):
        assert port=="mock" and kw["isolated"] is True
        return result()
    monkeypatch.setattr(m,"measure",fake)
    w=m.PWMMonitor("mock")
    assert not w.start.isEnabled()
    w.confirm.setChecked(True);w.port.setCurrentIndex(1)
    assert not w.start.isEnabled()
    w.port.setCurrentIndex(0);w.confirm.setChecked(True);w.start.click()
    assert not w.start.isEnabled() and not w.json.isEnabled()
    wait(app,w)
    assert "PASS" in w.status.text() and "STOP confirmé" in w.status.text()
    assert w.table.item(0,1).text()=="25.000" and w.table.item(2,4).text()=="750"
    assert len(w.curves[0].getData()[0])==8 and not w.start.isEnabled()
    p=tmp_path/"report.json"
    monkeypatch.setattr(QtWidgets.QFileDialog,"getSaveFileName",lambda *a:(str(p),"JSON"))
    w.json.click();assert json.loads(p.read_text())==result();w.close()

def test_inconclusive_preserved(app,monkeypatch):
    monkeypatch.setattr(m,"ports",lambda:[("mock","STM32 STLink")])
    r=dict(result(),completed=1,measurements=result()["measurements"][:1],verdict="INCONCLUSIF",stop_ack=False,error="STOP non confirmé")
    monkeypatch.setattr(m,"measure",lambda *a,**k:r)
    w=m.PWMMonitor("mock");w.confirm.setChecked(True);w.start.click();wait(app,w)
    assert "INCONCLUSIF" in w.status.text() and "STOP non confirmé" in w.status.text()
    assert w.table.item(1,1).text()=="—" and w.json.isEnabled()
    w.close()

def test_mode_guard(app,monkeypatch,tmp_path):
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[("mock","STM32 STLink")])
    w=LabWindow(tmp_path/"db.sqlite3")
    assert not w.pwm_measure.isEnabled()
    w.mode.setCurrentIndex(1);assert w.pwm_measure.isEnabled() and not w.arm.isEnabled()
    w.close()

def test_waveform():
    x,y=m.waveform(1001,251,4)
    assert x==[0,251,251,1001,1001,1252,1252,2002]
    assert y==[5,5,4,4,5,5,4,4]
