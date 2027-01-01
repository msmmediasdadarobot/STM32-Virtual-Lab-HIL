"""Averaged, unidirectional DC motor reference plant (SI units)."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class MotorParameters:
    supply_v: float = 12.
    resistance: float = 2.
    inductance: float = .01
    torque_constant: float = .04
    back_emf_constant: float = .04
    inertia: float = .0002
    friction: float = .0001

@dataclass
class Motor:
    params: MotorParameters = MotorParameters()
    current: float = 0.
    omega: float = 0.
    angle: float = 0.
    load: float = 0.
    total_angle: float = 0.

    @property
    def rpm(self):
        return self.omega*60/(2*math.pi)

    def set_load(self, load):
        if isinstance(load,bool) or not isinstance(load,(int,float)) or not math.isfinite(load) or not 0<=load<=.03:
            raise ValueError("Couple résistant hors plage")
        self.load=float(load)

    def step(self, duty, dt):
        """RK4 substep, duty held constant, ideal non-reversing mechanical stop."""
        if not math.isfinite(duty) or not 0<=duty<=1 or not math.isfinite(dt) or not 0<=dt<=.001000001:
            raise ValueError("Pas moteur ou rapport invalide")
        p=self.params
        def derivative(i,w):
            w=max(0.,w)
            di=(p.supply_v*duty-p.resistance*i-p.back_emf_constant*w)/p.inductance
            dw=(p.torque_constant*i-p.friction*w-self.load)/p.inertia
            if w==0: dw=max(0.,dw)
            return di,dw
        i,w=self.current,self.omega
        a,b=derivative(i,w)
        c,d=derivative(i+a*dt/2,w+b*dt/2)
        e,f=derivative(i+c*dt/2,w+d*dt/2)
        g,h=derivative(i+e*dt,w+f*dt)
        self.current=i+dt*(a+2*c+2*e+g)/6
        self.omega=max(0.,w+dt*(b+2*d+2*f+h)/6)
        self.total_angle+=dt*(w+self.omega)/2
        self.angle=self.total_angle%(2*math.pi)
