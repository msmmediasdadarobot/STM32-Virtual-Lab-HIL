"""Local prospective-study registry, separate from observations and official grades."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import re
import sqlite3
from contextlib import contextmanager

SCHEMA_VERSION = 1
KINDS = ("pedagogie", "metrologie")
SCHEMA = """
CREATE TABLE IF NOT EXISTS prospective_studies_v1 (
 code TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('pedagogie','metrologie')),
 protocol_sha256 TEXT NOT NULL, registered_utc TEXT NOT NULL, registered_by INTEGER NOT NULL,
 schema_version INTEGER NOT NULL CHECK(schema_version=1),
 authorization_sha256 TEXT, authorization_utc TEXT, authorization_by INTEGER,
 CHECK((authorization_sha256 IS NULL AND authorization_utc IS NULL AND authorization_by IS NULL)
 OR (authorization_sha256 IS NOT NULL AND authorization_utc IS NOT NULL AND authorization_by IS NOT NULL))
);
"""

def _digest(path):
    # No document bodies or filenames are persisted. References remain institution-owned.
    h=sha256()
    n=0
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):
            n+=len(b)
            if n>32*1024*1024:raise ValueError("Document de référence trop volumineux")
            h.update(b)
    if not n:raise ValueError("Document de référence vide")
    return h.hexdigest()

def _code(code):
    if not isinstance(code,str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{2,31}",code):
        raise ValueError("Code d'étude : 3 à 32 caractères A-Z, 0-9, _ ou -")
    return code

def _utc():
    return datetime.now(timezone.utc).isoformat()

class StudyAccess:
    """Teachers only; local registry is intentionally not published via Web."""
    def __init__(self,path,auth,token):
        self.path=Path(path);self.auth=auth;self.token=token
        self.auth.teacher(token)

    @contextmanager
    def _db(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path)
        db.row_factory=sqlite3.Row
        try:
            db.executescript(SCHEMA)
            with db:yield db
        finally:db.close()

    def register(self,code,kind,protocol):
        self.auth.teacher(self.token)
        code=_code(code)
        if kind not in KINDS:raise ValueError("Type d'étude inconnu")
        digest=_digest(protocol)
        actor=self.auth.teacher(self.token)["id"]
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM prospective_studies_v1 WHERE code=?",(code,)).fetchone():
                raise ValueError("Code déjà enregistré ; protocole immuable")
            db.execute("INSERT INTO prospective_studies_v1(code,kind,protocol_sha256,registered_utc,registered_by,schema_version) VALUES(?,?,?,?,?,?)",
                       (code,kind,digest,_utc(),actor,SCHEMA_VERSION))
        return code

    def record_authorization(self,code,document):
        self.auth.teacher(self.token)
        code=_code(code);digest=_digest(document)
        actor=self.auth.teacher(self.token)["id"]
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("UPDATE prospective_studies_v1 SET authorization_sha256=?,authorization_utc=?,authorization_by=? WHERE code=? AND authorization_sha256 IS NULL",
                          (digest,_utc(),actor,code)).rowcount:
                raise ValueError("Étude inconnue ou référence d'autorisation déjà enregistrée")

    def list(self):
        self.auth.teacher(self.token)
        with self._db() as db:
            return [dict(row) for row in db.execute("SELECT * FROM prospective_studies_v1 ORDER BY registered_utc DESC")]
