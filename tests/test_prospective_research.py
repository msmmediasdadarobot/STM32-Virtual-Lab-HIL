"""Synthetic fixtures only; no individual records from the source study."""
from hashlib import sha256
from io import BytesIO
import pytest
from docx import Document
from stm32_hil.research import _tables, ANNEX_HEADER, DOUBLE_HEADER, EXPERT_HEADER, PILOT_HEADER
from stm32_hil.research_studies import StudyAccess
from stm32_hil.auth import AuthStore
from stm32_hil.pedagogy import Register

def fixture(marked,*,change=False,blank=False):
    d=Document()
    d.add_paragraph("Données fictives" if marked else "Étude")
    for header,count in [(ANNEX_HEADER,2),(DOUBLE_HEADER,1),(EXPERT_HEADER,1),(PILOT_HEADER,1)]:
        for i in range(count):
            t=d.add_table(rows=0,cols=len(header))
            values=["fixture"]*len(header)
            if header==ANNEX_HEADER and change:values[2]="changed"
            if header==PILOT_HEADER:values=["fixture","60","40","" if blank else "Oui","" if blank else "Non"]
            for row in (header,values):
                for c,v in zip(t.add_row().cells,row):c.text=v
    b=BytesIO();d.save(b);return b.getvalue()

def test_reference_provenance_and_missing_pilot():
    old=fixture(True)
    current=fixture(False,blank=True)
    tables,proof=_tables(current,old)
    assert proof==sha256(old).hexdigest()
    assert tables[-1][1][-2:]==["Oui","Non"]
    with pytest.raises(ValueError):_tables(current)
    with pytest.raises(ValueError):_tables(fixture(False,change=True),old)
    with pytest.raises(ValueError):_tables(current,fixture(False))
    assert _tables(old)[1] is None

def test_preregister_immutable_restricted_and_persistent(tmp_path):
    path=tmp_path/"accounts"
    reg=Register(path);sid=reg.add_student("X01","Fictif","G","2027")
    auth=AuthStore(path);auth.bootstrap("prof","teacher-password");teacher=auth.login("prof","teacher-password")
    auth.provision_student(teacher,sid,"student","temporary-password")
    student=auth.login("student","temporary-password");auth.change_password(student,"temporary-password","student-password")
    student=auth.login("student","student-password")
    db=tmp_path/"research";protocol=tmp_path/"protocol";permit=tmp_path/"permit"
    protocol.write_text("fictional protocol");permit.write_text("fictional permission")
    with pytest.raises(ValueError):StudyAccess(db,auth,student)
    a=StudyAccess(db,auth,teacher)
    assert a.list()==[]
    assert a.register("PED-2027-01","pedagogie",protocol)=="PED-2027-01"
    row=a.list()[0]
    assert row["authorization_sha256"] is None and row["protocol_sha256"]==sha256(protocol.read_bytes()).hexdigest()
    with pytest.raises(ValueError):a.register("PED-2027-01","pedagogie",permit)
    with pytest.raises(ValueError):a.register("bad code","pedagogie",protocol)
    a.record_authorization("PED-2027-01",permit)
    with pytest.raises(ValueError):a.record_authorization("PED-2027-01",protocol)
    b=StudyAccess(db,auth,teacher)
    assert b.list()[0]["authorization_sha256"]==sha256(permit.read_bytes()).hexdigest()
    assert b"fictional" not in db.read_bytes()
    auth.logout(teacher)
    with pytest.raises(ValueError):b.list()

def test_qt_prospective_registry(tmp_path):
    from PySide6.QtWidgets import QApplication
    from stm32_hil.research_studies_ui import StudiesDialog
    app=QApplication.instance() or QApplication([])
    auth=AuthStore(tmp_path/"auth");auth.bootstrap("prof","teacher-password")
    token=auth.login("prof","teacher-password")
    d=StudiesDialog(auth,token,tmp_path/"research")
    p=tmp_path/"protocol";p.write_text("test")
    d.access.register("TEST-01","metrologie",p)
    d.refresh();assert d.table.rowCount()==1
    assert d.table.item(0,3).text()=="Non documentée"
    auth.logout(token);assert not d.check()
    d.deleteLater();app.processEvents()

def test_vector_export_from_aggregate(tmp_path):
    from xml.etree import ElementTree
    from test_research_qualification import workbook
    from stm32_hil.research import metrology
    from stm32_hil.research_report import export_pack
    r=metrology(workbook(tmp_path/"fixture.xlsx"),source_kind="synthetic_test")
    p=export_pack(r,tmp_path/"pack")/"figure.svg"
    svg=ElementTree.parse(p).getroot()
    assert svg.tag.endswith("svg")
    assert "INDETERMINATE" in p.read_text()
    assert "fixture instrument" not in p.read_text()
