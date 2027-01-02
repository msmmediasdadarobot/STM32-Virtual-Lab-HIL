import tempfile
import unittest
from pathlib import Path
import numpy as np
from stm32_hil.research import arbitration, diagnostic_level, icc_absolute, weighted_kappa, ancova, RUBRIC, register,list_runs
from stm32_hil.research_report import export_pack

class ResearchTests(unittest.TestCase):
    def test_rubric_and_rules(self):
        self.assertEqual(sum(sum(v.values()) for v in RUBRIC.values()),100)
        self.assertEqual([diagnostic_level(v) for v in [0,6,7,12,13,19,20,25]],[0,0,1,1,2,2,3,3])
        self.assertEqual(arbitration(80,75,2,2),{"rule":"mean","score":77.5})
        self.assertEqual(arbitration(80,70,2,2)["rule"],"consensus")
        self.assertIsNone(arbitration(80,70,2,2)["score"])
        self.assertEqual(arbitration(80,70,2,2,consensus=74)["score"],74)
        self.assertEqual(arbitration(80,76,0,2,third=79)["score"],79)
        self.assertEqual(arbitration(80,69,2,2,third=78)["score"],78)
        with self.assertRaises(ValueError):arbitration(101,75,2,2)
    def test_agreement(self):
        self.assertAlmostEqual(icc_absolute([[10,10],[20,20],[30,30]]),1)
        self.assertAlmostEqual(weighted_kappa(np.eye(4)),1)
        self.assertIsNone(weighted_kappa([[1,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0]]))
    def test_ancova_synthetic(self):
        pre=np.array([30,40,50,60,30,40,50,60])
        group=np.array([0]*4+[1]*4)
        y=20+pre*.5+group*5+np.array([1,-1,-1,1,2,-2,-2,2])
        r=ancova(y,pre,group,["a","a","b","b","c","c","d","d"])
        self.assertAlmostEqual(r["effect"],5);self.assertEqual(r["df"],3)
    def test_aggregate_storage_export(self):
        r={"study":"metrologie","source_kind":"synthetic_test","result_kind":"reproduced_calculation","sha256":"test","analysis_utc":"test","threshold_percent":.5,
            "note":"<script>alert(1)</script>","metrics":{"Test":{"n":2,"unit":"Hz","bias":0,"rmse":0,"max_relative_percent":0}}}
        with tempfile.TemporaryDirectory() as path:
            db=Path(path)/"test.sqlite3";register(db,r);self.assertEqual(list_runs(db),[r])
            export_pack(r,Path(path)/"export")
            self.assertNotIn("<script>",(Path(path)/"export/rapport.html").read_text())
            self.assertTrue((Path(path)/"export/tableau.csv").exists())

if __name__=="__main__":unittest.main()
