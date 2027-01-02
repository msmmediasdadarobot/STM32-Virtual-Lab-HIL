"""Read-only GUI for an already evaluated PWM campaign."""
from pathlib import Path
from PySide6 import QtWidgets
from .pwm_assessment import save

class PWMReview(QtWidgets.QDialog):
    def __init__(self,result,parent=None,source_path=None):
        super().__init__(parent)
        self.result=result
        self.source_path=Path(source_path).resolve() if source_path else None
        self.setWindowTitle("Évaluation PWM — campagne importée")
        self.resize(800,520)
        layout=QtWidgets.QVBoxLayout(self)
        source="SYNTHÉTIQUE — démonstration" if result["source"]=="SYNTHETIC" else "EXTERNE — origine non authentifiée"
        title=QtWidgets.QLabel(f"{result['profile']} · {source} · {result['status']}")
        title.setWordWrap(True);title.setStyleSheet("font-size:17px;font-weight:bold")
        layout.addWidget(title)
        info=QtWidgets.QLabel(f"Incertitude déclarée ±{result['edge_uncertainty_us']:g} µs par front · "
                              f"minimum {result['criteria']['min_complete_cycles']} cycles complets par consigne")
        info.setWordWrap(True);layout.addWidget(info)
        self.table=QtWidgets.QTableWidget(len(result["scenarios"]),6)
        self.table.setHorizontalHeaderLabels(["Consigne","Cycles","Fréq. min–max (Hz)","Cible","Mesure min–max","Verdict"])
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        for i,s in enumerate(result["scenarios"]):
            cycles=[c for c in s["cycles"] if "frequency_hz_nominal" in c]
            freq=[c["frequency_hz_nominal"] for c in cycles]
            vals=[c[s["quantity"]] for c in cycles]
            span=lambda v: f"{min(v):.3f} – {max(v):.3f}" if v else "—"
            unit="%" if s["quantity"]=="duty_pct" else "µs"
            cells=[f"{s['reference']:g} {result['criteria']['reference_unit']}",str(s["complete_cycles"]),
                   span(freq),f"{s['target']:.3f} {unit}",span(vals)+" "+unit,s["status"]]
            for j,v in enumerate(cells):self.table.setItem(i,j,QtWidgets.QTableWidgetItem(v))
        layout.addWidget(self.table)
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
