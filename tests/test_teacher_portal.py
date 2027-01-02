"""Authenticated teacher Web/desktop interoperability; synthetic data only."""
import csv
import io
import re
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from stm32_hil.auth import AuthStore
from stm32_hil.local_portal import create_server
from stm32_hil.notebook import NotebookStore
from stm32_hil.pedagogy import Register
from stm32_hil.scientific_review import ScientificReview
from stm32_hil.web_simulation import defaults, run


class TeacherPortalTests(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            adb = Path(tmp)/"accounts"
            rdb = Path(tmp)/"research"
            reg = Register(adb)
            first = reg.add_student("=S1","Student <script>","G1","M1")
            second = reg.add_student("S2","Private student","G2","M1")
            a = reg.add_session("GPIO <script>","TP01","G1")
            b = reg.add_session("Other group","TP02","G2")
            auth = AuthStore(adb)
            auth.bootstrap("teacher","teacher-password")
            t=auth.login("teacher","teacher-password")
            auth.provision_student(t,first,"student","temporary-password")
            token=auth.login("student","temporary-password")
            auth.change_password(token,"temporary-password","student-password")
            reviewer_store=ScientificReview(rdb)
            coordinator=reviewer_store.coordinator(auth,t)
            coordinator.create_reviewer("reviewer","temporary-password")
            t_review=reviewer_store.login("reviewer","temporary-password")
            reviewer_store.change_password(t_review,"temporary-password","reviewer-password")
            notebooks=NotebookStore(adb)
            fields=dict(prep="<script>prep</script>",measurements="synthetic",analysis="analysis",conclusion="conclusion")
            row=notebooks.open(first,a)
            result=run("TP01",defaults("TP01"))
            row=notebooks.attach_simulation(row["id"],row["revision"],result.sim,result.shot,web_config=result.config)
            row=notebooks.save(row["id"],row["revision"],fields,submit=True)
            nid=row["id"]; evidence=notebooks.evidence(nid)[0]["id"]
            draft=notebooks.open(second,b)
            draft=notebooks.save(draft["id"],draft["revision"],{**fields,"prep":"DRAFT SECRET"})
            draftid=draft["id"]
            server=create_server(rdb,adb,0)
            thread=Thread(target=server.serve_forever,daemon=True);thread.start()
            port=server.server_port;origin=f"http://127.0.0.1:{port}"
            def req(path="/",cookie=None,data=None,*,origin_=origin):
                connection=HTTPConnection("127.0.0.1",port,timeout=10)
                headers={}
                if cookie:headers["Cookie"]=cookie
                if data is not None:headers.update({"Origin":origin_,"Content-Type":"application/x-www-form-urlencoded"})
                try:
                    connection.request("POST" if data is not None else "GET",path,urlencode(data) if data is not None else None,headers)
                    response=connection.getresponse()
                    content=response.read()
                    return response.status,dict(response.getheaders()),content
                finally:connection.close()
            def login(name,password,realm="regular"):
                status,h,_=req("/login",data={"realm":realm,"login":name,"password":password})
                self.assertEqual(status,303)
                return h["Set-Cookie"].split(";")[0]
            def csrf(cookie):
                return re.search(rb'name="csrf" value="([^"]+)"',req(cookie=cookie)[2])[1].decode()
            try:
                root="/teacher/notebooks"
                detail=f"/teacher/notebook/{nid}"
                correction=detail+"/correct"
                teacher=login("teacher","teacher-password")
                student=login("student","student-password")
                reviewer=login("reviewer","reviewer-password","reviewer")
                tc=csrf(teacher)
                with self.subTest("dashboard and classroom"):
                    status,_,home=req(cookie=teacher)
                    self.assertEqual(status,200)
                    self.assertIn(b"Espace enseignant",home)
                    self.assertIn(b"Coordination scientifique",home)
                    self.assertNotIn(b"DRAFT SECRET",home)
                    sessions=req("/teacher/sessions",teacher)[2]
                    self.assertIn(b"GPIO &lt;script&gt;",sessions)
                    self.assertIn(b"Other group",sessions)
                    roster=req(f"/teacher/session/{b}",teacher)[2]
                    self.assertIn(b"Private student",roster)
                    self.assertIn(b"Non remis",roster)
                    self.assertNotIn(b"DRAFT SECRET",roster)
                    self.assertNotIn(f"/teacher/notebook/{draftid}".encode(),roster)
                    self.assertEqual(req("/teacher/session/999",teacher)[0],404)
                with self.subTest("submitted-only, filters and CSV"):
                    status,_,listed=req(root,teacher)
                    self.assertEqual(status,200)
                    self.assertIn(b"Student &lt;script&gt;",listed)
                    self.assertNotIn(b"Private student",listed)
                    self.assertNotIn(b"DRAFT SECRET",listed)
                    self.assertIn(b"1 carnet(s)",req(root+"?status=pending&session="+str(a),teacher)[2])
                    self.assertIn(b"0 carnet(s)",req(root+"?status=graded",teacher)[2])
                    self.assertIn(b"0 carnet(s)",req(root+"?group=G2",teacher)[2])
                    self.assertEqual(req(root+"?page=999",teacher)[0],400)
                    self.assertEqual(req(root+"?status=pending&status=graded",teacher)[0],400)
                    self.assertEqual(req(root+"?session=9223372036854775808",teacher)[0],400)
                    status,headers,raw=req(root+"/export?group=G1",teacher)
                    self.assertEqual(status,200)
                    self.assertIn("attachment",headers["Content-Disposition"])
                    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")),delimiter=";"))
                    self.assertEqual(len(rows),1)
                    self.assertEqual(rows[0]["code"],"'=S1")
                    self.assertEqual(rows[0]["note_manuelle_sur_20"],"")
                    self.assertNotIn("feedback",rows[0])
                with self.subTest("drafts, evidence and access"):
                    for cookie in (None,student,reviewer):
                        for path in (root,root+"/export",detail,detail+f"/evidence/{evidence}/download","/teacher/sessions","/teacher/science"):
                            self.assertEqual(req(path,cookie)[0],403)
                    self.assertEqual(req(f"/teacher/notebook/{draftid}",teacher)[0],404)
                    self.assertEqual(req(f"/teacher/notebook/{draftid}/evidence/{evidence}/download",teacher)[0],404)
                    self.assertEqual(req(detail+"/evidence/999",teacher)[0],404)
                    status,_,body=req(detail,teacher)
                    self.assertEqual(status,200)
                    self.assertIn(b"&lt;script&gt;prep&lt;/script&gt;",body)
                    self.assertIn(b"Enregistrer la correction",body)
                    self.assertNotIn(b"Remettre le carnet",body)
                    view=req(detail+f"/evidence/{evidence}",teacher)
                    self.assertEqual(view[0],200)
                    self.assertIn(b"SYNTHETIC",view[2])
                    self.assertIn((detail+f"/evidence/{evidence}/download").encode(),view[2])
                    status,_,raw=req(detail+f"/evidence/{evidence}/download",teacher)
                    self.assertEqual(status,200)
                    self.assertEqual(raw,notebooks.evidence_item(nid,evidence)["payload"])
                with self.subTest("manual correction, validation, CSRF, sync"):
                    data={"csrf":tc,"revision":row["revision"],"grade":"16.5","feedback":"Feedback <script>","confirm":"1"}
                    self.assertEqual(req(correction,student,{**data,"csrf":csrf(student)})[0],403)
                    self.assertEqual(req(correction,reviewer,{**data,"csrf":csrf(reviewer)})[0],403)
                    self.assertEqual(req(correction,teacher,{**data,"csrf":"bad"})[0],403)
                    self.assertEqual(req(correction,teacher,data,origin_="null")[0],403)
                    self.assertEqual(req(correction,teacher,{**data,"confirm":"0"})[0],400)
                    self.assertEqual(req(f"/teacher/notebook/{draftid}/correct",teacher,data)[0],404)
                    for bad in ("NaN","21","-1","1e1","20.01","5.123"):
                        self.assertEqual(req(correction,teacher,{**data,"grade":bad})[0],400)
                    self.assertEqual(req(correction,teacher,{**data,"feedback":" "})[0],400)
                    self.assertEqual(notebooks.history(nid),[])
                    self.assertEqual(req(correction,teacher,data)[0],303)
                    current=notebooks.get(nid)
                    self.assertEqual(current["grade"],16.5)
                    self.assertEqual(current["reviewer"],"teacher")
                    self.assertEqual(current["content"],fields)
                    self.assertEqual(len(notebooks.history(nid)),1)
                    self.assertIn(b"16.5/20",req(f"/student/notebook/{nid}",student)[2])
                    self.assertIn(b"Feedback &lt;script&gt;",req(f"/student/notebook/{nid}",student)[2])
                    stale=req(correction,teacher,{**data,"grade":"19"})
                    self.assertEqual(stale[0],409)
                    self.assertNotIn(b"Enregistrer la correction",stale[2])
                    self.assertEqual(len(notebooks.history(nid)),1)
                    self.assertEqual(req(correction,teacher,{**data,"revision":current["revision"],"grade":"18,25","feedback":"Updated"})[0],303)
                    self.assertEqual(notebooks.get(nid)["grade"],18.25)
                    self.assertEqual(len(notebooks.history(nid)),2)
                    self.assertIn(b"16.5/20",req(detail,teacher)[2])
                    self.assertEqual(reg.attempts(),[])
                    self.assertIn(b"1 carnet(s)",req(root+"?status=graded",teacher)[2])
                    self.assertIn(b"18.25",req(root+"/export",teacher)[2])
                with self.subTest("integrity of attachments"):
                    with reg.db() as db:db.execute("UPDATE notebook_evidence SET sha256=? WHERE id=?",("0"*64,evidence))
                    self.assertEqual(req(detail+f"/evidence/{evidence}/download",teacher)[0],404)
            finally:
                server.shutdown();server.server_close();thread.join(5)


if __name__=="__main__":
    unittest.main()
