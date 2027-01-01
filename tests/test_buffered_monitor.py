import csv
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6 import QtCore, QtWidgets
from stm32_hil import buffered_monitor as m
from stm32_hil.buffered_capture import COUNT,summarize,CaptureCancelled
from stm32_hil.ui import LabWindow

@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

def wait(app,w):
    timer=QtCore.QElapsedTimer();timer.start()
    while w.worker is not None and timer.elapsed()<5000:
        app.processEvents();QtCore.QThread.msleep(10)
    assert w.worker is None

def test_graph_and_exports(app,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"ports",lambda:[("mock","STM32 STLink"),("other","DUT")])
    def fake(port,**kw):
        assert port=="mock" and kw["isolated"] is True
        t=[i*1000 for i in range(COUNT)]
        b=[(i//1000)%2 for i in range(COUNT)]
        kw["on_progress"]("acquisition",0,COUNT)
        kw["on_progress"]("transfert",COUNT,COUNT)
        return dict(requested=COUNT,completed=COUNT,time_us=t,b1_pc13=b,
                    d1_pc7_unconnected=[0]*COUNT,summary=summarize(t,[2*x for x in b]))
    monkeypatch.setattr(m,"capture",fake)
    w=m.BufferedMonitor("mock")
    assert not w.start.isEnabled()
    w.confirm.setChecked(True)
    w.port.setCurrentIndex(1)
    assert not w.start.isEnabled()
    w.port.setCurrentIndex(0);w.confirm.setChecked(True);w.start.click()
    assert not w.start.isEnabled() and not w.csv.isEnabled()
    wait(app,w)
    assert "PASS" in w.status.text() and "1000.00" in w.metrics.text()
    assert len(w.curve.getData()[0])==COUNT and w.progress.value()==COUNT
    assert w.csv.isEnabled()
    for fmt in ("csv","json"):
        p=tmp_path/f"capture.{fmt}"
        monkeypatch.setattr(QtWidgets.QFileDialog,"getSaveFileName",lambda *a:(str(p),fmt))
        getattr(w,fmt).click()
        if fmt=="csv":
            with p.open() as f:
                rows=list(csv.reader(f))
            assert len(rows)==COUNT+1 and rows[0]==["time_us","b1_pc13","d1_pc7_unconnected"]
        else: assert json.loads(p.read_text())["summary"]["verdict"]=="PASS"
    w.close()

def test_cancel_and_error(app,monkeypatch):
    monkeypatch.setattr(m,"ports",lambda:[("mock","STM32 STLink")])
    def pending(port,**kw):
        while not kw["cancelled"](): QtCore.QThread.msleep(5)
        raise CaptureCancelled()
    monkeypatch.setattr(m,"capture",pending)
    w=m.BufferedMonitor("mock");w.confirm.setChecked(True);w.start.click();w.cancel_button.click();wait(app,w)
    assert "Annulé" in w.status.text() and not w.csv.isEnabled()
    def fail(*a,**kw): raise ValueError("Firmware incompatible")
    monkeypatch.setattr(m,"capture",fail)
    w.start.click();wait(app,w)
    assert "Firmware incompatible" in w.status.text() and not w.json.isEnabled()
    w.close()

def test_main_mode_guard(app,monkeypatch,tmp_path):
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[("mock","STM32 STLink")])
    w=LabWindow(tmp_path/"test.sqlite3")
    assert not w.capture_buffered.isEnabled()
    w.mode.setCurrentIndex(1)
    assert w.capture_buffered.isEnabled() and not w.arm.isEnabled()
    w.close()
