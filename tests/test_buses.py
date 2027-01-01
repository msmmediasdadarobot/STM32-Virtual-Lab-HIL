import csv
import numpy as np
import pytest
from stm32_hil.buses import dma_campaign,uart_campaign,uart_bits,uart_decode,i2c_campaign,spi_campaign,BUS_IDS
from stm32_hil.profiles import load_catalog
from stm32_hil.simulation import Simulation
from stm32_hil.storage import export_bus_csv

def test_dma():
    r=dma_campaign(.8,2.5)
    assert r.status=="PASS" and len(r.records)==100
    assert r.measurements["Erreur maximale"][0]<.5
    assert r.records[0][1:3]==(.8,2.5)
    assert r.records[10][1:3]==(2.5,.8)
    f=dma_campaign(.8,2.5,True)
    assert f.status=="FAIL" and len(f.records)==99 and np.isnan(f.traces["ADC1_V"][49])
    with pytest.raises(ValueError): dma_campaign(1,1)

def test_uart():
    assert uart_bits(bytes([0x81]))==[0,1,0,0,0,0,0,0,1,1]
    assert uart_decode(uart_bits(bytes(range(256))))==bytes(range(256))
    with pytest.raises(ValueError): uart_decode([1]*10)
    r=uart_campaign(255)
    assert r.status=="PASS" and len(r.records)==1000
    assert r.records[1][1:3]==("00","00")
    f=uart_campaign(255,True)
    assert f.status=="FAIL" and f.measurements["Erreurs"][0]==1
    assert f.records[500][-1]=="DIFF"
    assert np.any(f.traces["UART_TX"]!=f.traces["UART_RX"])
    assert np.diff(r.times)[0]==pytest.approx(1/(4*115200))

@pytest.mark.parametrize("temp,encoded",[(-10.25,("FB","FF")),(0,("00","00")),(25.5,("09","F6")),(125,("30","D4"))])
def test_i2c(temp,encoded):
    r=i2c_campaign(temp)
    assert r.status=="PASS" and r.measurements["Température lue"][0]==temp
    assert r.records[-3][0].endswith(encoded[0]) and r.records[-2][0].endswith(encoded[1])
    assert r.records[-2][1]=="NACK final (normal)"
    f=i2c_campaign(temp,True)
    assert f.status=="FAIL" and len(f.records)==3 and "Température lue" not in f.measurements

def test_spi():
    memory=bytearray(256)
    assert spi_campaign(0xA5,42,memory).status=="PASS"
    assert memory[42]==0xA5
    r=spi_campaign(0xA5,41,memory,True)
    assert r.status=="FAIL" and r.measurements["Lu"][0]==0xA5
    assert r.traces["SPI_CS"][0]==3.3 and r.traces["SPI_SCK"][0]==0
    with pytest.raises(ValueError):spi_campaign(256,0,memory)

@pytest.mark.parametrize("tp",BUS_IDS)
def test_lifecycle_and_export(tp,tmp_path):
    sim=Simulation(load_catalog()[tp])
    with pytest.raises(RuntimeError):sim.run_bus()
    sim.arm();sim.start()
    assert not sim.snapshot().measurements
    result=sim.run_bus(2.5 if tp=="TP09" else 42)
    assert result.status=="PASS" and sim.snapshot().measurements
    path=tmp_path/"bus.csv";export_bus_csv(path,tp,result)
    with path.open() as f: rows=list(csv.reader(f))
    assert len(rows)==len(result.records)+1
    assert rows[1][:3]==["SIMULATION",tp,"PASS"]
    sim.stop();assert not sim.snapshot().measurements

def test_gui_bus_workflow(tmp_path,monkeypatch):
    from PySide6 import QtWidgets
    from stm32_hil.ui import LabWindow
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr("stm32_hil.ui.ports",lambda:[])
    w=LabWindow(tmp_path/"sessions.sqlite")
    w.show();app.processEvents()
    for tp in BUS_IDS:
        for i in range(w.tp_list.count()):
            if w.tp_list.item(i).text().startswith(tp+" "):
                w.tp_list.setCurrentRow(i);break
        assert w.sim.profile.id==tp
        assert w.value.value()==w.sim.profile.default
        w.arm.click();w.start.click()
        assert not w.export.isEnabled()
        w.bus_run.click();app.processEvents()
        assert w.bus_status.text().startswith("PASS") and w.bus_table.rowCount()>0
        assert w.export.isEnabled()
        w.bus_fault.setChecked(True);w.bus_run.click();assert w.bus_status.text().startswith("FAIL")
        w.stop.click()
        assert w.bus_table.rowCount()==0
    w.mode.setCurrentIndex(1)
    assert not w.bus_run.isEnabled() and not w.export.isEnabled()
    w.close()
