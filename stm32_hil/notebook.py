"""Carnet étudiant local et déclaratif, distinct des évaluations de captures."""
import html
import json
from .pedagogy import Register, clean, now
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

    def list(self,submitted_only=False):
        sql="""SELECT n.id,n.student_id,n.session_id,n.state,n.revision,n.created_utc,n.updated_utc,n.submitted_utc,
           n.reviewer,n.reviewed_utc,s.code,s.name,s.promotion,t.group_name,t.profile,t.label
           FROM notebooks n JOIN students s ON s.id=n.student_id JOIN teaching_sessions t ON t.id=n.session_id"""
        if submitted_only:sql+=" WHERE n.state IN ('SUBMITTED','REVIEWED')"
        with self.register.db() as db:return [dict(r) for r in db.execute(sql+" ORDER BY n.id DESC")]

    def get(self,id_):
        with self.register.db() as db:
            row=db.execute("""SELECT n.*,s.code,s.name,s.promotion,t.group_name,t.profile,t.label
                FROM notebooks n JOIN students s ON s.id=n.student_id JOIN teaching_sessions t ON t.id=n.session_id
                WHERE n.id=?""",(id_,)).fetchone()
        if row is None:raise ValueError("Carnet inconnu")
        r=dict(row);r["content"]=json.loads(r["content"]);return r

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

def report_html(r):
    """Un compte rendu déclaratif, sans verdict ou note HIL."""
    esc=lambda x:html.escape(str(x or "—")).replace("\n","<br/>")
    p=sheet(r["profile"])
    body=f"<h1>STM32 Virtual Lab HIL</h1><h2>{esc(p['title'])}</h2>"
    body+=f"<p>{esc(r['code'])} · {esc(r['name'])}<br/>Groupe : {esc(r['group_name'])} · Promotion : {esc(r['promotion'])}<br/>Session : {esc(r['label'])}<br/>État : {esc(STATE_LABELS[r['state']])} · Remis UTC : {esc(r['submitted_utc'])}</p>"
    body+="<p>Carnet déclaratif de simulation. Les mesures sont saisies par l'étudiant, non authentifiées ; aucun verdict matériel ni note automatique.</p>"
    body+=f"<h3>Objectif</h3><p>{esc(p['objective'])}</p>"
    for key,label in FIELDS:body+=f"<h3>{esc(label)}</h3><p>{esc(r['content'][key])}</p>"
    if r["state"]=="REVIEWED":
        body+=f"<h3>Retour pédagogique</h3><p>{esc(r['reviewer'])} · {esc(r['reviewed_utc'])}</p><p>{esc(r['feedback'])}</p>"
    return body
