"""Immutable catalog and input validation for the MVP."""
from dataclasses import dataclass
from importlib.resources import files
import json
import math

CHANNELS = {"S1":"HIL→DUT • DAC", "A1":"DUT→HIL • ADC",
            "P1":"DUT→HIL • capture", "G1":"HIL→DUT • GPIO",
            "G3":"HIL→DUT • timer", "D1":"DUT→HIL • GPIO"}
CONTROLS = {"button", "frequency", "voltage", "dac_op", "angle", "temperature", "byte", "sensor_temp", "distance", "pid_target", "event_period"}
EXPECTED = {
    "TP01":("frequency",("D1",)), "TP02":("button",("G1","D1")),
    "TP03":("button",("G1","P1")), "TP04":("frequency",("P1",)),
    "TP05":("frequency",("G3",)), "TP06":("voltage",("S1","P1")),
    "TP07":("voltage",("S1",)), "TP08":("dac_op",("A1",)), "TP06S":("angle",("P1",)),
    "TP07R":("voltage",("RC_IN","RC_OUT")), "TP07T":("temperature",("THERM_SENSOR","HEATER")),
    "TP09":("voltage",("S1_V","S2_V","ADC1_V","ADC2_V")), "TP10":("byte",("UART_TX","UART_RX")),
    "TP11":("sensor_temp",("I2C_SCL","I2C_SDA")), "TP12":("byte",("SPI_CS","SPI_SCK","SPI_MOSI","SPI_MISO")),
    "TP13":("distance",("US_TRIGGER","US_ECHO")), "TP14":("angle",("SERVO_PWM",)), "TP15":("pid_target",("PID_SENSOR","PID_PWM_AVG")), "TP16":("event_period",("TASK_10","TASK_100","RTOS_EVENT","RTOS_RESPONSE"))
}

@dataclass(frozen=True)
class Profile:
    id: str
    title: str
    objective: str
    channels: tuple[str,...]
    control: str
    default: float
    limits: tuple[float,float]
    unit: str
    expected: str
    wiring: str

    def validate_value(self, value: float) -> float:
        if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
            raise ValueError("Valeur numérique finie requise")
        if not self.limits[0] <= value <= self.limits[1]:
            raise ValueError("Valeur hors limites")
        if self.control in ("byte","event_period") and value!=int(value):
            raise ValueError("Valeur entière requise")
        if self.control == "button" and value not in (0,1):
            raise ValueError("État logique 0 ou 1 requis")
        return float(value)

def validate_profile(item: dict) -> Profile:
    needed = {"id","title","objective","channels","control","default","range","unit","expected","wiring"}
    if not isinstance(item,dict) or set(item) != needed:
        raise ValueError("Champs de profil invalides")
    if item["id"] not in EXPECTED or item["control"] not in CONTROLS:
        raise ValueError("Profil ou commande inconnus")
    chans = item["channels"]
    if not isinstance(chans,list) or (item["control"],tuple(chans)) != EXPECTED[item["id"]]:
        raise ValueError("Voies ou directions incompatibles")
    for key in ("id","title","objective","unit","expected","wiring"):
        if not isinstance(item[key],str) or not item[key].strip():
            raise ValueError(f"Champ vide : {key}")
    bounds = item["range"]
    if not isinstance(bounds,list) or len(bounds)!=2 or any(
        isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in bounds
    ) or bounds[0] >= bounds[1]:
        raise ValueError("Plage invalide")
    lo,hi=bounds
    if item["control"] in ("voltage","dac_op") and not (0.2 <= lo < hi <= 3.0):
        raise ValueError("Plage analogique non qualifiée")
    if item["control"] == "frequency" and not 0.5 <= lo < hi <= 2000:
        raise ValueError("Fréquence non supportée")
    if item["control"] == "byte" and bounds != [0,255]:
        raise ValueError("Plage octet invalide")
    if item["control"] == "sensor_temp" and bounds != [-40,125]:
        raise ValueError("Plage capteur invalide")
    if item["control"] == "temperature" and bounds != [30,60]:
        raise ValueError("Plage thermique invalide")
    if item["control"] == "angle" and bounds != [0,180]:
        raise ValueError("Plage servo invalide")
    if item["control"] in ("distance","pid_target","event_period") and bounds != {"distance":[10,100],"pid_target":[30,60],"event_period":[30,100]}[item["control"]]:
        raise ValueError("Plage scénario invalide")
    if item["control"] == "button" and bounds != [0,1]:
        raise ValueError("Plage logique invalide")
    profile=Profile(item["id"],item["title"],item["objective"],tuple(chans),item["control"],
                    item["default"],tuple(bounds),item["unit"],item["expected"],item["wiring"])
    profile.validate_value(profile.default)
    return profile

def load_catalog() -> dict[str,Profile]:
    items = json.loads(files("stm32_hil").joinpath("data/profiles.json").read_text(encoding="utf-8"))
    catalog = {}
    for entry in items:
        obj=validate_profile(entry)
        if obj.id in catalog:
            raise ValueError("Identifiant en double")
        catalog[obj.id]=obj
    if set(catalog)!=set(EXPECTED):
        raise ValueError("Catalogue incomplet")
    return catalog
