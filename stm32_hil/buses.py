"""Deterministic pedagogical bus models: no hardware or MCU/DMA execution."""
from dataclasses import dataclass, field
import math
import numpy as np

BUS_IDS=("TP09","TP10","TP11","TP12")

@dataclass
class BusResult:
    status: str
    summary: str
    rows: list[tuple[str,...]]
    times: np.ndarray
    traces: dict[str,np.ndarray]
    measurements: dict[str,tuple[float,str]]
    records: list[tuple]=field(default_factory=list)
    headings: tuple[str,...]=()

def _trace(levels, rate):
    """Four uniform samples per bit/half-phase for ideal digital levels."""
    n=len(next(iter(levels.values())))
    return np.arange(n*4,dtype=float)/(4*rate),{k:np.repeat(v,4).astype(float)*3.3 for k,v in levels.items()}

def _byte(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or int(value)!=value or not 0<=value<=255:
        raise ValueError("Octet invalide")
    return int(value)

def _volts(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not .2<=value<=3.:
        raise ValueError("Tension hors modèle")
    return float(value)

def dma_campaign(v1,v2,drop=False):
    """Ideal interleaved ADC acquisition, 100 blocks of 32 pairs."""
    v1,v2=_volts(v1),_volts(v2)
    if v1==v2: raise ValueError("Choisir deux paliers distincts")
    records=[];rows=[]
    for index in range(100):
        # Alternate levels between two distinct plateaus every ten blocks.
        a,b=(v1,v2) if (index//10)%2==0 else (v2,v1)
        raw=np.tile([round(a*4095/3.3),round(b*4095/3.3)],32)
        if drop and index==49: continue
        reconstructed=raw.reshape(-1,2).mean(axis=0)*3.3/4095
        records.append((index+1,a,b,float(reconstructed[0]),float(reconstructed[1])))
    errors=[max(abs(a-u),abs(b-v)) for _,a,b,u,v in records]
    ok=len(records)==100 and max(errors)<=.06
    for n,a,b,u,v in records:
        rows.append((str(n),f"{a:.3f}",f"{b:.3f}",f"{u:.3f}",f"{v:.3f}"))
    # Block-level display, modeled 32 scan pairs at 1 kHz per channel.
    times=np.arange(100)*.032
    lookup={r[0]:r for r in records}
    traces={"S1_V":np.array([v1 if (i//10)%2==0 else v2 for i in range(100)]),
            "S2_V":np.array([v2 if (i//10)%2==0 else v1 for i in range(100)]),
            "ADC1_V":np.array([lookup[i+1][3] if i+1 in lookup else np.nan for i in range(100)]),
            "ADC2_V":np.array([lookup[i+1][4] if i+1 in lookup else np.nan for i in range(100)])}
    return BusResult("PASS" if ok else "FAIL",f"{len(records)}/100 blocs · {100-len(records)} perdu(s) · erreur max {max(errors)*1000:.3f} mV",
                     rows,times,traces,{"Blocs reçus":(len(records)," / 100"),"Blocs perdus":(100-len(records),"bloc"),"Erreur maximale":(max(errors)*1000,"mV")},
                     records,("Bloc","S1 (V)","S2 (V)","Moy. 1 (V)","Moy. 2 (V)"))

def uart_bits(data):
    return [bit for b in data for bit in (0,*[(b>>i)&1 for i in range(8)],1)]

def uart_decode(bits):
    if len(bits)%10: raise ValueError("Trame UART tronquée")
    out=[]
    for i in range(0,len(bits),10):
        if bits[i]!=0 or bits[i+9]!=1: raise ValueError("Erreur de trame UART")
        out.append(sum(bits[i+j+1]<<j for j in range(8)))
    return bytes(out)

def uart_campaign(seed,corrupt=False):
    seed=_byte(seed);tx=bytes((seed+i)%256 for i in range(1000))
    rx_bits=uart_bits(tx)
    if corrupt:rx_bits[10*500+1]^=1
    rx=uart_decode(rx_bits)
    errors=sum(a!=b for a,b in zip(tx,rx))
    # Display the affected neighborhood when fault is requested, otherwise first four bytes.
    offset=498 if corrupt else 0
    times,traces=_trace({"UART_TX":uart_bits(tx[offset:offset+4]),"UART_RX":rx_bits[offset*10:(offset+4)*10]},115200)
    records=[(i,f"{a:02X}",f"{b:02X}","OK" if a==b else "DIFF") for i,(a,b) in enumerate(zip(tx,rx))]
    return BusResult("PASS" if not errors else "FAIL",f"1000 octets · {errors} erreur(s) · 115200 8N1 · extrait octets {offset}–{offset+3}",
                     [tuple(map(str,row)) for row in records],times,traces,{"Octets comparés":(1000,"octets"),"Erreurs":(errors,"octets")},
                     records,("Index","TX hex","RX hex","Comparaison"))

def i2c_campaign(temp,nack=False):
    if isinstance(temp,bool) or not isinstance(temp,(int,float)) or not math.isfinite(temp) or not -40<=temp<=125: raise ValueError("Température invalide")
    count=round(temp*100);payload=count.to_bytes(2,"big",signed=True)
    scl=[];sda=[]
    def phase(c,d): scl.append(c);sda.append(d)
    def start():phase(1,1);phase(1,0);phase(0,0)
    def stop():phase(0,0);phase(1,0);phase(1,1)
    def byte(b,ack):
        for bit in [(b>>i)&1 for i in range(7,-1,-1)]+[0 if ack else 1]:
            phase(0,bit);phase(1,bit);phase(0,bit)
    start();byte(0x90,not nack)
    records=[("START",""),("0x48 W","NACK" if nack else "ACK")]
    if not nack:
        byte(0,True);records.append(("Registre 0x00","ACK"))
        phase(0,1);start();records.append(("START répété",""))
        byte(0x91,True);records.append(("0x48 R","ACK"))
        byte(payload[0],True);byte(payload[1],False)
        records.extend([(f"MSB 0x{payload[0]:02X}","ACK maître"),(f"LSB 0x{payload[1]:02X}","NACK final (normal)")])
    stop();records.append(("STOP",""))
    # Each phase is one third of a 100 kHz nominal clock period.
    times,traces=_trace({"I2C_SCL":scl,"I2C_SDA":sda},300000)
    decoded=int.from_bytes(payload,"big",signed=True)/100
    m={"Adresse":(0x48,"(décimal)"),"NACK adresse":(int(nack),"état")}
    if not nack:m["Température lue"]=(decoded,"°C")
    return BusResult("FAIL" if nack else "PASS","NACK adresse : arrêt de la transaction" if nack else f"0x48 · registre 0x00 · {payload.hex(' ').upper()} → {decoded:.2f} °C",
                     records,times,traces,m,records,("Étape","Réponse"))

def spi_campaign(data,address,memory,wrong_address=False):
    data,address=_byte(data),_byte(address)
    read_address=(address+1)%256 if wrong_address else address
    cs=[];clk=[];mosi=[];miso=[]
    def phase(c,k,o,i):cs.append(c);clk.append(k);mosi.append(o);miso.append(i)
    def transaction(tx,rx):
        phase(1,0,0,0)
        for a,b in zip(tx,rx):
            for bit in range(7,-1,-1):
                o=(a>>bit)&1;i=(b>>bit)&1
                phase(0,0,o,i);phase(0,1,o,i);phase(0,0,o,i)
        phase(1,0,0,0)
    memory[address]=data
    read=memory[read_address]
    transaction([0x02,address,data],[0,0,0])
    transaction([0x03,read_address,0],[0,0,read])
    times,traces=_trace({"SPI_CS":cs,"SPI_SCK":clk,"SPI_MOSI":mosi,"SPI_MISO":miso},3_000_000)
    ok=read_address==address and read==data
    records=[("WRITE",f"02 {address:02X} {data:02X}","—"),
             ("READ",f"03 {read_address:02X} 00",f"00 00 {read:02X}")]
    return BusResult("PASS" if ok else "FAIL",f"Mode 0 · écriture 0x{data:02X} @0x{address:02X} · lecture 0x{read:02X} @0x{read_address:02X}",
                     records,times,traces,{"Écrit":(data,"octet"),"Lu":(read,"octet"),"Adresse correcte":(int(address==read_address),"état")},
                     records,("Opération","MOSI hex","MISO hex"))
