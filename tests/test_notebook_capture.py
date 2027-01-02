import json
import tempfile
import unittest
from pathlib import Path
from stm32_hil.notebook import NotebookStore,FIELDS
from stm32_hil.notebook_capture import capture_simulation,plot_envelope,MAX_ITEMS
from stm32_hil.profiles import load_catalog
from stm32_hil.simulation import Simulation
from stm32_hil.pedagogy import PROFILES

class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"registry.sqlite"
        self.store=NotebookStore(self.path);reg=self.store.register
        self.sid=reg.add_student("E001","Test","G1","2027")
        self.tid=reg.add_session("Atelier","TP01","G1")
        self.row=self.store.open(self.sid,self.tid)
        self.catalog=load_catalog()
    def sim(self,tp="TP01"):
        s=Simulation(self.catalog[tp]);s.arm();s.start()
        for _ in range(6):s.advance(.5)
        if tp in ("TP09","TP10","TP11","TP12","TP13","TP14","TP15","TP16"):
            s.run_bus(2.5 if tp=="TP09" else 0)
        return s
    def test_all_profiles(self):
        for tp in PROFILES:
            with self.subTest(tp=tp):
                s=self.sim(tp)
                c=capture_simulation(s,s.snapshot())
                self.assertEqual(c["profile"],tp)
                self.assertEqual(c["source"],"SIMULATION_REFERENCE")
                self.assertTrue(c["traces"])
                json.dumps(c,allow_nan=False)
    def test_persistence_and_lock(self):
        s=self.sim();r=self.store.attach_simulation(self.row["id"],self.row["revision"],s,s.snapshot())
        e=NotebookStore(self.path).evidence(r["id"],True)[0]
        c=json.loads(e["payload"])
        self.assertEqual(c["profile"],"TP01")
        self.assertEqual(len(e["sha256"]),64)
        self.assertEqual(self.store.register.attempts(),[])
        with self.assertRaises(ValueError):self.store.attach_simulation(r["id"],self.row["revision"],s,s.snapshot())
        r=self.store.save(r["id"],r["revision"],{k:"Réponse" for k,_ in FIELDS},True)
        with self.assertRaises(ValueError):self.store.remove_evidence(r["id"],r["revision"],e["id"])
        with self.assertRaises(ValueError):self.store.attach_simulation(r["id"],r["revision"],s,s.snapshot())
        self.assertEqual(len(self.store.evidence(r["id"])),1)
    def test_wrong_profile_and_empty(self):
        s=self.sim("TP06")
        with self.assertRaises(ValueError):self.store.attach_simulation(self.row["id"],self.row["revision"],s,s.snapshot())
        s=self.sim();s.stop()
        with self.assertRaises(ValueError):capture_simulation(s,s.snapshot())
        s=Simulation(self.catalog["TP09"]);s.arm();s.start()
        with self.assertRaises(ValueError):capture_simulation(s,s.snapshot())
    def test_device_comparison(self):
        s=self.sim("TP06");s.set_value(1.5);s.advance(.1)
        c=capture_simulation(s,s.snapshot(window_s=.02,rate_hz=100000))
        self.assertEqual(len(c["comparisons"]),2)
        self.assertAlmostEqual(c["comparisons"][1]["target"],100*1.5/3.3)
        self.assertAlmostEqual(c["comparisons"][1]["observed"],100*1.5/3.3,delta=1.0)
        s.set_value(2.5);s.advance(.005)
        c=capture_simulation(s,s.snapshot(window_s=.02,rate_hz=100000))
        self.assertEqual(len(c["comparisons"]),1)
    def test_fault_gap_preserved(self):
        s=self.sim("TP09");s.run_bus(2.5,True)
        c=capture_simulation(s,s.snapshot())
        self.assertIn(None,c["traces"]["ADC1_V"])
        self.assertNotIn("ADC1_V",c["metrics"])
        self.assertEqual(len(c["scenario"]["rows"]),99)
    def test_plot_envelope_retains_extremes_and_gaps(self):
        bins=list(plot_envelope([0,.001,.002,.003,1],[0,3.3,None,0,0],10))
        self.assertEqual(bins[0][1:3],(0,3.3))
        self.assertFalse(bins[0][-1])
    def test_migration_and_delete_draft_piece(self):
        with self.store.register.db() as db:db.execute("DROP TABLE notebook_evidence")
        store=NotebookStore(self.path);r=store.get(self.row["id"])
        self.assertEqual(store.evidence(r["id"]),[])
        s=self.sim();r=store.attach_simulation(r["id"],r["revision"],s,s.snapshot())
        e=store.evidence(r["id"])[0]
        r=store.remove_evidence(r["id"],r["revision"],e["id"])
        self.assertEqual(store.evidence(r["id"]),[])
        self.assertEqual(r["state"],"DRAFT")
