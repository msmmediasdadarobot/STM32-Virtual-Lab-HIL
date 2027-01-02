"""Standalone vector figures from validated aggregate data; no individual rows."""
from html import escape
from .research_schema import validate_aggregate

def figure_svg(r):
    validate_aggregate(r)
    w,h=960,500
    def txt(x,y,value,size=16,**kwargs):
        attrs={"font-size":size,**kwargs}
        return f'<text x="{x:.2f}" y="{y:.2f}" '+ " ".join(f'{k}="{escape(str(v))}"' for k,v in attrs.items())+f'>{escape(str(value))}</text>'
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Arial,sans-serif" fill="#183047"><rect width="960" height="500" fill="white"/>']
    if r["study"]=="metrologie":
        parts.append(txt(28,38,"Écart relatif maximal par grandeur",24,**{"font-weight":"bold"}))
        labels=["Fréquence","Rapport cyclique","Tension DC","Amplitude","Période","Impulsion"]
        data=list(r["metrics"].values());threshold=r["threshold_percent"]
        top=max(threshold,*(m["max_relative_percent"] or 0 for m in data))*1.1
        left,right=255,810
        scale=lambda value:left+(right-left)*value/top
        for i,(label,m) in enumerate(zip(labels,data)):
            y=90+i*49;v=m["max_relative_percent"]
            parts.append(txt(28,y+18,label))
            if v is None:parts.append(txt(left,y+18,"Non disponible"));continue
            parts.append(f'<rect x="{left}" y="{y}" width="{scale(v)-left:.2f}" height="25" fill="#24758b"/>')
            parts.append(txt(830,y+18,f"{v:.3f} %"))
        x=scale(threshold)
        parts.append(f'<line x1="{x:.2f}" x2="{x:.2f}" y1="73" y2="382" stroke="#9e4626" stroke-width="2" stroke-dasharray="5 5"/>')
        parts.append(txt(x,403,f"Seuil indicatif : {threshold:g} %",14,**{"text-anchor":"middle"}))
        parts.append(txt(28,435,"Conformité : INDETERMINATE — traçabilité et incertitude non établies.",15))
        parts.append(txt(28,460,"Source : "+r["source_kind"]+" ; "+r["result_kind"],13))
    else:
        parts.append(txt(28,38,"Effets ajustés sur les scores (/100)",24,**{"font-weight":"bold"}))
        parts.append(txt(28,64,"Données synthétiques ; ni efficacité réelle ni résultat de la version actuelle.",15))
        data=[("Post-test",r["post"]),("Rétention J+21",r["retention"]),("Après arbitrage",r["arbitrated"])]
        lo=min(0,*(m["ci95"][0] for _,m in data));hi=max(0,*(m["ci95"][1] for _,m in data))
        span=hi-lo or 1;lo-=.1*span;hi+=.1*span
        left,right=255,780
        scale=lambda v:left+(right-left)*(v-lo)/(hi-lo)
        parts.append(f'<line x1="{scale(0):.2f}" x2="{scale(0):.2f}" y1="100" y2="365" stroke="#9e4626" stroke-dasharray="5 5"/>')
        for i,(label,m) in enumerate(data):
            y=135+100*i;a,b=m["ci95"];x=scale(m["effect"])
            parts.append(txt(28,y+5,label))
            parts.append(f'<line x1="{scale(a):.2f}" x2="{scale(b):.2f}" y1="{y}" y2="{y}" stroke="#24758b" stroke-width="4"/><circle cx="{x:.2f}" cy="{y}" r="7" fill="#24758b"/>')
            parts.append(txt(800,y+5,f"{m['effect']:+.2f}",15))
            parts.append(txt(800,y+25,f"[{a:.2f} ; {b:.2f}]",13))
        for frac in (0,.25,.5,.75,1):
            value=lo+(hi-lo)*frac;x=scale(value)
            parts.append(f'<line x1="{x:.2f}" x2="{x:.2f}" y1="366" y2="373" stroke="#183047"/>')
            parts.append(txt(x,390,f"{value:.1f}",12,**{"text-anchor":"middle"}))
        parts.append(txt(28,408,"Point : effet ajusté ; segment : IC 95 % (CR1 par binôme, Student G−1).",15))
        parts.append(txt(28,435,"N = 60 ; 30 binômes ; analyse de rétention exploratoire.",15))
        parts.append(txt(28,460,"Source : synthetic_test ; reproduced_calculation.",13))
    parts.append("</svg>")
    return "".join(parts)
