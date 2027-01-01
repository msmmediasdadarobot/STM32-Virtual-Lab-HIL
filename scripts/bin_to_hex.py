"""Intel HEX conversion for a contiguous STM32 flash image."""
import sys
from pathlib import Path

def record(address,kind,data):
    b=bytes((len(data),address>>8,address&255,kind))+data
    return ":"+(b+bytes((-sum(b)&255,))).hex().upper()

def convert(data):
    if not data or len(data)>1024*1024:
        raise ValueError("Invalid STM32L476RG flash image")
    result=[]
    for offset in range(0,len(data),16):
        if offset%65536==0:
            result.append(record(0,4,(0x0800+offset//65536).to_bytes(2,"big")))
        result.append(record(offset%65536,0,data[offset:offset+16]))
    return "\n".join(result+[record(0,1,b"")])+"\n"

if __name__=="__main__":
    Path(sys.argv[2]).write_text(convert(Path(sys.argv[1]).read_bytes()),encoding="ascii")
