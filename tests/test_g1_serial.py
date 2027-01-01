from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import led_test
from stm32_hil.diagnostics import run
import pytest

class MockG1:
    writes=[]
    idle=True
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):p,self.rx=self.rx[:n],self.rx[n:];return p
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.writes.append(f.kind);self.seq+=1
        if f.kind==Kind.HELLO:
            o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":"0.13.0-g1-loopback",
               "diagnostic_g1":"PC6_PC7","qualified":False,"physical_outputs":False,
               "lab_outputs_enabled":False,"g1_idle":self.idle};k=Kind.CAPS
        else:
            o={"seq":f.seq,"code":"OK"};k=Kind.ACK
            if f.kind==Kind.SET:
                assert f.object()=={"diagnostic":"g1_loopback","isolated":True}
                o.update(g1_raw=1,d1_raw=1,duration_ms=1200)
            elif f.kind!=Kind.STOP:raise AssertionError("Unexpected command")
        self.rx=Frame.json(k,self.seq,o,flags=2).encode();return len(raw)

def test_g1_nominal(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    MockG1.writes.clear()
    r=led_test("mock",serial_factory=MockG1,g1=True)
    assert r["completed"]==3 and r["stop_ack"] and not r["error"]
    assert MockG1.writes.count(Kind.SET)==3 and MockG1.writes[-1]==Kind.STOP

def test_g1_refuses_non_idle(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Invalid(MockG1):idle=False
    MockG1.writes.clear()
    r=led_test("mock",serial_factory=Invalid,g1=True)
    assert r["error"] and Kind.SET not in MockG1.writes

def test_g1_cli_guard():
    with pytest.raises(SystemExit):run(["--g1-test","--port","mock"])
    with pytest.raises(SystemExit):run(["--g1-test","--isolated","--auto"])
