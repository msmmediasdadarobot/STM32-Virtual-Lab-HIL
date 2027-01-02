import json
import unittest
from stm32_hil.assessment_demo import make, evaluate_demo
from stm32_hil.bus_assessment import assess, assess_bytes, uart_frame

class BusAssessment(unittest.TestCase):
    def test_demos(self):
        for profile in ("TP10","TP11","TP12"):
            for faulty in (False,True):
                result=evaluate_demo(profile,faulty)
                self.assertEqual(result["status"], "FAIL" if faulty else "PASS")
                self.assertFalse(result["qualified"])
                self.assertFalse(result["lab_outputs_enabled"])
                self.assertEqual(len(result["source_sha256"]),64)
    def test_uart_corrupt(self):
        obj=make("TP10",True)
        r=assess(obj)
        self.assertEqual(r["error_count"],1)
        self.assertEqual(r["records"][500]["status"],"FAIL")
    def test_uart_framing(self):
        obj=make("TP10")
        obj["records"][3]["rx"]=obj["records"][3]["rx"][:-1]+"0"
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_uart_seed_wrap(self):
        obj=make("TP10")
        self.assertEqual(obj["records"][171]["tx"],uart_frame(0))
    def test_uart_wrong_tx_same_rx(self):
        obj=make("TP10")
        obj["records"][0]={"tx":uart_frame(1),"rx":uart_frame(1)}
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_i2c_signed_and_final_nack(self):
        obj=make("TP11")
        self.assertEqual(obj["records"][5]["bits"],"111111010")
        self.assertEqual(obj["records"][6]["bits"],"111100111")
        self.assertEqual(assess(obj)["status"],"PASS")
        obj["records"][6]["bits"]=obj["records"][6]["bits"][:-1]+"0"
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_spi_dontcare_miso(self):
        obj=make("TP12")
        obj["records"][0]["miso"]="1"*24
        obj["records"][1]["miso"]="1"*16+obj["records"][1]["miso"][-8:]
        self.assertEqual(assess(obj)["status"],"PASS")
        obj["records"][1]["miso"]="0"*24
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_missing_and_extra(self):
        obj=make("TP12")
        obj["records"].pop()
        self.assertEqual(assess(obj)["status"],"FAIL")
        obj["complete"]=False
        self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
        obj=make("TP12")
        obj["records"].append(obj["records"][1])
        self.assertEqual(assess(obj)["status"],"FAIL")
    def test_loss(self):
        for profile in ("TP10","TP11","TP12"):
            obj=make(profile)
            obj["lost_records"]=1
            self.assertEqual(assess(obj)["status"],"INCONCLUSIF")
    def test_bad_fields(self):
        obj=make("TP12")
        obj["records"][1]["miso"]="2"*24
        with self.assertRaises(ValueError):assess(obj)
        obj=make("TP11")
        obj["reference"]["temperature_centi"]=True
        with self.assertRaises(ValueError):assess(obj)
        obj=make("TP10")
        obj["complete"]=1
        with self.assertRaises(ValueError):assess(obj)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):assess_bytes(b'{"format":1,"format":2}')
    def test_report_does_not_reimport(self):
        with self.assertRaises(ValueError):assess_bytes(json.dumps(evaluate_demo("TP12")).encode())
