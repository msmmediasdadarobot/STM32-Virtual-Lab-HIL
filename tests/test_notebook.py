import tempfile
import unittest
from pathlib import Path
from stm32_hil.notebook import NotebookStore,FIELDS,report_html
from stm32_hil.pedagogy import Register

class NotebookTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"registry.sqlite3"
        self.reg=Register(self.path);self.store=NotebookStore(self.path)
        self.sid=self.reg.add_student("E01","Étudiant","G1","2027")
        self.tid=self.reg.add_session("Atelier","TP01","G1")
        self.data={k:"Observation\nMesure" for k,_ in FIELDS}
    def open(self):return self.store.open(self.sid,self.tid)
    def submit(self):
        r=self.open();return self.store.save(r["id"],r["revision"],self.data,True)
    def test_existing_register_and_reopen(self):
        r=self.open();s=self.store.save(r["id"],r["revision"],self.data)
        self.assertEqual(s["state"],"DRAFT")
        other=NotebookStore(self.path).open(self.sid,self.tid)
        self.assertEqual(other["content"],self.data)
        self.assertEqual(other["id"],r["id"]);self.assertEqual(len(self.store.list()),1)
        self.assertEqual(self.reg.students()[0]["code"],"E01")
    def test_group_and_archived(self):
        other=self.reg.add_session("Différent","TP01","G2")
        with self.assertRaises(ValueError):self.store.open(self.sid,other)
        r=self.open();self.reg.set_student_active(self.sid,False)
        with self.assertRaises(ValueError):self.open()
        with self.assertRaises(ValueError):self.store.save(r["id"],r["revision"],self.data)
    def test_submission_requires_all_fields(self):
        r=self.open();data=dict(self.data,conclusion=" ")
        with self.assertRaises(ValueError):self.store.save(r["id"],r["revision"],data,True)
        self.assertEqual(self.store.get(r["id"])["state"],"DRAFT")
    def test_no_automatic_grade_or_attempt(self):
        r=self.submit()
        self.assertEqual(r["state"],"SUBMITTED")
        self.assertTrue(r["submitted_utc"])
        self.assertEqual(self.reg.attempts(),[])
        self.assertIsNone(self.reg.progress()[0]["average"])
    def test_stale_edit_and_lock(self):
        r=self.open();self.store.save(r["id"],r["revision"],self.data)
        with self.assertRaises(ValueError):self.store.save(r["id"],r["revision"],self.data)
        r=self.open();r=self.store.save(r["id"],r["revision"],self.data,True)
        with self.assertRaises(ValueError):self.store.save(r["id"],r["revision"],self.data)
        self.assertEqual(self.open()["state"],"SUBMITTED")
    def test_review_only_after_submission(self):
        r=self.open()
        with self.assertRaises(ValueError):self.store.review(r["id"],"Prof","Bien")
        r=self.submit()
        with self.assertRaises(ValueError):self.store.review(r["id"],"Prof"," ")
        r=self.store.review(r["id"],"Prof","Bien\nCompléter les mesures")
        self.assertEqual(r["state"],"REVIEWED")
        self.assertEqual(self.open()["feedback"],"Bien\nCompléter les mesures")
        with self.assertRaises(ValueError):self.store.review(r["id"],"Autre","Autre retour")
    def test_inbox_and_delete_protection(self):
        r=self.open()
        self.assertEqual(self.store.list(submitted_only=True),[])
        with self.assertRaises(ValueError):self.reg.delete_student(self.sid)
        r=self.submit();self.assertEqual(self.store.list(submitted_only=True)[0]["id"],r["id"])
        self.reg.set_student_active(self.sid,False)
        self.assertEqual(self.store.get(r["id"])["state"],"SUBMITTED")
        self.assertEqual(self.store.review(r["id"],"Prof","Retour")["state"],"REVIEWED")
    def test_validation(self):
        r=self.open()
        for data in ({},dict(self.data,prep="x"*20001),dict(self.data,prep="a\0b"),dict(self.data,prep=1)):
            with self.assertRaises(ValueError):self.store.save(r["id"],r["revision"],data)
        self.assertEqual(self.store.get(r["id"])["revision"],0)
    def test_report_escapes(self):
        r=self.open();r=self.store.save(r["id"],r["revision"],dict(self.data,analysis="<script>test</script>"))
        html=report_html(r)
        self.assertIn("&lt;script&gt;",html);self.assertNotIn("<script>",html)
        self.assertIn("Brouillon",html);self.assertIn("non authentifiées",html)
    def test_separate_sessions(self):
        t2=self.reg.add_session("Autre","TP02","G1")
        self.assertNotEqual(self.open()["id"],self.store.open(self.sid,t2)["id"])
        self.assertEqual(len(self.store.list()),2)
    def test_upgrade_existing_db(self):
        with self.reg.db() as db:db.execute("DROP TABLE notebooks")
        store=NotebookStore(self.path)
        self.assertEqual(store.register.students()[0]["id"],self.sid)
        self.assertEqual(store.open(self.sid,self.tid)["state"],"DRAFT")
    def test_manual_grade_and_history(self):
        r=self.submit()
        r0=self.store.correct(r["id"],r["revision"],"Prof","À reprendre",0)
        self.assertEqual(r0["grade"],0)
        self.assertIn("0/20",report_html(r0))
        self.assertEqual(self.store.summary(),dict(drafts=0,submitted=1,pending=0,graded=1))
        with self.assertRaises(ValueError):
            self.store.correct(r["id"],r["revision"],"Prof","Obsolète",12)
        r1=self.store.correct(r0["id"],r0["revision"],"Prof","Bien",17.5)
        self.assertEqual(self.store.history(r1["id"])[0]["grade"],17.5)
        self.assertEqual(self.store.history(r1["id"])[1]["grade"],0)
        self.assertEqual(NotebookStore(self.path).open(self.sid,self.tid)["grade"],17.5)
        self.assertEqual(r1["content"],self.data)
        self.assertEqual(self.reg.attempts(),[])
        self.assertIsNone(self.reg.progress()[0]["average"])

    def test_invalid_grade_and_draft(self):
        r=self.open()
        with self.assertRaises(ValueError):
            self.store.correct(r["id"],r["revision"],"Prof","Retour",12)
        r=self.submit()
        for grade in (-1,21,float("nan"),True,None,"12"):
            with self.assertRaises(ValueError):
                self.store.correct(r["id"],r["revision"],"Prof","Retour",grade)
        with self.assertRaises(ValueError):
            self.store.correct(r["id"],r["revision"],"Prof"," ",12)
        self.assertEqual(self.store.history(r["id"]),[])
        self.assertEqual(self.store.summary()["pending"],1)

    def test_legacy_review_migration(self):
        r=self.submit()
        old=self.store.review(r["id"],"Ancien","Retour initial")
        with self.reg.db() as db:db.execute("DROP TABLE notebook_corrections")
        store=NotebookStore(self.path)
        self.assertEqual(store.get(r["id"])["feedback"],"Retour initial")
        self.assertEqual(store.summary()["pending"],1)
        new=store.correct(old["id"],old["revision"],"Prof","Correction",15)
        self.assertEqual(new["grade"],15)
        self.assertEqual(store.history(old["id"])[1]["feedback"],"Retour initial")
        self.assertIsNone(store.history(old["id"])[1]["grade"])

    def test_progress_and_csv(self):
        from stm32_hil.notebook import export_notebook_progress
        import csv
        r=self.submit()
        self.store.correct(r["id"],r["revision"],"Prof","Retour",0)
        t2=self.reg.add_session("Suite","TP01","G1")
        other=self.store.open(self.sid,t2)
        students=self.reg.students()
        self.assertEqual(self.store.progress(students)[0]["cells"]["TP01"]["grade"],0)
        self.assertEqual(self.store.summary(session_id=t2)["drafts"],1)
        path=self.path.parent/"reports.csv"
        export_notebook_progress(path,self.store.progress(students))
        with path.open(encoding="utf-8-sig") as f:
            row=next(csv.DictReader(f,delimiter=";"))
        self.assertEqual(row["TP01_note_rapport_sur_20"],"0.0")
        self.assertEqual(row["TP02_note_rapport_sur_20"],"")
        self.store.save(other["id"],other["revision"],self.data,True)
        self.assertIsNone(self.store.progress(students)[0]["cells"]["TP01"]["grade"])
        self.assertEqual(self.store.summary(student_id=self.sid)["submitted"],2)
