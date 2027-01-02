"""Teacher coordination panel; evaluators use the isolated local Web portal."""
import json
import secrets
import sqlite3
from PySide6 import QtWidgets,QtCore
from .scientific_review import ScientificReview
from .research_studies import StudyAccess
from .pedagogy_ui import grid,fill,button,form_dialog
from .auth_ui import password_edit

class ScientificReviewDialog(QtWidgets.QDialog):
    def __init__(self,auth,token,path,parent=None):
        super().__init__(parent)
        self.auth,self.token=auth,token
        self.store=ScientificReview(path);self.coordinator=self.store.coordinator(auth,token)
        self.studies=StudyAccess(path,auth,token)
        self.setWindowTitle("Recherche · Double correction scientifique");self.resize(1000,650)
        layout=QtWidgets.QVBoxLayout(self)
        label=QtWidgets.QLabel("Dossiers anonymisés · grille /100 · correcteurs indépendants A, B et C. Le portail Web local est réservé aux comptes individuels.")
        label.setWordWrap(True);layout.addWidget(label)
        self.reviewers=grid(["Identifiant","Actif","Mot de passe temporaire"]);self.reviewers.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch);layout.addWidget(self.reviewers,1)
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        button(row,"Créer correcteur",self.create_reviewer);button(row,"Activer / désactiver",self.toggle);button(row,"Réinitialiser mot de passe",self.reset)
        self.cases=grid(["Étude","Dossier","État","Corrections verrouillées","Note finale /100"]);self.cases.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch);layout.addWidget(self.cases,2)
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        button(row,"Nouveau dossier",self.create_case);button(row,"Actualiser",self.refresh);button(row,"Concordance",self.aggregate);button(row,"Audit du dossier",self.audit);button(row,"Exporter agrégats",self.export)
        self.details=QtWidgets.QPlainTextEdit();self.details.setReadOnly(True);self.details.setMaximumHeight(135);layout.addWidget(self.details)
        self.timer=QtCore.QTimer(self);self.timer.timeout.connect(self.check);self.timer.start(1500);self.finished.connect(self.timer.stop)
        self.refresh()
    def check(self):
        try:self.auth.teacher(self.token);return True
        except ValueError:self.reviewers.clearContents();self.cases.clearContents();self.details.clear();self.reject();return False
    def refresh(self):
        if not self.check():return
        self.reviewer_rows=self.coordinator.reviewers();self.case_rows=self.coordinator.cases()
        fill(self.reviewers,[[r["login"],"Oui" if r["enabled"] else "Non","Oui" if r["must_change"] else "Non"] for r in self.reviewer_rows])
        labels={"DOUBLE_CORRECTION":"Cotation A/B","CONSENSUS_REQUIRED":"Consensus requis","THIRD_REQUIRED":"Arbitrage C requis","THIRD_AFTER_DISAGREEMENT":"Désaccord · C requis","FINAL_MEAN":"Final · moyenne","FINAL_MEDIAN":"Final · médiane","FINAL_CONSENSUS":"Final · consensus","FINAL_MEDIAN_AFTER_DISAGREEMENT":"Final · médiane (désaccord)"}
        fill(self.cases,[[r["study"],r["code"],labels.get(r["state"],r["state"]),", ".join(r["submitted"]),r["final"]] for r in self.case_rows])
    def create_reviewer(self):
        login=QtWidgets.QLineEdit();pw=password_edit();pw.setText(secrets.token_urlsafe(18))
        show=QtWidgets.QCheckBox("Afficher le mot de passe temporaire à remettre individuellement")
        show.toggled.connect(lambda val:pw.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal if val else QtWidgets.QLineEdit.EchoMode.Password))
        ok,_=form_dialog(self,"Compte correcteur", [("Identifiant",login),("Mot de passe temporaire",pw),("",show)],
                        lambda:self.coordinator.create_reviewer(login.text(),pw.text()))
        if ok:self.refresh()
    def reset(self):
        i=self.reviewers.currentRow()
        if not 0<=i<len(self.reviewer_rows):return
        r=self.reviewer_rows[i];pw=password_edit();pw.setText(secrets.token_urlsafe(18))
        show=QtWidgets.QCheckBox("Afficher le mot de passe temporaire à remettre individuellement")
        show.toggled.connect(lambda val:pw.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal if val else QtWidgets.QLineEdit.EchoMode.Password))
        ok,_=form_dialog(self,"Réinitialiser "+r["login"],[("Mot de passe temporaire",pw),("",show)],lambda:self.coordinator.reset_reviewer(r["id"],pw.text()))
        if ok:self.refresh()
    def toggle(self):
        i=self.reviewers.currentRow()
        if not 0<=i<len(self.reviewer_rows):return
        r=self.reviewer_rows[i]
        try:self.coordinator.set_enabled(r["id"],not bool(r["enabled"]));self.refresh()
        except (ValueError,sqlite3.Error) as exc:self.details.setPlainText(str(exc))
    def create_case(self):
        if not self.check():return
        studies=[s for s in self.studies.list() if s["kind"]=="pedagogie" and s["authorization_sha256"]]
        reviewers=[r for r in self.coordinator.reviewers() if r["enabled"]]
        if not studies or len(reviewers)<3:
            self.details.setPlainText("Un protocole pédagogique avec référence d’autorisation et trois correcteurs actifs sont requis.");return
        study=QtWidgets.QComboBox()
        for s in studies:study.addItem(s["code"],s["code"])
        code=QtWidgets.QLineEdit();combos=[QtWidgets.QComboBox() for _ in range(3)]
        for i,w in enumerate(combos):
            for r in reviewers:w.addItem(r["login"],r["id"])
            w.setCurrentIndex(i)
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Production anonymisée à référencer (fichier local, empreinte seulement)")
        if not path:return
        fields=[("Protocole",study),("Code anonyme sans nom ni groupe",code)]+[(f"Correcteur {slot}",w) for slot,w in zip("ABC",combos)]
        ok,_=form_dialog(self,"Dossier à double correction",fields,lambda:self.coordinator.create_case(study.currentData(),code.text(),path,[w.currentData() for w in combos]))
        if ok:self.refresh()
    def aggregate(self):
        i=self.cases.currentRow()
        if not 0<=i<len(self.case_rows):return
        self.details.setPlainText(json.dumps(self.coordinator.aggregate(self.case_rows[i]["study"]),ensure_ascii=False,indent=2))

    def audit(self):
        i=self.cases.currentRow()
        if not 0<=i<len(self.case_rows):return
        try:self.details.setPlainText(json.dumps(self.coordinator.audit_case(self.case_rows[i]["id"]),ensure_ascii=False,indent=2))
        except (ValueError,sqlite3.Error) as exc:self.details.setPlainText(str(exc))
    def export(self):
        i=self.cases.currentRow()
        if not 0<=i<len(self.case_rows):return
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter concordance agrégée","concordance.json","JSON (*.json)")
        if not path:return
        try:
            result=self.coordinator.aggregate(self.case_rows[i]["study"])
            with open(path,"x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        except (ValueError,OSError,sqlite3.Error) as exc:self.details.setPlainText(str(exc))
