"""Local verification of the documented historical sources; prints only aggregate PASS."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile
import json
from math import isclose
from stm32_hil.research import metrology,pedagogy,register,list_runs
from stm32_hil.research_report import export_pack

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("metrology",type=Path);p.add_argument("pedagogy",type=Path)
    p.add_argument("--kappa-matrix",type=Path,required=True)
    p.add_argument("--synthetic-reference",type=Path)
    args=p.parse_args()
    m=metrology(args.metrology)
    a=pedagogy(args.pedagogy,json.loads(args.kappa_matrix.read_text()),synthetic_reference=args.synthetic_reference)
    # Baseline values independently reproduced in 0.43; compare with explicit tolerances.
    assert sum(x["n"] for x in m["metrics"].values())==34
    assert isclose(max(x["max_relative_percent"] for x in m["metrics"].values()),.48,abs_tol=1e-8)
    assert not any(x["n_above_threshold"] for x in m["metrics"].values())
    assert m["conformity"]=="INDETERMINATE"
    assert a["source_kind"]=="synthetic_test" and a["historical_version"] is None
    for key,target in [("post",6.408),("retention",11.341),("arbitrated",6.235),("interaction",-.255)]:
        assert isclose(a[key]["effect"],target,abs_tol=.001)
        assert a[key]["n"]==60 and a[key]["clusters"]==30
    assert isclose(a["icc"]["estimate"],.8610,abs_tol=.0001)
    assert isclose(a["kappa"]["estimate"],2/3,abs_tol=1e-8)
    assert a["kappa"]["ci95"] is None
    assert isclose(a["content_validity"]["s_cvi_ave"],.933333333333,abs_tol=1e-8)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);db=root/"local.sqlite3"
        for r in (m,a):
            register(db,r)
            out=export_pack(r,root/r["study"])
            assert json.loads((out/"resultats_agreges.json").read_text())==r
        assert len(list_runs(db))==2
    print("PASS : 34 comparaisons historiques, 60 dossiers synthétiques, 2 packs agrégés")

if __name__=="__main__":main()
