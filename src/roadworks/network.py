"""Network build: OSM extract -> netconvert -> plain XML (connections fixed, work-zone splits) -> scenario networks.

All scenarios share one split geometry, so edge ids and lengths are identical in baseline and phase runs.
"""
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NETDIR = ROOT / "network"


def load_cfg():
    return yaml.safe_load((ROOT / "config" / "scheme.yaml").read_text(encoding="utf-8"))


def sumo_bin(name):
    import sumo
    exe = Path(sumo.SUMO_HOME) / "bin" / name
    for cand in (exe, exe.with_suffix(".exe")):
        if cand.exists():
            return str(cand)
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(name)
    return found


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stdout}\n{p.stderr}")
    return p


def closure_spans(cfg, lengths, rules_speed=None):
    """Closed-lane spans per phase: {phase: [(edge, start_pos, end_pos), ...]} in edge coordinates.

    Approach closures run upstream from the stop line over work area + longitudinal buffer; the merging taper
    upstream of that stays open so vehicles merge inside it. Exit closures start one taper length after the
    reference point and cover longitudinal buffer + work area.
    """
    from roadworks import ttm
    speed = rules_speed or cfg["site"]["speed_limit_kmh"]
    taper = ttm.lookup(cfg["ttm_rules"]["merging_taper_m"]["value"], speed)
    lb = ttm.lookup(cfg["ttm_rules"]["longitudinal_buffer_m"]["value"], speed)
    spans = {}
    for pid, ph in cfg["phases"].items():
        if ph.get("simulated", True) is False:
            continue
        path = cfg["paths"][ph["path"]]
        if ph["closure_from"] == "stop_line":
            remaining = ph["work_area_m"] + lb
            out = []
            for e in path:
                L = lengths[e]
                if remaining <= 0:
                    break
                start = max(0.0, L - remaining)
                out.append((e, start, L))
                remaining -= L - start
            if remaining > 1e-6:
                raise ValueError(f"{pid}: closure longer than path")
            spans[pid] = out
        else:
            e = path[0]
            start, end = taper, taper + lb + ph["work_area_m"]
            if end > lengths[e]:
                raise ValueError(f"{pid}: closure runs past edge {e}")
            spans[pid] = [(e, float(start), float(end))]
    return spans


def split_points(spans, lengths):
    pts = {}
    for segs in spans.values():
        for e, a, b in segs:
            for p in (a, b):
                if 0.5 < p < lengths[e] - 0.5:
                    pts.setdefault(e, set()).add(round(p, 1))
    pts = {e: sorted(v) for e, v in pts.items()}
    return pts


def piece_ids(edge, points):
    """Ids of the pieces of `edge` after splitting at `points` (upstream to downstream)."""
    return [edge] + [f"{edge}@{p:g}" for p in points]


def _netconvert_osm(cfg, osm_clean, out_net):
    b = cfg["site"]["boundary"]
    run([sumo_bin("netconvert"), "--osm-files", str(osm_clean), "--lefthand", "true",
         "--keep-edges.in-geo-boundary", ",".join(str(x) for x in b),
         "--geometry.remove", "--junctions.join", "--junctions.join-dist", "25",
         "--tls.guess-signals", "--tls.join", "--osm.turn-lanes", "--output.street-names",
         "--osm.sidewalks", "false", "--osm.bike-access", "false", "--remove-edges.isolated",
         "--no-turnarounds", "true", "-o", str(out_net)])


def _strip_bus_tags(src, dst):
    tree = ET.parse(src)
    drop = {"busway:left", "lanes:bus", "lanes:bus:conditional"}
    for w in tree.getroot().iter("way"):
        for t in list(w.findall("tag")):
            if t.get("k") in drop:
                w.remove(t)
    tree.write(dst, encoding="utf-8", xml_declaration=True)


def _fix_connections(cfg, con_file):
    tree = ET.parse(con_file)
    root = tree.getroot()
    drop = set(cfg["connections"]["replace_from"])
    for c in list(root.findall("connection")):
        if c.get("from") in drop:
            root.remove(c)
    for f, fl, t, tl in cfg["connections"]["add"]:
        ET.SubElement(root, "connection", {"from": f, "to": t, "fromLane": str(fl), "toLane": str(tl)})
    tree.write(con_file, encoding="utf-8", xml_declaration=True)


def _edge_lengths(net_file):
    import sumolib
    net = sumolib.net.readNet(str(net_file))
    return {e.getID(): e.getLength() for e in net.getEdges()}


def build_base(work):
    """Rebuild network/plain.* and network/base.net.xml from the committed OSM extract."""
    cfg = load_cfg()
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    _strip_bus_tags(ROOT / cfg["site"]["osm_file"], work / "clean.osm")
    _netconvert_osm(cfg, work / "clean.osm", work / "osm.net.xml")
    run([sumo_bin("netconvert"), "-s", str(work / "osm.net.xml"), "--plain-output-prefix", str(work / "p0")])
    _fix_connections(cfg, work / "p0.con.xml")
    lengths = _edge_lengths(work / "osm.net.xml")
    spans = closure_spans(cfg, lengths)
    pts = split_points(spans, lengths)
    for e, extra in cfg["site"].get("extra_splits", {}).items():
        pts[e] = sorted(set(pts.get(e, [])) | {float(x) for x in extra})
    tree = ET.parse(work / "p0.edg.xml")
    for e in tree.getroot().findall("edge"):
        for i, p in enumerate(pts.get(e.get("id"), [])):
            ids = piece_ids(e.get("id"), pts[e.get("id")])
            ET.SubElement(e, "split", {"pos": f"{p:g}", "idBefore": ids[i], "idAfter": ids[i + 1]})
    tree.write(work / "p0.edg.xml", encoding="utf-8", xml_declaration=True)
    con = ET.parse(work / "p0.con.xml")
    for c in con.getroot().findall("connection"):
        if c.get("from") in pts:   # outgoing connections now leave from the last (downstream) piece
            c.set("from", piece_ids(c.get("from"), pts[c.get("from")])[-1])
    con.write(work / "p0.con.xml", encoding="utf-8", xml_declaration=True)
    _plain_build(work / "p0", work / "split.net.xml", tll=False)
    NETDIR.mkdir(exist_ok=True)
    run([sumo_bin("netconvert"), "-s", str(work / "split.net.xml"), "--plain-output-prefix", str(NETDIR / "plain")])
    for suffix in (".netccfg",):
        (NETDIR / f"plain{suffix}").unlink(missing_ok=True)
    _plain_build(NETDIR / "plain", NETDIR / "base.net.xml", tll=True)
    for f in NETDIR.glob("*.xml"):   # drop netconvert's header comments (they hold local file paths)
        f.write_text(re.sub(r"<!--.*?-->\s*", "", f.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    return NETDIR / "base.net.xml"


def _plain_build(prefix, out, tll, edg=None):
    prefix = str(prefix)
    cmd = [sumo_bin("netconvert"), "--node-files", prefix + ".nod.xml", "--edge-files", str(edg or prefix + ".edg.xml"),
           "--connection-files", prefix + ".con.xml", "--type-files", prefix + ".typ.xml",
           "--lefthand", "true", "--no-turnarounds", "true", "--tls.default-type", "actuated",
           "--offset.disable-normalization", "true", "--output.street-names", "-o", str(out)]
    if tll:
        cmd[1:1] = ["--tllogic-files", prefix + ".tll.xml"]
    run(cmd)


def lane_overrides(cfg, phase, window, lengths, net):
    """{edge: {lane_index: allow}} for a scenario: AM bus lanes plus the phase's closed lane."""
    over = {}
    if window == "am":
        for e in cfg["site"]["bus_lane_edges"]:
            if e not in lengths:
                raise KeyError(f"bus-lane edge {e} not in network")
            over.setdefault(e, {})[0] = "bus"
    if phase != "baseline":
        ph = cfg["phases"][phase]
        spans = closure_spans(cfg, original_lengths(lengths))
        for e0, a, b in spans[phase]:
            for e in pieces_within(e0, a, b, lengths):
                n = net.getEdge(e).getLaneNumber()
                idx = n - 1 if ph["side"] == "offside" else 0
                over.setdefault(e, {})[idx] = "authority"
    return over


def original_lengths(lengths):
    out = {}
    for e, L in lengths.items():
        base = e.split("@")[0]
        out[base] = out.get(base, 0.0) + L
    return out


def pieces_within(edge, a, b, lengths):
    """Split pieces of `edge` lying inside [a, b] (coordinates of the unsplit edge).

    Piece ids carry their split position ("edge@80"), so the test uses those nominal positions; built piece
    lengths differ by a metre or so where junction shapes are trimmed.
    """
    starts = sorted((0.0 if e == edge else float(e.split("@")[1]), e)
                    for e in lengths if e == edge or e.startswith(edge + "@"))
    total = sum(lengths[e] for _, e in starts)
    out = []
    for k, (lo, e) in enumerate(starts):
        hi = starts[k + 1][0] if k + 1 < len(starts) else total
        if lo >= a - 1.0 and hi <= b + 1.0:
            out.append(e)
    if not out:
        raise ValueError(f"no piece of {edge} inside [{a}, {b}]")
    return out


def build_scenario(phase, window, out_net):
    """Write a scenario network (lane permissions only differ from the base)."""
    import sumolib
    cfg = load_cfg()
    net = sumolib.net.readNet(str(NETDIR / "base.net.xml"))
    lengths = {e.getID(): e.getLength() for e in net.getEdges()}
    over = lane_overrides(cfg, phase, window, lengths, net)
    tree = ET.parse(NETDIR / "plain.edg.xml")
    for e in tree.getroot().findall("edge"):
        for idx, allow in over.get(e.get("id"), {}).items():
            lane = next((ln for ln in e.findall("lane") if ln.get("index") == str(idx)), None)
            if lane is None:
                lane = ET.SubElement(e, "lane", {"index": str(idx)})
            lane.attrib.pop("disallow", None)
            lane.set("allow", allow)
    out_net = Path(out_net)
    out_net.parent.mkdir(parents=True, exist_ok=True)
    edg = out_net.with_suffix(".edg.xml")
    tree.write(edg, encoding="utf-8", xml_declaration=True)
    _plain_build(NETDIR / "plain", out_net, tll=True, edg=edg)
    return over
