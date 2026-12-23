"""SUMO runs: demand generation, one simulation, and its metrics."""
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from roadworks import metrics, ttm
from roadworks.network import NETDIR, ROOT, load_cfg, sumo_bin

ENTRY = {"SB": "479769796", "NB": "479747044", "WB": "536925871"}
EXIT = {"S": "75122489@200", "N": "479766321", "E": "175840031"}
# movement -> (entry, exit, bus stops served by the buses on that movement)
MOVES = {"SB_T": ("SB", "S", ["56019", "53099"]), "SB_L": ("SB", "E", ["56019"]),
         "NB_T": ("NB", "N", ["53091", "56011"]), "NB_R": ("NB", "E", ["53091"]),
         "WB_L": ("WB", "S", ["53099"]), "WB_R": ("WB", "N", ["56011"])}
BUS_LINK_TO_MOVE = {("56019", "53099"): "SB_T", ("56019", "56261"): "SB_L", ("53091", "56011"): "NB_T",
                    ("53091", "56261"): "NB_R", ("56269", "53099"): "WB_L", ("56269", "56011"): "WB_R"}


def movement_flows(cfg, q_sb, q_nb, q_wb, factor=1.0):
    d = cfg["demand"]
    return {"SB_T": q_sb * d["sb_split"]["through"] * factor, "SB_L": q_sb * d["sb_split"]["left"] * factor,
            "NB_T": q_nb * d["nb_split"]["through"] * factor, "NB_R": q_nb * d["nb_split"]["right"] * factor,
            "WB_L": q_wb * d["wb_split"]["left"] * factor, "WB_R": q_wb * d["wb_split"]["right"] * factor}


def wb_from_nb(cfg, q_nb):
    """ASSUMPTION: AMK Ave 1 carries the same flow per stop-line lane as the calibrated NB approach."""
    return q_nb / cfg["demand"]["nb_lanes"] * cfg["demand"]["wb_lanes"]


def bus_rates(window):
    import csv
    col = "AM_Peak_bph" if window == "am" else "PM_Offpeak_bph"
    out = {}
    with open(ROOT / "data" / "lta" / "bus_movements.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[BUS_LINK_TO_MOVE[(r["from_stop"], r["to_stop"])]] = float(r[col])
    return out


def departures(flows, buses, horizon_s, seed):
    """Common random numbers: the same seed gives the same arrivals in every scenario."""
    rng = np.random.default_rng(seed)
    out = []
    for mv in sorted(flows):
        rate = flows[mv] / 3600.0
        t = 0.0
        while rate > 0:
            t += rng.exponential(1.0 / rate)
            if t >= horizon_s:
                break
            out.append((round(t, 1), f"{mv}.c{len(out)}", mv, "car"))
    for mv in sorted(buses):
        h = 3600.0 / buses[mv]
        t = rng.uniform(0, h)
        while t < horizon_s:
            out.append((round(t, 1), f"{mv}.b{len(out)}", mv, "bus"))
            t += h
    return sorted(out)


def stop_positions(cfg, net, phase):
    """{stop: (lane_id, pos)}; stops inside a phase's work zone move to just after its end taper."""
    import csv
    coords = {}
    with open(ROOT / "data" / "lta" / "bus_movements.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            coords[r["from_stop"]] = (float(r["from_Longitude"]), float(r["from_Latitude"]))
            coords[r["to_stop"]] = (float(r["to_Longitude"]), float(r["to_Latitude"]))
    proj = lonlat_projector(cfg, net)
    out = {}
    for code, sc in cfg["bus_stops"].items():
        x, y = proj(*coords[code])
        pieces = piece_chain(net, sc["edge"])
        best = None
        offset = 0.0
        for e in pieces:
            lane = net.getEdge(e).getLane(0)
            pos, dist = lane.getClosestLanePosAndDist((x, y))
            if best is None or dist < best[2]:
                best = (e, pos, dist, offset + pos)
            offset += lane.getLength()
        abs_pos = best[3]
        if phase in cfg["phases"] and code in cfg["phases"][phase].get("bus_stops_affected", []):
            lay = ttm.layout(cfg["ttm_rules"], cfg["phases"][phase], cfg["site"]["speed_limit_kmh"],
                             cfg["site"]["lane_width_m"])
            abs_pos = lay["closed_to_m"] + lay["end_taper_m"] + 15.0
        out[code] = locate(net, pieces, abs_pos)
    return out


def lonlat_projector(cfg, net):
    """Affine lon/lat -> network x/y fitted on the OSM nodes kept in the network (area < 1 km, so the fit error
    is far below a lane width). Avoids a pyproj dependency."""
    osm = {n.get("id"): (float(n.get("lon")), float(n.get("lat")))
           for n in ET.parse(ROOT / cfg["site"]["osm_file"]).getroot().iter("node")}
    pts = [(osm[n.getID()], n.getCoord()) for n in net.getNodes() if n.getID() in osm]
    A = np.array([[lo, la, 1.0] for (lo, la), _ in pts])
    X = np.array([xy for _, xy in pts])
    coef, *_ = np.linalg.lstsq(A, X, rcond=None)
    return lambda lon, lat: tuple(np.array([lon, lat, 1.0]) @ coef)


def piece_chain(net, edge):
    ids = [e.getID() for e in net.getEdges() if e.getID() == edge or e.getID().startswith(edge + "@")]
    return sorted(ids, key=lambda e: 0.0 if e == edge else float(e.split("@")[1]))


def locate(net, pieces, abs_pos):
    for e in pieces:
        L = net.getEdge(e).getLane(0).getLength()
        if abs_pos <= L - 16:
            return f"{e}_0", max(16.0, abs_pos)
        abs_pos -= L
    raise ValueError("position beyond edge chain")


def write_inputs(cfg, net, run_dir, phase, window, deps):
    sim = cfg["simulation"]
    routes = ET.Element("routes")
    ET.SubElement(routes, "vType", id="car", vClass="passenger")
    ET.SubElement(routes, "vType", id="bus", vClass="bus")
    paths = {}
    for mv, (a, b, _) in MOVES.items():
        p, _ = net.getShortestPath(net.getEdge(ENTRY[a]), net.getEdge(EXIT[b]), vClass="passenger")
        if p is None:
            raise RuntimeError(f"no route for {mv}")
        paths[mv] = " ".join(e.getID() for e in p)
    stops = stop_positions(cfg, net, phase)
    add = ET.Element("additional")
    for code, (lane, pos) in stops.items():
        ET.SubElement(add, "busStop", id=code, lane=lane, startPos=f"{pos - 15:.1f}", endPos=f"{pos + 15:.1f}")
    t0, t1 = sim["warmup_s"], sim["warmup_s"] + sim["measure_s"]
    ET.SubElement(add, "edgeData", id="m", file="edge.xml", begin=str(t0), end=str(t1), excludeEmpty="true")
    for t, vid, mv, kind in deps:
        v = ET.SubElement(routes, "vehicle", id=vid, type=kind, depart=f"{t:.1f}", departLane="best",
                          departSpeed="max")
        ET.SubElement(v, "route", edges=paths[mv])
        if kind == "bus":
            for code in MOVES[mv][2]:
                ET.SubElement(v, "stop", busStop=code, duration=str(cfg["bus_dwell_s"]), parking="true")
    ET.ElementTree(routes).write(run_dir / "routes.rou.xml", encoding="utf-8")
    ET.ElementTree(add).write(run_dir / "add.xml", encoding="utf-8")


def run_one(task):
    """task: dict(phase, window, seed, q_sb, q_nb, factor, net_file, run_dir, keep_edge)."""
    import sumolib
    cfg = load_cfg()
    sim = cfg["simulation"]
    run_dir = Path(task["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    net = sumolib.net.readNet(task["net_file"])
    flows = movement_flows(cfg, task["q_sb"], task["q_nb"], wb_from_nb(cfg, task["q_nb"]), task["factor"])
    t0, t1 = sim["warmup_s"], sim["warmup_s"] + sim["measure_s"]
    deps = departures(flows, bus_rates(task["window"]), t1, task["seed"])
    write_inputs(cfg, net, run_dir, task["phase"], task["window"], deps)
    cmd = [sumo_bin("sumo"), "-n", str(Path(task["net_file"]).resolve()), "-r", "routes.rou.xml", "-a", "add.xml",
           "--seed", str(task["seed"]), "--step-length", str(sim["step_s"]), "--end", str(sim["end_cap_s"]),
           "--tripinfo-output", "trip.xml", "--tripinfo-output.write-unfinished", "true",
           "--fcd-output", "fcd.xml", "--fcd-output.attributes", "lane,pos,speed,type",
           "--stop-output", "stops.xml",
           "--statistic-output", "stats.xml",
           "--no-step-log", "true", "--no-warnings", "true"]
    p = subprocess.run(cmd, cwd=run_dir, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-2000:])
    intended = {vid: t for t, vid, _, _ in deps}
    trips = metrics.parse_tripinfo(run_dir / "trip.xml", intended)
    res = metrics.trip_summary(trips, t0, t1)
    res["not_inserted"] = len(intended) - len(trips)
    res["unfinished"] = sum(1 for t in trips if t["duration"] < 0)
    st = ET.parse(run_dir / "stats.xml").getroot().find("teleports")
    res["teleports"] = int(st.get("total")) if st is not None else 0
    lengths = {e.getID(): e.getLength() for e in net.getEdges()}
    lane_map = {ln.getID(): e.getID() for e in net.getEdges() for ln in e.getLanes()}
    entry_of = {}
    for t, vid, mv, _ in deps:
        entry_of.setdefault(ENTRY[MOVES[mv][0]], []).append((vid, t))
    qpaths = {name: expand(net, edges) for name, edges in cfg["queue_paths"].items()}
    parked = metrics.parse_stops(run_dir / "stops.xml")
    tb, reached = metrics.tailbacks(run_dir / "fcd.xml", parked, qpaths, lane_map, lengths, trips, entry_of,
                                    {e: net.getEdge(e).getLaneNumber() for e in ENTRY.values()},
                                    sim["vehicle_space_m"], sim["queue_gap_m"], t0, t1)
    for name in tb:
        res[f"tailback_{name}"] = tb[name]
        res[f"boundary_{name}"] = reached[name]
    res["speeds"] = link_speeds(cfg, net, run_dir / "edge.xml", task["phase"]) if task.get("keep_edge") else {}
    res.update({k: task[k] for k in ("phase", "window", "seed", "q_sb", "q_nb", "factor")})
    shutil.rmtree(run_dir, ignore_errors=True)
    return res


def expand(net, edges):
    """Replace each configured edge by its split pieces, keeping downstream -> upstream order."""
    out = []
    for e in edges:
        out.extend(reversed(piece_chain(net, e)))
    return out


def link_speeds(cfg, net, edge_file, phase):
    """Simulated speed on the two calibration links (stop to stop), length-weighted over the edges crossed."""
    speeds = {}
    for _, el in ET.iterparse(edge_file):
        if el.tag == "edge" and el.get("speed") is not None:
            speeds[el.get("id")] = float(el.get("speed")) * 3.6
    stops = stop_positions(cfg, net, phase)
    out = {}
    for name, (a, b, mv) in {"56019-53099": ("56019", "53099", "SB_T"), "53091-56011": ("53091", "56011", "NB_T")}.items():
        ea, pa = stops[a][0].rsplit("_", 1)[0], stops[a][1]
        eb, pb = stops[b][0].rsplit("_", 1)[0], stops[b][1]
        path, _ = net.getShortestPath(net.getEdge(ea), net.getEdge(eb), vClass="passenger")
        w, s = [], []
        for e in path:
            L = e.getLength()
            lo = pa if e.getID() == ea else 0.0
            hi = pb if e.getID() == eb else L
            w.append(max(0.0, hi - lo))
            s.append(speeds.get(e.getID()))
        out[name] = metrics.weighted_speed(s, w)
    return out
