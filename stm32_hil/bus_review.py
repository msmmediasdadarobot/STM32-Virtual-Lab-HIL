"""Ordered symbol comparison, without a link to serial hardware."""
from pathlib import Path
from PySide6 import QtWidgets
from .assessment_widgets import title_label, filterable_table
from .pwm_assessment import save

class BusReview(QtWidgets.QDialog):
    def __init__(self,result,parent=None,source_path=None):
        super().__init__(parent)
        self.result=result
        self.source_path=Path(source_path).resolve() if source_path else None
        self.setWindowTitle("Évaluation des communications — hors ligne")
        self.resize(1000,680)
        layout=QtWidgets.QVBoxLayout(self)
        layout.addWidget(title_label(result))
        profile=result["profile"]
        ref=result["reference"]
        context={"TP10":lambda:f"UART 8N1 · graine 0x{ref['seed']:02X} · 1000 octets",
                 "TP11":lambda:f"I²C · 0x48 · registre 0x00 · {ref['temperature_centi']/100:.2f} °C",
                 "TP12":lambda:f"SPI · adresse 0x{ref['address']:02X} · donnée 0x{ref['data']:02X}"}[profile]()
        summary=QtWidgets.QLabel(context+"\n"+
            f"Éléments : {result['observed_count']} / {result['expected_count']} · "
            f"écarts : {result['error_count']} · pertes déclarées : {result['lost_records']} · "
            f"capture déclarée {'complète' if result['complete'] else 'incomplète'}")
        summary.setWordWrap(True);layout.addWidget(summary)
        rows=[[r["index"],r["expected"],r["observed"],r["status"]] for r in result["records"]]
        layout.addWidget(filterable_table(["Index","Attendu","Décodé","Verdict"],rows),1)
        note=QtWidgets.QLabel(result["limitation"]+"\nSPI : MISO ignoré pendant WRITE et les deux premiers octets de READ." if profile=="TP12" else result["limitation"])
        note.setWordWrap(True);layout.addWidget(note)
        self.feedback=QtWidgets.QLabel("");layout.addWidget(self.feedback)
        button=QtWidgets.QPushButton("Exporter l'évaluation JSON")
        button.clicked.connect(self.export);layout.addWidget(button)

    def export(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,"Exporter l'évaluation",
                    f"evaluation_{self.result['profile']}.json","JSON (*.json)")
        if path:
            try:
                if self.source_path and Path(path).resolve()==self.source_path:
                    raise ValueError("Le rapport doit être distinct de la capture")
                save(path,self.result)
                self.feedback.setText("Évaluation enregistrée.")
            except (OSError,ValueError) as exc:
                self.feedback.setText(str(exc))
