from dataclasses import asdict
import json
import sqlite3
import numpy as np
import pytest
from stm32_hil.profiles import load_catalog,validate_profile
from stm32_hil.simulation import Simulation,State
from stm32_hil.validation import verify_reference
from stm32_hil.storage import export_csv,record_session
from stm32_hil.measurement import measure

CAT=load_catalog()
@pytest.mark.parametrize("tp",list(CAT))
def test_reference_scenarios(tp):
    checks=verify_reference(CAT[tp])
    assert checks
    assert all(x.ok for x in checks), checks

def test_safety_states():
    sim=Simulation(CAT["TP06"])
    assert sim.state==State.CONFIGURED
    assert all(np.isnan(a).all() for a in sim.snapshot().traces.values())
    with pytest.raises(RuntimeError): sim.start()
    sim.arm(); sim.start()
    with pytest.raises(RuntimeError):sim.configure(CAT["TP01"])
    with pytest.raises(ValueError):sim.set_value(4)
    with pytest.raises(ValueError):sim.set_value(float("nan"))
    sim.advance(.1); assert sim.t==.1
    sim.stop(); sim.advance(.1); assert sim.t==.1
    assert all(np.isnan(a).all() for a in sim.snapshot().traces.values())

def test_generator_and_direction():
    sim=Simulation(CAT["TP06"]);sim.arm();sim.start();sim.set_generator("Sinus",2)
    sim.advance(1)
    shot=sim.snapshot(1)
    assert shot.traces["S1"].max()-shot.traces["S1"].min()>.39
    with pytest.raises(ValueError):sim.set_generator("invalide",1)
    with pytest.raises(ValueError):sim.set_generator("Sinus",100)
    sim.stop()
    sim.configure(CAT["TP01"])
    with pytest.raises(ValueError):sim.set_generator("Sinus",1)

def test_profile_validation():
    from importlib.resources import files
    obj=json.loads(files("stm32_hil").joinpath("data/profiles.json").read_text())[5]
    assert validate_profile(obj).id=="TP06"
    obj["channels"]=["S2","P1"]
    with pytest.raises(ValueError): validate_profile(obj)

def test_export_storage(tmp_path):
    sim=Simulation(CAT["TP02"]);sim.arm();sim.start();sim.set_value(1);sim.advance(.1)
    shot=sim.snapshot(.02)
    csv=tmp_path/"capture.csv";export_csv(csv,shot,"TP02")
    s=csv.read_text();assert s.startswith("mode,profile,time_s,G1,D1") and "SIMULATION,TP02" in s
    db=tmp_path/"session.sqlite3";record_session(db,"TP02",sim.t,shot.measurements)
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT mode,profile FROM sessions").fetchone()==("SIMULATION","TP02")

def test_unknown_metrics():
    assert measure([0,1],[float("nan"),2]) is None
    m=measure([0,1],[1,1]); assert m.frequency_hz is None and m.duty_pct is None
