"""Presentation of reference-model outputs; this module never accesses a serial port."""
from dataclasses import dataclass
import math
from PySide6 import QtCore, QtGui, QtWidgets
from .simulation import Snapshot

@dataclass(frozen=True)
class ComponentReading:
    kind: str
    title: str
    channel: str
    value: float | None
    maximum: float
    unit: str

def reading_for(profile_id: str, shot: Snapshot | None) -> ComponentReading:
    # LED states follow the sampled endpoint, not the user's commanded input.
    specs={
        "TP01":("led","LED virtuelle","D1",1.,""),
        "TP02":("led","LED virtuelle","D1",1.,""),
        "TP03":("led","Témoin d’impulsion","P1",1.,""),
        "TP04":("frequency","Fréquence de référence","P1",2000.,"Hz"),
        "TP05":("frequency","Fréquence estimée (modèle)","G3",1000.,"Hz"),
        "TP06":("duty","Commande moteur (PWM)","P1",100.,"%"),
        "TP07":("adc","Code ADC de référence","S1",4095.,"LSB"),
        "TP08":("voltage","Voltmètre virtuel","A1",3.3,"V"),
        "TP06S":("servo","Servomoteur virtuel","Position",180.,"°"),
        "TP07R":("voltage","Tension du condensateur","RC_OUT",3.3,"V"),
        "TP07T":("temperature","Température virtuelle","Capteur",100.,"°C"),
        "TP09":("count","Blocs DMA reçus","DMA",100.,"blocs"),
        "TP10":("count","Octets UART comparés","UART",1000.,"octets"),
        "TP11":("count","Adresse I2C (décimal)","I2C",127.,""),
        "TP12":("count","Octet SPI relu","SPI",255.,"octet"),
        "TP13":("distance","Distance mesurée","Écho",100.,"cm"),
        "TP14":("servo","Angle décodé","PWM",180.,"°"),
        "TP15":("temperature","Température finale","PID",100.,"°C"),
        "TP16":("count","Événements traités","Ordonnanceur",100.,"événements"),
    }
    kind,title,channel,maximum,unit=specs[profile_id]
    value=None
    if shot and shot.measurements:
        if kind=="led":
            trace=shot.traces.get(channel)
            if trace is not None and len(trace) and math.isfinite(float(trace[-1])):
                value=float(trace[-1]>1.65)
        else:
            key={"TP04":"Fréquence de référence","TP05":"Estimation DUT simulée",
                 "TP06":"Commande moteur","TP07":"ADC DUT simulé","TP08":"DAC DUT simulé","TP06S":"Position servo","TP07R":"Sortie RC","TP07T":"Température","TP09":"Blocs reçus","TP10":"Octets comparés","TP11":"Adresse","TP12":"Lu","TP13":"Distance lue","TP14":"Angle décodé","TP15":"Température finale","TP16":"Événements traités"}[profile_id]
            entry=shot.measurements.get(key)
            if entry and math.isfinite(entry[0]):
                value=max(0.,min(maximum,float(entry[0])))
    return ComponentReading(kind,title,channel,value,maximum,unit)

def motor_reading(shot: Snapshot | None) -> ComponentReading:
    entry=shot.measurements.get("Vitesse moteur") if shot else None
    value=float(entry[0]) if entry and math.isfinite(entry[0]) else None
    return ComponentReading("rpm","Vitesse du moteur DC","Moteur",value,3000.,"tr/min")

class OutputComponent(QtWidgets.QWidget):
    """Graphical indicator driven solely by an immutable simulation snapshot."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.reading=reading_for("TP06",None)
        self.setMinimumHeight(108)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,QtWidgets.QSizePolicy.Policy.Fixed)
        self.setFixedHeight(116)
        self.setAccessibleName("Composant virtuel de sortie")
    def set_reading(self,reading):
        self.reading=reading
        self.setAccessibleDescription(f"{reading.title} : {self.value_text()}")
        self.update()
    def value_text(self):
        r=self.reading
        if r.value is None: return "Inactif"
        if r.kind=="led": return "ON" if r.value else "OFF"
        if r.kind=="adc": return f"{r.value:.0f} {r.unit}"
        return f"{r.value:.2f} {r.unit}"
    def paintEvent(self,event):
        r=self.reading
        p=QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        w=self.width()
        p.setPen(QtGui.QPen(QtGui.QColor("#344655")))
        p.setBrush(QtGui.QColor("#101b26"))
        p.drawRoundedRect(QtCore.QRectF(1,1,w-2,self.height()-2),8,8)
        p.setPen(QtGui.QColor("#aebfcf"))
        p.drawText(QtCore.QRectF(10,7,w-20,20),QtCore.Qt.AlignmentFlag.AlignLeft,r.channel+" · modèle")
        active=r.value is not None
        accent=QtGui.QColor("#55dbbd" if active else "#576673")
        if r.kind=="led":
            center=QtCore.QPointF(w/2,75)
            p.setPen(QtGui.QPen(QtGui.QColor("#617686"),2))
            p.setBrush(QtGui.QColor("#55db98" if active and r.value else "#283a39"))
            p.drawEllipse(center,17,17)
            if active and r.value:
                p.setPen(QtGui.QPen(QtGui.QColor("#8affc8"),2))
                for dx,dy in ((0,-1),(1,0),(-1,0),(0,1)):
                    p.drawLine(center+QtCore.QPointF(dx*20,dy*20),center+QtCore.QPointF(dx*24,dy*24))
            p.setPen(QtGui.QPen(QtGui.QColor("#8797a5"),2))
            p.drawLine(QtCore.QPointF(w/2-8,92),QtCore.QPointF(w/2-8,105))
            p.drawLine(QtCore.QPointF(w/2+8,92),QtCore.QPointF(w/2+8,105))
        elif r.kind=="servo":
            center=QtCore.QPointF(w/2,100)
            radius=min(42.,w/3)
            p.setPen(QtGui.QPen(QtGui.QColor("#64788a"),2))
            p.drawArc(QtCore.QRectF(center.x()-radius,center.y()-radius,2*radius,2*radius),0,180*16)
            if active:
                angle=math.radians(r.value)
                p.setPen(QtGui.QPen(accent,4))
                p.drawLine(center,center+QtCore.QPointF(radius*math.cos(angle),-radius*math.sin(angle)))
            p.setBrush(accent);p.drawEllipse(center,4,4)
        else:
            fraction=0 if not active else max(0.,min(1.,r.value/r.maximum))
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor("#263847"))
            bar=QtCore.QRectF(12,63,max(1,w-24),16)
            p.drawRoundedRect(bar,5,5)
            if fraction>0:
                p.setBrush(accent)
                p.drawRoundedRect(QtCore.QRectF(bar.x(),bar.y(),bar.width()*fraction,bar.height()),5,5)
            p.setPen(QtGui.QColor("#aebfcf"))
            p.drawText(QtCore.QRectF(12,83,w-24,20),QtCore.Qt.AlignmentFlag.AlignLeft,"0")
            p.drawText(QtCore.QRectF(12,83,w-24,20),QtCore.Qt.AlignmentFlag.AlignRight,f"{r.maximum:g} {r.unit}")
        p.setPen(accent)
        f=p.font(); f.setBold(True); f.setPointSize(14); p.setFont(f)
        p.drawText(QtCore.QRectF(10,27,w-20,27),QtCore.Qt.AlignmentFlag.AlignHCenter,self.value_text())
        p.end()
