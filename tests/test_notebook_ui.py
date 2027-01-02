"""Qt regression for the notebook, skipped if Qt is unavailable."""
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
try:from PySide6 import QtWidgets
except ImportError:QtWidgets=None
if QtWidgets:
    from stm32_hil.notebook import NotebookStore
    from stm32_hil.notebook_ui import NotebookDialog,InboxDialog

@unittest.skipIf(QtWidgets is None,"PySide6 indisponible")
class NotebookUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.store=NotebookStore(Path(temp.name)/"db.sqlite")
        s=self.store.register.add_student("E1","Test","G1","2027")
        t=self.store.register.add_session("Séance","TP15","G1")
        self.row=self.store.open(s,t)
    def test_save_and_instruments(self):
        d=NotebookDialog(self.store,self.row,allow_instruments=True)
        self.addCleanup(d.deleteLater)
        d.editors["measurements"].setPlainText("Mesure 50 °C")
        self.assertEqual(d.progress.value(),1)
        d.instruments()
        self.assertEqual(d.instrument_profile,"TP15")
        self.assertEqual(self.store.get(self.row["id"])["content"]["measurements"],"Mesure 50 °C")
    def test_locked_and_inbox(self):
        d=NotebookDialog(self.store,self.row)
        self.addCleanup(d.deleteLater)
        for editor in d.editors.values():editor.setPlainText("Texte")
        self.assertTrue(d.commit(True))
        self.assertFalse(d.save_button.isEnabled())
        self.assertTrue(all(e.isReadOnly() for e in d.editors.values()))
        inbox=InboxDialog(self.store)
        self.addCleanup(inbox.deleteLater)
        self.assertEqual(inbox.table.rowCount(),1)
        self.assertEqual(inbox.table.item(0,5).text(),"Remis")
