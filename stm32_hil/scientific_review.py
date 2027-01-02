"""Prospective blinded scoring. Separate from official grades and historical results."""
from contextlib import contextmanager
from pathlib import Path
import hmac,json,secrets,sqlite3,time,threading
from .auth import username,password_bytes,digest
from .research import RUBRIC,diagnostic_level,arbitration,icc_absolute,weighted_kappa
from .research_studies import SCHEMA as STUDY_SCHEMA,_code,_digest,_utc

RUBRIC_VERSION=1
CRITERIA=tuple((f"{i+1}.{j+1}",dim,label,maximum) for i,(dim,items) in enumerate(RUBRIC.items()) for j,(label,maximum) in enumerate(items.items()))
SCHEMA="""
CREATE TABLE IF NOT EXISTS scientific_reviewers_v1(
 id INTEGER PRIMARY KEY, login TEXT NOT NULL UNIQUE, salt BLOB NOT NULL,digest BLOB NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 1, revision INTEGER NOT NULL DEFAULT 0,
 must_change INTEGER NOT NULL DEFAULT 1, failures INTEGER NOT NULL DEFAULT 0, blocked_until INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS scientific_cases_v1(
 id INTEGER PRIMARY KEY, study TEXT NOT NULL REFERENCES prospective_studies_v1(code),
 code TEXT NOT NULL, evidence_sha256 TEXT NOT NULL, rubric_version INTEGER NOT NULL,
 reviewer_a INTEGER NOT NULL REFERENCES scientific_reviewers_v1(id),
 reviewer_b INTEGER NOT NULL REFERENCES scientific_reviewers_v1(id),
 reviewer_c INTEGER NOT NULL REFERENCES scientific_reviewers_v1(id),
 created_utc TEXT NOT NULL, created_by INTEGER NOT NULL,
 UNIQUE(study,code),CHECK(reviewer_a<>reviewer_b AND reviewer_a<>reviewer_c AND reviewer_b<>reviewer_c));
CREATE TABLE IF NOT EXISTS scientific_scores_v1(
 case_id INTEGER NOT NULL REFERENCES scientific_cases_v1(id), slot TEXT NOT NULL CHECK(slot IN ('A','B','C')),
 reviewer_id INTEGER NOT NULL REFERENCES scientific_reviewers_v1(id), scores TEXT NOT NULL,
 total INTEGER NOT NULL CHECK(total BETWEEN 0 AND 100), diag_level INTEGER NOT NULL CHECK(diag_level BETWEEN 0 AND 3),
 utc TEXT NOT NULL, PRIMARY KEY(case_id,slot));
CREATE TABLE IF NOT EXISTS scientific_consensus_v1(
 case_id INTEGER NOT NULL REFERENCES scientific_cases_v1(id),slot TEXT NOT NULL CHECK(slot IN ('A','B')),
 reviewer_id INTEGER NOT NULL REFERENCES scientific_reviewers_v1(id),total INTEGER NOT NULL CHECK(total BETWEEN 0 AND 100),
 utc TEXT NOT NULL, PRIMARY KEY(case_id,slot));
CREATE TABLE IF NOT EXISTS scientific_events_v1(
 id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES scientific_cases_v1(id),actor_kind TEXT NOT NULL,
 actor_id INTEGER NOT NULL, action TEXT NOT NULL,utc TEXT NOT NULL, target_reviewer_id INTEGER);
CREATE TRIGGER IF NOT EXISTS scientific_cases_v1_update_locked BEFORE UPDATE ON scientific_cases_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_cases_v1_delete_locked BEFORE DELETE ON scientific_cases_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_scores_v1_update_locked BEFORE UPDATE ON scientific_scores_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_scores_v1_delete_locked BEFORE DELETE ON scientific_scores_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_consensus_v1_update_locked BEFORE UPDATE ON scientific_consensus_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_consensus_v1_delete_locked BEFORE DELETE ON scientific_consensus_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_events_v1_update_locked BEFORE UPDATE ON scientific_events_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
CREATE TRIGGER IF NOT EXISTS scientific_events_v1_delete_locked BEFORE DELETE ON scientific_events_v1
BEGIN SELECT RAISE(ABORT,'Scientific record locked'); END;
"""
def score_grid(values):
    if not isinstance(values,dict) or set(values)!={p[0] for p in CRITERIA}:raise ValueError("Les 17 critères sont requis")
    for key,_,_,maximum in CRITERIA:
        if type(values[key]) is not int or not 0<=values[key]<=maximum:raise ValueError("Cotation entière hors barème")
    diagnostic=sum(values[k] for k,d,_,_ in CRITERIA if d=="Diagnostic")
    return sum(values.values()),diagnostic_level(diagnostic)

def _event(db,actor,actor_id,action,case=None,target=None):
    db.execute("INSERT INTO scientific_events_v1(case_id,actor_kind,actor_id,action,utc,target_reviewer_id) VALUES(?,?,?,?,?,?)",(case,actor,actor_id,action,_utc(),target))

class ScientificReview:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self._tokens={};self._lock=threading.RLock()
        with self.db() as db:db.executescript(STUDY_SCHEMA+SCHEMA)

    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=10);db.row_factory=sqlite3.Row;db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:yield db
        finally:db.close()

    def coordinator(self,auth,token):
        return Coordinator(self,auth,token)

    def login(self,login,password):
        try:login=username(login);pw=password_bytes(password)
        except ValueError:raise ValueError("Connexion refusée") from None
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM scientific_reviewers_v1 WHERE login=?",(login,)).fetchone()
            now=int(time.time());check=digest(pw,row["salt"] if row else bytes(32))
            valid=bool(row and hmac.compare_digest(check,row["digest"]) and row["enabled"] and row["blocked_until"]<=now)
            if row and row["blocked_until"]<=now:
                n=0 if valid else row["failures"]+1
                db.execute("UPDATE scientific_reviewers_v1 SET failures=?,blocked_until=? WHERE id=?",(0 if n>=5 else n,now+60 if n>=5 else 0,row["id"]))
                _event(db,"reviewer",row["id"],"LOGIN" if valid else "LOGIN_DENIED")
        if not valid:raise ValueError("Connexion refusée")
        tok=secrets.token_urlsafe(32)
        with self._lock:self._tokens[tok]=(row["id"],row["revision"],time.monotonic()+3600)
        return tok

    def logout(self,token):
        with self._lock:self._tokens.pop(token,None)

    def _identity(self,db,token,allow_change=False):
        with self._lock:v=self._tokens.get(token)
        if not v or v[2]<time.monotonic():self.logout(token);raise ValueError("Session expirée")
        row=db.execute("SELECT id,login,enabled,revision,must_change FROM scientific_reviewers_v1 WHERE id=?",(v[0],)).fetchone()
        if not row or not row["enabled"] or row["revision"]!=v[1]:
            self.logout(token);raise ValueError("Session expirée")
        if row["must_change"] and not allow_change:raise ValueError("Changer le mot de passe temporaire")
        return dict(row)

    def identity(self,token,allow_change=False):
        with self.db() as db:return self._identity(db,token,allow_change)

    def change_password(self,token,old,new):
        pw=password_bytes(new,True);old=password_bytes(old)
        salt=secrets.token_bytes(32);key=digest(pw,salt)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE");r=self._identity(db,token,True)
            stored=db.execute("SELECT salt,digest FROM scientific_reviewers_v1 WHERE id=?",(r["id"],)).fetchone()
            if not hmac.compare_digest(digest(old,stored["salt"]),stored["digest"]) or hmac.compare_digest(digest(pw,stored["salt"]),stored["digest"]):raise ValueError("Mot de passe actuel incorrect ou identique")
            db.execute("UPDATE scientific_reviewers_v1 SET salt=?,digest=?,revision=revision+1,must_change=0 WHERE id=?",(salt,key,r["id"]))
            _event(db,"reviewer",r["id"],"PASSWORD_CHANGED")
        self.logout(token)

    @staticmethod
    def _case(db,case_id):
        r=db.execute("SELECT * FROM scientific_cases_v1 WHERE id=?",(case_id,)).fetchone()
        if not r:raise ValueError("Dossier inconnu")
        return r

    @staticmethod
    def _state(db,r):
        scores={x["slot"]:dict(x) for x in db.execute("SELECT * FROM scientific_scores_v1 WHERE case_id=?",(r["id"],))}
        votes={x["slot"]:x["total"] for x in db.execute("SELECT * FROM scientific_consensus_v1 WHERE case_id=?",(r["id"],))}
        if not {"A","B"}<=scores.keys():return "DOUBLE_CORRECTION",None,scores,votes
        a,b=scores["A"],scores["B"]
        res=arbitration(a["total"],b["total"],a["diag_level"],b["diag_level"],
                        third=scores.get("C",{}).get("total"))
        if res["rule"]=="mean":return "FINAL_MEAN",res["score"],scores,votes
        if res["rule"]=="third":
            return ("FINAL_MEDIAN" if res["score"] is not None else "THIRD_REQUIRED"),res["score"],scores,votes
        if len(votes)<2:return "CONSENSUS_REQUIRED",None,scores,votes
        if votes["A"]==votes["B"]:return "FINAL_CONSENSUS",float(votes["A"]),scores,votes
        if "C" in scores:
            return "FINAL_MEDIAN_AFTER_DISAGREEMENT",float(sorted([a["total"],b["total"],scores["C"]["total"]])[1]),scores,votes
        return "THIRD_AFTER_DISAGREEMENT",None,scores,votes

    @staticmethod
    def _slot(r,reviewer_id):
        for slot in ("A","B","C"):
            if r["reviewer_"+slot.lower()]==reviewer_id:return slot
        raise ValueError("Dossier non attribué")

    def assignments(self,token):
        with self.db() as db:
            identity=self._identity(db,token);out=[]
            for r in db.execute("SELECT * FROM scientific_cases_v1 WHERE ? IN (reviewer_a,reviewer_b,reviewer_c) ORDER BY id",(identity["id"],)):
                slot=self._slot(r,identity["id"]);state,_,scores,votes=self._state(db,r)
                if slot=="C" and state not in ("THIRD_REQUIRED","THIRD_AFTER_DISAGREEMENT","FINAL_MEDIAN","FINAL_MEDIAN_AFTER_DISAGREEMENT"):continue
                # No group, identity, other reviewer, other raw scores or protocol name.
                action="score" if slot not in scores else "consensus" if slot in ("A","B") and state=="CONSENSUS_REQUIRED" and slot not in votes else "locked"
                out.append({"id":r["id"],"code":r["code"],"evidence_sha256":r["evidence_sha256"],"action":action,
                            "own_score":scores.get(slot,{}).get("total")})
            return out

    def submit(self,token,case_id,values):
        total,level=score_grid(values)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE");identity=self._identity(db,token);r=self._case(db,case_id);slot=self._slot(r,identity["id"])
            state,_,scores,_=self._state(db,r)
            if slot in scores or (slot=="C" and state not in ("THIRD_REQUIRED","THIRD_AFTER_DISAGREEMENT")) or (slot!="C" and state!="DOUBLE_CORRECTION"):
                raise ValueError("Correction verrouillée ou non autorisée")
            db.execute("INSERT INTO scientific_scores_v1 VALUES(?,?,?,?,?,?,?)",(case_id,slot,identity["id"],json.dumps(values,sort_keys=True),total,level,_utc()))
            _event(db,"reviewer",identity["id"],"SCORE_LOCKED",case_id)
        return total

    def consensus(self,token,case_id,total):
        if type(total) is not int or not 0<=total<=100:raise ValueError("Note entière /100 requise")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE");identity=self._identity(db,token);r=self._case(db,case_id);slot=self._slot(r,identity["id"])
            state,_,_,votes=self._state(db,r)
            if slot not in ("A","B") or state!="CONSENSUS_REQUIRED" or slot in votes:raise ValueError("Vote non autorisé ou verrouillé")
            db.execute("INSERT INTO scientific_consensus_v1 VALUES(?,?,?,?,?)",(case_id,slot,identity["id"],total,_utc()))
            _event(db,"reviewer",identity["id"],"CONSENSUS_LOCKED",case_id)

class Coordinator:
    def __init__(self,store,auth,token):
        self.store,self.auth,self.token=store,auth,token
        self.auth.teacher(token)

    def _actor(self):return self.auth.teacher(self.token)["id"]

    def create_reviewer(self,login,password):
        actor=self._actor();login=username(login);pw=password_bytes(password,True)
        salt=secrets.token_bytes(32);key=digest(pw,salt)
        try:
            with self.store.db() as db:
                db.execute("BEGIN IMMEDIATE")
                id_=db.execute("INSERT INTO scientific_reviewers_v1(login,salt,digest) VALUES(?,?,?)",(login,salt,key)).lastrowid
                _event(db,"teacher",actor,"REVIEWER_CREATED",target=id_)
                return id_
        except sqlite3.IntegrityError as exc:raise ValueError("Identifiant correcteur déjà utilisé") from exc

    def reviewers(self):
        self._actor()
        with self.store.db() as db:return [dict(r) for r in db.execute("SELECT id,login,enabled,must_change FROM scientific_reviewers_v1 ORDER BY login")]

    def reset_reviewer(self,id_,password):
        actor=self._actor();pw=password_bytes(password,True);salt=secrets.token_bytes(32);key=digest(pw,salt)
        with self.store.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("UPDATE scientific_reviewers_v1 SET salt=?,digest=?,must_change=1,revision=revision+1,failures=0,blocked_until=0 WHERE id=?",(salt,key,id_)).rowcount:raise ValueError("Correcteur inconnu")
            _event(db,"teacher",actor,"REVIEWER_PASSWORD_RESET",target=id_)

    def set_enabled(self,id_,enabled):
        actor=self._actor()
        if type(enabled) is not bool:raise ValueError("État invalide")
        with self.store.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("UPDATE scientific_reviewers_v1 SET enabled=?,revision=revision+1 WHERE id=?",(int(enabled),id_)).rowcount:raise ValueError("Correcteur inconnu")
            _event(db,"teacher",actor,"REVIEWER_ENABLED" if enabled else "REVIEWER_DISABLED",target=id_)

    def create_case(self,study,code,evidence,reviewer_ids):
        actor=self._actor();study=_code(study);code=_code(code);hash_=_digest(evidence)
        if len(reviewer_ids)!=3 or len(set(reviewer_ids))!=3 or any(type(x)is not int for x in reviewer_ids):raise ValueError("Trois correcteurs distincts requis")
        with self.store.db() as db:
            db.execute("BEGIN IMMEDIATE")
            st=db.execute("SELECT * FROM prospective_studies_v1 WHERE code=? AND kind='pedagogie' AND authorization_sha256 IS NOT NULL",(study,)).fetchone()
            if not st:raise ValueError("Protocole pédagogique et référence d'autorisation requis")
            if db.execute("SELECT COUNT(*) FROM scientific_reviewers_v1 WHERE enabled=1 AND id IN (?,?,?)",reviewer_ids).fetchone()[0]!=3:raise ValueError("Correcteurs actifs requis")
            try:
                id_=db.execute("INSERT INTO scientific_cases_v1(study,code,evidence_sha256,rubric_version,reviewer_a,reviewer_b,reviewer_c,created_utc,created_by) VALUES(?,?,?,?,?,?,?,?,?)",
                           (study,code,hash_,RUBRIC_VERSION,*reviewer_ids,_utc(),actor)).lastrowid
            except sqlite3.IntegrityError as exc:raise ValueError("Code de dossier déjà utilisé dans l'étude") from exc
            _event(db,"teacher",actor,"CASE_CREATED",id_);return id_

    def cases(self):
        self._actor();out=[]
        with self.store.db() as db:
            for r in db.execute("SELECT * FROM scientific_cases_v1 ORDER BY id DESC"):
                state,total,scores,votes=self.store._state(db,r)
                out.append({**dict(r),"state":state,"final":total,"submitted":sorted(scores),"consensus_count":len(votes)})
        return out

    def audit_case(self,case_id):
        self._actor()
        with self.store.db() as db:
            r=self.store._case(db,case_id);state,total,scores,votes=self.store._state(db,r)
            # A and B remain blind to one another. Coordinator may inspect their originals
            # only after both lock; the third evaluator never receives these values.
            if not {"A","B"}<=scores.keys():raise ValueError("Attendre les deux corrections verrouillées")
            return {"case":r["code"],"study":r["study"],"rubric_version":r["rubric_version"],"state":state,"final":total,
                    "scores":[{**s,"scores":json.loads(s["scores"])} for s in scores.values()],
                    "consensus":votes,"events":[dict(e) for e in db.execute("SELECT * FROM scientific_events_v1 WHERE case_id=? ORDER BY id",(case_id,))]}

    def aggregate(self,study):
        self._actor();study=_code(study);pairs=[];matrix=[[0]*4 for _ in range(4)];states={}
        with self.store.db() as db:
            for r in db.execute("SELECT * FROM scientific_cases_v1 WHERE study=?",(study,)):
                state,_,scores,_=self.store._state(db,r);states[state]=states.get(state,0)+1
                if {"A","B"}<=scores.keys():
                    a,b=scores["A"],scores["B"];pairs.append([a["total"],b["total"]]);matrix[a["diag_level"]][b["diag_level"]]+=1
        return {"study":study,"rubric_version":RUBRIC_VERSION,"n_pairs":len(pairs),"states":states,
                "icc_a1":icc_absolute(pairs) if len(pairs)>=2 else None,
                "linear_weighted_kappa":weighted_kappa(matrix) if pairs else None,
                "note":"Scores A/B initiaux ; estimations descriptives sans IC ni conclusion empirique."}
