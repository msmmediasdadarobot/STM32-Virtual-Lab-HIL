"""Deterministic advanced reference campaigns; no MCU, RTOS or electrical emulation."""
import math
import numpy as np
from .buses import BUS_IDS, BusResult

ADVANCED_IDS=("TP13","TP14","TP15","TP16")
SCENARIO_IDS=BUS_IDS+ADVANCED_IDS

def bounded(value,lo,hi):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError("Paramètre hors plage")
    return float(value)

def ultrasonic(distance,timeout=False):
    distance=bounded(distance,10,100)
    speed=343.  # m/s, nominal medium
    echo_us=round(2*distance/100/speed*1e6)
    ticks=np.arange(30001)
    t=ticks/1e6
    trigger=(ticks<10)*3.3
    echo=((ticks>=200)&(ticks<200+echo_us))*3.3 if not timeout else np.zeros_like(t)
    # The reference DUT measures the quantized pulse, not the supplied distance.
    count=int(np.count_nonzero(echo))
    measured=count*speed/20000 if not timeout else None
    error=abs(measured-distance) if measured is not None else None
    ok=measured is not None and error<=max(2,.05*distance)
    rows=[("Distance de référence",distance,"cm"),("Trigger",10,"µs"),
          ("Écho",count if not timeout else "TIMEOUT","µs"),("Distance lue",round(measured,3) if measured is not None else "—","cm")]
    m={"Distance de référence":(distance,"cm"),"Timeout":(int(timeout),"état")}
    if measured is not None:m.update({"Distance lue":(measured,"cm"),"Erreur":(error,"cm"),"Écho":(count,"µs")})
    return BusResult("PASS" if ok else "FAIL",f"{distance:g} cm → {measured:.3f} cm" if ok else "TIMEOUT : aucun écho en 30 ms",
        [tuple(map(str,r)) for r in rows],t,{"US_TRIGGER":trigger,"US_ECHO":echo},m,rows,("Mesure","Valeur","Unité"))

def servo_campaign(angle,invalid=False):
    angle=bounded(angle,0,180)
    width=2500 if invalid else round(1000+1000*angle/180)
    ticks=np.arange(60000)
    pwm=(ticks%20000<width)*3.3
    observed=int(np.count_nonzero(pwm[:20000]))
    decoded=(observed-1000)*180/1000 if 1000<=observed<=2000 else None
    ok=decoded is not None and abs(observed-(1000+1000*angle/180))<=50
    rows=[("Période",20,"ms"),("Impulsion",observed,"µs"),("Angle demandé",angle,"°"),("Angle décodé",round(decoded,3) if decoded is not None else "INVALIDE","°")]
    m={"Période":(20,"ms"),"Impulsion":(observed,"µs"),"Angle de référence":(angle,"°")}
    if decoded is not None:m["Angle décodé"]=(decoded,"°")
    return BusResult("PASS" if ok else "FAIL",f"20 ms · {observed} µs · {decoded:.2f}°" if ok else "Impulsion hors plage 1–2 ms",
        [tuple(map(str,r)) for r in rows],ticks/1e6,{"SERVO_PWM":pwm},m,rows,("Mesure","Valeur","Unité"))

def pid_campaign(target,disabled=False):
    target=bounded(target,30,60)
    # Thermal plant C=5 J/K, R=2 K/W, heater 25 W, ambient 25°C.
    # Discrete PID, derivative on measurement, conditional integration.
    dt=.1; temp=25.; integral=0.; previous=25.
    times=np.arange(601)*dt
    temps=[];duties=[];rows=[]
    for i,t in enumerate(times):
        measured=round(temp*4095/100)*100/4095
        err=target-measured
        candidate=integral+err*dt
        derivative=0 if i==0 else -(measured-previous)/dt
        raw=.10*err+.015*candidate+.01*derivative
        if (0<=raw<=1) or (raw>1 and err<0) or (raw<0 and err>0):integral=candidate
        duty=0. if disabled else min(1.,max(0.,.10*err+.015*integral+.01*derivative))
        previous=measured
        temps.append(temp);duties.append(duty)
        if i%10==0:rows.append((f"{t:.1f}",f"{target:.2f}",f"{temp:.3f}",f"{100*duty:.2f}"))
        if i<600:temp+=(25+50*duty-temp)*(-math.expm1(-dt/10))
    error=abs(temps[-1]-target);overshoot=max(0.,max(temps)-target)
    ok=error<=2 and overshoot<=10
    return BusResult("PASS" if ok else "FAIL",f"60 s · erreur finale {error:.3f} °C · dépassement {overshoot:.3f} °C",
        rows,times,{"PID_SENSOR":np.asarray(temps)*3.3/100,"PID_PWM_AVG":np.asarray(duties)*3.3},
        {"Consigne":(target,"°C"),"Température finale":(temps[-1],"°C"),"Erreur finale":(error,"°C"),"Dépassement":(overshoot,"°C")},
        rows,("Temps (s)","Consigne (°C)","Température (°C)","Commande (%)"))

def rtos_campaign(spacing,overload=False):
    spacing=bounded(spacing,30,100)
    if spacing!=int(spacing):raise ValueError("Intervalle entier requis")
    # Simplified fixed-priority, preemptive, one-ms tick scheduler.
    arrivals=[5+i*int(spacing) for i in range(100)]
    end=arrivals[-1]+101
    tasks=[]; starts={0:[],1:[]}; completions={}
    levels=np.zeros((4,end),dtype=float)
    for t in range(end):
        if t%10==0:tasks.append([0,t,1,None])
        if t%100==0:tasks.append([2,t,3,None])
        if t in arrivals:
            idx=arrivals.index(t);tasks.append([1,t,25 if overload and idx==50 else 2,idx]);levels[2,t]=3.3
        if not tasks:continue
        tasks.sort(key=lambda j:(j[0],j[1]))
        job=tasks[0]
        if job[0] in (0,2):
            channel=0 if job[0]==0 else 1
            if len(starts[channel])==0 or starts[channel][-1][0]!=job[1]:starts[channel].append((job[1],t))
            levels[channel,t]=3.3
        job[2]-=1
        if job[2]==0:
            if job[0]==1:
                completions[job[3]]=t+1
                if t+1<end:levels[3,t+1]=3.3
            tasks.pop(0)
    periods=[np.diff([j[1] for j in starts[k]]) for k in (0,1)]
    period_ok=all(len(p)>0 and np.all(np.abs(p-n)<=n*.05) for p,n in zip(periods,(10,100)))
    rows=[(i+1,a,completions.get(i,"—"),completions[i]-a if i in completions else "—",
           "OK" if i in completions and completions[i]-a<=20 else "FAIL") for i,a in enumerate(arrivals)]
    lat=[completions[i]-a for i,a in enumerate(arrivals) if i in completions]
    ok=period_ok and len(lat)==100 and max(lat)<=20
    # Show the overload neighborhood if enabled, otherwise first 200 ms.
    offset=max(0,arrivals[50]-50) if overload else 0
    sl=slice(offset,min(end,offset+200))
    summary=f"{len(lat)}/100 événements · réponse max {max(lat)} ms · périodes {'conformes' if period_ok else 'hors tolérance'}"
    return BusResult("PASS" if ok else "FAIL",summary,[tuple(map(str,r)) for r in rows],
       np.arange(end)[sl]/1000,dict(zip(("TASK_10","TASK_100","RTOS_EVENT","RTOS_RESPONSE"),levels[:,sl])),
       {"Événements traités":(len(lat)," / 100"),"Latence maximale":(max(lat),"ms"),"Périodes conformes":(int(period_ok),"état"),
        "Période 10 min":(float(min(periods[0])),"ms"),"Période 10 max":(float(max(periods[0])),"ms"),
        "Période 100 min":(float(min(periods[1])),"ms"),"Période 100 max":(float(max(periods[1])),"ms")},
       rows,("Événement","Arrivée (ms)","Réponse (ms)","Latence (ms)","Verdict"))
