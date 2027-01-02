"""Read-only GUI for analog assessment."""
from pathlib import Path
from PySide6 import QtWidgets
import pyqtgraph as pg
from .assessment_widgets import table, title_label
from .pwm_assessment import save

class AnalogReview(QtWidgets.QDialog):
    def __init__(self, result, parent=None, source_path=None):
        super().__init__(parent)
        self.result = result
        self.source_path = Path(source_path).resolve() if source_path else None
        self.setWindowTitle("Évaluation ADC / DAC — hors ligne")
        self.resize(1000, 680)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(title_label(result))
        info = QtWidgets.QLabel(f"Tolérance ±60 mV · incertitude déclarée ±{result['error_uncertainty_v']*1000:g} mV · minimum 10 points par consigne")
        info.setWordWrap(True); layout.addWidget(info)
        tabs = QtWidgets.QTabWidget()
        layout.addWidget(tabs, 1)
        rows = []
        for s in result["scenarios"]:
            fmt = lambda k, scale=1: f"{s[k]*scale:.3f}" if k in s else "—"
            rows.append([f"{s['reference_v']:g}", s["sample_count"], fmt("mean_v"),
                         fmt("max_abs_error_v",1000), fmt("mean_relative_error_pct"),
                         s.get("near_rail_count","—"), s["status"]])
        tabs.addTab(table(["Consigne (V)","Points","Moyenne (V)","Erreur max (mV)","Erreur moy. (%)","Près rails","Verdict"], rows), "Synthèse")
        graph = pg.PlotWidget(background="#101820")
        graph.setLabel("bottom","Consigne",units="V"); graph.setLabel("left","Tension",units="V")
        graph.showGrid(x=True,y=True,alpha=.2); graph.addLegend()
        graph.plot([0,3.3],[0,3.3],pen=pg.mkPen("#e9bc63",width=2),name="Référence")
        points = sorted((s["reference_v"],s["mean_v"]) for s in result["scenarios"] if "mean_v" in s and not s["lost_samples"])
        if points:
            graph.plot([p[0] for p in points],[p[1] for p in points],pen=pg.mkPen("#20c9b7",width=2),symbol="o",name="Moyennes fournies")
        tabs.addTab(graph,"Transfert")
        detail = [[s["reference_v"], p["index"], f"{p['voltage_v']:.4f}", f"{1000*p['error_v']:.3f}",
                   f"{p['error_lsb_equivalent']:.2f}",p["status"]]
                  for s in result["scenarios"] for p in s["samples"]]
        tabs.addTab(table(["Consigne (V)","Point","Tension (V)","Erreur (mV)","Équiv. LSB","Verdict"],detail),"Échantillons")
        fit = result["transfer_estimate"]
        summary = ("Estimation descriptive : gain %.5f · offset %.2f mV" % (fit["gain"],fit["offset_v"]*1000)) if fit else "Estimation du transfert indisponible"
        note = QtWidgets.QLabel(summary+"\nConsignes manquantes : "+(", ".join(map(str,result["missing_references"])) or "aucune")+"\n"+result["limitation"])
        note.setWordWrap(True);layout.addWidget(note)
        self.feedback = QtWidgets.QLabel("");layout.addWidget(self.feedback)
        button = QtWidgets.QPushButton("Exporter l'évaluation JSON");button.clicked.connect(self.export);layout.addWidget(button)
    def export(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter l'évaluation",f"evaluation_{self.result['profile']}.json","JSON (*.json)")
        if path:
            try:
                if self.source_path and Path(path).resolve()==self.source_path:raise ValueError("Le rapport doit être distinct de la capture")
                save(path,self.result);self.feedback.setText("Évaluation enregistrée.")
            except (OSError,ValueError) as exc:self.feedback.setText(str(exc))
