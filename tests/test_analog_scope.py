import struct
import pytest
from stm32_hil.analog_scope import capture,summarize,COUNT,PAGE
from stm32_hil.protocol import Frame,Kind

class Link:
    commands=[]
    bad_page=False
    bad_caps=False
    def __init__(self,*a,**kw):self.rx=b"";self.seq=0;self.cursor=0
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def reset_input_buffer(self):self.rx=b""
    @property
    def in_waiting(self):return len(self.rx)
    def read(self,n):p,self.rx=self.rx[:n],self.rx[n:];return p
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1;self.commands.append(f.kind)
        if f.kind==Kind.HELLO and not f.object():
            k=Kind.CAPS;o=dict(device="STM32-Virtual-Lab-HIL",protocol=1,firmware="bad" if self.bad_caps else "0.20.0-analog-scope",diagnostic_scope="PA4_DAC1_PA0_ADC1_1KHZ",qualified=False,physical_outputs=False,lab_outputs_enabled=False,channels=[])
            r=Frame.json(k,self.seq,o,flags=2)
        elif f.kind==Kind.SET:
            assert f.object()=={"diagnostic":"scope_loopback","isolated":True}
            r=Frame(Kind.STATUS,self.seq,struct.pack("<HB",COUNT,1),2)
        elif f.kind==Kind.HELLO:
            assert f.object()=={"diagnostic":"scope_next"}
            first=self.cursor;n=min(PAGE,COUNT-first);self.cursor+=n
            p=struct.pack("<HH",first+int(self.bad_page),n)
            p+=b"".join(struct.pack("<IH",i*1000,1024 if (i//50)%2==0 else 3072) for i in range(first,first+n))
            r=Frame(Kind.SAMPLES,self.seq,p,2)
        else:
            assert f.kind==Kind.STOP
            r=Frame.json(Kind.ACK,self.seq,dict(seq=f.seq,code="OK"),flags=2)
        self.rx=r.encode();return len(raw)

@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _:None);Link.commands.clear()

def test_capture():
    r=capture("mock",isolated=True,serial_factory=Link)
    assert r["verdict"]=="PASS" and r["completed"]==COUNT and r["stop_ack"] and r["output_released"]
    assert r["summary"]["frequency_hz_nominal"]==10 and r["summary"]["rising_edges"]==10
    assert Link.commands.count(Kind.SET)==1 and Link.commands[-1]==Kind.STOP

def test_guard():
    with pytest.raises(ValueError):capture("mock",serial_factory=Link)
    assert not Link.commands

def test_bad_page():
    r=capture("mock",isolated=True,serial_factory=type("Bad",(Link,),{"bad_page":True}))
    assert r["verdict"]=="INCONCLUSIF" and r["stop_ack"] and r["error"]

def test_bad_caps():
    r=capture("mock",isolated=True,serial_factory=type("Bad",(Link,),{"bad_caps":True}))
    assert r["error"] and Link.commands==[Kind.HELLO]

def test_missing_wave_timing():
    t=[i*1000 for i in range(COUNT)]
    assert summarize(t,[1024]*COUNT)["verdict"]=="FAIL"
    assert summarize([i*2000 for i in range(COUNT)],[1024 if i//50%2==0 else 3072 for i in range(COUNT)])["verdict"]=="FAIL"

def test_rail_clipping_mains_and_vpp():
    # Reproduce the class of fault without any operator-specific data.
    t=[i*1000 for i in range(COUNT)]
    a=[4095 if (i%20)<10 else 0 for i in range(COUNT)]
    r=summarize(t,a)
    assert r["verdict"]=="FAIL" and r["frequency_hz_nominal"]==50
    assert r["mains_like_interference"] and r["vpp_nominal"]==3.3
    assert r["sample_min_v_nominal"]==0 and r["sample_max_v_nominal"]==3.3
    assert r["near_zero_count"]==500 and r["near_full_scale_count"]==500

def test_inverted_phases_nonnegative_vpp():
    t=[i*1000 for i in range(COUNT)]
    a=[3072 if (i//50)%2==0 else 1024 for i in range(COUNT)]
    r=summarize(t,a)
    assert r["phase_delta_v_nominal"]<0 and r["vpp_nominal"]>0
    assert r["verdict"]=="FAIL" and not r["mains_like_interference"]

class DCLink(Link):
    firmware="0.21.0-analog-dc"
    mode="ground"
    def write(self,raw):
        f=Frame.decode(raw[:-1]);self.seq+=1;self.commands.append(f.kind)
        if f.kind==Kind.HELLO and not f.object():
            r=Frame.json(Kind.CAPS,self.seq,dict(device="STM32-Virtual-Lab-HIL",protocol=1,
                firmware=self.firmware,diagnostic_scope="PA4_DAC1_PA0_ADC1_1KHZ",
                diagnostic_dc=True,qualified=False,physical_outputs=False,lab_outputs_enabled=False,channels=[]),flags=2)
        elif f.kind==Kind.SET:
            assert f.object()==dict(diagnostic="scope_dac_dc" if self.mode=="dac" else "scope_adc_dc",isolated=True)
            if self.mode=="dac":
                r=Frame.json(Kind.ACK,self.seq,dict(seq=f.seq,code="OK",dac_code=2048,duration_ms=8000),flags=2)
            else:r=Frame(Kind.STATUS,self.seq,struct.pack("<HB",COUNT,1),2)
        elif f.kind==Kind.HELLO:
            assert f.object()==dict(diagnostic="scope_next")
            first=self.cursor;n=min(PAGE,COUNT-first);self.cursor+=n
            p=struct.pack("<HH",first,n)+b"".join(struct.pack("<IH",i*1000,4090 if self.mode=="3v3" else 2) for i in range(first,first+n))
            r=Frame(Kind.SAMPLES,self.seq,p,2)
        else:
            assert f.kind==Kind.STOP
            r=Frame.json(Kind.ACK,self.seq,dict(seq=f.seq,code="OK"),flags=2)
        self.rx=r.encode();return len(raw)

@pytest.mark.parametrize("mode",["ground","3v3"])
def test_dc_adc(mode):
    r=capture("mock",isolated=True,mode=mode,serial_factory=type("DC",(DCLink,),{"mode":mode}))
    assert r["verdict"]=="PASS" and r["completed"]==COUNT and r["stop_ack"]

def test_dc_adc_wrong_level():
    r=capture("mock",isolated=True,mode="3v3",serial_factory=DCLink)
    assert r["verdict"]=="FAIL"

def test_dc_dac_not_physical_pass():
    r=capture("mock",isolated=True,mode="dac",serial_factory=type("DC",(DCLink,),{"mode":"dac"}))
    assert r["verdict"]=="MESURE_MULTIMETRE_REQUISE" and r["stop_ack"] and r["output_released"]

def test_dc_refuses_old_firmware():
    r=capture("mock",isolated=True,mode="dac",serial_factory=Link)
    assert r["error"] and Link.commands==[Kind.HELLO]

def test_universal_analog_dc():
    r=capture("mock",isolated=True,mode="ground",serial_factory=type("Universal",(DCLink,),{"firmware":"0.22.0-universal-diag"}))
    assert r["verdict"]=="PASS" and r["stop_ack"]
