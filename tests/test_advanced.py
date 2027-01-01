import csv
import numpy as np
import pytest
from stm32_hil.advanced import ADVANCED_IDS, ultrasonic, servo_campaign, pid_campaign, rtos_campaign
from stm32_hil.profiles import load_catalog
from stm32_hil.simulation import Simulation
from stm32_hil.storage import export_bus_csv

@pytest.mark.parametrize("distance",[10,50,100])
def test_ultrasonic(distance):
    r=ultrasonic(distance)
    assert r.status=="PASS"
    assert r.measurements["Distance lue"][0]==pytest.approx(distance,abs=.03)
    assert np.count_nonzero(r.traces["US_TRIGGER"])==10
    assert ultrasonic(distance,True).status=="FAIL"
    assert not ultrasonic(distance,True).traces["US_ECHO"].any()

@pytest.mark.parametrize("angle,width",[(0,1000),(90,1500),(180,2000)])
def test_servo(angle,width):
    r=servo_campaign(angle)
    assert r.status=="PASS"
    assert r.measurements["Angle décodé"][0]==angle
    assert np.count_nonzero(r.traces["SERVO_PWM"])==3*width
    assert servo_campaign(angle,True).status=="FAIL"

def test_pid():
    r=pid_campaign(50)
    assert r.status=="PASS"
    assert r.times[-1]==60
    assert r.traces["PID_SENSOR"][0]==pytest.approx(.825)
    assert r.measurements["Erreur finale"][0]<=2
    assert r.measurements["Dépassement"][0]<=10
    assert np.all((r.traces["PID_PWM_AVG"]>=0)&(r.traces["PID_PWM_AVG"]<=3.3))
    fault=pid_campaign(50,True)
    assert fault.status=="FAIL" and fault.measurements["Température finale"][0]==25

@pytest.mark.parametrize("spacing",[30,37,100])
def test_scheduler(spacing):
    r=rtos_campaign(spacing)
    assert r.status=="PASS" and len(r.records)==100
    assert all(row[3]<=20 for row in r.records)
    f=rtos_campaign(spacing,True)
    assert f.status=="FAIL" and f.records[50][3]>20
    assert f.measurements["Événements traités"][0]==100

@pytest.mark.parametrize("fn,value",[(ultrasonic,0),(servo_campaign,181),(pid_campaign,100),(rtos_campaign,37.5)])
def test_invalid(fn,value):
    with pytest.raises(ValueError):fn(value)

@pytest.mark.parametrize("tp",ADVANCED_IDS)
def test_scenario_lifecycle(tp,tmp_path):
    sim=Simulation(load_catalog()[tp])
    with pytest.raises(RuntimeError):sim.run_bus()
    sim.arm();sim.start()
    assert not sim.snapshot().measurements
    result=sim.run_bus()
    assert result.status=="PASS"
    path=tmp_path/"result.csv"; export_bus_csv(path,tp,result)
    with path.open() as f: rows=list(csv.reader(f))
    assert rows[1][:3]==["SIMULATION",tp,"PASS"]
    sim.stop();assert not sim.snapshot().measurements

def test_gui_advanced(tmp_path,monkeypatch):
    from PySide6 import QtWidgets,QtCore
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"sessions.sqlite")
    w.show();app.processEvents()
    for tp in ADVANCED_IDS:
        for i in range(w.tp_list.count()):
            if w.tp_list.item(i).data(QtCore.Qt.ItemDataRole.UserRole)==tp:
                w.tp_list.setCurrentRow(i);break
        w.arm.click();w.start.click()
        assert not w.export.isEnabled()
        w.bus_run.click();app.processEvents()
        assert w.sim.bus_result.status=="PASS" and w.bus_table.rowCount()
        assert w.export.isEnabled()
        if tp=="TP15":
            assert w.tabs.currentIndex()==5
            assert w.thermal_temp.xData[-1]==60
        w.bus_fault.setChecked(True);w.bus_run.click()
        assert w.sim.bus_result.status=="FAIL"
        w.stop.click()
        assert not w.bus_table.rowCount()
    w.mode.setCurrentIndex(1)
    assert not w.bus_run.isEnabled()
    w.close()
