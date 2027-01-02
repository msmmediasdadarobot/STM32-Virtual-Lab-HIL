"""Authenticated local Web portal. Shared SQLite services, no serial/firmware API."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.cookies import SimpleCookie,CookieError
from urllib.parse import parse_qs
from html import escape
import argparse
from pathlib import Path
import secrets,threading,time,ssl,ipaddress,sqlite3,json
from .auth import AuthStore
from .scientific_review import ScientificReview,CRITERIA
from .access import NotebookAccess,RegisterAccess
from .student_portal import render as render_student
from . import __version__
from . import web_simulation,web_notebook,teacher_portal
import re

COOKIE="nucleolab_portal"
MAX_BODY=16384

def _html(title,body):
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>
    *{{box-sizing:border-box}}body{{font:16px system-ui;color:#e2edf3;background:#10202c;margin:0}}main{{max-width:1000px;margin:auto;padding:24px}}header{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}section{{background:#1b3342;padding:20px;border:1px solid #375367;border-radius:12px;margin:16px 0}}h1{{font-size:26px}}h2{{font-size:20px}}label{{display:block;margin:12px 0}}input,select,button{{color:inherit;font:inherit;border-radius:6px;border:1px solid #7790a1;background:#132937;padding:9px;max-width:100%}}button{{background:#126c6a;cursor:pointer}}table{{width:100%;border-collapse:collapse}}td,th{{padding:9px;text-align:left;border-bottom:1px solid #496171}}small{{overflow-wrap:anywhere;color:#c1d4de}}p{{line-height:1.5}}fieldset{{border:1px solid #627d90;margin:15px 0}}.error{{color:#ffd29a}}a{{color:#76e3de}}
    .student-nav{{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}}.student-nav a,.student-action{{display:inline-block;text-decoration:none;border:1px solid #547286;border-radius:7px;padding:10px 14px}}.student-nav a[aria-current=page],.student-action{{background:#126c6a;color:#fff;border-color:#36aaa1}}a:focus-visible,button:focus-visible{{outline:3px solid #f6cd75;outline-offset:3px}}.student-intro{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}.student-intro h2{{margin:4px 0}}.student-muted{{color:#bdd1dc;font-size:14px}}.student-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:14px}}.student-metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(140px,100%),1fr));gap:12px}}.student-card{{border:1px solid #375367;background:#142a38;border-radius:10px;padding:16px;overflow-wrap:anywhere}}.student-card h3{{margin:12px 0 8px}}.student-card strong{{display:block;font-size:30px;color:#76e3de;margin-top:8px}}.student-tag{{display:inline-block;background:#244858;color:#b5e7e5;border-radius:5px;padding:5px 8px;font-size:13px}}.student-sheet h3{{margin-top:24px}}.student-preserve{{white-space:pre-wrap;overflow-wrap:anywhere}}.table-scroll{{overflow-x:auto}}footer{{margin-top:24px;color:#b7cad5;font-size:13px}}@media(max-width:600px){{main{{padding:14px}}section{{padding:14px}}}}@media print{{body,section,.student-card{{background:white;color:black}}.student-nav,form,footer{{display:none}}a,.student-muted{{color:#333}}}}
    .sim-controls{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr));gap:12px}}.sim-controls label{{margin:0;display:flex;flex-direction:column;gap:6px}}.sim-actions{{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}}.sim-plot{{display:block;width:100%;height:auto;background:#091722;border-radius:8px}}.sim-warning{{color:#ffce73;border-left:3px solid #ffce73;padding:8px 12px}}.sim-legend{{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0;font-weight:600}}
    textarea{{display:block;width:100%;resize:vertical;min-height:110px;margin-top:6px;padding:10px;color:inherit;background:#132937;border:1px solid #7790a1;border-radius:6px;font:inherit}}textarea:focus-visible{{outline:3px solid #f6cd75;outline-offset:2px}}
    </style>
    <main><h1>{escape(title)}</h1>{body}<footer>NucleoLab · {escape(__version__)}</footer></main></html>"""

def _hidden(name,value):return f'<input type="hidden" name="{escape(name)}" value="{escape(str(value))}">'
def _table(head,rows):
    return '<table><thead><tr>'+''.join(f'<th>{escape(str(x))}</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{escape(str(x if x is not None else "—"))}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'

class Sessions:
    def __init__(self,accounts,reviewers):
        self.accounts,self.reviewers=accounts,reviewers;self.sessions={};self.lock=threading.RLock()
    def new(self,realm,login,pw):
        store=self.reviewers if realm=="reviewer" else self.accounts
        token=store.login(login,pw)
        sid=secrets.token_urlsafe(32);data=(realm,token,secrets.token_urlsafe(32),time.monotonic()+3600)
        with self.lock:
            for key,x in list(self.sessions.items()):
                if x[3]<time.monotonic():self.drop(key)
            if len(self.sessions)>=128:
                store.logout(token);raise ValueError("Capacité de sessions atteinte")
            self.sessions[sid]=data
        return sid
    def drop(self,sid):
        with self.lock:data=self.sessions.pop(sid,None)
        if data:(self.reviewers if data[0]=="reviewer" else self.accounts).logout(data[1])
    def get(self,sid):
        with self.lock:data=self.sessions.get(sid)
        if not data or data[3]<time.monotonic():self.drop(sid);raise ValueError("Session requise")
        realm,token,csrf,_=data
        store=self.reviewers if realm=="reviewer" else self.accounts
        try:r=store.identity(token,allow_change=True)
        except ValueError:self.drop(sid);raise
        return realm,token,csrf,r

def create_server(database,account_database=None,port=8766,*,bind="127.0.0.1",cert=None,key=None):
    """Default loopback; LAN requires explicit private IPv4 and TLS."""
    addr=ipaddress.IPv4Address(bind)
    private=any(addr in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
    if not addr.is_loopback and (not private or not cert or not key):
        raise ValueError("Réseau local : adresse IPv4 privée explicite et certificat/clé TLS requis")
    if bool(cert)!=bool(key):raise ValueError("Certificat et clé TLS requis ensemble")
    tls=bool(cert)
    account_database=Path(account_database) if account_database else Path(database).with_name(Path(database).stem+"-pedagogy.sqlite3")
    accounts=AuthStore(account_database);reviews=ScientificReview(database);sessions=Sessions(accounts,reviews)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def setup(self):
            super().setup();self.connection.settimeout(10)
        def end_headers(self):
            self.send_header("Cache-Control","no-store")
            # Native browser POST forms need a non-opaque same-origin Origin.
            # "no-referrer" can cause Chromium to send Origin: null.
            self.send_header("Referrer-Policy","same-origin")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
            super().end_headers()
        def valid_host(self):
            return self.headers.get("Host")==f"{bind}:{self.server.server_port}"
        def sid(self):
            try:
                c=SimpleCookie();c.load(self.headers.get("Cookie",""));return c[COOKIE].value if COOKIE in c else ""
            except CookieError:return ""
        def send_page(self,title,body,status=200):
            raw=_html(title,body).encode();self.send_response(status);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        def redirect(self,cookie=None,clear=False,location="/"):
            self.send_response(303);self.send_header("Location",location)
            if cookie is not None or clear:
                value="" if clear else cookie
                self.send_header("Set-Cookie",f"{COOKIE}={value}; Path=/; HttpOnly; SameSite=Strict"+("; Secure" if tls else "")+("; Max-Age=0" if clear else ""))
            self.end_headers()
        def login_page(self,error=""):
            self.send_page("NucleoLab · Portail local",f'<section><p class="error">{escape(error)}</p><form method="post" action="/login"><label>Type de compte <select name="realm"><option value="regular">Enseignant / Étudiant</option><option value="reviewer">Correcteur scientifique</option></select></label><label>Identifiant <input name="login" required maxlength="64" autocomplete="username"></label><label>Mot de passe <input name="password" type="password" required maxlength="256" autocomplete="current-password"></label><button>Connexion</button></form></section>')
        def password_form(self,csrf,error=""):
            feedback=f'<p class="error" role="alert">{escape(error)}</p>' if error else ""
            return ('<section><h2>Changer le mot de passe temporaire</h2>'
                    '<p>Saisissez le mot de passe temporaire fourni par votre enseignant. Choisissez un nouveau mot de passe différent, de 12 à 256 caractères, puis confirmez-le.</p>'
                    +feedback+'<form method="post" action="/password">'+_hidden("csrf",csrf)
                    +'<label>Mot de passe actuel (temporaire) <input type="password" name="old" required maxlength="256" autocomplete="current-password"></label>'
                    '<label>Nouveau mot de passe <input type="password" name="new" minlength="12" maxlength="256" required autocomplete="new-password"></label>'
                    '<label>Confirmer le nouveau mot de passe <input type="password" name="confirm" minlength="12" maxlength="256" required autocomplete="new-password"></label>'
                    '<button>Changer puis se reconnecter</button></form></section>')
        def password_error(self,csrf,message):
            self.send_page("NucleoLab · Portail local",self.logout_form(csrf)+self.password_form(csrf,message),400)
        def logout_form(self,csrf):
            return '<form method="post" action="/logout">'+_hidden("csrf",csrf)+'<button>Déconnexion</button></form>'
        def science_view(self,token):
            c=reviews.coordinator(accounts,token);rows=c.cases()
            body='<section><h2>Coordination scientifique</h2><p>Créer et attribuer les dossiers dans Desktop. Consultation commune du registre.</p>'+_table(["Étude","Dossier","État","Final /100"],[(x["study"],x["code"],x["state"],x["final"]) for x in rows])+'</section>'
            for study in sorted({x["study"] for x in rows}):
                a=c.aggregate(study);body+=f'<section><h2>{escape(study)}</h2>'+_table(["Paires","ICC(A,1)","Kappa linéaire"],[(a["n_pairs"],a["icc_a1"],a["linear_weighted_kappa"])])+'<small>Estimations descriptives, sans IC.</small></section>'
            return body
        def attachment(self,notebook,match,base):
            try:
                nid=web_notebook.bounded_id(match[1]);eid=web_notebook.bounded_id(match[2])
                row=notebook.get(nid);item=web_notebook.verify_item(notebook.evidence_item(nid,eid))
            except ValueError:self.send_error(404);return None
            if match[3]:
                raw=item["payload"];ext="json" if item["kind"]=="CAPTURE" else "png"
                self.send_response(200);self.send_header("Content-Type","application/octet-stream")
                self.send_header("Content-Disposition",f'attachment; filename="NucleoLab-piece-{eid}.{ext}"')
                self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw);return None
            return f'<p><a href="{base}/{nid}">← Retour au carnet</a></p>'+web_notebook.evidence_view(row,item,base=base)
        def do_GET(self):
            if not self.valid_host():self.send_error(403);return
            teacher_route=self.path.startswith("/teacher/")
            if self.path!="/" and not self.path.startswith("/student/") and not teacher_route:self.send_error(404);return
            try:realm,token,csrf,r=sessions.get(self.sid())
            except ValueError:
                if self.path=="/":self.login_page()
                else:self.send_error(403)
                return
            if self.path!="/" and (realm!="regular" or r["role"]!=("TEACHER" if teacher_route else "STUDENT") or r["must_change"]):
                self.send_error(403);return
            body=self.logout_form(csrf)
            try:
                if r["must_change"]:
                    body+=self.password_form(csrf)
                elif realm=="reviewer":
                    body+='<section><h2>Mes dossiers anonymisés</h2><p>Les fichiers de production anonymisés sont remis séparément par le coordinateur. Vérifier leur empreinte avant cotation. Les notes initiales sont verrouillées.</p></section>'
                    for a in reviews.assignments(token):
                        body+=f'<section><h2>{escape(a["code"])}</h2><small>SHA-256 : {escape(a["evidence_sha256"])}</small>'
                        if a["action"]=="score":
                            body+='<form method="post" action="/score">'+_hidden("csrf",csrf)+_hidden("case",a["id"])
                            for k,dim,label,m in CRITERIA:body+=f'<label>{escape(dim)} — {escape(label)} /{m} <input type="number" min="0" max="{m}" step="1" name="s{k}" required></label>'
                            body+='<button>Valider et verrouiller</button></form>'
                        elif a["action"]=="consensus":
                            body+='<p>Note initiale : '+str(a["own_score"])+'/100. Une concertation anonymisée entre les deux correcteurs est requise.</p><form method="post" action="/consensus">'+_hidden("csrf",csrf)+_hidden("case",a["id"])+'<label>Note de consensus /100 <input name="total" type="number" min="0" max="100" required></label><button>Verrouiller mon accord</button></form>'
                        else:body+=f'<p>Correction verrouillée : {a["own_score"]}/100</p>'
                        body+='</section>'
                elif r["role"]=="TEACHER":
                    access=RegisterAccess(account_database,accounts,token);notebook=NotebookAccess(account_database,accounts,token)
                    path,sep,query=self.path.partition("?")
                    body+=teacher_portal.nav(path,access)
                    if path=="/":
                        body+=teacher_portal.dashboard(access,notebook)+self.science_view(token)
                    elif path=="/teacher/science" and not sep:body+=self.science_view(token)
                    elif path=="/teacher/sessions" and not sep:body+=teacher_portal.sessions_page(access,notebook)
                    elif path in ("/teacher/notebooks","/teacher/notebooks/export"):
                        try:
                            if path.endswith("/export"):
                                raw=teacher_portal.export_csv(query,access,notebook)
                                self.send_response(200);self.send_header("Content-Type","text/csv; charset=utf-8")
                                self.send_header("Content-Disposition",'attachment; filename="NucleoLab-carnets-remis.csv"')
                                self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw);return
                            body+=teacher_portal.notebooks_page(query,access,notebook)
                        except (ValueError,UnicodeError):
                            self.send_page("NucleoLab · Espace enseignant",body+'<p class="error" role="alert">Filtres invalides. <a href="/teacher/notebooks">Réinitialiser</a>.</p>',400);return
                    elif not sep:
                        item_match=re.fullmatch(r"/teacher/notebook/([0-9]{1,19})/evidence/([0-9]{1,19})(/download)?",path)
                        match=re.fullmatch(r"/teacher/notebook/([0-9]{1,19})",path)
                        session_match=re.fullmatch(r"/teacher/session/([0-9]{1,19})",path)
                        if item_match:
                            detail=self.attachment(notebook,item_match,teacher_portal.DETAIL)
                            if detail is None:return
                            body+=detail
                        elif match:
                            try:row=notebook.get(web_notebook.bounded_id(match[1]))
                            except ValueError:self.send_error(404);return
                            body+=teacher_portal.notebook_page(row,notebook,csrf)
                        elif session_match:
                            try:body+=teacher_portal.session_page(web_notebook.bounded_id(session_match[1]),access,notebook)
                            except (ValueError,LookupError):self.send_error(404);return
                        else:self.send_error(404);return
                    else:self.send_error(404);return
                else:
                    access=RegisterAccess(account_database,accounts,token);notebook=NotebookAccess(account_database,accounts,token)
                    try:
                        match=re.fullmatch(r"/student/sim/(TP[0-9]{2})",self.path)
                        if match:body+=web_simulation.page(match[1],csrf)
                        else:
                            item_match=re.fullmatch(r"/student/notebook/([0-9]{1,19})/evidence/([0-9]{1,19})(/download)?",self.path)
                            if item_match:
                                detail=self.attachment(notebook,item_match,"/student/notebook")
                                if detail is None:return
                                body+=detail
                            else:body+=render_student(self.path,access,notebook,csrf)
                    except LookupError:self.send_error(404);return
                    except PermissionError:self.send_error(403);return
                self.send_page("NucleoLab · Portail local",body)
            except (ValueError,sqlite3.Error):self.send_error(403)
        def do_POST(self):
            expected=f'{"https" if tls else "http"}://{bind}:{self.server.server_port}'
            if not self.valid_host() or self.headers.get("Origin")!=expected:
                self.send_error(403);return
            try:
                n=int(self.headers.get("Content-Length","0"))
                max_body=1_048_576 if re.fullmatch(r"/(?:student/notebook/[0-9]{1,19}|teacher/notebook/[0-9]{1,19}/correct)",self.path) else MAX_BODY
                if not 0<n<=max_body or self.headers.get("Content-Type","").split(";")[0]!="application/x-www-form-urlencoded":raise ValueError()
                fields=parse_qs(self.rfile.read(n).decode("utf-8"),strict_parsing=True,max_num_fields=32,keep_blank_values=True,errors="strict")
                if any(len(x)!=1 for x in fields.values()):raise ValueError()
                f={k:v[0] for k,v in fields.items()}
            except (ValueError,UnicodeError,OSError):self.send_error(400);return
            try:
                if self.path=="/login":
                    if set(f)!={"realm","login","password"} or f["realm"] not in ("regular","reviewer"):raise ValueError()
                    sid=sessions.new(f["realm"],f["login"],f["password"]);sessions.drop(self.sid());self.redirect(sid);return
                realm,token,csrf,r=sessions.get(self.sid())
                candidate=f.pop("csrf","")
                if not candidate.isascii() or not secrets.compare_digest(candidate,csrf):self.send_error(403);return
                if self.path=="/logout" and not f:sessions.drop(self.sid());self.redirect(clear=True);return
                if self.path=="/password":
                    if set(f)!={"old","new","confirm"}:
                        self.password_error(csrf,"Formulaire incomplet. Renseignez les trois champs.");return
                    if not 1<=len(f["old"])<=256:
                        self.password_error(csrf,"Saisissez le mot de passe actuel.");return
                    if not 12<=len(f["new"])<=256:
                        self.password_error(csrf,"Le nouveau mot de passe doit contenir de 12 à 256 caractères.");return
                    if f["new"]!=f["confirm"]:
                        self.password_error(csrf,"Les deux nouveaux mots de passe ne correspondent pas.");return
                    if f["old"]==f["new"]:
                        self.password_error(csrf,"Choisissez un mot de passe différent du mot de passe actuel.");return
                    try:
                        (reviews if realm=="reviewer" else accounts).change_password(token,f["old"],f["new"])
                    except ValueError as exc:
                        reason=str(exc)
                        if reason in ("Mot de passe actuel incorrect","Mot de passe actuel incorrect ou identique","Choisir un mot de passe différent"):
                            self.password_error(csrf,reason+". Réessayez.");return
                        raise
                    sessions.drop(self.sid());self.redirect(clear=True);return
                if self.path.startswith("/teacher/"):
                    if realm!="regular" or r["role"]!="TEACHER" or r["must_change"]:
                        self.send_error(403);return
                    match=re.fullmatch(r"/teacher/notebook/([0-9]{1,19})/correct",self.path)
                    if not match:self.send_error(404);return
                    access=RegisterAccess(account_database,accounts,token);notebook=NotebookAccess(account_database,accounts,token)
                    try:
                        nid=web_notebook.bounded_id(match[1]);row=notebook.get(nid)
                    except ValueError:self.send_error(404);return
                    if set(f)!={"revision","grade","feedback","confirm"} or f["confirm"]!="1":
                        self.send_error(400,"Confirmation et champs de correction requis");return
                    revision=web_notebook.bounded_id(f["revision"],zero=True)
                    path=f"/teacher/notebook/{nid}"
                    try:
                        if revision!=row["revision"]:raise ValueError("Révision obsolète.")
                        grade=teacher_portal.correction_value(f["grade"])
                        notebook.correct(nid,revision,r["username"],f["feedback"],grade)
                    except ValueError as exc:
                        current=notebook.get(nid);conflict=current["revision"]!=revision
                        body=self.logout_form(csrf)+teacher_portal.nav(path,access)
                        body+=teacher_portal.notebook_page(current,notebook,csrf,error=str(exc),attempted=f,conflict=conflict)
                        self.send_page("NucleoLab · Correction",body,409 if conflict else 400);return
                    self.redirect(location=path);return
                if self.path.startswith("/student/notebook/"):
                    if realm!="regular" or r["role"]!="STUDENT" or r["must_change"]:
                        self.send_error(403);return
                    notebook=NotebookAccess(account_database,accounts,token)
                    access=RegisterAccess(account_database,accounts,token)
                    if self.path=="/student/notebook/open":
                        if set(f)!={"session"}:raise ValueError("Formulaire invalide")
                        sid=web_notebook.bounded_id(f["session"])
                        if not any(s["id"]==sid for s in access.sessions()):self.send_error(404);return
                        row=notebook.open(r["student_id"],sid)
                        self.redirect(location=f'/student/notebook/{row["id"]}');return
                    match=re.fullmatch(r"/student/notebook/([0-9]{1,19})",self.path)
                    if not match:self.send_error(404);return
                    nid=web_notebook.bounded_id(match[1]);path=f"/student/notebook/{nid}"
                    try:row=notebook.get(nid)
                    except ValueError:self.send_error(404);return
                    if row["state"]!="DRAFT" or not any(s["id"]==row["session_id"] for s in access.sessions()):
                        self.send_error(403);return
                    action=f.pop("action","");revision=web_notebook.bounded_id(f.pop("revision",""),zero=True)
                    content=None
                    try:
                        if action in ("save","submit"):
                            from .notebook import FIELDS
                            keys={k for k,_ in FIELDS}
                            if not keys<=set(f) or set(f)-keys-{"confirm"}:raise ValueError("Formulaire invalide")
                            content={k:f[k] for k in keys}
                            if action=="submit" and f.get("confirm")!="1":raise ValueError("Confirmez la remise définitive.")
                            notebook.save(nid,revision,content,submit=action=="submit")
                        elif action=="remove" and set(f)=={"evidence"}:
                            notebook.remove_evidence(nid,revision,web_notebook.bounded_id(f["evidence"]))
                        else:raise ValueError("Action inconnue")
                    except ValueError as exc:
                        current=notebook.get(nid)
                        conflict=current["revision"]!=revision
                        error=str(exc)+(" Rechargez le carnet ; vos saisies non enregistrées ne remplacent pas la version actuelle." if conflict else "")
                        self.send_page("NucleoLab · Carnet",self.logout_form(csrf)+render_student(path,access,notebook,csrf,content=content,revision=revision,error=error),409 if conflict else 400);return
                    self.redirect(location=path);return
                if self.path.startswith("/student/sim/"):
                    if realm!="regular" or r["role"]!="STUDENT" or r["must_change"]:
                        self.send_error(403);return
                    match=re.fullmatch(r"/student/sim/(TP[0-9]{2})",self.path)
                    if not match:self.send_error(404);return
                    pid=match[1]
                    try:web_simulation.profile_for(pid)
                    except LookupError:self.send_error(404);return
                    action=f.pop("action","")
                    try:
                        if action not in ("run","csv","attach"):raise ValueError("Action inconnue")
                        notebook=NotebookAccess(account_database,accounts,token)
                        access=RegisterAccess(account_database,accounts,token)
                        assigned={s["id"] for s in access.sessions()}
                        targets=[n for n in notebook.list() if n["profile"]==pid and n["state"]=="DRAFT" and n["session_id"] in assigned]
                        if action=="attach":
                            target=f.pop("target","").split(":")
                            if len(target)!=2:raise ValueError("Carnet invalide")
                            nid=web_notebook.bounded_id(target[0]);rev=web_notebook.bounded_id(target[1],zero=True)
                            if not any(n["id"]==nid and n["revision"]==rev for n in targets):raise ValueError("Carnet indisponible ou révision obsolète")
                        result=web_simulation.run(pid,f)
                        if action=="attach":
                            notebook.attach_simulation(nid,rev,result.sim,result.shot,web_config=result.config)
                            self.redirect(location=f"/student/notebook/{nid}");return
                    except ValueError as exc:
                        self.send_page("NucleoLab · Simulation",self.logout_form(csrf)+web_simulation.page(pid,csrf,error=str(exc)),400);return
                    if action=="csv":
                        raw=web_simulation.export_csv(pid,result)
                        self.send_response(200);self.send_header("Content-Type","text/csv; charset=utf-8")
                        self.send_header("Content-Disposition",f'attachment; filename="NucleoLab-{pid}-simulation.csv"')
                        self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw);return
                    self.send_page("NucleoLab · Simulation",self.logout_form(csrf)+web_simulation.page(pid,csrf,result,targets=targets));return
                if realm!="reviewer" or r["must_change"]:self.send_error(403);return
                if self.path=="/score" and set(f)=={"case"}|{"s"+x[0] for x in CRITERIA}:
                    reviews.submit(token,int(f["case"]),{x[0]:int(f["s"+x[0]]) for x in CRITERIA})
                elif self.path=="/consensus" and set(f)=={"case","total"}:
                    reviews.consensus(token,int(f["case"]),int(f["total"]))
                else:self.send_error(404);return
                self.redirect()
            except (ValueError,sqlite3.Error,KeyError,OverflowError):
                self.send_error(403,"Operation non autorisee ou invalide")
    class BoundedServer(ThreadingHTTPServer):
        request_queue_size=16
        tls_context=None
        slots=threading.BoundedSemaphore(16)
        def process_request(self,request,client_address):
            if not self.slots.acquire(blocking=False):self.shutdown_request(request);return
            try:super().process_request(request,client_address)
            except BaseException:self.slots.release();raise
        def process_request_thread(self,request,client_address):
            try:
                if self.tls_context is not None:
                    request.settimeout(10)
                    try:request=self.tls_context.wrap_socket(request,server_side=True)
                    except (OSError,ssl.SSLError):self.shutdown_request(request);return
                super().process_request_thread(request,client_address)
            finally:self.slots.release()
    server=BoundedServer((bind,port),Handler)
    if tls:
        try:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(cert,key)
            server.tls_context=ctx
        except Exception:server.server_close();raise
    return server

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database",type=Path,default=Path.home()/".stm32_hil"/"sessions.sqlite3")
    p.add_argument("--port",type=int,default=8766);p.add_argument("--bind",default="127.0.0.1");p.add_argument("--cert");p.add_argument("--key")
    a=p.parse_args()
    with create_server(a.database,port=a.port,bind=a.bind,cert=a.cert,key=a.key) as server:
        print(f'{"https" if a.cert else "http"}://{a.bind}:{server.server_port}',flush=True)
        server.serve_forever()
if __name__=="__main__":main()
