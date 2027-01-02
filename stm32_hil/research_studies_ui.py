"""Desktop registry for prospective research protocols; no participant data."""
from PySide6 import QtWidgets, QtCore
from .research_studies import StudyAccess

class StudiesDialog(QtWidgets.QDialog):
    def __init__(self,auth,token,path,parent=None):
        self.access=StudyAccess(path,auth,token)
        super().__init__(parent)
        self.setWindowTitle("Recherche · Protocoles prospectifs")
        self.resize(810,460)
        layout=QtWidgets.QVBoxLayout(self)
        note=QtWidgets.QLabel("Préenregistrement local avant collecte. Seules les empreintes sont conservées ; une référence d’autorisation ne constitue pas une validation juridique.")
        note.setWordWrap(True);layout.addWidget(note)
        self.table=QtWidgets.QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Code","Type","Enregistré (UTC)","Autorisation"])
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        self.details=QtWidgets.QTextBrowser();self.details.setMaximumHeight(105);layout.addWidget(self.details)
        self.table.currentCellChanged.connect(self.show_details)
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        for title,handler in [("Enregistrer un protocole",self.register),("Référencer une autorisation",self.authorize)]:
            button=QtWidgets.QPushButton(title);row.addWidget(button);button.clicked.connect(handler)
        self.timer=QtCore.QTimer(self);self.timer.timeout.connect(self.check);self.timer.start(1500)
        self.finished.connect(self.timer.stop)
        self.refresh()

    def check(self):
        try:self.access.auth.teacher(self.access.token);return True
        except ValueError:
            self.table.clearContents();self.details.clear();self.rows=[];self.reject();return False

    def refresh(self):
        if not self.check():return
        self.rows=self.access.list()
        self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            for j,v in enumerate((r["code"],r["kind"],r["registered_utc"][:19], "Référence enregistrée" if r["authorization_sha256"] else "Non documentée")):
                self.table.setItem(i,j,QtWidgets.QTableWidgetItem(v))
        self.details.clear()
        if self.rows:self.table.selectRow(0);self.show_details()

    def show_details(self,*_):
        i=self.table.currentRow()
        if not hasattr(self,"rows") or not 0<=i<len(self.rows):return
        r=self.rows[i]
        self.details.setPlainText("Protocole SHA-256 : "+r["protocol_sha256"]+"\nAutorisation SHA-256 : "+(r["authorization_sha256"] or "Non documentée"))

    def register(self):
        if not self.check():return
        code,ok=QtWidgets.QInputDialog.getText(self,"Préenregistrement","Code anonyme (ex. PED-2027-01)")
        if not ok:return
        kind,ok=QtWidgets.QInputDialog.getItem(self,"Type","Domaine",["pedagogie","metrologie"],0,False)
        if not ok:return
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Protocole institutionnel finalisé")
        if not path:return
        try:self.access.register(code,kind,path);self.refresh()
        except (ValueError,OSError):QtWidgets.QMessageBox.warning(self,"Enregistrement refusé","Code invalide ou déjà présent, document vide ou inaccessible.")

    def authorize(self):
        if not self.check():return
        i=self.table.currentRow()
        if not 0<=i<len(self.rows):return
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Référence d’autorisation institutionnelle")
        if not path:return
        try:self.access.record_authorization(self.rows[i]["code"],path);self.refresh()
        except (ValueError,OSError):QtWidgets.QMessageBox.warning(self,"Enregistrement refusé","Référence déjà enregistrée, document vide ou inaccessible.")
