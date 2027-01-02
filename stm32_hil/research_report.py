"""Aggregate-only report shared by CLI, Desktop and loopback Web."""
from html import escape
from pathlib import Path
import csv
import json
from io import StringIO
from .research_schema import validate_aggregate
from .research_figures import figure_svg

def table_rows(result):
    validate_aggregate(result)
    if result["study"]=="metrologie":
        return ["Grandeur","Unité","N","Biais","RMSE","Erreur relative max (%)","N relatif","Hors seuil","Incomplets","Sans instrument","Sans preuve"],[
            [key,m["unit"],m["n"],m["bias"],m["rmse"],m["max_relative_percent"],m["relative_n"],m["n_above_threshold"],m["incomplete"],m["missing_instrument"],m["missing_proof"]] for key,m in result["metrics"].items()]
    return ["Analyse","Effet (points ; interaction : points/point)","IC bas","IC haut","p","N"],[
        [key,m["effect"],*m["ci95"],m["p"],m["n"]] for key in ("post","retention","arbitrated","interaction") for m in [result[key]]]

def html_report(result):
    headers,rows=table_rows(result)
    def fmt(v):return escape(f"{v:.6g}" if isinstance(v,float) else str(v))
    def render_table(headers,rows):
        return "<table><thead><tr>"+"".join(f"<th>{fmt(x)}</th>" for x in headers)+"</tr></thead><tbody>"+"".join("<tr>"+"".join(f"<td>{fmt(x)}</td>" for x in row)+"</tr>" for row in rows)+"</tbody></table>"
    names={"Frequence":"Fréquence","Rapport_cyclique":"Rapport cyclique","Tension_DC":"Tension DC","Amplitude":"Amplitude","Periode":"Période","Impulsion":"Impulsion"}
    extra=""
    if result["study"]=="metrologie":
        table=render_table(headers[:6],[[names[r[0]],*r[1:6]] for r in rows])
        scale=max(result["threshold_percent"],*(m["max_relative_percent"] or 0 for m in result["metrics"].values()))
        chart="<table><tbody>"+"".join(f'<tr><td>{escape(names[k])}</td><td><meter min="0" max="{scale}" value="{m["max_relative_percent"] or 0}"></meter></td><td>{fmt(m["max_relative_percent"])} %</td></tr>' for k,m in result["metrics"].items())+"</tbody></table>"
        note=result["note"]
        extra=f'<p>Seuil indicatif : {fmt(result["threshold_percent"])} % · Conformité globale : {fmt(result["conformity"])}</p><h2>Traçabilité des mesures</h2>'+render_table([headers[0],*headers[6:]],[[names[r[0]],*r[6:]] for r in rows])
    else:
        labels={"post":"Post-test","retention":"Rétention J+21","arbitrated":"Après arbitrage","interaction":"Interaction"}
        table=render_table(["Analyse","Effet","IC bas","IC haut","p","N"],[[labels[r[0]],*r[1:]] for r in rows])
        chart="<table><tbody>"+"".join(f'<tr><td>{escape(g)} · {name}</td><td><meter min="0" max="100" value="{val}"></meter></td><td>{val:.2f}/100</td></tr>' for g,m in result["groups"].items() for name,val in [("Pré",m["pre_mean"]),("Post",m["post_mean"]),("J+21",m["retention_mean"])])+"</tbody></table>"
        note=result["source_note"]
        icc=result["icc"];kappa=result["kappa"];cvi=result["content_validity"];pilot=result["pilot"]
        ci=" ; ".join(f"{val:.4f}" for val in icc["ci95_bootstrap_clusters"])
        extra=f'<p>Effets exprimés en points, interaction en points par point de prétest.</p><h2>Validité et concordance</h2><p>ICC(A,1) : {fmt(icc["estimate"])} ; IC bootstrap : [{ci}] ; n = {icc["n"]}.</p><p>Kappa : {fmt(kappa.get("estimate"))} · {fmt(kappa["raison"])}</p><p>S-CVI/Ave : {fmt(cvi["s_cvi_ave"])} ; pilote : n = {pilot["n"]} · score moyen {fmt(pilot["mean_score"])}/100.</p>'
    proof = "<p>SHA-256 de la source synthétique de référence : "+fmt(result["synthetic_reference_sha256"])+"</p>" if "synthetic_reference_sha256" in result else ""
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>NucleoLab · Recherche</title><style>body{{font:16px system-ui;background:#edf2f5;color:#172d3d;margin:0}}main{{max-width:1000px;margin:auto;padding:30px}}section{{overflow:auto;background:white;padding:24px;margin:18px 0;border-radius:12px}}table{{width:100%;border-collapse:collapse}}td,th{{padding:8px;border-bottom:1px solid #d9e0e4;text-align:left}}.barrow{{display:grid;grid-template-columns: 1fr 2fr 100px;gap:12px;margin:10px 0;align-items:center}}meter{{width:100%;height:25px}}small{{overflow-wrap:anywhere}}</style><main><h1>Recherche scientifique · {"Métrologie" if result["study"]=="metrologie" else "Pédagogie"}</h1><p>{fmt(result["source_kind"])} · {fmt(result["result_kind"])}</p><p>{fmt(note)}</p>{proof}<section><h2>Résultats agrégés</h2>{table}{extra}</section><section><h2>Comparaison descriptive</h2>{chart}</section><small>SHA-256 : {fmt(result["sha256"])} · {fmt(result["analysis_utc"])}</small></main></html>"""

def export_pack(result,destination):
    validate_aggregate(result)
    p=Path(destination);p.mkdir(parents=True,exist_ok=True)
    buf=StringIO(newline="")
    headers,rows=table_rows(result)
    w=csv.writer(buf);w.writerow(headers);w.writerows(rows)
    payload={"resultats_agreges.json":json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),
             "rapport.html":html_report(result),"tableau.csv":buf.getvalue(),"figure.svg":figure_svg(result)}
    if any((p/name).exists() or (p/name).is_symlink() for name in payload):
        raise FileExistsError("Pack déjà présent : choisir un nouveau dossier")
    created=[]
    try:
        for name,content in payload.items():
            target=p/name
            with target.open("x",encoding="utf-8",newline="") as f:
                created.append(target);f.write(content)
    except Exception:
        for target in created:target.unlink(missing_ok=True)
        raise
    return p
