import pytest
from stm32_hil.safety import classify,require_idle_if_status
from stm32_hil.diagnostics import run

def caps(**updates):
    return dict(device="STM32-Virtual-Lab-HIL",protocol=1,firmware="0.31.0-universal-status",qualified=False,
        channels=[],physical_outputs=False,lab_outputs_enabled=False,safe_state="SAFE",buffer_busy=False,g1_idle=True)|updates

@pytest.mark.parametrize("changes,expected",[
    ({},"SAFE_IDLE"),({"buffer_busy":True},"BUSY"),({"physical_outputs":True,"g1_idle":False},"BUSY"),
    ({"safe_state":"FAULT"},"FAULT"),({"safe_state":"FAULT","buffer_busy":True},"INVALID"),
    ({"safe_state":"BOOT"},"NOT_READY"),({"g1_idle":False},"NOT_READY"),({"qualified":True},"INVALID"),
    ({"buffer_busy":0},"INVALID"),({"physical_outputs":None},"INVALID"),
    ({"firmware":"0.22.0-universal-diag"},"UNKNOWN")])
def test_classification(changes,expected):
    data=caps(**changes)
    assert classify(data)==expected
    if expected not in ("SAFE_IDLE","UNKNOWN"):
        with pytest.raises(ValueError):require_idle_if_status(data)
    else:require_idle_if_status(data)

@pytest.mark.parametrize("state,code",[("SAFE",0),("FAULT",2)])
def test_cli(state,code,tmp_path):
    import json
    path=tmp_path/"hil.json"
    scan=lambda:[dict(port="COM1",st_candidate=True)]
    def probe(port):
        assert port=="COM1"
        return caps(safe_state=state)
    assert run(["--auto","--safety","--report",str(path)],scan=scan,probe_fn=probe)==code
    assert json.loads(path.read_text())["safety"]==("SAFE_IDLE" if code==0 else "FAULT")
