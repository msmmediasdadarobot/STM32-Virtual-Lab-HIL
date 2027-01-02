"""Local, offline educational register; no hardware, network or automatic official grade."""
import csv
import hashlib
import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from . import (digital_assessment, pwm_assessment, analog_assessment,
               bus_assessment, advanced_assessment)

PROFILES=tuple(f"TP{i:02d}" for i in range(1,17))
MODULES=(digital_assessment,pwm_assessment,analog_assessment,bus_assessment,advanced_assessment)
FORMATS={m.FORMAT:m for m in MODULES}
PROFILE_FORMAT={p:m.FORMAT for m,ps in (
    (digital_assessment,digital_assessment.PROFILES),(pwm_assessment,pwm_assessment.RULES),
    (analog_assessment,analog_assessment.TARGETS),(bus_assessment,bus_assessment.PROFILES),
    (advanced_assessment,advanced_assessment.PROFILES)) for p in ps}
MAX_IMPORT=32_000_000
SOURCES=("SYNTHETIC","EXTERNAL_UNVERIFIED")
STATUSES=("PASS","FAIL","INCONCLUSIF")

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def clean(value,label,limit=200):
    if not isinstance(value,str) or not 1<=len(value.strip())<=limit or any(ord(c)<32 for c in value):
        raise ValueError(f"{label} invalide")
    return value.strip()

def number(value):
    return type(value) in (int,float) and math.isfinite(value) and 0<=value<=20

def read_import(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_IMPORT+1)
    return decode_import(raw)

def decode_import(raw):
    if len(raw)>MAX_IMPORT:raise ValueError("Fichier trop volumineux")
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:raise ValueError("Clé JSON dupliquée")
            obj[k]=v
        return obj
    def bad_constant(_):raise ValueError("Nombre JSON non fini")
    try:obj=json.loads(raw,object_pairs_hook=unique,parse_constant=bad_constant)
    except RecursionError as exc:raise ValueError("JSON trop imbriqué") from exc
    if not isinstance(obj,dict) or not isinstance(obj.get("format"),str):raise ValueError("Format inconnu")
    fmt=obj["format"]
    if fmt in FORMATS:
        result=FORMATS[fmt].assess_bytes(raw)
        origin="RECALCULATED"
    elif fmt.endswith("-result") and fmt[:-7] in FORMATS:
        result=obj;origin="IMPORTED_REPORT"
    else:raise ValueError("Capture ou rapport d'évaluation TP01–TP16 requis")
    profile=result.get("profile");source=result.get("source");status=result.get("status")
    if not isinstance(profile,str) or profile not in PROFILE_FORMAT or PROFILE_FORMAT[profile]+"-result"!=result.get("format"):
        raise ValueError("Profil ou format incompatible")
    if source not in SOURCES or status not in STATUSES or result.get("qualified") is not False or result.get("lab_outputs_enabled") is not False:
        raise ValueError("Métadonnées de verdict invalides")
    source_hash=result.get("source_sha256")
    if not isinstance(source_hash,str) or len(source_hash)!=64 or any(c not in "0123456789abcdef" for c in source_hash):
        raise ValueError("Empreinte de source manquante ou invalide")
    # A report is archived as declared, not silently treated as independently verified.
    try:encoded=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    except (ValueError,RecursionError) as exc:raise ValueError("Rapport JSON invalide") from exc
    return dict(profile=profile,source=source,status=status,origin=origin,
                source_sha256=source_hash,sha256=hashlib.sha256(raw).hexdigest(),raw=raw,result_json=encoded)

SCHEMA="""
CREATE TABLE IF NOT EXISTS students(
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 group_name TEXT NOT NULL, promotion TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS teaching_sessions(
 id INTEGER PRIMARY KEY, label TEXT NOT NULL, profile TEXT NOT NULL,
 group_name TEXT NOT NULL, pass_points REAL NOT NULL, fail_points REAL NOT NULL,
 created_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(
 id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id),
 session_id INTEGER NOT NULL REFERENCES teaching_sessions(id),
 imported_utc TEXT NOT NULL, filename TEXT NOT NULL, source TEXT NOT NULL,
 origin TEXT NOT NULL, status TEXT NOT NULL, sha256 TEXT NOT NULL,
 source_sha256 TEXT NOT NULL, raw BLOB NOT NULL, result_json TEXT NOT NULL,
 UNIQUE(student_id,session_id,source_sha256));
CREATE TABLE IF NOT EXISTS grade_reviews(
 id INTEGER PRIMARY KEY, attempt_id INTEGER NOT NULL REFERENCES attempts(id),
 reviewed_utc TEXT NOT NULL, grade REAL, reviewer TEXT NOT NULL, note TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notebooks(
 id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id),
 session_id INTEGER NOT NULL REFERENCES teaching_sessions(id),
 state TEXT NOT NULL CHECK(state IN ('DRAFT','SUBMITTED','REVIEWED')),
 content TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
 created_utc TEXT NOT NULL, updated_utc TEXT NOT NULL, submitted_utc TEXT,
 reviewer TEXT, feedback TEXT, reviewed_utc TEXT,
 UNIQUE(student_id,session_id));
CREATE TABLE IF NOT EXISTS notebook_corrections(
 id INTEGER PRIMARY KEY, notebook_id INTEGER NOT NULL REFERENCES notebooks(id),
 grade REAL NOT NULL CHECK(grade>=0 AND grade<=20),
 reviewer TEXT NOT NULL, feedback TEXT NOT NULL, reviewed_utc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS notebook_corrections_by_notebook ON notebook_corrections(notebook_id,id);
CREATE TABLE IF NOT EXISTS notebook_evidence(
 id INTEGER PRIMARY KEY, notebook_id INTEGER NOT NULL REFERENCES notebooks(id),
 kind TEXT NOT NULL CHECK(kind IN ('CAPTURE','IMAGE')),
 title TEXT NOT NULL, created_utc TEXT NOT NULL, sha256 TEXT NOT NULL, payload BLOB NOT NULL);
CREATE INDEX IF NOT EXISTS notebook_evidence_by_notebook ON notebook_evidence(notebook_id,id);
"""

class Register:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as db:db.executescript(SCHEMA)

    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:yield db
        finally:db.close()

    def students(self):
        with self.db() as db:return [dict(r) for r in db.execute("SELECT * FROM students ORDER BY group_name,name,code")]

    def sessions(self):
        with self.db() as db:return [dict(r) for r in db.execute("SELECT * FROM teaching_sessions ORDER BY id DESC")]

    def add_student(self,code,name,group,promotion):
        values=[clean(x,label) for x,label in zip((code,name,group,promotion),("Code","Nom","Groupe","Promotion"))]
        try:
            with self.db() as db:return db.execute("INSERT INTO students(code,name,group_name,promotion) VALUES(?,?,?,?)",values).lastrowid
        except sqlite3.IntegrityError as exc:raise ValueError("Code étudiant déjà utilisé") from exc

    def edit_student(self,student_id,name,group,promotion):
        values=[clean(x,label) for x,label in zip((name,group,promotion),("Nom","Groupe","Promotion"))]
        with self.db() as db:
            if not db.execute("UPDATE students SET name=?,group_name=?,promotion=? WHERE id=?",(*values,student_id)).rowcount:
                raise ValueError("Étudiant inconnu")

    def import_students(self,rows):
        """Atomic insertion; no overwrite, including archived codes."""
        if not rows:raise ValueError("Aucun étudiant à importer")
        codes=set();values=[]
        for index,row in enumerate(rows,2):
            try:
                if len(row)!=4:raise ValueError("Quatre champs requis")
                entry=tuple(clean(x,label) for x,label in zip(row,("Code","Nom","Groupe","Promotion")))
                if entry[0] in codes:raise ValueError("Code dupliqué dans le fichier")
                codes.add(entry[0]);values.append(entry)
            except ValueError as exc:raise ValueError(f"Ligne {index} : {exc}") from exc
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            existing={r[0] for r in db.execute("SELECT code FROM students")}
            conflicts=sorted(codes & existing)
            if conflicts:raise ValueError("Codes déjà présents (actifs ou archivés) : "+", ".join(conflicts[:10]))
            db.executemany("INSERT INTO students(code,name,group_name,promotion) VALUES(?,?,?,?)",values)
        return len(values)

    def set_student_active(self,student_id,active):
        if type(active) is not bool:raise ValueError("État invalide")
        with self.db() as db:
            if not db.execute("UPDATE students SET active=? WHERE id=?",(int(active),student_id)).rowcount:
                raise ValueError("Étudiant inconnu")

    def delete_student(self,student_id):
        """Only unused records may be deleted; history is never cascaded."""
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if (db.execute("SELECT 1 FROM attempts WHERE student_id=? LIMIT 1",(student_id,)).fetchone() or
                db.execute("SELECT 1 FROM notebooks WHERE student_id=? LIMIT 1",(student_id,)).fetchone()):
                raise ValueError("Historique existant : archiver cet étudiant au lieu de le supprimer")
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='accounts'").fetchone() and db.execute("SELECT 1 FROM accounts WHERE student_id=?",(student_id,)).fetchone():
                raise ValueError("Compte existant : archiver cet étudiant au lieu de le supprimer")
            if not db.execute("DELETE FROM students WHERE id=?",(student_id,)).rowcount:
                raise ValueError("Étudiant inconnu")

    def progress(self,students=None):
        """Latest external observation per student/TP, independent of demo results."""
        students=self.students() if students is None else students
        latest={}
        for r in self.attempts():
            if r["source"]=="EXTERNAL_UNVERIFIED":
                latest.setdefault((r["student_id"],r["profile"]),r)
        result=[]
        for student in students:
            cells={}
            for tp in PROFILES:
                row=latest.get((student["id"],tp))
                cells[tp]=None if row is None else dict(status=row["status"],grade=row["grade"],
                    session=row["label"],attempt_id=row["id"])
            grades=[r["grade"] for r in cells.values() if r is not None and r["grade"] is not None]
            result.append(dict(student=student,cells=cells,observed=sum(r is not None for r in cells.values()),
                reviewed=len(grades),average=sum(grades)/len(grades) if grades else None))
        return result

    def add_session(self,label,profile,group,pass_points=20,fail_points=0):
        label=clean(label,"Intitulé");group=clean(group,"Groupe")
        if profile not in PROFILES or not number(pass_points) or not number(fail_points) or fail_points>pass_points:
            raise ValueError("TP ou barème invalide : 0 ≤ FAIL ≤ PASS ≤ 20")
        with self.db() as db:
            return db.execute("INSERT INTO teaching_sessions(label,profile,group_name,pass_points,fail_points,created_utc) VALUES(?,?,?,?,?,?)",
                              (label,profile,group,pass_points,fail_points,now())).lastrowid

    def archive(self,student_id,session_id,path):
        item=read_import(path);filename=clean(Path(path).name,"Nom de fichier",255)
        with self.db() as db:
            student=db.execute("SELECT * FROM students WHERE id=? AND active=1",(student_id,)).fetchone()
            session=db.execute("SELECT * FROM teaching_sessions WHERE id=?",(session_id,)).fetchone()
            if not student or not session:raise ValueError("Sélectionner un étudiant et une session")
            if student["group_name"]!=session["group_name"]:raise ValueError("Groupe étudiant différent du groupe de session")
            if item["profile"]!=session["profile"]:raise ValueError("TP du fichier différent du TP de la session")
            try:
                return db.execute("""INSERT INTO attempts(student_id,session_id,imported_utc,filename,source,origin,status,sha256,source_sha256,raw,result_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(student_id,session_id,now(),filename,item["source"],item["origin"],item["status"],
                    item["sha256"],item["source_sha256"],item["raw"],item["result_json"])).lastrowid
            except sqlite3.IntegrityError as exc:raise ValueError("Cette source est déjà archivée pour cet étudiant et cette session") from exc

    def attempts(self,student_id=None,session_id=None):
        sql="""SELECT a.id,a.student_id,a.session_id,a.imported_utc,a.filename,a.source,a.origin,a.status,a.sha256,a.source_sha256,
           s.code,s.name,t.group_name,s.promotion,t.label,t.profile,t.pass_points,t.fail_points,
           g.grade,g.reviewer,g.note,g.reviewed_utc
           FROM attempts a JOIN students s ON s.id=a.student_id JOIN teaching_sessions t ON t.id=a.session_id
           LEFT JOIN grade_reviews g ON g.id=(SELECT max(id) FROM grade_reviews WHERE attempt_id=a.id)
           WHERE 1=1"""
        params=[]
        if student_id is not None:sql+=" AND a.student_id=?";params.append(student_id)
        if session_id is not None:sql+=" AND a.session_id=?";params.append(session_id)
        with self.db() as db:return [dict(r) for r in db.execute(sql+" ORDER BY a.id DESC",params)]

    def get_attempt(self,attempt_id):
        with self.db() as db:
            r=db.execute("SELECT raw,result_json FROM attempts WHERE id=?",(attempt_id,)).fetchone()
        if r is None:raise ValueError("Tentative inconnue")
        return dict(raw=r["raw"],result=json.loads(r["result_json"]))

    def review_history(self,attempt_id):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM grade_reviews WHERE attempt_id=? ORDER BY id DESC",(attempt_id,))]

    @staticmethod
    def suggested(row):
        if row["source"]!="EXTERNAL_UNVERIFIED" or row["status"]=="INCONCLUSIF":return None
        return row["pass_points"] if row["status"]=="PASS" else row["fail_points"]

    def review(self,attempt_id,reviewer,note,grade):
        reviewer=clean(reviewer,"Enseignant");note=clean(note,"Justification",1000)
        with self.db() as db:
            r=db.execute("SELECT a.source,a.status,t.pass_points,t.fail_points FROM attempts a JOIN teaching_sessions t ON t.id=a.session_id WHERE a.id=?",(attempt_id,)).fetchone()
            if not r:raise ValueError("Tentative inconnue")
            if grade is not None and (self.suggested(r) is None or not number(grade)):
                raise ValueError("Notation interdite pour une démonstration ou un verdict inconclusif")
            db.execute("INSERT INTO grade_reviews(attempt_id,reviewed_utc,grade,reviewer,note) VALUES(?,?,?,?,?)",
                       (attempt_id,now(),grade,reviewer,note))

    def dashboard(self,student_id=None,session_id=None):
        rows=self.attempts(student_id,session_id)
        # Latest EXTERNAL attempt per student/session, never count synthetic demonstrations.
        # Newer unreviewed external work supersedes older work for this descriptive average.
        latest={}
        for r in rows:
            if r["source"]=="EXTERNAL_UNVERIFIED":latest.setdefault((r["student_id"],r["session_id"]),r)
        counts={s:sum(r["status"]==s for r in rows) for s in STATUSES}
        grades=[r["grade"] for r in latest.values() if r["grade"] is not None]
        return dict(attempts=len(rows),synthetic=sum(r["source"]=="SYNTHETIC" for r in rows),
                    external=sum(r["source"]=="EXTERNAL_UNVERIFIED" for r in rows),counts=counts,
                    graded_latest=len(grades),average=sum(grades)/len(grades) if grades else None)

def csv_safe(x):
    if x is None:return ""
    if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@")):return "'"+x
    return x

EXPORT_FIELDS=("id","code","name","group_name","promotion","label","profile","imported_utc","source","origin","status","grade","reviewer","note","reviewed_utc","sha256","source_sha256")

def export_csv(path,rows):
    with Path(path).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";");w.writerow(EXPORT_FIELDS)
        w.writerows([csv_safe(r.get(key)) for key in EXPORT_FIELDS] for r in rows)
