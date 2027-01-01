"""Repeatable software-only verification of the built-in DUT reference models."""
from dataclasses import dataclass
from .simulation import Simulation
from .buses import BUS_IDS
from .advanced import ADVANCED_IDS
from .measurement import measure
import numpy as np

@dataclass(frozen=True)
class Check:
    label: str
    ok: bool
    detail: str

def verify_reference(profile):
    sim=Simulation(profile)
    sim.arm(); sim.start()
    result=[]
    def expect(label, cond, detail):
        result.append(Check(label,bool(cond),detail))
    def step(seconds):
        for _ in range(int(seconds*10)):
            sim.advance(.1)
    if profile.id in ("TP01","TP04","TP05"):
        vals=[1] if profile.id=="TP01" else ([1000] if profile.id=="TP04" else [100,500,1000])
        for f in vals:
            sim.set_value(f); step(3)
            shot=sim.snapshot(window_s=min(5, max(.1, 3/f)),rate_hz=40000)
            m=measure(shot.time_axis,next(iter(shot.traces.values())))
            actual=m.frequency_hz if m else None
            tol=.05 if f==1 else (.01 if profile.id=="TP04" else .02)
            expect(f"Fréquence {f} Hz",actual is not None and abs(actual-f)<=f*tol,
                   f"{actual:.3f} Hz" if actual is not None else "fronts insuffisants")
    elif profile.id=="TP02":
        for v in [1,0]*5:
            sim.set_value(v); sim.advance(.1); shot=sim.snapshot()
            expect(f"Bouton {v}",shot.traces["D1"][-1]==3.3*v,f"LED={shot.traces['D1'][-1]:.1f} V")
    elif profile.id=="TP03":
        for _ in range(20):
            sim.set_value(1); sim.advance(.1); sim.set_value(0); sim.advance(.1)
        expect("20 fronts",sim.snapshot().measurements["Fronts traités"][0]==20,
               "Compteur de fronts du modèle (non mesure matérielle)")
    elif profile.id=="TP06":
        for v in [.5,1.5,2.5]:
            sim.set_value(v); step(1)
            shot=sim.snapshot(.02,80000); m=measure(shot.time_axis,shot.traces["P1"])
            observed=m.duty_pct if m else None
            expect(f"PWM à {v} V",observed is not None and abs(observed-100*v/3.3)<=3,
                   f"{observed:.2f} %" if observed is not None else "sans fronts")
        sim.set_value(1.65); step(5)
        p=sim.motor.params
        expected=(p.torque_constant*6/p.resistance)/(p.friction+p.torque_constant*p.back_emf_constant/p.resistance)
        expect("Moteur : régime permanent à 50 %",abs(sim.motor.omega-expected)<.01*expected,
               f"{sim.motor.rpm:.1f} tr/min")
        no_load=sim.motor.rpm;sim.set_motor_load(.02);step(5)
        expect("Moteur : charge résistante",sim.motor.rpm<no_load,f"{sim.motor.rpm:.1f} tr/min")
    elif profile.id=="TP06S":
        for angle in (0,90,180):
            sim.set_value(angle);step(3)
            shot=sim.snapshot(.1,100000)
            expect(f"Servo {angle}°",abs(shot.measurements["Position servo"][0]-angle)<.1,
                   f"{shot.measurements['Position servo'][0]:.3f}°")
            m=measure(shot.time_axis,shot.traces["P1"])
            expect(f"Impulsion {angle}°",m is not None and m.duty_pct is not None and abs(m.duty_pct-(5+angle/36))<.15,"PWM de référence 50 Hz")
        expect("Fréquence servo",m is not None and m.frequency_hz is not None and abs(m.frequency_hz-50)<.1,"50 Hz")
    elif profile.id in ADVANCED_IDS:
        values={"TP13":(10,50,100),"TP14":(0,90,180),"TP15":(50,),"TP16":(37,)}[profile.id]
        for value in values:
            sim.set_value(value);r=sim.run_bus()
            expect(f"Scénario nominal {value}",r.status=="PASS",r.summary)
        r=sim.run_bus(fault=True)
        expect("Défaut injecté détecté",r.status=="FAIL",r.summary)
    elif profile.id in BUS_IDS:
        secondary=2.5 if profile.id=="TP09" else 42
        if profile.id=="TP11":
            for temp in (-10.25,0.,37.5):
                sim.set_value(temp);r=sim.run_bus()
                expect("I2C lecture signée",r.status=="PASS" and r.measurements["Température lue"][0]==temp,r.summary)
        else:
            r=sim.run_bus(secondary)
            expect("Scénario nominal",r.status=="PASS",r.summary)
        r=sim.run_bus(secondary,True)
        expect("Défaut injecté détecté",r.status=="FAIL",r.summary)
    elif profile.id=="TP07R":
        sim.set_value(2.5);step(1)
        expected=2.5*(1-np.exp(-1))
        expect("Charge RC à τ",abs(sim.rc.voltage-expected)<.001,f"{sim.rc.voltage:.6f} V")
        sim.set_value(.2);before=sim.rc.voltage;step(1)
        expect("Décharge RC",abs(sim.rc.voltage-(.2+(before-.2)*np.exp(-1)))<.001,f"{sim.rc.voltage:.6f} V")
    elif profile.id=="TP07T":
        step(12)
        expect("Thermostat : température proche de la consigne",abs(sim.thermal.temperature-45)<.9,f"{sim.thermal.temperature:.3f} °C")
        states={r[5] for r in sim.thermal_history}
        expect("Thermostat : commutation ON/OFF",states=={False,True},"Hystérésis")
    elif profile.id=="TP07":
        for v in [.3,1.5,2.8]:
            sim.set_value(v); step(1); actual=sim.snapshot().measurements["Tension reconstruite"][0]
            expect(f"ADC {v} V",abs(actual-v)<=.06,f"{actual:.4f} V")
    elif profile.id=="TP08":
        for v in [.5,1.5,2.5]:
            sim.set_value(v); step(1); actual=sim.snapshot().measurements["DAC DUT simulé"][0]
            expect(f"DAC {v} V",abs(actual-v)<=.06,f"{actual:.4f} V")
    sim.stop()
    return result
