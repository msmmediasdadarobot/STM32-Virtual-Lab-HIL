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


def test_real_workspace_and_port_disambiguation(app,tmp_path,monkeypatch):
    # No real serial IO: list only and route to a fake modal instrument.
    import stm32_hil.ui as ui
    import stm32_hil.pwm_monitor as pwm_monitor
    known=[("/dev/cu.debug-console","n/a"),("/dev/cu.usbmodem1303","STM32 STLink"),
           ("/dev/cu.usbmodem1403","STM32 STLink")]
    monkeypatch.setattr(ui,"ports",lambda:known)
    called=[]
    class FakeDialog:
        def __init__(self,port,parent): called.append(port)
        def exec(self): pass
        def deleteLater(self): pass
    monkeypatch.setattr(pwm_monitor,"PWMMonitor",FakeDialog)
    win=LabWindow(tmp_path/"test.sqlite3")
    win.show(); app.processEvents()
    assert win.pages.currentIndex()==0
    win.open_pwm_monitor()
    assert called==[]
    win.mode.setCurrentIndex(1)
    assert win.pages.currentIndex()==1 and win.port.currentData() is None
    assert not win.pwm_measure.isEnabled() and not win.connect.isEnabled()
    assert not win.start.isEnabled() and not win.arm.isEnabled()
    assert "Non qualifié" in win.status.text()
    win.port.setCurrentIndex(win.port.findData("/dev/cu.usbmodem1303"))
    assert win.pwm_measure.isEnabled()
    win.pwm_measure.click()
    assert called==["/dev/cu.usbmodem1303"]
    win.refresh_ports()
    assert win.port.currentData()=="/dev/cu.usbmodem1303"
    known[:]=[("/dev/cu.usbmodem1503","STM32 STLink")]
    win.refresh_ports()
    assert win.port.currentData() is None
    assert not win.pwm_measure.isEnabled()
    win.mode.setCurrentIndex(0)
    assert win.pages.currentIndex()==0
    win.close()


def test_single_stlink_preselected_and_real_import(app,tmp_path,monkeypatch):
    import json
    import stm32_hil.ui as ui
    monkeypatch.setattr(ui,"ports",lambda:[("debug","n/a"),("hil","STM32 STLink")])
    path=tmp_path/"capture.json"
    path.write_text(json.dumps(dict(profile="TP01",start_us=0,end_us=1000000,lost_events=0,events=[])))
    monkeypatch.setattr(QtWidgets.QFileDialog,"getOpenFileName",lambda *a:(str(path),"JSON"))
    win=LabWindow(tmp_path/"test.sqlite3")
    win.show(); win.mode.setCurrentIndex(1); app.processEvents()
    assert win.port.currentData()=="hil" and win.connect.isEnabled()
    assert win.real_import.isVisible()
    win.real_import.click()
    assert "CAPTURE IMPORTÉE" in win.real_log.toPlainText()
    win.close()

def test_linked_notebook_capture_on_explicit_stop(app,tmp_path):
    from stm32_hil.notebook import NotebookStore
    win=LabWindow(tmp_path/"main.sqlite3")
    store=NotebookStore(tmp_path/"main-pedagogy.sqlite3")
    sid=store.register.add_student("E1","Test","G1","2027")
    tid=store.register.add_session("Atelier","TP06","G1")
    row=store.open(sid,tid)
    win.notebook_binding=(store,row)
    win.arm.click();win.start.click();win.on_tick();win.stop.click()
    assert len(store.evidence(row["id"]))==1
    assert win.sim.state==State.SAFE
    win.arm.click();win.start.click();win.on_tick();win.stop.click()
    assert len(store.evidence(row["id"]))==2
    win.arm.click();win.start.click();win.on_tick()
    win.mode.setCurrentIndex(1)
    assert win.notebook_binding is None
    assert len(store.evidence(row["id"]))==2
    win.close()
