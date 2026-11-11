"""Phase / TTM configuration invariants checked on the committed base network (no SUMO binary needed)."""
import pytest
import sumolib

from roadworks import network, sim, ttm
from roadworks.network import NETDIR, load_cfg

CFG = load_cfg()
NET = sumolib.net.readNet(str(NETDIR / "base.net.xml"))
LENGTHS = {e.getID(): e.getLength() for e in NET.getEdges()}
SLIP_ROADS = {"20167938", "20168632"}
PHASES = [p for p, ph in CFG["phases"].items() if ph.get("simulated", True)]


@pytest.mark.parametrize("phase", PHASES)
def test_one_lane_closed_and_others_open(phase):
    over = network.lane_overrides(CFG, phase, "night", LENGTHS, NET)
    closed = {e: [i for i, a in lanes.items() if a == "authority"] for e, lanes in over.items()}
    assert closed, phase
    for e, idx in closed.items():
        assert len(idx) == 1, (phase, e)                       # WPS cl. 6.9.1: one lane width at a time
        assert NET.getEdge(e).getLaneNumber() >= 2, (phase, e)  # WPS cl. 6.9.2: never a full closure
        assert e.split("@")[0] not in SLIP_ROADS                # slip roads stay open


@pytest.mark.parametrize("phase", PHASES)
def test_closed_side_matches_config(phase):
    over = network.lane_overrides(CFG, phase, "night", LENGTHS, NET)
    side = CFG["phases"][phase]["side"]
    for e, lanes in over.items():
        (idx,) = [i for i, a in lanes.items() if a == "authority"]
        n = NET.getEdge(e).getLaneNumber()
        assert idx == (n - 1 if side == "offside" else 0)


@pytest.mark.parametrize("phase", PHASES)
def test_closed_length_is_buffer_plus_work_area(phase):
    ph = CFG["phases"][phase]
    lay = ttm.layout(CFG["ttm_rules"], ph, CFG["site"]["speed_limit_kmh"], CFG["site"]["lane_width_m"])
    over = network.lane_overrides(CFG, phase, "night", LENGTHS, NET)
    closed = sum(LENGTHS[e] for e in over)
    assert closed == pytest.approx(lay["closed_to_m"] - lay["closed_from_m"], abs=3.0)


def test_am_bus_lanes_and_night_has_none():
    am = network.lane_overrides(CFG, "baseline", "am", LENGTHS, NET)
    assert all(lanes == {0: "bus"} for lanes in am.values())
    assert set(am) == set(CFG["site"]["bus_lane_edges"])
    assert network.lane_overrides(CFG, "baseline", "night", LENGTHS, NET) == {}


def test_p4_closes_the_bus_lane_in_the_am_window():
    am = network.lane_overrides(CFG, "P4", "am", LENGTHS, NET)
    assert am["75122489@80"] == {0: "authority"}


@pytest.mark.parametrize("phase", ["P3", "P4"])
def test_affected_stops_move_beyond_the_end_taper(phase):
    base = sim.stop_positions(CFG, NET, "baseline")
    moved = sim.stop_positions(CFG, NET, phase)
    for code in CFG["phases"][phase]["bus_stops_affected"]:
        assert moved[code] != base[code]
        assert moved[code][0].startswith(CFG["bus_stops"][code]["edge"] + "@200")
    for code in set(base) - set(CFG["phases"][phase]["bus_stops_affected"]):
        assert moved[code] == base[code]


def test_signal_plan_never_shows_conflicting_greens():
    """SB through (links 2-4) must never be green with the AMK Ave 1 right turn (0-1) or a protected NB right."""
    tls = NET.getTLS(CFG["site"]["junction"])
    for prog in tls.getPrograms().values():
        for ph in prog.getPhases():
            s = ph.state
            sb = any(c in "Gg" for c in s[2:5])
            assert not (sb and any(c in "Gg" for c in s[0:2]))
            assert not (sb and any(c == "G" for c in s[8:10]))
