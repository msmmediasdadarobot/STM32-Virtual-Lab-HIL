"""Student views, using the shared catalogue and role-scoped services."""
from html import escape
import re
from .lab_sheets import sheet
from .pedagogy import PROFILES
from .profiles import load_catalog
from .notebook import FIELDS, STATE_LABELS

def e(value):
    return escape(str(value))

def link(path, label, style=""):
    return f'<a class="{e(style)}" href="{e(path)}">{e(label)}</a>'

def nav(path):
    items=(("/", "Tableau de bord"), ("/student/sessions", "Mes séances"),
           ("/student/catalog", "Catalogue des TP"), ("/student/notebooks", "Mes carnets"))
    return '<nav aria-label="Navigation étudiant" class="student-nav">'+''.join(
        f'<a href="{url}"'+(' aria-current="page"' if url==path else '')+f'>{e(label)}</a>'
        for url,label in items)+'</nav>'

def state(row):
    return STATE_LABELS.get(row["state"],"État inconnu") if row else "Non commencé"

def grade(row):
    return f'{row["grade"]:g}/20' if row and row["grade"] is not None else "—"

def cards(sessions, notebooks):
    by_session={n["session_id"]:n for n in notebooks}
    if not sessions:
        return '<p>Aucune séance affectée à votre groupe.</p>'
    return '<div class="student-grid">'+''.join(
        f'<article class="student-card"><span class="student-tag">{e(s["profile"])}</span>'
        f'<h3>{e(s["label"])}</h3><p>{e(state(by_session.get(s["id"])))}</p>'
        +link(f'/student/session/{s["id"]}',"Ouvrir la séance","student-action")
        +' '+link(f'/student/sim/{s["profile"]}',"Simuler","student-action")
        +'</article>' for s in sessions)+'</div>'

def fiche(profile):
    f=sheet(profile);p=load_catalog()[profile]
    sections=(("Objectif",f["objective"]),("1. Préparation",f["prep"]),
              ("2. Expérimentation",f["experiment"]),("3. Analyse",f["analysis"]),
              ("Résultat attendu",f["expected"]),("Travail à remettre",f["deliverable"]))
    return ('<section class="student-sheet"><h2>'+e(f["title"])+'</h2>'
            '<p class="student-muted">Fiche pédagogique · Simulation Web ou Desktop ; matériel exclusivement Desktop.</p>'
            +link(f"/student/sim/{profile}","Expérimenter en simulation","student-action")
            +''.join(f'<h3>{e(title)}</h3><p>{e(value)}</p>' for title,value in sections)
            +f'<h3>Paramètre et voies de référence</h3><p>Plage du modèle : {e(p.limits[0])} à {e(p.limits[1])} {e(p.unit)}. '
            f'Valeur initiale : {e(p.default)} {e(p.unit)}. Voies : {e(f["channels"])}.</p>'
            '<p class="student-muted">Les résultats attendus sont des références pédagogiques, pas des mesures physiques nouvelles.</p></section>')

def notebooks_view(rows):
    if not rows:
        return '<section><h2>Mes carnets</h2><p>Aucun carnet enregistré. Créez votre carnet depuis Desktop.</p></section>'
    return ('<section><h2>Mes carnets</h2><div class="table-scroll"><table><thead><tr>'
            '<th>Séance</th><th>État</th><th>Note</th><th>Consultation</th></tr></thead><tbody>'
            +''.join(f'<tr><td>{e(n["label"])}</td><td>{e(state(n))}</td><td>{e(grade(n))}</td>'
                     f'<td>{link(f"/student/notebook/{n["id"]}","Ouvrir")}</td></tr>' for n in rows)
            +'</tbody></table></div><p class="student-muted">Lecture seule. Rédaction et remise dans Desktop.</p></section>')

def render(path, access, notebooks):
    """Return student-only HTML, or raise LookupError for missing/out-of-scope routes."""
    identity=access.identity()
    if identity["role"]!="STUDENT":raise PermissionError("Étudiant requis")
    assigned=access.sessions()
    rows=notebooks.list()
    prefix=(f'<div class="student-intro"><div><p class="student-muted">Espace étudiant · {e(identity["group_name"])}'
            f' · {e(identity["promotion"])}</p><h2>{e(identity["name"])}</h2></div>'
            '<span class="student-tag">Simulation et consultation</span></div>'+nav(path))
    if path=="/":
        drafts=sum(n["state"]=="DRAFT" for n in rows)
        submitted=sum(n["state"]!="DRAFT" for n in rows)
        corrected=sum(n["grade"] is not None for n in rows)
        metrics=(("TP de référence",len(PROFILES)),("Séances affectées",len(assigned)),
                 ("Brouillons",drafts),("Remis",submitted),("Corrigés",corrected))
        return (prefix+'<div class="student-metrics">'+''.join(
                  f'<div class="student-card"><span>{e(label)}</span><strong>{value}</strong></div>' for label,value in metrics)
                +'</div><section><div class="student-intro"><h2>Mes séances</h2>'
                +link("/student/sessions","Toutes mes séances")+'</div>'+cards(assigned,rows)+'</section>'
                +'<section><h2>Mes carnets</h2><p>Consultez vos productions et les retours de votre enseignant.</p>'
                +link("/student/notebooks","Ouvrir mes carnets","student-action")+'</section>')
    if path=="/student/sessions":
        return prefix+'<section><h2>Mes séances</h2>'+cards(assigned,rows)+'</section>'
    if path=="/student/catalog":
        catalog=load_catalog()
        return (prefix+'<section><h2>Catalogue des 16 TP</h2><p>Fiches de référence consultables indépendamment des séances affectées.</p>'
                '<div class="student-grid">'+''.join(
                    f'<article class="student-card"><span class="student-tag">{p}</span><h3>{e(catalog[p].title)}</h3>'
                    f'<p>{e(catalog[p].objective)}</p>'+link(f'/student/tp/{p}',"Lire la fiche","student-action")+' '+link(f'/student/sim/{p}',"Simuler","student-action")+'</article>'
                    for p in PROFILES)+'</div></section>')
    if path=="/student/notebooks":
        return prefix+notebooks_view(rows)
    match=re.fullmatch(r"/student/tp/(TP[0-9]{2})",path)
    if match and match[1] in PROFILES:
        return prefix+link("/student/catalog","← Catalogue")+fiche(match[1])
    match=re.fullmatch(r"/student/session/([1-9][0-9]{0,18})",path)
    if match:
        s=next((s for s in assigned if s["id"]==int(match[1])),None)
        if s is None:raise LookupError("Séance indisponible")
        n=next((n for n in rows if n["session_id"]==s["id"]),None)
        return (prefix+link("/student/sessions","← Mes séances")
                +f'<section><h2>{e(s["label"])}</h2><p>État du carnet : {e(state(n))} · Note : {e(grade(n))}</p>'
                +(link(f'/student/notebook/{n["id"]}',"Consulter mon carnet","student-action") if n else
                   '<p>Le carnet de cette séance est à créer dans Desktop.</p>')+'</section>'+fiche(s["profile"]))
    match=re.fullmatch(r"/student/notebook/([1-9][0-9]{0,18})",path)
    if match:
        n=next((n for n in rows if n["id"]==int(match[1])),None)
        if n is None:raise LookupError("Carnet indisponible")
        r=notebooks.get(n["id"])
        return (prefix+link("/student/notebooks","← Mes carnets")
                +f'<section><h2>{e(r["label"])}</h2><p>{e(state(r))} · Note : {e(grade(r))}</p>'
                +''.join(f'<h3>{e(label)}</h3><p class="student-preserve">{e(r["content"][key]) or "—"}</p>' for key,label in FIELDS)
                +(f'<h3>Retour pédagogique</h3><p class="student-preserve">{e(r["feedback"])}</p>' if r["feedback"] else '')
                +'<p class="student-muted">Consultation du carnet enregistré. Modification et dépôt dans Desktop.</p></section>')
    raise LookupError("Page inconnue")
