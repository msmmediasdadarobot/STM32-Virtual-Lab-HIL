"""Synthetic prospective workflow fixtures and independent sessions."""
from copy import deepcopy
import pytest
from stm32_hil.auth import AuthStore
from stm32_hil.research_studies import StudyAccess
from stm32_hil.scientific_review import ScientificReview,CRITERIA,score_grid

@pytest.fixture
def setup(tmp_path):
    p=tmp_path/"auth.sqlite3";auth=AuthStore(p);auth.bootstrap("prof","teacher-password")
    t=auth.login("prof","teacher-password");db=tmp_path/"research.sqlite3"
    evidence=tmp_path/"evidence";evidence.write_text("anonymous synthetic production")
    study=StudyAccess(db,auth,t);study.register("PED-TEST","pedagogie",evidence)
    store=ScientificReview(db);c=store.coordinator(auth,t)
    ids=[c.create_reviewer(f"review{i}","temporary-password") for i in range(4)]
    with pytest.raises(ValueError):c.create_case("PED-TEST","CASE-01",evidence,ids[:3])
    study.record_authorization("PED-TEST",evidence)
    tokens=[]
    for i in range(4):
        tok=store.login(f"review{i}","temporary-password")
        with pytest.raises(ValueError):store.assignments(tok)
        store.change_password(tok,"temporary-password",f"permanent-password-{i}")
        tokens.append(store.login(f"review{i}",f"permanent-password-{i}"))
    return auth,t,store,c,ids,tokens,evidence

def grid_at(total):
    result={k:0 for k,*_ in CRITERIA}
    for k,d,l,n in CRITERIA:
        result[k]=min(total,n);total-=result[k]
    return result

def test_blind_mean_and_audit(setup):
    auth,t,s,c,ids,toks,e=setup
    case=c.create_case("PED-TEST","CASE-01",e,ids[:3])
    a,b,third,other=toks
    assert s.assignments(third)==[] and s.assignments(other)==[]
    assert s.submit(a,case,grid_at(80))==80
    assert s.assignments(b)[0]["own_score"] is None
    assert set(s.assignments(b)[0])=={"id","code","evidence_sha256","action","own_score"}
    with pytest.raises(ValueError):c.audit_case(case)
    with pytest.raises(ValueError):s.submit(a,case,grid_at(81))
    with pytest.raises(ValueError):s.submit(other,case,grid_at(80))
    with pytest.raises(ValueError):s.submit(third,case,grid_at(80))
    s.submit(b,case,grid_at(83))
    assert c.cases()[0]["final"]==81.5 and c.cases()[0]["state"]=="FINAL_MEAN"
    assert len(c.audit_case(case)["scores"])==2
    assert c.aggregate("PED-TEST")["n_pairs"]==1
    c.set_enabled(ids[0],False)
    with pytest.raises(ValueError):s.assignments(a)
    auth.logout(t)
    with pytest.raises(ValueError):c.cases()

def test_consensus_and_third(setup):
    _,_,s,c,ids,toks,e=setup;a,b,third,_=toks
    case=c.create_case("PED-TEST","CASE-02",e,ids[:3])
    s.submit(a,case,grid_at(90));s.submit(b,case,grid_at(83))
    assert c.cases()[0]["state"]=="CONSENSUS_REQUIRED"
    s.consensus(a,case,86)
    with pytest.raises(ValueError):s.consensus(a,case,85)
    assert s.assignments(b)[0]["action"]=="consensus"
    s.consensus(b,case,86)
    assert c.cases()[0]["final"]==86
    case=c.create_case("PED-TEST","CASE-03",e,ids[:3])
    s.submit(a,case,grid_at(90));s.submit(b,case,grid_at(48))
    assert c.cases()[0]["state"]=="THIRD_REQUIRED"
    s.submit(third,case,grid_at(75))
    assert c.cases()[0]["state"]=="FINAL_MEDIAN" and c.cases()[0]["final"]==75
    case=c.create_case("PED-TEST","CASE-04",e,ids[:3])
    s.submit(a,case,grid_at(90));s.submit(b,case,grid_at(83))
    s.consensus(a,case,87);s.consensus(b,case,84)
    assert c.cases()[0]["state"]=="THIRD_AFTER_DISAGREEMENT"
    s.submit(third,case,grid_at(85))
    assert c.cases()[0]["state"]=="FINAL_MEDIAN_AFTER_DISAGREEMENT" and c.cases()[0]["final"]==85
    assert c.aggregate("PED-TEST")["n_pairs"]==3

def test_invalid_criteria_and_assignment(setup):
    _,_,s,c,ids,toks,e=setup
    with pytest.raises(ValueError):c.create_case("PED-TEST","CASE-01",e,[ids[0]]*3)
    case=c.create_case("PED-TEST","CASE-01",e,ids[:3])
    bad=grid_at(50);bad["1.1"]=True
    with pytest.raises(ValueError):s.submit(toks[0],case,bad)
    with pytest.raises(ValueError):score_grid({})
    with pytest.raises(ValueError):c.create_case("PED-TEST","CASE-01",e,ids[:3])
    assert not c.cases()[0]["submitted"]

def test_qt_dialog(setup,qapp=None):
    from PySide6.QtWidgets import QApplication
    from stm32_hil.scientific_review_ui import ScientificReviewDialog
    auth,t,s,c,ids,toks,e=setup
    app=QApplication.instance() or QApplication([])
    d=ScientificReviewDialog(auth,t,s.path)
    assert d.reviewers.rowCount()==4
    d.close();d.deleteLater();app.processEvents()

def test_account_reset_revokes_existing_session(setup):
    _,_,s,c,ids,toks,_=setup
    c.reset_reviewer(ids[0],"new-temporary-password")
    with pytest.raises(ValueError):s.identity(toks[0])
    with pytest.raises(ValueError):s.login("review0","permanent-password-0")
    token=s.login("review0","new-temporary-password")
    assert s.identity(token,allow_change=True)["must_change"]==1
    with pytest.raises(ValueError):s.assignments(token)

def test_diagnostic_disparity_and_concurrent_lock(setup):
    import sqlite3
    from concurrent.futures import ThreadPoolExecutor
    _,_,s,c,ids,toks,e=setup
    case=c.create_case("PED-TEST","CASE-08",e,ids[:3])
    a={k:(m if dim=="Diagnostic" else 0) for k,dim,_,m in CRITERIA}
    b=grid_at(25)
    assert score_grid(a)==(25,3) and score_grid(b)==(25,0)
    def submit():
        try:s.submit(toks[0],case,a);return True
        except ValueError:return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _:submit(),range(2)))==[False,True]
    s.submit(toks[1],case,b)
    assert c.cases()[0]["state"]=="THIRD_REQUIRED"
    with pytest.raises(sqlite3.IntegrityError):
        with s.db() as sql:sql.execute("UPDATE scientific_scores_v1 SET total=0 WHERE case_id=?",(case,))
    s.submit(toks[2],case,grid_at(30))
    assert c.cases()[0]["final"]==25
