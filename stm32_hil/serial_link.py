"""Real mode L1: diagnostic handshake only, no ARM/START/SET operations."""
import time
from .protocol import Decoder, Frame, Kind, ProtocolError

def ports():
    from serial.tools import list_ports
    return [(p.device,p.description) for p in list_ports.comports()]

def probe(port: str, timeout=2.0, serial_factory=None):
    """HELLO/CAPS, no signal generation. Close after probe, no heartbeat needed."""
    if serial_factory is None:
        from serial import Serial
        serial_factory=Serial
    codec=Decoder()
    with serial_factory(port, baudrate=115200, timeout=.1, write_timeout=.5) as link:
        link.write(Frame.json(Kind.HELLO,1,{"client":"STM32 Virtual Lab HIL","version":1},flags=1).encode())
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            for frame in codec.feed(link.read(256)):
                if frame.kind==Kind.CAPS:
                    obj=frame.object()
                    if obj.get("device")!="STM32-Virtual-Lab-HIL" or obj.get("protocol")!=1:
                        raise ProtocolError("Le périphérique n'est pas une HIL v1 compatible")
                    return obj
    raise TimeoutError("Aucune réponse CAPS compatible (liaison fermée).")
