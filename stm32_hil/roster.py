"""Import de listes et export des relevés descriptifs, exclusivement hors ligne."""
import csv
import io
from pathlib import Path
import zipfile
from .pedagogy import PROFILES, clean, csv_safe

HEADERS=("code","nom","groupe","promotion")
MAX_ROWS=10000
MAX_BYTES=8_000_000

def parse_rows(rows):
    iterator=iter(rows)
    header=next(iterator,None)
    if header is None or tuple(str(v).strip().casefold() for v in header)!=HEADERS:
        raise ValueError("En-tête requis : code;nom;groupe;promotion")
    result=[];codes=set()
    for i,row in enumerate(iterator,2):
        if i>MAX_ROWS+1:raise ValueError("Maximum 10 000 lignes")
        if not any(v is not None and v!="" for v in row):continue
        try:
            if len(row)!=4:raise ValueError("Quatre colonnes requises")
            entry=tuple(clean(v,label) for v,label in zip(row,HEADERS))
            if entry[0] in codes:raise ValueError("Code dupliqué")
            codes.add(entry[0]);result.append(entry)
        except ValueError as exc:raise ValueError(f"Ligne {i} : {exc}") from exc
    if not result:raise ValueError("Aucun étudiant à importer")
    return result

def read_roster(path):
    p=Path(path)
    if p.stat().st_size>MAX_BYTES:raise ValueError("Fichier trop volumineux")
    if p.suffix.lower()==".csv":
        with p.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError("Fichier trop volumineux")
        try:
            text=raw.decode("utf-8-sig")
            first=text.splitlines()[0] if text.splitlines() else ""
            for sep in (";",",","\t"):
                if tuple(x.strip().casefold() for x in next(csv.reader([first],delimiter=sep),[]))==HEADERS:
                    return parse_rows(csv.reader(io.StringIO(text),delimiter=sep,strict=True))
        except (UnicodeError,csv.Error) as exc:raise ValueError("CSV UTF-8 invalide") from exc
        raise ValueError("En-tête requis : code;nom;groupe;promotion (CSV UTF-8)")
    if p.suffix.lower()==".xlsx":
        try:from openpyxl import load_workbook
        except ImportError as exc:raise ValueError("XLSX : installer openpyxl ou enregistrer le fichier en CSV UTF-8 depuis Excel") from exc
        try:
            with zipfile.ZipFile(p) as z:
                if sum(i.file_size for i in z.infolist())>32_000_000:raise ValueError("Classeur décompressé trop volumineux")
            book=load_workbook(p,read_only=True,data_only=False,keep_links=False)
            try:
                sheet=book.worksheets[0]
                if sheet.max_column and sheet.max_column>4:raise ValueError("Quatre colonnes requises sur la première feuille")
                def rows():
                    for row in sheet.iter_rows(max_col=4):
                        if any(c.data_type in ("f","e") for c in row):raise ValueError("Formule ou erreur Excel interdite")
                        yield tuple(c.value for c in row)
                return parse_rows(rows())
            finally:book.close()
        except ValueError:raise
        except Exception as exc:raise ValueError("Classeur XLSX invalide ou illisible") from exc
    raise ValueError("Choisir un fichier CSV UTF-8 ou XLSX")

def write_template(path):
    with Path(path).open("w",encoding="utf-8-sig",newline="") as f:
        csv.writer(f,delimiter=";").writerow(HEADERS)

def filtered_students(students,query="",group=None,promotion=None,active=None):
    query=query.strip().casefold()
    return [s for s in students if (not query or query in (s["code"]+" "+s["name"]).casefold())
            and (group is None or s["group_name"]==group)
            and (promotion is None or s["promotion"]==promotion)
            and (active is None or bool(s["active"])==active)]

def export_progress(path,rows):
    with Path(path).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";")
        w.writerow([*HEADERS,"etat",*[field for tp in PROFILES for field in (tp+"_verdict",tp+"_note_sur_20")],
                    "TP_observes_externes","TP_notes","moyenne_descriptive_sur_20"])
        for r in rows:
            s=r["student"];values=[s[k] for k in ("code","name","group_name","promotion")]
            values.append("Actif" if s["active"] else "Archivé")
            for tp in PROFILES:
                cell=r["cells"][tp]
                values.extend((cell["status"],cell["grade"]) if cell else (None,None))
            values.extend((r["observed"],r["reviewed"],r["average"]))
            w.writerow([csv_safe(v) for v in values])
