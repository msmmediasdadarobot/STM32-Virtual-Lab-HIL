"""Local export and SQLite session metadata, separated from UI."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

def export_csv(path, snap, profile_id):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["mode","profile","time_s",*snap.traces])
        for i,t in enumerate(snap.time_axis):
            writer.writerow(["SIMULATION",profile_id,f"{t:.9f}",
                             *[f"{v[i]:.6f}" for v in snap.traces.values()]])

def record_session(path, profile_id, elapsed, measurements):
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY, started_utc TEXT NOT NULL, mode TEXT NOT NULL,
        profile TEXT NOT NULL, elapsed REAL NOT NULL, measurements TEXT NOT NULL)""")
        db.execute("INSERT INTO sessions(started_utc,mode,profile,elapsed,measurements) VALUES(?,?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(),"SIMULATION",profile_id,elapsed,
                    json.dumps(measurements,allow_nan=False)))

def export_motor_csv(path, history):
    """Export model-time endpoints; not a physical capture or PWM-rate data."""
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["mode","profile","time_s","speed_rpm","current_a"])
        for t,rpm,current in history:
            writer.writerow(["SIMULATION","TP06",f"{t:.9f}",f"{rpm:.6f}",f"{current:.6f}"])

def export_servo_csv(path,history):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["mode","profile","time_s","target_deg","position_deg"])
        for t,target,position in history:
            writer.writerow(["SIMULATION","TP06S",f"{t:.9f}",f"{target:.6f}",f"{position:.6f}"])

def export_thermal_csv(path,history):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["mode","profile","time_s","target_c","temperature_c","ambient_c","sensor_v","heater_on","adc_code"])
        for t,target,temp,ambient,sensor,heater,adc in history:
            writer.writerow(["SIMULATION","TP07T",f"{t:.9f}",f"{target:.6f}",f"{temp:.6f}",f"{ambient:.6f}",f"{sensor:.6f}",int(heater),adc])

def export_bus_csv(path,profile_id,result):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["mode","profile","verdict",*result.headings])
        for row in result.records:
            writer.writerow(["SIMULATION",profile_id,result.status,*row])
