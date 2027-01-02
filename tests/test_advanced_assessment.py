import json
import unittest
from stm32_hil.assessment_demo import make,evaluate_demo
from stm32_hil.advanced_assessment import assess,assess_bytes,PROFILES

class AdvancedAssessment(unittest.TestCase):
    def test_demos(self):
        for p in PROFILES:
            for f in (False,True):
                with self.subTest(p=p,f=f):
                    r=evaluate_demo(p,f)
                    self.assertEqual(r["status"],"FAIL" if f else "PASS")
                    self.assertFalse(r["qualified"])
                    self.assertFalse(r["lab_outputs_enabled"])
                    self.assertEqual(len(r["source_sha256"]),64)
    def test_dma_missing(self):
        r=evaluate_demo("TP09",True)
        self.assertEqual(r["observed_count"],99)
        self.assertEqual(r["error_count"],1)
        self.assertEqual(r["records"][49]["status"],"FAIL")
    def test_dma_bad_mean(self):
        obj=make("TP09")
        obj["records"][0]["pairs"]=[[0,4095]]*32
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_dma_size(self):
        obj=make("TP09");obj["records"][0]["pairs"].pop()
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_dma_invalid_code(self):
        obj=make("TP09");obj["records"][0]["pairs"][0][0]=True
        with self.assertRaises(ValueError):assess(obj)
    def test_echo_timeout(self):
        r=evaluate_demo("TP13",True)
        self.assertEqual(r["records"][1]["observed"],"TIMEOUT")
        self.assertEqual(r["error_count"],1)
    def test_echo_short(self):
        obj=make("TP13");obj["records"][0]["window_us"]=1000
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_echo_wrong_distance(self):
        obj=make("TP13");obj["records"][1]["echo_end_us"]+=2000
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_echo_bad_edges(self):
        obj=make("TP13");obj["records"][0]["echo_end_us"]=100
        with self.assertRaises(ValueError):assess(obj)
    def test_pid_error(self):
        r=evaluate_demo("TP15",True)
        self.assertAlmostEqual(r["metrics"]["erreur_finale_c"],25)
        self.assertIsNone(r["metrics"]["temps_etablissement_observe_s"])
    def test_pid_overshoot(self):
        obj=make("TP15");obj["records"][300]["temperature_c"]=61
        r=assess(obj)
        self.assertEqual(r["status"],"FAIL")
        self.assertEqual(r["metrics"]["depassement_observe_c"],11)
    def test_pid_missing(self):
        obj=make("TP15");obj["records"].pop()
        r=assess(obj)
        self.assertEqual(r["status"],"FAIL")
        self.assertIsNone(r["metrics"]["erreur_finale_c"])
    def test_pid_settling(self):
        r=evaluate_demo("TP15")
        self.assertGreater(r["metrics"]["temps_etablissement_observe_s"],0)
        self.assertLess(r["metrics"]["temps_etablissement_observe_s"],60)
    def test_rtos_latency(self):
        r=evaluate_demo("TP16",True)
        self.assertGreater(r["metrics"]["latence_max_ms"],20)
        self.assertEqual(r["error_count"],1)
    def test_rtos_period(self):
        obj=make("TP16");obj["records"][1]["time_ms"]+=2
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_rtos_missing(self):
        obj=make("TP16");obj["records"].pop()
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_incomplete_and_loss(self):
        for p in PROFILES:
            for key,value in (("complete",False),("lost_records",1)):
                obj=make(p);obj[key]=value
                r=assess(obj)
                self.assertEqual(r["status"],"INCONCLUSIF")
                self.assertTrue(all(x["status"]=="INCONCLUSIF" for x in r["records"]))
    def test_duplicates(self):
        for p in PROFILES:
            obj=make(p);obj["records"].append(obj["records"][0])
            with self.assertRaises(ValueError):assess(obj)
    def test_reject_report_and_duplicate_json_key(self):
        with self.assertRaises(ValueError):assess_bytes(json.dumps(evaluate_demo("TP09")).encode())
        with self.assertRaises(ValueError):assess_bytes(b'{"profile":1,"profile":2}')
