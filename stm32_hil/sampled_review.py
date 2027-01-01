"""Offline review dialog for sampled D1 JSON exports."""
import json
from pathlib import Path
from PySide6 import QtWidgets
from .sampled_validation import REFERENCES,validate_report

class SampledReview(QtWidgets.QDialog):
    def __init__(self,obj,parent=None):
        super().__init__(parent);self.obj=obj;self.result=None
        self.setWindowTitle("Évaluation D1 — capture importée")
        self.resize(720,510)
        layout=QtWidgets.QVBoxLayout(self)
        self.ref=QtWidgets.QComboBox()
        for key,rule in REFERENCES.items():self.ref.addItem(rule["label"],key)
        self.ref.setCurrentIndex(1)
        layout.addWidget(self.ref)
        self.verdict=QtWidgets.QLabel("");self.verdict.setWordWrap(True);layout.addWidget(self.verdict)
        self.metrics=QtWidgets.QLabel("");self.metrics.setWordWrap(True);layout.addWidget(self.metrics)
        self.table=QtWidgets.QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Cycle","Fréquence min–max (Hz)","Duty min–max (%)","Statut"])
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        self.note=QtWidgets.QLabel("");self.note.setWordWrap(True);layout.addWidget(self.note)
        self.save_button=QtWidgets.QPushButton("Exporter évaluation JSON");layout.addWidget(self.save_button)
        self.ref.currentIndexChanged.connect(self.refresh);self.save_button.clicked.connect(self.save);self.refresh()
    def refresh(self):
        self.table.setRowCount(0);self.result=None;self.metrics.clear();self.note.clear()
        try:r=validate_report(self.obj,self.ref.currentData())
        except (ValueError,TypeError) as e:
            self.verdict.setText(f"Capture refusée : {e}");self.save_button.setEnabled(False);return
        self.result=r;self.save_button.setEnabled(True)
        self.verdict.setText(r["status"]+" · "+r["detail"])
        self.verdict.setStyleSheet("font-weight:bold;color:"+{"COMPATIBLE":"#55dbbd","INCONCLUSIF":"#f9ca74","HORS_TOLERANCE":"#f58d9d"}[r["status"]])
        m=r["metrics"]
        if m["frequency_hz"] is not None:
            self.metrics.setText(f"Estimations : {m['frequency_hz']:.5f} Hz · duty {m['duty_pct']:.2f} % · {m['complete_cycles']} cycles · {m['sample_rate_hz']:.2f} éch./s")
        else:self.metrics.setText(f"{m['sample_count']} échantillons ; cycles complets insuffisants")
        self.note.setText(r["limitation"])
        self.table.setRowCount(len(r["cycles"]))
        for i,c in enumerate(r["cycles"]):
            fmt=lambda x: "—" if x is None else f"{x[0]:.4f} – {x[1]:.4f}"
            for j,val in enumerate((str(c["index"]),fmt(c["frequency_bounds_hz"]),fmt(c["duty_bounds_pct"]),c["status"])):
                self.table.setItem(i,j,QtWidgets.QTableWidgetItem(val))
    def save(self):
        if not self.result:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter évaluation","evaluation_d1.json","JSON (*.json)")
        if path:
            try:Path(path).write_text(json.dumps(self.result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            except OSError as e:self.verdict.setText(str(e))
