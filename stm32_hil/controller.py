"""PC command builder and response checker for the *host fixture* controller.
The real port remains diagnosis only. No student program or flash access.
"""
from .protocol import Frame, Kind, ProtocolError, Decoder
from dataclasses import dataclass
import subprocess

@dataclass(frozen=True)
class Command:
    kind: Kind
    payload: dict | None = None

def exchange_fixture(executable, commands: list[Command], timeout=5):
    """Run the portable C fixture in a subprocess. Never opens a serial port."""
    if not commands or commands[0].kind != Kind.HELLO:
        raise ValueError("HELLO doit ouvrir la session")
    frames = []
    for seq, command in enumerate(commands, 1):
        f = Frame.json(command.kind, seq, command.payload, flags=1) if command.payload is not None else Frame(command.kind, seq, flags=1)
        frames.append(f.encode())
    result = subprocess.run([str(executable)], input=b"".join(frames), capture_output=True, timeout=timeout, check=True)
    decoder = Decoder()
    received = decoder.feed(result.stdout)
    if decoder.errors or decoder.buffer or len(received) != len(commands):
        raise ProtocolError("Réponses incomplètes ou invalides")
    answers = []
    for seq, (command, frame) in enumerate(zip(commands, received), 1):
        obj = frame.object()
        if command.kind == Kind.HELLO:
            if frame.kind != Kind.CAPS or obj.get("device") != "STM32-Virtual-Lab-HIL" or obj.get("protocol") != 1 or obj.get("transport") != "host-fixture" or obj.get("physical_outputs") is not False:
                raise ProtocolError("CAPS fixture incompatible")
        elif frame.kind not in (Kind.ACK, Kind.NACK) or obj.get("seq") != seq:
            raise ProtocolError("ACK/NACK non corrélé")
        answers.append((frame.kind, obj))
    return answers
