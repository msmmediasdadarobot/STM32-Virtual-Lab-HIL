"""Local research commands; no upload or hardware control."""
import argparse
import json
from pathlib import Path
from .research import metrology,pedagogy,register
from .research_report import export_pack

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["metrology","pedagogy"])
    p.add_argument("input");p.add_argument("output");p.add_argument("--database");p.add_argument("--kappa-matrix",help="Matrice agrégée 4×4 transcrite de la figure, JSON")
    p.add_argument("--synthetic-reference",help="Ancienne version DOCX déclarant la provenance synthétique")
    p.add_argument("--synthetic",action="store_true",help="Métrologie : données synthétiques de test")
    a=p.parse_args()
    r=metrology(a.input,source_kind="synthetic_test" if a.synthetic else "historical_reported_measurements") if a.kind=="metrology" else pedagogy(a.input,json.loads(Path(a.kappa_matrix).read_text()) if a.kappa_matrix else None,synthetic_reference=a.synthetic_reference)
    export_pack(r,a.output)
    if a.database: register(a.database,r)
if __name__=="__main__": main()
