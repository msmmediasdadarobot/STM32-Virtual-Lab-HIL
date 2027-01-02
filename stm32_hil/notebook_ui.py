"""Qt carnet étudiant et correction manuelle distincte du HIL."""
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
        grade=f"Note manuelle du compte rendu : {r['grade']:g}/20\n\n" if r["grade"] is not None else "Compte rendu non noté.\n\n"
        self.return_view.setPlainText(grade+f"{r['reviewer']} · {r['reviewed_utc']}\n\n{r['feedback']}" if r["state"]=="REVIEWED" else "Aucun retour pédagogique enregistré.")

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

class InboxPanel(QtWidgets.QWidget):
    def __init__(self,store,parent=None,protected=(),on_change=None):
        super().__init__(parent);self.store=store;self.protected=protected
        self.on_change=on_change
        layout=QtWidgets.QVBoxLayout(self)
        filters=QtWidgets.QHBoxLayout();layout.addLayout(filters)
        self.student_filter=QtWidgets.QComboBox();self.session_filter=QtWidgets.QComboBox();self.state_filter=QtWidgets.QComboBox()
        for title,widget in (("Étudiant",self.student_filter),("Session",self.session_filter),("État",self.state_filter)):
            filters.addWidget(QtWidgets.QLabel(title));filters.addWidget(widget,1)
        for label,key in (("En attente de note","PENDING"),("Tous","ALL"),("Notés","GRADED"),("Brouillons","DRAFT")):self.state_filter.addItem(label,key)
        self.state_filter.setCurrentIndex(1)
        self.table=QtWidgets.QTableWidget(0,8);self.table.setHorizontalHeaderLabels(["ID","Code","Nom","TP","Session","État","Remis UTC","Note rapport /20"])
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table,1)
        line=QtWidgets.QHBoxLayout();layout.addLayout(line)
        for label,callback in (("Consulter",self.view),("Corriger / noter",self.review),("Historique",self.history),("Exporter PDF",self.pdf),("Actualiser",self.refresh)):
            b=QtWidgets.QPushButton(label);line.addWidget(b);b.clicked.connect(callback)
        self.feedback=QtWidgets.QLabel();self.feedback.setWordWrap(True);self.feedback.setTextFormat(QtCore.Qt.TextFormat.PlainText);layout.addWidget(self.feedback)
        for c in (self.student_filter,self.session_filter,self.state_filter):c.currentIndexChanged.connect(self.refresh_rows)
        self.refresh()

    def refresh(self):
        for c,rows,label in ((self.student_filter,self.store.register.students(),lambda r:f"{r['code']} · {r['name']}"),
                             (self.session_filter,self.store.register.sessions(),lambda r:f"{r['profile']} · {r['label']}")):
            previous=c.currentData();c.blockSignals(True);c.clear();c.addItem("Tous",None)
            for r in rows:c.addItem(label(r),r["id"])
            c.setCurrentIndex(max(0,c.findData(previous)));c.blockSignals(False)
        self.refresh_rows()
    def refresh_rows(self,*_):
        sid=self.student_filter.currentData();tid=self.session_filter.currentData()
        all_rows=self.store.list(student_id=sid,session_id=tid)
        state=self.state_filter.currentData()
        self.rows=[r for r in all_rows if state=="ALL" or (state=="PENDING" and r["state"]!="DRAFT" and r["grade"] is None)
                   or (state=="GRADED" and r["grade"] is not None) or (state=="DRAFT" and r["state"]=="DRAFT")]
        self.table.setRowCount(len(self.rows))
        d=self.store.summary(sid,tid)
        self.feedback.setText(f"{d['drafts']} brouillon(s) · {d['submitted']} remis · {d['pending']} en attente de note · {d['graded']} noté(s). Notes de rapport distinctes du HIL.")
        for i,r in enumerate(self.rows):
            label="Noté" if r["grade"] is not None else STATE_LABELS[r["state"]]
            for j,value in enumerate((r["id"],r["code"],r["name"],r["profile"],r["label"],label,r["submitted_utc"],r["grade"])):
                self.table.setItem(i,j,QtWidgets.QTableWidgetItem("—" if value is None else str(value)))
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
        from .pedagogy_ui import form_dialog,points
        try:
            row=self.selected()
            teacher=QtWidgets.QLineEdit(row["reviewer"] or "")
            feedback=QtWidgets.QPlainTextEdit(row["feedback"] or "")
            grade=points(0);grade.setMinimum(-1);grade.setSpecialValueText("Choisir une note")
            grade.setValue(row["grade"] if row["grade"] is not None else -1)
            confirmed=QtWidgets.QCheckBox("Je confirme la note manuelle saisie")
            def save():
                if not confirmed.isChecked():raise ValueError("Confirmer la note manuelle")
                return self.store.correct(row["id"],row["revision"],teacher.text(),feedback.toPlainText(),grade.value())
            saved,_=form_dialog(self,"Correction manuelle du compte rendu",[("Enseignant",teacher),("Justification",feedback),
                ("Note rapport /20",grade),("",confirmed)],save)
            if saved:
                self.refresh();self.feedback.setText("Correction enregistrée. Historique conservé.")
                if self.on_change:self.on_change()
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
    def history(self):
        try:
            row=self.selected();d=QtWidgets.QDialog(self);d.setWindowTitle("Historique des corrections");d.resize(650,450)
            layout=QtWidgets.QVBoxLayout(d);view=QtWidgets.QPlainTextEdit();view.setReadOnly(True)
            entries=self.store.history(row["id"])
            view.setPlainText("\n\n".join(f"{r['reviewed_utc']} · {r['reviewer']} · "+(f"{r['grade']:g}/20" if r["grade"] is not None else "Sans note")+"\n"+r["feedback"] for r in entries) or "Aucune correction")
            layout.addWidget(view);d.exec()
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
    def pdf(self):
        try:
            if export_pdf(self,self.store,self.selected(),self.protected):self.feedback.setText("Compte rendu PDF exporté.")
        except (ValueError,OSError,sqlite3.Error) as exc:self.feedback.setText(str(exc))


class InboxDialog(QtWidgets.QDialog):
    """Compatibility wrapper; the main register embeds InboxPanel directly."""
    def __init__(self,store,parent=None,protected=()):
        super().__init__(parent);self.resize(950,650);self.setWindowTitle("Rapports remis")
        layout=QtWidgets.QVBoxLayout(self);self.panel=InboxPanel(store,self,protected);layout.addWidget(self.panel)
        self.table=self.panel.table
