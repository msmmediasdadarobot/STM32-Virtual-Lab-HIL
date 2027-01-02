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
