from types import SimpleNamespace
from stm32_hil.diagnostics import inventory,choose,run
import pytest,json

def port(device,vid):
    return SimpleNamespace(device=device,description="VCP",vid=vid,pid=0x374b)
def test_inventory_dedup():
    items=inventory(lambda:[port("/dev/tty.usbmodem1",0x483),port("/dev/cu.usbmodem1",0x483),port("COM3",None)])
    assert len(items)==2
    assert choose(items,auto=True)=="/dev/cu.usbmodem1"
    with pytest.raises(ValueError):choose(items,explicit="COM99")

def test_ambiguous_auto():
    items=inventory(lambda:[port("COM1",0x483),port("COM2",0x483)])
    with pytest.raises(ValueError):choose(items,auto=True)

def test_run_report(tmp_path,capsys):
    dest=tmp_path/"report.json"
    def scan():return inventory(lambda:[port("COM5",0x483)])
    def probe(p):
        assert p=="COM5"
        return {"device":"STM32-Virtual-Lab-HIL","qualified":False,"physical_outputs":False}
    assert run(["--auto","--report",str(dest)],scan=scan,probe_fn=probe)==0
    assert json.loads(dest.read_text())["status"]=="hil_diagnostic_ok"
    assert run(["--auto"],scan=scan,probe_fn=lambda p:{"qualified":True})==1
    assert "aucune activation" in capsys.readouterr().out

def test_burst_report(tmp_path):
    dest=tmp_path/"burst.json"
    scan=lambda:inventory(lambda:[port("COM5",0x483)])
    def repeat(p,n):
        assert p=="COM5" and n==100
        return {"requested":n,"completed":n,"hil":{"qualified":False,"physical_outputs":False},"error":None}
    assert run(["--auto","--repeat","100","--report",str(dest)],scan=scan,repeat_fn=repeat)==0
    assert json.loads(dest.read_text())["campaign"]["completed"]==100
