"""Teacher Web views backed by the existing role-scoped educational register."""
import csv
import io
import re
from collections import Counter
from html import escape
from urllib.parse import parse_qs, urlencode

from . import web_notebook
from .notebook import LIMIT
from .pedagogy import PROFILES, csv_safe, number

PAGE_SIZE = 50
ROOT = "/teacher/notebooks"
DETAIL = "/teacher/notebook"


def e(value):
    return escape(str(value if value is not None else "—"))


def link(path, label, style=""):
    return f'<a class="{e(style)}" href="{e(path)}">{e(label)}</a>'


def table(headers, rows):
    # Cells are already escaped or locally constructed links.
    return ('<div class="table-scroll"><table><thead><tr>'
            + ''.join(f'<th scope="col">{e(h)}</th>' for h in headers)
            + '</tr></thead><tbody>'
            + ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>' for row in rows)
            + '</tbody></table></div>')


def nav(path, access):
    identity = access.teacher()
    items = (("/", "Tableau de bord"), ("/teacher/sessions", "Séances et groupes"),
             (ROOT, "Carnets remis"), ("/teacher/science", "Coordination scientifique"))
    return (f'<div class="student-intro"><div><p class="student-muted">Espace enseignant</p>'
            f'<h2>{e(identity["username"])}</h2></div></div>'
            '<nav aria-label="Navigation enseignant" class="student-nav">'
            + ''.join(f'<a href="{url}"'+(' aria-current="page"' if url == path else '')
                      + f'>{e(label)}</a>' for url, label in items) + '</nav>')


def metrics(items):
    return '<div class="student-metrics">'+''.join(
        f'<div class="student-card"><span>{e(label)}</span><strong>{value}</strong></div>'
        for label, value in items)+'</div>'


def dashboard(access, notebooks):
    students = access.students()
    sessions = access.sessions()
    rows = notebooks.list(submitted_only=True)
    pending = sum(r["grade"] is None for r in rows)
    return (metrics((("Étudiants actifs", sum(s["active"] for s in students)),
                     ("Séances", len(sessions)), ("Carnets remis", len(rows)),
                     ("À corriger", pending), ("Corrigés", len(rows)-pending)))
            + '<section><h2>Suivi pédagogique</h2>'
            '<p>Consultez les séances et les productions remises. Les brouillons restent privés.</p>'
            + link(ROOT+"?status=pending", "Corriger les carnets en attente", "student-action")
            + ' ' + link("/teacher/sessions", "Voir les séances et groupes", "student-action")
            + '</section>')


def sessions_page(access, notebooks):
    students = access.students()
    sessions = access.sessions()
    rows = notebooks.list(submitted_only=True)
    by_group = Counter(s["group_name"] for s in students if s["active"])
    submitted = Counter(r["session_id"] for r in rows)
    graded = Counter(r["session_id"] for r in rows if r["grade"] is not None)
    b = '<section><h2>Séances et groupes</h2><p class="student-muted">Effectif actif actuel du groupe ; remises historiques conservées, même après archivage ou changement de groupe.</p>'
    b += table(("Séance", "TP", "Groupe", "Effectif actuel", "Remis", "À corriger", "Corrigés"),
               [(link("/teacher/session/"+str(s["id"]), s["label"]), e(s["profile"]), e(s["group_name"]),
                 e(by_group[s["group_name"]]), e(submitted[s["id"]]),
                 e(submitted[s["id"]]-graded[s["id"]]), e(graded[s["id"]])) for s in sessions]) if sessions else '<p>Aucune séance enregistrée.</p>'
    b += '</section><section><h2>Effectifs par groupe</h2>'
    groups = sorted({s["group_name"] for s in students}|{s["group_name"] for s in sessions})
    return b + (table(("Groupe", "Actifs", "Archivés", "Séances"),
                      [(e(g), e(by_group[g]), e(sum(s["group_name"]==g and not s["active"] for s in students)),
                        e(sum(s["group_name"]==g for s in sessions))) for g in groups])
                if groups else '<p>Aucun groupe enregistré.</p>') + '</section>'


def session_page(session_id, access, notebooks):
    session = next((s for s in access.sessions() if s["id"]==session_id),None)
    if session is None:raise LookupError("Séance inconnue")
    students = [s for s in access.students() if s["active"] and s["group_name"]==session["group_name"]]
    rows = notebooks.list(submitted_only=True,session_id=session_id)
    by_student = {r["student_id"]:r for r in rows}
    current = {s["id"] for s in students}
    def cell(student):
        r = by_student.get(student["id"])
        return (e(student["code"]),e(student["name"]),
                e("Corrigé" if r and r["grade"] is not None else "Remis" if r else "Non remis"),
                grade_label(r["grade"]) if r and r["grade"] is not None else "—",
                link(f'{DETAIL}/{r["id"]}',"Ouvrir") if r else "—")
    b = (link("/teacher/sessions","← Séances et groupes")
         +f'<section><h2>{e(session["label"])}</h2><p>{e(session["profile"])} · Groupe : {e(session["group_name"])}</p>'
         '<p class="student-muted">Effectif actif actuel. « Non remis » ne distingue pas un brouillon privé d’un carnet non commencé.</p>'
         + (table(("Code","Étudiant","Remise","Note","Carnet"),[cell(s) for s in students]) if students else '<p>Aucun étudiant actif dans ce groupe.</p>')
         +'<p>'+link(ROOT+"?session="+str(session_id),"Toutes les remises de cette séance","student-action")+'</p></section>')
    former = [r for r in rows if r["student_id"] not in current]
    if former:
        b += '<section><h2>Remises hors effectif actuel</h2><p>Historique conservé après archivage ou changement de groupe.</p>'
        b += table(("Code","Étudiant","Note","Carnet"),[(e(r["code"]),e(r["name"]),grade_label(r["grade"]),link(f'{DETAIL}/{r["id"]}',"Ouvrir")) for r in former])+'</section>'
    return b


def parse_filters(query, access):
    """Allow only known filters and bounded pagination; never construct SQL."""
    if len(query) > 4096:
        raise ValueError("Filtres trop longs")
    fields = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=5,
                      encoding="utf-8", errors="strict")
    if set(fields)-{"group", "session", "profile", "status", "page"} or any(len(v)!=1 for v in fields.values()):
        raise ValueError("Filtres invalides")
    f = {k: v[0] for k,v in fields.items()}
    sessions = access.sessions()
    groups = sorted({s["group_name"] for s in sessions})
    group, session, profile, status = (f.get(k, "") for k in ("group","session","profile","status"))
    if group and group not in groups or profile and profile not in PROFILES or status not in ("","pending","graded"):
        raise ValueError("Filtre inconnu")
    if session:
        sid = web_notebook.bounded_id(session)
        if not any(s["id"] == sid for s in sessions):
            raise ValueError("Séance inconnue")
        session = str(sid)
    page = web_notebook.bounded_id(f.get("page","1"))
    return {"group":group, "session":session, "profile":profile, "status":status, "page":page}, sessions, groups


def select(name, label, options, current):
    return f'<label>{e(label)} <select name="{name}">'+''.join(
        f'<option value="{e(v)}"'+(' selected' if str(v)==current else '')+f'>{e(t)}</option>'
        for v,t in options)+'</select></label>'


def filtered_rows(notebooks, f):
    return [r for r in notebooks.list(submitted_only=True)
            if (not f["group"] or r["group_name"]==f["group"])
            and (not f["session"] or str(r["session_id"])==f["session"])
            and (not f["profile"] or r["profile"]==f["profile"])
            and (not f["status"] or (r["grade"] is None)==(f["status"]=="pending"))]


def filter_url(f, path=ROOT, *, page=None):
    values = {k:v for k,v in f.items() if k!="page" and v}
    if page is not None:
        values["page"] = page
    return path+("?" + urlencode(values) if values else "")


def notebooks_page(query, access, notebooks):
    f, sessions, groups = parse_filters(query, access)
    rows = filtered_rows(notebooks, f)
    total = len(rows)
    pages = max(1, (total+PAGE_SIZE-1)//PAGE_SIZE)
    if f["page"] > pages:
        raise ValueError("Page indisponible")
    start = (f["page"]-1)*PAGE_SIZE
    b = ('<section><h2>Carnets remis</h2><p class="student-muted">Notes manuelles de compte rendu /20, indépendantes des verdicts HIL.</p>'
         f'<form method="get" action="{ROOT}"><div class="sim-controls">'
         +select("group","Groupe",[("","Tous")]+[(g,g) for g in groups],f["group"])
         +select("session","Séance",[("","Toutes")]+[(str(s["id"]),s["label"]+" · "+s["group_name"]) for s in sessions],f["session"])
         +select("profile","TP",[("","Tous")]+[(p,p) for p in PROFILES],f["profile"])
         +select("status","Correction",[("","Toutes"),("pending","À corriger"),("graded","Corrigés")],f["status"])
         +'</div><div class="sim-actions"><button>Filtrer</button>'
         +link(ROOT,"Réinitialiser")+'</div></form>'
         +f'<p>{total} carnet(s) remis · page {f["page"]}/{pages}</p>')
    if rows:
        b += table(("Étudiant", "Groupe", "Séance / TP", "Remis UTC", "Note /20", "Action"),
                   [(e(r["code"])+" · "+e(r["name"]),e(r["group_name"]),
                     e(r["label"])+" · "+e(r["profile"]),e(r["submitted_utc"]),
                     e(f'{r["grade"]:g}' if r["grade"] is not None else "À corriger"),
                     link(f'{DETAIL}/{r["id"]}',"Ouvrir")) for r in rows[start:start+PAGE_SIZE]])
        b += '<div class="sim-actions">'
        if f["page"]>1:b+=link(filter_url(f,page=f["page"]-1),"Page précédente")
        if f["page"]<pages:b+=link(filter_url(f,page=f["page"]+1),"Page suivante")
        b += link(filter_url(f, ROOT+"/export"),"Télécharger le relevé CSV filtré","student-action")+'</div>'
    else:
        b += '<p>Aucun carnet remis ne correspond aux filtres.</p>'
    return b+'</section>'


def export_csv(query, access, notebooks):
    f, _, _ = parse_filters(query, access)
    rows = filtered_rows(notebooks, f)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";")
    keys = ("code","name","group_name","promotion","label","profile","submitted_utc","grade","reviewer","reviewed_utc")
    writer.writerow(("code","nom","groupe","promotion","seance","tp","remis_utc","note_manuelle_sur_20","correcteur","corrige_utc"))
    writer.writerows([csv_safe(r[k]) for k in keys] for r in rows)
    return stream.getvalue().encode("utf-8-sig")


def correction_value(raw):
    if not re.fullmatch(r"[0-9]{1,2}(?:[.,][0-9]{1,2})?",raw):
        raise ValueError("Note manuelle invalide (0 à 20, deux décimales maximum).")
    value = float(raw.replace(",","."))
    if not number(value):
        raise ValueError("Note manuelle requise, entre 0 et 20.")
    return value


def grade_label(grade):
    return e(f"{grade:g}/20" if grade is not None else "Retour sans note")


def notebook_page(row, notebooks, csrf, *, error="", attempted=None, conflict=False):
    nid = row["id"]
    history = notebooks.history(nid)
    b = (link(ROOT,"← Carnets remis")
         + f'<section><h2>{e(row["code"])} · {e(row["name"])}</h2>'
         f'<p>Groupe : {e(row["group_name"])} · Promotion : {e(row["promotion"])} · Remis UTC : {e(row["submitted_utc"])}</p>'
         '<p class="student-muted">Production déclarative ; les captures de simulation ne sont pas des mesures matérielles.</p></section>'
         +web_notebook.view(row,notebooks.evidence(nid),csrf,False,
                            base=DETAIL,readonly_message="Le contenu remis et les pièces sont verrouillés."))
    if error:b+=f'<section><p class="error" role="alert">{e(error)}</p></section>'
    if conflict:
        b += '<section><p>Le carnet a changé depuis l’ouverture. Aucune correction n’a été enregistrée.</p>'
        if attempted:
            b += f'<p>Votre note non enregistrée : {e(attempted.get("grade",""))}</p><p class="student-preserve">{e(attempted.get("feedback",""))}</p>'
        b += link(f"{DETAIL}/{nid}","Actualiser avant toute correction","student-action")+'</section>'
    else:
        values = attempted or {}
        b += (f'<section><h2>{"Nouvelle correction historisée" if history else "Correction manuelle"}</h2>'
              '<p>Attribuez une note au compte rendu et justifiez-la. Toute nouvelle correction conserve les précédentes.</p>'
              f'<form method="post" action="{DETAIL}/{nid}/correct">'
              +web_notebook.hidden("csrf",csrf)+web_notebook.hidden("revision",row["revision"])
              +f'<label>Note manuelle /20 <input name="grade" type="number" min="0" max="20" step="0.01" required value="{e(values.get("grade",""))}"></label>'
              +f'<label>Retour pédagogique (obligatoire)<textarea name="feedback" maxlength="{LIMIT}" rows="5" required>{e(values.get("feedback",""))}</textarea></label>'
              '<label><input type="checkbox" name="confirm" value="1" required> Je confirme cette correction manuelle.</label>'
              '<button>Enregistrer la correction</button></form></section>')
    b += '<section><h2>Historique des corrections</h2>'
    if history:
        b += ''.join(f'<article class="student-card"><h3>{e(h["reviewer"])} · {e(h["reviewed_utc"])}</h3>'
                     f'<p>Note : {grade_label(h["grade"])}</p>'
                     f'<p class="student-preserve">{e(h["feedback"])}</p></article>' for h in history)
    else:b += '<p>Aucune correction enregistrée.</p>'
    return b+'</section>'
