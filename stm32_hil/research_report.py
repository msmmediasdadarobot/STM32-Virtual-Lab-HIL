"""Aggregate-only report shared by CLI, Desktop and loopback Web."""
from html import escape
from pathlib import Path
import csv
import json

def table_rows(result):
    if result["study"]=="metrologie":
        return ["Grandeur","Unité","N","Biais","RMSE","Erreur relative max (%)"],[
            [key,m["unit"],m["n"],m["bias"],m["rmse"],m["max_relative_percent"]] for key,m in result["metrics"].items()]
    return ["Analyse","Effet (points)","IC bas","IC haut","p","N"],[
        [key,m["effect"],*m["ci95"],m["p"],m["n"]] for key in ("post","retention","arbitrated","interaction") for m in [result[key]]]

def html_report(result):
    headers,rows=table_rows(result)
    def fmt(v):return escape(f"{v:.6g}" if isinstance(v,float) else str(v))
    table="<table><thead><tr>"+ "".join(f"<th>{fmt(x)}</th>" for x in headers)+"</tr></thead><tbody>"+ "".join("<tr>"+"".join(f"<td>{fmt(x)}</td>" for x in row)+"</tr>" for row in rows)+"</tbody></table>"
    if result["study"]=="metrologie":
        chart="".join(f'<div class="barrow"><span>{escape(k)}</span><meter min="0" max="{max(result["threshold_percent"],m["max_relative_percent"] or 0)}" value="{m["max_relative_percent"] or 0}"></meter><b>{fmt(m["max_relative_percent"])} %</b></div>' for k,m in result["metrics"].items())
        note=result["note"]
    else:
        chart="".join(f'<div class="barrow"><span>{escape(g)} · {name}</span><meter min="0" max="100" value="{val}"></meter><b>{val:.2f}/100</b></div>' for g,m in result["groups"].items() for name,val in [("Pré",m["pre_mean"]),("Post",m["post_mean"]),("J+21",m["retention_mean"])])
        note=result["source_note"]
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>NucleoLab · Recherche</title><style>body{{font:16px system-ui;background:#edf2f5;color:#172d3d;margin:0}}main{{max-width:1000px;margin:auto;padding:30px}}section{{background:white;padding:24px;margin:18px 0;border-radius:12px}}table{{width:100%;border-collapse:collapse}}td,th{{padding:12px;border-bottom:1px solid #d9e0e4;text-align:left}}.barrow{{display:grid;grid-template-columns: 1fr 2fr 100px;gap:12px;margin:10px 0;align-items:center}}meter{{width:100%;height:25px}}small{{overflow-wrap:anywhere}}</style><main><h1>Recherche scientifique · {fmt(result["study"])}</h1><p>{fmt(result["source_kind"])} · {fmt(result["result_kind"])}</p><section><h2>Résultats agrégés</h2>{table}</section><section><h2>Comparaison descriptive</h2>{chart}<p>{fmt(note)}</p></section><small>SHA-256 : {fmt(result["sha256"])} · {fmt(result["analysis_utc"])}</small></main></html>"""

def export_pack(result,destination):
    p=Path(destination);p.mkdir(parents=True,exist_ok=True)
    (p/"resultats_agreges.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    (p/"rapport.html").write_text(html_report(result),encoding="utf-8")
    headers,rows=table_rows(result)
    with (p/"tableau.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)
