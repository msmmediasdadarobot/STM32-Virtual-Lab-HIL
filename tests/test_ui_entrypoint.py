"""Regression: python -m stm32_hil.ui must display the application."""
import os
import subprocess
import sys

def test_ui_module_launches_window():
    script = """
import runpy
from PySide6 import QtCore, QtWidgets
app = QtWidgets.QApplication([])
def inspect():
    found = any(w.isVisible() and w.windowTitle().startswith("STM32 Virtual Lab HIL")
                for w in app.topLevelWidgets())
    print("WINDOW_OK" if found else "WINDOW_MISSING", flush=True)
    app.exit(0 if found else 2)
QtCore.QTimer.singleShot(50, inspect)
runpy.run_module("stm32_hil.ui", run_name="__main__")
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                            timeout=15, env={**os.environ,"QT_QPA_PLATFORM":"offscreen"})
    assert result.returncode == 0 and "WINDOW_OK" in result.stdout, result.stdout+result.stderr
