"""Dedicated local hardware PWM loopback GUI; not a general DUT meter."""
import argparse
import json
from pathlib import Path
import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets
from .pwm_capture import DUTIES, measure
from .serial_link import ports


class PWMWorker(QtCore.QThread):
    result = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, port, parent=None):
        super().__init__(parent)
        self.port = port

    def run(self):
        try:
            self.result.emit(measure(self.port, isolated=True))
        except Exception as exc:
            self.failed.emit(str(exc))


def waveform(period, high, offset):
    """Two schematic periods reconstructed from one measured cycle."""
    return ([0,high,high,period,period,period+high,period+high,2*period],
            [offset+1,offset+1,offset,offset,offset+1,offset+1,offset,offset])


class PWMMonitor(QtWidgets.QDialog):
    def __init__(self, port=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Virtual Lab HIL — Mesure PWM matérielle")
        self.resize(1050,720)
        self.worker=None
        self.report=None
        self.setStyleSheet("""
        QDialog{background:#111c29;color:#dce8f4} QLabel{color:#dce8f4}
        QPushButton,QComboBox{background:#223448;color:#e4eff9;padding:7px;border:1px solid #49647b;border-radius:4px}
        QPushButton:disabled{color:#7a8a99;border-color:#35495b}
        QCheckBox{color:#e3bd65}
        QTableWidget{background:#0a1420;color:#dce8f4;border:1px solid #49647b;gridline-color:#263c50}
        QHeaderView::section{background:#223448;color:#dce8f4;padding:5px;border:0}
        """)
        outer=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel("Fréquencemètre et mesure PWM — recette locale")
        title.setStyleSheet("font-size:20px;font-weight:bold")
        outer.addWidget(title)
        warning=QtWidgets.QLabel("HIL seule · PA5 CN10-11 → résistance 1–4,7 kΩ → PA8 CN10-23. DUT déconnectée.\nFirmware 0.18.0, 0.22.0 ou 0.31.0 requis. Trois essais fixes (25 / 50 / 75 %), sortie temporaire uniquement.")
        warning.setWordWrap(True)
        outer.addWidget(warning)
        self.confirm=QtWidgets.QCheckBox("Je confirme le câblage résistif local, sans DUT ni autre connexion de signal.")
        outer.addWidget(self.confirm)
        row=QtWidgets.QHBoxLayout();outer.addLayout(row)
        self.port=QtWidgets.QComboBox()
        self.refresh=QtWidgets.QPushButton("Ports")
        self.start=QtWidgets.QPushButton("Mesurer les 3 rapports cycliques")
        self.start.setStyleSheet("background:#17654f")
        row.addWidget(self.port,1);row.addWidget(self.refresh);row.addWidget(self.start)
        self.table=QtWidgets.QTableWidget(3,7)
        self.table.setHorizontalHeaderLabels(["Réf. (%)","Mesuré (%)","Fréq. (Hz)*","Période (µs)*","Haut (µs)*","Écart (pt)","Verdict"])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        self.table.setMinimumHeight(155);self.table.setMaximumHeight(185)
        outer.addWidget(self.table)
        plot_label=QtWidgets.QLabel("Reconstruction de deux périodes à partir des durées mesurées — pas une trace continue")
        plot_label.setWordWrap(True)
        outer.addWidget(plot_label)
        self.plot=pg.PlotWidget(background="#0a1420")
        self.plot.showGrid(x=True,y=True,alpha=.22)
        self.plot.setLabel("bottom","Temps nominal",units="µs")
        self.plot.getAxis("bottom").enableAutoSIPrefix(False)
        self.plot.getAxis("left").setTicks([[(.5,"75 %"),(2.5,"50 %"),(4.5,"25 %")]])
        self.plot.getAxis("left").setWidth(65)
        self.plot.setYRange(-.3,5.3,padding=0)
        self.plot.setXRange(0,2050,padding=0)
        self.plot.setMouseEnabled(x=True,y=False)
        self.curves=[self.plot.plot([],[],pen=pg.mkPen(color,width=2)) for color in ("#4ade80","#38bdf8","#ffd16a")]
        outer.addWidget(self.plot,1)
        self.status=QtWidgets.QLabel("Confirmez le montage local et sélectionnez le port HIL.")
        self.status.setWordWrap(True);outer.addWidget(self.status)
        self.metrics=QtWidgets.QLabel("* Base interne nominale 1 MHz, non étalonnée. Aucun verdict sur le code étudiant.")
        self.metrics.setWordWrap(True);self.metrics.setStyleSheet("color:#98d6e8")
        outer.addWidget(self.metrics)
        bottom=QtWidgets.QHBoxLayout();outer.addLayout(bottom);bottom.addStretch()
        self.json=QtWidgets.QPushButton("Rapport JSON");bottom.addWidget(self.json)
        self.port.currentIndexChanged.connect(self.port_changed)
        self.refresh.clicked.connect(lambda:self.refresh_ports())
        self.confirm.toggled.connect(self.update_controls)
        self.start.clicked.connect(self.start_measure)
        self.json.clicked.connect(self.export_json)
        self.clear_result();self.refresh_ports(port);self.update_controls()

    def clear_result(self):
        self.report=None
        for row,duty in enumerate(DUTIES):
            for col,value in enumerate([str(duty)]+["—"]*6):self.cell(row,col,value)
        for c in self.curves:c.setData([],[])
        self.plot.setXRange(0,2050,padding=0)

    def cell(self,row,col,value):
        item=QtWidgets.QTableWidgetItem(value)
        item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row,col,item)

    def refresh_ports(self,preferred=None):
        selected=preferred or self.port.currentData()
        self.port.clear()
        try:
            for name,description in ports():self.port.addItem(f"{name} — {description}",name)
            self.port.setCurrentIndex(self.port.findData(selected))
        except Exception as exc:self.status.setText(f"Ports : {exc}")
        self.update_controls()

    def port_changed(self):
        self.confirm.setChecked(False)
        self.clear_result()
        self.status.setText("Confirmez le montage local avant la mesure.")
        self.update_controls()

    def update_controls(self):
        busy=self.worker is not None
        for w in (self.port,self.refresh,self.confirm):w.setEnabled(not busy)
        self.start.setEnabled(not busy and bool(self.port.currentData()) and self.confirm.isChecked())
        self.json.setEnabled(not busy and self.report is not None)

    def start_measure(self):
        if not self.start.isEnabled():return
        self.clear_result()
        self.status.setText("Recette en cours — attendre la confirmation STOP. Ne pas modifier le câblage.")
        self.worker=PWMWorker(self.port.currentData(),self)
        self.worker.result.connect(self.accept_result)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.worker_finished)
        self.update_controls();self.worker.start()

    @QtCore.Slot(object)
    def accept_result(self,r):
        self.report=r
        for m in r["measurements"]:
            duty=m["duty_reference_pct"]
            row=DUTIES.index(duty)
            vals=[str(duty),f"{m['duty_measured_pct']:.3f}",f"{m['frequency_hz_nominal']:.3f}",
                  str(m["period_us_nominal"]),str(m["high_us_nominal"]),
                  f"{m['duty_measured_pct']-duty:+.3f}",m["verdict"]]
            for col,v in enumerate(vals):self.cell(row,col,v)
            x,y=waveform(m["period_us_nominal"],m["high_us_nominal"],4-2*row)
            self.curves[row].setData(x,y)
        released="STOP confirmé" if r["stop_ack"] else "STOP non confirmé"
        self.status.setText(f"{r['verdict']} · {r['completed']}/{r['requested']} mesures · {released}"
                            +(f" · {r['error']}" if r["error"] else "")
                            +(" · Débrancher USB avant toute vérification du montage." if r.get("hil") and not r["stop_ack"] else ""))

    @QtCore.Slot(str)
    def failed(self,msg):
        self.status.setText("Erreur : "+msg)

    @QtCore.Slot()
    def worker_finished(self):
        w=self.worker;self.worker=None
        if w:w.deleteLater()
        self.confirm.setChecked(False)
        self.update_controls()

    def export_json(self):
        if self.report is None or self.worker is not None:return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter la recette PWM","hil_pwm_capture.json","JSON (*.json)")
        if path:
            try:Path(path).write_text(json.dumps(self.report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            except OSError as exc:self.status.setText("Export impossible : "+str(exc))

    def reject(self):
        if self.worker is not None:return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:event.ignore()
        else:event.accept()


def main():
    parser=argparse.ArgumentParser(description="Recette graphique PWM locale")
    parser.add_argument("--port")
    args=parser.parse_args()
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    dialog=PWMMonitor(args.port);dialog.show()
    return app.exec()


if __name__=="__main__":raise SystemExit(main())
