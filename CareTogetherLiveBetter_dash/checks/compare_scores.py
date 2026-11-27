"""Compare Python risk scores with the scores the original HTML calculated (saved as JSON)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data import store
from models.loaders import load_wear, load_residents
from models.risk import score_all

FIELDS = ["falls", "inf", "fallsLvl", "infLvl", "fR", "iR", "completeness", "lastReading", "obs7",
          "location_type", "sub_region", "council_pc", "state", "mmm"]


def python_scores():
    wear, _ = load_wear(store.wearables_csv_text())
    res, _ = load_residents(store.residents_csv_text())
    return score_all(res, wear, store.observations_seed())


def compare(expected_path):
    exp = json.load(open(expected_path, encoding="utf-8"))
    got = python_scores()
    rows = []
    for i, e in enumerate(exp):
        g = got[i]
        diffs = []
        if g["resident_id"] != e["id"]:
            diffs.append(f"order: {g['resident_id']} vs {e['id']}")
        for k in FIELDS:
            gv = [[x["p"], x["t"], x["k"]] for x in g[k]] if k in ("fR", "iR") else g[k]
            if gv != e[k]:
                diffs.append(k)
        for k in ["steps", "gait", "rhr", "temp", "spo2"]:
            for side in "RB":
                a, b = g[side][k], e[side][k]
                if (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-9):
                    diffs.append(f"{side}.{k}")
        rows.append((e, g, diffs))
    return rows


if __name__ == "__main__":
    rows = compare(sys.argv[1])
    for e, g, d in rows:
        print(f"{e['id']} {g['name']:<18} HTML {e['falls']:>2}/{e['inf']:>2} {e['fallsLvl']:<8}{e['infLvl']:<8} "
              f"PY {g['falls']:>2}/{g['inf']:>2} {g['fallsLvl']:<8}{g['infLvl']:<8} {'OK' if not d else d}")
    print("ALL MATCH" if all(not d for *_, d in rows) else "DIFFERENCES FOUND")
