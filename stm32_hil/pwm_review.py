"""Read-only GUI for an already evaluated PWM campaign."""
from pathlib import Path
from PySide6 import QtWidgets
import pyqtgraph as pg
from .assessment_widgets import table, title_label, filterable_table, COLORS
from .pwm_assessment import save

class PWMReview(QtWidgets.QDialog):
    def __init__(self,result,parent=None,source_path=None):
        super().__init__(parent)
        self.result=result
        self.source_path=Path(source_path).resolve() if source_path else None
        self.setWindowTitle("Évaluation PWM — campagne importée")
        self.resize(1000,680)
        layout=QtWidgets.QVBoxLayout(self)
        layout.addWidget(title_label(result))
        info=QtWidgets.QLabel(f"Incertitude déclarée ±{result['edge_uncertainty_us']:g} µs par front · "
                              f"minimum {result['criteria']['min_complete_cycles']} cycles complets par consigne")
        info.setWordWrap(True);layout.addWidget(info)
        tabs=QtWidgets.QTabWidget();layout.addWidget(tabs,1)
        rows=[]; cycle_rows=[]
        graph=pg.PlotWidget(background="#101820")
        graph.setLabel("bottom","Consigne",units=result["criteria"]["reference_unit"])
        unit="%" if result["profile"]=="TP06" else "µs"
        scale=1 if unit=="%" else .001
        graph.setLabel("left","Rapport cyclique" if unit=="%" else "Durée haute",units="%" if unit=="%" else "ms")
        graph.getAxis("left").enableAutoSIPrefix(False)
        graph.showGrid(x=True,y=True,alpha=.2);graph.addLegend()
        refs=[];targets=[];lower=[];upper=[];points={k:([],[]) for k in COLORS}
        for s in sorted(result["scenarios"],key=lambda s:s["reference"]):
            cycles=[c for c in s["cycles"] if "frequency_hz_nominal" in c]
            freq=[c["frequency_hz_nominal"] for c in cycles]
            vals=[c[s["quantity"]] for c in cycles]
            def span(v):
                if not v:return "—"
                return f"{min(v):.3f}" if min(v)==max(v) else f"{min(v):.3f} – {max(v):.3f}"
            rows.append([f"{s['reference']:g}",s["complete_cycles"],span(freq),
                         f"{s['target']:.3f}",span(vals),s["status"]])
            refs.append(s["reference"]);targets.append(s["target"]*scale)
            lower.append(s["allowed"][0]*scale);upper.append(s["allowed"][1]*scale)
            for c in cycles:
                points[c["status"]][0].append(s["reference"])
                points[c["status"]][1].append(c[s["quantity"]]*scale)
            for c in s["cycles"]:
                fmt=lambda k: f"{c[k]:.3f}" if k in c else "—"
                cycle_rows.append([s["reference"],c["index"],fmt("frequency_hz_nominal"),fmt("high_us"),fmt("duty_pct"),c["status"]])
        self.table=table(["Consigne","Cycles","Fréq. min–max (Hz)",f"Cible ({unit})",f"Mesure min–max ({unit})","Verdict"],rows)
        tabs.addTab(self.table,"Synthèse")
        graph.plot(refs,targets,pen=pg.mkPen("#e9bc63",width=2),symbol="o",name="Cible")
        lo=graph.plot(refs,lower,pen=pg.mkPen("#806b40"))
        hi=graph.plot(refs,upper,pen=pg.mkPen("#806b40"))
        graph.addItem(pg.FillBetweenItem(lo,hi,brush=(233,188,99,35)))
        for status,(xs,ys) in points.items():
            if xs:graph.plot(xs,ys,pen=None,symbol="o",symbolBrush=COLORS[status],name=status)
        tabs.addTab(graph,"Comparaison")
        tabs.addTab(filterable_table(["Consigne","Cycle","Fréq. (Hz)","Durée haute (µs)","Duty (%)","Verdict"],cycle_rows),"Cycles")
        detail=QtWidgets.QLabel("Consignes manquantes : "+(", ".join(map(str,result["missing_references"])) or "aucune"))
        detail.setWordWrap(True);layout.addWidget(detail)
        note=QtWidgets.QLabel(result["limitation"])
        note.setWordWrap(True);layout.addWidget(note)
        self.feedback=QtWidgets.QLabel("");self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        button=QtWidgets.QPushButton("Exporter l'évaluation JSON");button.clicked.connect(self.export);layout.addWidget(button)
    def export(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter l'évaluation",f"evaluation_{self.result['profile']}.json","JSON (*.json)")
        if path:
            try:
                if self.source_path and Path(path).resolve()==self.source_path:raise ValueError("Le rapport doit être distinct de la capture")
                save(path,self.result)
                self.feedback.setText("Évaluation enregistrée.")
            except (OSError,ValueError) as exc:self.feedback.setText(str(exc))
