"""Native desktop workbench. Real-mode diagnostics do not drive hardware."""
import sys
import json
from pathlib import Path
import math
import traceback
from PySide6 import QtCore, QtWidgets
import pyqtgraph as pg
from . import __version__
from .profiles import load_catalog, CHANNELS
from .simulation import Simulation, State
from .advanced import SCENARIO_IDS, ADVANCED_IDS
from .measurement import measure
from .storage import export_csv, export_motor_csv, export_servo_csv, export_thermal_csv, export_bus_csv, record_session
from .validation import verify_reference
from .blackbox import parse_capture, evaluate, MAX_BYTES
from .pwm_assessment import FORMAT as PWM_FORMAT, assess_bytes
from .analog_assessment import FORMAT as ANALOG_FORMAT, assess_bytes as assess_analog_bytes
from .bus_assessment import FORMAT as BUS_FORMAT, assess_bytes as assess_bus_bytes
from .advanced_assessment import FORMAT as ADV_FORMAT, assess_bytes as assess_adv_bytes
from .digital_assessment import FORMAT as DIGITAL_FORMAT, assess_bytes as assess_digital_bytes
from .serial_link import ports, probe
from .safety import classify
from .virtual_components import OutputComponent, reading_for, motor_reading

STYLE = """
QWidget {background:#101820; color:#e5edf5; font-size:13px}
QMainWindow {background:#101820}
QLabel {background:transparent}
QFrame#panel {background:#192733;border:1px solid #344655;border-radius:8px}
QLabel#brand {font-size:22px;font-weight:700;color:#f4f7fa}
QLabel#heading {font-size:15px;font-weight:700;color:#d1e6f7}
QLabel#mode {color:#f9ca74;font-weight:bold}
QLabel#subtle {color:#aebfcf}
QLabel#instrumentTitle {font-size:17px;font-weight:700;color:#e6f3ff}
QLabel#instrumentKind {color:#77d5c7;font-weight:600;font-size:12px}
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
ANALOG_CHANNELS={"PID_SENSOR","PID_PWM_AVG","S1_V","S2_V","ADC1_V","ADC2_V","S1","A1","RC_IN","RC_OUT","THERM_SENSOR"}
COLORS={"US_TRIGGER":"#ffd16a","US_ECHO":"#55dbbd","SERVO_PWM":"#55dbbd","PID_SENSOR":"#55dbbd","PID_PWM_AVG":"#ffd16a","TASK_10":"#ffd16a","TASK_100":"#55dbbd","RTOS_EVENT":"#57b9f4","RTOS_RESPONSE":"#f58d9d","S1_V":"#ffd16a","S2_V":"#57b9f4","ADC1_V":"#55dbbd","ADC2_V":"#f58d9d","UART_TX":"#55dbbd","UART_RX":"#57b9f4","I2C_SCL":"#ffd16a","I2C_SDA":"#55dbbd","SPI_CS":"#57b9f4","SPI_SCK":"#ffd16a","SPI_MOSI":"#55dbbd","SPI_MISO":"#f58d9d","RC_IN":"#ffd16a","RC_OUT":"#55dbbd","THERM_SENSOR":"#55dbbd","HEATER":"#ffd16a","S1":"#57b9f4","A1":"#59c9ee","P1":"#ffd16a","G1":"#78e0ae","G3":"#75e1d5","D1":"#f58d9d"}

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
    def __init__(self, database_path=None, auth=None, token=None):
        super().__init__()
        self.setWindowTitle(f"STM32 Virtual Lab HIL · {__version__}")
        self.resize(1280,800)
        self.setMinimumSize(940,650)
        self.setStyleSheet(STYLE)
        self.db_path=Path(database_path) if database_path else Path.home()/".stm32_hil"/"sessions.sqlite3"
        self.auth=auth;self.token=token
        self.identity=auth.identity(token) if auth is not None else None
        self.role=self.identity["role"] if self.identity else "INTERNAL"
        self.logout_requested=False
        self.catalog=load_catalog()
        self.sim=Simulation(self.catalog["TP06"])
        self.worker=None
        self.last_snapshot=None
        self.last_recorded=False
        self.notebook_binding=None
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
        self.pedagogy_button=QtWidgets.QPushButton("Espace enseignant" if self.role=="TEACHER" else "Mon espace")
        self.pedagogy_button.clicked.connect(self.open_pedagogy)
        line.addWidget(self.pedagogy_button)
        self.notebook_button=QtWidgets.QPushButton("Carnet TP")
        self.notebook_button.clicked.connect(self.open_notebook)
        self.detach_notebook=QtWidgets.QPushButton("Délier")
        self.detach_notebook.clicked.connect(self.clear_notebook_binding)
        self.detach_notebook.hide()
        line.addWidget(self.detach_notebook)
        line.addWidget(self.notebook_button)
        self.status=label("CONFIGURED","heading"); line.addWidget(self.status)
        self.mode=QtWidgets.QComboBox(); self.mode.addItems(["SIMULATION","RÉEL — diagnostic"]); line.addWidget(self.mode)
        self.arm=QtWidgets.QPushButton("Armer"); self.start=QtWidgets.QPushButton("Démarrer"); self.start.setObjectName("primary")
        self.stop=QtWidgets.QPushButton("Arrêter"); self.stop.setObjectName("stop")
        for b in [self.arm,self.start,self.stop]: line.addWidget(b)
        outer.addLayout(line)
        self.banner=label("SIMULATION — DUT de référence modélisée. Aucun signal physique.","mode",True)
        outer.addWidget(self.banner)
        if self.identity:
            account_line=QtWidgets.QHBoxLayout()
            account=label(("Enseignant" if self.role=="TEACHER" else "Étudiant")+" · "+self.identity["username"],"subtle")
            account.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            account_line.addWidget(account);account_line.addStretch()
            change=QtWidgets.QPushButton("Changer mot de passe");change.clicked.connect(self.change_account_password)
            logout=QtWidgets.QPushButton("Déconnexion");logout.clicked.connect(self.request_logout)
            if self.role=="TEACHER":
                research=QtWidgets.QPushButton("Recherche scientifique")
                research.clicked.connect(self.open_research)
                account_line.addWidget(research)
            account_line.addWidget(change);account_line.addWidget(logout);outer.addLayout(account_line)
        self.pedagogy_button.setVisible(self.identity is not None)
        self.notebook_button.setVisible(self.role=="STUDENT")
        split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.pages=QtWidgets.QStackedWidget()
        outer.addWidget(self.pages,1)
        self.pages.addWidget(split)
        left,lv=panel()
        lv.addWidget(label("Travaux pratiques","heading"))
        self.tp_list=QtWidgets.QListWidget()
        self.tp_list.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tp_list.setTextElideMode(QtCore.Qt.TextElideMode.ElideRight)
        for pro in self.catalog.values():
            item=QtWidgets.QListWidgetItem(pro.id+"  "+pro.title)
            item.setData(QtCore.Qt.ItemDataRole.UserRole,pro.id)
            item.setToolTip(pro.id+" — "+pro.title)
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
        self.motor_plot=pg.PlotWidget(background="#0a1420")
        self.motor_plot.showGrid(x=True,y=True,alpha=.22)
        self.motor_plot.setLabel("bottom","Temps simulé (s)")
        self.motor_plot.setLabel("left","Vitesse (tr/min)")
        self.motor_curve=self.motor_plot.plot([],[],pen=pg.mkPen("#55dbbd",width=2))
        self.tabs.addTab(self.motor_plot,"Moteur DC")
        self.encoder_plot=pg.PlotWidget(background="#0a1420")
        self.encoder_plot.showGrid(x=True,y=True,alpha=.22)
        self.encoder_plot.setLabel("bottom","Temps simulé (s)")
        self.encoder_plot.setLabel("left","Niveaux A/B")
        self.encoder_plot.getAxis("left").setTicks([[(0,"A=0"),(1,"A=1"),(2,"B=0"),(3,"B=1")]])
        self.encoder_plot.setYRange(-.2,3.2)
        self.enc_a=self.encoder_plot.plot([],[],pen=pg.mkPen("#55dbbd",width=2))
        self.enc_b=self.encoder_plot.plot([],[],pen=pg.mkPen("#57b9f4",width=2))
        self.tabs.addTab(self.encoder_plot,"Encodeur A/B")
        self.servo_plot=pg.PlotWidget(background="#0a1420")
        self.servo_plot.showGrid(x=True,y=True,alpha=.22)
        self.servo_plot.setLabel("bottom","Temps simulé (s)")
        self.servo_plot.setLabel("left","Angle (°)")
        self.servo_plot.setYRange(0,180)
        self.servo_plot.addLegend()
        self.servo_target=self.servo_plot.plot([],[],pen=pg.mkPen("#ffd16a",width=2),name="Consigne")
        self.servo_position=self.servo_plot.plot([],[],pen=pg.mkPen("#55dbbd",width=2),name="Position")
        self.tabs.addTab(self.servo_plot,"Servomoteur")
        self.thermal_plot=pg.PlotWidget(background="#0a1420")
        self.thermal_plot.showGrid(x=True,y=True,alpha=.22)
        self.thermal_plot.setLabel("bottom","Temps simulé (s)")
        self.thermal_plot.setLabel("left","Température (°C)")
        self.thermal_plot.addLegend()
        self.thermal_target=self.thermal_plot.plot([],[],pen=pg.mkPen("#ffd16a",width=2),name="Consigne active")
        self.thermal_temp=self.thermal_plot.plot([],[],pen=pg.mkPen("#55dbbd",width=2),name="Température")
        self.thermal_ambient=self.thermal_plot.plot([],[],pen=pg.mkPen("#57b9f4",width=1),name="Ambiance")
        self.tabs.addTab(self.thermal_plot,"Thermostat")
        self.bus_page=QtWidgets.QWidget()
        bus_layout=QtWidgets.QVBoxLayout(self.bus_page)
        self.bus_status=label("Exécuter un scénario pour afficher les résultats.","heading",True)
        bus_layout.addWidget(self.bus_status)
        self.bus_table=QtWidgets.QTableWidget()
        self.bus_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.bus_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.bus_table.verticalHeader().hide()
        bus_layout.addWidget(self.bus_table)
        self.tabs.addTab(self.bus_page,"Transactions")
        self._displayed_bus=None
        cv.addWidget(self.tabs,4)
        controls=QtWidgets.QHBoxLayout()
        controls.addWidget(label("Fenêtre"))
        self.window=QtWidgets.QComboBox()
        for name,val in [("Auto",0.0),("20 ms",.02),("100 ms",.1),("1 s",1.),("3 s",3.)]:
            self.window.addItem(name,val)
        controls.addWidget(self.window)
        self.export=QtWidgets.QPushButton("CSV"); self.export.setToolTip("Exporter la capture simulée CSV")
        self.verify=QtWidgets.QPushButton("Tester modèle")
        self.import_capture=QtWidgets.QPushButton("Importer JSON"); self.import_capture.setToolTip("Analyser une capture logique, PWM ou analogique JSON")
        self.demo_assessment=QtWidgets.QPushButton("Démo évaluation")
        self.import_capture.setVisible(self.role!="STUDENT")
        self.demo_assessment.setVisible(self.role!="STUDENT")
        self.demo_assessment.setToolTip("Campagnes synthétiques sans carte ni import manuel")
        controls.addStretch()
        controls.addWidget(self.export); controls.addWidget(self.verify); controls.addWidget(self.import_capture)
        controls.addWidget(self.demo_assessment)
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
        self.pot_label=label("Potentiomètre virtuel","subtle")
        self.pot=QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.pot.setRange(0,1000)
        self.pot.setAccessibleName("Potentiomètre virtuel")
        rv.addWidget(self.pot_label); rv.addWidget(self.pot)
        self.button=QtWidgets.QPushButton("Bouton virtuel : OFF")
        self.button.setCheckable(True)
        rv.addWidget(self.button)
        self.momentary=QtWidgets.QPushButton("Appuyer et maintenir")
        self.momentary.setAccessibleName("Bouton poussoir virtuel momentané")
        rv.addWidget(self.momentary)
        self.wave=QtWidgets.QComboBox(); self.wave.addItems(["DC","Sinus","Triangle","Carré","Rampe"])
        self.wavehz=QtWidgets.QDoubleSpinBox(); self.wavehz.setRange(.1,20); self.wavehz.setValue(1); self.wavehz.setSuffix(" Hz")
        self.generator_title=label("Générateur de signaux","heading")
        rv.addWidget(self.generator_title); rv.addWidget(self.wave)
        self.wavefreq_label=label("Fréquence","subtle")
        self.waveamp_label=label("Amplitude crête","subtle")
        self.waveduty_label=label("Rapport carré","subtle")
        self.waveamp=QtWidgets.QDoubleSpinBox(); self.waveamp.setRange(0,1.4); self.waveamp.setDecimals(2)
        self.waveamp.setSingleStep(.05); self.waveamp.setValue(.2); self.waveamp.setSuffix(" V")
        self.waveduty=QtWidgets.QDoubleSpinBox(); self.waveduty.setRange(5,95); self.waveduty.setValue(50); self.waveduty.setSuffix(" %")
        self.wavehz.setKeyboardTracking(False); self.waveamp.setKeyboardTracking(False); self.waveduty.setKeyboardTracking(False)
        for lab,widget in ((self.wavefreq_label,self.wavehz),(self.waveamp_label,self.waveamp),(self.waveduty_label,self.waveduty)):
            row=QtWidgets.QHBoxLayout();row.addWidget(lab,1);row.addWidget(widget);rv.addLayout(row)
        self.wave_limits=label("", "mode", True);rv.addWidget(self.wave_limits)
        rv.addWidget(label("Sorties observées / modèle","heading"))
        self.component_title=label("Composant virtuel","heading",True); rv.addWidget(self.component_title)
        self.component=OutputComponent(); rv.addWidget(self.component)
        self.motor_load_label=label("Couple résistant (mN·m)","subtle",True)
        self.motor_load=QtWidgets.QDoubleSpinBox()
        self.motor_load.setRange(0,30);self.motor_load.setDecimals(1)
        self.motor_load.setSingleStep(2);self.motor_load.setKeyboardTracking(False)
        rv.addWidget(self.motor_load_label);rv.addWidget(self.motor_load)
        self.motor_speed_title=label("Moteur DC — vitesse","heading",True);rv.addWidget(self.motor_speed_title)
        self.motor_component=OutputComponent();rv.addWidget(self.motor_component)
        self.ambient_label=label("Température ambiante virtuelle (°C)","subtle",True)
        self.ambient=QtWidgets.QDoubleSpinBox()
        self.ambient.setRange(15,35);self.ambient.setDecimals(1);self.ambient.setValue(25)
        self.ambient.setSingleStep(1);self.ambient.setKeyboardTracking(False)
        rv.addWidget(self.ambient_label);rv.addWidget(self.ambient)
        self.heater_label=label("Chauffage : —","heading",True);rv.addWidget(self.heater_label)
        self.bus_secondary_label=label("Paramètre secondaire","subtle",True)
        self.bus_secondary=QtWidgets.QDoubleSpinBox();self.bus_secondary.setKeyboardTracking(False)
        rv.addWidget(self.bus_secondary_label);rv.addWidget(self.bus_secondary)
        self.bus_fault=QtWidgets.QCheckBox("Injecter un défaut")
        self.bus_run=QtWidgets.QPushButton("Exécuter le scénario")
        self.bus_run.setObjectName("primary")
        rv.addWidget(self.bus_fault);rv.addWidget(self.bus_run)
        self.readouts=label("—",wrap=True); rv.addWidget(self.readouts)
        rv.addStretch(1)
        self.build_real_workspace()
        right_scroll=QtWidgets.QScrollArea();right_scroll.setWidgetResizable(True)
        right_scroll.setWidget(right);right_scroll.setMinimumWidth(265)
        right_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        split.addWidget(right_scroll)
        split.setSizes([275,665,285])
        split.setStretchFactor(1,1)
        self.tp_list.currentItemChanged.connect(self.change_profile)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.arm.clicked.connect(self.arm_session)
        self.start.clicked.connect(self.start_session)
        self.stop.clicked.connect(lambda: self.stop_session(capture=True))
        self.value.valueChanged.connect(self.change_value)
        self.pot.valueChanged.connect(self.change_pot)
        self.momentary.pressed.connect(lambda:self.set_momentary(True))
        self.momentary.released.connect(lambda:self.set_momentary(False))
        self.button.toggled.connect(self.toggle_button)
        self.wave.currentTextChanged.connect(self.change_generator)
        self.wavehz.valueChanged.connect(self.change_generator)
        self.waveamp.valueChanged.connect(self.change_generator)
        self.waveduty.valueChanged.connect(self.change_generator)
        self.window.currentIndexChanged.connect(self.redraw)
        self.tabs.currentChanged.connect(self.redraw)
        self.motor_load.valueChanged.connect(self.change_motor_load)
        self.ambient.valueChanged.connect(self.change_ambient)
        self.bus_run.clicked.connect(self.run_bus)
        self.export.clicked.connect(self.do_export)
        self.verify.clicked.connect(self.do_verify)
        self.import_capture.clicked.connect(self.do_import_capture)
        self.demo_assessment.clicked.connect(self.do_demo_assessment)
        self.port.currentIndexChanged.connect(self.port_changed)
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

    def build_real_workspace(self):
        page=QtWidgets.QWidget()
        self.pages.addWidget(page)
        layout=QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(12)
        self.port_panel, pvl=panel()
        pvl.addWidget(label("Connexion à la carte HIL","instrumentTitle"))
        row=QtWidgets.QHBoxLayout()
        self.port=QtWidgets.QComboBox()
        row.addWidget(self.port,1)
        self.refresh=QtWidgets.QPushButton("Actualiser les ports")
        self.connect=QtWidgets.QPushButton("Identifier HIL (HELLO)")
        self.connect.setObjectName("primary")
        row.addWidget(self.refresh); row.addWidget(self.connect)
        pvl.addLayout(row)
        self.real_result=label("Aucun port ouvert.","subtle",True)
        pvl.addWidget(self.real_result)
        layout.addWidget(self.port_panel)
        layout.addWidget(label("Instruments de diagnostic","heading"))
        scroll=QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        content=QtWidgets.QWidget()
        grid=QtWidgets.QGridLayout(content)
        grid.setContentsMargins(0,0,0,0)
        grid.setSpacing(10)
        grid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        specs=[
            ("capture_d1","NUMÉRIQUE · LECTURE SEULE","Analyseur logique D1",
             "PC7 · observation lente. DUT uniquement avec voie protégée vérifiée.","Ouvrir D1"),
            ("capture_buffered","NUMÉRIQUE · HIL SEULE","Analyseur tamponné",
             "B1 · 12 000 points à 1 kHz nominal. Aucun câble externe.","Ouvrir B1"),
            ("pwm_measure","PWM · BOUCLE LOCALE","Fréquencemètre PWM",
             "D13 (PA5) → 1–4,7 kΩ → D7 (PA8). DUT déconnectée.","Ouvrir PWM"),
            ("analog_measure","ANALOGIQUE · BOUCLE LOCALE","Oscilloscope ADC / DAC",
             "A2 (PA4) → 1–4,7 kΩ → A0 (PA0). DUT déconnectée.","Ouvrir oscilloscope"),
            ("tp02_real","TP02 · PROTECTION REQUISE","Recette bidirectionnelle",
             "Deux voies protégées et vérifiées requises. Deux résistances seules ne suffisent pas.","Ouvrir TP02"),
        ]
        for index,(attr,kind,title,description,action) in enumerate(specs):
            card, body=panel()
            body.setContentsMargins(10,9,10,9); body.setSpacing(5)
            body.addWidget(label(kind,"instrumentKind",True))
            body.addWidget(label(title,"instrumentTitle",True))
            body.addWidget(label(description,"subtle",True))
            button=QtWidgets.QPushButton(action)
            setattr(self,attr,button)
            body.addWidget(button)
            grid.addWidget(card,index//3,index%3)
        card,body=panel()
        body.setContentsMargins(10,9,10,9); body.setSpacing(5)
        body.addWidget(label("HORS LIGNE","instrumentKind"))
        body.addWidget(label("Analyse de captures","instrumentTitle"))
        body.addWidget(label("Importer une capture D1, logique, PWM ou ADC/DAC. Aucun accès au port.","subtle",True))
        self.real_import=QtWidgets.QPushButton("Analyser capture JSON")
        self.real_import.clicked.connect(self.do_import_capture)
        body.addWidget(self.real_import)
        grid.addWidget(card,1,2)
        for column in range(3): grid.setColumnStretch(column,1)
        scroll.setWidget(content)
        layout.addWidget(scroll,1)
        layout.addWidget(label("En cas de CAPTURE_FAILED puis BAD_STATE : arrêter l’essai, vérifier le montage hors tension, puis réinitialiser la HIL. Le firmware 0.31.0 expose SAFE/FAULT après identification ; 0.22.0 ne l’expose pas.","mode",True))
        self.real_log=QtWidgets.QPlainTextEdit()
        self.real_log.setReadOnly(True)
        self.real_log.document().setMaximumBlockCount(80)
        self.real_log.setMaximumHeight(62)
        self.real_log.setPlaceholderText("Journal de session")
        layout.addWidget(self.real_log)

    def add_log(self, msg):
        self.log.appendPlainText(f"[{self.sim.t:7.3f} s] {msg}")
        if hasattr(self,"real_log"): self.real_log.appendPlainText(msg)

    def is_real(self):
        return self.role!="STUDENT" and self.mode.currentIndex()==1

    def change_profile(self,item,old=None):
        if item is None: return
        self.clear_notebook_binding()
        self.stop_session()
        self.sim.configure(self.catalog[item.data(QtCore.Qt.ItemDataRole.UserRole)])
        p=self.sim.profile
        self._updating=True
        self.active_tp.setText(f"{p.id} — {p.title}")
        self.objective.setText(p.objective)
        self.wiring.setText(p.wiring if p.id in (*SCENARIO_IDS,"TP06S","TP07R","TP07T") else p.wiring+"\nSchéma à respecter en mode réel après qualification.")
        self.expected.setText(p.expected)
        self.control_title.setText("Consigne du DUT de référence (simulation)" if p.control in ("dac_op","frequency") and p.id!="TP05" else "Stimulus HIL virtuel")
        self.value.setDecimals(0 if p.control in ("byte","event_period") else 2)
        self.value.setRange(*p.limits); self.value.setValue(p.default); self.value.setSuffix(" "+p.unit)
        self.value.setSingleStep(1 if p.control=="temperature" else 5 if p.control=="angle" else (.1 if p.unit=="V" else (100 if p.limits[1]>=100 else .5)))
        if p.id=="TP09": self.control_title.setText("Premier palier S1 (V)")
        if p.id=="TP10": self.control_title.setText("Premier octet TX (décimal)")
        if p.id=="TP11": self.control_title.setText("Température du capteur virtuel")
        if p.id=="TP12": self.control_title.setText("Octet à écrire (décimal)")
        if p.control in ("byte","event_period"): self.value.setSingleStep(1)
        if p.id=="TP13": self.control_title.setText("Distance de l’obstacle virtuel")
        if p.id=="TP15": self.control_title.setText("Consigne du PID de référence")
        if p.id=="TP16": self.control_title.setText("Intervalle entre événements G1")
        self.reset_bus_controls(p.id)
        if p.control=="angle": self.control_title.setText("Consigne angulaire du DUT de référence")
        if p.control=="temperature": self.control_title.setText("Consigne thermique du DUT de référence")
        self.button.setChecked(False)
        self.sync_pot()
        self.button.setText("Bouton virtuel : OFF")
        self.reset_generator_controls()
        self.motor_load.setValue(0)
        self.ambient.setValue(25)
        self._updating=False
        self.add_log(f"Profil {p.id} configuré")
        self.update_controls(); self.redraw()

    def change_mode(self):
        if self.role=="STUDENT" and self.mode.currentIndex()!=0:
            self.mode.blockSignals(True);self.mode.setCurrentIndex(0);self.mode.blockSignals(False)
        self.clear_notebook_binding()
        self.stop_session()
        self.sim.configure(self.sim.profile)
        self._updating=True
        self.value.setValue(self.sim.value)
        self.sync_pot()
        self.button.setChecked(False)
        self.reset_generator_controls()
        self.motor_load.setValue(0)
        self.ambient.setValue(25)
        self._updating=False
        self.pages.setCurrentIndex(int(self.is_real()))
        if self.is_real():
            self.banner.setText("RÉEL — banc non qualifié • stimulation générale interdite ; recettes locales ou protégées uniquement.")
            self.refresh_ports()
        else:
            self.banner.setText("SIMULATION — DUT de référence modélisée. Aucun signal physique.")
        self.update_controls(); self.redraw()

    def update_controls(self):
        sim=not self.is_real()
        p=self.sim.profile
        self.status.setText(self.sim.state.value if sim else "Non qualifié · verrouillé")
        self.tp_list.setEnabled(sim and self.sim.state not in (State.ARMED,State.RUNNING))
        self.notebook_button.setEnabled(self.role=="STUDENT" and sim and self.worker is None and self.sim.state not in (State.ARMED,State.RUNNING))
        self.detach_notebook.setEnabled(self.notebook_button.isEnabled())
        self.arm.setEnabled(sim and self.sim.state in (State.SAFE,State.CONFIGURED))
        self.start.setEnabled(sim and self.sim.state==State.ARMED)
        self.stop.setEnabled(sim and self.sim.state in (State.ARMED,State.RUNNING))
        for button in (self.arm,self.start,self.stop): button.setVisible(sim)
        self.value.setVisible(p.control!="button"); self.value.setEnabled(sim)
        self.button.setVisible(p.control=="button"); self.button.setEnabled(sim)
        self.momentary.setVisible(p.control=="button"); self.momentary.setEnabled(sim)
        for widget in (self.pot_label,self.pot):
            widget.setVisible(p.control in ("voltage","dac_op","angle","temperature")); widget.setEnabled(sim)
        self.pot_label.setText("Consigne thermique" if p.control=="temperature" else "Consigne angulaire" if p.control=="angle" else ("Potentiomètre virtuel" if p.control=="voltage" else "Consigne DAC virtuelle"))

        self.update_generator_controls()
        motor=sim and p.id=="TP06"
        self.tabs.setTabVisible(2,motor)
        self.tabs.setTabVisible(3,motor)
        self.tabs.setTabVisible(4,sim and p.id=="TP06S")
        self.tabs.setTabVisible(5,sim and p.id in ("TP07T","TP15"))
        self.tabs.setTabText(5,"Régulation PID" if p.id=="TP15" else "Thermostat")
        self.tabs.setTabVisible(1,p.id not in ("TP07R","TP09","TP15"))
        bus=sim and p.id in SCENARIO_IDS
        self.tabs.setTabVisible(6,bus)
        self.tabs.setTabText(6,"Résultats" if p.id in ADVANCED_IDS else "Transactions")
        for w in (self.bus_secondary_label,self.bus_secondary):
            w.setVisible(bus and p.id in ("TP09","TP12"));w.setEnabled(bus)
        for w in (self.bus_fault,self.bus_run): w.setVisible(bus);w.setEnabled(bus and self.sim.state==State.RUNNING)
        for widget in (self.ambient_label,self.ambient,self.heater_label):
            widget.setVisible(sim and p.id=="TP07T");widget.setEnabled(sim and p.id=="TP07T")
        for widget in (self.motor_load_label,self.motor_load,self.motor_speed_title,self.motor_component):
            widget.setVisible(motor);widget.setEnabled(motor)
        self.export.setEnabled(sim and self.sim.state in (State.ARMED,State.RUNNING) and (not bus or self.sim.bus_result is not None))
        self.verify.setEnabled(sim)
        self.pedagogy_button.setEnabled(self.identity is not None and self.worker is None and self.sim.state not in (State.ARMED,State.RUNNING))
        available=(not sim) and self.worker is None and bool(self.port.currentData())
        self.mode.setEnabled(self.role!="STUDENT" and self.worker is None)
        self.port.setEnabled(self.worker is None)
        self.connect.setEnabled(available)
        self.refresh.setEnabled(self.worker is None)
        self.capture_d1.setEnabled(available)
        self.capture_buffered.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.pwm_measure.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.analog_measure.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))
        self.tp02_real.setEnabled((not sim) and self.worker is None and bool(self.port.currentData()))

    def arm_session(self):
        if self.is_real(): return
        if self.sim.state==State.SAFE:
            value=self.sim.value; wave=self.sim.generator; hz=self.sim.generator_hz
            amp=self.sim.generator_amplitude; duty=self.sim.generator_duty; load=self.sim.motor.load; ambient=self.sim.thermal.ambient
            self.sim.configure(self.sim.profile)
            self.sim.set_value(value)
            if self.sim.profile.id in ("TP06","TP07","TP07R"):
                self.sim.set_generator(wave,hz,amp,duty)
            if self.sim.profile.id=="TP06": self.sim.set_motor_load(load)
            if self.sim.profile.id=="TP07T": self.sim.set_ambient(ambient)
        self.sim.arm(); self.last_recorded=False
        self.add_log("Armement virtuel"); self.update_controls(); self.redraw()

    def start_session(self):
        if self.is_real(): return
        self.sim.start(); self.timer.start(); self.add_log("Acquisition simulée démarrée")
        self.update_controls()

    def stop_session(self,capture=False):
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
        capture_error=None
        if was_running and capture and self.notebook_binding and not self.is_real():
            try:
                store,row=self.notebook_binding
                window=self.window.currentData() or None
                shot=self.sim.snapshot(window_s=window,rate_hz=100000 if self.sim.profile.id in ("TP04","TP05","TP06","TP06S") else 20000)
                row=store.attach_simulation(row["id"],row["revision"],self.sim,shot)
                self.notebook_binding=(store,row)
                self.add_log("Capture de simulation enregistrée dans le carnet lié.")
            except Exception as exc:
                self.add_log(f"Capture carnet non enregistrée : {exc}")
                capture_error=str(exc)
        self.sim.stop()
        if was_running: self.add_log("Arrêt virtuel")
        self.update_controls()
        self.redraw()
        if capture_error:QtWidgets.QMessageBox.warning(self,"Capture carnet",capture_error)

    def change_value(self,v):
        if self._updating or self.is_real(): return
        self.sim.set_value(v); self.sync_pot(); self.update_generator_controls(); self.redraw()

    def sync_pot(self):
        lo,hi=self.sim.profile.limits
        self.pot.blockSignals(True)
        self.pot.setValue(round(1000*(self.value.value()-lo)/(hi-lo)))
        self.pot.blockSignals(False)

    def change_pot(self,position):
        if self._updating or self.is_real() or self.sim.profile.control not in ("voltage","dac_op","angle","temperature"): return
        lo,hi=self.sim.profile.limits
        self.value.setValue(lo+(hi-lo)*position/1000)
        self.sync_pot()

    def set_momentary(self,pressed):
        if self._updating or self.is_real() or self.sim.profile.control!="button": return
        self.button.setChecked(pressed)

    def toggle_button(self,checked):
        self.button.setText("Bouton virtuel : ON" if checked else "Bouton virtuel : OFF")
        if not self._updating and not self.is_real() and self.sim.profile.control=="button":
            self.sim.set_value(int(checked)); self.redraw()

    def reset_generator_controls(self):
        self.wave.setCurrentText("DC"); self.wavehz.setValue(1)
        self.waveamp.setValue(.2); self.waveduty.setValue(50)

    def update_generator_controls(self):
        wave=self.sim.profile.id in ("TP06","TP07","TP07R")
        alternating=wave and self.wave.currentText()!="DC"
        square=wave and self.wave.currentText()=="Carré"
        if wave: self.control_title.setText("Décalage / tension DC (V)")
        for widget,visible in ((self.generator_title,wave),(self.wave,wave),
             (self.wavefreq_label,alternating),(self.wavehz,alternating),
             (self.waveamp_label,alternating),(self.waveamp,alternating),
             (self.waveduty_label,square),(self.waveduty,square),(self.wave_limits,wave)):
            widget.setVisible(visible);widget.setEnabled(not self.is_real())
        self.wave_limits.setText("Écrêtage virtuel : 0,2–3,0 V" if wave and self.sim.generator_clips() else
                                 "Plage du modèle : 0,2–3,0 V")

    def change_generator(self,*args):
        if self._updating or self.is_real() or self.sim.profile.id not in ("TP06","TP07","TP07R"): return
        self.sim.set_generator(self.wave.currentText(),self.wavehz.value(),self.waveamp.value(),self.waveduty.value())
        self.update_generator_controls();self.redraw()

    def change_motor_load(self,value):
        if self._updating or self.is_real() or self.sim.profile.id!="TP06": return
        self.sim.set_motor_load(value/1000);self.redraw()

    def reset_bus_controls(self,profile):
        self.bus_fault.setChecked(False)
        if profile=="TP09":
            self.bus_secondary_label.setText("Second palier S2 (V)")
            self.bus_secondary.setDecimals(2);self.bus_secondary.setRange(.2,3);self.bus_secondary.setValue(2.5)
            self.bus_secondary.setSingleStep(.1);self.bus_fault.setText("Simuler un bloc perdu")
        elif profile=="TP12":
            self.bus_secondary_label.setText("Adresse mémoire (décimal)")
            self.bus_secondary.setDecimals(0);self.bus_secondary.setRange(0,255);self.bus_secondary.setValue(42)
            self.bus_secondary.setSingleStep(1);self.bus_fault.setText("Lire une mauvaise adresse")
        elif profile=="TP11":self.bus_fault.setText("Simuler un NACK adresse")
        elif profile=="TP10":self.bus_fault.setText("Corrompre un octet RX")
        elif profile=="TP13":self.bus_fault.setText("Simuler une absence d’écho")
        elif profile=="TP14":self.bus_fault.setText("Injecter une impulsion de 2,5 ms")
        elif profile=="TP15":self.bus_fault.setText("Désactiver le chauffage virtuel")
        elif profile=="TP16":self.bus_fault.setText("Surcharger le 51e événement")

    def run_bus(self):
        if self.is_real() or self.sim.state!=State.RUNNING: return
        try:
            self.sim.run_bus(self.bus_secondary.value(),self.bus_fault.isChecked())
        except (ValueError,RuntimeError) as exc:
            self.bus_status.setText(str(exc));return
        self.tabs.setCurrentIndex(5 if self.sim.profile.id=="TP15" else 6);self.redraw()

    def change_ambient(self,value):
        if self._updating or self.is_real() or self.sim.profile.id!="TP07T": return
        self.sim.set_ambient(value);self.redraw()

    def on_tick(self):
        if self.is_real(): return
        self.sim.advance(.05)
        if self.sim.profile.id not in SCENARIO_IDS:self.redraw()

    def redraw(self,*args):
        if self.is_real():
            self.scope.clear(); self.logic.clear(); self.metrics.setText("Mesures physiques indisponibles")
            self.readouts.setText("Mode réel verrouillé")
            self.last_snapshot=None
            self.component.set_reading(reading_for(self.sim.profile.id,None))
            self.motor_curve.setData([],[])
            self.enc_a.setData([],[]);self.enc_b.setData([],[])
            self.servo_target.setData([],[]);self.servo_position.setData([],[])
            self.thermal_target.setData([],[]);self.thermal_temp.setData([],[]);self.thermal_ambient.setData([],[])
            self.heater_label.setText("Chauffage : —")
            self.bus_table.setRowCount(0);self._displayed_bus=None
            self.motor_component.set_reading(motor_reading(None))
            return
        window=self.window.currentData() if hasattr(self,"window") else 0
        shot=self.sim.snapshot(window_s=window or None,rate_hz=100000 if self.sim.profile.id in ("TP04","TP05","TP06","TP06S") else 20000)
        self.last_snapshot=shot
        component=reading_for(self.sim.profile.id,shot)
        self.component_title.setText(component.title)
        self.component.set_reading(component)
        is_motor=self.sim.profile.id=="TP06"
        self.motor_component.set_reading(motor_reading(shot if is_motor else None))
        if is_motor and shot.measurements:
            times,speed,_=zip(*self.sim.motor_history)
            self.motor_curve.setData(times,speed)
        else:
            self.motor_curve.setData([],[])
        encoder_tab=is_motor and self.tabs.currentIndex()==3
        servo_tab=self.sim.profile.id=="TP06S" and self.tabs.currentIndex()==4
        if encoder_tab and self.sim.state==State.RUNNING:
            enc=self.sim.encoder_snapshot()
            self.enc_a.setData(enc.time_axis,enc.traces["ENC_A"]/3.3)
            self.enc_b.setData(enc.time_axis,2+enc.traces["ENC_B"]/3.3)
        else:
            self.enc_a.setData([],[]);self.enc_b.setData([],[])
        if self.sim.profile.id=="TP06S" and shot.measurements:
            ts,targets,positions=zip(*self.sim.servo_history)
            self.servo_target.setData(ts,targets);self.servo_position.setData(ts,positions)
        else:
            self.servo_target.setData([],[]);self.servo_position.setData([],[])
        thermal_tab=self.sim.profile.id=="TP07T" and self.tabs.currentIndex()==5
        if self.sim.profile.id=="TP07T" and shot.measurements:
            ts,targets,temps,amb,_,_,_=zip(*self.sim.thermal_history)
            self.thermal_target.setData(ts,targets);self.thermal_temp.setData(ts,temps);self.thermal_ambient.setData(ts,amb)
            self.heater_label.setText("Chauffage : "+("ON" if self.sim.thermal.heater else "OFF"))
        elif self.sim.profile.id=="TP15" and shot.measurements:
            ts=shot.time_axis; target=shot.measurements["Consigne"][0]
            self.thermal_target.setData(ts,[target]*len(ts));self.thermal_temp.setData(ts,shot.traces["PID_SENSOR"]*100/3.3);self.thermal_ambient.setData(ts,[25.]*len(ts))
        else:
            self.thermal_target.setData([],[]);self.thermal_temp.setData([],[]);self.thermal_ambient.setData([],[])
            self.heater_label.setText("Chauffage : —")
        self.scope.clear(); self.logic.clear()
        metric_lines=[]
        plot_idx=0
        for k,y in shot.traces.items():
            color=COLORS.get(k,"white")
            self.scope.plot(shot.time_axis,y,pen=pg.mkPen(color,width=2),name=("PWM : tension équivalente" if k=="PID_PWM_AVG" else k))
            if k not in ANALOG_CHANNELS:
                logic_y=(y>1.65).astype(float)+plot_idx*1.4
                if not math.isfinite(float(y[-1])): logic_y[:]=float("nan")
                self.logic.plot(shot.time_axis,logic_y,pen=pg.mkPen(color,width=2),name=k)
                plot_idx+=1
            m=measure(shot.time_axis,y)
            if m is not None:
                desc=f"{k}: moy {m.mean_v:.2f} V · RMS {m.rms_v:.2f} V"
                if m.frequency_hz is not None: desc+=f" · {m.frequency_hz:.1f} Hz"
                if m.duty_pct is not None and k not in ANALOG_CHANNELS: desc+=f" · {m.duty_pct:.1f} %"
                metric_lines.append(desc)
        bus=self.sim.profile.id in SCENARIO_IDS
        result=self.sim.bus_result if bus and self.sim.state==State.RUNNING else None
        if result is not self._displayed_bus:
            self._displayed_bus=result
            self.bus_table.setRowCount(0)
            if result:
                self.bus_table.setColumnCount(len(result.headings));self.bus_table.setHorizontalHeaderLabels(result.headings)
                self.bus_table.setRowCount(len(result.rows))
                for i,row in enumerate(result.rows):
                    for j,value in enumerate(row):self.bus_table.setItem(i,j,QtWidgets.QTableWidgetItem(str(value)))
                self.bus_status.setText(f"{result.status} — {result.summary}")
                self.add_log(f"{self.sim.profile.id} : {result.status} — {result.summary}")
            else:self.bus_status.setText("Exécuter un scénario pour afficher les résultats.")
        if bus and result is None: self.bus_status.setText("Exécuter un scénario pour afficher les résultats.")
        self.scope.setLabel("bottom","Temps scénario (s)" if self.sim.profile.id in ADVANCED_IDS else "Temps transaction (s)" if bus else "Temps (s)")
        self.logic.setLabel("bottom","Temps scénario (s)" if self.sim.profile.id in ADVANCED_IDS else "Temps transaction (s)" if bus else "Temps (s)")
        motor_tab=is_motor and self.tabs.currentIndex()==2
        self.window.setEnabled(not (motor_tab or encoder_tab or servo_tab or thermal_tab or bus))
        self.export.setToolTip("Exporter vitesse et courant simulés (historique moteur)" if motor_tab else "Exporter la capture électrique simulée CSV")
        if bus:
            self.metrics.setText(("SIMULATION · "+result.status+" · "+result.summary) if result else "Simulation : armer, démarrer, exécuter le scénario.")
            self.export.setToolTip("Exporter les résultats ou la trace de référence")
            self.export.setEnabled(result is not None)
        elif encoder_tab and shot.measurements:
            m=shot.measurements
            self.metrics.setText(f"Encodeur idéal 20 cycles/tr · A/B {m['Fréquence A/B'][0]:.2f} Hz · compteur x4 {m['Encodeur x4'][0]:.0f} · fenêtre 20 ms")
            self.export.setToolTip("Exporter les voies A/B simulées")
        elif servo_tab and shot.measurements:
            m=shot.measurements
            self.metrics.setText(f"Servo simulé : consigne {m['Consigne servo'][0]:.1f}° · position {m['Position servo'][0]:.1f}° · impulsions {m['Impulsion servo'][0]:.3f} ms à 50 Hz")
            self.export.setToolTip("Exporter consigne et position simulées")
        elif thermal_tab and shot.measurements:
            q=self.sim.thermal
            self.metrics.setText(f"Thermostat simulé : {q.temperature:.2f} °C · ADC {q.adc} · chauffage {'ON' if q.heater else 'OFF'} · échantillonnage de commande 100 ms")
            self.export.setToolTip("Exporter l’historique thermique simulé")
        elif motor_tab and shot.measurements:
            self.metrics.setText(f"Moteur simulé : {self.sim.motor.rpm:.1f} tr/min · {self.sim.motor.current:.3f} A · charge {self.sim.motor.load*1000:.1f} mN·m")
        else:
            self.metrics.setText("Échantillons simulés :\n"+"\n".join(metric_lines) if metric_lines else "Mesures sur échantillons : —")
        self.readouts.setText("\n".join(f"{k}: {v:.2f} {u}" for k,(v,u) in shot.measurements.items()) or "—")
    def do_export(self):
        if self.is_real() or not self.last_snapshot: return
        motor=self.sim.profile.id=="TP06" and self.tabs.currentIndex()==2
        encoder=self.sim.profile.id=="TP06" and self.tabs.currentIndex()==3
        servo=self.sim.profile.id=="TP06S" and self.tabs.currentIndex()==4
        thermal=self.sim.profile.id=="TP07T" and self.tabs.currentIndex()==5
        bus=self.sim.profile.id in SCENARIO_IDS and (self.tabs.currentIndex()==6 or (self.sim.profile.id=="TP15" and self.tabs.currentIndex()==5))
        if self.sim.profile.id in SCENARIO_IDS and self.sim.bus_result is None:return
        if encoder and self.sim.state!=State.RUNNING: return
        filename=("TP06_moteur_simulation.csv" if motor else "TP06_encodeur_simulation.csv" if encoder else
                  "TP06S_servo_simulation.csv" if servo else "TP07T_thermostat_simulation.csv" if thermal else f"{self.sim.profile.id}_simulation.csv")
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter capture simulée",filename,"CSV (*.csv)")
        if path:
            try:
                dbs=(self.db_path,self.db_path.with_name(self.db_path.stem+"-pedagogy.sqlite3"))
                if Path(path).resolve() in {Path(str(db)+suffix).resolve() for db in dbs for suffix in ("","-wal","-shm","-journal")}:
                    raise OSError("Export interdit vers une base du laboratoire")
                if bus: export_bus_csv(path,self.sim.profile.id,self.sim.bus_result)
                elif motor: export_motor_csv(path,self.sim.motor_history)
                elif encoder: export_csv(path,self.sim.encoder_snapshot(),"TP06")
                elif servo: export_servo_csv(path,self.sim.servo_history)
                elif thermal: export_thermal_csv(path,self.sim.thermal_history)
                else: export_csv(path,self.last_snapshot,self.sim.profile.id)
                self.add_log("CSV simulé exporté")
            except OSError as exc:
                self.add_log(str(exc))

    def do_import_capture(self):
        if self.role=="STUDENT":return
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Analyser une capture logique externe","","JSON (*.json)")
        if path:
            try:
                with Path(path).open("rb") as stream:
                    raw=stream.read(MAX_BYTES+1)
                if len(raw)>MAX_BYTES:raise ValueError("Fichier trop volumineux")
                obj=json.loads(raw)
                if isinstance(obj,dict) and obj.get("format")==DIGITAL_FORMAT:
                    self.open_assessment_review(assess_digital_bytes(raw), path)
                    return
                if isinstance(obj,dict) and obj.get("format")==ADV_FORMAT:
                    self.open_assessment_review(assess_adv_bytes(raw), path)
                    return
                if isinstance(obj,dict) and obj.get("format")==BUS_FORMAT:
                    self.open_assessment_review(assess_bus_bytes(raw), path)
                    return
                if isinstance(obj,dict) and obj.get("format")==ANALOG_FORMAT:
                    self.open_assessment_review(assess_analog_bytes(raw), path)
                    return
                if isinstance(obj,dict) and obj.get("format")==PWM_FORMAT:
                    self.open_assessment_review(assess_bytes(raw), path)
                    return
                if isinstance(obj,dict) and "d1" in obj:
                    if len(raw)>1_000_000:raise ValueError("Rapport D1 trop volumineux")
                    from .sampled_review import SampledReview
                    dialog=SampledReview(obj,self)
                    dialog.exec()
                    if dialog.result:
                        r=dialog.result
                        self.add_log(f"D1 IMPORTÉ · {r['reference']} · {r['status']} · {r['detail']} (conditionnel)")
                    dialog.deleteLater()
                    return
                capture=parse_capture(obj); result=evaluate(capture)
                self.add_log(f"CAPTURE IMPORTÉE (origine non authentifiée) · {capture.profile} · {result.status} · {result.detail}")
            except (OSError,ValueError,TypeError) as exc:
                self.add_log(f"Capture refusée : {exc}")

    def open_assessment_review(self, result, path=None):
        if self.role=="STUDENT":return
        if result["profile"] in ("TP06","TP14"):
            from .pwm_review import PWMReview
            review=PWMReview(result,self,source_path=path)
        elif result["profile"] in ("TP01","TP02","TP03","TP04","TP05","TP09","TP13","TP15","TP16"):
            from .advanced_review import AdvancedReview
            review=AdvancedReview(result,self,source_path=path)
        elif result["profile"] in ("TP10","TP11","TP12"):
            from .bus_review import BusReview
            review=BusReview(result,self,source_path=path)
        else:
            from .analog_review import AnalogReview
            review=AnalogReview(result,self,source_path=path)
        review.exec();review.deleteLater()
        self.add_log(f"ÉVALUATION HORS LIGNE · {result['profile']} · {result['source']} · {result['status']}")

    def clear_notebook_binding(self):
        self.notebook_binding=None
        self.notebook_button.setText("Carnet TP")
        self.detach_notebook.hide()

    def open_notebook(self):
        from .access import NotebookAccess
        from .auth_ui import StudentDialog
        from .notebook_ui import NotebookDialog
        import sqlite3
        if self.role!="STUDENT" or self.is_real() or self.worker is not None or self.sim.state in (State.ARMED,State.RUNNING):return
        try:
            path=self.db_path.with_name(self.db_path.stem+"-pedagogy.sqlite3")
            store=NotebookAccess(path,self.auth,self.token)
            if self.notebook_binding:
                row=store.get(self.notebook_binding[1]["id"])
            else:
                chooser=StudentDialog(store,self);chooser.exec();row=chooser.row;chooser.deleteLater()
            if row is None:return
            dialog=NotebookDialog(store,row,self,allow_instruments=True,protected=(self.db_path,))
            dialog.exec();profile=dialog.instrument_profile;row=dialog.row;dialog.deleteLater()
            self.clear_notebook_binding()
            if profile and not self.is_real() and self.worker is None and self.sim.state not in (State.ARMED,State.RUNNING):
                for i in range(self.tp_list.count()):
                    if self.tp_list.item(i).data(QtCore.Qt.ItemDataRole.UserRole)==profile:
                        self.tp_list.setCurrentRow(i)
                        self.notebook_binding=(store,row)
                        self.notebook_button.setText(f"Carnet {row['code']} · {profile}")
                        self.detach_notebook.show()
                        self.add_log("Carnet lié : armer, démarrer, puis Arrêter pour enregistrer automatiquement la fenêtre simulée.")
                        break
        except (OSError,sqlite3.Error,ValueError) as exc:
            QtWidgets.QMessageBox.warning(self,"Carnet TP",str(exc))

    def open_research(self):
        if self.role!="TEACHER":return
        from .research_ui import ResearchDialog
        try:
            dialog=ResearchDialog(self.auth,self.token,self.db_path,self)
            dialog.exec();dialog.deleteLater()
        except Exception as exc:QtWidgets.QMessageBox.warning(self,"Recherche",str(exc))

    def open_pedagogy(self):
        if self.role=="STUDENT":
            self.open_notebook();return
        if self.role!="TEACHER":return
        from .pedagogy_ui import PedagogyDialog
        import sqlite3
        try:
            path=self.db_path.with_name(self.db_path.stem+"-pedagogy.sqlite3")
            dialog=PedagogyDialog(path,self,auth=self.auth,token=self.token)
            dialog.exec();dialog.deleteLater()
        except (OSError,sqlite3.Error,ValueError) as exc:
            QtWidgets.QMessageBox.warning(self,"Registre pédagogique",str(exc))

    def do_demo_assessment(self):
        if self.role=="STUDENT" or self.is_real():return
        from .assessment_demo import PROFILES,evaluate_demo
        options=[f"{p} — {label}" for p in PROFILES for label in ("nominal","défaut")]
        selected,ok=QtWidgets.QInputDialog.getItem(self,"Démonstration synthétique","Campagne (aucune carte)",options,0,False)
        if ok:
            index=options.index(selected)
            self.open_assessment_review(evaluate_demo(PROFILES[index//2],bool(index%2)))

    def do_verify(self):
        if self.is_real(): return
        results=verify_reference(self.sim.profile)
        self.add_log("TEST LOGICIEL DU MODÈLE — aucune validation matérielle")
        for c in results:
            self.add_log(("OK" if c.ok else "ÉCHEC")+" · "+c.label+" · "+c.detail)

    def port_changed(self, *_):
        self.real_result.setText("Port sélectionné, identification requise." if self.port.currentData()
                                 else "Sélectionner le port de la HIL.")
        self.update_controls()

    def refresh_ports(self):
        if self.role=="STUDENT" or self.worker is not None:
            return
        previous=self.port.currentData()
        self.port.blockSignals(True)
        self.port.clear()
        self.port.addItem("Sélectionner le port HIL",None)
        try:
            devices=ports()
            candidates=[]
            for device,description in devices:
                self.port.addItem(f"{device} — {description}",device)
                if "stlink" in (description or "").lower().replace("-","").replace(" ",""):
                    candidates.append(device)
            selected=previous if previous and self.port.findData(previous)>0 else (
                candidates[0] if len(candidates)==1 and previous is None else None)
            self.port.setCurrentIndex(max(0,self.port.findData(selected)))
            self.real_result.setText(f"{len(devices)} port(s) détecté(s). " +
                ("Identifier la HIL avant les essais." if selected else "Sélectionner explicitement la HIL."))
        except Exception as exc:
            self.real_result.setText(f"Erreur port : {exc}")
        finally:
            self.port.blockSignals(False)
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
        verdict=classify(caps)
        label={"SAFE_IDLE":"SAFE au repos","FAULT":"FAULT — réinitialisation après contrôle hors tension","BUSY":"Occupée — ne pas lancer un essai","UNKNOWN":"État interne non exposé","INVALID":"CAPS incohérente","NOT_READY":"Non disponible"}[verdict]
        self.real_result.setText(self.real_result.text()+" État : "+label+". Qualification électrique non acquise.")
        self.add_log("CAPS reçue (diagnostic) : "+verdict)

    def probe_failed(self,msg):
        self.real_result.setText("Diagnostic : "+msg)
        self.add_log("Diagnostic HIL non abouti.")

    def probe_finished(self):
        worker=self.worker
        self.worker=None
        if worker: worker.deleteLater()
        self.update_controls()

    def request_logout(self):
        self.logout_requested=True
        self.close()

    def change_account_password(self):
        if self.worker is not None or self.sim.state in (State.ARMED,State.RUNNING):
            QtWidgets.QMessageBox.information(self,"Compte","Arrêter l’expérience avant de changer le mot de passe.");return
        from .auth_ui import change_password_dialog
        if change_password_dialog(self.auth,self.token,self):self.request_logout()

    def closeEvent(self,event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait(3000)
            if self.worker.isRunning():
                self.add_log("Diagnostic en cours : fermeture différée.")
                self.logout_requested=False;event.ignore(); return
        self.stop_session()
        event.accept()

def main():
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    from .auth import AuthStore
    from .auth_ui import login_dialog,change_password_dialog
    import sqlite3
    app.setStyleSheet(STYLE)
    path=Path.home()/".stm32_hil"/"sessions.sqlite3"
    try:
        auth=AuthStore(path.with_name(path.stem+"-pedagogy.sqlite3"))
        while True:
            token=login_dialog(auth)
            if token is None:return 0
            try:
                if auth.identity(token,allow_change=True)["must_change"]:
                    change_password_dialog(auth,token)
                    continue
                win=LabWindow(path,auth,token);win.show()
                code=app.exec();restart=win.logout_requested
                win.deleteLater();app.processEvents()
                if not restart:return code
            finally:auth.logout(token)
    except (OSError,sqlite3.Error,ValueError) as exc:
        QtWidgets.QMessageBox.critical(None,"Authentification",str(exc))
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
