"""Local application identities. Not a security boundary against the OS/file owner."""
import hashlib
import hmac
import re
import secrets
import time
from .pedagogy import Register, now

SCHEMA="""
CREATE TABLE IF NOT EXISTS accounts(
 id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, role TEXT NOT NULL CHECK(role IN ('TEACHER','STUDENT')),
 student_id INTEGER UNIQUE REFERENCES students(id), salt BLOB NOT NULL, digest BLOB NOT NULL,
 active INTEGER NOT NULL DEFAULT 1, revision INTEGER NOT NULL DEFAULT 0, failures INTEGER NOT NULL DEFAULT 0,
 blocked_until INTEGER NOT NULL DEFAULT 0, must_change INTEGER NOT NULL DEFAULT 0,
 created_utc TEXT NOT NULL,
 CHECK((role='TEACHER' AND student_id IS NULL) OR (role='STUDENT' AND student_id IS NOT NULL)));
CREATE TABLE IF NOT EXISTS auth_events(
 id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id), action TEXT NOT NULL, utc TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS account_archive_revision AFTER UPDATE OF active ON students
 WHEN NEW.active != OLD.active
 BEGIN UPDATE accounts SET revision=revision+1 WHERE student_id=NEW.id; END;
"""
def username(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{3,64}",value.strip()):
        raise ValueError("Identifiant : 3 à 64 caractères (lettres, chiffres, . _ -)")
    return value.strip().lower()

def password_bytes(password,create=False):
    if not isinstance(password,str) or not 1<=len(password)<=256 or (create and len(password)<12):
        raise ValueError("Mot de passe : 12 à 256 caractères")
    return password.encode("utf-8")

def digest(password,salt):
    return hashlib.scrypt(password,salt=salt,n=32768,r=8,p=1,dklen=32,maxmem=67108864)

class AuthStore:
    def __init__(self,path):
        self._register=Register(path);self._tokens={}
        with self._register.db() as db:db.executescript(SCHEMA)

    def needs_setup(self):
        with self._register.db() as db:return not db.execute("SELECT 1 FROM accounts WHERE role='TEACHER'").fetchone()

    @staticmethod
    def _event(db,id_,action):
        db.execute("INSERT INTO auth_events(account_id,action,utc) VALUES(?,?,?)",(id_,action,now()))

    def bootstrap(self,login,password):
        login=username(login);pw=password_bytes(password,True);salt=secrets.token_bytes(32);key=digest(pw,salt)
        with self._register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM accounts WHERE role='TEACHER'").fetchone():raise ValueError("Compte enseignant déjà initialisé")
            id_=db.execute("INSERT INTO accounts(username,role,salt,digest,created_utc) VALUES(?,'TEACHER',?,?,?)",(login,salt,key,now())).lastrowid
            self._event(db,id_,"BOOTSTRAP")

    def login(self,login,password):
        # generic response; persistent lockout for existing accounts, no plaintext credentials in logs.
        try:login=username(login);pw=password_bytes(password)
        except ValueError:raise ValueError("Connexion refusée") from None
        with self._register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT a.*,s.active AS student_active FROM accounts a LEFT JOIN students s ON s.id=a.student_id WHERE a.username=?",(login,)).fetchone()
            now_s=int(time.time())
            check=digest(pw,r["salt"] if r else bytes(32))
            good=bool(r and hmac.compare_digest(check,r["digest"]) and r["active"] and
                      (r["role"]=="TEACHER" or r["student_active"]) and r["blocked_until"]<=now_s)
            if not good:
                if r and r["blocked_until"]<=now_s:
                    fails=r["failures"]+1
                    db.execute("UPDATE accounts SET failures=?,blocked_until=? WHERE id=?",(0 if fails>=5 else fails,now_s+60 if fails>=5 else 0,r["id"]))
                    self._event(db,r["id"],"LOGIN_DENIED")
            else:
                db.execute("UPDATE accounts SET failures=0,blocked_until=0 WHERE id=?",(r["id"],))
                self._event(db,r["id"],"LOGIN")
        if not good:raise ValueError("Connexion refusée (identifiants, compte désactivé ou attente de 60 s)")
        token=secrets.token_urlsafe(32);self._tokens[token]=(r["id"],r["revision"])
        return token

    def identity(self,token,allow_change=False):
        v=self._tokens.get(token)
        if v is None:raise ValueError("Connexion requise")
        with self._register.db() as db:
            r=db.execute("""SELECT a.id,a.username,a.role,a.student_id,a.active,a.revision,a.must_change,
                 s.active AS student_active,s.code,s.name,s.group_name,s.promotion
                 FROM accounts a LEFT JOIN students s ON s.id=a.student_id WHERE a.id=?""",(v[0],)).fetchone()
        if not r or not r["active"] or r["revision"]!=v[1] or (r["role"]=="STUDENT" and not r["student_active"]):
            self.logout(token);raise ValueError("Session expirée ou compte désactivé")
        if r["must_change"] and not allow_change:raise ValueError("Changer le mot de passe temporaire avant toute opération")
        return dict(r)

    def teacher(self,token):
        r=self.identity(token)
        if r["role"]!="TEACHER":raise ValueError("Accès réservé à l’enseignant")
        return r

    def logout(self,token):
        self._tokens.pop(token,None)

    def student_accounts(self,token):
        self.teacher(token)
        with self._register.db() as db:
            return [dict(r) for r in db.execute("""SELECT s.id AS student_id,s.code,s.name,s.active AS student_active,
                a.id AS account_id,a.username,a.active,a.must_change FROM students s
                LEFT JOIN accounts a ON a.student_id=s.id ORDER BY s.code""")]

    def provision_student(self,token,student_id,login,password):
        self.teacher(token);login=username(login);pw=password_bytes(password,True);salt=secrets.token_bytes(32)
        with self._register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM students WHERE id=? AND active=1",(student_id,)).fetchone():raise ValueError("Étudiant actif requis")
            if db.execute("SELECT 1 FROM accounts WHERE username=? OR student_id=?",(login,student_id)).fetchone():raise ValueError("Identifiant ou compte déjà utilisé")
            id_=db.execute("""INSERT INTO accounts(username,role,student_id,salt,digest,must_change,created_utc)
                VALUES(?,'STUDENT',?,?,?,?,?)""",(login,student_id,salt,digest(pw,salt),1,now())).lastrowid
            self._event(db,id_,"CREATE_STUDENT")

    def reset_student(self,token,student_id,password):
        self.teacher(token);pw=password_bytes(password,True);salt=secrets.token_bytes(32)
        with self._register.db() as db:
            if not db.execute("""UPDATE accounts SET salt=?,digest=?,revision=revision+1,must_change=1,failures=0,blocked_until=0
                 WHERE student_id=? AND role='STUDENT'""",(salt,digest(pw,salt),student_id)).rowcount:raise ValueError("Compte étudiant inexistant")
            self._event(db,db.execute("SELECT id FROM accounts WHERE student_id=?",(student_id,)).fetchone()["id"],"RESET_STUDENT")

    def set_student_enabled(self,token,student_id,enabled):
        self.teacher(token)
        if type(enabled) is not bool:raise ValueError("État invalide")
        with self._register.db() as db:
            if not db.execute("UPDATE accounts SET active=?,revision=revision+1 WHERE student_id=? AND role='STUDENT'",(int(enabled),student_id)).rowcount:
                raise ValueError("Compte étudiant inexistant")
            self._event(db,db.execute("SELECT id FROM accounts WHERE student_id=?",(student_id,)).fetchone()["id"],"ENABLE_STUDENT" if enabled else "DISABLE_STUDENT")

    def change_password(self,token,old,new):
        r=self.identity(token,True);pw=password_bytes(new,True);old=password_bytes(old)
        salt=secrets.token_bytes(32);key=digest(pw,salt)
        with self._register.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT salt,digest,revision FROM accounts WHERE id=?",(r["id"],)).fetchone()
            if row["revision"]!=r["revision"] or not hmac.compare_digest(digest(old,row["salt"]),row["digest"]):raise ValueError("Mot de passe actuel incorrect")
            if hmac.compare_digest(digest(pw,row["salt"]),row["digest"]):raise ValueError("Choisir un mot de passe différent")
            db.execute("UPDATE accounts SET salt=?,digest=?,revision=revision+1,must_change=0,failures=0,blocked_until=0 WHERE id=?",(salt,key,r["id"]))
            self._event(db,r["id"],"PASSWORD_CHANGED")
        self.logout(token)
