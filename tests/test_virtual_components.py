import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6 import QtWidgets
from stm32_hil.profiles import load_catalog
from stm32_hil.advanced import SCENARIO_IDS
from stm32_hil.simulation import Simulation
from stm32_hil.virtual_components import reading_for
from stm32_hil.ui import LabWindow

CAT=load_catalog()
@pytest.mark.parametrize("tp",CAT)
def test_component_inactive_and_live(tp):
    sim=Simulation(CAT[tp])
    assert reading_for(tp,sim.snapshot()).value is None
    sim.arm();sim.start();sim.advance(.12)
    if tp in SCENARIO_IDS:
        assert reading_for(tp,sim.snapshot()).value is None
        sim.run_bus(2.5 if tp=="TP09" else 42)
    r=reading_for(tp,sim.snapshot())
    assert r.value is not None and 0<=r.value<=r.maximum
    sim.stop()
    assert reading_for(tp,sim.snapshot()).value is None

def test_led_follows_sample_not_command():
    sim=Simulation(CAT["TP01"]);sim.arm();sim.start()
    sim.advance(.25)
    assert reading_for("TP01",sim.snapshot()).value==1
    sim.advance(.5)
    assert reading_for("TP01",sim.snapshot()).value==0

def test_pot_and_momentary_and_real_guard(tmp_path, monkeypatch):
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"sessions.sqlite3")
    w.show();app.processEvents()
    w.pot.setValue(1000); assert w.sim.value==3.0
    w.value.setValue(.2); assert w.pot.value()==0
    w.arm.click();w.start.click();w.on_tick()
    assert w.component.reading.value==pytest.approx(.2/3.3*100)
    w.stop.click(); assert w.component.reading.value is None
    w.tp_list.setCurrentRow(1);w.arm.click();w.start.click()
    w.set_momentary(True);w.on_tick();assert w.component.reading.value==1
    w.set_momentary(False);w.on_tick();assert w.component.reading.value==0
    w.mode.setCurrentIndex(1)
    assert w.component.reading.value is None
    initial=w.sim.value;w.set_momentary(True);w.change_pot(1000)
    assert w.sim.value==initial
    w.close()
