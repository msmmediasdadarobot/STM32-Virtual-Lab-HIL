"""Electrical and thermal reference plants. Pure simulation, SI units."""
from dataclasses import dataclass
import math

@dataclass
class RC:
    resistance: float=10000.
    capacitance: float=.0001
    voltage: float=0.

    @property
    def tau(self):
        return self.resistance*self.capacitance

    def step(self,voltage,dt):
        if not math.isfinite(voltage) or not 0<=voltage<=3.3 or not math.isfinite(dt) or dt<0:
            raise ValueError("Entrée RC invalide")
        self.voltage+=(voltage-self.voltage)*(-math.expm1(-dt/self.tau))

@dataclass
class Thermal:
    """Sampled thermostat and exact first-order thermal response."""
    ambient: float=25.
    temperature: float=25.
    resistance: float=2.  # K/W
    capacity: float=5.    # J/K
    power: float=25.      # W
    heater: bool=False
    adc: int=1024
    target: float=45.
    t: float=0.
    next_sample: int=0

    @property
    def sensor_v(self):
        return min(3.3,max(0.,self.temperature*3.3/100))

    @property
    def estimated(self):
        return self.adc*100/4095

    def set_ambient(self,value):
        if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or not 15<=value<=35:
            raise ValueError("Température ambiante hors plage")
        self.ambient=float(value)
        if self.t==0:
            self.temperature=self.ambient
            self.adc=round(self.sensor_v*4095/3.3)

    def sample(self,target):
        self.target=target
        self.adc=round(self.sensor_v*4095/3.3)
        if self.estimated<=target-.5: self.heater=True
        elif self.estimated>=target+.5: self.heater=False

    def advance(self,dt,target):
        if not math.isfinite(dt) or not 0<=dt<=1 or not math.isfinite(target) or not 30<=target<=60:
            raise ValueError("Commande thermique invalide")
        if dt==0: return
        end=self.t+dt
        # Each command is applied at the next 100 ms control instant.
        while True:
            boundary=self.next_sample*.1
            if boundary<=self.t+1e-12:
                self.sample(target)
                self.next_sample+=1
                continue
            until=min(end,boundary)
            equilibrium=self.ambient+self.resistance*self.power*int(self.heater)
            self.temperature+=(equilibrium-self.temperature)*(-math.expm1(-(until-self.t)/(self.resistance*self.capacity)))
            self.t=until
            if self.t>=end-1e-12: break
        # At a boundary the output changes at the boundary, not one GUI tick later.
        if self.next_sample*.1<=end+1e-12:
            self.sample(target)
            self.next_sample+=1
        self.t=end
