from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import led_test
from stm32_hil.tp02_monitor import TP02Monitor
from PySide6 import QtWidgets
import pytest

class MockTP:
    firmware="0.14.0-tp02-pulse"
    writes=[]; wrong=False
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0;self.active=False;self.hello_count=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):p,self.rx=self.rx[:n],self.rx[n:];return p
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.writes.append(f.kind);self.seq+=1
        if f.kind==Kind.HELLO:
            self.hello_count+=1
            if self.hello_count==3:self.active=False
            o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":self.firmware,
               "diagnostic_tp02":"PC6_PC7","diagnostic_d1":"PC7","qualified":False,"channels":[],
               "physical_outputs":self.active,"lab_outputs_enabled":False,"g1_idle":not self.active,
               "d1_raw":int(self.active and not self.wrong)};k=Kind.CAPS
        else:
            o={"seq":f.seq,"code":"OK"};k=Kind.ACK
            if f.kind==Kind.SET:
                assert f.object()=={"diagnostic":"tp02_pulse","protected_verified":True}
                self.active=True;o.update(g1_raw=1,duration_ms=1200)
            elif f.kind==Kind.STOP:self.active=False
            else:raise AssertionError("Unexpected command")
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

def test_nominal(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    emitted=[];MockTP.writes.clear()
    r=led_test("mock",count=1,tp02=True,protected_verified=True,serial_factory=MockTP,on_sample=emitted.append)
    assert r["completed"]==1 and r["stop_ack"] and not r["error"]
    assert [p["d1"] for p in emitted]==[0,1,0] and r["tp02_observation"]=="CONFORME_AUX_3_LECTURES"
    assert MockTP.writes.count(Kind.SET)==1 and MockTP.writes[-1]==Kind.STOP

def test_wrong_dut_observed_not_pass(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Wrong(MockTP):wrong=True
    r=led_test("mock",count=1,tp02=True,protected_verified=True,serial_factory=Wrong)
    assert r["stop_ack"] and r["tp02_observation"]=="INCONCLUSIF_OU_NON_CONFORME"

def test_guard():
    with pytest.raises(ValueError):led_test("mock",count=1,tp02=True,serial_factory=MockTP)
    with pytest.raises(ValueError):led_test("mock",count=3,tp02=True,protected_verified=True,serial_factory=MockTP)

def test_gui_guard():
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    w=TP02Monitor("mock")
    assert not w.pulse.isEnabled()
    w.confirm.setChecked(True);assert w.pulse.isEnabled()
    w.sample({"stage":"during","d1":1});assert "ON" in w.led.text()
    w.sample({"stage":"after","d1":0});assert "OFF" in w.led.text()
    w.failed("test");w.controls();assert not w.pulse.isEnabled()
    w.close()

def test_universal_tp02(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    r=led_test("mock",count=1,tp02=True,protected_verified=True,serial_factory=type("Universal",(MockTP,),{"firmware":"0.22.0-universal-diag"}))
    assert r["tp02_observation"]=="CONFORME_AUX_3_LECTURES" and r["stop_ack"]
