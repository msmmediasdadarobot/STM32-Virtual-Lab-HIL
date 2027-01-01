import math
import pytest
from stm32_hil.motor import Motor
from stm32_hil.simulation import Simulation
from stm32_hil.profiles import load_catalog

CAT=load_catalog()
def run(sim,seconds):
    for _ in range(round(seconds*20)): sim.advance(.05)

def test_motor_steady_state_and_load():
    sim=Simulation(CAT["TP06"]);sim.set_value(1.65);sim.arm();sim.start();run(sim,5)
    p=sim.motor.params
    expected=(p.torque_constant*6/p.resistance)/(p.friction+p.torque_constant*p.back_emf_constant/p.resistance)
    assert sim.motor.omega==pytest.approx(expected,rel=.001)
    speed=sim.motor.rpm;current=sim.motor.current
    sim.set_motor_load(.02);run(sim,5)
    expected=(p.torque_constant*6/p.resistance-.02)/(p.friction+p.torque_constant*p.back_emf_constant/p.resistance)
    assert sim.motor.omega==pytest.approx(expected,rel=.001)
    assert sim.motor.rpm<speed and sim.motor.current>current

def test_motor_inertia_snapshot_pure_and_stop():
    sim=Simulation(CAT["TP06"]);sim.arm();sim.start();sim.advance(.05)
    before=sim.motor.rpm
    sim.set_value(3)
    assert sim.snapshot().measurements["Vitesse moteur"][0]==before
    sim.advance(.05);assert sim.motor.rpm>before
    sim.stop();sim.advance(1)
    assert not sim.snapshot().measurements
    sim.configure(CAT["TP06"]);assert sim.motor.rpm==0

def test_motor_sinus_and_history():
    sim=Simulation(CAT["TP06"]);sim.set_generator("Sinus",1,.5);sim.arm();sim.start()
    run(sim,3)
    hist=list(sim.motor_history)
    assert len(hist)==61 and hist[-1][0]==pytest.approx(3)
    assert hist[-1][1]!=pytest.approx(hist[-6][1])
    assert all(math.isfinite(i) and w>=0 for _,w,i in hist)

@pytest.mark.parametrize("load",[-.1,.031,float("nan"),True])
def test_load_validation(load):
    with pytest.raises(ValueError):Motor().set_load(load)

def test_motor_stall():
    m=Motor();m.set_load(.03)
    for _ in range(1000): m.step(.2/3.3,.001)
    assert m.omega==0 and m.current>0

def test_motor_ui(tmp_path,monkeypatch):
    from PySide6 import QtWidgets
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"test.sqlite");w.show();app.processEvents()
    assert w.tabs.isTabVisible(2)
    w.motor_load.setValue(10);w.arm.click();w.start.click();w.on_tick()
    assert w.motor_component.reading.value>0
    assert w.sim.motor.load==.01
    assert len(w.motor_curve.getData()[0])==2
    w.stop.click();assert w.motor_component.reading.value is None
    w.arm.click();assert w.sim.motor.load==.01
    w.stop.click();w.tp_list.setCurrentRow(6);assert not w.tabs.isTabVisible(2)
    w.mode.setCurrentIndex(1);assert w.motor_component.reading.value is None
    w.close()

def test_motor_export(tmp_path):
    from stm32_hil.storage import export_motor_csv
    import csv
    sim=Simulation(CAT["TP06"]);sim.arm();sim.start();sim.advance(.05)
    path=tmp_path/"motor.csv";export_motor_csv(path,sim.motor_history)
    with path.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==2 and rows[-1]["mode"]=="SIMULATION"
    assert float(rows[-1]["speed_rpm"])==pytest.approx(sim.motor.rpm)
