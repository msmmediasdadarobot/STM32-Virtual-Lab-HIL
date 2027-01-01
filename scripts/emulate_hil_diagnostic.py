"""Exercise actual Cortex-M4 instructions with mocked MMIO (not hardware qualification).
Requires optional unicorn==2.1.4. No physical USB access.
"""
import struct
import sys
from collections import deque
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP
from stm32_hil.protocol import Frame,Kind,Decoder

def boot(image,requests):
    b=Path(image).read_bytes()
    sp,pc=struct.unpack_from("<II",b)
    assert sp==0x20018000 and pc&1 and 0x08000000<=pc<0x08000000+len(b)
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(0x08000000,0x100000)
    u.mem_write(0x08000000,b)
    u.mem_map(0x20000000,0x18000)
    u.mem_map(0x40000000,0x30000)
    u.mem_map(0x48000000,0x1000)
    u.mem_map(0xe000e000,0x2000)
    u.reg_write(UC_ARM_REG_SP,sp)
    original_moder=0xABFFFFFF
    def put(a,v):u.mem_write(a,struct.pack("<I",v))
    def get(a):return struct.unpack("<I",u.mem_read(a,4))[0]
    put(0x48000000,original_moder)
    chunks=deque(requests);queue=deque(chunks.popleft())
    response=bytearray();decoded=[]
    decoder=Decoder();writes=[]
    def read(uc,access,address,size,value,user):
        if address==0x40021000:
            if get(address)&(1<<8):put(address,get(address)|(1<<10))
        elif address==0x40021008:
            put(address,(get(address)&~12)|((get(address)&3)<<2))
        elif address==0x4000441c:
            put(address,(3<<21)|(1<<7)|((1<<5) if queue else 0))
        elif address==0x40004424 and queue:
            put(address,queue.popleft())
    def write(uc,access,address,size,value,user):
        if 0x48000000<=address<0x48001000:
            writes.append(address)
        if address==0x40004428:
            response.append(value&255)
            if not value&255:
                decoded.extend(decoder.feed(bytes(response)));response.clear()
                if chunks:queue.extend(chunks.popleft())
                else:uc.emu_stop()
    u.hook_add(UC_HOOK_MEM_READ,read)
    u.hook_add(UC_HOOK_MEM_WRITE,write)
    u.emu_start(pc,0,count=2_000_000)
    assert not chunks and len(decoded)==len(requests) and decoder.errors==0
    assert set(writes)<={0x48000000,0x48000004,0x4800000c,0x48000020}
    actual=get(0x48000000)
    assert (actual & ~0xf0)==(original_moder & ~0xf0) and actual&0xf0==0xa0
    return decoded

if __name__=="__main__":
    requests=[Frame.json(Kind.HELLO,1,{"version":1}).encode(),Frame(Kind.ARM,0xffffffff).encode(),Frame(Kind.STOP,3).encode()]
    results=boot(sys.argv[1],requests)
    assert [r.kind for r in results]==[Kind.CAPS,Kind.NACK,Kind.ACK]
    assert results[0].object()["firmware"]=="0.3.0-diagnostic"
    assert results[0].object()["physical_outputs"] is False
    assert results[1].object()["seq"]==0xffffffff and results[1].object()["code"]=="NOT_QUALIFIED"
    assert results[2].object()["seq"]==3
    print("PASS: actual Cortex-M4 image, mocked UART, HELLO/CAPS, ARM refused, STOP ACK; GPIOA PA2/PA3 only")
