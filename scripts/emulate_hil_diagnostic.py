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

def boot(image,requests,gpio_levels=None,led=False,pwm=False,adc=False,dac=False,d1=False):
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
    if adc or dac:u.mem_map(0x50040000,0x1000)
    if adc:
        u.mem_map(0x1fff7000,0x1000)
        u.mem_write(0x1fff75aa,struct.pack("<H",1650))
    u.reg_write(UC_ARM_REG_SP,sp)
    original_moder=0xABFFFFFF
    def put(a,v):u.mem_write(a,struct.pack("<I",v))
    def get(a):return struct.unpack("<I",u.mem_read(a,4))[0]
    put(0x48000000,original_moder)
    put(0x48000800,0xffffffff)
    levels=deque(gpio_levels or [])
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
        elif dac and address==0x50040108:
            if get(address)&(1<<31):put(address,get(address)&~(1<<31))
        elif dac and address==0x50040100:
            cr=get(0x50040108)
            put(address,(1 if cr&1 else 0)|(4 if cr&4 else 0))
        elif dac and address==0x4000742c:
            assert get(0x4000743c)&7==3 and get(0x40007400)&1
            put(address,get(0x40007408))
        elif dac and address==0x50040140:
            assert get(0x50040308)==2<<16 and get(0x50040118)==7<<21 and get(0x50040130)==17<<6
            assert get(0x40007400)&1 and get(0x4000743c)&7==3
            put(address,get(0x40007408)+2);put(0x50040108,get(0x50040108)&~4)
        elif adc and address==0x50040008:
            if get(address)&(1<<31):put(address,get(address)&~(1<<31))
        elif adc and address==0x50040000:
            cr=get(0x50040008)
            put(address,(1 if cr&1 else 0)|(4 if cr&4 else 0))
        elif adc and address==0x50040040:
            assert get(0x50040308)==((2<<16)|(1<<22))
            assert get(0x50040014)==7 and get(0x50040030)==0 and get(0x5004000c)==0
            put(address,1500);put(0x50040008,get(0x50040008)&~4)
        elif address==0x48000810:
            assert levels,"Unexpected PC13 read"
            v=levels.popleft();put(address,(((v&1)<<7)|(((v>>1)&1)<<13)) if d1 else v<<13)
        elif address==0x40004424 and queue:
            put(address,queue.popleft())
    def write(uc,access,address,size,value,user):
        if 0x48000000<=address<0x48001000:
            writes.append(address)
        if led and address==0x48000018:
            if value&(1<<5):put(0x48000010,get(0x48000010)|(1<<5))
            if value&(1<<21):put(0x48000010,get(0x48000010)&~(1<<5))
        if address==0x40004428:
            response.append(value&255)
            if not value&255:
                frames=decoder.feed(bytes(response));decoded.extend(frames);response.clear()
                if dac and frames:
                    assert get(0x40007400)&1==0
                if pwm and frames:
                    f=frames[-1];o=f.object()
                    if f.kind==Kind.ACK and "duty_pct" in o:
                        assert get(0x40000028)==15 and get(0x4000002c)==999
                        assert get(0x40000034)==o["duty_pct"]*10
                        assert get(0x40000000)&1 and get(0x40000020)&1
                        assert (get(0x48000000)>>10)&3==2
                        assert (get(0x48000020)>>20)&15==1
                    elif f.kind==Kind.ACK:
                        assert get(0x40000000)==0 and get(0x40000020)==0
                        assert (get(0x48000000)>>10)&3==3
                if chunks:queue.extend(chunks.popleft())
                else:uc.emu_stop()
    u.hook_add(UC_HOOK_MEM_READ,read)
    u.hook_add(UC_HOOK_MEM_WRITE,write)
    u.emu_start(pc,0,count=2_000_000)
    assert not chunks and len(decoded)==len(requests) and decoder.errors==0
    allowed={0x48000000,0x48000004,0x4800000c,0x48000020}
    if gpio_levels is not None:
        allowed|={0x48000800,0x4800080c}
        assert get(0x48000800)==(0xffffffff&~((3<<26)|((3<<14) if d1 else 0))) and not levels
        if d1:assert get(0x4800080c)&((3<<14)|(3<<26))==0
    if led:allowed.add(0x48000018)
    assert set(writes)<=allowed
    actual=get(0x48000000)
    assert (actual & ~0xf0)==(original_moder & ~0xf0) and actual&0xf0==0xa0
    return decoded

if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[2]=="--d1":
        req=[Frame.json(Kind.HELLO,1,{"version":1}).encode()]
        req.extend(Frame.json(Kind.HELLO,i,{"diagnostic":"d1_input"}).encode() for i in (2,3,4,5))
        req.extend([Frame(Kind.ARM,6).encode(),Frame(Kind.STOP,7).encode()])
        result=boot(sys.argv[1],req,[0,3,1,2],d1=True)
        assert result[0].object()["firmware"]=="0.9.0-d1-input"
        assert [(r.object()["d1_raw"],r.object()["b1_raw"]) for r in result[1:5]]==[(0,0),(1,1),(1,0),(0,1)]
        assert result[-2].kind==Kind.NACK and result[-1].kind==Kind.ACK
        print("PASS: Cortex-M4 PC7/PC13 input modes, paired IDR reads, ARM refused")
        raise SystemExit(0)
    if len(sys.argv)>2 and sys.argv[2]=="--dac":
        req=[Frame.json(Kind.HELLO,1,{"version":1}).encode()]
        req.extend(Frame.json(Kind.SET,i,{"diagnostic":"dac_loopback","dac_code":c,"isolated":True}).encode() for i,c in enumerate((1024,2048,3072),2))
        req.extend([Frame(Kind.ARM,5).encode(),Frame(Kind.STOP,6).encode()])
        result=boot(sys.argv[1],req,[],dac=True)
        assert result[0].object()["firmware"]=="0.8.0-dac"
        assert all(r.kind==Kind.ACK and r.object()["dac_code"]==c and r.object()["adc_raw"]==c+2 and r.object()["dac_disabled"] is True for c,r in zip((1024,2048,3072),result[1:4]))
        assert result[-2].kind==Kind.NACK and result[-1].kind==Kind.ACK
        print("PASS: Cortex-M4 DAC1 internal-only mode, ADC2_IN17 (mock conversion), DAC disabled before ACK; ARM refused")
        raise SystemExit(0)
    if len(sys.argv)>2 and sys.argv[2]=="--adc":
        req=[Frame.json(Kind.HELLO,1,{"version":1}).encode()]
        req.extend(Frame.json(Kind.HELLO,i,{"diagnostic":"adc_vrefint"}).encode() for i in (2,3,4))
        req.extend([Frame(Kind.ARM,5).encode(),Frame(Kind.STOP,6).encode()])
        result=boot(sys.argv[1],req,[],adc=True)
        assert result[0].object()["firmware"]=="0.7.0-adc"
        assert all(r.object()["adc_raw"]==1500 and r.object()["vrefint_cal"]==1650 and r.object()["physical_outputs"] is False for r in result[1:4])
        assert result[-2].kind==Kind.NACK and result[-1].kind==Kind.ACK
        print("PASS: Cortex-M4 ADC1 VREFINT register setup, mocked calibration/ADC conversions, ARM refused")
        raise SystemExit(0)
    if len(sys.argv)>2 and sys.argv[2]=="--pwm":
        req=[Frame.json(Kind.HELLO,1,{"version":1}).encode()]
        for d in (25,50,75):
            req.extend([Frame.json(Kind.SET,len(req)+1,{"diagnostic":"pwm_led","duty_pct":d,"isolated":True}).encode(),
                        Frame.json(Kind.HELLO,len(req)+2,{"version":1}).encode(),
                        Frame(Kind.STOP,len(req)+3).encode(),
                        Frame.json(Kind.HELLO,len(req)+4,{"version":1}).encode()])
        req.append(Frame(Kind.ARM,len(req)+1).encode())
        result=boot(sys.argv[1],req,[],pwm=True)
        assert result[0].object()["firmware"]=="0.6.0-pwm"
        for i,d in enumerate((25,50,75)):
            a,b,c,e=result[1+4*i:5+4*i]
            assert a.kind==Kind.ACK and a.object()["duty_pct"]==d and a.object()["registers_ok"] is True
            assert b.object()["physical_outputs"] is True
            assert c.kind==Kind.ACK and e.object()["physical_outputs"] is False
        assert result[-1].kind==Kind.NACK
        print("PASS: Cortex-M4 TIM2/PA5 register configuration 25/50/75%, STOP and ARM refusal (mock MMIO)")
        raise SystemExit(0)
    if len(sys.argv)>2 and sys.argv[2]=="--led":
        req=[Frame.json(Kind.HELLO,1,{"version":1}).encode(),
             Frame.json(Kind.SET,2,{"diagnostic":"led_pulse","isolated":True}).encode(),
             Frame.json(Kind.HELLO,3,{"version":1}).encode(),
             Frame(Kind.STOP,4).encode(),
             Frame.json(Kind.HELLO,5,{"version":1}).encode(),
             Frame(Kind.ARM,6).encode()]
        result=boot(sys.argv[1],req,[],led=True)
        assert result[0].object()["physical_outputs"] is False
        assert result[1].kind==Kind.ACK and result[1].object()["led_raw"]==1
        assert result[2].object()["physical_outputs"] is True
        assert result[3].kind==Kind.ACK
        assert result[4].object()["physical_outputs"] is False
        assert result[5].kind==Kind.NACK
        print("PASS: actual Cortex-M4 GPIO register writes PA5, IDR readback mocked, STOP releases PA5, ARM refused")
        raise SystemExit(0)
    if len(sys.argv)>2 and sys.argv[2]=="--gpio":
        req=[Frame.json(Kind.HELLO,i,{"diagnostic":"gpio_input"},flags=1).encode() for i in range(1,4)]
        req.extend([Frame(Kind.ARM,4).encode(),Frame(Kind.STOP,5).encode()])
        result=boot(sys.argv[1],req,[0,1,0])
        assert [r.object()["gpio_raw"] for r in result[:3]]==[0,1,0]
        assert all(r.object()["physical_outputs"] is False and r.object()["firmware"]=="0.4.0-gpio-input" for r in result[:3])
        assert [r.kind for r in result[-2:]]==[Kind.NACK,Kind.ACK]
        print("PASS: actual Cortex-M4 image, mocked PC13 input 0/1/0; no GPIO output; ARM refused")
        raise SystemExit(0)
    requests=[Frame.json(Kind.HELLO,1,{"version":1}).encode(),Frame(Kind.ARM,0xffffffff).encode(),Frame(Kind.STOP,3).encode()]
    results=boot(sys.argv[1],requests)
    assert [r.kind for r in results]==[Kind.CAPS,Kind.NACK,Kind.ACK]
    assert results[0].object()["firmware"]=="0.3.0-diagnostic"
    assert results[0].object()["physical_outputs"] is False
    assert results[1].object()["seq"]==0xffffffff and results[1].object()["code"]=="NOT_QUALIFIED"
    assert results[2].object()["seq"]==3
    print("PASS: actual Cortex-M4 image, mocked UART, HELLO/CAPS, ARM refused, STOP ACK; GPIOA PA2/PA3 only")
