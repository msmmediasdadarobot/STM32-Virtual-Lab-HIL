import pytest
from stm32_hil.pwm_capture import measure
from stm32_hil.protocol import Frame, Kind

class Link:
    firmware="0.18.0-pwm-capture"
    bad_caps=False
    bad_capture=False
    bad_ack=False
    wrong_duty=False
    commands=[]
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):p,self.rx=self.rx[:n],self.rx[n:];return p
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.commands.append(f.kind);self.seq+=1
        if f.kind==Kind.HELLO:
            k=Kind.CAPS;o=dict(device="STM32-Virtual-Lab-HIL",protocol=1,
                firmware="0.17.0" if self.bad_caps else self.firmware,
                diagnostic_pwm_capture="PA5_TIM2_PA8_TIM1",qualified=False,
                physical_outputs=False,lab_outputs_enabled=False,channels=[])
        elif f.kind==Kind.SET:
            d=f.object()["duty_pct"]
            assert d in (25,50,75) and f.object()["isolated"] is True
            k=Kind.ACK;o=dict(seq=f.seq+int(self.bad_ack),code="OK",duty_pct=d,
                period_ticks=1000,high_ticks=1000 if self.bad_capture else (300 if self.wrong_duty else d*10),
                output_released=True)
        else:
            assert f.kind==Kind.STOP
            k=Kind.ACK;o=dict(seq=f.seq,code="OK")
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    Link.commands.clear()

def test_pass():
    r=measure("mock",isolated=True,serial_factory=Link)
    assert r["verdict"]=="PASS" and r["stop_ack"] and r["completed"]==3
    assert [m["duty_measured_pct"] for m in r["measurements"]]==[25,50,75]
    assert Link.commands==[Kind.HELLO,Kind.SET,Kind.SET,Kind.SET,Kind.STOP]

def test_guard():
    with pytest.raises(ValueError):measure("mock",serial_factory=Link)
    assert not Link.commands

@pytest.mark.parametrize("attr",["bad_caps","bad_capture","bad_ack","wrong_duty"])
def test_fail(attr):
    r=measure("mock",isolated=True,serial_factory=type("Bad",(Link,),{attr:True}))
    assert r["verdict"]!="PASS"
    if attr=="bad_caps":assert Link.commands==[Kind.HELLO]
    else:assert Link.commands[-1]==Kind.STOP and r["stop_ack"]

def test_universal_pwm():
    r=measure("mock",isolated=True,serial_factory=type("Universal",(Link,),{"firmware":"0.22.0-universal-diag"}))
    assert r["verdict"]=="PASS" and r["stop_ack"]
