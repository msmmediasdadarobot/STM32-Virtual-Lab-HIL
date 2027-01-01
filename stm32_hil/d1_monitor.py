"""Read-only real GPIO monitor. No ARM/START/SET sent to hardware."""
import argparse
import csv
import json
from pathlib import Path
from PySide6 import QtCore,QtWidgets
import pyqtgraph as pg
from .serial_link import ports,probe_many
from .digital_metrics import measure_digital

class CaptureWorker(QtCore.QThread):
    sample=QtCore.Signal(object)
    done=QtCore.Signal(object)
    failed=QtCore.Signal(str)
    def __init__(self,port,count,parent=None,reference=True):
        super().__init__(parent)
        self.port=port;self.count=count;self.reference=reference
    def run(self):
        try:
            report=probe_many(self.port,self.count,d1=True,d1_reference=self.reference,
                on_sample=lambda t,d,b:self.sample.emit((t,d,b)),
                cancelled=self.isInterruptionRequested)
            self.done.emit(report)
        except Exception as exc:self.failed.emit(str(exc))

def write_csv(path,report):
    d=report["d1"];ts=d["time_us"]
    if not ts:raise ValueError("Aucune mesure enregistrée")
    reference=d.get("mode")!="dut_observation"
    if len(ts)!=len(d["samples"]) or (reference and len(ts)!=len(d["reference_samples"])):
        raise ValueError("Capture incomplète")
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        if reference:
            w.writerow(["time_hil_us","relative_s","d1_pc7","b1_pc13"])
            w.writerows((t,(t-ts[0])/1e6,a,b) for t,a,b in zip(ts,d["samples"],d["reference_samples"]))
        else:
            w.writerow(["time_hil_us","relative_s","d1_pc7"])
            w.writerows((t,(t-ts[0])/1e6,a) for t,a in zip(ts,d["samples"]))


class D1Monitor(QtWidgets.QDialog):
    def __init__(self,port=None,parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Virtual Lab HIL — Analyseur logique réel D1")
        self.resize(900,600)
        self.worker=None;self.report=None;self.times=[];self.d1=[];self.b1=[]
        self.setStyleSheet("""
        QDialog{background:#111c29;color:#dce8f4} QLabel{color:#dce8f4}
        QPushButton,QComboBox,QSpinBox{background:#223448;color:#e4eff9;padding:7px;border:1px solid #49647b;border-radius:4px}
        QPushButton:disabled{color:#7a8a99;border-color:#35495b}
        """)
        outer=QtWidgets.QVBoxLayout(self)
        self.title=title=QtWidgets.QLabel("Analyseur logique — entrée D1 / référence B1")
        title.setStyleSheet("font-size:20px;font-weight:bold")
        outer.addWidget(title)
        self.warning=warning=QtWidgets.QLabel("HIL seule · PC7 et PC13 reliés via 1–4,7 kΩ · aucune sortie activée.\nÉchantillons réels à cadence série ; transitions exactes non mesurées.")
        warning.setWordWrap(True);outer.addWidget(warning)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(["Pré-recette HIL — D1 / B1","DUT — observation seule (interface protégée vérifiée)"])
        outer.addWidget(self.mode)
        self.confirm=QtWidgets.QCheckBox("Je confirme que la voie protégée D1 a été vérifiée et que la liaison locale B1 est retirée.")
        self.confirm.setStyleSheet("color:#e3bd65")
        self.confirm.setVisible(False);outer.addWidget(self.confirm)
        toolbar=QtWidgets.QHBoxLayout();outer.addLayout(toolbar)
        self.port=QtWidgets.QComboBox();toolbar.addWidget(self.port,1)
        self.refresh=QtWidgets.QPushButton("Ports");toolbar.addWidget(self.refresh)
        self.count=QtWidgets.QSpinBox();self.count.setRange(6,1000);self.count.setValue(120);self.count.setSuffix(" échantillons");toolbar.addWidget(self.count)
        self.start=QtWidgets.QPushButton("Capturer");self.start.setStyleSheet("background:#17654f")
        self.stop=QtWidgets.QPushButton("Annuler");toolbar.addWidget(self.start);toolbar.addWidget(self.stop)
        self.plot=pg.PlotWidget(background="#0a1420");outer.addWidget(self.plot,1)
        self.plot.showGrid(x=True,y=True,alpha=.26);self.plot.setLabel("bottom","Temps relatif HIL",units="s")
        self.plot.setYRange(-.25,3.25,padding=0);self.plot.getAxis("left").setTicks([[(0,"D1 = 0"),(1,"D1 = 1"),(2,"B1 = 0"),(3,"B1 = 1")]])
        axis=self.plot.getAxis("left");axis.setWidth(74);axis.setStyle(textFillLimits=[(0,1.0)])
        legend=QtWidgets.QHBoxLayout()
        dlabel=QtWidgets.QLabel("● PC7 — D1");dlabel.setStyleSheet("color:#38bdf8;font-weight:bold")
        self.blabel=blabel=QtWidgets.QLabel("● PC13 — B1");blabel.setStyleSheet("color:#4ade80;font-weight:bold")
        legend.addWidget(dlabel);legend.addWidget(blabel);legend.addStretch()
        outer.addLayout(legend)
        self.dcurve=self.plot.plot([],[],pen=pg.mkPen("#38bdf8",width=2),symbol="o",symbolSize=3,symbolBrush="#38bdf8",name="PC7 — D1",stepMode="left")
        self.bcurve=self.plot.plot([],[],pen=pg.mkPen("#4ade80",width=2),symbol="o",symbolSize=3,symbolBrush="#4ade80",name="PC13 — B1",stepMode="left")
        self.status=QtWidgets.QLabel("Sélectionnez la HIL et lancez la capture.");outer.addWidget(self.status)
        self.metrics=QtWidgets.QLabel("");self.metrics.setWordWrap(True);self.metrics.setStyleSheet("color:#98d6e8");outer.addWidget(self.metrics)
        row=QtWidgets.QHBoxLayout();outer.addLayout(row)
        self.levels=QtWidgets.QLabel("D1 : —   |   B1 : —");row.addWidget(self.levels,1)
        self.csv=QtWidgets.QPushButton("Exporter CSV");self.json=QtWidgets.QPushButton("Rapport JSON")
        row.addWidget(self.csv);row.addWidget(self.json)
        self.refresh.clicked.connect(lambda:self.refresh_ports())
        self.port.currentIndexChanged.connect(self.update_controls)
        self.start.clicked.connect(self.capture);self.stop.clicked.connect(self.cancel)
        self.csv.clicked.connect(self.export_csv);self.json.clicked.connect(self.export_json)
        self.mode.currentIndexChanged.connect(self.change_source)
        self.confirm.toggled.connect(self.update_controls)
        self.refresh_ports(port);self.update_controls()

    def is_reference(self):return self.mode.currentIndex()==0

    def change_source(self):
        if self.worker is not None:return
        self.report=None;self.times=[];self.d1=[];self.b1=[]
        self.metrics.clear()
        self.dcurve.setData([],[]);self.bcurve.setData([],[])
        ref=self.is_reference();self.confirm.setChecked(False);self.confirm.setVisible(not ref)
        self.bcurve.setVisible(ref);self.blabel.setVisible(ref)
        self.plot.setYRange(-.25,3.25 if ref else 1.25,padding=0)
        self.plot.getAxis("left").setTicks([[(0,"D1 = 0"),(1,"D1 = 1")]+([(2,"B1 = 0"),(3,"B1 = 1")] if ref else [])])
        self.title.setText("Analyseur logique — entrée D1 / référence B1" if ref else "Analyseur logique — signal DUT sur D1")
        self.warning.setText("HIL seule · PC7 et PC13 reliés via 1–4,7 kΩ · aucune sortie activée.\nÉchantillons réels à cadence série ; transitions exactes non mesurées." if ref else "Lecture seule · interface protégée D1 qualifiée requise · aucune sortie activée.\nObservation du signal, pas validation du programme étudiant.")
        self.levels.setText("D1 : —   |   B1 : —" if ref else "D1 : —")
        self.status.setText("Sélectionnez la source et lancez la capture.")
        self.update_controls()

    def refresh_ports(self,preferred=None):
        selected=preferred or self.port.currentData()
        self.port.clear()
        try:
            for name,description in ports():self.port.addItem(f"{name} — {description}",name)
        except Exception as exc:self.status.setText(f"Ports : {exc}")
        index=self.port.findData(selected)
        # An explicit parent/CLI selection is retained if ports changed.
        if index<0 and preferred:
            self.port.addItem(preferred,preferred);index=self.port.count()-1
        if index>=0:self.port.setCurrentIndex(index)
        elif self.port.count():self.port.setCurrentIndex(-1)
        self.update_controls()

    def update_controls(self):
        busy=self.worker is not None
        self.port.setEnabled(not busy);self.refresh.setEnabled(not busy);self.count.setEnabled(not busy)
        self.mode.setEnabled(not busy);self.confirm.setEnabled(not busy)
        self.start.setEnabled(not busy and bool(self.port.currentData()) and (self.is_reference() or self.confirm.isChecked()))
        self.stop.setEnabled(busy)
        available=not busy and self.report is not None and bool(self.report.get("d1",{}).get("time_us"))
        self.csv.setEnabled(available);self.json.setEnabled(not busy and self.report is not None)

    def capture(self):
        if self.worker is not None or not self.port.currentData() or (not self.is_reference() and not self.confirm.isChecked()):return
        self.times=[];self.d1=[];self.b1=[];self.report=None
        self.metrics.clear()
        self.dcurve.setData([],[]);self.bcurve.setData([],[])
        self.levels.setText("D1 : —   |   B1 : —" if self.is_reference() else "D1 : —")
        self.status.setText("Capture en cours — appuyer et relâcher B1." if self.is_reference() else "Observation D1 en cours — aucune commande envoyée à la DUT.")
        self.worker=CaptureWorker(self.port.currentData(),self.count.value(),self,reference=self.is_reference())
        self.worker.sample.connect(self.accept_sample)
        self.worker.done.connect(self.capture_done);self.worker.failed.connect(self.capture_failed)
        self.worker.finished.connect(self.worker_finished)
        self.update_controls();self.worker.start()

    @QtCore.Slot(object)
    def accept_sample(self,sample):
        t,d,b=sample
        self.times.append(t);self.d1.append(d)
        if b is not None:self.b1.append(b)
        x=[(v-self.times[0])/1e6 for v in self.times]
        self.dcurve.setData(x,self.d1)
        if b is not None:self.bcurve.setData(x,[v+2 for v in self.b1])
        self.levels.setText(f"D1 : {d}"+(f"   |   B1 : {b}" if b is not None else "")+f"   |   {len(x)}/{self.count.value()} échantillons")

    @QtCore.Slot(object)
    def capture_done(self,report):
        self.report=report;d=report.get("d1",{})
        if report.get("error"):self.status.setText("Erreur : "+report["error"])
        elif report.get("cancelled"):self.status.setText(f"Capture interrompue — {report['completed']} échantillons.")
        elif d.get("mode")=="dut_observation":self.status.setText(f"OBSERVATION · {report['completed']}/{report['requested']} · {d.get('stable_transitions')} transitions stables · aucun verdict étudiant")
        else:self.status.setText(f"{d.get('verdict')} · {report['completed']}/{report['requested']} · Accord {d.get('agreement_pct')} % · {d.get('stable_transitions')} transitions D1")

        if (d.get("mode")=="dut_observation" and not report.get("error")
                and not report.get("cancelled") and report.get("completed")==report.get("requested")):
            try:
                m=measure_digital(d["time_us"],d["samples"])
                if m["sample_count"] != report["completed"]:
                    raise ValueError("Nombre d’échantillons incohérent")
                report["digital_metrics"]=m
                if m["period_s"] is None:
                    self.metrics.setText(f"Cadence : {m['sample_rate_hz']:.2f} éch./s · cycles complets insuffisants")
                else:
                    self.metrics.setText(f"Estimations : T = {m['period_s']:.3f} s · f = {m['frequency_hz']:.5f} Hz · "
                        f"D = {m['duty_pct']:.2f} % · {m['complete_cycles']} cycles · cadence {m['sample_rate_hz']:.2f} éch./s")
            except (KeyError,ValueError,TypeError) as exc:
                self.metrics.setText(f"Mesures indisponibles : {exc}")

    @QtCore.Slot(str)
    def capture_failed(self,msg):self.status.setText("Erreur : "+msg)

    @QtCore.Slot()
    def worker_finished(self):
        worker=self.worker;self.worker=None
        if worker:worker.deleteLater()
        self.update_controls()

    def cancel(self):
        if self.worker:self.worker.requestInterruption();self.status.setText("Arrêt de la capture…")

    def export_csv(self):
        if not self.report:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter les échantillons D1","hil_d1.csv","CSV (*.csv)")
        if path:
            try:write_csv(path,self.report)
            except (OSError,ValueError) as exc:self.status.setText(str(exc))

    def export_json(self):
        if not self.report:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter le rapport D1","hil_d1.json","JSON (*.json)")
        if path:
            try:Path(path).write_text(json.dumps(self.report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            except OSError as exc:self.status.setText(str(exc))

    def reject(self):
        if self.worker is not None:
            self.cancel();return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:
            self.cancel();event.ignore()
        else:event.accept()

def main():
    parser=argparse.ArgumentParser(description="Analyseur logique HIL D1 — lecture seule")
    parser.add_argument("--port")
    args=parser.parse_args()
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=D1Monitor(args.port);dialog.show()
    return app.exec()

if __name__=="__main__":raise SystemExit(main())
