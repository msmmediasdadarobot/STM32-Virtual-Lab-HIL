"""Qt carnet étudiant, sans commande directe sur la carte ni notation."""
import sqlite3
import tempfile
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets,QtPrintSupport
from .notebook import NotebookStore,FIELDS,STATE_LABELS,report_html
from .lab_sheets import sheet

def export_pdf(parent,store,row,protected=()):
    target,_=QtWidgets.QFileDialog.getSaveFileName(parent,"Compte rendu",f"carnet_{row['id']}.pdf","PDF (*.pdf)")
    if not target:return False
    path=Path(target)
    databases=(store.register.path,*protected)
    forbidden={Path(str(p)+suffix).resolve() for p in databases for suffix in ("","-wal","-shm","-journal")}
    if path.resolve() in forbidden:raise ValueError("Ne pas écraser une base de données")
    # The printer writes to a fresh file; replace the destination only after success.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        output=Path(tmp)/"report.pdf"
        doc=QtGui.QTextDocument();doc.setHtml(report_html(row))
        printer=QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QtPrintSupport.QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(output));printer.setPageSize(QtGui.QPageSize(QtGui.QPageSize.PageSizeId.A4))
        doc.print_(printer)
        if not output.exists() or output.stat().st_size<5:raise OSError("PDF non créé")
        with output.open("rb") as f:
            if f.read(5)!=b"%PDF-":raise OSError("PDF invalide")
        output.replace(path)
    return True

def choose_notebook(parent,store):
    d=QtWidgets.QDialog(parent);d.setWindowTitle("Choisir un carnet");d.setMinimumWidth(450)
    layout=QtWidgets.QVBoxLayout(d);form=QtWidgets.QFormLayout();layout.addLayout(form)
    students=QtWidgets.QComboBox();sessions=QtWidgets.QComboBox()
    active={s["id"]:s for s in store.register.students() if s["active"]}
    for s in active.values():students.addItem(f"{s['code']} · {s['name']} ({s['group_name']})",s["id"])
    form.addRow("Étudiant",students);form.addRow("Session",sessions)
    note=QtWidgets.QLabel("Sélection locale déclarative, sans authentification.");note.setWordWrap(True);layout.addWidget(note)
    buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Open|QtWidgets.QDialogButtonBox.StandardButton.Cancel)
    ok=buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Open);ok.setText("Ouvrir / créer")
    buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Cancel).setText("Annuler");layout.addWidget(buttons)
    def refresh(*_):
        sessions.clear();student=active.get(students.currentData())
        if student:
            for r in store.register.sessions():
                if r["group_name"]==student["group_name"]:sessions.addItem(f"{r['profile']} · {r['label']}",r["id"])
        ok.setEnabled(sessions.count()>0)
        note.setText("Sélection locale déclarative, sans authentification." if sessions.count() else "Créer d'abord un étudiant actif et une session de son groupe dans Évaluations.")
    students.currentIndexChanged.connect(refresh);refresh()
    result=[None]
    def open_():
        try:result[0]=store.open(students.currentData(),sessions.currentData())
        except (ValueError,sqlite3.Error,OSError) as exc:note.setText(str(exc));return
        d.accept()
    buttons.accepted.connect(open_);buttons.rejected.connect(d.reject)
    d.exec()
    return result[0]

class NotebookDialog(QtWidgets.QDialog):
    def __init__(self,store,row,parent=None,allow_instruments=False,protected=()):
        super().__init__(parent);self.store=store;self.row=row;self.protected=protected
        self.instrument_profile=None;self.allow_instruments=allow_instruments
        self.setWindowTitle("Carnet de TP local");self.resize(930,690)
        outer=QtWidgets.QVBoxLayout(self)
        p=sheet(row["profile"])
        title=QtWidgets.QLabel(p["title"]);title.setStyleSheet("font-size:22px;font-weight:bold");outer.addWidget(title)
        self.status=QtWidgets.QLabel();self.status.setTextFormat(QtCore.Qt.TextFormat.PlainText);outer.addWidget(self.status)
        self.progress=QtWidgets.QProgressBar();self.progress.setRange(0,len(FIELDS));outer.addWidget(self.progress)
        note=QtWidgets.QLabel("Simulation du DUT de référence · saisie déclarative · aucun verdict HIL ni note automatique.");note.setWordWrap(True);outer.addWidget(note)
        self.steps=QtWidgets.QTabWidget();outer.addWidget(self.steps,1)
        self.editors={}
        tasks=(p["prep"],p["experiment"],p["analysis"],p["deliverable"])
        for i,((key,label),task) in enumerate(zip(FIELDS,tasks),1):
            page=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(page)
            guide=QtWidgets.QLabel(task);guide.setWordWrap(True);layout.addWidget(guide)
            if key=="measurements":
                criteria=QtWidgets.QLabel("Critères du modèle : "+p["expected"]);criteria.setWordWrap(True);layout.addWidget(criteria)
            editor=QtWidgets.QPlainTextEdit();editor.setPlaceholderText("Rédiger ici…");layout.addWidget(editor,1)
            self.editors[key]=editor;self.steps.addTab(page,f"{i}. {label}")
        self.return_view=QtWidgets.QPlainTextEdit();self.return_view.setReadOnly(True)
        self.steps.addTab(self.return_view,"Retour enseignant")
        buttons=QtWidgets.QHBoxLayout();outer.addLayout(buttons)
        self.save_button=QtWidgets.QPushButton("Enregistrer le brouillon");buttons.addWidget(self.save_button);self.save_button.clicked.connect(self.save_draft)
        self.instrument_button=QtWidgets.QPushButton("Ouvrir les instruments");buttons.addWidget(self.instrument_button);self.instrument_button.clicked.connect(self.instruments)
        self.submit_button=QtWidgets.QPushButton("Remettre");buttons.addWidget(self.submit_button);self.submit_button.clicked.connect(self.submit)
        self.pdf_button=QtWidgets.QPushButton("Compte rendu PDF");buttons.addWidget(self.pdf_button);self.pdf_button.clicked.connect(self.pdf)
        self.feedback=QtWidgets.QLabel();self.feedback.setWordWrap(True);outer.addWidget(self.feedback)
        for editor in self.editors.values():editor.textChanged.connect(self.update_progress)
        self.render()

    def update_progress(self):
        complete=sum(bool(e.toPlainText().strip()) for e in self.editors.values())
        self.progress.setValue(complete);self.progress.setFormat(f"{complete}/{len(FIELDS)} rubriques renseignées")
    
    def render(self):
        r=self.row;draft=r["state"]=="DRAFT"
        self.status.setText(f"{r['code']} · {r['name']} · {r['label']} · {STATE_LABELS[r['state']]}")
        for k,e in self.editors.items():e.setPlainText(r["content"][k]);e.setReadOnly(not draft)
        self.save_button.setEnabled(draft);self.submit_button.setEnabled(draft)
        self.instrument_button.setEnabled(draft and self.allow_instruments)
        self.update_progress()
        self.return_view.setPlainText(f"{r['reviewer']} · {r['reviewed_utc']}\n\n{r['feedback']}" if r["state"]=="REVIEWED" else "Aucun retour pédagogique enregistré.")

    def content(self):return {k:e.toPlainText() for k,e in self.editors.items()}
    def dirty(self):return self.row["state"]=="DRAFT" and self.content()!=self.row["content"]

    def commit(self,submit=False):
        try:
            self.row=self.store.save(self.row["id"],self.row["revision"],self.content(),submit)
            self.render();self.feedback.setText("Carnet remis et verrouillé." if submit else "Brouillon enregistré.")
            return True
        except (ValueError,sqlite3.Error,OSError) as exc:self.feedback.setText(str(exc));return False

    def save_draft(self):self.commit()
    def submit(self):
        if QtWidgets.QMessageBox.question(self,"Remettre","Remettre définitivement le carnet ? Il ne sera plus modifiable.",
                QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,QtWidgets.QMessageBox.StandardButton.No)==QtWidgets.QMessageBox.StandardButton.Yes:
            self.commit(True)
    def instruments(self):
        if self.commit():
            self.instrument_profile=self.row["profile"];self.accept()
    def pdf(self):
        if self.dirty() and not self.commit():return
        try:
            if export_pdf(self,self.store,self.row,self.protected):self.feedback.setText("Compte rendu PDF exporté.")
        except (OSError,ValueError) as exc:self.feedback.setText(str(exc))
    def can_close(self):
        if not self.dirty():return True
        choice=QtWidgets.QMessageBox.question(self,"Brouillon modifié","Enregistrer les modifications avant de fermer ?",
            QtWidgets.QMessageBox.StandardButton.Save|QtWidgets.QMessageBox.StandardButton.Discard|QtWidgets.QMessageBox.StandardButton.Cancel,QtWidgets.QMessageBox.StandardButton.Save)
        return choice==QtWidgets.QMessageBox.StandardButton.Discard or (choice==QtWidgets.QMessageBox.StandardButton.Save and self.commit())
    def reject(self):
        if self.can_close():super().reject()

class InboxDialog(QtWidgets.QDialog):
    def __init__(self,store,parent=None,protected=()):
        super().__init__(parent);self.store=store;self.protected=protected
        self.setWindowTitle("Suivi des carnets — registre local");self.resize(950,650)
        layout=QtWidgets.QVBoxLayout(self)
        self.table=QtWidgets.QTableWidget(0,7);self.table.setHorizontalHeaderLabels(["ID","Code","Nom","TP","Session","État","Remis UTC"])
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table,1)
        line=QtWidgets.QHBoxLayout();layout.addLayout(line)
        for label,callback in (("Consulter",self.view),("Retour pédagogique",self.review),("Exporter PDF",self.pdf),("Actualiser",self.refresh)):
            b=QtWidgets.QPushButton(label);line.addWidget(b);b.clicked.connect(callback)
        self.feedback=QtWidgets.QLabel("Remises locales déclaratives ; aucune note attribuée ici.");self.feedback.setWordWrap(True);layout.addWidget(self.feedback)
        self.refresh()

    def refresh(self):
        self.rows=self.store.list();self.table.setRowCount(len(self.rows))
        counts={k:sum(r["state"]==k for r in self.rows) for k in STATE_LABELS}
        self.feedback.setText(f"{counts['DRAFT']} brouillon(s) · {counts['SUBMITTED']} remis · {counts['REVIEWED']} avec retour. Aucune note attribuée ici.")
        for i,r in enumerate(self.rows):
            for j,value in enumerate((r["id"],r["code"],r["name"],r["profile"],r["label"],STATE_LABELS[r["state"]],r["submitted_utc"])):
                self.table.setItem(i,j,QtWidgets.QTableWidgetItem(str(value or "—")))
    def selected(self):
        i=self.table.currentRow()
        if i<0 or i>=len(self.rows):raise ValueError("Sélectionner un travail remis")
        row=self.store.get(self.rows[i]["id"])
        if row["state"]=="DRAFT":raise ValueError("Carnet non remis : seul son état est affiché")
        return row
    def view(self):
        try:
            row=self.selected();d=QtWidgets.QDialog(self);d.setWindowTitle("Compte rendu remis");d.resize(850,650)
            l=QtWidgets.QVBoxLayout(d);view=QtWidgets.QTextBrowser();view.setHtml(report_html(row));l.addWidget(view);d.exec()
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
    def review(self):
        from .pedagogy_ui import form_dialog
        try:
            row=self.selected()
            if row["state"]!="SUBMITTED":raise ValueError("Retour déjà enregistré")
            teacher=QtWidgets.QLineEdit();feedback=QtWidgets.QPlainTextEdit()
            saved,_=form_dialog(self,"Retour pédagogique",[("Enseignant",teacher),("Observations",feedback)],
                lambda:self.store.review(row["id"],teacher.text(),feedback.toPlainText()))
            if saved:self.refresh();self.feedback.setText("Retour pédagogique enregistré.")
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
    def pdf(self):
        try:
            if export_pdf(self,self.store,self.selected(),self.protected):self.feedback.setText("Compte rendu PDF exporté.")
        except (ValueError,OSError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
