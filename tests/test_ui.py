import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6 import QtWidgets
import pytest
from stm32_hil.ui import LabWindow
from stm32_hil.simulation import State

@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

def test_window_full_workflow(app,tmp_path):
    win=LabWindow(tmp_path/"test.sqlite3")
    win.show(); app.processEvents()
    assert win.sim.profile.id=="TP06"
    win.arm.click(); assert win.sim.state==State.ARMED
    win.start.click(); win.on_tick()
    assert win.sim.state==State.RUNNING and win.last_snapshot.time_s>0
    win.value.setValue(2.5); assert win.sim.value==2.5
    win.wave.setCurrentText("Sinus"); assert win.sim.generator=="Sinus"
    win.do_verify()
    assert "TEST LOGICIEL DU MODÈLE" in win.log.toPlainText()
    win.stop.click(); assert win.sim.state==State.SAFE
    assert (tmp_path/"test.sqlite3").exists()
    win.tp_list.setCurrentRow(1)
    win.arm.click();win.start.click()
    win.button.click();win.on_tick()
    assert win.last_snapshot.measurements["LED"][0]==1
    win.mode.setCurrentIndex(1)
    assert not win.arm.isEnabled() and not win.start.isEnabled() and not win.export.isEnabled()
    assert win.last_snapshot is None
    win.mode.setCurrentIndex(0);win.close();app.processEvents()

def test_capture_import(app,tmp_path,monkeypatch):
    import json
    path=tmp_path/"capture.json"
    path.write_text(json.dumps(dict(profile="TP01",start_us=0,end_us=1000000,lost_events=0,events=[])))
    monkeypatch.setattr(QtWidgets.QFileDialog,"getOpenFileName",lambda *a: (str(path),"JSON"))
    win=LabWindow(tmp_path/"test.sqlite3")
    win.mode.setCurrentIndex(1)
    win.import_capture.click()
    assert "CAPTURE IMPORTÉE" in win.log.toPlainText()
    assert "INCONCLUSIF" in win.log.toPlainText()
    assert not win.start.isEnabled()
    win.close()
