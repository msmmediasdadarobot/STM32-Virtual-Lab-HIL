import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import numpy as np
import pytest
from PySide6 import QtWidgets
from stm32_hil.profiles import load_catalog
from stm32_hil.simulation import Simulation
from stm32_hil.ui import LabWindow

CAT=load_catalog()
@pytest.mark.parametrize("wave",["Sinus","Triangle","Carré","Rampe"])
def test_waveforms_amplitude_and_limits(wave):
    sim=Simulation(CAT["TP07"]);sim.set_value(1.6);sim.set_generator(wave,2,.5,30)
    sim.arm();sim.start();sim.advance(1)
    y=sim.snapshot(1,20000).traces["S1"]
    assert np.min(y)==pytest.approx(1.1,abs=.002)
    assert np.max(y)==pytest.approx(2.1,abs=.002)
    assert not sim.generator_clips()

def test_square_duty_and_frequency():
    sim=Simulation(CAT["TP07"]);sim.set_value(1.6);sim.set_generator("Carré",4,.5,25)
    sim.arm();sim.start();sim.advance(1)
    y=sim.snapshot(1,20000).traces["S1"]
    assert np.mean(y>1.6)==pytest.approx(.25,abs=.001)
    assert np.count_nonzero(np.diff(y)>0)==4

def test_active_clipping_and_dc():
    sim=Simulation(CAT["TP06"]);sim.set_value(2.8);sim.set_generator("Carré",2,1,50)
    assert sim.generator_clips()
    sim.arm();sim.start();sim.advance(1)
    y=sim.snapshot(1,20000).traces["S1"]
    assert np.max(y)==3. and np.min(y)==pytest.approx(1.8)
    sim.set_generator("DC",2,1,50)
    assert not sim.generator_clips()

def test_history_survives_waveform_change():
    sim=Simulation(CAT["TP07"]);sim.arm();sim.start();sim.advance(.5)
    sim.set_generator("Carré",1,.7,50);sim.advance(.25)
    sim.set_generator("Rampe",2,.5,50);sim.advance(.25)
    shot=sim.snapshot(1,10000);x=shot.time_axis;y=shot.traces["S1"]
    assert np.allclose(y[x<.5],1.5)
    assert np.allclose(y[(x>=.5)&(x<.75)],2.2)
    assert np.allclose(y[x>=.75],1.0+2*(x[x>=.75]-.75))

@pytest.mark.parametrize("kwargs",[dict(hz=0),dict(amplitude=-.1),dict(duty=100),dict(amplitude=float("nan")),dict(hz=True)])
def test_invalid_parameters(kwargs):
    sim=Simulation(CAT["TP07"]);params=dict(waveform="Carré",hz=1,amplitude=.2,duty=50);params.update(kwargs)
    with pytest.raises(ValueError):sim.set_generator(**params)

def test_gui_config_reset_and_real_guard(tmp_path,monkeypatch):
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"db.sqlite3");w.show()
    w.wave.setCurrentText("Carré");w.waveamp.setValue(.7);w.waveduty.setValue(30);w.wavehz.setValue(5)
    assert w.sim.generator_amplitude==.7 and w.sim.generator_duty==30 and w.sim.generator_hz==5
    w.arm.click();w.start.click();w.stop.click();w.arm.click()
    assert w.sim.generator_amplitude==.7 and w.sim.generator_duty==30
    w.stop.click();w.tp_list.setCurrentRow(6)
    assert w.sim.generator=="DC" and w.waveamp.value()==.2 and w.wavehz.value()==1
    w.mode.setCurrentIndex(1);w.wave.setCurrentText("Sinus");w.waveamp.setValue(1)
    assert w.sim.generator=="DC" and w.sim.generator_amplitude==.2
    w.close()
