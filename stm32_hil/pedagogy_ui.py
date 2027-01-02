"""Local educational register dialog. Explicit teacher review, never authenticated grades."""
import html
import json
import sqlite3
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets,QtPrintSupport
from .pedagogy import Register,PROFILES,export_csv

def grid(headers):
    w=QtWidgets.QTableWidget(0,len(headers))
    w.setHorizontalHeaderLabels(headers)
    w.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
    w.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
    w.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
    w.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
    w.horizontalHeader().setStretchLastSection(True)
    w.verticalHeader().hide()
    return w

def fill(w,rows):
    w.setRowCount(len(rows))
    for i,row in enumerate(rows):
        for j,value in enumerate(row):
            item=QtWidgets.QTableWidgetItem("—" if value is None else str(value))
            w.setItem(i,j,item)

def button(layout,label,callback):
    b=QtWidgets.QPushButton(label);b.clicked.connect(callback);layout.addWidget(b);return b

def form_dialog(parent,title,fields,save):
    """Commit while the input widgets are still owned by a live dialog."""
    d=QtWidgets.QDialog(parent);d.setWindowTitle(title);d.setMinimumWidth(440)
    layout=QtWidgets.QVBoxLayout(d);form=QtWidgets.QFormLayout();layout.addLayout(form)
    for label,w in fields:form.addRow(label,w)
    feedback=QtWidgets.QLabel("");feedback.setWordWrap(True)
    feedback.setStyleSheet("color:#ff8585");layout.addWidget(feedback)
    buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Save|QtWidgets.QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Save).setText("Enregistrer")
    buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
    layout.addWidget(buttons)
    result=[None]
    def submit():
        try:
            result[0]=save()
        except (ValueError,sqlite3.Error,OSError) as exc:
            # Retain the typed values on validation or database errors.
            feedback.setText(str(exc))
            return
        d.accept()
    buttons.accepted.connect(submit);buttons.rejected.connect(d.reject)
    accepted=d.exec()==QtWidgets.QDialog.DialogCode.Accepted
    # Only Python values leave the dialog, never child-widget access.
    return accepted,result[0]

def combo(items):
    c=QtWidgets.QComboBox();c.addItems(items);return c

def points(value):
    w=QtWidgets.QDoubleSpinBox();w.setRange(0,20);w.setDecimals(2);w.setValue(value);return w

class PedagogyDialog(QtWidgets.QDialog):
    def __init__(self,path,parent=None):
        super().__init__(parent);self.register=Register(path)
        self.setWindowTitle("STM32 Virtual Lab HIL — Gestion pédagogique locale")
        self.resize(1100,720)
        outer=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel("Gestion pédagogique");title.setStyleSheet("font-size:22px;font-weight:bold");outer.addWidget(title)
        note=QtWidgets.QLabel("Registre local · Les démonstrations ne sont jamais notées. Toute note externe exige une revue explicite.")
        note.setWordWrap(True);outer.addWidget(note)
        tabs=QtWidgets.QTabWidget();outer.addWidget(tabs,1)
        dashboard=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(dashboard)
        line=QtWidgets.QHBoxLayout()
        self.student_filter=QtWidgets.QComboBox();self.session_filter=QtWidgets.QComboBox()
        line.addWidget(QtWidgets.QLabel("Étudiant"));line.addWidget(self.student_filter,1)
        line.addWidget(QtWidgets.QLabel("Session"));line.addWidget(self.session_filter,1)
        layout.addLayout(line)
        self.stats=QtWidgets.QLabel();self.stats.setWordWrap(True);self.stats.setStyleSheet("font-size:15px;color:#55dbbd")
        layout.addWidget(self.stats)
        self.results=grid(["ID","Étudiant","Session","TP","Source déclarée","Traitement","Verdict","Note /20","Date UTC"])
        layout.addWidget(self.results,1)
        actions=QtWidgets.QHBoxLayout()
        button(actions,"Importer JSON",self.import_json)
        button(actions,"Consulter",self.view_result)
        button(actions,"Revoir / noter",self.review)
        button(actions,"Exporter original",self.original)
        layout.addLayout(actions)
        actions=QtWidgets.QHBoxLayout()
        button(actions,"CSV des résultats",self.csv)
        button(actions,"PDF individuel",self.pdf)
        layout.addLayout(actions)
        tabs.addTab(dashboard,"Tableau de bord")
        roster=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(roster)
        self.roster=grid(["ID","Code","Nom","Groupe","Promotion"]);l.addWidget(self.roster,1)
        line=QtWidgets.QHBoxLayout();button(line,"Ajouter étudiant",self.add_student);button(line,"Modifier étudiant",self.edit_student);l.addLayout(line)
        tabs.addTab(roster,"Étudiants")
        sessions=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(sessions)
        self.sessions=grid(["ID","Intitulé","TP","Groupe","PASS /20","FAIL /20","Création UTC"]);l.addWidget(self.sessions,1)
        line=QtWidgets.QHBoxLayout();button(line,"Créer session",self.add_session);l.addLayout(line)
        tabs.addTab(sessions,"Sessions")
        self.feedback=QtWidgets.QLabel();self.feedback.setWordWrap(True);outer.addWidget(self.feedback)
        self.student_filter.currentIndexChanged.connect(self.refresh_results)
        self.session_filter.currentIndexChanged.connect(self.refresh_results)
        self.refresh()

    def error(self,exc):
        self.feedback.setText(str(exc))
        QtWidgets.QMessageBox.warning(self,"Opération non effectuée",str(exc))

    def refresh(self):
        students=self.register.students();sessions=self.register.sessions()
        fill(self.roster,[[r[k] for k in ("id","code","name","group_name","promotion")] for r in students])
        fill(self.sessions,[[r[k] for k in ("id","label","profile","group_name","pass_points","fail_points","created_utc")] for r in sessions])
        for c,rows,text in ((self.student_filter,students,lambda r:f"{r['code']} · {r['name']} ({r['group_name']})"),
                            (self.session_filter,sessions,lambda r:f"{r['profile']} · {r['label']} ({r['group_name']})")):
            old=c.currentData();c.blockSignals(True);c.clear();c.addItem("Tous",None)
            for r in rows:c.addItem(text(r),r["id"])
            c.setCurrentIndex(max(0,c.findData(old)));c.blockSignals(False)
        self.refresh_results()

    def refresh_results(self,*_):
        sid=self.student_filter.currentData();tid=self.session_filter.currentData()
        self.rows=self.register.attempts(sid,tid)
        fill(self.results,[[r["id"],r["name"],r["label"],r["profile"],
            "Démonstration" if r["source"]=="SYNTHETIC" else "Externe non authentifiée",
            "Recalculé" if r["origin"]=="RECALCULATED" else "Rapport déclaré",
            r["status"],r["grade"],r["imported_utc"]] for r in self.rows])
        for i,r in enumerate(self.rows):
            color={"PASS":"#5ee6af","FAIL":"#ff8585","INCONCLUSIF":"#f9ca74"}[r["status"]]
            self.results.item(i,6).setForeground(QtGui.QBrush(QtGui.QColor(color)))
        d=self.register.dashboard(sid,tid);avg="—" if d["average"] is None else f"{d['average']:.2f}/20"
        self.stats.setText(f"{d['attempts']} tentative(s) · {d['synthetic']} démo(s) · {d['external']} externe(s) · "
            f"PASS {d['counts']['PASS']} / FAIL {d['counts']['FAIL']} / INCONCLUSIF {d['counts']['INCONCLUSIF']}\n"
            f"Dernières tentatives notées : {d['graded_latest']} · moyenne {avg}")

    def selected(self):
        i=self.results.currentRow()
        if i<0 or i>=len(self.rows):raise ValueError("Sélectionner une tentative")
        return self.rows[i]

    def select_id(self,table,value):
        for i in range(table.rowCount()):
            if table.item(i,0).text()==str(value):
                table.selectRow(i);table.scrollToItem(table.item(i,0));break

    def add_student(self):
        code,name,group,promotion=[QtWidgets.QLineEdit() for _ in range(4)]
        code.setPlaceholderText("E001");name.setPlaceholderText("Nom et prénom")
        group.setPlaceholderText("G1");promotion.setPlaceholderText("2026-2027")
        saved,sid=form_dialog(self,"Nouvel étudiant",list(zip(("Identifiant","Nom complet","Groupe","Promotion"),(code,name,group,promotion))),
            lambda:self.register.add_student(code.text(),name.text(),group.text(),promotion.text()))
        if saved:
            self.refresh();self.select_id(self.roster,sid)
            self.feedback.setText("Étudiant ajouté avec succès.")

    def edit_student(self):
        i=self.roster.currentRow()
        if i<0:return self.error(ValueError("Sélectionner un étudiant"))
        sid=int(self.roster.item(i,0).text())
        name,group,promotion=[QtWidgets.QLineEdit(self.roster.item(i,j).text()) for j in (2,3,4)]
        saved,_=form_dialog(self,"Modifier étudiant",[("Nom",name),("Groupe",group),("Promotion",promotion)],
            lambda:self.register.edit_student(sid,name.text(),group.text(),promotion.text()))
        if saved:
            self.refresh();self.select_id(self.roster,sid)
            self.feedback.setText("Étudiant modifié avec succès.")

    def add_session(self):
        label=QtWidgets.QLineEdit();profile=combo(PROFILES);group=combo(sorted({s["group_name"] for s in self.register.students()}));group.setEditable(True)
        pass_grade=points(20);fail_grade=points(0)
        saved,tid=form_dialog(self,"Nouvelle session",[("Intitulé",label),("TP",profile),("Groupe",group),("PASS /20",pass_grade),("FAIL /20",fail_grade)],
            lambda:self.register.add_session(label.text(),profile.currentText(),group.currentText(),pass_grade.value(),fail_grade.value()))
        if saved:
            self.refresh();self.select_id(self.sessions,tid)
            self.feedback.setText("Session créée avec succès.")

    def import_json(self):
        s=self.student_filter.currentData();t=self.session_filter.currentData()
        if s is None or t is None:return self.error(ValueError("Choisir un étudiant et une session dans les filtres"))
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Archiver une capture ou un résultat","","JSON (*.json)")
        if path:
            try:self.register.archive(s,t,path);self.refresh_results();self.feedback.setText("Fichier archivé.")
            except (ValueError,OSError,sqlite3.Error,TypeError,RecursionError) as exc:self.error(exc)

    def view_result(self):
        try:
            r=self.selected();data=self.register.get_attempt(r["id"])["result"]
            d=QtWidgets.QDialog(self);d.setWindowTitle(f"Tentative {r['id']} — {r['profile']}");d.resize(900,650)
            l=QtWidgets.QVBoxLayout(d)
            note=QtWidgets.QLabel(f"{r['source']} / {r['origin']} · {r['status']}\nSHA-256 : {r['sha256']}")
            note.setWordWrap(True);l.addWidget(note)
            view=QtWidgets.QPlainTextEdit();view.setReadOnly(True)
            text="Historique des revues :\n"+json.dumps(self.register.review_history(r["id"]),ensure_ascii=False,indent=2)+"\n\nRapport :\n"+json.dumps(data,ensure_ascii=False,indent=2)
            view.setPlainText(text[:1000000]+("\n… Affichage limité ; fichier intégral archivé." if len(text)>1000000 else ""))
            l.addWidget(view,1);d.exec()
        except (ValueError,sqlite3.Error) as exc:self.error(exc)

    def review(self):
        try:
            r=self.selected();suggested=self.register.suggested(r)
            if suggested is None:raise ValueError("Aucune note pour une démonstration ou un résultat inconclusif")
            reviewer=QtWidgets.QLineEdit(r["reviewer"] or "")
            note=QtWidgets.QLineEdit();grade=points(r["grade"] if r["grade"] is not None else suggested)
            action=combo(["Valider la note","Retirer la note"])
            warning=QtWidgets.QLabel("Je confirme avoir vérifié l'identité, la provenance et le travail. Cette revue est locale et déclarative.")
            warning.setWordWrap(True)
            confirmed=QtWidgets.QCheckBox("Revue effectuée")
            def save():
                if not confirmed.isChecked():raise ValueError("Confirmation de la revue requise")
                self.register.review(r["id"],reviewer.text(),note.text(),grade.value() if action.currentIndex()==0 else None)
            saved,_=form_dialog(self,"Revue pédagogique",[(f"Proposition : {suggested:g}/20",warning),("Enseignant",reviewer),
                   ("Justification",note),("Décision",action),("Note /20",grade),("",confirmed)],save)
            if saved:
                self.refresh_results();self.select_id(self.results,r["id"]);self.feedback.setText("Revue enregistrée.")
        except (ValueError,sqlite3.Error) as exc:self.error(exc)

    def original(self):
        try:
            r=self.selected();raw=self.register.get_attempt(r["id"])["raw"]
            path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter le JSON original",f"archive_{r['id']}.json","JSON (*.json)")
            if path:
                self.protect_db(path);Path(path).write_bytes(raw);self.feedback.setText("Original exporté.")
        except (ValueError,OSError,sqlite3.Error) as exc:self.error(exc)

    def protect_db(self,path):
        parent_db=getattr(self.parent(),"db_path",None)
        if Path(path).resolve()==self.register.path.resolve() or (parent_db is not None and Path(path).resolve()==parent_db.resolve()) or Path(path).resolve() in (
            Path(str(self.register.path)+"-wal").resolve(),Path(str(self.register.path)+"-shm").resolve()):
            raise ValueError("Ne pas écraser le registre")

    def csv(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter les résultats","evaluations.csv","CSV (*.csv)")
        if path:
            try:self.protect_db(path);export_csv(path,self.rows);self.feedback.setText("CSV exporté.")
            except (ValueError,OSError) as exc:self.error(exc)

    def pdf(self):
        sid=self.student_filter.currentData()
        if sid is None:return self.error(ValueError("Sélectionner un étudiant"))
        rows=self.rows
        student=next((s for s in self.register.students() if s["id"]==sid),None)
        if student is None:return self.error(ValueError("Étudiant inconnu"))
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Rapport individuel","rapport_individuel.pdf","PDF (*.pdf)")
        if not path:return
        try:
            self.protect_db(path)
            esc=lambda s:html.escape(str(s if s is not None else "—"))
            body="<h1>STM32 Virtual Lab HIL</h1><h2>Rapport individuel de travaux pratiques</h2>"
            body+=f"<p>{esc(student['name'])} · {esc(student['code'])}<br>Groupe actuel : {esc(student['group_name'])} · Promotion : {esc(student['promotion'])}</p>"
            body+="<p>Registre déclaratif local. Aucun verdict ne qualifie le matériel. Les rapports externes ne sont pas authentifiés. Les démonstrations ne sont pas notées.</p>"
            body+="<table border='1' cellspacing='0' cellpadding='4' width='100%'><tr><th>TP / Session</th><th>Source</th><th>Verdict</th><th>Note /20</th><th>Revue</th></tr>"
            for r in rows:
                body+="<tr>"+"".join(f"<td>{esc(v)}</td>" for v in (r["profile"]+" / "+r["label"],r["source"],r["status"],r["grade"],(r["reviewer"] or "—")+" · "+(r["note"] or "—")))+"</tr>"
            body+="</table><p>Historique des tentatives correspondant aux filtres ; aucune note n'est calculée sur les démonstrations.</p>"
            doc=QtGui.QTextDocument();doc.setHtml(body)
            printer=QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QtPrintSupport.QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(path);printer.setPageSize(QtGui.QPageSize(QtGui.QPageSize.PageSizeId.A4))
            doc.print_(printer)
            if not Path(path).exists() or Path(path).stat().st_size==0:raise OSError("PDF non créé")
            self.feedback.setText("PDF exporté.")
        except (ValueError,OSError) as exc:self.error(exc)
