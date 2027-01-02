"""Offline scientific analysis: source provenance, independent calculations, aggregate-only results."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json
import sqlite3
from io import BytesIO
from zipfile import ZipFile
from .research_schema import validate_aggregate
import numpy as np
from scipy.stats import t

RUBRIC = {
 "Câblage et sécurité": {"Brochage":5,"Tensions et masse":5,"Qualité et sécurité":5},
 "Configuration et code":{"Périphériques":8,"Programme":8,"Justification":4},
 "Fonctionnement mesuré":{"Fonctionnalités":10,"Valeurs et tolérances":10,"Preuves":5},
 "Diagnostic":{"Hypothèses":5,"Tests":5,"Localisation":5,"Correction":5,"Retest":5},
 "Interprétation et transfert":{"Mesures":5,"Justification scientifique":5,"Adaptation":5},
}
METRO_SHEETS = {"Frequence":"Hz","Rapport_cyclique":"points de %","Tension_DC":"V","Amplitude":"Vpp","Periode":"µs","Impulsion":"µs"}

def _office_bytes(path):
    with Path(path).open("rb") as f:
        data=f.read(32*1024*1024+1)
    if len(data)>32*1024*1024:raise ValueError("Document trop volumineux")
    with ZipFile(BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist())>128*1024*1024 or len(z.infolist())>4096:
            raise ValueError("Archive Office trop volumineuse")
    return data

def source(data):
    return {"sha256":sha256(data).hexdigest(),
            "analysis_utc":datetime.now(timezone.utc).isoformat(),
            "result_kind":"reproduced_calculation"}

def numeric(value):
    if isinstance(value,(bool,np.bool_)):raise ValueError("Valeur booléenne interdite")
    result=float(value)
    if not np.isfinite(result): raise ValueError("Valeur non finie")
    return result

def score(value,maximum=100):
    value=numeric(value)
    if not 0<=value<=maximum: raise ValueError("Score hors barème")
    return value

def diagnostic_level(value):
    value=score(value,25)
    if value!=int(value): raise ValueError("Niveau diagnostic : score entier requis")
    return sum(value>=x for x in (7,13,20))

def arbitration(a,b,level_a,level_b,*,consensus=None,third=None):
    a,b=score(a),score(b)
    if any(type(x) is not int or x not in range(4) for x in (level_a,level_b)): raise ValueError("Niveau invalide")
    gap=abs(a-b)
    if gap>10 or abs(level_a-level_b)>=2:
        return {"rule":"third","score":None if third is None else float(np.median([a,b,score(third)]))}
    if gap>5:
        return {"rule":"consensus","score":None if consensus is None else score(consensus)}
    return {"rule":"mean","score":(a+b)/2}

def icc_absolute(pairs):
    a=np.asarray(pairs,dtype=float)
    if a.ndim!=2 or min(a.shape)<2 or not np.isfinite(a).all(): raise ValueError("Matrice ICC invalide")
    n,k=a.shape
    grand=a.mean()
    msr=k*np.sum((a.mean(1)-grand)**2)/(n-1)
    msc=n*np.sum((a.mean(0)-grand)**2)/(k-1)
    mse=np.sum((a-a.mean(1)[:,None]-a.mean(0)[None,:]+grand)**2)/((n-1)*(k-1))
    den=msr+(k-1)*mse+k*(msc-mse)/n
    return None if den==0 else float((msr-mse)/den)

def weighted_kappa(matrix):
    m=np.asarray(matrix,dtype=float)
    if m.shape!=(4,4) or (m<0).any() or not np.isfinite(m).all() or m.sum()==0: raise ValueError("Matrice kappa invalide")
    p=m/m.sum()
    w=1-np.abs(np.arange(4)[:,None]-np.arange(4)[None,:])/3
    po=(p*w).sum()
    pe=(np.outer(p.sum(1),p.sum(0))*w).sum()
    return None if np.isclose(pe,1) else float((po-pe)/(1-pe))

def ancova(y,pre,group,clusters,interaction=False):
    y,pre,group=np.asarray(y,float),np.asarray(pre,float),np.asarray(group,float)
    columns=[np.ones(len(y)),group,pre-50]
    if interaction: columns.append(group*(pre-50))
    x=np.column_stack(columns)
    n,k=x.shape
    if np.linalg.matrix_rank(x)!=k: raise ValueError("Modèle non identifiable")
    labels=np.unique(clusters); g=len(labels)
    if g<2 or n<=k: raise ValueError("Effectif insuffisant")
    inv=np.linalg.inv(x.T@x); beta=inv@x.T@y; residual=y-x@beta
    meat=np.zeros((k,k))
    for label in labels:
        mask=np.asarray(clusters)==label
        z=x[mask].T@residual[mask]; meat+=np.outer(z,z)
    cov=inv@meat@inv*(g/(g-1))*((n-1)/(n-k))
    i=3 if interaction else 1
    se=float(np.sqrt(max(0,cov[i,i]))); b=float(beta[i]); df=g-1
    if se==0: raise ValueError("Erreur standard nulle")
    crit=t.ppf(.975,df)
    return {"effect":b,"se":se,"ci95":[float(b-crit*se),float(b+crit*se)],"p":float(2*t.sf(abs(b/se),df)),
            "n":n,"clusters":g,"df":df,"method":"OLS, cluster CR1 by binôme, Student G-1"}

def _read_tables(data):
    from docx import Document
    doc=Document(BytesIO(data))
    text=" ".join(p.text.casefold() for p in doc.paragraphs)
    marked=any(marker in text for marker in ("données fictives","données générées informatiquement"))
    tables=[[[c.text.strip() for c in row.cells] for row in table.rows] for table in doc.tables]
    return marked,tables

ANNEX_HEADER=["ID","Bin.","Pré","Câb.","Code","Fonct.","Diag.","Trans.","Post","Rét.","Min","Succ.","Aides","Err.","Gain","Arb."]
DOUBLE_HEADER=["Étudiant","Correcteur A","Correcteur B","Écart absolu"]
EXPERT_HEADER=["Dimension","Expert 1","Expert 2","Expert 3","I-CVI"]
PILOT_HEADER=["Étudiant","Note /100","Temps (min)","Tâche réussie","Consignes claires"]

def _matching(tables,header):
    return [t for t in tables if t and t[0]==header]

def _tables(data,reference_data=None):
    marked,tables=_read_tables(data)
    if marked:
        return tables,None
    if reference_data is None:
        raise ValueError("Provenance synthétique non attestée : fournir la version source explicite")
    reference_marked,previous=_read_tables(reference_data)
    if not reference_marked:
        raise ValueError("La version de référence doit déclarer la provenance synthétique")
    # Compare all data used by the calculation, not just summaries or sample size.
    for header,count in ((ANNEX_HEADER,2),(DOUBLE_HEADER,1),(EXPERT_HEADER,1)):
        current=_matching(tables,header);old=_matching(previous,header)
        if len(current)!=count or current!=old:
            raise ValueError("Les données calculées ne correspondent pas à la source synthétique")
    current=_matching(tables,PILOT_HEADER);old=_matching(previous,PILOT_HEADER)
    if len(current)!=1 or len(old)!=1 or len(current[0])!=len(old[0]):
        raise ValueError("Pilote non concordant")
    # Some DOCX versions use non-text glyphs; only restore missing binary values
    # from the content comparison, never infer from totals.
    for row,prior in zip(current[0][1:],old[0][1:]):
        if len(row)!=5 or len(prior)!=5 or row[:3]!=prior[:3] or any(v not in ("Oui","Non") for v in prior[3:]) or any(v not in ("",p) for v,p in zip(row[3:],prior[3:])):
            raise ValueError("Pilote non concordant")
        row[3:]=prior[3:]
    return tables,sha256(reference_data).hexdigest()

def pedagogy(path,kappa_matrix=None,*,synthetic_reference=None):
    data=_office_bytes(path)
    tables,proof=_tables(data,_office_bytes(synthetic_reference) if synthetic_reference else None)
    # Fixed, validated headers rather than silently accepting a differently formatted document.
    header=ANNEX_HEADER
    annex=[table for table in tables if table[0]==header]
    if len(annex)!=2: raise ValueError("Deux annexes individuelles attendues")
    rows=[r for table in annex for r in table[1:]]
    ids=[r[0] for r in rows]; clusters=[r[1] for r in rows]
    if any(len(r)!=16 for r in rows):raise ValueError("Annexe mal formée")
    if len(rows)!=60 or len(set(ids))!=60 or any(i[:1] not in ("C","H") or c[:1]!=i[:1] for i,c in zip(ids,clusters)):
        raise ValueError("Identifiants, groupes ou effectif inattendus")
    a=np.array([[numeric(v) for v in r[2:]] for r in rows])
    group=np.array([i.startswith("H") for i in ids],int)
    if group.sum()!=30 or len(set(clusters))!=30 or any(clusters.count(c)!=2 for c in set(clusters)): raise ValueError("Structure des binômes inattendue")
    bounds=[100,15,20,25,25,15,100,100,60,1]
    if any(np.any((a[:,j]<0)|(a[:,j]>bound)) for j,bound in enumerate(bounds)) or (a[:,10:12]<0).any() or ((a[:,13]<0)|(a[:,13]>100)).any(): raise ValueError("Données hors domaine")
    if not np.allclose(a[:,1:6].sum(1),a[:,6]) or not np.allclose(a[:,6]-a[:,0],a[:,12]): raise ValueError("Incohérence des scores ou gains")
    if not np.isin(a[:,9],[0,1]).all() or not np.all(a[a[:,9]==0,8]==60): raise ValueError("Censure incohérente")
    double=next((table for table in tables if table[0]==["Étudiant","Correcteur A","Correcteur B","Écart absolu"]),None)
    if double is None: raise ValueError("Double correction absente")
    pairs=[]; pair_clusters=[]
    for r in double[1:]:
        j=ids.index(r[0]); v,w=score(r[1]),score(r[2])
        if v!=a[j,6] or abs(v-w)!=numeric(r[3]): raise ValueError("Incohérence double correction")
        pairs.append([v,w]); pair_clusters.append(clusters[j])
    if len(pairs)!=18 or len(set(r[0] for r in double[1:]))!=18: raise ValueError("18 doubles corrections attendues")
    pairs=np.asarray(pairs)
    rng=np.random.default_rng(4762026)
    keys=np.unique(pair_clusters); boot=[]
    for _ in range(5000):
        idx=np.concatenate([np.flatnonzero(np.asarray(pair_clusters)==c) for c in rng.choice(keys,len(keys),replace=True)])
        if len(idx)<2: continue
        v=icc_absolute(pairs[idx])
        if v is not None:boot.append(v)
    summary={}
    for g,name in [(0,"conventionnel"),(1,"hil")]:
        z=a[group==g]
        summary[name]={"n":len(z),"pre_mean":float(z[:,0].mean()),"post_mean":float(z[:,6].mean()),"retention_mean":float(z[:,7].mean()),
          "pre_sd":float(z[:,0].std(ddof=1)),"post_sd":float(z[:,6].std(ddof=1)),"retention_sd":float(z[:,7].std(ddof=1)),
          "gain_mean":float(z[:,12].mean()),"time_mean":float(z[:,8].mean()),"successes":int(z[:,9].sum()),
          "aids_mean":float(z[:,10].mean()),"errors_mean":float(z[:,11].mean()),"competence_means":z[:,1:6].mean(0).tolist()}
    kappa={"statut":"non_reproduit","raison":"Scores diagnostic individuels de B absents ; matrice agrégée de la figure 8 disponible séparément."}
    if kappa_matrix is not None:
        m=np.asarray(kappa_matrix)
        levels=[diagnostic_level(a[ids.index(r[0]),4]) for r in double[1:]]
        if m.shape!=(4,4) or not np.equal(m,np.floor(m)).all() or not np.array_equal(m.sum(1),np.bincount(levels,minlength=4)):
            raise ValueError("Matrice kappa incompatible avec marges A")
        kappa={"statut":"recalcule_sur_matrice_agregee_transcrite","estimate":weighted_kappa(m),"matrix":m.tolist(),"exact_agreement":float(np.trace(m)/m.sum()),"ci95":None,"raison":"Scores B individuels absents ; bootstrap par binômes non reproductible."}
    expert=next(t for t in tables if t[0]==["Dimension","Expert 1","Expert 2","Expert 3","I-CVI"])
    cvi=[sum(numeric(v)>=3 for v in row[1:4])/3 for row in expert[1:]]
    pilot=next(t for t in tables if t[0]==["Étudiant","Note /100","Temps (min)","Tâche réussie","Consignes claires"])
    pilot_rows=pilot[1:]
    if any(v not in ("Oui","Non") for row in pilot_rows for v in row[3:5]):raise ValueError("Réponses binaires du pilote manquantes")
    from .research_schema import PED_NOTE, PED_NOTE_PAIRED
    provenance={"synthetic_reference_sha256":proof} if proof else {}
    return validate_aggregate({**source(data),**provenance,"study":"pedagogie","source_kind":"synthetic_test","source_note":PED_NOTE_PAIRED if proof else PED_NOTE,
            "historical_version":None,"groups":summary,"post":ancova(a[:,6],a[:,0],group,clusters),
            "retention":ancova(a[:,7],a[:,0],group,clusters),"arbitrated":ancova(a[:,13],a[:,0],group,clusters),
            "interaction":ancova(a[:,6],a[:,0],group,clusters,True),
            "icc":{"estimate":icc_absolute(pairs),"ci95_bootstrap_clusters":np.quantile(boot,[.025,.975]).tolist(),"seed":4762026,"valid_replicates":len(boot),"n":len(pairs)},
            "kappa":kappa,"content_validity":{"i_cvi":cvi,"s_cvi_ave":float(np.mean(cvi))},
            "pilot":{"n":len(pilot_rows),"mean_score":float(np.mean([numeric(r[1]) for r in pilot_rows])),"mean_time":float(np.mean([numeric(r[2]) for r in pilot_rows])),"successes":sum(r[3]=="Oui" for r in pilot_rows),"clear":sum(r[4]=="Oui" for r in pilot_rows)},
            "arbitration_source":"Annexe Arb. ; pas de reconstitution des notes B par dimension."})

def metrology(path,*,source_kind="historical_reported_measurements"):
    from openpyxl import load_workbook
    data=_office_bytes(path)
    w=load_workbook(BytesIO(data),read_only=True,data_only=True)
    try:
        threshold=.005
        # Find threshold by label rather than relying on column positions.
        for row in w["Campagne"].values:
            if str(row[0]).startswith("Seuil indicatif"): threshold=numeric(row[1])
        if not 0<threshold<=1:raise ValueError("Seuil relatif invalide")
        metrics={}
        for sheet,unit in METRO_SHEETS.items():
            references=[]; measured=[]; unc=[]; incomplete=0; no_instrument=0; no_proof=0
            for row in w[sheet].iter_rows(min_row=5,values_only=True):
                if row[2] is None and row[3] is None: continue
                if row[2] is None or row[3] is None: incomplete+=1; continue
                references.append(numeric(row[2])); measured.append(numeric(row[3]))
                u=None if row[7] is None else numeric(row[7])
                if u is not None and u<0:raise ValueError("Incertitude négative")
                unc.append(u)
                no_instrument+=not bool(row[8]); no_proof+=not bool(row[9])
            ref=np.asarray(references,float); err=np.asarray(measured,float)-ref
            rel=np.abs(err[ref!=0]/ref[ref!=0])
            metrics[sheet]={"unit":unit,"n":len(ref),"bias":float(err.mean()) if len(err) else None,
                "rmse":float(np.sqrt(np.mean(err**2))) if len(err) else None,
                "max_relative_percent":float(rel.max()*100) if len(rel) else None,
                "relative_n":len(rel),"n_above_threshold":int(np.count_nonzero(rel>threshold)),
                "incomplete":incomplete,"missing_instrument":no_instrument,"missing_proof":no_proof,
                "reported_uncertainty_n":sum(x is not None for x in unc)}
        if not any(m["n"] for m in metrics.values()):raise ValueError("Aucune mesure complète")
        return validate_aggregate({**source(data),"study":"metrologie","source_kind":source_kind,"historical_version":None,
                "threshold_percent":threshold*100,"metrics":metrics,"conformity":"INDETERMINATE",
                "note":"Écart relatif observé seulement ; traçabilité, étalonnage et incertitude combinée non établis."})
    finally:w.close()

def register(path,result):
    """Persist only schema-validated aggregates; return stable integer ID."""
    validate_aggregate(result)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        _schema(db)
        comparable={k:v for k,v in result.items() if k!="analysis_utc"}
        for id_,raw in db.execute("SELECT id,result FROM research_runs WHERE study=? AND source_hash=?",(result["study"],result["sha256"])):
            old=_decode(raw)
            if {k:v for k,v in old.items() if k!="analysis_utc"}==comparable:return id_
        return db.execute("INSERT INTO research_runs(study,source_hash,result) VALUES (?,?,?)",(result["study"],result["sha256"],json.dumps(result,ensure_ascii=False,allow_nan=False))).lastrowid

def _schema(db):
    db.execute("CREATE TABLE IF NOT EXISTS research_runs (id INTEGER PRIMARY KEY, study TEXT, source_hash TEXT, result TEXT NOT NULL)")

def _decode(raw):
    try:return validate_aggregate(json.loads(raw))
    except (ValueError,TypeError,KeyError):raise ValueError("Registre scientifique : agrégat invalide") from None

def list_entries(path):
    path=Path(path)
    if not path.exists():return []
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_runs'").fetchone():return []
        return [(id_,_decode(raw)) for id_,raw in db.execute("SELECT id,result FROM research_runs ORDER BY id DESC")]

def list_runs(path):
    return [r for _,r in list_entries(path)]

class ResearchAccess:
    """Application role boundary for the Desktop; CLI remains OS-owner local."""
    def __init__(self,path,auth,token):
        self.path,self.auth,self.token=path,auth,token
        self.check()
    def check(self):
        self.auth.teacher(self.token)
    def runs(self):
        self.check()
        return list_runs(self.path)
    def import_source(self,fn,path,**kwargs):
        self.check()
        if fn not in (metrology,pedagogy):raise ValueError("Import inconnu")
        result=fn(path,**kwargs)
        self.check()
        return register(self.path,result)
    def export(self,result,destination):
        self.check()
        from .research_report import export_pack
        return export_pack(result,destination)
