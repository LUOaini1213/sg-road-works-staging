"""Figures from the committed network and results files.

    python scripts/figures.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import sumolib  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from roadworks import network, sim  # noqa: E402
from roadworks.network import NETDIR, load_cfg  # noqa: E402

FIG = ROOT / "figures"
RES = ROOT / "results"
PH = ["P1", "P2", "P3", "P4"]
COL = {"P1": "#d1495b", "P2": "#edae49", "P3": "#00798c", "P4": "#30638e"}
INK, MUTED = "#222222", "#888888"


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def site_plan(cfg, net):
    lengths = {e.getID(): e.getLength() for e in net.getEdges()}
    fig, ax = plt.subplots(figsize=(6, 8))
    for e in net.getEdges():
        for ln in e.getLanes():
            xs, ys = zip(*ln.getShape())
            ax.plot(xs, ys, color="#cccccc", lw=1.2, zorder=1)
    for p in PH:
        over = network.lane_overrides(cfg, p, "night", lengths, net)
        for e, lanes in over.items():
            for idx in lanes:
                xs, ys = zip(*net.getEdge(e).getLane(idx).getShape())
                ax.plot(xs, ys, color=COL[p], lw=4, solid_capstyle="butt", zorder=3, label=p)
    for code, (lane, pos) in sim.stop_positions(cfg, net, "baseline").items():
        x, y = sumolib.geomhelper.positionAtShapeOffset(net.getLane(lane).getShape(), pos)
        ax.plot(x, y, "s", color=INK, ms=5, zorder=4)
        ax.annotate(code, (x, y), xytext=(6, 0), textcoords="offset points", fontsize=7, color=INK)
    h, lab = ax.get_legend_handles_labels()
    uniq = dict(zip(lab, h))
    ax.legend(uniq.values(), [f"{k} closed lane" for k in uniq], loc="lower right", fontsize=8, frameon=False)
    ax.set_aspect("equal")
    ax.set_title("Upper Thomson Rd / Ang Mo Kio Ave 1: closed lanes by phase\n(squares: bus stops; road data "
                 "© OpenStreetMap contributors, ODbL)", fontsize=9)
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    fig.savefig(FIG / "site_plan.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def ttm_sketch(cfg):
    lay = load("ttm_layouts.json")["phases"]
    w = cfg["site"]["lane_width_m"]
    fig, axes = plt.subplots(len(PH), 1, figsize=(10, 7.5), sharex=True)
    for ax, p in zip(axes, PH):
        L = lay[p]
        n = 3
        x0, x1 = L["sign_chainage_m"][0] - 30, L["closed_to_m"] + L["end_taper_m"] + 40
        for k in range(n + 1):
            ax.plot([x0, x1], [k * w, k * w], color=MUTED if 0 < k < n else INK, lw=0.8,
                    ls="--" if 0 < k < n else "-")
        y_c = w if cfg["phases"][p]["side"] == "kerb" else (n - 1) * w
        edge = 0 if cfg["phases"][p]["side"] == "kerb" else n * w
        inner = y_c if cfg["phases"][p]["side"] == "kerb" else y_c
        t, a, b, e = L["taper_m"], L["closed_from_m"], L["closed_to_m"], L["closed_to_m"] + L["end_taper_m"]
        ax.fill([a, b, b, a], [edge, edge, inner, inner], color=COL[p], alpha=0.25, lw=0)
        ax.fill([b - L["work_area_m"], b, b, b - L["work_area_m"]], [edge, edge, inner, inner], color=COL[p],
                alpha=0.6, lw=0)
        ax.plot([0, t, b, e], [edge, inner, inner, edge], color=COL[p], lw=2)
        for s in L["sign_chainage_m"]:
            ax.plot(s, -1.2 if cfg["phases"][p]["side"] == "kerb" else n * w + 1.2, "D", color="#f28c28", ms=6)
        ax.set_ylim(-3, n * w + 3)
        ax.set_yticks([])
        ax.text(x0, n * w + 1.6, f"{p}: {cfg['phases'][p]['carriageway']} - taper {t} m, buffer "
                f"{L['longitudinal_buffer_m']} m, work area {L['work_area_m']} m, end taper {L['end_taper_m']} m, "
                f"{L['cones']} cones", fontsize=8, color=INK)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[-1].set_xlabel("chainage from start of merging taper (m); traffic flows left to right; "
                        "diamonds: advance warning signs")
    fig.suptitle("Schematic lane-closure layouts (not to scale across the road)", fontsize=10)
    fig.savefig(FIG / "ttm_layouts.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def gantt():
    s = load("schedule.json")
    acts = s["activities"]
    order = sorted(acts, key=lambda a: (acts[a]["es"], a))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, a in enumerate(order):
        r = acts[a]
        ax.barh(i, r["dur"], left=r["es"], color="#d1495b" if r["critical"] else "#9fb3c8", height=0.6)
        if r["float"] > 0:
            ax.barh(i, r["float"], left=r["ef"], color="none", edgecolor=MUTED, ls=":", height=0.6)
        ax.text(r["es"] + r["dur"] + 0.4, i, r["desc"].split(" (")[0], va="center", fontsize=7, color=INK)
    ax.set_yticks(range(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlabel("working shifts from start")
    ax.set_title(f"CPM schedule: {s['length_shifts']} working shifts; red = zero float, dotted = float", fontsize=9)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.savefig(FIG / "gantt.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def impacts():
    t = load("traffic_summary.json")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, key, lab in ((axes[0], "car_delay_s", "change in mean car delay (s/veh)"),
                         (axes[1], "max_tailback_m_mean", "max tailback, mean over seeds (m)")):
        for j, w in enumerate(("night", "am")):
            for i, p in enumerate(PH):
                d = t[w][p]
                x = i + (j - 0.5) * 0.36
                if key == "car_delay_s":
                    c = d[key]
                    ax.bar(x, c["mean"], width=0.34, color=COL[p], alpha=1.0 if w == "night" else 0.45)
                    ax.plot([x, x], [c["lo"], c["hi"]], color=INK, lw=1)
                else:
                    ax.bar(x, d[key], width=0.34, color=COL[p], alpha=1.0 if w == "night" else 0.45)
        if key != "car_delay_s":
            ax.axhline(t["trigger_m"], color=INK, ls="--", lw=1)
            ax.text(3.5, t["trigger_m"], "WPS 6.11.2 trigger", ha="right", va="bottom", fontsize=7)
        ax.set_xticks(range(len(PH)), PH)
        ax.set_ylabel(lab, fontsize=8)
        ax.set_yscale("symlog", linthresh=10)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_title("solid: night 22:00-23:00, pale: AM peak (counterfactual); bars 95% CI", fontsize=8)
    fig.savefig(FIG / "impacts.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    c = load_cfg()
    site_plan(c, sumolib.net.readNet(str(NETDIR / "base.net.xml")))
    ttm_sketch(c)
    gantt()
    if (RES / "traffic_summary.json").exists():
        impacts()
