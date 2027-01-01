from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import led_test
from stm32_hil.diagnostics import run
import pytest

class MockLed:
    writes=[]
    timeout_release=True
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0;self.active=False
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):part,self.rx=self.rx[:n],self.rx[n:];return part
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.writes.append(f.kind);self.seq+=1
        if f.kind==Kind.HELLO:
            if self.timeout_release:self.active=False
            o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":"0.5.0-led-pulse",
               "diagnostic_led":"PA5","qualified":False,"physical_outputs":self.active,"lab_outputs_enabled":False}
            k=Kind.CAPS
        else:
            o={"seq":f.seq,"code":"OK"};k=Kind.ACK
            if f.kind==Kind.SET:
                assert f.object()=={"diagnostic":"led_pulse","isolated":True}
                self.active=True;o.update(led_raw=1,duration_ms=500)
            elif f.kind==Kind.STOP:self.active=False
            else:raise AssertionError("Unexpected command")
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

def test_led_nominal(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    MockLed.writes.clear()
    r=led_test("mock",serial_factory=MockLed)
    assert r["completed"]==3 and r["stop_ack"] and r["error"] is None
    assert MockLed.writes.count(Kind.SET)==3 and MockLed.writes[-1]==Kind.STOP

def test_led_timeout_fails_safe(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Stuck(MockLed):timeout_release=False
    r=led_test("mock",serial_factory=Stuck)
    assert r["completed"]==0 and r["stop_ack"] and r["error"]

def test_led_cli_confirmation():
    with pytest.raises(SystemExit):run(["--led-test","--port","mock"])
