"""Student notebook forms and read-only evidence views, no independent store."""
from html import escape
import hashlib,json,re
import numpy as np
from .notebook import FIELDS,LIMIT
from .simulation import Snapshot,State
from .web_simulation import graph,fmt_table,num

def e(x):return escape(str(x))
def hidden(k,v):return f'<input type="hidden" name="{e(k)}" value="{e(v)}">'
def bounded_id(s,zero=False):
    if not isinstance(s,str) or not re.fullmatch(r"[0-9]{1,19}",s):raise ValueError("Identifiant invalide")
    v=int(s)
    if not (0 if zero else 1)<=v<=2**63-1:raise ValueError("Identifiant invalide")
    return v

def open_form(session,csrf):
    return ('<form method="post" action="/student/notebook/open">'+hidden("csrf",csrf)+hidden("session",session)
            +'<button>Créer mon carnet</button></form>')

def edit_form(r,csrf,content=None,revision=None,error=""):
    content=r["content"] if content is None else content
    revision=r["revision"] if revision is None else revision
    prefix=f'<p class="error" role="alert">{e(error)}</p>' if error else ""
    fields=''.join(f'<label>{e(label)}<textarea name="{key}" maxlength="{LIMIT}" rows="5">{e(content[key])}</textarea></label>' for key,label in FIELDS)
    return (prefix+f'<form method="post" action="/student/notebook/{r["id"]}">'+hidden("csrf",csrf)+hidden("revision",revision)
            +'<p>Enregistrez le brouillon avant de changer de page. Identifiez les observations simulées et les éventuelles mesures physiques déclarées sans les confondre.</p>'+fields
            +'<label><input type="checkbox" name="confirm" value="1"> Je confirme la remise définitive (les quatre rubriques doivent être renseignées).</label>'
            +'<div class="sim-actions"><button name="action" value="save">Enregistrer le brouillon</button>'
            +'<button name="action" value="submit">Remettre le carnet</button></div></form>')

def evidence_list(r,items,csrf,editable,*,base="/student/notebook"):
    b='<section><h2>Pièces justificatives</h2>'
    if not items:b+='<p>Aucune pièce jointe.</p>'
    for item in items:
        url=f'{base}/{r["id"]}/evidence/{item["id"]}'
        b+=f'<article class="student-card"><h3>{e(item["title"])}</h3><p>{"Capture simulée" if item["kind"]=="CAPTURE" else "Image fournie (origine non authentifiée)"} · {e(item["created_utc"])}</p><a href="{url}">Consulter</a> · <a href="{url}/download">Télécharger</a>'
        if editable:
            b+=(f'<form method="post" action="/student/notebook/{r["id"]}">'+hidden("csrf",csrf)+hidden("revision",r["revision"])+hidden("evidence",item["id"])
                +'<button name="action" value="remove">Retirer la pièce du brouillon</button></form>')
        b+='</article>'
    if editable:b+=f'<p><a class="student-action" href="/student/sim/{r["profile"]}">Simuler et joindre une capture</a></p>'
    return b+'</section>'

def view(r,items,csrf,editable,content=None,revision=None,error="",*,base="/student/notebook",readonly_message="Carnet en lecture seule : remis ou séance non affectée actuellement."):
    b=f'<section><h2>{e(r["label"])}</h2><p>{e(r["profile"])} · État : {e(r["state"])} · Révision {r["revision"]}</p>'
    if r["grade"] is not None:b+=f'<p>Note manuelle : {r["grade"]:g}/20</p>'
    if editable:b+=edit_form(r,csrf,content,revision,error)
    else:
        if error:b+=f'<p class="error" role="alert">{e(error)}</p>'
        b+=''.join(f'<h3>{e(label)}</h3><p class="student-preserve">{e(r["content"][key]) or "—"}</p>' for key,label in FIELDS)
        b+=f'<p class="student-muted">{e(readonly_message)}</p>'
    if r["feedback"]:b+=f'<h3>Retour pédagogique</h3><p class="student-preserve">{e(r["feedback"])}</p>'
    return b+'</section>'+evidence_list(r,items,csrf,editable,base=base)

def verify_item(item):
    if hashlib.sha256(item["payload"]).hexdigest()!=item["sha256"]:raise ValueError("L’empreinte de la pièce ne correspond pas")
    return item

def evidence_view(r,item,*,base="/student/notebook"):
    verify_item(item)
    url=f'{base}/{r["id"]}/evidence/{item["id"]}/download'
    b=f'<section><h2>{e(item["title"])}</h2><p>SHA-256 : {e(item["sha256"])}</p><p><a href="{url}">Télécharger la pièce</a></p>'
    if item["kind"]=="IMAGE":
        return b+'<p>Image fournie dans Desktop. Origine non authentifiée.</p></section>'
    c=json.loads(item["payload"])
    x=np.asarray(c["times"],dtype=float)
    traces={k:np.asarray(v,dtype=float) for k,v in c["traces"].items()}
    shot=Snapshot(float(c["duration"]),traces,x,{},State.RUNNING)
    b+='<p class="sim-warning">SIMULATION DE RÉFÉRENCE — aucune mesure physique.</p>'
    if c.get("execution"):
        q=c["execution"];b+=f'<p>Origine : {e(q["origin"])} · version {e(q["version"])} · {e(q["classification"])}</p>'
        b+=fmt_table(("Paramètre","Valeur"),q["configuration"].items())
    b+='<div class="sim-legend">'+''.join(f'<span style="color:{color}">{e(k)}</span>' for k,color in zip(traces,("#52d8ff","#ffce73","#83e0b1","#f4a4ff")))+'</div>'+graph(shot)
    b+=fmt_table(("Grandeur","Valeur","Unité"),[(k,num(v),u) for k,(v,u) in c["measurements"].items()])
    if c["scenario"]:b+=f'<p>Scénario du modèle : {e(c["scenario"]["status"])} — {e(c["scenario"]["summary"])}</p>'
    return b+'</section>'
