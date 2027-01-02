"""Regression of the modal forms and persistent roster."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    QtCore = QtWidgets = None

if QtWidgets is not None:
    from stm32_hil.pedagogy import Register
    from stm32_hil.pedagogy_ui import PedagogyDialog


@unittest.skipIf(QtWidgets is None, "PySide6 unavailable")
class PedagogyForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "registry.sqlite3"
        self.window = PedagogyDialog(self.path)
        self.addCleanup(self.window.close)

    def interact(self, action, fill):
        errors = []
        def interact_modal():
            dialog = self.app.activeModalWidget()
            try:
                self.assertIsInstance(dialog, QtWidgets.QDialog)
                fill(dialog)
            except Exception as exc:
                errors.append(exc)
                if dialog is not None:
                    dialog.reject()
        timer = QtCore.QTimer()
        timer.setSingleShot(True)
        def timeout():
            errors.append(AssertionError("Modal form did not close"))
            dialog = self.app.activeModalWidget()
            if dialog is not None:
                dialog.reject()
        timer.timeout.connect(timeout)
        timer.start(3000)
        QtCore.QTimer.singleShot(0, interact_modal)
        try:
            action()
        finally:
            timer.stop()
        if errors:
            raise errors[0]

    def save(self, dialog):
        dialog.findChild(QtWidgets.QDialogButtonBox).button(
            QtWidgets.QDialogButtonBox.StandardButton.Save).click()

    def add(self, code="E001", name="Étudiant Test"):
        def fill(dialog):
            for widget, value in zip(dialog.findChildren(QtWidgets.QLineEdit),
                                     (code, name, "G1", "2026-2027")):
                widget.setText(value)
            self.save(dialog)
        self.interact(self.window.add_student, fill)

    def test_add_and_reopen(self):
        self.add()
        self.assertEqual(self.window.roster.rowCount(), 1)
        self.assertEqual(self.window.roster.currentRow(), 0)
        self.assertEqual(self.window.roster.item(0, 1).text(), "E001")
        self.assertIn("succès", self.window.feedback.text())
        self.assertEqual(Register(self.path).students()[0]["name"], "Étudiant Test")
        other = PedagogyDialog(self.path)
        try:
            self.assertEqual(other.roster.rowCount(), 1)
        finally:
            other.close()

    def test_validation_retains_input_then_saves(self):
        self.add()
        def fill(dialog):
            widgets = dialog.findChildren(QtWidgets.QLineEdit)
            for widget, value in zip(widgets, ("E001", "Autre nom", "G1", "2026-2027")):
                widget.setText(value)
            self.save(dialog)
            self.assertTrue(dialog.isVisible())
            self.assertTrue(any("déjà utilisé" in w.text() for w in dialog.findChildren(QtWidgets.QLabel)))
            self.assertEqual(widgets[1].text(), "Autre nom")
            widgets[0].setText("E002")
            self.save(dialog)
        self.interact(self.window.add_student, fill)
        self.assertEqual(self.window.roster.rowCount(), 2)
        self.assertEqual(len(Register(self.path).students()), 2)

    def test_edit_and_create_session(self):
        self.add()
        def edit(dialog):
            dialog.findChildren(QtWidgets.QLineEdit)[0].setText("Nom modifié")
            self.save(dialog)
        self.interact(self.window.edit_student, edit)
        self.assertEqual(self.window.roster.item(0, 2).text(), "Nom modifié")
        def session(dialog):
            dialog.findChildren(QtWidgets.QLineEdit)[0].setText("Atelier")
            self.save(dialog)
        self.interact(self.window.add_session, session)
        self.assertEqual(self.window.sessions.rowCount(), 1)
        self.assertEqual(Register(self.path).sessions()[0]["label"], "Atelier")

    def test_roster_filters_and_progress(self):
        self.add()
        self.add("E002", "Second")
        self.assertEqual(self.window.progress_table.rowCount(), 2)
        self.window.roster_search.setText("E002")
        self.assertEqual(self.window.roster.rowCount(), 1)
        self.assertEqual(self.window.progress_table.rowCount(), 1)
        self.assertEqual(self.window.progress_table.item(0,0).text(), "E002")
        sid=next(r["id"] for r in self.window.register.students() if r["code"]=="E002")
        self.window.register.set_student_active(sid,False)
        self.window.refresh()
        self.assertEqual(self.window.roster.rowCount(),0)
        self.window.roster_state.setCurrentIndex(1)
        self.assertEqual(self.window.roster.rowCount(),1)
        self.assertEqual(self.window.roster.item(0,5).text(),"Archivé")
        self.window.sheet_select.setCurrentText("TP15")
        self.assertIn("PID",self.window.sheet_view.toPlainText())

    def test_submitted_notebook_visible_and_grade_separate(self):
        self.add()
        store=self.window.notebook_store
        sid=self.window.register.students()[0]["id"]
        tid=self.window.register.add_session("Atelier","TP01","G1")
        row=store.open(sid,tid)
        from stm32_hil.notebook import FIELDS
        store.save(row["id"],row["revision"],{k:"Réponse" for k,_ in FIELDS},True)
        self.window.refresh()
        self.assertEqual(self.window.inbox.table.rowCount(),1)
        self.assertIn("1 en attente",self.window.pending_button.text())
        self.window.open_inbox()
        self.assertEqual(self.window.tabs.currentWidget(),self.window.inbox)
        self.window.inbox.table.selectRow(0)
        def correct(dialog):
            dialog.findChild(QtWidgets.QLineEdit).setText("Prof")
            dialog.findChild(QtWidgets.QPlainTextEdit).setPlainText("Justification")
            dialog.findChild(QtWidgets.QDoubleSpinBox).setValue(16.5)
            dialog.findChild(QtWidgets.QCheckBox).setChecked(True)
            self.save(dialog)
        self.interact(self.window.inbox.review,correct)
        self.assertEqual(self.window.inbox.table.item(0,7).text(),"16.5")
        self.assertIn("0 en attente",self.window.pending_button.text())
        self.assertEqual(self.window.results.rowCount(),0)
        self.assertEqual(self.window.report_progress_table.item(0,2).text(),"16.5/20")
        self.assertEqual(self.window.progress_table.item(0,2).text(),"—")
