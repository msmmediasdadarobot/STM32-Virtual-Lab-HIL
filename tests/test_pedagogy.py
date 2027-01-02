import csv
import json
import tempfile
import unittest
from pathlib import Path
from stm32_hil.assessment_demo import make,evaluate_demo,PROFILES
from stm32_hil.pedagogy import Register,decode_import,export_csv

class Pedagogy(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.reg=Register(self.root/"register.sqlite3")
        self.sid=self.reg.add_student("S01","Étudiant Test","G1","2027")
        self.tid=self.reg.add_session("Atelier","TP01","G1",18,4)

    def file(self,obj,name="data.json"):
        p=self.root/name;p.write_text(json.dumps(obj,ensure_ascii=False));return p

    def capture(self,fault=False,external=False):
        obj=make("TP01",fault)
        if external:obj["source"]="EXTERNAL_UNVERIFIED"
        return self.file(obj)

    def test_all_formats_raw_and_report(self):
        for p in PROFILES:
            for faulty in (False,True):
                expected="FAIL" if faulty else "PASS"
                for obj,origin in ((make(p,faulty),"RECALCULATED"),(evaluate_demo(p,faulty),"IMPORTED_REPORT")):
                    r=decode_import(json.dumps(obj).encode())
                    self.assertEqual(r["profile"],p);self.assertEqual(r["status"],expected);self.assertEqual(r["origin"],origin)

    def test_persistence(self):
        path=self.capture()
        a=self.reg.archive(self.sid,self.tid,path)
        other=Register(self.reg.path)
        self.assertEqual(other.get_attempt(a)["raw"],path.read_bytes())
        self.assertEqual(other.attempts()[0]["status"],"PASS")
        self.assertEqual(other.dashboard()["synthetic"],1)

    def test_duplicate(self):
        path=self.capture();self.reg.archive(self.sid,self.tid,path)
        with self.assertRaises(ValueError):self.reg.archive(self.sid,self.tid,path)

    def test_mismatched_group(self):
        s=self.reg.add_student("S02","Autre","G2","2027")
        with self.assertRaises(ValueError):self.reg.archive(s,self.tid,self.capture())

    def test_mismatched_profile(self):
        with self.assertRaises(ValueError):self.reg.archive(self.sid,self.tid,self.file(make("TP02")))

    def test_no_synthetic_grade(self):
        a=self.reg.archive(self.sid,self.tid,self.capture())
        self.assertIsNone(self.reg.suggested(self.reg.attempts()[0]))
        with self.assertRaises(ValueError):self.reg.review(a,"Prof","Revu",20)

    def test_external_requires_review(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(external=True))
        r=self.reg.attempts()[0]
        self.assertEqual(self.reg.suggested(r),18)
        self.assertIsNone(r["grade"])
        self.reg.review(a,"Prof","Contrôle effectué",18)
        self.assertEqual(self.reg.attempts()[0]["grade"],18)
        self.assertEqual(self.reg.dashboard()["average"],18)

    def test_fail_grade(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(fault=True,external=True))
        self.assertEqual(self.reg.suggested(self.reg.attempts()[0]),4)
        self.reg.review(a,"Prof","Vérifié",4)
        self.assertEqual(self.reg.dashboard()["average"],4)

    def test_history_and_revoke(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(external=True))
        self.reg.review(a,"Prof","Vérifié",15)
        self.reg.review(a,"Prof","Retrait",None)
        self.assertIsNone(self.reg.attempts()[0]["grade"])
        self.assertEqual(len(self.reg.review_history(a)),2)
        self.assertIsNone(self.reg.dashboard()["average"])

    def test_ignore_synthetic_latest(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(external=True))
        self.reg.review(a,"Prof","Vérifié",18)
        self.reg.archive(self.sid,self.tid,self.capture())
        self.assertEqual(self.reg.dashboard()["average"],18)

    def test_latest_external_not_best(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(external=True))
        self.reg.review(a,"Prof","Vérifié",18)
        b=self.reg.archive(self.sid,self.tid,self.capture(external=True,fault=True))
        self.assertIsNone(self.reg.dashboard()["average"])
        self.reg.review(b,"Prof","Vérifié",4)
        self.assertEqual(self.reg.dashboard()["average"],4)

    def test_inconclusive(self):
        obj=make("TP01");obj["source"]="EXTERNAL_UNVERIFIED";obj["scenarios"][0]["lost_events"]=1
        a=self.reg.archive(self.sid,self.tid,self.file(obj))
        with self.assertRaises(ValueError):self.reg.review(a,"Prof","Revu",10)

    def test_barème(self):
        for a,b in ((21,0),(5,6),(True,0),(20,-1)):
            with self.assertRaises(ValueError):self.reg.add_session("X","TP01","G1",a,b)

    def test_report_provenance(self):
        obj=evaluate_demo("TP01")
        a=self.reg.archive(self.sid,self.tid,self.file(obj))
        self.assertEqual(self.reg.attempts()[0]["origin"],"IMPORTED_REPORT")
        obj["qualified"]=True
        with self.assertRaises(ValueError):decode_import(json.dumps(obj).encode())

    def test_reject_invalid(self):
        with self.assertRaises(ValueError):decode_import(b'{"format":1,"format":2}')
        with self.assertRaises(ValueError):decode_import(b'{"format":"foreign"}')
        obj=evaluate_demo("TP01");obj["profile"]="TP07"
        with self.assertRaises(ValueError):decode_import(json.dumps(obj).encode())

    def test_csv(self):
        sid=self.reg.add_student("=SUM(A1:A2)","=FORMULA","G1","2027")
        self.reg.archive(sid,self.tid,self.capture())
        path=self.root/"export.csv";export_csv(path,self.reg.attempts(sid))
        with path.open(encoding="utf-8-sig") as f:r=next(csv.DictReader(f,delimiter=";"))
        self.assertEqual(r["code"],"'=SUM(A1:A2)")
        self.assertEqual(r["grade"],"")

    def test_review_validation(self):
        a=self.reg.archive(self.sid,self.tid,self.capture(external=True))
        for g in (21,-1,True,float("nan")):
            with self.assertRaises(ValueError):self.reg.review(a,"Prof","Revu",g)
        with self.assertRaises(ValueError):self.reg.review(a,"Prof","",10)

    def test_edit(self):
        self.reg.edit_student(self.sid,"Autre nom","G2","2028")
        self.assertEqual(self.reg.students()[0]["group_name"],"G2")
