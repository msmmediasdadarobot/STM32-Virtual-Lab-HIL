"""Deterministic *reference DUT* simulation. No MCU instruction emulation."""
from dataclasses import dataclass
from collections import deque
from enum import Enum
import math
import numpy as np
from .profiles import Profile
from .motor import Motor
from .plants import RC,Thermal
from .buses import BUS_IDS,dma_campaign,uart_campaign,i2c_campaign,spi_campaign
from .advanced import SCENARIO_IDS, ultrasonic, servo_campaign, pid_campaign, rtos_campaign
from .actuators import Servo, ENCODER_PPR, encoder_count, encoder_levels, servo_pulse, servo_frame, SERVO_PERIOD

class State(str, Enum):
    SAFE="SAFE"; CONFIGURED="CONFIGURED"; ARMED="ARMED"; RUNNING="RUNNING"; FAULT="FAULT"

@dataclass(frozen=True)
class Snapshot:
    time_s: float
    traces: dict[str,np.ndarray]
    time_axis: np.ndarray
    measurements: dict[str,tuple[float,str]]
    state: State

class Simulation:
    """Session with explicit state transitions, ideal ADC/DAC and bounded stimulus."""
    def __init__(self, profile: Profile):
        self.state = State.SAFE
        self.configure(profile)

    def configure(self, profile: Profile):
        if self.state not in (State.SAFE, State.CONFIGURED):
            raise RuntimeError("Arrêter avant de configurer")
        self.profile=profile
        self.value=profile.default
        self.t=0.0
        self.generator="DC"
        self.generator_hz=1.
        self.generator_amplitude=.2
        self.generator_duty=50.
        self._generator_history=[(0.,self.generator,self.generator_hz,self.generator_amplitude,self.generator_duty)]
        self.motor=Motor()
        self.motor_history=deque([(0.,0.,0.)], maxlen=4001)
        self.encoder_history=deque([(0.,0.)], maxlen=6001)
        self.servo=Servo()
        self.servo_history=deque([(0.,90.,90.)],maxlen=4001)
        self.rc=RC()
        self.rc_history=deque([(0.,float(self.value) if profile.id=="TP07R" else 0.,0.)],maxlen=6001)
        self.thermal=Thermal()
        self.thermal_history=deque([(0.,45.,25.,25.,self.thermal.sensor_v,False,self.thermal.adc)],maxlen=4001)
        self._pulses=[]
        self._timeline=[(0.0,float(self.value))]
        self.bus_result=None
        self.spi_memory=bytearray(256)
        self.state=State.CONFIGURED

    def arm(self):
        if self.state != State.CONFIGURED:
            raise RuntimeError("Configuration requise")
        self.state=State.ARMED

    def start(self):
        if self.state != State.ARMED:
            raise RuntimeError("Armement requis")
        self.state=State.RUNNING

    def stop(self):
        self.state=State.SAFE

    def set_value(self,value):
        if self.state == State.FAULT:
            raise RuntimeError("Session en défaut")
        v=self.profile.validate_value(value)
        if self.profile.id=="TP03" and self.value==0 and v==1 and self.state==State.RUNNING:
            self._pulses.append(self.t+0.002)
            self._pulses=self._pulses[-2000:]
        self.value=v
        if self.profile.id=="TP07T" and self.t==0:
            q=self.thermal
            self.thermal_history[0]=(0.,v,q.temperature,q.ambient,q.sensor_v,False,q.adc)
        if self.profile.id=="TP06S" and self.t==0:
            self.servo_history[0]=(0.,v,self.servo.angle)
        if self._timeline[-1][0]==self.t:
            self._timeline[-1]=(self.t,v)
        else:
            self._timeline.append((self.t,v))
            self._timeline=self._timeline[-2000:]

    def set_generator(self, waveform: str, hz: float, amplitude: float=.2, duty: float=50.):
        """Configure the virtual bipolar waveform around the voltage setpoint.
        A changed waveform restarts its phase at the current model time.
        Past waveform segments stay unchanged within the capture history.
        """
        if self.profile.id not in ("TP06","TP07","TP07R"):
            raise ValueError("Générateur analogique indisponible pour ce TP")
        if waveform not in ("DC","Sinus","Triangle","Carré","Rampe"):
            raise ValueError("Forme d’onde invalide")
        for number,lo,hi in ((hz,.1,20),(amplitude,0,1.4),(duty,5,95)):
            if isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number) or not lo<=number<=hi:
                raise ValueError("Paramètre générateur invalide")
        config=(waveform,float(hz),float(amplitude),float(duty))
        if config==(self.generator,self.generator_hz,self.generator_amplitude,self.generator_duty):
            return
        self.generator,self.generator_hz,self.generator_amplitude,self.generator_duty=config
        entry=(self.t,*config)
        if self._generator_history[-1][0]==self.t:
            self._generator_history[-1]=entry
        else:
            self._generator_history.append(entry)
            self._generator_history=self._generator_history[-2000:]

    def generator_clips(self):
        a=0 if self.generator=="DC" else self.generator_amplitude
        return self.value-a < .2-1e-12 or self.value+a > 3.+1e-12

    def set_motor_load(self, load):
        if self.profile.id!="TP06":
            raise ValueError("Moteur disponible uniquement dans TP06")
        self.motor.set_load(load)

    def set_ambient(self,value):
        if self.profile.id!="TP07T":
            raise ValueError("Ambiance disponible uniquement pour le thermostat")
        self.thermal.set_ambient(value)
        if self.t==0:
            self.thermal_history[0]=(0.,self.value,self.thermal.temperature,self.thermal.ambient,self.thermal.sensor_v,False,self.thermal.adc)

    def run_bus(self,secondary=0,fault=False):
        if self.state!=State.RUNNING or self.profile.id not in SCENARIO_IDS:
            raise RuntimeError("Scénario disponible en simulation RUNNING uniquement")
        if self.profile.id=="TP09": result=dma_campaign(self.value,secondary,fault)
        elif self.profile.id=="TP10": result=uart_campaign(self.value,fault)
        elif self.profile.id=="TP11": result=i2c_campaign(self.value,fault)
        elif self.profile.id=="TP12": result=spi_campaign(self.value,secondary,self.spi_memory,fault)
        else: result={"TP13":ultrasonic,"TP14":servo_campaign,"TP15":pid_campaign,"TP16":rtos_campaign}[self.profile.id](self.value,fault)
        self.bus_result=result
        return result

    def advance(self,dt):
        if not math.isfinite(dt) or not 0<=dt<=1:
            raise ValueError("Pas de simulation invalide")
        if self.state==State.RUNNING:
            if self.profile.id=="TP06" and dt>0:
                n=math.ceil(dt/.001)
                h=dt/n
                duties=self._analog(self.t+(np.arange(n)+.5)*h)/3.3
                for idx,duty in enumerate(duties):
                    self.motor.step(float(duty),h)
                    self.encoder_history.append((self.t+(idx+1)*h,self.motor.total_angle))
                self.motor_history.append((self.t+dt,self.motor.rpm,self.motor.current))
            if self.profile.id=="TP06S" and dt>0:
                end=self.t+dt
                cursor=self.t
                while cursor<end-1e-12:
                    frame=float(servo_frame(cursor))
                    until=min(end,frame+SERVO_PERIOD)
                    if until<=cursor: until=min(end,cursor+SERVO_PERIOD)
                    target=float(self._values(np.array([frame+1e-12]))[0])
                    self.servo.step(target,until-cursor)
                    cursor=until
                target=float(self._values(np.array([float(servo_frame(end))+1e-12]))[0])
                self.servo_history.append((end,target,self.servo.angle))
            if self.profile.id=="TP07R" and dt>0:
                n=math.ceil(dt/.001);h=dt/n
                inputs=self._analog(self.t+(np.arange(n)+.5)*h)
                if self.t==0: self.rc_history[0]=(0.,float(inputs[0]),0.)
                for idx,u in enumerate(inputs):
                    self.rc.step(float(u),h)
                    self.rc_history.append((self.t+(idx+1)*h,float(u),self.rc.voltage))
            if self.profile.id=="TP07T" and dt>0:
                self.thermal.advance(dt,self.value)
                q=self.thermal
                self.thermal_history.append((self.t+dt,q.target,q.temperature,q.ambient,q.sensor_v,q.heater,q.adc))
            self.t+=dt

    def _values(self,x):
        times,values=zip(*self._timeline)
        i=np.searchsorted(times,x,side="right")-1
        return np.asarray(values)[np.maximum(i,0)]

    def _analog(self,x):
        v=self._values(x).copy()
        history=self._generator_history
        indices=np.maximum(0,np.searchsorted([entry[0] for entry in history],x,side="right")-1)
        for index in np.unique(indices):
            start,wave,hz,amplitude,duty=history[index]
            if wave=="DC": continue
            mask=indices==index
            phase=(x[mask]-start)*hz
            if wave=="Sinus":
                shape=np.sin(2*np.pi*phase)
            elif wave=="Triangle":
                shape=4*np.abs((phase+.25)%1-.5)-1
            elif wave=="Carré":
                shape=np.where(phase%1<duty/100,1.,-1.)
            else:
                shape=2*(phase%1)-1
            v[mask]+=amplitude*shape
        return np.clip(v,.2,3.0)

    def encoder_snapshot(self,window_s=.02):
        if self.profile.id!="TP06" or not .001<=window_s<=.1:
            raise ValueError("Fenêtre encodeur non supportée")
        times,angles=zip(*self.encoder_history)
        end=times[-1]; start=max(times[0],end-window_s)
        x=np.linspace(start,end,max(2,round((end-start)*100000)+1))
        a,b=encoder_levels(np.interp(x,times,angles))
        active=self.state==State.RUNNING
        traces={"ENC_A":a,"ENC_B":b}
        if not active: traces={k:np.full_like(x,np.nan) for k in traces}
        return Snapshot(self.t,traces,x,{},self.state)

    def plant_snapshot(self,window_s=None):
        window_s=5. if window_s is None else window_s
        if not .001<=window_s<=5: raise ValueError("Fenêtre non supportée")
        live=self.state in (State.ARMED,State.RUNNING)
        if self.profile.id=="TP07R":
            x,u,y=np.asarray(self.rc_history).T
            if self.t==0: u=np.array([float(self._analog(np.array([0.]))[0])])
            traces={"RC_IN":u,"RC_OUT":y}
            m={"Entrée RC":(float(u[-1]),"V"),"Sortie RC":(self.rc.voltage,"V"),
               "Constante de temps":(self.rc.tau,"s"),"ADC simulé":(round(self.rc.voltage*4095/3.3),"LSB")}
        elif self.profile.id=="TP07T":
            x,target,temp,amb,sensor,heater,adc=np.asarray(self.thermal_history).T
            q=self.thermal
            traces={"THERM_SENSOR":sensor,"HEATER":heater*3.3}
            m={"Consigne active":(q.target if self.t else self.value,"°C"),"Température":(q.temperature,"°C"),
               "Ambiance":(q.ambient,"°C"),"ADC simulé":(q.adc,"LSB"),
               "Température estimée":(q.estimated,"°C"),"Chauffage":(int(q.heater),"état")}
        else: raise ValueError("Atelier non supporté")
        keep=x>=x[-1]-window_s-1e-9
        traces={k:(v[keep] if live else np.full_like(v[keep],np.nan)) for k,v in traces.items()}
        return Snapshot(self.t,traces,x[keep],m if live else {},self.state)

    def snapshot(self,window_s=None,rate_hz=20000) -> Snapshot:
        if self.profile.id in SCENARIO_IDS:
            result=self.bus_result
            if self.state==State.RUNNING and result is not None:
                return Snapshot(self.t,result.traces,result.times,result.measurements,self.state)
            return Snapshot(self.t,{k:np.full(2,np.nan) for k in self.profile.channels},np.array([0.,.001]),{},self.state)
        if self.profile.id in ("TP07R","TP07T"):
            return self.plant_snapshot(window_s)
        if window_s is None:
            window_s = .02 if self.profile.id in ("TP04","TP05","TP06","TP06S") else 2.0
        if not .001<=window_s<=5 or not 100<=rate_hz<=100000:
            raise ValueError("Fenêtre ou débit non supporté")
        n=min(20000,max(2,round(window_s*rate_hz)+1))
        x=np.linspace(max(0,self.t-window_s),max(self.t,1/rate_hz),n)
        x=x[x<=max(self.t,1/rate_hz)]
        v=self._values(x)
        live=self.state in (State.ARMED,State.RUNNING)
        traces={}; measurements={}
        state=self.profile.id
        if state=="TP01":
            traces["D1"]=3.3*((x*v)%1<.5)
            measurements={"Fréquence de référence":(self.value,"Hz"),"Duty de référence":(50,"%")}
        elif state=="TP02":
            traces={"G1":v*3.3,"D1":v*3.3}
            measurements={"LED":(self.value,"état")}
        elif state=="TP03":
            pulse=np.zeros_like(x)
            for start in self._pulses:
                pulse=np.maximum(pulse,((x>=start)&(x<start+.05))*3.3)
            traces={"G1":v*3.3,"P1":pulse}
            measurements={"Fronts traités":(float(len(self._pulses)),""),"Délai modèle":(2.0,"ms")}
        elif state in ("TP04","TP05"):
            key="P1" if state=="TP04" else "G3"
            traces[key]=3.3*((x*v)%1<.5)
            measurements={"Fréquence de référence":(self.value,"Hz"),"Période":(1000/self.value,"ms")}
            if state=="TP05":
                measurements["Estimation DUT simulée"]=(self.value,"Hz")
        elif state=="TP06":
            volt=self._analog(x)
            traces={"S1":volt,"P1":3.3*((x*1000)%1<volt/3.3)}
            duty=float(volt[-1]/3.3*100)
            measurements={"PWM de référence":(1000,"Hz"),"Duty de référence":(duty,"%"),
                          "Commande moteur":(duty,"%"),
                          "Vitesse moteur":(self.motor.rpm,"tr/min"),
                          "Courant moteur":(self.motor.current,"A"),
                          "Couple électromagnétique":(self.motor.params.torque_constant*self.motor.current,"N·m"),
                          "Couple résistant":(self.motor.load,"N·m"),
                          "Encodeur x4":(encoder_count(self.motor.total_angle),"coups"),
                          "Fréquence A/B":(self.motor.rpm*ENCODER_PPR/60,"Hz")}
        elif state=="TP06S":
            frames=servo_frame(x)
            targets=self._values(frames+1e-12)
            traces={"P1":3.3*((x-frames)<servo_pulse(targets))}
            target=float(self._values(np.array([float(servo_frame(self.t))+1e-12]))[0])
            measurements={"Consigne servo":(target,"°"),"Position servo":(self.servo.angle,"°"),
                          "Impulsion servo":(float(servo_pulse(target))*1000,"ms"),
                          "PWM servo":(50.,"Hz")}
        elif state=="TP07":
            volt=self._analog(x); traces={"S1":volt}
            adc=round(float(volt[-1])*4095/3.3)
            measurements={"ADC DUT simulé":(adc,"LSB"),"Tension reconstruite":(adc*3.3/4095,"V")}
        elif state=="TP08":
            traces={"A1":np.round(v*4095/3.3)*3.3/4095}
            measurements={"DAC DUT simulé":(float(traces["A1"][-1]),"V")}
        if not live:
            traces={k: np.full_like(x,np.nan) for k in traces}
            measurements={}
        return Snapshot(self.t,traces,x,measurements,self.state)
