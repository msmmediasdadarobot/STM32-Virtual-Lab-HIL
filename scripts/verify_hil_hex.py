"""Check checksum, address bounds, contiguous image and Cortex-M vector table."""
import hashlib
import struct
import sys
from pathlib import Path

def read_hex(path):
    data=bytearray();upper=None;finished=False
    for line in Path(path).read_text(encoding="ascii").splitlines():
        if finished or not line.startswith(":"):raise ValueError("Invalid HEX record order")
        rec=bytes.fromhex(line[1:])
        if len(rec)<5 or len(rec)!=rec[0]+5 or sum(rec)%256:raise ValueError("Invalid HEX checksum/length")
        n=rec[0];off=int.from_bytes(rec[1:3],"big");kind=rec[3];payload=rec[4:-1]
        if kind==4 and n==2 and off==0:upper=int.from_bytes(payload,"big")<<16
        elif kind==0 and upper is not None and upper+off==0x08000000+len(data):
            data.extend(payload)
            if len(data)>1024*1024:raise ValueError("Flash overflow")
        elif kind==1 and n==0 and off==0:finished=True
        else:raise ValueError("Unexpected HEX record")
    if not finished or len(data)<64:raise ValueError("Missing EOF or vector table")
    sp,reset=struct.unpack_from("<II",data)
    if sp!=0x20018000 or not reset&1 or not 0x08000000<=reset<0x08000000+len(data):
        raise ValueError("Invalid stack/reset vector")
    return bytes(data)
if __name__=="__main__":
    image=read_hex(sys.argv[1])
    print(f"PASS: {len(image)} bytes; SHA256 (binary): {hashlib.sha256(image).hexdigest()}")
