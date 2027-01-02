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
    def test_capture_preview_and_pdf(self):
        from unittest.mock import patch
        from PySide6 import QtCore,QtGui
        from stm32_hil.simulation import Simulation
        from stm32_hil.profiles import load_catalog
        from stm32_hil.notebook_render import evidence_report
        from stm32_hil.notebook_ui import export_pdf,normalized_image
        s=Simulation(load_catalog()["TP15"]);s.arm();s.start();s.run_bus()
        row=self.store.attach_simulation(self.row["id"],self.row["revision"],s,s.snapshot())
        img=QtGui.QImage(64,48,QtGui.QImage.Format.Format_RGB32);img.fill(QtGui.QColor("red"))
        png=self.store.register.path.parent/"photo.png";self.assertTrue(img.save(str(png)))
        row=self.store.attach_image(row["id"],row["revision"],"Photo",normalized_image(png))
        d=NotebookDialog(self.store,row);self.addCleanup(d.deleteLater)
        self.assertEqual(d.evidence_list.count(),2)
        items=self.store.evidence(row["id"],True)
        doc=QtGui.QTextDocument();evidence_report(row,items,doc)
        self.assertIn("SIMULATION DE RÉFÉRENCE",doc.toPlainText())
        for item in items:
            image=doc.resource(QtGui.QTextDocument.ResourceType.ImageResource,QtCore.QUrl(f"evidence:{item['id']}"))
            self.assertIsNotNone(image)
        output=png.with_suffix(".pdf")
        with patch.object(QtWidgets.QFileDialog,"getSaveFileName",return_value=(str(output),"PDF")):
            self.assertTrue(export_pdf(d,self.store,row))
        self.assertIn(b"/Subtype /Image",output.read_bytes())
