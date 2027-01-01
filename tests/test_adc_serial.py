from stm32_hil.protocol import Frame,Kind
from stm32_hil.serial_link import probe_many
from stm32_hil.diagnostics import run
import pytest
class Link:
    raw=1500
    cal=1650
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):part,self.rx=self.rx[:n],self.rx[n:];return part
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1
        assert f.kind==Kind.HELLO and f.object()=={"diagnostic":"adc_vrefint"}
        o={"device":"STM32-Virtual-Lab-HIL","protocol":1,"firmware":"0.7.0-adc","qualified":False,
            "physical_outputs":False,"lab_outputs_enabled":False,"diagnostic_adc":"ADC1_IN0_VREFINT",
            "adc_raw":self.raw,"vrefint_cal":self.cal}
        self.rx=Frame.json(Kind.CAPS,self.seq,o,flags=2).encode();return len(raw)
def test_adc_nominal():
    r=probe_many("mock",20,adc=True,serial_factory=Link,interval=0)
    assert r["completed"]==20 and r["adc"]["verdict"]=="PASS"
    assert r["adc"]["summary_mv"]["mean"]==3300
@pytest.mark.parametrize("attr",["raw","cal"])
def test_adc_invalid(attr):
    Bad=type("Bad",(Link,),{attr:0})
    r=probe_many("mock",2,adc=True,serial_factory=Bad,interval=0)
    assert r["error"] and r["completed"]==0
def test_adc_out_of_range():
    Bad=type("Bad",(Link,),{"raw":1000})
    r=probe_many("mock",2,adc=True,serial_factory=Bad,interval=0)
    assert r["completed"]==2 and r["adc"]["verdict"]=="INCONCLUSIF"
def test_adc_cli_explicit():
    with pytest.raises(SystemExit):run(["--adc-test","--auto","--repeat","20"])
