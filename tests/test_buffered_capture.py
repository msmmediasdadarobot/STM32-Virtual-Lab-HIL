import struct
import pytest
from stm32_hil.protocol import Frame,Kind,ProtocolError
from stm32_hil.buffered_capture import capture,summarize,COUNT,PAGE

class MockBuffer:
    firmware="0.16.0-buffered"
    bad_page=False
    writes=[]
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0;self.cursor=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):p,self.rx=self.rx[:n],self.rx[n:];return p
    def write(self,raw):
        f=Frame.decode(raw[:-1]);assert f.kind==Kind.HELLO
        cmd=f.object()["diagnostic"];self.writes.append(cmd);self.seq+=1
        if cmd=="buffer_identify":
            r=Frame.json(Kind.CAPS,self.seq,dict(device="STM32-Virtual-Lab-HIL",protocol=1,
                firmware=self.firmware,diagnostic_buffer="D1_B1_1KHZ",qualified=False,
                physical_outputs=False,lab_outputs_enabled=False,channels=[]),flags=2)
        elif cmd=="buffer_start":r=Frame(Kind.STATUS,self.seq,struct.pack("<BH",1,0),2)
        elif cmd=="buffer_status":r=Frame(Kind.STATUS,self.seq,struct.pack("<BH",2,COUNT),2)
        elif cmd=="buffer_next":
            start=self.cursor;n=min(PAGE,COUNT-start)
            payload=struct.pack("<HH",start+int(self.bad_page),n)
            payload+=b"".join(struct.pack("<IB",i*1000,2*((i//1000)%2)) for i in range(start,start+n))
            self.cursor+=n;r=Frame(Kind.SAMPLES,self.seq,payload,2)
        else:raise AssertionError(cmd)
        self.rx=r.encode();return len(raw)

def test_complete(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    MockBuffer.writes.clear()
    r=capture("mock",isolated=True,serial_factory=MockBuffer)
    assert r["completed"]==COUNT and r["summary"]["verdict"]=="PASS"
    assert r["summary"]["sample_rate_hz"]==1000 and MockBuffer.writes.count("buffer_next")==100

def test_bad_page(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    class Bad(MockBuffer):bad_page=True
    with pytest.raises(ProtocolError):capture("mock",isolated=True,serial_factory=Bad)

def test_guard_and_timing():
    with pytest.raises(ValueError):capture("mock",serial_factory=MockBuffer)
    r=summarize([i*2000 for i in range(COUNT)],[2*((i//1000)%2) for i in range(COUNT)])
    assert r["verdict"]=="INCONCLUSIF" and not r["timing_ok"]
    assert summarize([i*1000 for i in range(COUNT)],[0]*COUNT)["verdict"]=="INCONCLUSIF"

def test_progress_and_cancel(monkeypatch):
    from stm32_hil.buffered_capture import CaptureCancelled
    monkeypatch.setattr("time.sleep",lambda _:None)
    stages=[]
    r=capture("mock",isolated=True,serial_factory=MockBuffer,on_progress=lambda *v:stages.append(v))
    assert stages[0]==("acquisition",0,COUNT)
    assert stages[-1]==("transfert",COUNT,COUNT)
    assert r["completed"]==COUNT
    MockBuffer.writes.clear()
    with pytest.raises(CaptureCancelled):
        capture("mock",isolated=True,serial_factory=MockBuffer,cancelled=lambda:True)
    assert MockBuffer.writes==[]
    with pytest.raises(CaptureCancelled):
        capture("mock",isolated=True,serial_factory=MockBuffer,
                cancelled=lambda:MockBuffer.writes.count("buffer_next")>=2)
    assert MockBuffer.writes.count("buffer_next")==2

def test_universal_buffer(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None)
    r=capture("mock",isolated=True,serial_factory=type("Universal",(MockBuffer,),{"firmware":"0.22.0-universal-diag"}))
    assert r["completed"]==COUNT and r["summary"]["verdict"]=="PASS"
