"""Role-scoped application services. Raw stores remain internal for migration/tests."""
from .pedagogy import Register
from .notebook import NotebookStore

class RegisterAccess:
    _teacher_methods=frozenset(("add_student","edit_student","import_students","set_student_active","delete_student","add_session","archive","progress","dashboard","get_attempt","review_history"))
    def __init__(self,path,auth,token):
        self._raw=Register(path);self._auth=auth;self._token=token;self.path=self._raw.path
    def identity(self):return self._auth.identity(self._token)
    def teacher(self):return self._auth.teacher(self._token)
    def __getattr__(self,name):
        if name not in self._teacher_methods:raise AttributeError(name)
        def call(*args,**kw):
            self.teacher()
            return getattr(self._raw,name)(*args,**kw)
        return call
    def students(self):
        r=self.identity()
        return self._raw.students() if r["role"]=="TEACHER" else [s for s in self._raw.students() if s["id"]==r["student_id"]]
    def sessions(self):
        r=self.identity()
        return self._raw.sessions() if r["role"]=="TEACHER" else [s for s in self._raw.sessions() if s["group_name"]==r["group_name"]]
    def attempts(self,student_id=None,session_id=None):
        r=self.identity()
        if r["role"]=="STUDENT":
            if student_id is not None and student_id!=r["student_id"]:raise ValueError("Accès refusé")
            student_id=r["student_id"]
        return self._raw.attempts(student_id,session_id)
    def suggested(self,row):self.teacher();return self._raw.suggested(row)
    def review(self,attempt_id,reviewer,note,grade):
        r=self.teacher()
        return self._raw.review(attempt_id,r["username"],note,grade)

class NotebookAccess:
    def __init__(self,path,auth,token):
        self._raw=NotebookStore(path);self.register=RegisterAccess(path,auth,token)
    def identity(self):return self.register.identity()
    def _own(self,id_,write=False):
        r=self.identity();row=self._raw.get(id_)
        if r["role"]=="STUDENT":
            if row["student_id"]!=r["student_id"]:raise ValueError("Accès refusé")
        elif write:raise ValueError("Seul l’étudiant propriétaire peut rédiger son carnet")
        elif row["state"]=="DRAFT":raise ValueError("Brouillon privé de l’étudiant")
        return row
    def open(self,student_id,session_id):
        r=self.identity()
        if r["role"]!="STUDENT" or r["student_id"]!=student_id:raise ValueError("Accès refusé")
        return self._raw.open(student_id,session_id)
    def get(self,id_):return self._own(id_)
    def list(self,submitted_only=False,student_id=None,session_id=None):
        r=self.identity()
        if r["role"]=="STUDENT":
            if student_id is not None and student_id!=r["student_id"]:raise ValueError("Accès refusé")
            student_id=r["student_id"]
        return self._raw.list(submitted_only,student_id,session_id)
    def summary(self,student_id=None,session_id=None):
        rows=self.list(student_id=student_id,session_id=session_id)
        return dict(drafts=sum(r["state"]=="DRAFT" for r in rows),submitted=sum(r["state"]!="DRAFT" for r in rows),
                    pending=sum(r["state"]!="DRAFT" and r["grade"] is None for r in rows),graded=sum(r["grade"] is not None for r in rows))
    def progress(self,students):
        self.register.teacher();return self._raw.progress(students)
    def evidence(self,id_,include_payload=False):
        self._own(id_);return self._raw.evidence(id_,include_payload)
    def evidence_item(self,id_,evidence_id):
        self._own(id_);return self._raw.evidence_item(id_,evidence_id)
    def history(self,id_):
        self._own(id_);return self._raw.history(id_)
    def save(self,id_,revision,content,submit=False):
        self._own(id_,True);return self._raw.save(id_,revision,content,submit)
    def attach_simulation(self,id_,revision,sim,shot,*,web_config=None):
        self._own(id_,True);return self._raw.attach_simulation(id_,revision,sim,shot,web_config=web_config)
    def attach_image(self,id_,revision,title,png):
        self._own(id_,True);return self._raw.attach_image(id_,revision,title,png)
    def remove_evidence(self,id_,revision,evidence_id):
        self._own(id_,True);return self._raw.remove_evidence(id_,revision,evidence_id)
    def correct(self,id_,revision,reviewer,feedback,grade):
        r=self.register.teacher();self._own(id_)
        return self._raw.correct(id_,revision,r["username"],feedback,grade)
