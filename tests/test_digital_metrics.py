import pytest
from stm32_hil.digital_metrics import measure_digital

def test_square_wave_midpoint():
    t=[i*100000 for i in range(121)]
    v=[int((i%40)<20) for i in range(121)]
    m=measure_digital(t,v)
    assert m['complete_cycles']==2
    assert m['period_s']==pytest.approx(4)
    assert m['frequency_hz']==pytest.approx(.25)
    assert m['duty_pct']==pytest.approx(50)
    assert m['sample_rate_hz']==pytest.approx(10)
    assert m['period_mean_bracket_s']==pytest.approx([3.95,4.05])

def test_constant_and_incomplete_capture():
    for v in ([0,0,0],[0,1,0]):
        m=measure_digital([0,100000,200000],v)
        assert m['period_s'] is None and m['duty_pct'] is None

@pytest.mark.parametrize('t,v',[([0,0],[0,1]),([0,1],[0]),([0,1],[0,2]),([0.0,1],[0,1])])
def test_invalid_data(t,v):
    with pytest.raises(ValueError):measure_digital(t,v)
