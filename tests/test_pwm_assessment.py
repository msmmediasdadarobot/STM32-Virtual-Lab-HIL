import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from stm32_hil.pwm_assessment import FORMAT, assess, load, main

def fixture(profile="TP06",uncertainty=1,source="SYNTHETIC",cycles=12):
    rows=[]
    refs=(.5,1.5,2.5) if profile=="TP06" else (0,90,180)
    for ref in refs:
        p=1000 if profile=="TP06" else 20000
        h=round(p*ref/3.3) if profile=="TP06" else round(1000+1000*ref/180)
        events=[]
        for i in range(cycles+1):
            events.append(dict(time_us=i*p,channel="P1",level=1))
            if i<cycles:events.append(dict(time_us=i*p+h,channel="P1",level=0))
        rows.append(dict(reference=ref,start_us=0,end_us=cycles*p,lost_events=0,events=events))
    return dict(format=FORMAT,profile=profile,source=source,edge_uncertainty_us=uncertainty,scenarios=rows)

class Assessment(unittest.TestCase):
    def test_nominal(self):
        for profile in ("TP06","TP14"):
            r=assess(fixture(profile));self.assertEqual(r["status"],"PASS");self.assertFalse(r["qualified"])
            self.assertEqual(len(r["scenarios"]),3)
    def test_bad_width(self):
        r=fixture("TP14");r["scenarios"][1]["events"][1]["time_us"]=2500
        self.assertEqual(assess(r)["status"],"FAIL")
    def test_bad_frequency(self):
        r=fixture()
        for e in r["scenarios"][0]["events"]:e["time_us"]*=2
        r["scenarios"][0]["end_us"]*=2
        self.assertEqual(assess(r)["status"],"FAIL")
    def test_uncertainty(self):
        self.assertEqual(assess(fixture(uncertainty=20))["status"],"INCONCLUSIF")
    def test_loss(self):
        r=fixture();r["scenarios"][2]["lost_events"]=1
        self.assertEqual(assess(r)["status"],"INCONCLUSIF")
    def test_missing_and_short(self):
        r=fixture();r["scenarios"].pop();self.assertEqual(assess(r)["status"],"INCONCLUSIF")
        self.assertEqual(assess(fixture(cycles=5))["status"],"INCONCLUSIF")
    def test_invalid_schema(self):
        for field,val in (("edge_uncertainty_us",True),("edge_uncertainty_us",float("nan")),("profile","TP03"),("source","PHYSICAL_VERIFIED")):
            r=fixture();r[field]=val
            with self.assertRaises(ValueError):assess(r)
    def test_external_uncertainty(self):
        with self.assertRaises(ValueError):assess(fixture(source="EXTERNAL_UNVERIFIED",uncertainty=0))
    def test_duplicate_reference_wrong_channel(self):
        r=fixture();r["scenarios"][1]["reference"]=.5
        with self.assertRaises(ValueError):assess(r)
        r=fixture();r["scenarios"][0]["events"][0]["channel"]="D1"
        with self.assertRaises(ValueError):assess(r)
    def test_read_report(self):
        with TemporaryDirectory() as temp:
            path=Path(temp)/"input.json";dest=Path(temp)/"evaluation.json"
            path.write_text(json.dumps(fixture()))
            self.assertEqual(len(load(path)["source_sha256"]),64)
            from contextlib import redirect_stdout
            from io import StringIO
            with redirect_stdout(StringIO()):
                self.assertEqual(main([str(path),"--report",str(dest)]),0)
                self.assertEqual(main([str(path),"--report",str(path)]),1)
            self.assertEqual(json.loads(dest.read_text())["status"],"PASS")
if __name__=="__main__":unittest.main()
