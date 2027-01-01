"""Virtual encoder and position servo; no hardware access."""
from dataclasses import dataclass
import math
import numpy as np

ENCODER_PPR = 20  # cycles per revolution per channel
SERVO_PERIOD = .02

def encoder_count(angle_rad):
    """Ideal forward x4 count from unwrapped shaft position."""
    return math.floor(max(0.,angle_rad)*ENCODER_PPR*4/(2*math.pi)+1e-10)

def encoder_levels(angle_rad):
    """Gray sequence 00 → 10 → 11 → 01, A leads B in forward rotation."""
    phase=np.floor(np.maximum(0.,np.asarray(angle_rad))*ENCODER_PPR*4/(2*np.pi)+1e-10).astype(np.int64)%4
    return 3.3*np.isin(phase,(1,2)),3.3*np.isin(phase,(2,3))

def servo_pulse(angle):
    return .001+.001*np.asarray(angle)/180.

def servo_frame(t):
    return np.floor(np.asarray(t)/SERVO_PERIOD+1e-9)*SERVO_PERIOD

@dataclass
class Servo:
    angle: float=90.
    tau: float=.12
    rate: float=300.

    def step(self,target,dt):
        """Exact constant-target, rate-limited first-order response."""
        if not math.isfinite(target) or not 0<=target<=180 or not math.isfinite(dt) or dt<0:
            raise ValueError("Commande servo invalide")
        error=target-self.angle
        mag=abs(error)
        limit=self.rate*self.tau
        linear_time=max(0.,(mag-limit)/self.rate)
        linear=min(dt,linear_time)
        remaining=max(0.,mag-self.rate*linear)*math.exp(-max(0.,dt-linear)/self.tau)
        self.angle=target-math.copysign(remaining,error)
