"""End-to-end check that a phase network builds and simulates (needs the pinned eclipse-sumo wheel)."""
import pytest

from roadworks import network, sim
from roadworks.network import load_cfg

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
