"""Carnet étudiant local et déclaratif, distinct des évaluations de captures."""
import html
import json
import hashlib
from .pedagogy import Register, clean, now, number, PROFILES, csv_safe
import csv
from pathlib import Path
from .lab_sheets import sheet

FIELDS=(("prep","Préparation"),("measurements","Mesures / observations"),
        ("analysis","Analyse"),("conclusion","Conclusion / travail remis"))
LIMIT=20000
STATE_LABELS={"DRAFT":"Brouillon","SUBMITTED":"Remis","REVIEWED":"Consulté / retour"}

def validated(content,complete=False):
    if not isinstance(content,dict) or set(content)!=set(k for k,_ in FIELDS):
        raise ValueError("Contenu du carnet invalide")
    result={}
    for key,label in FIELDS:
        value=content[key]
        if not isinstance(value,str) or len(value)>LIMIT or any(ord(c)<32 and c not in "\n\r\t" for c in value):
            raise ValueError(f"{label} : texte invalide ou supérieur à {LIMIT} caractères")
        if complete and not value.strip():raise ValueError(f"{label} à renseigner")
        result[key]=value.strip()
    return result

class NotebookStore:
    def __init__(self,path):
        self.register=Register(path)

    @staticmethod
    def check_pair(db,student_id,session_id):
        s=db.execute("SELECT active,group_name FROM students WHERE id=?",(student_id,)).fetchone()
        t=db.execute("SELECT group_name FROM teaching_sessions WHERE id=?",(session_id,)).fetchone()
        if not s or not t or not s["active"] or s["group_name"]!=t["group_name"]:
            raise ValueError("Étudiant actif et session de son groupe requis")

    def open(self,student_id,session_id):
        with self.register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            self.check_pair(db,student_id,session_id)
            row=db.execute("SELECT id FROM notebooks WHERE student_id=? AND session_id=?",(student_id,session_id)).fetchone()
            if row:id_=row["id"]
            else:
                stamp=now()
                id_=db.execute("INSERT INTO notebooks(student_id,session_id,state,content,created_utc,updated_utc) VALUES(?,?,'DRAFT',?,?,?)",
                    (student_id,session_id,json.dumps(dict.fromkeys((k for k,_ in FIELDS),"")),stamp,stamp)).lastrowid
        return self.get(id_)

    def list(self,submitted_only=False,student_id=None,session_id=None):
        sql="""SELECT n.id,n.student_id,n.session_id,n.state,n.revision,n.created_utc,n.updated_utc,n.submitted_utc,
           COALESCE(c.reviewer,n.reviewer) AS reviewer,COALESCE(c.reviewed_utc,n.reviewed_utc) AS reviewed_utc,
           c.grade,s.code,s.name,s.promotion,t.group_name,t.profile,t.label
           FROM notebooks n JOIN students s ON s.id=n.student_id JOIN teaching_sessions t ON t.id=n.session_id
           LEFT JOIN notebook_corrections c ON c.id=(SELECT max(id) FROM notebook_corrections WHERE notebook_id=n.id)
           WHERE 1=1"""
        params=[]
        if submitted_only:sql+=" AND n.state IN ('SUBMITTED','REVIEWED')"
        if student_id is not None:sql+=" AND n.student_id=?";params.append(student_id)
        if session_id is not None:sql+=" AND n.session_id=?";params.append(session_id)
        with self.register.db() as db:return [dict(r) for r in db.execute(sql+" ORDER BY n.id DESC",params)]

    def get(self,id_):
        with self.register.db() as db:
            row=db.execute("""SELECT n.*,s.code,s.name,s.promotion,t.group_name,t.profile,t.label,
                c.grade,c.reviewer AS correction_reviewer,c.feedback AS correction_feedback,c.reviewed_utc AS correction_utc
                FROM notebooks n JOIN students s ON s.id=n.student_id JOIN teaching_sessions t ON t.id=n.session_id
                LEFT JOIN notebook_corrections c ON c.id=(SELECT max(id) FROM notebook_corrections WHERE notebook_id=n.id)
                WHERE n.id=?""",(id_,)).fetchone()
        if row is None:raise ValueError("Carnet inconnu")
        r=dict(row);r["content"]=json.loads(r["content"])
        if r["grade"] is not None:
            r.update(reviewer=r["correction_reviewer"],feedback=r["correction_feedback"],reviewed_utc=r["correction_utc"])
        return r

    def save(self,id_,revision,content,submit=False):
        validated_content=validated(content,submit)
        with self.register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT student_id,session_id,state,revision FROM notebooks WHERE id=?",(id_,)).fetchone()
            if not r or r["state"]!="DRAFT" or r["revision"]!=revision:
                raise ValueError("Carnet verrouillé ou modifié : rouvrir le carnet")
            self.check_pair(db,r["student_id"],r["session_id"])
            stamp=now()
            db.execute("UPDATE notebooks SET content=?,state=?,revision=revision+1,updated_utc=?,submitted_utc=? WHERE id=?",
                (json.dumps(validated_content,ensure_ascii=False),"SUBMITTED" if submit else "DRAFT",stamp,stamp if submit else None,id_))
        return self.get(id_)

    def review(self,id_,reviewer,feedback):
        reviewer=clean(reviewer,"Enseignant")
        if not isinstance(feedback,str) or not feedback.strip() or len(feedback)>LIMIT or any(ord(c)<32 and c not in "\n\r\t" for c in feedback):
            raise ValueError("Retour pédagogique requis (20 000 caractères maximum)")
        with self.register.db() as db:
            if not db.execute("UPDATE notebooks SET state='REVIEWED',reviewer=?,feedback=?,reviewed_utc=?,revision=revision+1 WHERE id=? AND state='SUBMITTED'",
                              (reviewer,feedback.strip(),now(),id_)).rowcount:
                raise ValueError("Seul un carnet remis et non encore consulté peut recevoir un retour")
        return self.get(id_)

    def correct(self,id_,revision,reviewer,feedback,grade):
        """Explicit correction with immutable history; no HIL attempt is created."""
        reviewer=clean(reviewer,"Enseignant")
        if not number(grade):raise ValueError("Note manuelle requise, entre 0 et 20")
        if not isinstance(feedback,str) or not feedback.strip() or len(feedback)>LIMIT or any(ord(c)<32 and c not in "\n\r\t" for c in feedback):
            raise ValueError("Justification pédagogique requise (20 000 caractères maximum)")
        with self.register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT state,revision FROM notebooks WHERE id=?",(id_,)).fetchone()
            if not r or r["state"] not in ("SUBMITTED","REVIEWED") or r["revision"]!=revision:
                raise ValueError("Carnet non remis ou modifié : actualiser avant correction")
            stamp=now()
            db.execute("INSERT INTO notebook_corrections(notebook_id,grade,reviewer,feedback,reviewed_utc) VALUES(?,?,?,?,?)",
                       (id_,grade,reviewer,feedback.strip(),stamp))
            db.execute("UPDATE notebooks SET state='REVIEWED',revision=revision+1 WHERE id=?",(id_,))
        return self.get(id_)

    def history(self,id_):
        with self.register.db() as db:
            r=db.execute("SELECT reviewer,feedback,reviewed_utc FROM notebooks WHERE id=?",(id_,)).fetchone()
            if r is None:raise ValueError("Carnet inconnu")
            rows=[dict(c) for c in db.execute("SELECT grade,reviewer,feedback,reviewed_utc FROM notebook_corrections WHERE notebook_id=? ORDER BY id DESC",(id_,))]
        if r["reviewer"]:rows.append(dict(r,grade=None))
        return rows

    def evidence(self,id_,include_payload=False):
        columns="*" if include_payload else "id,notebook_id,kind,title,created_utc,sha256"
        with self.register.db() as db:
            return [dict(r) for r in db.execute(f"SELECT {columns} FROM notebook_evidence WHERE notebook_id=? ORDER BY id",(id_,))]

    def evidence_item(self,id_,evidence_id):
        with self.register.db() as db:
            row=db.execute("SELECT * FROM notebook_evidence WHERE notebook_id=? AND id=?",(id_,evidence_id)).fetchone()
        if row is None:raise ValueError("Pièce inconnue")
        return dict(row)

    def _edit_evidence(self,id_,revision,kind=None,title=None,payload=None,remove=None,profile=None):
        from .notebook_capture import MAX_BYTES,MAX_ITEMS
        with self.register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT n.*,t.profile FROM notebooks n JOIN teaching_sessions t ON t.id=n.session_id WHERE n.id=?",(id_,)).fetchone()
            if not r or r["state"]!="DRAFT" or r["revision"]!=revision:
                raise ValueError("Carnet verrouillé ou modifié : rouvrir le carnet")
            self.check_pair(db,r["student_id"],r["session_id"])
            if remove is not None:
                if not db.execute("DELETE FROM notebook_evidence WHERE id=? AND notebook_id=?",(remove,id_)).rowcount:
                    raise ValueError("Pièce inconnue")
            else:
                if profile is not None and r["profile"]!=profile:raise ValueError("TP différent du carnet")
                if kind not in ("CAPTURE","IMAGE") or not payload or len(payload)>MAX_BYTES:raise ValueError("Pièce invalide ou trop volumineuse (4 Mio maximum)")
                if db.execute("SELECT count(*) FROM notebook_evidence WHERE notebook_id=?",(id_,)).fetchone()[0]>=MAX_ITEMS:
                    raise ValueError(f"Maximum de {MAX_ITEMS} pièces par carnet")
                db.execute("INSERT INTO notebook_evidence(notebook_id,kind,title,created_utc,sha256,payload) VALUES(?,?,?,?,?,?)",
                           (id_,kind,clean(title,"Titre"),now(),hashlib.sha256(payload).hexdigest(),payload))
            db.execute("UPDATE notebooks SET revision=revision+1,updated_utc=? WHERE id=?",(now(),id_))
        return self.get(id_)

    def attach_simulation(self,id_,revision,sim,shot,*,web_config=None):
        from .notebook_capture import capture_simulation
        capture=capture_simulation(sim,shot)
        if web_config is not None:
            from . import __version__
            capture["execution"]={"origin":"WEB","version":__version__,"configuration":dict(web_config),"classification":"SYNTHETIC"}
        payload=json.dumps(capture,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
        title=f"{capture['profile']} — scénario simulé" if capture["scenario"] else f"{capture['profile']} — arrêt à {capture['duration']:.3g} s"
        if web_config is not None:title+=" · Web"
        return self._edit_evidence(id_,revision,"CAPTURE",title,payload,profile=capture["profile"])

    def attach_image(self,id_,revision,title,png):
        # GUI decodes a selected PNG/JPEG and re-encodes a bounded PNG; no paths are stored.
        if not isinstance(png,bytes) or not png.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("Image PNG normalisée requise")
        return self._edit_evidence(id_,revision,"IMAGE",title,png)

    def remove_evidence(self,id_,revision,evidence_id):
        return self._edit_evidence(id_,revision,remove=evidence_id)

    def summary(self,student_id=None,session_id=None):
        rows=self.list(student_id=student_id,session_id=session_id)
        return dict(drafts=sum(r["state"]=="DRAFT" for r in rows),
                    submitted=sum(r["state"]!="DRAFT" for r in rows),
                    pending=sum(r["state"]!="DRAFT" and r["grade"] is None for r in rows),
                    graded=sum(r["grade"] is not None for r in rows))

    def progress(self,students):
        # Most recently submitted report per student/TP; a draft never replaces a submission.
        latest={}
        for r in sorted(self.list(submitted_only=True),key=lambda r:(r["submitted_utc"] or "",r["id"]),reverse=True):
            latest.setdefault((r["student_id"],r["profile"]),r)
        return [dict(student=s,cells={tp:latest.get((s["id"],tp)) for tp in PROFILES}) for s in students]

def export_notebook_progress(path,rows):
    with Path(path).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";")
        w.writerow(["code","nom",*[field for p in PROFILES for field in (p+"_etat",p+"_note_rapport_sur_20")]])
        for r in rows:
            s=r["student"];values=[s["code"],s["name"]]
            for p in PROFILES:
                cell=r["cells"][p]
                values.extend(("Noté" if cell["grade"] is not None else "Remis",cell["grade"]) if cell else (None,None))
            w.writerow([csv_safe(v) for v in values])


def report_html(r):
    """Un compte rendu déclaratif, sans verdict ou note HIL."""
    esc=lambda x:html.escape(str(x if x is not None and x!="" else "—")).replace("\n","<br/>")
    p=sheet(r["profile"])
    body=f"<h1>STM32 Virtual Lab HIL</h1><h2>{esc(p['title'])}</h2>"
    body+=f"<p>{esc(r['code'])} · {esc(r['name'])}<br/>Groupe : {esc(r['group_name'])} · Promotion : {esc(r['promotion'])}<br/>Session : {esc(r['label'])}<br/>État : {esc(STATE_LABELS[r['state']])} · Remis UTC : {esc(r['submitted_utc'])}</p>"
    body+="<p>Carnet déclaratif de simulation. Les mesures sont saisies par l'étudiant, non authentifiées ; aucun verdict matériel ni note automatique.</p>"
    body+=f"<h3>Objectif</h3><p>{esc(p['objective'])}</p>"
    for key,label in FIELDS:body+=f"<h3>{esc(label)}</h3><p>{esc(r['content'][key])}</p>"
    if r["state"]=="REVIEWED":
        if r["grade"] is not None:body+=f"<h3>Note manuelle du compte rendu : {r['grade']:g}/20</h3>"
        body+=f"<h3>Retour pédagogique</h3><p>{esc(r['reviewer'])} · {esc(r['reviewed_utc'])}</p><p>{esc(r['feedback'])}</p>"
    return body
