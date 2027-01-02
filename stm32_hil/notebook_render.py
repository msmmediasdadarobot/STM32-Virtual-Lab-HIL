"""Report graphics from stored evidence, with no external resource loading."""
import html
import json
from PySide6 import QtCore, QtGui
from .notebook_capture import plot_envelope
from .notebook import report_html

def graph(capture):
    width=900; plot_width=760; left=100
    times=capture["times"];traces=capture["traces"]
    height=42+150*len(traces)+32
    img=QtGui.QImage(width,height,QtGui.QImage.Format.Format_RGB32);img.fill(QtGui.QColor("white"))
    p=QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    p.setPen(QtGui.QColor("#243b53"));p.setFont(QtGui.QFont("Arial",13))
    p.drawText(15,24,"Chronogramme / oscilloscope — simulation de référence")
    for i,(name,values) in enumerate(traces.items()):
        top=42+i*150; bottom=top+110
        p.setFont(QtGui.QFont("Arial",10))
        p.setPen(QtGui.QColor("#243b53"));p.drawText(8,top+14,name);p.drawText(8,top+30,"Tension (V)")
        for v in (0,1.65,3.3):
            y=bottom-v/3.3*110
            p.setPen(QtGui.QColor("#d3dce5"));p.drawLine(left,round(y),left+plot_width,round(y))
            p.setPen(QtGui.QColor("#334155"));p.drawText(left-34,round(y)+4,f"{v:g}")
        p.setPen(QtGui.QPen(QtGui.QColor("#006e91"),1.4));prior=None
        def point(col,v):return QtCore.QPointF(left+col,bottom-v/3.3*110)
        for col,lo,hi,first,last,continuous in plot_envelope(times,values,plot_width):
            if lo is None:prior=None;continue
            p.drawLine(point(col,lo),point(col,hi))
            p.drawPoint(point(col,first))
            if prior is not None and continuous:
                p.drawLine(point(prior[0],prior[1]),point(col,first))
            prior=(col,last) if continuous else None
        p.setPen(QtGui.QColor("#334155"))
        for j in range(5):
            x=left+j*plot_width/4
            t=times[0]+j*(times[-1]-times[0])/4
            p.drawText(QtCore.QRectF(x-50,bottom+3,100,20),QtCore.Qt.AlignmentFlag.AlignCenter,f"{t:.6g}")
    p.drawText(left,height-7,"Temps (s) — enveloppe min/max par colonne, échantillons conservés")
    p.end()
    return img

def evidence_report(row,evidence,document):
    resources=[]
    def esc(v):return html.escape(str(v))
    def val(v):return "—" if v is None else f"{v:.6g}" if isinstance(v,(int,float)) else esc(v)
    def table(headers,rows):
        return '<table border="1" cellspacing="0" cellpadding="4" width="100%"><tr>'+''.join(f"<th>{esc(h)}</th>" for h in headers)+"</tr>"+''.join("<tr>"+''.join(f"<td>{val(v)}</td>" for v in r)+"</tr>" for r in rows)+"</table>"
    def image(img,item,maxw=650,maxh=480):
        url=QtCore.QUrl(f"evidence:{item['id']}")
        resources.append((url,img))
        ratio=min(maxw/img.width(),maxh/img.height(),1)
        return f'<p><img src="{url.toString()}" width="{int(img.width()*ratio)}" height="{int(img.height()*ratio)}"/></p>'
    body=report_html(row)+"<h2>Mesures et pièces justificatives</h2>"
    if not evidence:body+="<p>Aucune pièce jointe.</p>"
    for item in evidence:
        body+=f"<h3>{esc(item['title'])}</h3><p>Enregistré UTC : {esc(item['created_utc'])}</p>"
        if item["kind"]=="IMAGE":
            img=QtGui.QImage.fromData(item["payload"],"PNG")
            body+="<p>Image fournie par l'étudiant — origine non authentifiée.</p>"
            body+=image(img,item) if not img.isNull() else "<p>Image illisible.</p>"
            continue
        c=json.loads(item["payload"])
        body+=f"<p>SIMULATION DE RÉFÉRENCE · {len(c['times'])} échantillons par voie · fenêtre {c['times'][0]:.6g} à {c['times'][-1]:.6g} s. Aucune mesure physique.</p>"
        if c.get("execution"):
            meta=c["execution"];body+=f"<p>Exécution : {esc(meta['origin'])} · version {esc(meta['version'])} · {esc(meta['classification'])}</p>"
        if c["scenario"] is None:
            body+=f"<p>Consigne finale : {val(c['stimulus'][0])} {esc(c['stimulus'][1])} (peut différer de la consigne en début de fenêtre).</p>"
        body+=image(graph(c),item)
        body+="<h4>Mesures sur les échantillons de la fenêtre</h4>"
        body+=table(["Voie","Min (V)","Max (V)","Moy. (V)","RMS (V)","Fréq. (Hz)","Duty (%)"],[(k,m["min"],m["max"],m["mean"],m["rms"],m["frequency"],m["duty"]) for k,m in c["metrics"].items()])
        body+="<p>Les fréquences et rapports cycliques nécessitent des cycles détectables ; une voie incomplète n'est pas mesurée.</p>"
        body+="<h4>Indicateurs du modèle (fin de fenêtre ou scénario)</h4>"+table(["Grandeur","Valeur","Unité"],[(k,*v) for k,v in c["measurements"].items()])
        body+=f"<p>Critères de référence : {esc(c['expected'])}</p>"
        if c["comparisons"]:
            body+="<h4>Comparaison descriptive avec la référence</h4>"+table(["Grandeur","Cible","Mesure","Écart signé","Unité"],[(q["label"],q["target"],q["observed"],q["error"],q["unit"]) for q in c["comparisons"]])
        else:body+="<p>Pas de comparaison numérique automatique applicable à cette fenêtre.</p>"
        if c["scenario"]:
            s=c["scenario"];body+=f"<p>Scénario du modèle : {esc(s['status'])} — {esc(s['summary'])}</p>"
            # The full scenario table remains in the stored capture and can be exported as CSV.
            body+=table(s["headings"],s["rows"][:20])
            if len(s["rows"])>20:body+=f"<p>Extrait de 20 lignes sur {len(s['rows'])} ; tableau complet exportable en CSV.</p>"
    document.setHtml(body)
    for url,img in resources:
        document.addResource(QtGui.QTextDocument.ResourceType.ImageResource,url,img)
    document.markContentsDirty(0,document.characterCount())
    return body
