import tempfile
import unittest
import json
from pathlib import Path
from stm32_hil.universal_receipt import MODES, review, review_one
from stm32_hil.buffered_capture import summarize as buffer_summary
from stm32_hil.analog_scope import summarize as analog_summary
from stm32_hil.safety import STATUS_VERSION

def caps():
    return dict(device="STM32-Virtual-Lab-HIL", protocol=1, firmware=STATUS_VERSION,
                qualified=False, channels=[], physical_outputs=False, lab_outputs_enabled=False,
                safe_state="SAFE", buffer_busy=False, g1_idle=True,
                diagnostic_buffer="D1_B1_1KHZ", diagnostic_pwm_capture="PA5_TIM2_PA8_TIM1",
                diagnostic_scope="PA4_DAC1_PA0_ADC1_1KHZ")
def safety():
    return dict(hil=caps(), status="hil_safety_idle", safety="SAFE_IDLE")
def buffer(offset=0):
    t=list(range(0,12000000,1000)); b=[((i+offset)//1000)%2 for i in range(12000)]; d=[0]*12000
    return dict(hil=caps(), mode="hil_buffered_b1", requested=12000, completed=12000,
                time_us=t,b1_pc13=b,d1_pc7_unconnected=d,summary=buffer_summary(t,[2*x for x in b]),error=None)
def pwm():
    return dict(hil=caps(),mode="hil_pwm_capture_loopback",requested=3,completed=3,stop_ack=True,verdict="PASS",error=None,
                measurements=[dict(duty_reference_pct=d,period_ticks=1000,high_ticks=10*d,
                    duty_measured_pct=float(d),frequency_hz_nominal=1000.,output_released=True,verdict="PASS") for d in (25,50,75)])
def analog():
    t=list(range(0,1000000,1000)); a=[1024 if (i//50)%2==0 else 3072 for i in range(1000)]
    return dict(hil=caps(),mode="hil_analog_scope_loopback",requested=1000,completed=1000,stop_ack=True,
                output_released=True,verdict="PASS",error=None,time_us=t,adc_raw=a,summary=analog_summary(t,a))
class TestReceipt(unittest.TestCase):
    def test_valid_campaign(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths={}
            for role,r in zip(MODES,(safety(),buffer(),pwm(),analog(),buffer(100),safety()),strict=True):
                path=Path(tmp)/f"{role}.json"; path.write_text(json.dumps(r)); paths[role]=path
            result=review(paths)
            self.assertEqual(result["verdict"],"PASS_LOCAL_REPORTS")
            self.assertFalse(result["qualified"])
            paths["buffer_after"].write_text(json.dumps(buffer(),indent=2))
            self.assertEqual(review(paths)["verdict"],"INCONCLUSIF")
            paths["buffer_after"].unlink()
            self.assertEqual(review(paths)["verdict"],"INCONCLUSIF")
    def test_bad_safety(self):
        r=safety(); r["hil"]["safe_state"]="FAULT"
        with self.assertRaises(ValueError): review_one("safety_before",r)
    def test_wrong_version(self):
        r=safety(); r["hil"]["firmware"]="0.22.0-universal-diag"
        with self.assertRaises(ValueError): review_one("safety_before",r)
    def test_pwm_stop(self):
        r=pwm();r["stop_ack"]=False
        with self.assertRaises(ValueError): review_one("pwm",r)
    def test_pwm_tamper(self):
        r=pwm();r["measurements"][0]["high_ticks"]=750
        with self.assertRaises(ValueError): review_one("pwm",r)
    def test_analog_tamper(self):
        r=analog();r["adc_raw"]=[0]*1000
        with self.assertRaises(ValueError): review_one("analog",r)
    def test_buffer_tamper(self):
        r=buffer();r["b1_pc13"]=[0]*12000
        with self.assertRaises(ValueError): review_one("buffer_before",r)
    def test_wrong_mode(self):
        with self.assertRaises(ValueError): review_one("analog",pwm())
if __name__=="__main__":unittest.main()
