"""Regression: python -m stm32_hil.ui must display the application."""
import os
import subprocess
import sys
import site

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


def test_package_entrypoint_clean_home_teacher_login(tmp_path):
    """Exercise the exact package entry point and authenticated research view."""
    script = """
import runpy
from PySide6 import QtCore, QtWidgets
app = QtWidgets.QApplication([])
def inspect_login():
    dialog = next((w for w in app.topLevelWidgets() if w.isVisible() and
                   w.windowTitle() == "STM32 Virtual Lab HIL — Connexion"),None)
    if dialog is None:
        print("LOGIN_MISSING",flush=True);app.exit(2);return
    fields = dialog.findChildren(QtWidgets.QLineEdit)
    if len(fields)!=3:
        print("SETUP_FIELDS_MISSING",flush=True);app.exit(3);return
    for field,value in zip(fields,["fixture-prof","fixture-password","fixture-password"]):
        field.setText(value)
    QtCore.QTimer.singleShot(100, inspect_main)
    buttons=dialog.findChild(QtWidgets.QDialogButtonBox)
    buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Ok).click()
def inspect_main():
    window = next((w for w in app.topLevelWidgets() if w.isVisible() and
                   isinstance(w,QtWidgets.QMainWindow)),None)
    if window is None:
        print("MAIN_MISSING",flush=True);app.exit(4);return
    button=next((b for b in window.findChildren(QtWidgets.QPushButton)
                 if b.text()=="Recherche scientifique"),None)
    if button is None:
        print("RESEARCH_MISSING",flush=True);app.exit(5);return
    QtCore.QTimer.singleShot(100, inspect_research)
    button.click()
    window.close()
def inspect_research():
    dialog=next((w for w in app.topLevelWidgets() if w.isVisible() and
                w.windowTitle()=="NucleoLab · Recherche scientifique"),None)
    print("PACKAGE_RESEARCH_OK" if dialog else "RESEARCH_DIALOG_MISSING",flush=True)
    if dialog:dialog.accept()
    else:app.exit(6)
QtCore.QTimer.singleShot(100,inspect_login)
runpy.run_module("stm32_hil",run_name="__main__")
"""
    result=subprocess.run([sys.executable,"-c",script],capture_output=True,text=True,
                          timeout=25,env={**os.environ,"HOME":str(tmp_path),"USERPROFILE":str(tmp_path),
                                           "PYTHONUSERBASE":site.getuserbase(),
                                           "QT_QPA_PLATFORM":"offscreen"})
    assert result.returncode==0 and "PACKAGE_RESEARCH_OK" in result.stdout,result.stdout+result.stderr
