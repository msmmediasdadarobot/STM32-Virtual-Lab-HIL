"""Loopback integration tests: separate accounts, CSRF, scopes, shared database."""
from http.client import HTTPConnection
from urllib.parse import urlencode
from threading import Thread
import re
import pytest
from stm32_hil.local_portal import create_server
from stm32_hil.auth import AuthStore
from stm32_hil.pedagogy import Register
from stm32_hil.research_studies import StudyAccess
from stm32_hil.scientific_review import ScientificReview,CRITERIA
from test_scientific_review import grid_at

def test_portal_workflow(tmp_path):
    db=tmp_path/"research";adb=tmp_path/"accounts"
    reg=Register(adb);sid=reg.add_student("S01","Synthetic student","G1","2027")
    reg.add_session("Private student session","TP01","G1",15,2)
    reg.add_session("Other group session","TP02","G2",15,2)
    auth=AuthStore(adb);auth.bootstrap("prof","teacher-password");token=auth.login("prof","teacher-password")
    auth.provision_student(token,sid,"student","temporary-password")
    science=ScientificReview(db);coordinator=science.coordinator(auth,token)
    path=tmp_path/"sample";path.write_text("synthetic anonymous")
    studies=StudyAccess(db,auth,token);studies.register("STUDY-01","pedagogie",path);studies.record_authorization("STUDY-01",path)
    ids=[coordinator.create_reviewer(f"review{i}","temporary-password") for i in range(3)]
    for i in range(3):
        t=science.login(f"review{i}","temporary-password");science.change_password(t,"temporary-password","reviewer-password")
    case=coordinator.create_case("STUDY-01","ANON-01",path,ids)
    server=create_server(db,adb,0);port=server.server_port;origin=f"http://127.0.0.1:{port}"
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    def req(method="GET",url="/",fields=None,cookie=None,origin_value=origin,host=None):
        c=HTTPConnection("127.0.0.1",port,timeout=5);headers={}
        if cookie:headers["Cookie"]=cookie
        if host:headers["Host"]=host
        if method=="POST":
            headers["Content-Type"]="application/x-www-form-urlencoded"
            if origin_value is not None:headers["Origin"]=origin_value
        try:
            c.request(method,url,urlencode(fields) if fields is not None else None,headers)
            r=c.getresponse();return r.status,dict(r.getheaders()),r.read().decode()
        finally:c.close()
    def login(realm,name,pw):
        code,h,_=req("POST","/login",{"realm":realm,"login":name,"password":pw})
        assert code==303 and "HttpOnly" in h["Set-Cookie"] and "SameSite=Strict" in h["Set-Cookie"]
        return h["Set-Cookie"].split(";")[0]
    def csrf(cookie):
        status,_,body=req(cookie=cookie);assert status==200
        return re.search('name="csrf" value="([^"]+)"',body)[1],body
    try:
        status, headers, _ = req()
        assert status == 200 and headers["Referrer-Policy"] == "same-origin"
        assert req(host="evil.example")[0]==403
        for invalid_origin in ("null", None, "https://evil.example"):
            assert req("POST","/login",{"realm":"regular","login":"student","password":"student-password"},origin_value=invalid_origin)[0]==403
        assert req("POST","/login",{"realm":"reviewer","login":"review0","password":"reviewer-password"},origin_value="https://evil.example")[0]==403
        a=login("reviewer","review0","reviewer-password");b=login("reviewer","review1","reviewer-password")
        c=login("reviewer","review2","reviewer-password");teacher=login("regular","prof","teacher-password")
        temporary=login("regular","student","temporary-password")
        temp_cs,temp_body=csrf(temporary)
        assert "Changer le mot de passe temporaire" in temp_body and "Mes séances" not in temp_body
        valid_pw={"csrf":temp_cs,"old":"temporary-password","new":"student-password","confirm":"student-password"}
        for changes,message in [
            ({"new":"short","confirm":"short"},"12 à 256"),
            ({"confirm":"other-password"},"ne correspondent pas"),
            ({"new":"temporary-password","confirm":"temporary-password"},"différent"),
            ({"old":"wrong-password"},"Mot de passe actuel incorrect"),
        ]:
            status,_,body=req("POST","/password",{**valid_pw,**changes},temporary)
            assert status==400 and message in body and 'name="confirm"' in body
            assert 'value="temporary-password"' not in body and 'value="student-password"' not in body
        assert req("POST","/password",{**valid_pw,"csrf":"bad"},temporary)[0]==403
        assert req("POST","/password",valid_pw,temporary,origin_value="null")[0]==403
        assert req("POST","/password",valid_pw,temporary)[0]==303
        assert "Mes séances" not in req(cookie=temporary)[2]
        assert req("POST","/login",{"realm":"regular","login":"student","password":"temporary-password"})[0]==403
        student=login("regular","student","student-password")
        ac,body=csrf(a);bc,_=csrf(b)
        assert "ANON-01" in body and "STUDY-01" not in body and "Private student session" not in body
        assert "ANON-01" not in csrf(c)[1]
        student_cs,student_body=csrf(student)
        assert "Private student session" in student_body and "Other group session" not in student_body and "ANON-01" not in student_body
        assert "ANON-01" in csrf(teacher)[1]
        scores={"s"+k:v for k,v in grid_at(80).items()}
        fields={"csrf":ac,"case":case,**scores}
        assert req("POST","/score",{**fields,"csrf":"bad"},a)[0]==403
        assert req("POST","/score",{**fields,"csrf":student_cs},student)[0]==403
        assert req("POST","/score",fields,a)[0]==303
        assert req("POST","/score",fields,a)[0]==403
        assert "80/100" not in csrf(b)[1]
        assert req("POST","/score",{"csrf":bc,"case":case,**scores},b)[0]==303
        assert coordinator.cases()[0]["final"]==80
        assert "FINAL_MEAN" in csrf(teacher)[1]
        assert req("POST","/logout",{"csrf":ac},a)[0]==303
        assert "Mes dossiers" not in req(cookie=a)[2]
        coordinator.set_enabled(ids[1],False)
        assert "Mes dossiers" not in req(cookie=b)[2]
        assert req("POST","/hardware",{"csrf":student_cs},student)[0]==403
    finally:server.shutdown();server.server_close();thread.join(5)

def test_lan_requires_explicit_tls(tmp_path):
    for addr in ("0.0.0.0","192.168.1.2","8.8.8.8"):
        with pytest.raises(ValueError):create_server(tmp_path/"db",bind=addr)

def test_tls_loopback(tmp_path):
    import subprocess,shutil,ssl
    from http.client import HTTPSConnection
    if not shutil.which("openssl"):pytest.skip("openssl absent")
    cert=tmp_path/"cert.pem";key=tmp_path/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1","-keyout",str(key),"-out",str(cert)],check=True,capture_output=True)
    accounts=tmp_path/"auth";auth=AuthStore(accounts);auth.bootstrap("prof","teacher-password")
    server=create_server(tmp_path/"research",accounts,0,cert=str(cert),key=str(key));port=server.server_port
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        ctx=ssl.create_default_context(cafile=str(cert))
        conn=HTTPSConnection("127.0.0.1",port,context=ctx,timeout=10)
        conn.request("POST","/login",urlencode({"realm":"regular","login":"prof","password":"teacher-password"}),
                     {"Content-Type":"application/x-www-form-urlencoded","Origin":f"https://127.0.0.1:{port}"})
        r=conn.getresponse();assert r.status==303 and "Secure" in r.getheader("Set-Cookie");r.read();conn.close()
    finally:server.shutdown();server.server_close();thread.join(5)
