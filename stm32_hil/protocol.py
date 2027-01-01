"""PC–HIL protocol v1. Binary framing independent of PySide6/serial."""
from dataclasses import dataclass
from enum import IntEnum
import binascii
import json
import struct

VERSION = 1
MAX_PAYLOAD = 1024
HEADER = struct.Struct("<BBHIHQ")
MAX_FRAME = HEADER.size + MAX_PAYLOAD + 2
MAX_ENCODED = MAX_FRAME + MAX_FRAME // 254 + 1

class Kind(IntEnum):
    HELLO=0x01; CAPS=0x02
    CONFIG=0x10; ARM=0x11; START=0x12; STOP=0x13; SET=0x14
    SAMPLES=0x20; EDGES=0x21; BUS=0x22; STATUS=0x23
    ACK=0x30; NACK=0x31; HEARTBEAT=0x40

class ProtocolError(ValueError):
    pass

def crc16(data: bytes) -> int:
    return binascii.crc_hqx(data, 0xffff)

def cobs_encode(raw: bytes) -> bytes:
    out = bytearray(b"\0")
    start = 0
    code = 1
    for v in raw:
        if v == 0:
            out[start] = code
            start = len(out); out.append(0); code = 1
        else:
            out.append(v); code += 1
            if code == 255:
                out[start] = code
                start = len(out); out.append(0); code = 1
    out[start] = code
    return bytes(out)

def cobs_decode(encoded: bytes) -> bytes:
    if not encoded or b"\0" in encoded:
        raise ProtocolError("COBS invalide")
    out = bytearray()
    i = 0
    while i < len(encoded):
        code = encoded[i]; i += 1
        end = i + code - 1
        if end > len(encoded):
            raise ProtocolError("Bloc COBS tronqué")
        out.extend(encoded[i:end]); i = end
        if code != 255 and i < len(encoded):
            out.append(0)
    return bytes(out)

@dataclass(frozen=True)
class Frame:
    kind: Kind
    seq: int
    payload: bytes = b""
    flags: int = 0
    time_us: int = 0

    def encode(self) -> bytes:
        if len(self.payload) > MAX_PAYLOAD or self.flags & ~3:
            raise ProtocolError("Taille ou flags invalides")
        try:
            head = HEADER.pack(VERSION, int(self.kind), self.flags, self.seq,
                               len(self.payload), self.time_us)
        except struct.error as exc:
            raise ProtocolError("En-tête hors plage") from exc
        body = head + self.payload
        return cobs_encode(body + struct.pack("<H", crc16(body))) + b"\0"

    @classmethod
    def decode(cls, encoded: bytes):
        if len(encoded) > MAX_ENCODED:
            raise ProtocolError("Trame surdimensionnée")
        raw = cobs_decode(encoded)
        if not HEADER.size + 2 <= len(raw) <= MAX_FRAME:
            raise ProtocolError("Longueur de trame invalide")
        ver, typ, flags, seq, length, stamp = HEADER.unpack_from(raw)
        if ver != VERSION or flags & ~3 or length != len(raw) - HEADER.size - 2:
            raise ProtocolError("Version, flags ou longueur invalides")
        if crc16(raw[:-2]) != struct.unpack_from("<H", raw, len(raw)-2)[0]:
            raise ProtocolError("CRC invalide")
        try:
            kind = Kind(typ)
        except ValueError as exc:
            raise ProtocolError("Type inconnu") from exc
        return cls(kind, seq, raw[HEADER.size:-2], flags, stamp)

    @classmethod
    def json(cls, kind, seq, value, flags=0, time_us=0):
        return cls(kind, seq, json.dumps(value, ensure_ascii=True, separators=(",",":"),
                                         allow_nan=False).encode(), flags, time_us)

    def object(self) -> dict:
        try:
            result = json.loads(self.payload.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise ProtocolError("JSON invalide") from exc
        if not isinstance(result, dict):
            raise ProtocolError("Objet JSON requis")
        return result

class Decoder:
    """Bounded stream decoder; drop corrupt/oversized frames until delimiter."""
    def __init__(self):
        self.buffer = bytearray()
        self.dropping = False
        self.errors = 0

    def feed(self, data: bytes) -> list[Frame]:
        result = []
        for byte in data:
            if byte == 0:
                if self.buffer and not self.dropping:
                    try:
                        result.append(Frame.decode(bytes(self.buffer)))
                    except ProtocolError:
                        self.errors += 1
                self.buffer.clear(); self.dropping = False
            elif not self.dropping:
                if len(self.buffer) >= MAX_ENCODED:
                    self.buffer.clear(); self.dropping = True; self.errors += 1
                else:
                    self.buffer.append(byte)
        return result

def samples_payload(channel_id: int, period_ns: int, codes: list[int]) -> bytes:
    if not (1 <= len(codes) <= 508 and 0 < period_ns <= 0xffffffff):
        raise ProtocolError("Bloc d'échantillons invalide")
    if any(not 0 <= c <= 4095 for c in codes):
        raise ProtocolError("Code ADC 12 bits hors plage")
    return struct.pack("<BBHI", channel_id, 1, len(codes), period_ns) + struct.pack(
        f"<{len(codes)}H", *codes)

def unpack_samples(payload: bytes):
    if len(payload) < 8:
        raise ProtocolError("Bloc tronqué")
    channel, fmt, count, period = struct.unpack_from("<BBHI", payload)
    if fmt != 1 or not 1 <= count <= 508 or not period or len(payload) != 8 + 2*count:
        raise ProtocolError("Bloc d'échantillons invalide")
    codes = struct.unpack_from(f"<{count}H", payload, 8)
    if any(c > 4095 for c in codes):
        raise ProtocolError("Code ADC hors plage")
    return channel, period, codes
