import json
import unittest
from stm32_hil.assessment_demo import make,evaluate_demo,PROFILES
from stm32_hil.digital_assessment import assess,assess_bytes

class DigitalAssessment(unittest.TestCase):
    def test_all_demos(self):
        self.assertEqual(len(PROFILES),16)
        for p in PROFILES:
            for f in (False,True):
                with self.subTest(p=p,f=f):
                    r=evaluate_demo(p,f)
                    self.assertEqual(r["status"],"FAIL" if f else "PASS")
                    self.assertFalse(r["qualified"])
                    self.assertEqual(len(r["source_sha256"]),64)
    def test_duty_fault(self):
        r=evaluate_demo("TP01",True);self.assertEqual(r["records"][4]["status"],"FAIL")
        self.assertEqual(r["records"][4]["raw"]["duty_pct"],70)
    def test_frequency_fault(self):
        r=evaluate_demo("TP04",True);self.assertEqual(r["error_count"],100)
    def test_gpio_delay(self):
        r=evaluate_demo("TP02",True);self.assertEqual(r["error_count"],1)
        self.assertIn("60 ms",r["records"][9]["observed"])
    def test_exti_missing_is_local(self):
        r=evaluate_demo("TP03",True)
        self.assertEqual(r["error_count"],1)
        self.assertEqual(r["records"][9]["status"],"FAIL")
        self.assertEqual(r["records"][10]["status"],"PASS")
    def test_exti_incomplete_pulse(self):
        obj=make("TP03");events=obj["scenarios"][0]["events"]
        events.remove([e for e in events if e["channel"]=="P1"][-1])
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_insufficient_window(self):
        obj=make("TP01");s=obj["scenarios"][0];s["events"]=s["events"][:3];s["end_us"]=1000000
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_long_no_edges(self):
        obj=make("TP01");s=obj["scenarios"][0];s["events"]=[];s["end_us"]=13000000
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_lost(self):
        for p in ("TP01","TP02","TP03","TP04","TP05"):
            obj=make(p);obj["scenarios"][0]["lost_events"]=1
            self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_wrong_channel(self):
        obj=make("TP01");obj["scenarios"][0]["events"][0]["channel"]="P1"
        with self.assertRaises(ValueError):assess(obj)
    def test_tp05_requires_report(self):
        obj=make("TP05");obj["scenarios"][0]["reported_hz"]=[]
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_tp05_missing_reference(self):
        obj=make("TP05");obj["scenarios"].pop()
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_tp05_bad_stimulus(self):
        obj=make("TP05");s=obj["scenarios"][0]
        for e in s["events"]:e["time_us"]*=2
        s["end_us"]*=2
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_tp05_fault(self):
        r=evaluate_demo("TP05",True);self.assertEqual(r["error_count"],1)
        self.assertEqual([x["label"] for x in r["records"] if x["status"]=="FAIL"],["500 Hz · Rapport 5"])
    def test_duplicate_and_malformed(self):
        obj=make("TP05");obj["scenarios"][1]=obj["scenarios"][0]
        with self.assertRaises(ValueError):assess(obj)
        with self.assertRaises(ValueError):assess_bytes(b'{"profile":1,"profile":2}')
        with self.assertRaises(ValueError):assess_bytes(json.dumps(evaluate_demo("TP01")).encode())
    def test_legacy_stays_compatible(self):
        from stm32_hil.blackbox import parse_capture,evaluate
        for p in ("TP01","TP02","TP03","TP04"):
            for f in (False,True):
                obj=make(p,f)["scenarios"][0]
                self.assertEqual(evaluate(parse_capture(dict(profile=p,**obj))).status,"FAIL" if f else "PASS")
