"""Bounded, stateless Web experiments using the existing reference DUT."""
from dataclasses import dataclass
from html import escape
import csv, io, json, math
import numpy as np
from . import __version__
from .advanced import SCENARIO_IDS
from .measurement import measure
from .pedagogy import PROFILES
from .profiles import load_catalog
from .simulation import Simulation, Snapshot

SOURCE="SYNTHETIC"
COLORS=("#52d8ff","#ffce73","#83e0b1","#f4a4ff")
WAVES=("DC","Sinus","Triangle","Carré","Rampe")
FAULTS={"TP09":"Bloc DMA perdu","TP10":"Bit RX corrompu","TP11":"NACK adresse",
        "TP12":"Mauvaise adresse de lecture","TP13":"Absence d’écho",
        "TP14":"Impulsion hors plage","TP15":"Chauffage désactivé","TP16":"Surcharge"}
LABELS={"frequency":"Fréquence (Hz)","button":"État final du bouton","voltage":"Tension (V)",
        "dac_op":"Tension DAC (V)","byte":"Octet (décimal)","sensor_temp":"Température (°C)",
        "distance":"Distance (cm)","angle":"Angle (°)","pid_target":"Consigne (°C)","event_period":"Intervalle événement (ms)"}

def e(x):return escape(str(x))
def num(v):return f"{float(v):.7g}"
def profile_for(pid):
    if pid not in PROFILES:raise LookupError("TP inconnu")
    return load_catalog()[pid]

def defaults(pid):
    p=profile_for(pid)
    f={"value":num(1 if pid in ("TP02","TP03") else p.default)}
    if pid not in SCENARIO_IDS:f["duration"]="5" if pid=="TP01" else "1" if pid=="TP06" else "0.25"
    else:f["fault"]="0"
    if pid=="TP09":f["secondary"]="2.5"
    if pid=="TP12":f["secondary"]="16"
    if pid in ("TP06","TP07"):f.update(wave="DC",hz="1",amplitude="0.2",duty="50")
    if pid=="TP06":f["load"]="0"
    return f

def bounded(f,k,lo,hi,integer=False):
    try:v=float(f[k])
    except (ValueError,KeyError,OverflowError):raise ValueError("Paramètre numérique invalide") from None
    if not math.isfinite(v) or not lo<=v<=hi or (integer and v!=int(v)):
        raise ValueError("Paramètre hors plage : "+k)
    return v

@dataclass
class Experiment:
    shot:Snapshot
    bus:object
    config:dict
    clipping:bool
    sim:Simulation

def run(pid,fields):
    p=profile_for(pid)
    if set(fields)!=set(defaults(pid)):raise ValueError("Paramètres inattendus ou manquants")
    v=p.validate_value(bounded(fields,"value",*p.limits))
    sim=Simulation(p);sim.arm();sim.start()
    clipping=False;bus=None
    if pid in SCENARIO_IDS:
        if fields["fault"] not in ("0","1"):raise ValueError("Défaut inconnu")
        secondary=0
        if pid=="TP09":secondary=bounded(fields,"secondary",.2,3)
        if pid=="TP12":secondary=bounded(fields,"secondary",0,255,True)
        sim.set_value(v);bus=sim.run_bus(secondary,fields["fault"]=="1");shot=sim.snapshot()
    else:
        duration=bounded(fields,"duration",.2,5)
        if pid in ("TP02","TP03"):
            sim.set_value(0 if pid=="TP03" else 1-v)
            sim.advance(.1);sim.set_value(v)
            elapsed=.1
        else:
            sim.set_value(v);elapsed=0
        if pid in ("TP06","TP07"):
            sim.set_generator(fields["wave"],bounded(fields,"hz",.1,20),bounded(fields,"amplitude",0,1.4),bounded(fields,"duty",5,95))
            clipping=sim.generator_clips()
        if pid=="TP06":sim.set_motor_load(bounded(fields,"load",0,30)/1000)
        while elapsed<duration-1e-9:
            step=min(1,duration-elapsed);sim.advance(step);elapsed+=step
        if pid in ("TP04","TP05"):window=min(duration,5/v)
        elif pid=="TP06":window=min(duration,.01)
        elif pid=="TP01":window=min(duration,5.)
        else:window=duration
        shot=sim.snapshot(window_s=window,rate_hz=100000 if pid in ("TP04","TP05","TP06") else 20000)
    return Experiment(shot,bus,dict(fields),clipping,sim)

def _number(k,label,v,lo,hi,step="any"):
    return f'<label>{e(label)}<input name="{e(k)}" type="number" required min="{lo}" max="{hi}" step="{step}" value="{e(v)}"></label>'

def _select(k,label,options,v):
    return f'<label>{e(label)}<select name="{e(k)}">'+''.join(
        f'<option value="{e(a)}"'+(' selected' if a==v else '')+f'>{e(b)}</option>' for a,b in options)+'</select></label>'

def form(pid,csrf,values=None):
    p=profile_for(pid);f=defaults(pid) if values is None else values
    controls=(_select("value",LABELS[p.control],[("0","0 — relâché"),("1","1 — appuyé")],f["value"])
        if p.control=="button" else _number("value",LABELS[p.control],f["value"],*p.limits,1 if p.control in ("byte","event_period") else "any"))
    if "duration" in f:controls+=_number("duration","Durée du modèle (s)",f["duration"],.2,5)
    if "secondary" in f:
        controls+=_number("secondary","Deuxième palier (V)" if pid=="TP09" else "Adresse (décimale)",f["secondary"],.2 if pid=="TP09" else 0,3 if pid=="TP09" else 255,"any" if pid=="TP09" else 1)
    if "wave" in f:
        controls+=_select("wave","Générateur virtuel",[(x,x) for x in WAVES],f["wave"])
        controls+=_number("hz","Fréquence générateur (Hz)",f["hz"],.1,20)+_number("amplitude","Amplitude (V crête)",f["amplitude"],0,1.4)+_number("duty","Rapport carré (%)",f["duty"],5,95)
    if "load" in f:controls+=_number("load","Couple résistant (mN·m)",f["load"],0,30)
    if "fault" in f:controls+=_select("fault","Conditions du scénario",[("0","Nominal"),("1",FAULTS[pid])],f["fault"])
    return (f'<form method="post" action="/student/sim/{pid}"><input type="hidden" name="csrf" value="{e(csrf)}">'
            '<div class="sim-controls">'+controls+'</div><div class="sim-actions">'
            '<button name="action" value="run">Exécuter la simulation</button> '
            '<button name="action" value="csv" class="student-action">Exporter les échantillons CSV</button></div></form>')

def _indices(x,y,limit=900):
    """Min/max envelope per bucket; retain order, gaps and narrow digital pulses."""
    if len(x)<=limit:return np.arange(len(x))
    out=[]
    for group in np.array_split(np.arange(len(x)),limit//4):
        finite=group[np.isfinite(y[group])]
        marks=[group[0],group[-1]]
        if len(finite):
            marks.extend((finite[np.argmin(y[finite])],finite[np.argmax(y[finite])]))
        missing=group[~np.isfinite(y[group])]
        if len(missing):marks.extend((missing[0],missing[-1]))
        out.extend(sorted(set(marks)))
    return np.array(out)

def graph(shot,logic=False):
    x=shot.time_axis
    traces=shot.traces
    start,end=float(x[0]),float(x[-1])
    span=max(end-start,1e-12)
    w=800;left=115;right=780
    height=60+70*len(traces) if logic else 300
    bottom=height-36;top=16
    def px(t):return left+(float(t)-start)/span*(right-left)
    scale=1e6 if span<.001 else 1000 if span<1 else 1
    unit="µs" if scale==1e6 else "ms" if scale==1000 else "s"
    parts=[f'<svg class="sim-plot" viewBox="0 0 {w} {height}" role="img" aria-label="{"Analyseur logique" if logic else "Oscilloscope"} : échantillons simulés"><rect width="{w}" height="{height}" rx="8" fill="#091722"/>']
    for i in range(6):
        q=left+(right-left)*i/5; tick=(start+span*i/5)*scale
        parts.append(f'<path d="M{q:.2f} {top} V{bottom}" stroke="#34505e"/><text x="{q:.2f}" y="{height-18}" fill="#c5d6dd" text-anchor="middle" font-size="12">{num(tick)}</text>')
    parts.append(f'<text x="{right}" y="{height-3}" fill="#c5d6dd" font-size="11" text-anchor="end">Temps ({unit})</text>')
    if not logic:
        for i in range(5):
            v=3.3*i/4;y=bottom-(bottom-top)*i/4
            parts.append(f'<path d="M{left} {y:.2f} H{right}" stroke="#34505e"/><text x="{left-9}" y="{y+4:.2f}" fill="#c5d6dd" text-anchor="end" font-size="12">{v:.2f} V</text>')
    for i,(name,values) in enumerate(traces.items()):
        color=COLORS[i%len(COLORS)];y=np.asarray(values)
        idx=_indices(x,y)
        if logic:
            # Preserve actual digital edge sample positions when the trace is compact.
            if np.all(np.isfinite(y)):
                transitions=np.flatnonzero((y[:-1]>=1.65)!=(y[1:]>=1.65))+1
                if len(transitions)<=1600:
                    idx=np.unique(np.r_[0,transitions-1,transitions,len(y)-1])

            base=top+70*i+48
            parts.append(f'<text x="{left-8}" y="{base-13}" fill="{color}" text-anchor="end" font-size="12">{e(name)}</text><path d="M{left} {base} H{right}" stroke="#34505e"/>')
            py=lambda v:base-34*(v>=1.65)
        else:py=lambda v:bottom-(bottom-top)*float(v)/3.3
        d=[];prev=None
        for j in idx:
            if not np.isfinite(y[j]):prev=None;continue
            a,b=px(x[j]),py(y[j])
            if prev is None:d.append(f'M{a:.2f},{b:.2f}')
            elif logic:d.append(f'H{a:.2f} V{b:.2f}')
            else:d.append(f'L{a:.2f},{b:.2f}')
            prev=b
        parts.append(f'<path d="{" ".join(d)}" fill="none" stroke="{color}" stroke-width="1.35"/>')
    parts.append('</svg>')
    return ''.join(parts)

def fmt_table(headers,rows):
    return '<div class="table-scroll"><table><thead><tr>'+''.join(f'<th>{e(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join(f'<td>{e(v)}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'

DIGITAL={"D1","G1","P1","G3","UART_TX","UART_RX","I2C_SCL","I2C_SDA","SPI_CS","SPI_SCK","SPI_MOSI","SPI_MISO","US_TRIGGER","US_ECHO","SERVO_PWM","TASK_10","TASK_100","RTOS_EVENT","RTOS_RESPONSE"}
PERIODIC={"TP01","TP04","TP05","TP06","TP14"}
def results(pid,result):
    s=result.shot
    legend='<div class="sim-legend">'+''.join(f'<span style="color:{COLORS[i%4]}">{e(k)}</span>' for i,k in enumerate(s.traces))+'</div>'
    body='<section><h2>Oscilloscope virtuel</h2>'+legend+graph(s)
    body+=f'<p class="student-muted">{len(s.time_axis)} échantillons du modèle · fenêtre {num(s.time_axis[-1]-s.time_axis[0])} s. Le tracé réduit préserve les extrema par intervalle ; CSV complet.</p></section>'
    digital={k:v for k,v in s.traces.items() if k in DIGITAL}
    if digital:
        body+='<section><h2>Analyseur logique (seuil 1,65 V)</h2>'+graph(Snapshot(s.time_s,digital,s.time_axis,{},s.state),True)+'</section>'
    body+='<section><h2>Valeurs du modèle</h2>'+fmt_table(("Grandeur","Valeur","Unité"),[(k,num(v),u) for k,(v,u) in s.measurements.items()])+'</section>'
    rows=[]
    for k,y in s.traces.items():
        a=np.asarray(y);finite=a[np.isfinite(a)]
        if not len(finite):continue
        m=measure(s.time_axis,a) if pid in PERIODIC and k in DIGITAL else None
        rows.append((k,num(finite.min()),num(finite.max()),num(finite.mean()),
                     num(m.frequency_hz) if m and m.frequency_hz is not None else "—",
                     num(m.duty_pct) if m and m.duty_pct is not None else "—",
                     f"{len(finite)}/{len(a)}"))
    body+='<section><h2>Mesures calculées sur les échantillons</h2>'+fmt_table(("Voie","Min (V)","Max (V)","Moy. (V)","Fréq. (Hz)","Duty (%)","Valides"),rows)
    body+='<p class="student-muted">Fréquence et duty uniquement sur signaux périodiques numériques avec transitions suffisantes. Valeurs non métrologiques.</p></section>'
    if result.bus:
        b=result.bus
        body+=f'<section><h2>Scénario : {e(b.status)} (modèle)</h2><p>{e(b.summary)}</p>'
        body+=fmt_table(b.headings,b.rows[:100])
        if len(b.rows)>100:body+=f'<p>100 lignes sur {len(b.rows)} affichées ; bilan calculé sur la campagne intégrale. CSV = traces affichées, pas les transactions.</p>'
        body+='</section>'
    return body

def attach_form(pid,csrf,result,targets):
    if not targets:
        return '<section><h2>Ajouter au carnet</h2><p>Créez un brouillon pour une séance affectée à ce TP avant de joindre une capture.</p><a href="/student/sessions">Mes séances</a></section>'
    hidden=''.join(f'<input type="hidden" name="{e(k)}" value="{e(v)}">' for k,v in result.config.items())
    return (f'<section><h2>Ajouter au carnet</h2><p>Recalcule et conserve les échantillons du scénario simulé dans le brouillon choisi. Aucun résultat physique.</p><form method="post" action="/student/sim/{pid}">'
            f'<input type="hidden" name="csrf" value="{e(csrf)}">'+hidden
            +_select("target","Carnet",[(f'{r["id"]}:{r["revision"]}',r["label"]) for r in targets],"")
            +'<button name="action" value="attach">Joindre cette capture simulée</button></form></section>')

def page(pid,csrf,result=None,error="",targets=()):
    p=profile_for(pid)
    f=result.config if result else defaults(pid)
    return (f'<nav class="student-nav"><a href="/">Tableau de bord</a><a href="/student/catalog">Catalogue des TP</a>'
            f'<a href="/student/tp/{pid}">Fiche TP</a></nav><section><h2>{e(pid)} — {e(p.title)}</h2>'
            '<p class="sim-warning">SIMULATION — DUT de référence modélisé. Aucun signal physique, aucun code étudiant exécuté.</p>'
            '<p>Une exécution calcule une capture indépendante, sans conserver d’état entre les essais.</p>'
            +(f'<p class="error" role="alert">{e(error)}</p>' if error else '')
            +form(pid,csrf,f)+('</section>')+
            ('<p class="sim-warning">Le générateur atteint les limites 0,2–3,0 V (écrêtage du modèle).</p>' if result and result.clipping else '')
            +(results(pid,result)+attach_form(pid,csrf,result,targets) if result else ''))

def export_csv(pid,result):
    s=result.shot
    out=io.StringIO(newline="")
    writer=csv.writer(out)
    writer.writerow(["source","version","profile","configuration_json","time_s",*s.traces])
    config=json.dumps(result.config,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    for i,t in enumerate(s.time_axis):
        writer.writerow([SOURCE,__version__,pid,config if i==0 else "",f"{float(t):.12g}",
            *(f"{float(v[i]):.12g}" if np.isfinite(v[i]) else "" for v in s.traces.values())])
    return out.getvalue().encode("utf-8")
