"""Teacher-only Desktop research dialog."""
from PySide6 import QtWidgets
from .research import metrology,pedagogy,register,list_runs,RUBRIC
from .research_report import export_pack
import json

class ResearchDialog(QtWidgets.QDialog):
    def __init__(self,auth,token,path,parent=None):
        auth.teacher(token)
        super().__init__(parent)
        self.auth,self.token,self.path=auth,token,path
        self.setWindowTitle("NucleoLab · Recherche scientifique")
        self.resize(850,650)
        layout=QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel("Études locales · données agrégées uniquement"))
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        for title,fn,ext in [("Importer métrologie",metrology,"*.xlsx"),("Importer étude pédagogique",pedagogy,"*.docx")]:
            button=QtWidgets.QPushButton(title);row.addWidget(button)
            button.clicked.connect(lambda _,f=fn,e=ext:self.import_source(f,e))
        self.list=QtWidgets.QComboBox();layout.addWidget(self.list)
        self.details=QtWidgets.QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details)
        self.list.currentIndexChanged.connect(self.show_run)
        export=QtWidgets.QPushButton("Exporter le pack agrégé");layout.addWidget(export);export.clicked.connect(self.export)
        rubric=QtWidgets.QPushButton("Grille scientifique (/100)");layout.addWidget(rubric)
        rubric.clicked.connect(lambda: self.details.setPlainText(json.dumps(RUBRIC,ensure_ascii=False,indent=2)))
        self.refresh()
    def refresh(self):
        self.auth.teacher(self.token)
        self.runs=list_runs(self.path)
        self.list.clear()
        for r in self.runs:self.list.addItem(r["study"]+" · "+r["source_kind"]+" · "+r["analysis_utc"])
        self.show_run(self.list.currentIndex())
    def show_run(self,i):
        self.details.setPlainText(json.dumps(self.runs[i],ensure_ascii=False,indent=2) if 0<=i<len(self.runs) else "Aucune étude importée.")
    def import_source(self,fn,ext):
        try:
            self.auth.teacher(self.token)
            path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Sélectionner un fichier local","",f"Document ({ext})")
            if path:register(self.path,fn(path));self.refresh()
        except Exception as exc:QtWidgets.QMessageBox.warning(self,"Import refusé",str(exc))
    def export(self):
        try:
            self.auth.teacher(self.token)
            i=self.list.currentIndex()
            if i<0:return
            p=QtWidgets.QFileDialog.getExistingDirectory(self,"Dossier de sortie")
            if p:export_pack(self.runs[i],p)
        except Exception as exc:QtWidgets.QMessageBox.warning(self,"Export refusé",str(exc))
