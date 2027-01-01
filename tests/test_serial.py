import pytest
from stm32_hil.serial_link import probe
from stm32_hil.protocol import Frame,Kind,ProtocolError

class FakeSerial:
    response=Frame.json(Kind.CAPS,1,{"device":"STM32-Virtual-Lab-HIL","protocol":1,"qualified":False}).encode()
    writes=[]
    def __init__(self,*a,**kw): self.data=self.response
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,n):
        data,self.data=self.data[:n],self.data[n:]
        return data
    def write(self,data):self.writes.append(data)

def test_handshake_only():
    FakeSerial.writes.clear()
    caps=probe("stub",serial_factory=FakeSerial)
    assert caps["qualified"] is False
    assert len(FakeSerial.writes)==1 and Frame.decode(FakeSerial.writes[0][:-1]).kind==Kind.HELLO

def test_wrong_device():
    class Wrong(FakeSerial):
        response=Frame.json(Kind.CAPS,1,{"device":"DUT","protocol":1}).encode()
    with pytest.raises(ProtocolError):probe("stub",serial_factory=Wrong)

def test_timeout():
    class Silent(FakeSerial): response=b""
    with pytest.raises(TimeoutError):probe("stub",timeout=.005,serial_factory=Silent)
