import pytest
from stm32_hil.blackbox import evaluate, parse_capture, load_capture
import json

def cap(profile,rows,end=None,loss=0):
    rows=sorted(rows,key=lambda r:r[0])
    return parse_capture(dict(profile=profile,start_us=0,end_us=end or (rows[-1][0]+100000 if rows else 100000),lost_events=loss,
                              events=[dict(time_us=t,channel=c,level=v) for t,c,v in rows]))

def square(channel,period,n,duty=.5):
    return [(i*period,channel,1) for i in range(n+1)]+[(i*period+int(period*duty),channel,0) for i in range(n)]

@pytest.mark.parametrize("profile,channel,period,n",[("TP01","D1",1000000,10),("TP04","P1",1000,100)])
def test_periodic_nominal(profile,channel,period,n):
    assert evaluate(cap(profile,square(channel,period,n))).status=="PASS"

@pytest.mark.parametrize("profile,channel,period,n",[("TP01","D1",900000,10),("TP04","P1",1100,100)])
def test_periodic_fault(profile,channel,period,n):
    assert evaluate(cap(profile,square(channel,period,n))).status=="FAIL"

def test_duty_failure():
    assert evaluate(cap("TP01",square("D1",1000000,10,.7))).status=="FAIL"

def test_missing_or_lost():
    assert evaluate(cap("TP01",square("D1",1000000,9))).status=="INCONCLUSIF"
    assert evaluate(cap("TP01",square("D1",1000000,10),loss=1)).status=="INCONCLUSIF"
    assert evaluate(cap("TP01",[],end=12000000)).status=="FAIL"

def gpio(delay=5000):
    return [(i*100000,"G1",1-i%2) for i in range(20)]+[(i*100000+delay,"D1",1-i%2) for i in range(20)]

def test_gpio_and_missing():
    assert evaluate(cap("TP02",gpio())).status=="PASS"
    assert evaluate(cap("TP02",gpio(51000))).status=="FAIL"
    assert evaluate(cap("TP02",gpio()[:-1])).status=="FAIL"

def exti(delay=2000):
    return [(i*100000,"G1",1) for i in range(20)]+[(i*100000+50000,"G1",0) for i in range(20)]+[(i*100000+delay,"P1",1) for i in range(20)]+[(i*100000+delay+4000,"P1",0) for i in range(20)]

def test_exti_nominal_and_fault():
    assert evaluate(cap("TP03",exti())).status=="PASS"
    assert evaluate(cap("TP03",exti(11000))).status=="FAIL"
    assert evaluate(cap("TP03",[row for row in exti() if not (row[1]=="P1" and row[0]>=1900000)])).status=="FAIL"

def test_input_validation(tmp_path):
    with pytest.raises(ValueError):cap("TP01",[(1,"P1",1),(2,"P1",1)])
    p=tmp_path/"capture.json";p.write_text(json.dumps(dict(profile="TP01",start_us=0,end_us=1,lost_events=0,events=[])))
    assert evaluate(load_capture(p)).status=="INCONCLUSIF"
