"""Isolated HIL B1 buffered logic analyzer, with no active outputs."""
import argparse
import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets
from .buffered_capture import COUNT, CaptureCancelled, capture, write_csv, write_json
from .serial_link import ports


class BufferedWorker(QtCore.QThread):
    progress = QtCore.Signal(str, int, int)
    done = QtCore.Signal(object)
    failed = QtCore.Signal(str)
    aborted = QtCore.Signal()

    def __init__(self, port, parent=None):
        super().__init__(parent)
        self.port = port

    def run(self):
        try:
            result = capture(self.port, isolated=True, on_progress=self.progress.emit,
                             cancelled=self.isInterruptionRequested)
            if self.isInterruptionRequested(): self.aborted.emit()
            else: self.done.emit(result)
        except CaptureCancelled:
            self.aborted.emit()
        except Exception as exc:
            self.failed.emit(str(exc))


class BufferedMonitor(QtWidgets.QDialog):
    def __init__(self, port=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Virtual Lab HIL — Analyseur logique tamponné")
        self.resize(960, 640)
        self.worker = None
        self.report = None
        self.setStyleSheet("""
            QDialog{background:#111c29;color:#dce8f4} QLabel{color:#dce8f4}
            QPushButton,QComboBox{background:#223448;color:#e4eff9;padding:7px;border:1px solid #49647b;border-radius:4px}
            QPushButton:disabled{color:#7a8a99;border-color:#35495b}
            QCheckBox{color:#e3bd65} QProgressBar{color:#dce8f4;border:1px solid #49647b;text-align:center}
            QProgressBar::chunk{background:#137e73}
        """)
        outer = QtWidgets.QVBoxLayout(self)
        title = QtWidgets.QLabel("Analyseur logique — B1 · acquisition tamponnée")
        title.setStyleSheet("font-size:20px;font-weight:bold")
        outer.addWidget(title)
        warning = QtWidgets.QLabel("HIL seule, DUT et toutes les liaisons externes retirées. Firmware 0.16.0-buffered requis.\n12 000 échantillons · 1 kHz nominal · aucun signal généré. PC7 flottant : non exploité.")
        warning.setWordWrap(True)
        outer.addWidget(warning)
        self.confirm = QtWidgets.QCheckBox("Je confirme : HIL seule, aucun câble de signal connecté.")
        outer.addWidget(self.confirm)
        row = QtWidgets.QHBoxLayout()
        outer.addLayout(row)
        self.port = QtWidgets.QComboBox()
        self.refresh = QtWidgets.QPushButton("Ports")
        self.start = QtWidgets.QPushButton("Capturer 12 s")
        self.start.setStyleSheet("background:#17654f")
        self.cancel_button = QtWidgets.QPushButton("Annuler côté PC")
        row.addWidget(self.port, 1)
        for w in (self.refresh,self.start,self.cancel_button): row.addWidget(w)
        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, COUNT)
        self.progress.setFormat("%v / %m")
        outer.addWidget(self.progress)
        self.plot = pg.PlotWidget(background="#0a1420")
        self.plot.showGrid(x=True,y=True,alpha=.25)
        self.plot.setLabel("bottom","Temps relatif HIL",units="s")
        self.plot.getAxis("left").setTicks([[(0,"B1 = 0"),(1,"B1 = 1")]])
        self.plot.getAxis("left").setWidth(72)
        self.plot.setYRange(-.2,1.2,padding=0)
        self.plot.setXRange(0,12,padding=0)
        self.plot.setMouseEnabled(x=True,y=False)
        self.curve = self.plot.plot([],[],pen=pg.mkPen("#4ade80",width=2),stepMode="left")
        outer.addWidget(self.plot,1)
        self.status = QtWidgets.QLabel("Confirmez le montage isolé et sélectionnez le port HIL.")
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        self.metrics = QtWidgets.QLabel("Cadence : —   |   Espacement : —   |   Transitions stables : —")
        self.metrics.setWordWrap(True)
        self.metrics.setStyleSheet("color:#98d6e8")
        outer.addWidget(self.metrics)
        bottom=QtWidgets.QHBoxLayout()
        outer.addLayout(bottom)
        self.reset_zoom=QtWidgets.QPushButton("Vue complète")
        self.csv=QtWidgets.QPushButton("Exporter CSV")
        self.json=QtWidgets.QPushButton("Rapport JSON")
        bottom.addWidget(self.reset_zoom)
        bottom.addStretch()
        bottom.addWidget(self.csv)
        bottom.addWidget(self.json)
        self.reset_zoom.clicked.connect(lambda: self.plot.setXRange(0,12,padding=0))
        self.refresh.clicked.connect(lambda:self.refresh_ports())
        self.port.currentIndexChanged.connect(self.port_changed)
        self.confirm.toggled.connect(self.update_controls)
        self.start.clicked.connect(self.start_capture)
        self.cancel_button.clicked.connect(self.cancel)
        self.csv.clicked.connect(lambda:self.export("csv"))
        self.json.clicked.connect(lambda:self.export("json"))
        self.refresh_ports(port)
        self.update_controls()

    def refresh_ports(self, preferred=None):
        selected=preferred or self.port.currentData()
        self.port.clear()
        try:
            for name,description in ports(): self.port.addItem(f"{name} — {description}",name)
            self.port.setCurrentIndex(self.port.findData(selected))
        except Exception as exc: self.status.setText(f"Ports : {exc}")
        self.update_controls()

    def port_changed(self):
        self.confirm.setChecked(False)
        self.update_controls()

    def update_controls(self):
        busy=self.worker is not None
        for w in (self.port,self.refresh,self.confirm): w.setEnabled(not busy)
        self.start.setEnabled(not busy and bool(self.port.currentData()) and self.confirm.isChecked())
        self.cancel_button.setEnabled(busy and not self.worker.isInterruptionRequested())
        for w in (self.csv,self.json): w.setEnabled(not busy and self.report is not None)

    def start_capture(self):
        if not self.start.isEnabled(): return
        self.report=None
        self.curve.setData([],[])
        self.plot.setXRange(0,12,padding=0)
        self.progress.setValue(0)
        self.metrics.setText("Cadence : —   |   Espacement : —   |   Transitions stables : —")
        self.status.setText("Identification de la HIL…")
        self.worker=BufferedWorker(self.port.currentData(),self)
        self.worker.progress.connect(self.accept_progress)
        self.worker.done.connect(self.accept_result)
        self.worker.failed.connect(self.failed)
        self.worker.aborted.connect(self.aborted)
        self.worker.finished.connect(self.worker_finished)
        self.update_controls()
        self.worker.start()

    @QtCore.Slot(str,int,int)
    def accept_progress(self,phase,n,total):
        if self.worker is None or self.worker.isInterruptionRequested(): return
        self.progress.setValue(n)
        self.status.setText("Acquisition HIL — appuyer et relâcher B1." if phase=="acquisition" else "Transfert des échantillons vers le PC…")

    @QtCore.Slot(object)
    def accept_result(self,report):
        if self.worker is None or self.worker.isInterruptionRequested(): return
        self.report=report
        s=report["summary"]
        self.curve.setData(np.asarray(report["time_us"],dtype=float)/1e6,np.asarray(report["b1_pc13"],dtype=float))
        self.progress.setValue(report["completed"])
        self.status.setText(f"{s['verdict']} — {report['completed']}/{report['requested']} échantillons · {s['duration_s']:.3f} s · recette B1 seule")
        self.metrics.setText(f"Cadence : {s['sample_rate_hz']:.2f} éch./s · Espacement min/moy/max : {s['min_gap_us']}/{s['mean_gap_us']:.2f}/{s['max_gap_us']} µs · Transitions stables B1 : {s['b1_stable_transitions']}")

    @QtCore.Slot(str)
    def failed(self,msg):
        self.report=None
        self.status.setText("Erreur : "+msg)

    @QtCore.Slot()
    def aborted(self):
        self.report=None
        self.status.setText("Annulé côté PC. Si la capture HIL a démarré, attendre sa fin (12 s maximum) avant de relancer.")

    @QtCore.Slot()
    def worker_finished(self):
        w=self.worker
        self.worker=None
        if w:
            if w.isInterruptionRequested(): self.aborted()
            w.deleteLater()
        self.update_controls()

    def cancel(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            self.status.setText("Annulation côté PC…")
            self.update_controls()

    def export(self,fmt):
        if self.report is None or self.worker is not None: return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter la capture B1",f"hil_buffered_b1.{fmt}",f"{fmt.upper()} (*.{fmt})")
        if path:
            try: (write_csv if fmt=="csv" else write_json)(path,self.report)
            except (OSError,ValueError) as exc: self.status.setText("Export impossible : "+str(exc))

    def reject(self):
        if self.worker is not None: self.cancel(); return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None: self.cancel(); event.ignore()
        else: event.accept()


def main():
    parser=argparse.ArgumentParser(description="Analyseur tamponné B1 isolé")
    parser.add_argument("--port")
    args=parser.parse_args()
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=BufferedMonitor(args.port)
    dialog.show()
    return app.exec()


if __name__=="__main__": raise SystemExit(main())
