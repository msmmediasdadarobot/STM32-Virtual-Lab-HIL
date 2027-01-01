from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import probe_many
from stm32_hil.diagnostics import run
import pytest
class Link:
    firmware="0.9.0-d1-input"
    mismatch=False
    invalid=False
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):part,self.rx=self.rx[:n],self.rx[n:];return part
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1
        assert f.kind==Kind.HELLO and f.object()=={"diagnostic":"d1_input"}
        b=(self.seq-1)//3%2
        d=2 if self.invalid else (1-b if self.mismatch else b)
        o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":self.firmware,"qualified":False,
            "physical_outputs":False,"lab_outputs_enabled":False,"diagnostic_gpio":"PC13","diagnostic_d1":"PC7",
            "d1_raw":d,"b1_raw":b}
        self.rx=Frame.json(Kind.CAPS,self.seq,o,flags=2,time_us=self.seq*80000).encode();return len(raw)
def test_d1_nominal():
    r=probe_many("mock",12,d1=True,serial_factory=Link,interval=0)
    assert r["completed"]==12 and r["d1"]["verdict"]=="PASS"
    assert r["d1"]["agreement_pct"]==100 and r["d1"]["stable_transitions"]==3
def test_d1_mismatch():
    class Bad(Link):mismatch=True
    r=probe_many("mock",12,d1=True,serial_factory=Bad,interval=0)
    assert r["d1"]["verdict"]=="INCONCLUSIF" and r["d1"]["mismatches"]==12
def test_d1_invalid():
    class Bad(Link):invalid=True
    r=probe_many("mock",12,d1=True,serial_factory=Bad,interval=0)
    assert r["error"] and r["completed"]==0
def test_d1_cli():
    with pytest.raises(SystemExit):run(["--d1-test","--auto","--repeat","12"])

def test_d1_live_samples_and_cancel():
    samples=[]
    r=probe_many("mock",12,d1=True,serial_factory=Link,interval=0,
                 on_sample=lambda *v:samples.append(v),cancelled=lambda:len(samples)>=3)
    assert r["cancelled"] is True and r["completed"]==3 and r["d1"]["verdict"]=="INCONCLUSIF"
    assert samples==[(80000,0,0),(160000,0,0),(240000,0,0)]

def test_dut_observation_ignores_button_and_never_passes():
    class Opposite(Link):mismatch=True
    samples=[]
    r=probe_many("mock",12,d1=True,d1_reference=False,serial_factory=Opposite,interval=0,on_sample=lambda *v:samples.append(v))
    assert r["completed"]==12 and r["d1"]["mode"]=="dut_observation"
    assert r["d1"]["verdict"]=="OBSERVATION" and r["d1"]["agreement_pct"] is None
    assert r["d1"]["reference_samples"]==[] and all(v[2] is None for v in samples)
    assert r["d1"]["stable_transitions"]==3


def test_universal_identity(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    U=type("Universal",(Link,),{"firmware":"0.22.0-universal-diag"})
    r=probe_many("mock",12,d1=True,serial_factory=U,interval=0)
    assert r["completed"]==12 and r["d1"]["verdict"]=="PASS"
