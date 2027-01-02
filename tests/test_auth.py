import sqlite3
from unittest.mock import patch
import pytest
from stm32_hil.auth import AuthStore
from stm32_hil.access import NotebookAccess,RegisterAccess
from stm32_hil.pedagogy import Register
from stm32_hil.notebook import FIELDS

TEACHER="prof-password-2027"
TEMP="temporary-password"
FINAL="permanent-password"

@pytest.fixture
def context(tmp_path):
    path=tmp_path/"registry.sqlite3"
    reg=Register(path)
    alice=reg.add_student("E001","Alice","G1","2027")
    bob=reg.add_student("E002","Bob","G2","2027")
    sa=reg.add_session("GPIO","TP01","G1")
    sb=reg.add_session("PWM","TP06","G2")
    auth=AuthStore(path);auth.bootstrap("prof",TEACHER);teacher=auth.login("PROF",TEACHER)
    auth.provision_student(teacher,alice,"alice",TEMP)
    auth.provision_student(teacher,bob,"bob",TEMP)
    return path,reg,auth,teacher,alice,bob,sa,sb

def student(auth,name):
    t=auth.login(name,TEMP)
    assert auth.identity(t,True)["must_change"]
    with pytest.raises(ValueError):auth.identity(t)
    auth.change_password(t,TEMP,FINAL)
    with pytest.raises(ValueError):auth.identity(t)
    return auth.login(name,FINAL)

def test_migration_credentials_and_lockout(context):
    path,reg,auth,teacher,*_=context
    assert [s["code"] for s in reg.students()]==["E001","E002"]
    assert not AuthStore(path).needs_setup()
    with pytest.raises(ValueError):auth.bootstrap("another",TEACHER)
    with reg.db() as db:
        rows=list(db.execute("SELECT salt,digest FROM accounts"))
        assert len({r["salt"] for r in rows})==3
        assert len({r["digest"] for r in rows})==3
        assert all(len(r["digest"])==32 for r in rows)
    assert TEMP.encode() not in path.read_bytes()
    with patch("stm32_hil.auth.time.time",return_value=100):
        for _ in range(5):
            with pytest.raises(ValueError):auth.login("prof","wrong")
        with pytest.raises(ValueError):AuthStore(path).login("prof",TEACHER)
    with patch("stm32_hil.auth.time.time",return_value=161):
        assert auth.identity(auth.login("prof",TEACHER))["role"]=="TEACHER"

def test_owner_and_teacher_authorization(context):
    path,reg,auth,teacher,a,b,sa,sb=context
    ta=student(auth,"alice");tb=student(auth,"bob")
    aa=NotebookAccess(path,auth,ta);bb=NotebookAccess(path,auth,tb);tt=NotebookAccess(path,auth,teacher)
    ra=aa.open(a,sa);rb=bb.open(b,sb)
    assert [r["id"] for r in aa.register.students()]==[a]
    assert [r["id"] for r in aa.register.sessions()]==[sa]
    assert [r["id"] for r in aa.list()]==[ra["id"]]
    for fn in (lambda:aa.open(b,sb),lambda:aa.open(a,sb),lambda:aa.get(rb["id"]),lambda:aa.evidence(rb["id"]),lambda:aa.history(rb["id"]),lambda:aa.list(student_id=b),lambda:aa.register.attempts(b),lambda:aa.register.add_student("X","X","G","2027"),lambda:aa.register.get_attempt(1),lambda:aa.register.review(1,"fake","note",20),lambda:aa.correct(ra["id"],0,"fake","note",20),lambda:tt.get(ra["id"]),lambda:tt.open(a,sa)):
        with pytest.raises(ValueError):fn()
    data={k:"Test" for k,_ in FIELDS}
    ra=aa.save(ra["id"],ra["revision"],data,True)
    with pytest.raises(ValueError):tt.save(ra["id"],ra["revision"],data)
    ra=tt.correct(ra["id"],ra["revision"],"fake","Retour",15)
    assert aa.get(ra["id"])["grade"]==15
    assert aa.get(ra["id"])["reviewer"]=="prof"
    assert bb.list()[0]["grade"] is None
    with pytest.raises(ValueError):aa.save(ra["id"],ra["revision"],data)
    auth.logout(ta)
    with pytest.raises(ValueError):aa.list()

def test_revocation_and_account_lifecycle(context):
    path,reg,auth,teacher,a,b,sa,sb=context
    ta=student(auth,"alice")
    with pytest.raises(ValueError):auth.provision_student(teacher,a,"other",TEMP)
    with pytest.raises(ValueError):reg.delete_student(a)
    auth.set_student_enabled(teacher,a,False)
    with pytest.raises(ValueError):auth.identity(ta)
    with pytest.raises(ValueError):auth.login("alice",FINAL)
    auth.set_student_enabled(teacher,a,True)
    ta=auth.login("alice",FINAL)
    auth.reset_student(teacher,a,TEMP)
    with pytest.raises(ValueError):auth.identity(ta)
    ta=student(auth,"alice")
    reg.set_student_active(a,False);reg.set_student_active(a,True)
    with pytest.raises(ValueError):auth.identity(ta)
    assert auth.identity(auth.login("alice",FINAL))["student_id"]==a
