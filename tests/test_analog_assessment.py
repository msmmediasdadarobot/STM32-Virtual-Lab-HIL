import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from stm32_hil.analog_assessment import assess, load, main
from stm32_hil.assessment_demo import make, evaluate_demo, PROFILES

class Assessment(unittest.TestCase):
    def test_all_eight_demos(self):
        for profile in PROFILES:
            for faulty in (False, True):
                with self.subTest(profile=profile,faulty=faulty):
                    result=evaluate_demo(profile,faulty)
                    self.assertEqual(result["status"],"FAIL" if faulty else "PASS")
                    self.assertFalse(result["qualified"])
                    self.assertEqual(result["source"],"SYNTHETIC")
                    self.assertEqual(len(result["source_sha256"]),64)
    def test_uncertainty(self):
        obj=make("TP08");obj["error_uncertainty_v"]=.1
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_missing(self):
        obj=make("TP07");obj["scenarios"].pop()
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
        self.assertIsNone(assess(obj)["transfer_estimate"])
    def test_loss(self):
        obj=make("TP08");obj["scenarios"][0]["lost_samples"]=1
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_short(self):
        obj=make("TP07");obj["scenarios"][0]["samples"]=obj["scenarios"][0]["samples"][:9]
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_invalid_adc(self):
        for bad in (4096,-1,True,1.5):
            obj=make("TP07");obj["scenarios"][0]["samples"][0]=bad
            with self.assertRaises(ValueError):assess(obj)
    def test_invalid_dac(self):
        for bad in (3.4,-.1,True,float("nan")):
            obj=make("TP08");obj["scenarios"][0]["samples"][0]=bad
            with self.assertRaises(ValueError):assess(obj)
    def test_duplicate(self):
        obj=make("TP08");obj["scenarios"][1]["reference_v"]=.5
        with self.assertRaises(ValueError):assess(obj)
    def test_external_uncertainty(self):
        obj=make("TP08");obj.update(source="EXTERNAL_UNVERIFIED",error_uncertainty_v=0)
        with self.assertRaises(ValueError):assess(obj)
    def test_gain_offset(self):
        obj=make("TP08")
        for row in obj["scenarios"]:row["samples"]=[row["reference_v"]*.9+.1]*12
        fit=assess(obj)["transfer_estimate"]
        self.assertAlmostEqual(fit["gain"],.9)
        self.assertAlmostEqual(fit["offset_v"],.1)
    def test_saturation(self):
        obj=make("TP07");obj["scenarios"][2]["samples"]=[4095]*12
        result=assess(obj)
        self.assertEqual(result["status"],"FAIL")
        self.assertEqual(result["scenarios"][2]["near_rail_count"],12)
    def test_inclusive_boundary(self):
        obj=make('TP08');obj['error_uncertainty_v']=0
        obj['scenarios'][0]['samples']=[.56]*12
        self.assertEqual(assess(obj)['status'],'PASS')
        obj['scenarios'][0]['samples']=[.560001]*12
        self.assertEqual(assess(obj)['status'],'FAIL')
    def test_file(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"source.json";p.write_text(json.dumps(make("TP07")))
            self.assertEqual(load(p)["status"],"PASS")
            from contextlib import redirect_stdout
            from io import StringIO
            with redirect_stdout(StringIO()):
                self.assertEqual(main([str(p),"--report",str(p)]),1)
                self.assertEqual(main([str(p),"--report",str(Path(temp)/"report.json")]),0)
