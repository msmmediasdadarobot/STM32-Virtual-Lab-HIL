from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import led_test
from stm32_hil.diagnostics import run
import pytest

class MockPWM:
    firmware="0.6.0-pwm"
    duties=[]
    timeout_release=True
    registers_ok=True
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0;self.active=False
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):part,self.rx=self.rx[:n],self.rx[n:];return part
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1
        if f.kind==Kind.HELLO:
            if self.timeout_release:self.active=False
            o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":self.firmware,
               "diagnostic_pwm":"TIM2_CH1_PA5","qualified":False,"physical_outputs":self.active,"lab_outputs_enabled":False}
            k=Kind.CAPS
        else:
            o={"seq":f.seq,"code":"OK"};k=Kind.ACK
            if f.kind==Kind.SET:
                req=f.object();d=req["duty_pct"]
                assert req=={"diagnostic":"pwm_led","duty_pct":d,"isolated":True}
                self.duties.append(d)
                self.active=True;o.update(duty_pct=d,frequency_hz_nominal=1000,duration_ms=1200,registers_ok=self.registers_ok)
            elif f.kind==Kind.STOP:self.active=False
            else:raise AssertionError("Unexpected command")
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

def test_pwm_nominal(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    MockPWM.duties.clear()
    r=led_test("mock",pwm=True,serial_factory=MockPWM)
    assert r["completed"]==3 and r["stop_ack"] and r["error"] is None
    assert MockPWM.duties==[25,50,75]

@pytest.mark.parametrize("fault",["registers_ok","timeout_release"])
def test_pwm_failure(monkeypatch,fault):
    monkeypatch.setattr("time.sleep",lambda _:None)
    Fault=type("Fault",(MockPWM,),{fault:False})
    MockPWM.duties.clear()
    r=led_test("mock",pwm=True,serial_factory=Fault)
    assert r["completed"]==0 and r["stop_ack"] and r["error"]
    assert MockPWM.duties==[25]

def test_pwm_cli_confirmation():
    with pytest.raises(SystemExit):run(["--pwm-test","--port","mock"])


def test_universal_identity(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    U=type("Universal",(MockPWM,),{"firmware":"0.22.0-universal-diag"})
    r=led_test("mock",pwm=True,serial_factory=U)
    assert r["completed"]==3 and r["stop_ack"] and r["error"] is None
