"""Read-only classification of advertised firmware state; not electrical qualification."""
STATUS_VERSION="0.31.0-universal-status"

def classify(caps):
    if not isinstance(caps,dict) or caps.get("device")!="STM32-Virtual-Lab-HIL" or type(caps.get("protocol")) is not int or caps["protocol"]!=1:
        return "INVALID"
    if caps.get("firmware")!=STATUS_VERSION:
        return "UNKNOWN"
    if (caps.get("qualified") is not False or caps.get("lab_outputs_enabled") is not False or caps.get("channels")!=[]
        or any(type(caps.get(key)) is not bool for key in ("physical_outputs","buffer_busy","g1_idle"))
        or caps.get("safe_state") not in ("BOOT","SAFE","FAULT")):
        return "INVALID"
    if caps["safe_state"]=="FAULT":
        return "FAULT" if not caps["physical_outputs"] and not caps["buffer_busy"] and caps["g1_idle"] else "INVALID"
    if caps["safe_state"]!="SAFE":return "NOT_READY"
    if caps["physical_outputs"] or caps["buffer_busy"]:return "BUSY"
    return "SAFE_IDLE" if caps["g1_idle"] else "NOT_READY"

def require_idle_if_status(caps):
    if caps.get("firmware")==STATUS_VERSION and classify(caps)!="SAFE_IDLE":
        raise ValueError("HIL non disponible au repos : "+classify(caps)+" ; aucune nouvelle activation autorisée")
