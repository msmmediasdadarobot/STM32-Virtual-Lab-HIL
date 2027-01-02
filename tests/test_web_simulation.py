"""Synthetic scenarios only: shared model, bounded inputs and trace exports."""
import csv,io,math
import numpy as np
import pytest
from stm32_hil import __version__
from stm32_hil.web_simulation import run, defaults, page, export_csv, _indices, FAULTS
from stm32_hil.pedagogy import PROFILES
from stm32_hil.profiles import load_catalog
from stm32_hil.measurement import measure

@pytest.mark.parametrize("pid",PROFILES)
def test_web_models(pid):
    params=defaults(pid)
    r=run(pid,params)
    assert set(r.shot.traces)==set(load_catalog()[pid].channels)
    assert len(r.shot.time_axis)>1 and np.all(np.diff(r.shot.time_axis)>0)
    assert all(len(y)==len(r.shot.time_axis) for y in r.shot.traces.values())
    assert r.shot.measurements
    if r.bus:assert r.bus.status=="PASS"
    h=page(pid,"synthetic-csrf",r)
    assert "Aucun signal physique" in h and "Oscilloscope virtuel" in h and "Mesures calculées" in h
    assert len(h)<200000 and "<script" not in h
    rows=csv.DictReader(io.StringIO(export_csv(pid,r).decode()))
    first=next(rows)
    assert first["source"]=="SYNTHETIC" and first["version"]==__version__ and first["profile"]==pid
    assert len(list(rows))+1==len(r.shot.time_axis)

@pytest.mark.parametrize("pid",tuple(FAULTS))
def test_fault_scenarios(pid):
    r=run(pid,{**defaults(pid),"fault":"1"})
    assert r.bus.status=="FAIL"

@pytest.mark.parametrize("pid,change",[("TP01",{"value":"nan"}),("TP04",{"duration":"100"}),("TP02",{"value":".5"}),
    ("TP06",{"load":"31"}),("TP06",{"wave":"unknown"}),("TP09",{"secondary":".5"}),
    ("TP10",{"value":"1.5"}),("TP12",{"secondary":"256"}),("TP16",{"fault":"true"}),("TP07",{"extra":"1"})])
def test_bad_inputs(pid,change):
    with pytest.raises(ValueError):run(pid,{**defaults(pid),**change})

def test_measure_pwm_and_edge_and_no_shared_state():
    r=run("TP06",{**defaults("TP06"),"value":"1.5"})
    m=measure(r.shot.time_axis,r.shot.traces["P1"])
    assert abs(m.frequency_hz-1000)<10 and abs(m.duty_pct-100*1.5/3.3)<2
    q=run("TP03",defaults("TP03"))
    assert q.shot.measurements["Fronts traités"][0]==1
    assert run("TP03",{**defaults("TP03"),"value":"0"}).shot.measurements["Fronts traités"][0]==0
    a=run("TP06",{**defaults("TP06"),"value":"2.9","wave":"Sinus","amplitude":"1"})
    assert a.clipping
    b=run("TP06",defaults("TP06"))
    np.testing.assert_array_equal(b.shot.traces["P1"],r.shot.traces["P1"])

def test_reduction_retains_narrow_pulses():
    x=np.arange(30001)
    y=np.zeros(len(x));y[7:17]=3.3;y[14300:14303]=3.3
    i=_indices(x,y)
    assert y[i].max()==3.3 and any(7<=k<17 for k in i) and any(14300<=k<14303 for k in i)
