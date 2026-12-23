"""End-to-end check that a phase network builds and simulates (needs the pinned eclipse-sumo wheel)."""
import csv
import json

import pytest

from roadworks import network, sim
from roadworks.network import ROOT, load_cfg

pytestmark = pytest.mark.sumo


def test_p1_night_runs_clean(tmp_path):
    netf = tmp_path / "p1.net.xml"
    over = network.build_scenario("P1", "night", netf)
    assert any("authority" in lanes.values() for lanes in over.values())
    cfg = load_cfg()
    r = sim.run_one(dict(phase="P1", window="night", seed=1, q_sb=1500, q_nb=1000, factor=0.3,
                         net_file=str(netf), run_dir=str(tmp_path / "run"), keep_edge=False))
    assert r["teleports"] == 0 and r["not_inserted"] == 0
    assert r["cars"] > 0 and r["buses"] > 0
    assert 0 <= r["car_delay_s"] < 120
    assert r["tailback_UTR SB"] < cfg["ttm_rules"]["tailback_trigger_m"]["value"]


@pytest.mark.parametrize("phase", ["baseline", "P1", "P4"])
def test_committed_night_row_is_reproduced(phase, tmp_path):
    """Seed 1 of the night window simulated again must give the committed row of results/runs_scenarios.csv."""
    with open(ROOT / "results" / "runs_scenarios.csv", encoding="utf-8") as f:
        (row,) = [r for r in csv.DictReader(f) if (r["phase"], r["window"], r["seed"]) == (phase, "night", "1")]
    cal = json.loads((ROOT / "results" / "calibration.json").read_text(encoding="utf-8"))
    netf = tmp_path / "n.net.xml"
    network.build_scenario(phase, "night", netf)
    r = sim.run_one(dict(phase=phase, window="night", seed=1, q_sb=cal["sb"]["calibrated_veh_h"],
                         q_nb=cal["nb"]["calibrated_veh_h"], factor=load_cfg()["demand"]["night_fraction"],
                         net_file=str(netf), run_dir=str(tmp_path / "run")))
    for k in ("cars", "buses", "car_delay_s", "bus_travel_time_s", "tailback_UTR SB", "tailback_UTR NB",
              "tailback_AMK1 WB"):
        assert r[k] == pytest.approx(float(row[k]), abs=0.002), k
