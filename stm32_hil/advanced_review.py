"""Qt presentation of an offline advanced assessment result."""
from pathlib import Path
from PySide6 import QtWidgets
import pyqtgraph as pg
from .assessment_widgets import title_label, filterable_table, COLORS
from .pwm_assessment import save

METRICS={
    "blocs_fournis":("Blocs reçus",""),
    "erreur_max_mV":("Erreur maximale des moyennes","mV"),
    "distances_mesurees":("Distances mesurées",""),
    "erreur_max_cm":("Erreur maximale","cm"),
    "erreur_finale_c":("Erreur finale","°C"),
    "depassement_observe_c":("Dépassement observé","°C"),
    "temps_etablissement_observe_s":("Établissement observé dans ±2 °C","s"),
    "gigue_max_TASK10_ms":("Écart maximal de période 10 ms","ms"),
    "gigue_max_TASK100_ms":("Écart maximal de période 100 ms","ms"),
    "latence_max_ms":("Latence maximale","ms"),
}

class AdvancedReview(QtWidgets.QDialog):
    def __init__(self,result,parent=None,source_path=None):
        super().__init__(parent)
        self.result=result
        self.source_path=Path(source_path).resolve() if source_path else None
        self.setWindowTitle("Évaluation des TP — hors ligne")
        self.resize(1080,700)
        layout=QtWidgets.QVBoxLayout(self)
        layout.addWidget(title_label(result))
        coverage=(f"Fronts fournis : {result['observed_count']}" if result["expected_count"] is None else
                  f"Éléments : {result['observed_count']}/{result['expected_count']}")
        summary=QtWidgets.QLabel(coverage+" · "
            f"écarts : {result['error_count']} · pertes déclarées : {result['lost_records']}")
        summary.setWordWrap(True);layout.addWidget(summary)
        metrics=[]
        for key,value in result["metrics"].items():
            label,unit=METRICS[key]
            metrics.append(f"{label} : {value:.3f} {unit}" if value is not None else f"{label} : —")
        if metrics:
            info=QtWidgets.QLabel(" · ".join(metrics))
            info.setWordWrap(True);layout.addWidget(info)
        tabs=QtWidgets.QTabWidget();layout.addWidget(tabs,1)
        rows=[[r["label"],r["expected"],r["observed"],r["status"]] for r in result["records"]]
        tabs.addTab(filterable_table(["Élément","Attendu","Observé","Verdict"],rows),"Résultats")
        palette=["#e9bc63","#20c9b7","#ae9cff","#6aafff"]
        for g in result["plots"]:
            graph=pg.PlotWidget(background="#101820")
            graph.setLabel("bottom",g["xunit"]);graph.setLabel("left",g["yunit"])
            graph.getAxis("left").enableAutoSIPrefix(False)
            graph.showGrid(x=True,y=True,alpha=.2);graph.addLegend()
            for i,s in enumerate(g["series"]):
                if s["x"]:
                    graph.plot(s["x"],s["y"],pen=pg.mkPen(palette[i%len(palette)],width=2),name=s["label"])
            for status,color in COLORS.items():
                pts=[p for p in g["points"] if p["status"]==status]
                if pts:graph.plot([p["x"] for p in pts],[p["y"] for p in pts],
                    pen=None,symbol="o",symbolBrush=color,symbolSize=7,name=status)
            for limit in g["limits"]:
                graph.addItem(pg.InfiniteLine(pos=limit,angle=0,pen=pg.mkPen("#e9bc63",width=1)))
            tabs.addTab(graph,g["title"])
        note=QtWidgets.QLabel(result["limitation"]);note.setWordWrap(True);layout.addWidget(note)
        self.feedback=QtWidgets.QLabel("");layout.addWidget(self.feedback)
        button=QtWidgets.QPushButton("Exporter l'évaluation JSON")
        button.clicked.connect(self.export);layout.addWidget(button)

    def export(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter l'évaluation",
                    f"evaluation_{self.result['profile']}.json","JSON (*.json)")
        if path:
            try:
                if self.source_path and Path(path).resolve()==self.source_path:
                    raise ValueError("Le rapport doit être distinct de la capture")
                save(path,self.result)
                self.feedback.setText("Évaluation enregistrée.")
            except (OSError,ValueError) as exc:self.feedback.setText(str(exc))
