"""Local login, account management and personal student workspace."""
import sqlite3
import secrets
from PySide6 import QtCore,QtWidgets
from .access import NotebookAccess
from .notebook import STATE_LABELS

def password_edit():
    w=QtWidgets.QLineEdit();w.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password);w.setMaxLength(256);return w

def login_dialog(auth):
    d=QtWidgets.QDialog();d.setWindowTitle("STM32 Virtual Lab HIL — Connexion");d.resize(510,320)
    l=QtWidgets.QVBoxLayout(d);setup=auth.needs_setup()
    title=QtWidgets.QLabel("Initialisation du compte enseignant" if setup else "Connexion au laboratoire")
    title.setStyleSheet("font-size:22px;font-weight:bold");l.addWidget(title)
    desc=QtWidgets.QLabel("Créer le premier compte enseignant. Aucun mot de passe prédéfini." if setup else "Utiliser votre identifiant et mot de passe individuels.")
    desc.setWordWrap(True);l.addWidget(desc)
    form=QtWidgets.QFormLayout();l.addLayout(form)
    name=QtWidgets.QLineEdit();name.setMaxLength(64);pw=password_edit();confirm=password_edit()
    form.addRow("Identifiant",name);form.addRow("Mot de passe",pw)
    if setup:form.addRow("Confirmation",confirm)
    note=QtWidgets.QLabel("Mot de passe : au moins 12 caractères." if setup else "")
    note.setWordWrap(True);l.addWidget(note)
    buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Ok|QtWidgets.QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Ok).setText("Créer et connecter" if setup else "Se connecter")
    l.addWidget(buttons);result=[None]
    def submit():
        try:
            if setup:
                if pw.text()!=confirm.text():raise ValueError("Les mots de passe diffèrent")
                auth.bootstrap(name.text(),pw.text())
            result[0]=auth.login(name.text(),pw.text())
            pw.clear();confirm.clear();d.accept()
        except (ValueError,sqlite3.Error) as exc:note.setText(str(exc))
    buttons.accepted.connect(submit);buttons.rejected.connect(d.reject)
    d.exec()
    return result[0]

def change_password_dialog(auth,token,parent=None):
    from .pedagogy_ui import form_dialog
    old,new,confirm=password_edit(),password_edit(),password_edit()
    def save():
        if new.text()!=confirm.text():raise ValueError("Les mots de passe diffèrent")
        auth.change_password(token,old.text(),new.text())
    ok,_=form_dialog(parent,"Changer le mot de passe",[("Mot de passe actuel",old),("Nouveau (12 caractères min.)",new),("Confirmation",confirm)],save)
    return ok

class AccountsDialog(QtWidgets.QDialog):
    def __init__(self,auth,token,parent=None):
        auth.teacher(token)
        super().__init__(parent);self.auth=auth;self.token=token
        from .pedagogy_ui import grid,button
        self.setWindowTitle("Comptes étudiants");self.resize(900,540)
        l=QtWidgets.QVBoxLayout(self)
        self.table=grid(["Code","Étudiant","Identifiant","État du compte","Changement requis"])
        l.addWidget(self.table,1)
        line=QtWidgets.QHBoxLayout();l.addLayout(line)
        button(line,"Créer compte",self.create);button(line,"Réinitialiser mot de passe",self.reset)
        button(line,"Désactiver / réactiver",self.toggle)
        self.feedback=QtWidgets.QLabel();self.feedback.setWordWrap(True);l.addWidget(self.feedback)
        self.refresh()
    def refresh(self):
        from .pedagogy_ui import fill
        self.rows=self.auth.student_accounts(self.token)
        fill(self.table,[[r["code"],r["name"],r["username"],"Aucun" if r["account_id"] is None else "Archivé" if not r["student_active"] else "Actif" if r["active"] else "Désactivé","Oui" if r["must_change"] else "—"] for r in self.rows])
    def selected(self):
        i=self.table.currentRow()
        if i<0:raise ValueError("Sélectionner un étudiant")
        return self.rows[i]
    def credential(self,create):
        from .pedagogy_ui import form_dialog
        try:
            r=self.selected()
            if create and r["account_id"] is not None or not create and r["account_id"] is None:
                raise ValueError("Sélectionner un étudiant sans compte" if create else "Compte inexistant")
            name=QtWidgets.QLineEdit(r["code"].lower());name.setMaxLength(64)
            pw=password_edit();pw.setText(secrets.token_urlsafe(15))
            show=QtWidgets.QCheckBox("Afficher le mot de passe temporaire pour le communiquer individuellement")
            show.toggled.connect(lambda b:pw.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal if b else QtWidgets.QLineEdit.EchoMode.Password))
            fields=[("Identifiant",name)] if create else []
            fields += [("Mot de passe temporaire",pw),("",show)]
            def save():
                if create:self.auth.provision_student(self.token,r["student_id"],name.text(),pw.text())
                else:self.auth.reset_student(self.token,r["student_id"],pw.text())
            ok,_=form_dialog(self,"Créer compte étudiant" if create else "Réinitialiser mot de passe",fields,save)
            if ok:self.refresh();self.feedback.setText("Compte enregistré. Le changement du mot de passe sera obligatoire à la connexion.")
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
    def create(self):self.credential(True)
    def reset(self):self.credential(False)
    def toggle(self):
        try:
            r=self.selected()
            if r["account_id"] is None:raise ValueError("Compte inexistant")
            self.auth.set_student_enabled(self.token,r["student_id"],not bool(r["active"]));self.refresh()
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))

class StudentDialog(QtWidgets.QDialog):
    """All data is scoped by the authenticated account, never by a user-selected identity."""
    def __init__(self,store,parent=None):
        super().__init__(parent);self.store=store;self.row=None
        from .pedagogy_ui import grid,fill,button
        identity=store.identity()
        if identity["role"]!="STUDENT":raise ValueError("Espace étudiant requis")
        self.setWindowTitle("Mon espace étudiant");self.resize(980,600)
        l=QtWidgets.QVBoxLayout(self)
        title=QtWidgets.QLabel(f"{identity['code']} · {identity['name']} · {identity['group_name']}")
        title.setTextFormat(QtCore.Qt.TextFormat.PlainText);title.setStyleSheet("font-size:20px;font-weight:bold");l.addWidget(title)
        tabs=QtWidgets.QTabWidget();l.addWidget(tabs,1)
        panel=QtWidgets.QWidget();pl=QtWidgets.QVBoxLayout(panel)
        self.table=grid(["Session","TP","Séance","État","Note rapport /20"]);pl.addWidget(self.table,1)
        self.entries=[]
        own={r["session_id"]:r for r in store.list()}
        for session in store.register.sessions():
            r=own.pop(session["id"],None)
            self.entries.append((session["id"],r,session["profile"],session["label"],True))
        for sid,r in own.items():self.entries.append((sid,r,r["profile"],r["label"],False))
        fill(self.table,[[sid,tp,label,STATE_LABELS[r["state"]] if r else "À commencer",r["grade"] if r else None] for sid,r,tp,label,_ in self.entries])
        button(pl,"Ouvrir mon carnet",self.open_selected);self.table.cellDoubleClicked.connect(lambda *_:self.open_selected())
        self.feedback=QtWidgets.QLabel();pl.addWidget(self.feedback);tabs.addTab(panel,"Mes TP et rapports")
        panel=QtWidgets.QWidget();pl=QtWidgets.QVBoxLayout(panel)
        self.hil=grid(["TP","Session","Verdict déclaré","Note HIL /20","Commentaire"]);pl.addWidget(self.hil,1)
        fill(self.hil,[[r["profile"],r["label"],r["status"],r["grade"],r["note"]] for r in store.register.attempts() if r["source"]!="SYNTHETIC"])
        tabs.addTab(panel,"Mes évaluations HIL")
    def open_selected(self):
        try:
            i=self.table.currentRow()
            if i<0:raise ValueError("Sélectionner un TP")
            sid,r,_,_,assigned=self.entries[i]
            if assigned:self.row=self.store.open(self.store.identity()["student_id"],sid)
            elif r and r["state"]!="DRAFT":self.row=self.store.get(r["id"])
            else:raise ValueError("Cette ancienne séance n’est plus affectée à votre groupe")
            self.accept()
        except (ValueError,sqlite3.Error) as exc:self.feedback.setText(str(exc))
