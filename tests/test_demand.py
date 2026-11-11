import pytest

from roadworks import sim
from roadworks.network import load_cfg

CFG = load_cfg()


def test_same_seed_same_arrivals_different_seed_differs():
    flows = sim.movement_flows(CFG, 2000, 1200, 700)
    buses = sim.bus_rates("am")
    a = sim.departures(flows, buses, 1800, 7)
    assert a == sim.departures(flows, buses, 1800, 7)
    assert a != sim.departures(flows, buses, 1800, 8)


def test_flows_split_and_scale():
    f = sim.movement_flows(CFG, 2000, 1000, 600, factor=0.5)
    assert f["SB_T"] + f["SB_L"] == pytest.approx(1000)
    assert f["NB_T"] + f["NB_R"] == pytest.approx(500)
    assert f["WB_L"] + f["WB_R"] == pytest.approx(300)
    assert sim.wb_from_nb(CFG, 1000) == pytest.approx(600)


def test_bus_headways_follow_the_timetable_rate():
    buses = {"SB_T": 20.0}
    deps = [d for d in sim.departures({}, buses, 3600, 3) if d[3] == "bus"]
    assert len(deps) == 20
    gaps = [b[0] - a[0] for a, b in zip(deps, deps[1:])]
    assert all(g == pytest.approx(180, abs=0.2) for g in gaps)


def test_poisson_count_is_plausible():
    deps = sim.departures({"SB_T": 1800.0}, {}, 3600, 11)
    assert 1650 < len(deps) < 1950          # mean 1800, sd about 42
    assert all(0 <= d[0] < 3600 for d in deps)


def test_bus_movements_cover_all_six_turns():
    assert set(sim.bus_rates("am")) == set(sim.MOVES)
    assert all(v > 0 for v in sim.bus_rates("night").values())
