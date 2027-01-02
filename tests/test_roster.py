import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from stm32_hil.pedagogy import Register,PROFILES
from stm32_hil.roster import read_roster,write_template,filtered_students,export_progress
from stm32_hil.lab_sheets import sheet
from stm32_hil.assessment_demo import make

class RosterTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.reg=Register(self.root/"db.sqlite")
    def csv(self,text):
        p=self.root/"students.csv";p.write_text(text,encoding="utf-8-sig");return p
    def test_import_csv_and_persistence(self):
        rows=read_roster(self.csv("code;nom;groupe;promotion\n001;Élève Un;G1;2027\n002;Élève Deux;G2;2027\n"))
        self.assertEqual(self.reg.import_students(rows),2)
        self.assertEqual({r["code"] for r in Register(self.reg.path).students()},{"001","002"})
    def test_comma_and_tab(self):
        for sep in (",","\t"):
            p=self.csv(sep.join(("code","nom","groupe","promotion"))+"\n"+sep.join(("E1","Nom","G1","2027")))
            self.assertEqual(read_roster(p),[("E1","Nom","G1","2027")])
    def test_bad_files(self):
        for content in ("bad;nom;groupe;promotion\n1;Nom;G1;P",
                        "code;nom;groupe;promotion\n1;Nom;;P",
                        "code;nom;groupe;promotion\n1;Nom;G;P\n1;Other;G;P",
                        'code;nom;groupe;promotion\n1;"Nom;G;P',
                        "code;nom;groupe;promotion\n1;Nom;G;P;Extra"):
            with self.subTest(content=content),self.assertRaises(ValueError):read_roster(self.csv(content))
    def test_atomic_duplicates_archived(self):
        sid=self.reg.add_student("E1","One","G1","P")
        self.reg.set_student_active(sid,False)
        with self.assertRaises(ValueError):self.reg.import_students([("E2","Two","G","P"),("E1","Other","G","P")])
        self.assertEqual(len(self.reg.students()),1)
    def test_atomic_bad_row(self):
        with self.assertRaises(ValueError):self.reg.import_students([("E2","Two","G","P"),("E3","","G","P")])
        self.assertFalse(self.reg.students())
    def test_template(self):
        p=self.root/"template.csv";write_template(p)
        self.assertEqual(p.read_text(encoding="utf-8-sig").strip(),"code;nom;groupe;promotion")
    def test_filter(self):
        a=self.reg.add_student("E1","Élève Un","G1","P")
        self.reg.add_student("E2","Other","G2","Q")
        self.reg.set_student_active(a,False)
        self.assertEqual([r["id"] for r in filtered_students(self.reg.students(),"ÉLÈVE","G1","P",False)],[a])
        self.assertEqual(len(filtered_students(self.reg.students(),active=True)),1)
    def test_archive_restore_and_delete(self):
        a=self.reg.add_student("E1","One","G1","P")
        b=self.reg.add_student("E2","Two","G1","P")
        t=self.reg.add_session("TP","TP01","G1")
        p=self.root/"capture.json";p.write_text(json.dumps(make("TP01")))
        self.reg.archive(a,t,p)
        self.reg.set_student_active(a,False)
        with self.assertRaises(ValueError):self.reg.archive(a,t,p)
        with self.assertRaises(ValueError):self.reg.delete_student(a)
        self.assertEqual(len(self.reg.attempts(a)),1)
        self.reg.set_student_active(a,True)
        self.assertTrue(next(r for r in self.reg.students() if r["id"]==a)["active"])
        self.reg.delete_student(b);self.assertEqual(len(self.reg.students()),1)
    def test_progress_latest_no_demo(self):
        a=self.reg.add_student("E1","One","G1","P")
        t=self.reg.add_session("TP","TP01","G1")
        t2=self.reg.add_session("Retry","TP01","G1")
        p=self.root/"capture.json"
        def archive(t,fault=False,external=False):
            obj=make("TP01",fault)
            if external:obj["source"]="EXTERNAL_UNVERIFIED"
            p.write_text(json.dumps(obj));return self.reg.archive(a,t,p)
        archive(t)
        self.assertEqual(self.reg.progress()[0]["observed"],0)
        x=archive(t,external=True);self.reg.review(x,"Prof","Vérifié",0)
        self.assertEqual(self.reg.progress()[0]["average"],0)
        y=archive(t2,True,True)
        r=self.reg.progress()[0];self.assertEqual(r["observed"],1);self.assertIsNone(r["average"])
        self.assertEqual(r["cells"]["TP01"]["attempt_id"],y)
        archive(t2)
        self.assertEqual(self.reg.progress()[0]["cells"]["TP01"]["status"],"FAIL")
        self.reg.review(y,"Prof","Vérifié",4)
        self.assertEqual(self.reg.progress()[0]["average"],4)
        self.reg.review(y,"Prof","Retirée",None)
        self.assertIsNone(self.reg.progress()[0]["average"])
    def test_export_progress(self):
        self.reg.add_student("=E1","One","G1","P")
        p=self.root/"releve.csv";export_progress(p,self.reg.progress())
        with p.open(encoding="utf-8-sig") as f:r=next(csv.DictReader(f,delimiter=";"))
        self.assertEqual(r["code"],"'=E1");self.assertEqual(r["TP16_note_sur_20"],"")
        self.assertEqual(r["TP_observes_externes"],"0")
    def test_sheets(self):
        for tp in PROFILES:
            self.assertTrue(all(sheet(tp).values()))
        with self.assertRaises(ValueError):sheet("TP17")
    @unittest.skipUnless(importlib.util.find_spec("openpyxl"),"openpyxl indisponible")
    def test_xlsx_and_formulas(self):
        from openpyxl import Workbook
        p=self.root/"students.xlsx";w=Workbook();s=w.active
        s.append(["code","nom","groupe","promotion"]);s.append(["0001","Un","G1","2027"]);w.save(p);w.close()
        self.assertEqual(read_roster(p),[("0001","Un","G1","2027")])
        w=Workbook();s=w.active;s.append(["code","nom","groupe","promotion"]);s.append(["=1+1","Un","G1","2027"]);w.save(p);w.close()
        with self.assertRaises(ValueError):read_roster(p)
