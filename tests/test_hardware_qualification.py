from copy import deepcopy
from datetime import datetime,timezone,timedelta
import pytest
from stm32_hil import __version__
from stm32_hil.hardware_qualification import preflight,review_tp02,write_report
from stm32_hil.safety import STATUS_VERSION
from stm32_hil.serial_link import led_test
from test_tp02_serial import MockTP

CAPS={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":STATUS_VERSION,
      "qualified":False,"lab_outputs_enabled":False,"channels":[],"physical_outputs":False,
      "buffer_busy":False,"g1_idle":True,"safe_state":"SAFE",
      "diagnostic_tp02":"PC6_PC7","diagnostic_d1":"PC7","d1_raw":0}
USB={"port":"mock","vid":0x0483,"pid":0x374b,"st_candidate":True,"usb_serial_sha256":"a"*64}

def fake_probe(port,n):
    assert port=="mock" and n==3
    return {"requested":n,"attempted":n,"completed":n,"error":None,"hil":deepcopy(CAPS)}

def test_preflight_guard():
    calls=[]
    def probe(*args):calls.append(args);return fake_probe(*args)
    assert preflight("before",auto=True,scan=lambda:[],probe=probe)["verdict"]=="INCONCLUSIF"
    assert preflight("before",auto=True,scan=lambda:[USB,{**USB,"port":"second"}],probe=probe)["verdict"]=="INCONCLUSIF"
    assert not calls
    r=preflight("before",port="mock",scan=lambda:[USB],probe=probe)
    assert r["verdict"]=="PASS_READ_ONLY" and calls==[("mock",3)]
    assert not r["qualified"] and not r["lab_outputs_enabled"]

def test_preflight_rejects_unsafe():
    def unsafe(port,n):
        r=fake_probe(port,n);r["hil"]["physical_outputs"]=True;return r
    assert preflight("after",port="mock",scan=lambda:[USB],probe=unsafe)["verdict"]=="INCONCLUSIF"

def fixture_reports():
    base=datetime(2027,1,2,tzinfo=timezone.utc)
    at=lambda n:(base+timedelta(seconds=n)).isoformat()
    before=preflight("before",port="mock",scan=lambda:[USB],probe=fake_probe)
    after=preflight("after",port="mock",scan=lambda:[USB],probe=fake_probe)
    before.update(started_utc=at(0),finished_utc=at(1))
    after.update(started_utc=at(4),finished_utc=at(5))
    pulse={"kind":"tp02_protected_pulse","application":__version__,"port":"mock",
           "protection_operator_confirmed":True,"started_utc":at(2),"finished_utc":at(3),
           "hil":deepcopy(CAPS),"error":None,"requested":1,"completed":1,"stop_ack":True,
           "observations":[{"stage":s,"d1":v,"g1_active":a} for s,v,a in zip(("before","during","after"),(0,1,0),(False,True,False))],
           "pulses":[{"index":1,"g1_raw":1,"d1_raw":1,"auto_released":True}],
           "tp02_observation":"CONFORME_AUX_3_LECTURES"}
    return deepcopy(before),pulse,deepcopy(after)

def test_review(tmp_path):
    evidence=tmp_path/"synthetic-evidence";evidence.write_text("synthetic fixture")
    result=review_tp02(*fixture_reports(),protection_evidence=evidence)
    assert result["verdict"]=="PASS_TP02_REPORTS"
    assert not result["qualified"] and not result["lab_outputs_enabled"]
    path=tmp_path/"review.json";write_report(path,result)
    with pytest.raises(FileExistsError):write_report(path,result)

@pytest.mark.parametrize("mutation",["identity","missing_serial","stop","samples","chronology","wrong_version","unsafe","wrong_port","missing_protection"])
def test_rejects_incomplete_or_inconsistent(mutation,tmp_path):
    before,pulse,after=fixture_reports()
    evidence=tmp_path/"synthetic-evidence";evidence.write_text("synthetic fixture")
    if mutation=="identity":after["usb"]["usb_serial_sha256"]="b"*64
    elif mutation=="missing_serial":after["usb"]["usb_serial_sha256"]=None
    elif mutation=="stop":pulse["stop_ack"]=False
    elif mutation=="samples":pulse["observations"][1]["d1"]=0
    elif mutation=="chronology":after["started_utc"]=before["started_utc"]
    elif mutation=="wrong_version":pulse["application"]="0.45.0"
    elif mutation=="unsafe":after["campaign"]["hil"]["safe_state"]="FAULT"
    elif mutation=="wrong_port":pulse["port"]="other"
    elif mutation=="missing_protection":evidence.unlink()
    with pytest.raises(ValueError):review_tp02(before,pulse,after,protection_evidence=evidence)

def test_tp02_metadata_added(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    r=led_test("mock",count=1,tp02=True,protected_verified=True,serial_factory=MockTP)
    assert r["kind"]=="tp02_protected_pulse" and r["port"]=="mock" and r["application"]==__version__
    assert r["protection_operator_confirmed"] is True and r["started_utc"]<=r["finished_utc"]
