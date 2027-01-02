"""Local educational register dialog. Explicit teacher review, never authenticated grades."""
import html
import json
import sqlite3
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets,QtPrintSupport
from .pedagogy import Register,PROFILES,export_csv
from .roster import read_roster,write_template,filtered_students,export_progress
from .lab_sheets import sheet
from .notebook import NotebookStore,export_notebook_progress
from .notebook_ui import InboxPanel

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
    def __init__(self,path,parent=None,auth=None,token=None):
        super().__init__(parent);self.auth=auth;self.token=token
        if auth is not None:
            from .access import RegisterAccess,NotebookAccess
            auth.teacher(token);self.register=RegisterAccess(path,auth,token)
            self.notebook_store=NotebookAccess(path,auth,token)
        else:
            self.register=Register(path);self.notebook_store=NotebookStore(path)
        self.setWindowTitle("STM32 Virtual Lab HIL — Gestion pédagogique locale")
        self.resize(1100,720)
        outer=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel("Gestion pédagogique");title.setStyleSheet("font-size:22px;font-weight:bold");outer.addWidget(title)
        note=QtWidgets.QLabel("Registre local · Démonstrations HIL non notables · Comptes rendus notés manuellement, séparément du HIL.")
        note.setWordWrap(True);outer.addWidget(note)
        tabs=QtWidgets.QTabWidget();self.tabs=tabs;outer.addWidget(tabs,1)
        overview=QtWidgets.QWidget();overview_layout=QtWidgets.QVBoxLayout(overview)
        self.overview_stats=QtWidgets.QLabel();self.overview_stats.setWordWrap(True);self.overview_stats.setStyleSheet("font-size:17px;color:#55dbbd")
        overview_layout.addWidget(self.overview_stats)
        self.pending_button=button(overview_layout,"Ouvrir les rapports remis",self.open_inbox)
        button(overview_layout,"Ouvrir les évaluations HIL",lambda:tabs.setCurrentWidget(self.hil_page))
        if auth is not None:
            button(overview_layout,"Gérer les comptes étudiants",self.accounts)
        overview_layout.addStretch(1);tabs.addTab(overview,"Tableau de bord")
        dashboard=QtWidgets.QWidget();self.hil_page=dashboard;layout=QtWidgets.QVBoxLayout(dashboard)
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
        roster=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(roster)
        filters=QtWidgets.QHBoxLayout()
        self.roster_search=QtWidgets.QLineEdit();self.roster_search.setPlaceholderText("Rechercher code ou nom")
        self.roster_group=QtWidgets.QComboBox();self.roster_promotion=QtWidgets.QComboBox()
        self.roster_state=QtWidgets.QComboBox()
        for label,value in (("Actifs",True),("Archivés",False),("Tous",None)):self.roster_state.addItem(label,value)
        filters.addWidget(self.roster_search,2);filters.addWidget(QtWidgets.QLabel("Groupe"));filters.addWidget(self.roster_group,1)
        filters.addWidget(QtWidgets.QLabel("Promotion"));filters.addWidget(self.roster_promotion,1);filters.addWidget(self.roster_state)
        l.addLayout(filters)
        self.roster=grid(["ID","Code","Nom","Groupe","Promotion","État"]);l.addWidget(self.roster,1)
        line=QtWidgets.QHBoxLayout();button(line,"Ajouter étudiant",self.add_student);button(line,"Modifier étudiant",self.edit_student);l.addLayout(line)
        line=QtWidgets.QHBoxLayout()
        button(line,"Importer CSV / Excel",self.import_roster);button(line,"Modèle CSV",self.roster_template)
        button(line,"Archiver / réactiver",self.toggle_student);button(line,"Supprimer (sans historique)",self.delete_student)
        l.addLayout(line)
        self.roster_count=QtWidgets.QLabel();l.addWidget(self.roster_count)
        tabs.addTab(roster,"Étudiants")
        sessions=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(sessions)
        self.sessions=grid(["ID","Intitulé","TP","Groupe","PASS /20","FAIL /20","Création UTC"]);l.addWidget(self.sessions,1)
        line=QtWidgets.QHBoxLayout();button(line,"Créer session",self.add_session);l.addLayout(line)
        tabs.addTab(sessions,"Sessions")
        parent_db=getattr(parent,"db_path",None)
        self.inbox=InboxPanel(self.notebook_store,self,protected=(parent_db,) if parent_db else (),on_change=self.refresh_overview_and_progress)
        tabs.addTab(self.inbox,"Rapports remis")
        tabs.addTab(dashboard,"Évaluations HIL")
        progress=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(progress)
        info=QtWidgets.QLabel("Dernière tentative externe par TP · filtres de l’onglet Étudiants · aucune démonstration comptée. Moyenne descriptive des notes validées, non officielle.")
        info.setWordWrap(True)
        self.progress_table=grid(["Code","Nom",*PROFILES,"TP observés /16","TP notés /16","Moy. /20"])
        progress_tabs=QtWidgets.QTabWidget();l.addWidget(progress_tabs,1)
        hil_progress=QtWidgets.QWidget();hl=QtWidgets.QVBoxLayout(hil_progress)
        hl.addWidget(info);hl.addWidget(self.progress_table,1);button(hl,"Exporter le relevé HIL CSV",self.progress_csv)
        progress_tabs.addTab(hil_progress,"Résultats HIL")
        report_progress=QtWidgets.QWidget();rl=QtWidgets.QVBoxLayout(report_progress)
        desc=QtWidgets.QLabel("Dernier rapport remis par TP · note manuelle distincte du HIL. Les brouillons ne sont pas comptés.")
        desc.setWordWrap(True);rl.addWidget(desc)
        self.report_progress_table=grid(["Code","Nom",*PROFILES,"Rapports remis","Rapports notés"])
        rl.addWidget(self.report_progress_table,1);button(rl,"Exporter les notes des rapports CSV",self.report_progress_csv)
        progress_tabs.addTab(report_progress,"Comptes rendus")
        tabs.addTab(progress,"Suivi des TP")
        sheets=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(sheets)
        self.sheet_select=combo(PROFILES);l.addWidget(self.sheet_select)
        self.sheet_view=QtWidgets.QTextBrowser();l.addWidget(self.sheet_view,1)
        self.sheet_select.currentIndexChanged.connect(self.show_sheet);self.show_sheet()
        tabs.addTab(sheets,"Fiches TP")
        self.feedback=QtWidgets.QLabel();self.feedback.setWordWrap(True);outer.addWidget(self.feedback)
        self.student_filter.currentIndexChanged.connect(self.refresh_results)
        self.session_filter.currentIndexChanged.connect(self.refresh_results)
        self.roster_search.textChanged.connect(self.refresh_roster)
        for c in (self.roster_group,self.roster_promotion,self.roster_state):c.currentIndexChanged.connect(self.refresh_roster)
        self.refresh()

    def accounts(self):
        from .auth_ui import AccountsDialog
        try:
            d=AccountsDialog(self.auth,self.token,self);d.exec();d.deleteLater()
        except (ValueError,sqlite3.Error) as exc:self.error(exc)

    def open_inbox(self):
        self.inbox.refresh();self.tabs.setCurrentWidget(self.inbox)

    def refresh_overview_and_progress(self):
        self.refresh_overview()
        self.refresh_progress()

    def refresh_overview(self):
        reports=self.notebook_store.summary();hil=self.register.dashboard()
        self.overview_stats.setText(f"Étudiants actifs : {sum(bool(s['active']) for s in self.register.students())} · Sessions : {len(self.register.sessions())}\n\n"
            f"Comptes rendus : {reports['submitted']} remis · {reports['pending']} en attente de note · {reports['graded']} notés · {reports['drafts']} brouillons\n\n"
            f"Évaluations HIL : {hil['attempts']} tentatives · {hil['external']} externes · {hil['synthetic']} démonstrations")
        self.pending_button.setText(f"Rapports remis — {reports['pending']} en attente de note")

    def error(self,exc):
        self.feedback.setText(str(exc))
        QtWidgets.QMessageBox.warning(self,"Opération non effectuée",str(exc))

    def refresh(self):
        students=self.register.students();sessions=self.register.sessions()
        for c,key in ((self.roster_group,"group_name"),(self.roster_promotion,"promotion")):
            old=c.currentData();c.blockSignals(True);c.clear();c.addItem("Tous",None)
            for value in sorted({r[key] for r in students}):c.addItem(value,value)
            c.setCurrentIndex(max(0,c.findData(old)));c.blockSignals(False)
        self.refresh_roster()
        fill(self.sessions,[[r[k] for k in ("id","label","profile","group_name","pass_points","fail_points","created_utc")] for r in sessions])
        for c,rows,text in ((self.student_filter,students,lambda r:f"{r['code']} · {r['name']} ({r['group_name']})"+(" [archivé]" if not r["active"] else "")),
                            (self.session_filter,sessions,lambda r:f"{r['profile']} · {r['label']} ({r['group_name']})")):
            old=c.currentData();c.blockSignals(True);c.clear();c.addItem("Tous",None)
            for r in rows:c.addItem(text(r),r["id"])
            c.setCurrentIndex(max(0,c.findData(old)));c.blockSignals(False)
        self.refresh_results();self.inbox.refresh();self.refresh_overview()

    def filtered(self):
        return filtered_students(self.register.students(),self.roster_search.text(),self.roster_group.currentData(),
                                 self.roster_promotion.currentData(),self.roster_state.currentData())

    def refresh_roster(self,*_):
        students=self.filtered()
        fill(self.roster,[[r[k] for k in ("id","code","name","group_name","promotion")]+
                         ["Actif" if r["active"] else "Archivé"] for r in students])
        self.roster_count.setText(f"{len(students)} étudiant(s) affiché(s)")
        self.refresh_progress(students)

    def refresh_progress(self,students=None):
        students=self.filtered() if students is None else students
        self.progress_rows=self.register.progress(students)
        rows=[]
        for r in self.progress_rows:
            cells=[]
            for tp in PROFILES:
                c=r["cells"][tp]
                cells.append("—" if c is None else c["status"]+(" · "+f"{c['grade']:g}/20" if c["grade"] is not None else " · non noté"))
            rows.append([r["student"]["code"],r["student"]["name"],*cells,r["observed"],r["reviewed"],
                         f"{r['average']:.2f}" if r["average"] is not None else None])
        fill(self.progress_table,rows)
        for i,r in enumerate(self.progress_rows):
            for j,tp in enumerate(PROFILES,2):
                c=r["cells"][tp]
                if c:
                    item=self.progress_table.item(i,j)
                    item.setToolTip(f"Session : {c['session']} · tentative #{c['attempt_id']}")
                    item.setForeground(QtGui.QBrush(QtGui.QColor({"PASS":"#5ee6af","FAIL":"#ff8585","INCONCLUSIF":"#f9ca74"}[c["status"]])))

        self.report_progress_rows=self.notebook_store.progress(students)
        items=[]
        for r in self.report_progress_rows:
            cells=list(r["cells"].values())
            items.append([r["student"]["code"],r["student"]["name"],*
                ["—" if c is None else ("Remis" if c["grade"] is None else f"{c['grade']:g}/20") for c in cells],
                sum(c is not None for c in cells),sum(c is not None and c["grade"] is not None for c in cells)])
        fill(self.report_progress_table,items)

    def report_progress_csv(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Relevé des comptes rendus","releve_rapports.csv","CSV (*.csv)")
        if path:
            try:self.protect_db(path);export_notebook_progress(path,self.report_progress_rows);self.feedback.setText("Relevé des rapports exporté.")
            except (ValueError,OSError) as exc:self.error(exc)

    def show_sheet(self,*_):
        info=sheet(self.sheet_select.currentText())
        body=f"<h2>{html.escape(info['title'])}</h2>"
        for key,label in (("objective","Objectif"),("prep","Préparation"),("experiment","Manipulation en simulation"),
                          ("analysis","Analyse"),("expected","Critères de référence du modèle"),("channels","Voies du modèle"),
                          ("deliverable","Travail à rendre")):
            body+=f"<h3>{label}</h3><p>{html.escape(info[key])}</p>"
        body+="<p>Le DUT de référence est modélisé. Les critères de campagne importée sont évalués séparément ; aucune qualification physique ni note automatique.</p>"
        self.sheet_view.setHtml(body)

    def reset_roster_filters(self):
        self.roster_search.clear();self.roster_group.setCurrentIndex(0);self.roster_promotion.setCurrentIndex(0);self.roster_state.setCurrentIndex(0)

    def import_roster(self):
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Importer des étudiants","","Listes (*.csv *.xlsx)")
        if not path:return
        try:
            rows=read_roster(path)
            d=QtWidgets.QDialog(self);d.setWindowTitle("Confirmer l’import");d.resize(800,450)
            layout=QtWidgets.QVBoxLayout(d)
            layout.addWidget(QtWidgets.QLabel(f"{len(rows)} étudiant(s) à ajouter. Aucun code existant ne sera écrasé."))
            preview=grid(["Code","Nom","Groupe","Promotion"]);fill(preview,rows[:100])
            layout.addWidget(preview,1)
            if len(rows)>100:layout.addWidget(QtWidgets.QLabel("Aperçu des 100 premières lignes"))
            feedback=QtWidgets.QLabel();feedback.setWordWrap(True);layout.addWidget(feedback)
            buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Save|QtWidgets.QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Save).setText("Importer")
            buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
            layout.addWidget(buttons)
            def save():
                try:self.register.import_students(rows)
                except (ValueError,sqlite3.Error) as exc:feedback.setText(str(exc));return
                d.accept()
            buttons.accepted.connect(save);buttons.rejected.connect(d.reject)
            if d.exec()==QtWidgets.QDialog.DialogCode.Accepted:
                self.reset_roster_filters();self.refresh();self.feedback.setText(f"{len(rows)} étudiant(s) ajouté(s).")
        except (ValueError,OSError,sqlite3.Error) as exc:self.error(exc)

    def roster_template(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Modèle de liste","etudiants.csv","CSV (*.csv)")
        if path:
            try:self.protect_db(path);write_template(path);self.feedback.setText("Modèle CSV exporté.")
            except (ValueError,OSError) as exc:self.error(exc)

    def roster_selected(self):
        row=self.roster.currentRow()
        if row<0 or self.roster.item(row,0) is None:raise ValueError("Sélectionner un étudiant")
        sid=int(self.roster.item(row,0).text())
        return next(r for r in self.register.students() if r["id"]==sid)

    def toggle_student(self):
        try:
            r=self.roster_selected();verb="Archiver" if r["active"] else "Réactiver"
            if QtWidgets.QMessageBox.question(self,verb,f"{verb} {r['name']} ? L’historique est conservé.",
                    QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,
                    QtWidgets.QMessageBox.StandardButton.No)==QtWidgets.QMessageBox.StandardButton.Yes:
                self.register.set_student_active(r["id"],not bool(r["active"]));self.refresh()
                self.feedback.setText("État étudiant mis à jour.")
        except (ValueError,sqlite3.Error) as exc:self.error(exc)

    def delete_student(self):
        try:
            r=self.roster_selected()
            if QtWidgets.QMessageBox.question(self,"Supprimer",f"Supprimer définitivement {r['name']} ? Seulement sans historique.",
                    QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,
                    QtWidgets.QMessageBox.StandardButton.No)==QtWidgets.QMessageBox.StandardButton.Yes:
                self.register.delete_student(r["id"]);self.refresh();self.feedback.setText("Étudiant supprimé.")
        except (ValueError,sqlite3.Error) as exc:self.error(exc)

    def progress_csv(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Relevé descriptif","releve_tp.csv","CSV (*.csv)")
        if path:
            try:self.protect_db(path);export_progress(path,self.progress_rows);self.feedback.setText("Relevé exporté.")
            except (ValueError,OSError) as exc:self.error(exc)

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
        self.refresh_progress();self.refresh_overview()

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
            self.reset_roster_filters();self.refresh();self.select_id(self.roster,sid)
            self.feedback.setText("Étudiant ajouté avec succès.")

    def edit_student(self):
        i=self.roster.currentRow()
        if i<0:return self.error(ValueError("Sélectionner un étudiant"))
        sid=int(self.roster.item(i,0).text())
        name,group,promotion=[QtWidgets.QLineEdit(self.roster.item(i,j).text()) for j in (2,3,4)]
        saved,_=form_dialog(self,"Modifier étudiant",[("Nom",name),("Groupe",group),("Promotion",promotion)],
            lambda:self.register.edit_student(sid,name.text(),group.text(),promotion.text()))
        if saved:
            self.reset_roster_filters();self.refresh();self.select_id(self.roster,sid)
            self.feedback.setText("Étudiant modifié avec succès.")

    def add_session(self):
        label=QtWidgets.QLineEdit();profile=combo(PROFILES);group=combo(sorted({s["group_name"] for s in self.register.students() if s["active"]}));group.setEditable(True)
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
            reviewer=QtWidgets.QLineEdit(self.register.identity()["username"] if self.auth else r["reviewer"] or "")
            reviewer.setReadOnly(self.auth is not None)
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
