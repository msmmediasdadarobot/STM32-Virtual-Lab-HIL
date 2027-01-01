import math,csv
import numpy as np
import pytest
from stm32_hil.plants import RC,Thermal
from stm32_hil.simulation import Simulation
from stm32_hil.profiles import load_catalog
from stm32_hil.storage import export_thermal_csv,export_csv

CAT=load_catalog()
def run(s,seconds):
    for _ in range(round(seconds*20)):s.advance(.05)

def test_rc_exact_step():
    p=RC();p.step(2.5,1)
    assert p.voltage==pytest.approx(2.5*(1-math.exp(-1)))
    prev=p.voltage;p.step(.2,1)
    assert p.voltage==pytest.approx(.2+(prev-.2)*math.exp(-1))

def test_rc_sim_history_and_adc(tmp_path):
    s=Simulation(CAT["TP07R"]);s.arm();s.start();run(s,1)
    shot=s.snapshot()
    assert s.rc.voltage==pytest.approx(1.580301397,abs=1e-8)
    assert shot.measurements["ADC simulé"][0]==round(s.rc.voltage*4095/3.3)
    assert np.all(np.diff(shot.time_axis)>0)
    prior=shot.traces["RC_OUT"].copy();s.set_value(.2)
    assert np.array_equal(s.snapshot().traces["RC_OUT"],prior)
    run(s,1);assert s.rc.voltage<prior[-1]
    export_csv(tmp_path/"rc.csv",s.snapshot(),"TP07R")
    assert (tmp_path/"rc.csv").read_text().startswith("mode,profile,time_s,RC_IN,RC_OUT")
    s.stop();assert not s.snapshot().measurements
    s.configure(CAT["TP07R"]);assert s.rc.voltage==0

def test_rc_sine_filter():
    s=Simulation(CAT["TP07R"]);s.set_value(1.5);s.set_generator("Sinus",.5,1);s.arm();s.start();run(s,12)
    shot=s.snapshot(4)
    expected=1/math.sqrt(1+(2*math.pi*.5)**2)
    assert np.ptp(shot.traces["RC_OUT"])/2==pytest.approx(expected,abs=.003)
    assert len(s.rc_history)<=6001

def test_thermal_exact_initial_heating():
    p=Thermal()
    for _ in range(10):p.advance(.1,45)
    assert p.temperature==pytest.approx(75-50*math.exp(-.1))
    assert p.heater and 0<=p.adc<=4095

def test_thermal_partition_independent():
    a,b=Thermal(),Thermal()
    for _ in range(200):a.advance(.05,45)
    for _ in range(100):b.advance(.1,45)
    assert a.temperature==pytest.approx(b.temperature,abs=1e-9)
    assert a.heater==b.heater and a.adc==b.adc

def test_thermal_hysteresis_feedback_export(tmp_path):
    s=Simulation(CAT["TP07T"]);s.arm();s.start();run(s,25)
    rows=list(s.thermal_history)
    assert {r[5] for r in rows}=={False,True}
    steady=[r[2] for r in rows if r[0]>10]
    assert min(steady)>44.2 and max(steady)<45.8
    s.set_ambient(20);run(s,15)
    assert abs(s.thermal.temperature-45)<.9
    shot=s.snapshot();assert shot.traces["HEATER"][-1]==3.3*int(s.thermal.heater)
    export_thermal_csv(tmp_path/"t.csv",s.thermal_history)
    with (tmp_path/"t.csv").open() as f: data=list(csv.DictReader(f))
    assert float(data[-1]["temperature_c"])==pytest.approx(s.thermal.temperature)
    assert data[-1]["heater_on"]==str(int(s.thermal.heater))
    s.stop();assert not s.snapshot().measurements

@pytest.mark.parametrize("bad",[14,36,float("nan"),True])
def test_invalid_ambient(bad):
    with pytest.raises(ValueError):Thermal().set_ambient(bad)

def test_plant_ui(tmp_path,monkeypatch):
    from PySide6 import QtWidgets
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"db");w.show();app.processEvents()
    w.tp_list.setCurrentRow(9);assert w.sim.profile.id=="TP07R" and not w.tabs.isTabVisible(1)
    w.arm.click();w.start.click();w.timer.stop();w.on_tick()
    assert w.component.reading.value>0
    w.stop.click();w.tp_list.setCurrentRow(10)
    assert w.sim.profile.id=="TP07T" and w.tabs.isTabVisible(5) and w.tabs.isTabVisible(1)
    w.ambient.setValue(20);w.arm.click();w.start.click();w.timer.stop();w.tabs.setCurrentIndex(5);w.on_tick()
    assert w.sim.thermal.temperature>20 and w.sim.thermal.heater
    assert len(w.thermal_temp.getData()[0])==2
    w.stop.click();w.arm.click();assert w.sim.thermal.ambient==20
    w.mode.setCurrentIndex(1);assert w.component.reading.value is None and not w.tabs.isTabVisible(5)
    w.close()
