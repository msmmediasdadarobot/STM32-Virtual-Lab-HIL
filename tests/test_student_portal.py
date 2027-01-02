"""Student navigation and privacy regression: synthetic register, no hardware."""
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import urlencode
from html.parser import HTMLParser
import re
from stm32_hil.web_simulation import defaults
from stm32_hil.auth import AuthStore
from stm32_hil.pedagogy import Register, PROFILES
from stm32_hil.notebook import NotebookStore
from stm32_hil.local_portal import create_server

class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.paths=set()
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        if tag=="a":self.paths.add(dict(attrs).get("href"))

def test_student_read_only_portal(tmp_path):
    adb=tmp_path/"accounts"
    reg=Register(adb)
    one=reg.add_student("S1","Student <script>","G1","M1")
    two=reg.add_student("S2","Other student","G1","M1")
    private=reg.add_session("PWM <script>","TP06","G1",15,3)
    other=reg.add_session("Other group secret","TP01","G2",15,3)
    empty=reg.add_session("GPIO session","TP01","G1",15,3)
    auth=AuthStore(adb)
    auth.bootstrap("teacher","teacher-password")
    t=auth.login("teacher","teacher-password")
    for sid,login in ((one,"student1"),(two,"student2")):
        auth.provision_student(t,sid,login,"temp-password-1")
        temp=auth.login(login,"temp-password-1")
        auth.change_password(temp,"temp-password-1","student-password")
    store=NotebookStore(adb)
    row=store.open(one,private)
    content={"prep":"<script>alert(1)</script>","measurements":"Synthetic values","analysis":"Analysis","conclusion":"Conclusion"}
    row=store.save(row["id"],row["revision"],content,submit=True)
    row=store.correct(row["id"],row["revision"],"teacher","Feedback <script>",16.5)
    own=row["id"]
    foreign=store.open(two,private)["id"]
    server=create_server(tmp_path/"research",adb,0)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    origin=f"http://127.0.0.1:{server.server_port}"
    def req(path="/",cookie=None,fields=None):
        headers={}
        if cookie:headers["Cookie"]=cookie
        if fields is not None:headers.update({"Origin":origin,"Content-Type":"application/x-www-form-urlencoded"})
        c=HTTPConnection("127.0.0.1",server.server_port,timeout=10)
        try:
            c.request("POST" if fields is not None else "GET",path,urlencode(fields) if fields is not None else None,headers)
            r=c.getresponse();return r.status,dict(r.getheaders()),r.read().decode()
        finally:c.close()
    def login(name,pw):
        status,headers,_=req("/login",fields={"realm":"regular","login":name,"password":pw})
        assert status==303
        return headers["Set-Cookie"].split(";")[0]
    try:
        assert req("/student/catalog")[0]==403
        student=login("student1","student-password")
        teacher=login("teacher","teacher-password")
        status,headers,home=req(cookie=student)
        assert status==200 and "0.48.0" in home and "Student &lt;script&gt;" in home
        assert "Other group secret" not in home and "Other student" not in home
        assert f"/student/session/{private}" in Links(home).paths and f"/student/session/{empty}" in Links(home).paths
        assert "Cache-Control" in headers and "default-src 'none'" in headers["Content-Security-Policy"]
        status,_,catalog=req("/student/catalog",student)
        assert status==200
        assert {p for p in Links(catalog).paths if p.startswith("/student/tp/")}=={f"/student/tp/{p}" for p in PROFILES}
        for p in PROFILES:
            code,_,body=req(f"/student/tp/{p}",student)
            assert code==200 and "Travail à remettre" in body and "Résultat attendu" in body
        assert req("/student/tp/TP99",student)[0]==404
        assert req("/student/sim/TP06")[0]==403
        assert req("/student/sim/TP06",teacher)[0]==403
        assert req("/student/sim/TP99",student)[0]==404
        code,_,form=req("/student/sim/TP06",student)
        assert code==200 and "Exécuter la simulation" in form
        csrf=re.search('name="csrf" value="([^"]+)"',form)[1]
        fields={**defaults("TP06"),"csrf":csrf,"action":"run"}
        assert req("/student/sim/TP06",student,{**fields,"csrf":"bad"})[0]==403
        code,_,model=req("/student/sim/TP06",student,fields)
        assert code==200 and "Oscilloscope virtuel" in model and "Analyseur logique" in model
        code,_,error=req("/student/sim/TP06",student,{**fields,"value":"99"})
        assert code==400 and "hors plage" in error
        code,heads,capture=req("/student/sim/TP06",student,{**fields,"action":"csv"})
        assert code==200 and heads["Content-Type"].startswith("text/csv") and "SYNTHETIC,0.48.0,TP06" in capture
        assert req("/student/sim/TP06",teacher,fields)[0]==403
        assert req(f"/student/session/{other}",student)[0]==404
        assert req("/student/session/9999999999999999999",student)[0]==404
        assert req("/student/sessions",teacher)[0]==403
        code,_,body=req(f"/student/session/{private}",student)
        assert code==200 and "16.5/20" in body and "PWM &lt;script&gt;" in body
        code,_,body=req("/student/notebooks",student)
        assert code==200 and f"/student/notebook/{own}" in Links(body).paths and f"/student/notebook/{foreign}" not in Links(body).paths
        code,_,body=req(f"/student/notebook/{own}",student)
        assert code==200 and "&lt;script&gt;alert(1)&lt;/script&gt;" in body and "Feedback &lt;script&gt;" in body and "<script>" not in body
        assert req(f"/student/notebook/{foreign}",student)[0]==404
        assert req(f"/student/notebook/{own}",teacher)[0]==403
        assert req(f"/student/session/{empty}",student)[0]==200
        assert len(store.list(student_id=one))==1  # GET never creates a notebook
        auth.reset_student(t,one,"new-temporary-password")
        assert req("/student/catalog",student)[0]==403
        temp=login("student1","new-temporary-password")
        assert req("/student/catalog",temp)[0]==403
        assert req("/student/sim/TP06",temp)[0]==403
        form=req(cookie=temp)[2]
        temp_cs=re.search('name="csrf" value="([^"]+)"',form)[1]
        assert req("/student/sim/TP06",temp,{**fields,"csrf":temp_cs})[0]==403
        assert "Changer le mot de passe temporaire" in req(cookie=temp)[2]
    finally:server.shutdown();server.server_close();thread.join(5)
