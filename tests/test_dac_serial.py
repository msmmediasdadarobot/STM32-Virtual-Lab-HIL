from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import led_test
from stm32_hil.diagnostics import run
import pytest

class Link:
    delta=3
    disabled=True
    writes=[]
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):part,self.rx=self.rx[:n],self.rx[n:];return part
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1;self.writes.append(f.kind)
        if f.kind==Kind.HELLO:
            o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":"0.8.0-dac","qualified":False,
               "physical_outputs":False,"lab_outputs_enabled":False,"diagnostic_dac":"DAC1_CH1_ADC2_IN17"}
            k=Kind.CAPS
        else:
            k=Kind.ACK;o={"seq":f.seq,"code":"OK"}
            if f.kind==Kind.SET:
                d=f.object();c=d["dac_code"]
                assert c in (1024,2048,3072) and d=={"diagnostic":"dac_loopback","dac_code":c,"isolated":True}
                o.update(dac_code=c,adc_raw=c+self.delta,dac_disabled=self.disabled)
            else:assert f.kind==Kind.STOP
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

def test_dac_pass(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    r=led_test("mock",dac=True,serial_factory=Link)
    assert r["dac_verdict"]=="PASS" and r["completed"]==3 and r["stop_ack"]
    assert [p["dac_code"] for p in r["pulses"]]==[1024,2048,3072]
def test_dac_inconclusive(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Bad(Link):delta=101
    r=led_test("mock",dac=True,serial_factory=Bad)
    assert r["dac_verdict"]=="INCONCLUSIF" and r["completed"]==3 and r["error"] is None
def test_dac_disable_required(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Bad(Link):disabled=False
    Link.writes.clear()
    r=led_test("mock",dac=True,serial_factory=Bad)
    assert r["error"] and r["completed"]==0 and r["stop_ack"] and Link.writes.count(Kind.SET)==1
def test_dac_explicit_isolation():
    with pytest.raises(SystemExit):run(["--dac-test","--port","mock"])
