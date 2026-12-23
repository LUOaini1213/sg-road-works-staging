"""Mutation test of the test suite: each mutant must compile and should make at least one test fail.

    python tests/mutate.py [--out results/mutation.json]

The unmodified suite must pass first. Each mutant is a single text substitution in one source file; the file is
restored after every run.
"""
import argparse
import json
import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "roadworks"

MUTANTS = [
    ("ttm.py", "if int(speed) not in t:", "if False:"),
    ("ttm.py", "floor(length_m / spacing_m + 1e-9)) + 1", "floor(length_m / spacing_m + 1e-9))"),
    ("ttm.py", "rules[\"end_taper_min_m\"][\"value\"],", "0,"),
    ("ttm.py", "10 * lane_width_m)", "1 * lane_width_m)"),
    ("ttm.py", "end_of_work = taper + lb + work", "end_of_work = taper + work"),
    ("ttm.py", "\"sign_chainage_m\": [-s for s in signs]", "\"sign_chainage_m\": [-s for s in reversed(signs)]"),
    ("ttm.py", "sorted(signs, reverse=True) != list(signs)", "False"),
    ("cpm.py", "ef[p] + acts[a].get(\"lag\", 0)", "ef[p]"),
    ("cpm.py", "default=length)", "default=length + 1)"),
    ("cpm.py", "\"critical\": ls[a] - es[a] == 0", "\"critical\": ls[a] - es[a] <= 1"),
    ("cpm.py", "raise ValueError(f\"cycle at {a}\")", "return"),
    ("cpm.py", "max(ef.values())", "sum(acts[a][\"dur\"] for a in acts)"),
    ("stats.py", "return [o[s] - b[s] for s in sorted(b)]", "return [o[s] - b[s] for s in sorted(o)][::-1]"),
    ("stats.py", "if set(b) != set(o):", "if not set(b) & set(o):"),
    ("stats.py", "/ (n - 1))", "/ n)"),
    ("stats.py", "return T975[df - 1]", "return T975[df]"),
    ("metrics.py", "while total and queues[j] >= lengths[j] - tol", "while total and queues[j] > 0"),
    ("metrics.py", "if rear - pos > max_gap:", "if False:"),
    ("metrics.py", "if speed < HALT_SPEED:", "if True:"),
    ("metrics.py", "and not any(a <= t < b for a, b in parked.get(v.get(\"id\"), []))", ""),
    ("metrics.py", "return n_waiting * space_m / lanes", "return n_waiting * space_m"),
    ("metrics.py", "if t0 <= t[\"intended\"] < t1 and t[\"vtype\"] != \"bus\"", "if t[\"vtype\"] != \"bus\""),
    ("metrics.py", "t[\"time_loss\"] + t[\"depart_delay\"] for t in cars", "t[\"time_loss\"] for t in cars"),
    ("metrics.py", "sum(s * w for s, w in pairs) / sum(w for _, w in pairs)",
     "sum(s for s, w in pairs) / len(pairs)"),
    ("network.py", "idx = n - 1 if ph[\"side\"] == \"offside\" else 0", "idx = 0"),
    ("network.py", "remaining = ph[\"work_area_m\"] + lb", "remaining = ph[\"work_area_m\"]"),
    ("network.py", "start, end = taper, taper + lb + ph[\"work_area_m\"]", "start, end = 0, taper + lb + ph[\"work_area_m\"]"),
    ("network.py", "over.setdefault(e, {})[0] = \"bus\"", "over.setdefault(e, {})[1] = \"bus\""),
    ("readme.py", "return f\"{100 * value:.0f}%\"", "return f\"{value:.0f}%\""),
    ("sim.py", "rng = np.random.default_rng(seed)", "rng = np.random.default_rng()"),
    ("sim.py", "abs_pos = lay[\"closed_to_m\"] + lay[\"end_taper_m\"] + 15.0", "abs_pos = abs_pos"),
]


def run_tests():
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-m", "not sumo", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True)
    return p.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/mutation.json")
    a = ap.parse_args()
    if run_tests() != 0:
        sys.exit("unmodified suite fails; fix it before mutating")
    rows = []
    for fname, old, new in MUTANTS:
        path = SRC / fname
        orig = path.read_text(encoding="utf-8")
        if orig.count(old) != 1:
            sys.exit(f"mutant anchor not unique/absent in {fname}: {old}")
        try:
            path.write_text(orig.replace(old, new), encoding="utf-8")
            py_compile.compile(str(path), doraise=True)
            killed = run_tests() != 0
        finally:
            path.write_text(orig, encoding="utf-8")
        rows.append({"file": fname, "from": old, "to": new, "killed": killed})
        print(("KILLED  " if killed else "SURVIVED"), fname, old[:60], flush=True)
    out = {"mutants": len(rows), "killed": sum(r["killed"] for r in rows),
           "survivors": [r for r in rows if not r["killed"]], "all": rows}
    (ROOT / a.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"{out['killed']}/{out['mutants']} killed")


if __name__ == "__main__":
    main()
