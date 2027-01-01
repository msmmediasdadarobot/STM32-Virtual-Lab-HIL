from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import probe_many

class Link:
    skipped=False
    def __init__(self,*a,**kw):
        self.rx=b"";self.n=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def write(self,raw):
        f=Frame.decode(raw[:-1])
        assert f.kind==Kind.HELLO
        self.n+=1
        self.rx=Frame.json(Kind.CAPS,7+self.n+(int(self.skipped) if self.n>1 else 0),
            {"device":"STM32-Virtual-Lab-HIL","protocol":1,"qualified":False,"physical_outputs":False},
            flags=2).encode()
        return len(raw)
    def read(self,n):
        part,self.rx=self.rx[:n],self.rx[n:]
        return part

def test_nominal():
    r=probe_many("fake",100,serial_factory=Link,interval=0)
    assert r["completed"]==100 and r["error"] is None and r["roundtrip_ms"]["mean"]>=0

def test_gap():
    class Gap(Link):skipped=True
    r=probe_many("fake",3,serial_factory=Gap,interval=0)
    assert r["completed"]==1 and r["attempted"]==2 and "discontinue" in r["error"]

def test_timeout():
    class Silent(Link):
        def write(self,raw):return len(raw)
    r=probe_many("fake",2,serial_factory=Silent,timeout=.005,interval=0)
    assert r["completed"]==0 and "manquante" in r["error"]

def test_gpio_levels():
    class Button(Link):
        def write(self,raw):
            f=Frame.decode(raw[:-1]);assert f.kind==Kind.HELLO and f.object()=={"diagnostic":"gpio_input"}
            self.n+=1
            self.rx=Frame.json(Kind.CAPS,self.n,{"device":"STM32-Virtual-Lab-HIL","protocol":1,
                "qualified":False,"physical_outputs":False,"diagnostic_gpio":"PC13",
                "gpio_raw":int(4<=self.n<=6)},flags=2).encode()
            return len(raw)
    r=probe_many("fake",9,serial_factory=Button,interval=0,gpio=True)
    assert r["gpio"]=={"pin":"PC13","samples":[0,0,0,1,1,1,0,0,0],"transitions":2,"stable_transitions":2,"verdict":"PASS"}
    r=probe_many("fake",2,serial_factory=Button,interval=0,gpio=True)
    assert r["gpio"]["verdict"]=="INCONCLUSIF"

def test_gpio_missing():
    r=probe_many("fake",2,serial_factory=Link,interval=0,gpio=True)
    assert r["completed"]==0 and "PC13" in r["error"]
