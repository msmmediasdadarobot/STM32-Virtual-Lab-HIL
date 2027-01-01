from pathlib import Path
import shutil
import subprocess
import pytest
from stm32_hil.controller import Command, exchange_fixture
from stm32_hil.protocol import Kind, Frame, Decoder, unpack_samples

@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    if not shutil.which("cc"):
        pytest.skip("Compilateur C11 absent")
    root = Path(__file__).resolve().parents[1]/"firmware/HIL_L476RG"
    out = tmp_path_factory.mktemp("controller")/"host_bridge"
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(root/"Core/Inc"),
                    str(root/"Core/Src/hil_protocol.c"),str(root/"Core/Src/hil_controller.c"),
                    str(root/"tests/host_bridge.c"),"-o",str(out)],check=True)
    return out

def test_cross_language_lifecycle(executable):
    commands = [Command(Kind.HELLO,{}),Command(Kind.CONFIG,{"profile":"TP06"}),
                Command(Kind.ARM,{"confirmed":True}),Command(Kind.START),
                Command(Kind.SET,{"value":2500}),Command(Kind.HEARTBEAT),Command(Kind.STOP)]
    answers=exchange_fixture(executable,commands)
    assert answers[0][0]==Kind.CAPS
    assert all(k==Kind.ACK for k,_ in answers[1:])

def test_cross_language_rejection(executable):
    commands=[Command(Kind.HELLO,{}),Command(Kind.CONFIG,{"profile":"TP08"}),
              Command(Kind.START),Command(Kind.ARM,{"confirmed":True}),Command(Kind.START),
              Command(Kind.SET,{"value":2000}),Command(Kind.STOP)]
    answers=exchange_fixture(executable,commands)
    assert answers[2][1]["code"]=="BAD_STATE"
    assert answers[5][1]["code"]=="BAD_PARAM"

def test_duplicate_corrupt_and_stop(executable):
    frames=[Frame.json(Kind.HELLO,1,{}),Frame.json(Kind.CONFIG,2,{"profile":"TP02"}),
            Frame.json(Kind.CONFIG,2,{"profile":"TP02"}),Frame.json(Kind.CONFIG,2,{"profile":"TP06"}),
            Frame(Kind.STOP,1)]
    raw=frames[0].encode()+b"\x02\x00"+b"".join(f.encode() for f in frames[1:])
    p=subprocess.run([str(executable)],input=raw,capture_output=True,check=True,timeout=5)
    received=Decoder().feed(p.stdout)
    assert [f.kind for f in received]==[Kind.CAPS,Kind.ACK,Kind.ACK,Kind.NACK,Kind.ACK]
    assert received[1]==received[2]
