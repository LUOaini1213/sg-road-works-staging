"""Turn config and simulation runs into the committed results files.

    python scripts/analyse.py

Writes results/ttm_layouts.json, quantities.json, schedule.json, traffic_summary.json, assumptions.json.
"""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from roadworks import cpm, stats, ttm  # noqa: E402
from roadworks.network import load_cfg  # noqa: E402

RES = ROOT / "results"
SIM_PHASES = ["P1", "P2", "P3", "P4"]
PATHS = ["UTR SB", "UTR NB", "AMK1 WB"]


def dump(name, obj):
    (RES / name).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_runs(name):
    rows = []
    with open(RES / name, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k, v in r.items():
                if k in ("phase", "window") or k.startswith("boundary"):
                    continue
                r[k] = float(v)
            r["seed"] = int(r["seed"])
            r["max_tailback_m"] = max(r[f"tailback_{p}"] for p in PATHS)
            rows.append(r)
    return rows


def plan(cfg):
    rules, site = cfg["ttm_rules"], cfg["site"]
    layouts, quants, durs = {}, {}, {}
    rates = cfg["schedule"]["rates"]
    for pid in SIM_PHASES:
        ph = cfg["phases"][pid]
        lay = ttm.layout(rules, ph, site["speed_limit_kmh"], site["lane_width_m"])
        lay["advance_signs"] = rules["advance_signs_per_approach"]["value"] * ph["approaches_signed"]
        layouts[pid] = lay
        area = ph["lanes_resurfaced"] * site["lane_width_m"] * ph["resurfacing_length_m"]
        trench = site["lane_width_m"] * 3 if ph["duct_crossing"] else 0.0
        quants[pid] = {"resurfacing_m2": area, "asphalt_m3": area * rates["asphalt_thickness_m"],
                       "duct_trench_m": trench, "cones": lay["cones"], "advance_signs": lay["advance_signs"]}
        durs[pid] = (math.ceil(area / rates["resurfacing_m2_per_shift"])
                     + (3 // rates["duct_crossing_lanes_per_shift"] if ph["duct_crossing"] else 0))
    durs["P5"] = rates["marking_shifts_per_phase"] * len(SIM_PHASES) + rates["p5_extra_shifts"]
    quants["total"] = {k: sum(q[k] for q in quants.values()) for k in quants["P1"]}
    acts = {}
    for aid, (desc, dur, pred, lag) in cfg["schedule"]["activities"].items():
        acts[aid] = {"desc": desc, "dur": durs[aid] if dur == "auto" else dur, "pred": pred, "lag": lag}
    res, length = cpm.schedule(acts)
    path = cpm.critical_path(res, acts)
    for a in res:
        res[a].update({"desc": acts[a]["desc"], "dur": acts[a]["dur"], "pred": acts[a]["pred"]})
    works = sum(acts[p]["dur"] for p in ("P1", "P2", "P3", "P4", "P5"))
    dump("ttm_layouts.json", {"speed_kmh": site["speed_limit_kmh"], "phases": layouts})
    dump("quantities.json", quants)
    dump("schedule.json", {"activities": res, "length_shifts": length, "critical_path": path,
                           "critical_path_str": " > ".join(path), "site_shifts": works,
                           "zero_float_str": ", ".join(a for a in res if res[a]["critical"])})


def traffic(cfg):
    runs = read_runs("runs_scenarios.csv")
    trig = cfg["ttm_rules"]["tailback_trigger_m"]["value"]
    out = {}
    for w in ("am", "night"):
        base = [r for r in runs if r["window"] == w and r["phase"] == "baseline"]
        out[w] = {"baseline": {"car_delay_s": mean(base, "car_delay_s"), "bus_travel_time_s": mean(base, "bus_travel_time_s"),
                               "max_tailback_m": mean(base, "max_tailback_m"),
                               "share_over_trigger": share(base, trig), "cars": mean(base, "cars")}}
        for pid in SIM_PHASES:
            ph = [r for r in runs if r["window"] == w and r["phase"] == pid]
            d = {k: stats.mean_ci(stats.pair(base, ph, k))
                 for k in ("car_delay_s", "car_delay_veh_h_per_h", "bus_travel_time_s", "max_tailback_m")}
            d["max_tailback_m_mean"] = mean(ph, "max_tailback_m")
            d["share_over_trigger"] = share(ph, trig)
            d["teleports"] = sum(r["teleports"] for r in ph)
            d["not_inserted"] = sum(r["not_inserted"] for r in ph)
            d["acceptable"] = d["share_over_trigger"] <= 0.05
            out[w][pid] = d
    sweep = read_runs("runs_sweep.csv")
    sw = {}
    for pid in ["baseline"] + SIM_PHASES:
        sw[pid] = {}
        for f in cfg["demand"]["night_fraction_sweep"]:
            rr = [r for r in sweep if r["phase"] == pid and abs(r["factor"] - f) < 1e-9]
            sw[pid][f"{f:g}"] = {"max_tailback_m": mean(rr, "max_tailback_m"), "share_over_trigger": share(rr, trig)}
        ok = [f for f in cfg["demand"]["night_fraction_sweep"] if sw[pid][f"{f:g}"]["share_over_trigger"] <= 0.05]
        bad = [f for f in cfg["demand"]["night_fraction_sweep"] if f not in ok]
        sw[pid]["highest_ok_fraction"] = max((f for f in ok if not bad or f < min(bad)), default=None)
        sw[pid]["first_breach_fraction"] = min(bad) if bad else None
        sw[pid]["first_breach_share"] = sw[pid][f"{min(bad):g}"]["share_over_trigger"] if bad else None
    out["night_sweep"] = sw
    out["night_max_delay_hi"] = max(out["night"][p]["car_delay_s"]["hi"] for p in SIM_PHASES)
    unbreached = [p for p in SIM_PHASES if sw[p]["first_breach_fraction"] is None]
    out["sweep_unbreached"] = {"phases": unbreached, "largest_run_m": max(r["max_tailback_m"] for r in sweep if r["phase"] in unbreached)}
    out["seeds"] = len(cfg["demand"]["seeds"])
    out["sweep_seeds"] = len(cfg["demand"]["sweep_seeds"])
    out["trigger_m"] = trig
    dump("traffic_summary.json", out)


def mean(rows, k):
    return sum(r[k] for r in rows) / len(rows)


def share(rows, trig):
    return sum(1 for r in rows if r["max_tailback_m"] > trig) / len(rows)


def assumptions(cfg):
    d, s = cfg["demand"], cfg["simulation"]
    cal = json.loads((RES / "calibration.json").read_text(encoding="utf-8"))
    val = json.loads((RES / "validation_speeds.json").read_text(encoding="utf-8"))
    dump("assumptions.json", {
        "night_fraction": d["night_fraction"], "night_fraction_sweep": d["night_fraction_sweep"],
        "warmup_s": s["warmup_s"], "measure_min": s["measure_s"] / 60, "seeds": len(d["seeds"]),
        "sweep_seeds": len(d["sweep_seeds"]), "calibration_seeds": len(d["calibration_seeds"]),
        "lane_width_m": cfg["site"]["lane_width_m"], "speed_limit_kmh": cfg["site"]["speed_limit_kmh"],
        "bus_dwell_s": cfg["bus_dwell_s"], "queue_gap_m": s["queue_gap_m"], "q_sb": cal["sb"]["calibrated_veh_h"], "q_nb": cal["nb"]["calibrated_veh_h"],
        "q_wb": cal["q_wb_veh_h"], "target_sb": cal["targets_kmh"]["56019-53099"],
        "target_nb": cal["targets_kmh"]["53091-56011"],
        "sim_sb": val["baseline_am_mean_speed_kmh"]["56019-53099"],
        "sim_nb": val["baseline_am_mean_speed_kmh"]["53091-56011"],
        "sb_plateau_kmh": min(cal["sb"]["mean_speed_kmh"]), "sb_grid_max": max(cal["sb"]["grid_veh_h"]),
        "resurfacing_rate": cfg["schedule"]["rates"]["resurfacing_m2_per_shift"],
        "rules": {k: v["value"] for k, v in cfg["ttm_rules"].items()},
    })


if __name__ == "__main__":
    c = load_cfg()
    RES.mkdir(exist_ok=True)
    plan(c)
    if (RES / "runs_scenarios.csv").exists() and (RES / "runs_sweep.csv").exists():
        traffic(c)
        assumptions(c)
