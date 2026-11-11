"""Traffic study: calibration, paired-seed scenarios and the night-demand sweep.

    python scripts/run_study.py [calibrate|scenarios|sweep|all] [--workers N]

Writes results/calibration.json, results/runs_scenarios.csv, results/runs_sweep.csv, results/traffic_summary.json.
Scratch files go to build/ (git-ignored) and are deleted run by run.
"""
import argparse
import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from roadworks import network, sim, stats  # noqa: E402
from roadworks.network import load_cfg  # noqa: E402

RES = ROOT / "results"
PHASES = ["baseline", "P1", "P2", "P3", "P4"]
FIELDS = ["phase", "window", "seed", "factor", "q_sb", "q_nb", "cars", "car_delay_s", "car_delay_veh_h_per_h",
          "car_travel_time_s", "buses", "bus_travel_time_s", "bus_delay_s", "not_inserted", "unfinished", "teleports",
          "tailback_UTR SB", "tailback_UTR NB", "tailback_AMK1 WB", "boundary_UTR SB", "boundary_UTR NB",
          "boundary_AMK1 WB"]


def nets():
    out = {}
    for ph in PHASES:
        for w in ("am", "night"):
            f = ROOT / "build" / "nets" / f"{ph}_{w}.net.xml"
            network.build_scenario(ph, w, f)
            out[(ph, w)] = str(f)
    return out


def run_all(tasks, workers):
    for i, t in enumerate(tasks):
        t["run_dir"] = str(ROOT / "build" / "runs" / f"r{i}")
    with Pool(workers) as pool:
        return pool.map(sim.run_one, tasks, chunksize=1)


def interp_target(grid, speeds, target):
    """Demand at which the mean simulated speed crosses the target (speeds fall as demand rises)."""
    for (q0, v0), (q1, v1) in zip(zip(grid, speeds), zip(grid[1:], speeds[1:])):
        if (v0 - target) * (v1 - target) <= 0 and v0 != v1:
            return q0 + (target - v0) * (q1 - q0) / (v1 - v0)
    raise ValueError(f"target {target} outside simulated range {speeds}")


def calibrate(netf, workers):
    cfg = load_cfg()
    d = cfg["demand"]
    targets = {r["from_stop"] + "-" + r["to_stop"]: float(r["v_peak"])
               for r in csv.DictReader(open(ROOT / "data" / "lta" / "speed_targets.csv", encoding="utf-8"))}
    out = {"targets_kmh": targets, "seeds": d["calibration_seeds"]}
    nb0 = d["calibration_grid_nb"][len(d["calibration_grid_nb"]) // 2]
    # Gauss-Seidel: SB with NB at a first guess, NB with that SB, then SB again with the calibrated NB
    # (the actuated signal shares green between the two, so the second SB pass matters).
    steps = [("sb", "56019-53099", d["calibration_grid_sb"]), ("nb", "53091-56011", d["calibration_grid_nb"]),
             ("sb", "56019-53099", d["calibration_grid_sb_refine"])]
    fixed = {"sb": None, "nb": nb0}
    for which, link, grid in steps:
        tasks = []
        for q in grid:
            for s in d["calibration_seeds"]:
                q_sb = q if which == "sb" else fixed["sb"]
                q_nb = q if which == "nb" else fixed["nb"]
                tasks.append(dict(phase="baseline", window="am", seed=s, q_sb=q_sb, q_nb=q_nb, factor=1.0,
                                  net_file=netf[("baseline", "am")], keep_edge=True))
        res = run_all(tasks, workers)
        means = []
        for q in grid:
            v = [r["speeds"][link] for r in res if (r["q_sb"] if which == "sb" else r["q_nb"]) == q]
            means.append(sum(v) / len(v))
        q_star = interp_target(grid, means, targets[link])
        band = [q for q, v in zip(grid, means) if abs(v - targets[link]) <= 5.0]
        out.setdefault("passes", []).append({"which": which, "grid_veh_h": grid, "mean_speed_kmh": means,
                                             "calibrated_veh_h": q_star})
        out[which] = {"link": link, "grid_veh_h": grid, "mean_speed_kmh": means, "calibrated_veh_h": q_star,
                      "grid_within_5kmh": band}
        fixed[which] = q_star
    out["q_wb_veh_h"] = sim.wb_from_nb(cfg, fixed["nb"])
    RES.mkdir(exist_ok=True)
    (RES / "calibration.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def write_runs(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["window"], r["factor"], r["phase"], r["seed"])):
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in FIELDS})


def scenarios(netf, cal, workers):
    cfg = load_cfg()
    d = cfg["demand"]
    tasks = []
    for ph in PHASES:
        for w, fac in (("am", 1.0), ("night", d["night_fraction"])):
            for s in d["seeds"]:
                tasks.append(dict(phase=ph, window=w, seed=s, q_sb=cal["sb"]["calibrated_veh_h"],
                                  q_nb=cal["nb"]["calibrated_veh_h"], factor=fac, net_file=netf[(ph, w)],
                                  keep_edge=(ph == "baseline" and w == "am")))
    res = run_all(tasks, workers)
    write_runs(res, RES / "runs_scenarios.csv")
    speeds = [r["speeds"] for r in res if r["phase"] == "baseline" and r["window"] == "am"]
    check = {k: sum(s[k] for s in speeds) / len(speeds) for k in speeds[0]}
    (RES / "validation_speeds.json").write_text(json.dumps({"baseline_am_mean_speed_kmh": check}, indent=2) + "\n",
                                                encoding="utf-8")


def sweep(netf, cal, workers):
    cfg = load_cfg()
    d = cfg["demand"]
    tasks = [dict(phase=ph, window="night", seed=s, q_sb=cal["sb"]["calibrated_veh_h"],
                  q_nb=cal["nb"]["calibrated_veh_h"], factor=f, net_file=netf[(ph, "night")])
             for f in d["night_fraction_sweep"] for ph in PHASES for s in d["sweep_seeds"]]
    write_runs(run_all(tasks, workers), RES / "runs_sweep.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["calibrate", "scenarios", "sweep", "all"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    netf = nets()
    if a.stage in ("calibrate", "all"):
        calibrate(netf, a.workers)
    cal = json.loads((RES / "calibration.json").read_text(encoding="utf-8"))
    if a.stage in ("scenarios", "all"):
        scenarios(netf, cal, a.workers)
    if a.stage in ("sweep", "all"):
        sweep(netf, cal, a.workers)


if __name__ == "__main__":
    main()
