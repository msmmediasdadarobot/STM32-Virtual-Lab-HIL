"""Restricted TP02 pulse experiment. Only available after external protection check."""
import json
from pathlib import Path
from PySide6 import QtCore,QtWidgets
from .serial_link import led_test

class PulseWorker(QtCore.QThread):
    sample=QtCore.Signal(object)
    result=QtCore.Signal(object)
    failed=QtCore.Signal(str)
    def __init__(self,port,parent=None):
        super().__init__(parent);self.port=port
    def run(self):
        try:
            self.result.emit(led_test(self.port,count=1,tp02=True,protected_verified=True,on_sample=self.sample.emit))
        except Exception as exc:self.failed.emit(str(exc))

class TP02Monitor(QtWidgets.QDialog):
    def __init__(self,port,parent=None):
        super().__init__(parent)
        self.port=port;self.worker=None;self.report=None
        self.setWindowTitle("TP02 — Bouton et LED · recette protégée")
        self.setMinimumWidth(550)
        layout=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel("TP02 — Bouton virtuel / LED virtuelle")
        title.setStyleSheet("font-size:20px;font-weight:bold");layout.addWidget(title)
        msg=QtWidgets.QLabel(f"{port}\nImpulsion fixe 1,2 s sur G1 (PC6). Retour réel D1 (PC7).\n"
            "Aucune commande continue. Ne pas utiliser sans protection électrique vérifiée sur les deux voies, DUT configurée et boucle locale retirée.")
        msg.setWordWrap(True);layout.addWidget(msg)
        self.confirm=QtWidgets.QCheckBox("Je confirme les deux voies protégées et vérifiées et l'absence de boucle locale.")
        layout.addWidget(self.confirm)
        self.pulse=QtWidgets.QPushButton("Bouton virtuel — impulsion 1,2 s")
        layout.addWidget(self.pulse)
        self.led=QtWidgets.QLabel("●  LED virtuelle : inconnue")
        self.led.setStyleSheet("font-size:24px;color:#94a3b8");layout.addWidget(self.led)
        self.trace=QtWidgets.QLabel("Avant : —   |   Pendant : —   |   Après : —");layout.addWidget(self.trace)
        self.status=QtWidgets.QLabel("En attente de vérification électrique.");self.status.setWordWrap(True);layout.addWidget(self.status)
        self.export=QtWidgets.QPushButton("Exporter rapport JSON");layout.addWidget(self.export)
        self.confirm.toggled.connect(self.controls);self.pulse.clicked.connect(self.start);self.export.clicked.connect(self.save)
        self.values={};self.controls()
    def controls(self):
        busy=self.worker is not None
        self.confirm.setEnabled(not busy);self.pulse.setEnabled(bool(self.port) and self.confirm.isChecked() and not busy)
        self.export.setEnabled(not busy and self.report is not None)
    def start(self):
        if self.worker is not None or not self.confirm.isChecked() or not self.port:return
        self.values={};self.report=None;self.trace.setText("Avant : —   |   Pendant : —   |   Après : —")
        self.led.setText("●  LED virtuelle : inconnue");self.led.setStyleSheet("font-size:24px;color:#94a3b8")
        self.worker=PulseWorker(self.port,self);self.worker.sample.connect(self.sample);self.worker.result.connect(self.done);self.worker.failed.connect(self.failed);self.worker.finished.connect(self.finished)
        self.status.setText("Acquisition des trois états réels…");self.controls();self.worker.start()
    @QtCore.Slot(object)
    def sample(self,e):
        self.values[e["stage"]]=e["d1"]
        self.trace.setText("   |   ".join(f"{label} : {self.values.get(key,'—')}" for key,label in [("before","Avant"),("during","Pendant"),("after","Après")]))
        self.led.setText(f"●  LED virtuelle : {'ON' if e['d1']==1 else 'OFF'} (dernière lecture)")
        self.led.setStyleSheet("font-size:24px;color:"+("#22c55e" if e["d1"]==1 else "#64748b"))
    @QtCore.Slot(object)
    def done(self,r):
        self.report=r
        if r.get("error") or not r.get("stop_ack"):
            self.failed(r.get("error") or "STOP non confirmé")
        elif r["tp02_observation"]=="CONFORME_AUX_3_LECTURES":
            self.status.setText("Séquence 0 → 1 → 0 observée. STOP confirmé. Aucune certification du code étudiant.")
        else:self.status.setText("Séquence non conforme ou incomplète. STOP confirmé. Contrôler le montage et le programme.")
    @QtCore.Slot(str)
    def failed(self,msg):
        self.status.setText("Erreur : "+msg+" — débrancher la HIL si l'arrêt est incertain.")
        self.led.setText("●  LED virtuelle : inconnue");self.led.setStyleSheet("font-size:24px;color:#94a3b8")
        self.confirm.setChecked(False)
    @QtCore.Slot()
    def finished(self):
        worker=self.worker;self.worker=None
        if worker:worker.deleteLater()
        self.controls()
    def save(self):
        if self.report is None:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter TP02","hil_tp02.json","JSON (*.json)")
        if path:
            try:Path(path).write_text(json.dumps(self.report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            except OSError as e:self.status.setText(str(e))
    def reject(self):
        if self.worker is None:super().reject()
    def closeEvent(self,e):
        if self.worker is not None:e.ignore()
        else:e.accept()
