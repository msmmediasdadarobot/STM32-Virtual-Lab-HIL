"""Local isolated analog acquisition GUI — actual ADC samples, nominal voltage scale."""
import argparse
import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets
from .analog_scope import capture, write_json, write_csv
from .serial_link import ports


class AnalogWorker(QtCore.QThread):
    done=QtCore.Signal(object)
    failed=QtCore.Signal(str)
    def __init__(self,port,parent=None):
        super().__init__(parent);self.port=port
    def run(self):
        try:self.done.emit(capture(self.port,isolated=True))
        except Exception as exc:self.failed.emit(str(exc))


class AnalogMonitor(QtWidgets.QDialog):
    def __init__(self,port=None,parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Virtual Lab HIL — Oscilloscope analogique")
        self.resize(1000,650);self.worker=None;self.report=None
        self.setStyleSheet("""
        QDialog{background:#111c29;color:#dce8f4} QLabel{color:#dce8f4}
        QPushButton,QComboBox{background:#223448;color:#e4eff9;padding:7px;border:1px solid #49647b;border-radius:4px}
        QPushButton:disabled{color:#7a8a99;border-color:#35495b}
        QCheckBox{color:#e3bd65}""")
        outer=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel("Oscilloscope analogique — ADC1 / PA0")
        title.setStyleSheet("font-size:20px;font-weight:bold");outer.addWidget(title)
        w=QtWidgets.QLabel("HIL seule : PA4 CN7-32 → 1–4,7 kΩ → PA0 CN7-28 ; DUT déconnectée.\nFirmware 0.20.0, 0.21.0, 0.22.0 ou 0.31.0 · 1 000 points · 1 kHz nominal · DAC local arrêté avant transfert.")
        w.setWordWrap(True);outer.addWidget(w)
        self.confirm=QtWidgets.QCheckBox("Je confirme la boucle locale résistive, sans DUT ni autre signal.")
        outer.addWidget(self.confirm)
        row=QtWidgets.QHBoxLayout();outer.addLayout(row)
        self.port=QtWidgets.QComboBox();self.refresh=QtWidgets.QPushButton("Ports")
        self.start=QtWidgets.QPushButton("Capturer 1 s");self.start.setStyleSheet("background:#17654f")
        row.addWidget(self.port,1);row.addWidget(self.refresh);row.addWidget(self.start)
        self.plot=pg.PlotWidget(background="#0a1420");outer.addWidget(self.plot,1)
        self.plot.showGrid(x=True,y=True,alpha=.25);self.plot.setLabel("bottom","Temps nominal",units="s")
        self.plot.setLabel("left","Tension nominale",units="V")
        self.plot.setYRange(-.1,3.4,padding=0);self.plot.setXRange(0,1,padding=0)
        self.curve=self.plot.plot([],[],pen=pg.mkPen("#38bdf8",width=1.3),symbol="o",symbolSize=3,symbolBrush="#38bdf8",symbolPen=None)
        self.status=QtWidgets.QLabel("Confirmer le montage local et sélectionner le port.")
        self.status.setWordWrap(True);outer.addWidget(self.status)
        self.metrics=QtWidgets.QLabel("Min : — · Max : — · Vpp : — · Fréquence : —")
        self.metrics.setStyleSheet("color:#98d6e8");self.metrics.setWordWrap(True);outer.addWidget(self.metrics)
        note=QtWidgets.QLabel("Points ADC mesurés ; segments indicatifs entre points. Échelle 3,3 V nominale et horloge non étalonnées.")
        note.setWordWrap(True);outer.addWidget(note)
        row=QtWidgets.QHBoxLayout();outer.addLayout(row)
        self.zoom=QtWidgets.QPushButton("Vue complète");row.addWidget(self.zoom);row.addStretch()
        self.csv=QtWidgets.QPushButton("Exporter CSV");self.json=QtWidgets.QPushButton("Rapport JSON")
        row.addWidget(self.csv);row.addWidget(self.json)
        self.port.currentIndexChanged.connect(self.port_changed)
        self.refresh.clicked.connect(lambda:self.refresh_ports())
        self.confirm.toggled.connect(self.update_controls);self.start.clicked.connect(self.start_capture)
        self.zoom.clicked.connect(self.reset_zoom)
        self.csv.clicked.connect(lambda:self.export("csv"));self.json.clicked.connect(lambda:self.export("json"))
        self.refresh_ports(port);self.update_controls()

    def reset_zoom(self):
        self.plot.setXRange(0,1,padding=0);self.plot.setYRange(-.1,3.4,padding=0)

    def clear_result(self):
        self.report=None;self.curve.setData([],[]);self.reset_zoom()
        self.metrics.setText("Min : — · Max : — · Vpp : — · Fréquence : —")

    def refresh_ports(self,preferred=None):
        selected=preferred or self.port.currentData()
        self.port.clear()
        try:
            for name,description in ports():self.port.addItem(f"{name} — {description}",name)
            self.port.setCurrentIndex(self.port.findData(selected))
        except Exception as exc:self.status.setText(f"Ports : {exc}")
        self.update_controls()

    def port_changed(self):
        self.confirm.setChecked(False);self.clear_result();self.update_controls()

    def update_controls(self):
        busy=self.worker is not None
        for w in (self.port,self.refresh,self.confirm):w.setEnabled(not busy)
        self.start.setEnabled(not busy and bool(self.port.currentData()) and self.confirm.isChecked())
        for w in (self.csv,self.json):w.setEnabled(not busy and self.report is not None)

    def start_capture(self):
        if not self.start.isEnabled():return
        self.clear_result();self.status.setText("Acquisition et transfert en cours. Ne pas modifier le câblage ; attendre STOP.")
        self.worker=AnalogWorker(self.port.currentData(),self)
        self.worker.done.connect(self.accept_result);self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.worker_finished);self.update_controls();self.worker.start()

    @QtCore.Slot(object)
    def accept_result(self,r):
        self.report=r
        self.curve.setData(np.asarray(r["time_us"],dtype=float)/1e6,np.asarray(r["adc_raw"],dtype=float)*3.3/4095)
        self.status.setText(f"{r['verdict']} · {r['completed']}/{r['requested']} points · "+("STOP confirmé" if r["stop_ack"] else "STOP non confirmé")
            +(f" · {r['error']}" if r["error"] else "")+(" · Débrancher USB avant vérification." if r.get("hil") and not r["stop_ack"] else ""))
        s=r.get("summary")
        if s:
            freq="—" if s["frequency_hz_nominal"] is None else f"{s['frequency_hz_nominal']:.3f} Hz"
            self.metrics.setText(f"Min : {s['sample_min_v_nominal']:.3f} V · Max : {s['sample_max_v_nominal']:.3f} V · Vpp : {s['vpp_nominal']:.3f} V · f : {freq} · {s['sample_rate_hz_nominal']:.2f} éch./s"
                +f"\nMédianes des phases DAC bas/haut : {s['low_v_nominal']:.3f} / {s['high_v_nominal']:.3f} V · Proches des rails : {s['near_zero_count']+s['near_full_scale_count']}/{r['completed']}"
                +("\nInterférence 50/60 Hz possible : contrôler la boucle résistive hors tension." if s["mains_like_interference"] else ""))

    @QtCore.Slot(str)
    def failed(self,msg):self.status.setText("Erreur : "+msg)

    @QtCore.Slot()
    def worker_finished(self):
        w=self.worker;self.worker=None
        if w:w.deleteLater()
        self.confirm.setChecked(False);self.update_controls()

    def export(self,fmt):
        if self.worker is not None or self.report is None:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter l'acquisition",f"hil_analog_scope.{fmt}",f"{fmt.upper()} (*.{fmt})")
        if path:
            try:(write_csv if fmt=="csv" else write_json)(path,self.report)
            except (OSError,ValueError) as exc:self.status.setText("Export impossible : "+str(exc))

    def reject(self):
        if self.worker is None:super().reject()
    def closeEvent(self,event):
        if self.worker is not None:event.ignore()
        else:event.accept()


def main():
    p=argparse.ArgumentParser(description="Oscilloscope analogique de recette locale")
    p.add_argument("--port");a=p.parse_args()
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    w=AnalogMonitor(a.port);w.show();return app.exec()

if __name__=="__main__":raise SystemExit(main())
