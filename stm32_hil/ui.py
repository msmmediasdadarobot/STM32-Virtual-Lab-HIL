"""Native desktop workbench. Real-mode diagnostics do not drive hardware."""
import sys
from pathlib import Path
import math
import traceback
from PySide6 import QtCore, QtWidgets
import pyqtgraph as pg
from . import __version__
from .profiles import load_catalog, CHANNELS
from .simulation import Simulation, State
from .measurement import measure
from .storage import export_csv, record_session
from .validation import verify_reference
from .blackbox import load_capture, evaluate
from .sampled_validation import read_report
from .serial_link import ports, probe

STYLE = """
QWidget {background:#101820; color:#e5edf5; font-size:13px}
QMainWindow {background:#101820}
QFrame#panel {background:#192733;border:1px solid #344655;border-radius:8px}
QLabel#brand {font-size:22px;font-weight:700;color:#f4f7fa}
QLabel#heading {font-size:15px;font-weight:700;color:#d1e6f7}
QLabel#mode {color:#f9ca74;font-weight:bold}
QLabel#subtle {color:#aebfcf}
QLabel#readout {font-size:30px;color:#55dbbd;font-weight:bold}
QPushButton {background:#2b4050;border:1px solid #496479;border-radius:5px;padding:7px 12px}
QPushButton:hover {background:#38586b}
QPushButton:disabled {color:#76818a;background:#202d36;border-color:#293641}
QPushButton#primary {background:#17654f;border-color:#42a78b}
QPushButton#stop {background:#813d49;border-color:#c46772}
QComboBox,QDoubleSpinBox {background:#17232e;border:1px solid #465c6e;border-radius:4px;padding:5px}
QListWidget {background:#17232e;border:1px solid #344655;border-radius:4px;outline:none}
QListWidget::item {padding:9px 5px;border-bottom:1px solid #243642}
QListWidget::item:selected {background:#27576d;color:white}
QPlainTextEdit {background:#0b131c;border:1px solid #344655;border-radius:4px;color:#d4dde5}
QTabWidget::pane {border:1px solid #344655}
QTabBar::tab {background:#1b2a36;padding:8px 13px;border-bottom:2px solid #344655}
QTabBar::tab:selected {border-bottom:2px solid #55dbbd;color:#55dbbd}
QScrollArea {border:0}
"""
COLORS={"S1":"#57b9f4","A1":"#59c9ee","P1":"#ffd16a","G1":"#78e0ae","G3":"#75e1d5","D1":"#f58d9d"}

class ProbeWorker(QtCore.QThread):
    done = QtCore.Signal(object)
    failed = QtCore.Signal(str)
    def __init__(self, port, parent=None):
        super().__init__(parent)
        self.port=port
    def run(self):
        try:
            self.done.emit(probe(self.port))
        except Exception as exc:
            self.failed.emit(str(exc))

def label(text="", name=None, wrap=False):
    w=QtWidgets.QLabel(text)
    if name:
        w.setObjectName(name)
    w.setWordWrap(wrap)
    return w

def panel():
    f=QtWidgets.QFrame()
    f.setObjectName("panel")
    v=QtWidgets.QVBoxLayout(f)
    v.setContentsMargins(12,12,12,12)
    v.setSpacing(8)
    return f,v

class LabWindow(QtWidgets.QMainWindow):
    def __init__(self, database_path=None):
        super().__init__()
        self.setWindowTitle(f"STM32 Virtual Lab HIL · {__version__}")
        self.resize(1280,800)
        self.setMinimumSize(940,650)
        self.setStyleSheet(STYLE)
        self.db_path=Path(database_path) if database_path else Path.home()/".stm32_hil"/"sessions.sqlite3"
        self.catalog=load_catalog()
        self.sim=Simulation(self.catalog["TP06"])
        self.worker=None
        self.last_snapshot=None
        self.last_recorded=False
        self._updating=False
        self.timer=QtCore.QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.on_tick)
        root=QtWidgets.QWidget()
        self.setCentralWidget(root)
        outer=QtWidgets.QVBoxLayout(root)
        outer.setContentsMargins(15,12,15,12)
        outer.setSpacing(10)
        line=QtWidgets.QHBoxLayout()
        header=QtWidgets.QVBoxLayout()
        header.addWidget(label("STM32 Virtual Lab HIL","brand"))
        header.addWidget(label("NUCLEO-L476RG  •  Atelier expérimental","subtle"))
        line.addLayout(header,1)
        self.status=label("CONFIGURED","heading"); line.addWidget(self.status)
        self.mode=QtWidgets.QComboBox(); self.mode.addItems(["SIMULATION","RÉEL — diagnostic"]); line.addWidget(self.mode)
        self.arm=QtWidgets.QPushButton("Armer"); self.start=QtWidgets.QPushButton("Démarrer"); self.start.setObjectName("primary")
        self.stop=QtWidgets.QPushButton("Arrêter"); self.stop.setObjectName("stop")
        for b in [self.arm,self.start,self.stop]: line.addWidget(b)
        outer.addLayout(line)
        self.banner=label("SIMULATION — DUT de référence modélisée. Aucun signal physique.","mode",True)
        outer.addWidget(self.banner)
        split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        outer.addWidget(split,1)
        left,lv=panel()
        lv.addWidget(label("Travaux pratiques","heading"))
        self.tp_list=QtWidgets.QListWidget()
        for pro in self.catalog.values():
            item=QtWidgets.QListWidgetItem(pro.id+"  "+pro.title)
            item.setData(QtCore.Qt.ItemDataRole.UserRole,pro.id)
            self.tp_list.addItem(item)
        lv.addWidget(self.tp_list,1)
        self.objective=label("",wrap=True); lv.addWidget(self.objective)
        lv.addWidget(label("Câblage de référence","heading"))
        self.wiring=label("", "subtle",True); lv.addWidget(self.wiring)
        self.expected=label("","subtle",True); lv.addWidget(self.expected)
        split.addWidget(left)
        centre,cv=panel()
        self.active_tp=label("","heading"); cv.addWidget(self.active_tp)
        self.tabs=QtWidgets.QTabWidget()
        pg.setConfigOptions(antialias=False)
        self.scope=pg.PlotWidget(background="#0a1420")
        self.logic=pg.PlotWidget(background="#0a1420")
        for plot,ylab in [(self.scope,"Tension (V)"),(self.logic,"Niveau / décalage")]:
            plot.showGrid(x=True,y=True,alpha=.22)
            plot.setLabel("bottom","Temps (s)")
            plot.setLabel("left",ylab)
            plot.addLegend(offset=(9,9))
        self.scope.setYRange(-.25,3.65)
        self.tabs.addTab(self.scope,"Oscilloscope")
        self.tabs.addTab(self.logic,"Analyseur logique")
        cv.addWidget(self.tabs,4)
        controls=QtWidgets.QHBoxLayout()
        controls.addWidget(label("Fenêtre"))
        self.window=QtWidgets.QComboBox()
        for name,val in [("Auto",0.0),("20 ms",.02),("100 ms",.1),("1 s",1.),("3 s",3.)]:
            self.window.addItem(name,val)
        controls.addWidget(self.window)
        self.export=QtWidgets.QPushButton("Exporter CSV")
        self.verify=QtWidgets.QPushButton("Tester modèle")
        self.import_capture=QtWidgets.QPushButton("Analyser capture JSON")
        controls.addStretch()
        controls.addWidget(self.export); controls.addWidget(self.verify); controls.addWidget(self.import_capture)
        cv.addLayout(controls)
        self.metrics=label("Mesures sur échantillons : —","subtle",True); cv.addWidget(self.metrics)
        self.log=QtWidgets.QPlainTextEdit(); self.log.setReadOnly(True); self.log.document().setMaximumBlockCount(80)
        self.log.setPlaceholderText("Journal de session"); self.log.setMaximumHeight(130)
        cv.addWidget(self.log,1)
        split.addWidget(centre)
        right,rv=panel()
        rv.addWidget(label("Stimulus / référence virtuelle","heading"))
        self.control_title=label("",wrap=True); rv.addWidget(self.control_title)
        self.value=QtWidgets.QDoubleSpinBox(); self.value.setDecimals(2); self.value.setKeyboardTracking(False)
        rv.addWidget(self.value)
        self.button=QtWidgets.QPushButton("Bouton virtuel : OFF")
        self.button.setCheckable(True)
        rv.addWidget(self.button)
        self.wave=QtWidgets.QComboBox(); self.wave.addItems(["DC","Sinus","Triangle","Carré"])
        self.wavehz=QtWidgets.QDoubleSpinBox(); self.wavehz.setRange(.1,20); self.wavehz.setValue(1); self.wavehz.setSuffix(" Hz")
        rv.addWidget(self.wave); rv.addWidget(self.wavehz)
        rv.addWidget(label("Sorties observées / modèle","heading"))
        self.visual=label("—","readout"); rv.addWidget(self.visual)
        self.readouts=label("—",wrap=True); rv.addWidget(self.readouts)
        rv.addStretch(1)
        self.port_panel, pvl=panel()
        pvl.addWidget(label("Diagnostic HIL USB","heading"))
        self.port=QtWidgets.QComboBox()
        pvl.addWidget(self.port)
        self.refresh=QtWidgets.QPushButton("Actualiser les ports"); pvl.addWidget(self.refresh)
        self.connect=QtWidgets.QPushButton("Identifier HIL (HELLO)"); pvl.addWidget(self.connect)
        self.capture_d1=QtWidgets.QPushButton("Analyseur réel D1"); pvl.addWidget(self.capture_d1)
        self.capture_buffered=QtWidgets.QPushButton("Analyseur tamponné B1 — 1 kHz"); pvl.addWidget(self.capture_buffered)
        self.pwm_measure=QtWidgets.QPushButton("Mesure PWM matérielle — recette"); pvl.addWidget(self.pwm_measure)
        self.analog_measure=QtWidgets.QPushButton("Oscilloscope analogique — recette"); pvl.addWidget(self.analog_measure)
        self.tp02_real=QtWidgets.QPushButton("Recette protégée TP02"); pvl.addWidget(self.tp02_real)
        self.real_result=label("Aucun port ouvert.","subtle",True); pvl.addWidget(self.real_result)
        rv.addWidget(self.port_panel)
        split.addWidget(right)
        split.setSizes([275,665,285])
        split.setStretchFactor(1,1)
        self.tp_list.currentItemChanged.connect(self.change_profile)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.arm.clicked.connect(self.arm_session)
        self.start.clicked.connect(self.start_session)
        self.stop.clicked.connect(self.stop_session)
        self.value.valueChanged.connect(self.change_value)
        self.button.toggled.connect(self.toggle_button)
        self.wave.currentTextChanged.connect(self.change_generator)
        self.wavehz.valueChanged.connect(self.change_generator)
        self.window.currentIndexChanged.connect(self.redraw)
        self.export.clicked.connect(self.do_export)
        self.verify.clicked.connect(self.do_verify)
        self.import_capture.clicked.connect(self.do_import_capture)
        self.refresh.clicked.connect(self.refresh_ports)
        self.connect.clicked.connect(self.do_probe)
        self.capture_d1.clicked.connect(self.open_d1_monitor)
        self.capture_buffered.clicked.connect(self.open_buffered_monitor)
        self.pwm_measure.clicked.connect(self.open_pwm_monitor)
        self.analog_measure.clicked.connect(self.open_analog_monitor)
        self.tp02_real.clicked.connect(self.open_tp02_monitor)
        self.tp_list.setCurrentRow(5)
        self.change_mode()
        self.add_log(f"MVP {__version__} prêt. Mode réel : diagnostic D1, acquisition B1 tamponnée, mesure PWM, oscilloscope analogique et recette TP02 protégée.")

    def add_log(self, msg):
        self.log.appendPlainText(f"[{self.sim.t:7.3f} s] {msg}")

    def is_real(self):
        return self.mode.currentIndex()==1

    def change_profile(self,item,old=None):
        if item is None: return
        self.stop_session()
        self.sim.configure(self.catalog[item.data(QtCore.Qt.ItemDataRole.UserRole)])
        p=self.sim.profile
        self._updating=True
        self.active_tp.setText(f"{p.id} — {p.title}")
        self.objective.setText(p.objective)
        self.wiring.setText(p.wiring+"\nSchéma à respecter en mode réel après qualification.")
        self.expected.setText(p.expected)
        self.control_title.setText("Consigne du DUT de référence (simulation)" if p.control in ("dac_op","frequency") and p.id!="TP05" else "Stimulus HIL virtuel")
        self.value.setRange(*p.limits); self.value.setValue(p.default); self.value.setSuffix(" "+p.unit)
        self.value.setSingleStep(.1 if p.unit=="V" else (100 if p.limits[1]>=100 else .5))
        self.button.setChecked(False)
        self.button.setText("Bouton virtuel : OFF")
        self.wave.setCurrentText("DC")
        self._updating=False
        self.add_log(f"Profil {p.id} configuré")
        self.update_controls(); self.redraw()

    def change_mode(self):
        self.stop_session()
        self.sim.configure(self.sim.profile)
        self._updating=True
        self.value.setValue(self.sim.value)
        self.button.setChecked(False)
        self.wave.setCurrentText('DC')
        self._updating=False
        if self.is_real():
            self.banner.setText("RÉEL — banc non qualifié • ARM/START et SET généraux interdits ; recette TP02 dédiée uniquement.")
            self.refresh_ports()
        else:
            self.banner.setText("SIMULATION — DUT de référence modélisée. Aucun signal physique.")
        self.update_controls(); self.redraw()

    def update_controls(self):
        sim=not self.is_real()
        p=self.sim.profile
        self.status.setText(self.sim.state.value if sim else "SAFE · verrouillé")
        self.tp_list.setEnabled(sim and self.sim.state not in (State.ARMED,State.RUNNING))
        self.arm.setEnabled(sim and self.sim.state in (State.SAFE,State.CONFIGURED))
        self.start.setEnabled(sim and self.sim.state==State.ARMED)
        self.stop.setEnabled(sim and self.sim.state in (State.ARMED,State.RUNNING))
        self.value.setVisible(p.control!="button"); self.value.setEnabled(sim)
        self.button.setVisible(p.control=="button"); self.button.setEnabled(sim)
        wave=p.id in ("TP06","TP07")
        for w in [self.wave,self.wavehz]:
            w.setVisible(wave); w.setEnabled(sim)
        self.export.setEnabled(sim and self.sim.state in (State.ARMED,State.RUNNING))
        self.verify.setEnabled(sim)
        self.port_panel.setVisible(not sim)
        self.connect.setEnabled((not sim) and self.worker is None and self.port.count()>0)
        self.refresh.setEnabled(self.worker is None)
        self.capture_d1.setEnabled((not sim) and self.worker is None and self.port.count()>0)
        self.capture_buffered.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.pwm_measure.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.analog_measure.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.tp02_real.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))

    def arm_session(self):
        if self.is_real(): return
        if self.sim.state==State.SAFE:
            value=self.sim.value; wave=self.sim.generator; hz=self.sim.generator_hz
            self.sim.configure(self.sim.profile)
            self.sim.set_value(value)
            if self.sim.profile.id in ("TP06","TP07"):
                self.sim.set_generator(wave,hz)
        self.sim.arm(); self.last_recorded=False
        self.add_log("Armement virtuel"); self.update_controls(); self.redraw()

    def start_session(self):
        if self.is_real(): return
        self.sim.start(); self.timer.start(); self.add_log("Acquisition simulée démarrée")
        self.update_controls()

    def stop_session(self):
        self.timer.stop()
        was_running=self.sim.state==State.RUNNING
        if was_running and not self.last_recorded:
            try:
                shot=self.sim.snapshot()
                self.db_path.parent.mkdir(parents=True,exist_ok=True)
                record_session(self.db_path,self.sim.profile.id,self.sim.t,shot.measurements)
                self.last_recorded=True
                self.add_log("Métadonnées de session enregistrées")
            except Exception as exc:
                self.add_log(f"Erreur enregistrement : {exc}")
        self.sim.stop()
        if was_running: self.add_log("Arrêt virtuel")
        self.update_controls()
        self.redraw()

    def change_value(self,v):
        if self._updating or self.is_real(): return
        self.sim.set_value(v); self.redraw()

    def toggle_button(self,checked):
        self.button.setText("Bouton virtuel : ON" if checked else "Bouton virtuel : OFF")
        if not self._updating and not self.is_real() and self.sim.profile.control=="button":
            self.sim.set_value(int(checked)); self.redraw()

    def change_generator(self,*args):
        if self._updating or self.is_real() or self.sim.profile.id not in ("TP06","TP07"): return
        self.sim.set_generator(self.wave.currentText(),self.wavehz.value()); self.redraw()

    def on_tick(self):
        if self.is_real(): return
        self.sim.advance(.05)
        self.redraw()

    def redraw(self,*args):
        if self.is_real():
            self.scope.clear(); self.logic.clear(); self.metrics.setText("Mesures physiques indisponibles")
            self.visual.setText("—"); self.readouts.setText("Mode réel verrouillé")
            self.last_snapshot=None
            return
        window=self.window.currentData() if hasattr(self,"window") else 0
        shot=self.sim.snapshot(window_s=window or None)
        self.last_snapshot=shot
        self.scope.clear(); self.logic.clear()
        metric_lines=[]
        plot_idx=0
        for k,y in shot.traces.items():
            color=COLORS.get(k,"white")
            self.scope.plot(shot.time_axis,y,pen=pg.mkPen(color,width=2),name=k)
            if k not in ("S1","A1"):
                logic_y=(y>1.65).astype(float)+plot_idx*1.4
                if not math.isfinite(float(y[-1])): logic_y[:]=float("nan")
                self.logic.plot(shot.time_axis,logic_y,pen=pg.mkPen(color,width=2),name=k)
                plot_idx+=1
            m=measure(shot.time_axis,y)
            if m is not None:
                desc=f"{k}: moy {m.mean_v:.2f} V · RMS {m.rms_v:.2f} V"
                if m.frequency_hz is not None: desc+=f" · {m.frequency_hz:.1f} Hz"
                if m.duty_pct is not None: desc+=f" · {m.duty_pct:.1f} %"
                metric_lines.append(desc)
        self.metrics.setText("\n".join(metric_lines) if metric_lines else "Mesures sur échantillons : —")
        self.readouts.setText("\n".join(f"{k}: {v:.2f} {u}" for k,(v,u) in shot.measurements.items()) or "—")
        if shot.measurements:
            v,u=next(iter(shot.measurements.values()))
            self.visual.setText(f"{v:.2f} {u}")
        else:
            self.visual.setText("—")
        if self.sim.profile.id=="TP02" and shot.measurements:
            self.visual.setText("● LED ON" if self.sim.value else "○ LED OFF")
        elif self.sim.profile.id=="TP06" and "Commande moteur" in shot.measurements:
            self.visual.setText(f"{shot.measurements['Commande moteur'][0]:.1f} %")

    def do_export(self):
        if self.is_real() or not self.last_snapshot: return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter capture simulée",f"{self.sim.profile.id}_simulation.csv","CSV (*.csv)")
        if path:
            try:
                export_csv(path,self.last_snapshot,self.sim.profile.id); self.add_log("CSV simulé exporté")
            except OSError as exc:
                self.add_log(str(exc))

    def do_import_capture(self):
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Analyser une capture logique externe","","JSON (*.json)")
        if path:
            try:
                # Inspect small D1 JSON reports first, preserve the existing edge schema.
                if Path(path).stat().st_size<=1_000_000:
                    obj=read_report(path)
                    if isinstance(obj,dict) and "d1" in obj:
                        from .sampled_review import SampledReview
                        dialog=SampledReview(obj,self)
                        dialog.exec()
                        if dialog.result:
                            r=dialog.result
                            self.add_log(f"D1 IMPORTÉ · {r['reference']} · {r['status']} · {r['detail']} (conditionnel)")
                        dialog.deleteLater()
                        return
                capture=load_capture(path); result=evaluate(capture)
                self.add_log(f"CAPTURE IMPORTÉE (origine non authentifiée) · {capture.profile} · {result.status} · {result.detail}")
            except (OSError,ValueError,TypeError) as exc:
                self.add_log(f"Capture refusée : {exc}")

    def do_verify(self):
        if self.is_real(): return
        results=verify_reference(self.sim.profile)
        self.add_log("TEST LOGICIEL DU MODÈLE — aucune validation matérielle")
        for c in results:
            self.add_log(("OK" if c.ok else "ÉCHEC")+" · "+c.label+" · "+c.detail)

    def refresh_ports(self):
        self.port.clear()
        try:
            for device,description in ports(): self.port.addItem(f"{device} — {description}",device)
            self.real_result.setText(f"{self.port.count()} port(s) détecté(s).")
        except Exception as exc:
            self.real_result.setText(f"Erreur port : {exc}")
        self.update_controls()

    def open_d1_monitor(self):
        if not self.is_real() or self.worker is not None or not self.port.currentData():return
        from .d1_monitor import D1Monitor
        dialog=D1Monitor(self.port.currentData(),self)
        dialog.exec()
        dialog.deleteLater()

    def open_buffered_monitor(self):
        if not self.is_real() or self.worker is not None or not self.port.currentData():return
        from .buffered_monitor import BufferedMonitor
        dialog=BufferedMonitor(self.port.currentData(),self)
        dialog.exec()
        dialog.deleteLater()

    def open_pwm_monitor(self):
        if not self.is_real() or self.worker is not None or not self.port.currentData():return
        from .pwm_monitor import PWMMonitor
        dialog=PWMMonitor(self.port.currentData(),self)
        dialog.exec()
        dialog.deleteLater()

    def open_analog_monitor(self):
        if not self.is_real() or self.worker is not None or not self.port.currentData():return
        from .analog_monitor import AnalogMonitor
        dialog=AnalogMonitor(self.port.currentData(),self)
        dialog.exec()
        dialog.deleteLater()

    def open_tp02_monitor(self):
        if not self.is_real() or self.worker is not None or not self.port.currentData():return
        from .tp02_monitor import TP02Monitor
        dialog=TP02Monitor(self.port.currentData(),self)
        dialog.exec()
        dialog.deleteLater()

    def do_probe(self):
        if not self.is_real() or not self.port.currentData() or self.worker is not None: return
        self.worker=ProbeWorker(self.port.currentData(),self)
        self.worker.done.connect(self.probe_done)
        self.worker.failed.connect(self.probe_failed)
        self.worker.finished.connect(self.probe_finished)
        self.real_result.setText("HELLO…"); self.update_controls(); self.worker.start()

    def probe_done(self,caps):
        self.real_result.setText(f"HIL v{caps.get('protocol')} identifiée ({caps.get('firmware','firmware non indiqué')}). Port refermé. Sorties générales verrouillées.")
        self.add_log("CAPS reçue (diagnostic).")

    def probe_failed(self,msg):
        self.real_result.setText("Diagnostic : "+msg)
        self.add_log("Diagnostic HIL non abouti.")

    def probe_finished(self):
        worker=self.worker
        self.worker=None
        if worker: worker.deleteLater()
        self.update_controls()

    def closeEvent(self,event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait(3000)
            if self.worker.isRunning():
                self.add_log("Diagnostic en cours : fermeture différée.")
                event.ignore(); return
        self.stop_session()
        event.accept()

def main():
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win=LabWindow(); win.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
