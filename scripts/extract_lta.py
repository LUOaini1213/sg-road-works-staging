"""Pull the few DataMall-derived rows this study needs from the public repo LUOaini1213/sg-bus-network-monitor.

Run once with network access; writes data/lta/*.csv and data/lta/provenance.json. CI never runs this.
The source files are derived from LTA DataMall (Traffic Speed Bands v4, Bus Services, Bus Routes, Bus Stops),
Singapore Open Data Licence v1.0.
"""
import csv
import hashlib
import io
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "LUOaini1213/sg-bus-network-monitor"
COMMIT = "afe1a35fc3b56e6cc36a5c9f71f5e9846de87b0c"   # main HEAD read on 2026-11-09
SPEED_LINKS = [("56019", "53099"), ("53091", "56011")]
BUS_LINKS = [("56019", "53099"), ("56019", "56261"), ("53091", "56011"), ("53091", "56261"),
             ("56269", "53099"), ("56269", "56011")]


def fetch(path):
    url = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}"
    with urllib.request.urlopen(url, timeout=60) as r:
        raw = r.read()
    return raw, hashlib.sha256(raw).hexdigest()


def main():
    out = ROOT / "data" / "lta"
    out.mkdir(parents=True, exist_ok=True)
    prov = {"repo": REPO, "commit": COMMIT, "files": {}}
    raw, sha = fetch("outputs/priority_screen.csv")
    prov["files"]["outputs/priority_screen.csv"] = sha
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    keep = ["from_stop", "to_stop", "link_km", "match_ratio", "v_peak", "v_ref", "mornings_observed"]
    with open(out / "speed_targets.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keep)
        w.writeheader()
        for r in rows:
            if (r["from_stop"], r["to_stop"]) in SPEED_LINKS:
                w.writerow({k: r[k] for k in keep})
    raw, sha = fetch("outputs/corridor_links.csv")
    prov["files"]["outputs/corridor_links.csv"] = sha
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    keep = ["from_stop", "to_stop", "service_list", "AM_Peak_bph", "PM_Offpeak_bph",
            "from_Latitude", "from_Longitude", "to_Latitude", "to_Longitude"]
    with open(out / "bus_movements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keep)
        w.writeheader()
        for r in rows:
            if (r["from_stop"], r["to_stop"]) in BUS_LINKS:
                w.writerow({k: r[k] for k in keep})
    (out / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
