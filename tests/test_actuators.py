import csv
import math
import numpy as np
import pytest
from stm32_hil.actuators import encoder_count,encoder_levels,Servo,servo_pulse
from stm32_hil.measurement import measure
from stm32_hil.profiles import load_catalog
from stm32_hil.simulation import Simulation
from stm32_hil.storage import export_servo_csv,export_csv

CAT=load_catalog()

def run(sim,seconds):
    for _ in range(round(seconds*20)): sim.advance(.05)

def test_encoder_gray_and_count():
    angles=(np.arange(81)+.1)*2*np.pi/80
    a,b=encoder_levels(angles)
    assert list(zip(a[:5]/3.3,b[:5]/3.3))==[(0,0),(1,0),(1,1),(0,1),(0,0)]
    assert np.all((a[1:]!=a[:-1])^(b[1:]!=b[:-1]))
    assert encoder_count(2*math.pi)==80

def test_encoder_motor_speed_and_phase(tmp_path):
    s=Simulation(CAT["TP06"]);s.set_value(1.65);s.arm();s.start();run(s,5)
    enc=s.encoder_snapshot();m=measure(enc.time_axis,enc.traces["ENC_A"])
    assert m.frequency_hz==pytest.approx(s.motor.rpm*20/60,rel=.01)
    assert m.duty_pct==pytest.approx(50,abs=1)
    before=encoder_count(s.motor.total_angle)
    s.set_motor_load(.02);run(s,5);enc=s.encoder_snapshot()
    m=measure(enc.time_axis,enc.traces["ENC_B"])
    assert m.frequency_hz==pytest.approx(353.67765,rel=.01)
    assert encoder_count(s.motor.total_angle)>before
    assert len(s.encoder_history)<=6001
    assert enc.time_axis[-1]==pytest.approx(s.t)
    export_csv(tmp_path/"encoder.csv",enc,"TP06")
    assert (tmp_path/"encoder.csv").read_text().startswith("mode,profile,time_s,ENC_A,ENC_B")
    s.stop();assert np.isnan(s.encoder_snapshot().traces["ENC_A"]).all()

def test_encoder_rejects_other_tp():
    with pytest.raises(ValueError):Simulation(CAT["TP07"]).encoder_snapshot()

def test_servo_exact_rate_and_convergence():
    servo=Servo();servo.step(180,.1)
    assert servo.angle==pytest.approx(120)
    servo.step(180,3);assert servo.angle==pytest.approx(180,abs=1e-7)
    servo.step(0,.1);assert servo.angle==pytest.approx(150,abs=1e-6)
    servo.step(0,3);assert 0<=servo.angle<1e-6

@pytest.mark.parametrize("target,pulse",[(0,1),(90,1.5),(180,2)])
def test_servo_pwm(target,pulse):
    s=Simulation(CAT["TP06S"]);s.set_value(target);s.arm();s.start();run(s,2)
    assert s.servo.angle==pytest.approx(target,abs=.01)
    shot=s.snapshot(.1,100000);m=measure(shot.time_axis,shot.traces["P1"])
    assert m.frequency_hz==pytest.approx(50,abs=.1)
    assert m.duty_pct*20/100==pytest.approx(pulse,abs=.02)
    assert float(servo_pulse(target))*1000==pulse

def test_servo_latches_command_on_next_frame(tmp_path):
    s=Simulation(CAT["TP06S"]);s.arm();s.start();s.advance(.005);s.set_value(180)
    s.advance(.010);assert s.servo.angle==90
    assert s.snapshot().measurements["Consigne servo"][0]==90
    s.advance(.015);assert s.servo.angle==pytest.approx(93)
    assert s.snapshot().measurements["Consigne servo"][0]==180
    export_servo_csv(tmp_path/"servo.csv",s.servo_history)
    with (tmp_path/"servo.csv").open() as f: rows=list(csv.DictReader(f))
    assert float(rows[-1]["position_deg"])==pytest.approx(93)
    s.stop();assert not s.snapshot().measurements

def test_actuators_ui(tmp_path,monkeypatch):
    from PySide6 import QtWidgets
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"db");w.show();app.processEvents()
    w.arm.click();w.start.click();w.timer.stop();w.on_tick()
    w.tabs.setCurrentIndex(3);assert len(w.enc_a.getData()[0])>10
    assert "Encodeur" in w.metrics.text()
    w.stop.click();w.tp_list.setCurrentRow(8)
    assert w.sim.profile.id=="TP06S" and w.tabs.isTabVisible(4) and not w.tabs.isTabVisible(3)
    w.arm.click();w.start.click();w.timer.stop();w.tabs.setCurrentIndex(4)
    w.pot.setValue(1000);w.on_tick()
    assert w.sim.value==180 and w.component.reading.value>90
    assert len(w.servo_position.getData()[0])==2
    w.mode.setCurrentIndex(1);assert not w.tabs.isTabVisible(4) and w.component.reading.value is None
    w.close()
