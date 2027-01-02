"""v0.44 qualification; all fixtures synthetic, source documents external."""
import json,sqlite3,threading
from copy import deepcopy
from pathlib import Path
from http.client import HTTPConnection
import pytest
from openpyxl import Workbook
from stm32_hil.research import metrology,pedagogy,register,list_runs,list_entries,ResearchAccess,METRO_SHEETS
from stm32_hil.research_report import export_pack,html_report
from stm32_hil.research_web import create_server
from stm32_hil.auth import AuthStore
from stm32_hil.pedagogy import Register

def workbook(path,*,threshold=.005,negative_uncertainty=False,empty=False):
    w=Workbook();s=w.active;s.title="Campagne";s.append(["Seuil indicatif",threshold])
    for name in METRO_SHEETS:
        s=w.create_sheet(name)
        for _ in range(4):s.append(["Entête"])
        if not empty:
            s.append(["synthetic",1,100,100.4,None,None,None,-1 if negative_uncertainty else .1,"fixture instrument",None])
            s.append(["synthetic",2,0,.2,None,None,None,.1,"fixture instrument",None])
            s.append(["synthetic",3,10,None])
    w.save(path)
    return path

@pytest.fixture
def result(tmp_path):
    return metrology(workbook(tmp_path/"fixture.xlsx"),source_kind="synthetic_test")

def test_reference_zero_missing_and_threshold(result):
    assert result["source_kind"]=="synthetic_test"
    for m in result["metrics"].values():
        assert m["n"]==2 and m["relative_n"]==1 and m["incomplete"]==1
        assert m["n_above_threshold"]==0 and m["max_relative_percent"]==pytest.approx(.4)
        assert m["missing_proof"]==2
    assert result["conformity"]=="INDETERMINATE"

@pytest.mark.parametrize("kwargs",[{"threshold":0},{"threshold":-1},{"negative_uncertainty":True},{"empty":True}])
def test_invalid_meter_rejected(tmp_path,kwargs):
    with pytest.raises(ValueError):metrology(workbook(tmp_path/"bad.xlsx",**kwargs),source_kind="synthetic_test")

@pytest.mark.parametrize("inject",["individuals","nested","note","nan","unknown_label","wrong_class"])
def test_no_unapproved_fields_or_nonfinite(result,tmp_path,inject):
    bad=deepcopy(result)
    if inject=="individuals":bad["individuals"]=[{"student":"PRIVATE"}]
    elif inject=="nested":bad["metrics"]["Frequence"]["student_id"]="PRIVATE"
    elif inject=="note":bad["note"]="PRIVATE"
    elif inject=="nan":bad["metrics"]["Frequence"]["bias"]=float("nan")
    elif inject=="unknown_label":bad["metrics"]["PRIVATE"]=bad["metrics"].pop("Frequence")
    else:bad["source_kind"]="new_measurement"
    for fn in (lambda:register(tmp_path/"db",bad),lambda:export_pack(bad,tmp_path/"out"),lambda:html_report(bad)):
        with pytest.raises(ValueError):fn()
    assert not (tmp_path/"out").exists() and not (tmp_path/"db").exists()

def test_aggregate_roundtrip_idempotency_and_safe_export(result,tmp_path):
    db=tmp_path/"db";out=tmp_path/"out"
    assert list_runs(db)==[] and not db.exists()
    first=register(db,result)
    changed={**result,"analysis_utc":"2027-01-03T12:00:00+00:00"}
    assert register(db,changed)==first
    assert list_entries(db)==[(first,result)]
    export_pack(result,out)
    assert json.loads((out/"resultats_agreges.json").read_text())==result
    assert all("fixture instrument" not in p.read_text() for p in out.iterdir())
    original=(out/"tableau.csv").read_bytes()
    with pytest.raises(FileExistsError):export_pack(result,out)
    assert (out/"tableau.csv").read_bytes()==original

def test_legacy_corrupt_aggregate_rejected(result,tmp_path):
    db=tmp_path/"db";id_=register(db,result)
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE research_runs SET result=? WHERE id=?",(json.dumps({**result,"patient":"PRIVATE"}),id_))
    with pytest.raises(ValueError):list_runs(db)

def test_desktop_role_revalidation(result,tmp_path):
    authdb=tmp_path/"auth.sqlite3";reg=Register(authdb);sid=reg.add_student("S01","Fictif","G1","2027")
    auth=AuthStore(authdb);auth.bootstrap("prof","teacher-password");teacher=auth.login("prof","teacher-password")
    auth.provision_student(teacher,sid,"student","temporary-password")
    student=auth.login("student","temporary-password");auth.change_password(student,"temporary-password","student-password")
    student=auth.login("student","student-password")
    with pytest.raises(ValueError):ResearchAccess(tmp_path/"research",auth,student)
    a=ResearchAccess(tmp_path/"research",auth,teacher)
    assert a.runs()==[]
    a.import_source(metrology,workbook(tmp_path/"source.xlsx"),source_kind="synthetic_test")
    assert len(a.runs())==1
    auth.logout(teacher)
    for fn in (a.runs,lambda:a.export(result,tmp_path/"out"),lambda:a.import_source(metrology,tmp_path/"source.xlsx")):
        with pytest.raises(ValueError):fn()
    assert not (tmp_path/"out").exists()

def test_web_cookie_stable_id_read_only_and_privacy(result,tmp_path):
    db=tmp_path/"research";first=register(db,result)
    server,key=create_server(db,0);port=server.server_port
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    def get(path,headers=None,method="GET"):
        c=HTTPConnection("127.0.0.1",port,timeout=5)
        try:
            c.request(method,path,headers=headers or {});r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read().decode()
        finally:c.close()
    try:
        assert server.server_address[0]=="127.0.0.1"
        assert get("/")[0]==403
        assert get("/?key=%C3%A9")[0]==403
        assert get("/?key="+key,{"Host":"attacker.invalid"})[0]==403
        status,headers,_=get("/?key="+key)
        assert status==303 and headers["Location"]=="/" and "HttpOnly" in headers["Set-Cookie"] and "SameSite=Strict" in headers["Set-Cookie"]
        cookie={"Cookie":headers["Set-Cookie"].split(";")[0]}
        status,headers,body=get("/",cookie)
        assert status==200 and key not in body and f"/report?id={first}" in body
        assert headers["Cache-Control"]=="no-store" and headers["Referrer-Policy"]=="no-referrer"
        second=register(db,{**result,"sha256":"a"*64})
        assert second!=first
        status,_,body=get(f"/report?id={first}",cookie)
        assert status==200 and result["sha256"] in body and "fixture instrument" not in body
        assert get("/report?id=-1",cookie)[0]==404
        assert get("/report?id=999",cookie)[0]==404
        assert get("/report?id=abc",cookie)[0]==404
        assert get("/",cookie,method="POST")[0]==405
        with sqlite3.connect(db) as c:c.execute("UPDATE research_runs SET result='{}' WHERE id=?",(first,))
        assert get("/",cookie)[0]==503
    finally:server.shutdown();server.server_close();thread.join(timeout=5)

def test_qt_research_real_dialog(tmp_path,result,monkeypatch):
    from PySide6 import QtWidgets
    from stm32_hil.research_ui import ResearchDialog
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    auth=AuthStore(tmp_path/"auth");auth.bootstrap("prof","teacher-password");token=auth.login("prof","teacher-password")
    db=tmp_path/"db";dlg=ResearchDialog(auth,token,db)
    dlg.show();app.processEvents()
    assert not dlg.export_button.isEnabled()
    source=workbook(tmp_path/"input.xlsx")
    monkeypatch.setattr(QtWidgets.QFileDialog,"getOpenFileName",lambda *a:(str(source),""))
    monkeypatch.setattr(QtWidgets.QInputDialog,"getItem",lambda *a:("Données synthétiques de test",True))
    dlg.metro_button.click();app.processEvents()
    assert dlg.list.count()==1 and dlg.export_button.isEnabled()
    assert "synthetic_test" in dlg.details.toPlainText()
    dlg.rubric_button.click();assert "Câblage et sécurité" in dlg.details.toPlainText()
    out=tmp_path/"pack";out.mkdir()
    monkeypatch.setattr(QtWidgets.QFileDialog,"getExistingDirectory",lambda *a:str(out))
    dlg.export_button.click();assert (out/"rapport.html").exists()
    auth.logout(token);assert not dlg.authorized();assert not dlg.isVisible() and not dlg.details.toPlainText()
    dlg.deleteLater();app.processEvents()

def test_research_button_teacher_only(tmp_path):
    from PySide6 import QtWidgets
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    db=tmp_path/"registry";reg=Register(db);sid=reg.add_student("S01","Fictif","G1","2027")
    auth=AuthStore(db);auth.bootstrap("prof","teacher-password");teacher=auth.login("prof","teacher-password")
    auth.provision_student(teacher,sid,"student","temporary-password")
    student=auth.login("student","temporary-password");auth.change_password(student,"temporary-password","student-password")
    student=auth.login("student","student-password")
    for token,expected in [(teacher,True),(student,False)]:
        win=LabWindow(tmp_path/"sessions.sqlite3",auth,token);win.show();app.processEvents()
        assert any(b.text()=="Recherche scientifique" for b in win.findChildren(QtWidgets.QPushButton))==expected
        assert len(win.catalog)>=16
        win.close();win.deleteLater();app.processEvents()

def test_pedagogical_source_without_provenance_rejected(tmp_path):
    from docx import Document
    d=Document();d.add_paragraph("Étude non qualifiée")
    p=tmp_path/"unknown.docx";d.save(p)
    with pytest.raises(ValueError,match="Provenance synthétique"):pedagogy(p)
