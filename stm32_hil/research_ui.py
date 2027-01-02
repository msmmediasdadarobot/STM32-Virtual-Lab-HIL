"""Teacher-only Desktop research dialog."""
from PySide6 import QtWidgets,QtCore
from .research import metrology,pedagogy,RUBRIC,ResearchAccess
from .research_report import html_report
from pathlib import Path
import json

class ResearchDialog(QtWidgets.QDialog):
    def __init__(self,auth,token,path,parent=None):
        self.access=ResearchAccess(path,auth,token)
        super().__init__(parent)
        self.setWindowTitle("NucleoLab · Recherche scientifique")
        self.resize(940,680)
        layout=QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel("Études locales · données agrégées uniquement"))
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        self.metro_button=QtWidgets.QPushButton("Importer métrologie")
        self.pedagogy_button=QtWidgets.QPushButton("Importer étude pédagogique")
        row.addWidget(self.metro_button);row.addWidget(self.pedagogy_button)
        self.metro_button.clicked.connect(lambda:self.import_source(metrology,"*.xlsx"))
        self.pedagogy_button.clicked.connect(lambda:self.import_source(pedagogy,"*.docx"))
        self.list=QtWidgets.QComboBox();layout.addWidget(self.list)
        self.details=QtWidgets.QTextBrowser();self.details.setOpenLinks(False);self.details.setOpenExternalLinks(False);layout.addWidget(self.details)
        self.list.currentIndexChanged.connect(self.show_run)
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        self.export_button=QtWidgets.QPushButton("Exporter le pack agrégé");row.addWidget(self.export_button);self.export_button.clicked.connect(self.export)
        self.rubric_button=QtWidgets.QPushButton("Grille scientifique (/100)");row.addWidget(self.rubric_button)
        self.rubric_button.clicked.connect(self.show_rubric)
        self.studies_button=QtWidgets.QPushButton("Protocoles prospectifs");row.addWidget(self.studies_button)
        self.studies_button.clicked.connect(self.open_studies)
        self.review_button=QtWidgets.QPushButton("Double correction");row.addWidget(self.review_button)
        self.review_button.clicked.connect(self.open_review)
        self.refresh()
        self.session_timer=QtCore.QTimer(self);self.session_timer.timeout.connect(self.authorized);self.session_timer.start(1500)
        self.finished.connect(self.session_timer.stop)
    def authorized(self):
        try:self.access.check();return True
        except ValueError:
            self.runs=[];self.details.clear();self.reject();return False
    def refresh(self):
        self.runs=self.access.runs()
        self.list.blockSignals(True)
        try:
            self.list.clear()
            for r in self.runs:self.list.addItem(r["study"]+" · "+r["source_kind"]+" · "+r["analysis_utc"])
        finally:self.list.blockSignals(False)
        self.export_button.setEnabled(bool(self.runs))
        self.show_run(self.list.currentIndex())
    def show_run(self,i):
        if self.authorized():
            self.details.setHtml(html_report(self.runs[i])) if 0<=i<len(self.runs) else self.details.setPlainText("Aucune étude importée.")
    def show_rubric(self):
        if self.authorized():self.details.setPlainText("\n\n".join(name+" · "+str(sum(items.values()))+" points\n"+"\n".join(f"  {k} : {v}" for k,v in items.items()) for name,items in RUBRIC.items()))
    def open_studies(self):
        if self.authorized():
            from .research_studies_ui import StudiesDialog
            StudiesDialog(self.access.auth,self.access.token,self.access.path,self).exec()
    def open_review(self):
        if self.authorized():
            from .scientific_review_ui import ScientificReviewDialog
            ScientificReviewDialog(self.access.auth,self.access.token,self.access.path,self).exec()
    def import_source(self,fn,ext):
        try:
            if not self.authorized():return
            path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Sélectionner un fichier local","",f"Document ({ext})")
            if not path:return
            kwargs={}
            if fn is pedagogy:
                matrix,_=QtWidgets.QFileDialog.getOpenFileName(self,"Matrice kappa agrégée (facultatif : Annuler pour ignorer)","","JSON (*.json)")
                if matrix:kwargs["kappa_matrix"]=json.loads(Path(matrix).read_text(encoding="utf-8"))
                ref,_=QtWidgets.QFileDialog.getOpenFileName(self,"Version antérieure attestant la provenance synthétique (facultatif)","","Document (*.docx)")
                if ref:kwargs["synthetic_reference"]=ref
            elif fn is metrology:
                choice,ok=QtWidgets.QInputDialog.getItem(self,"Provenance","Statut de la source :",["Mesures historiques déclarées","Données synthétiques de test"],0,False)
                if not ok:return
                kwargs["source_kind"]="synthetic_test" if choice=="Données synthétiques de test" else "historical_reported_measurements"
            self.access.import_source(fn,path,**kwargs);self.refresh()
        except Exception:
            if self.authorized():QtWidgets.QMessageBox.warning(self,"Import refusé","Document incompatible, provenance non attestée ou données invalides.")
    def export(self):
        try:
            if not self.authorized():return
            i=self.list.currentIndex()
            if i<0:return
            p=QtWidgets.QFileDialog.getExistingDirectory(self,"Dossier de sortie vide")
            if p:self.access.export(self.runs[i],p)
        except Exception:
            if self.authorized():QtWidgets.QMessageBox.warning(self,"Export refusé","Choisir un dossier accessible sans fichiers de pack existants.")
