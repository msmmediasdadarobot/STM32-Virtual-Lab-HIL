import pytest
from stm32_hil.protocol import *

@pytest.mark.parametrize("payload",[b"",b"\0",bytes(range(256))*4,b"abc\0\0xyz",b"x"*1024])
def test_roundtrip(payload):
    frame=Frame(Kind.SAMPLES,123,payload,1,987654)
    assert Frame.decode(frame.encode()[:-1])==frame

def test_crc_reference():
    assert crc16(b"123456789")==0x29b1

def test_stream_split_and_resync():
    f=Frame.json(Kind.HELLO,1,{"version":1},1)
    good=f.encode()
    d=Decoder()
    assert d.feed(good[:3])==[]
    assert d.feed(good[3:])==[f]
    damaged=bytearray(good); damaged[5]^=2
    assert d.feed(bytes(damaged)+good)==[f]
    assert d.errors==1
    assert d.feed(b"x"*(MAX_ENCODED+50)+b"\0"+good)==[f]
    assert d.errors==2

def test_limits_and_samples():
    with pytest.raises(ProtocolError):
        Frame(Kind.HELLO,1,b"x"*1025).encode()
    with pytest.raises(ProtocolError):
        Frame(Kind.ARM,1,flags=4).encode()
    assert unpack_samples(samples_payload(3,100000,[0,1024,4095]))==(3,100000,(0,1024,4095))
    with pytest.raises(ProtocolError): unpack_samples(b"x")
    with pytest.raises(ProtocolError): samples_payload(0,1,[4096])
    with pytest.raises(ProtocolError): cobs_decode(b"\x05\x01")

def test_json_wrong_type():
    with pytest.raises(ProtocolError): Frame(Kind.CAPS,1,b"[]").object()
