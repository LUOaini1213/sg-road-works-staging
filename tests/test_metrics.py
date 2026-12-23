import math

import pytest

from roadworks import metrics, stats


def test_chain_stops_at_partly_filled_element():
    assert metrics.longest_chain([30, 0, 0], [100, 100, 100]) == (30, False)
    assert metrics.longest_chain([100, 40, 0], [100, 100, 100]) == (140, False)


def test_chain_reaches_boundary():
    L, reach = metrics.longest_chain([100, 100, 95], [100, 100, 100])
    assert L == 295 and reach


def test_chain_takes_longest_and_handles_upstream_queue():
    assert metrics.longest_chain([20, 0, 60], [100, 100, 100]) == (60, False)
    assert metrics.longest_chain([0, 0, 0], [10, 10, 10]) == (0.0, False)
    with pytest.raises(ValueError):
        metrics.longest_chain([1], [1, 2])


def test_lane_queue_ignores_a_vehicle_stopped_alone_in_mid_block():
    bus_at_bay = (22.6, 12.0, 0.0)
    assert metrics.lane_queue([bus_at_bay], 119.85, 20) == 0
    queue = [(119.0, 5.0, 0.0), (111.5, 5.0, 0.0)]
    assert metrics.lane_queue(queue + [bus_at_bay], 119.85, 20) == pytest.approx(119.85 - 106.5)


def test_lane_queue_runs_through_moving_vehicles_to_the_last_halted_one():
    vehs = [(95, 5.0, 8.0), (80, 5.0, 4.0), (70, 5.0, 0.0), (60, 5.0, 3.0)]
    assert metrics.lane_queue(vehs, 100, 20) == 35                 # to the rear of the halted car at 70 m
    assert metrics.lane_queue([(80, 5.0, 0.0)], 100, 20) == 25     # a gap equal to the limit still joins
    assert metrics.lane_queue([(79, 5.0, 0.0)], 100, 20) == 0
    assert metrics.lane_queue([(98, 5.0, 0.0), (91, 5.0, 0.0), (3, 5.0, 0.0)], 100, 100) == 100   # never past the lane


def _tailback(tmp_path, vehicles, parked):
    rows = "".join(f'<vehicle id="{i}" type="{k}" lane="e_0" pos="{p}" speed="{v}"/>' for i, k, p, v in vehicles)
    f = tmp_path / "fcd.xml"
    f.write_text(f'<fcd-export><timestep time="5.00">{rows}</timestep><timestep time="10.00"><vehicle id="late" '
                 'type="car" lane="e_0" pos="1.0" speed="0"/></timestep></fcd-export>')
    best, reached = metrics.tailbacks(f, parked, {"p": ["e"]}, {"e_0": "e"}, {"e": 100.0}, [], {}, {"e": 1}, 7.5, 20, 0, 10)
    assert not reached["p"]
    return best["p"]


def test_tailback_leaves_out_buses_at_stops(tmp_path):
    cars = [("c1", "car", 99.0, 0.0), ("c2", "car", 91.5, 0.0)]
    assert _tailback(tmp_path, cars, {}) == 13.5
    assert _tailback(tmp_path, [("b", "bus", 40.0, 0.0)], {}) == 0
    # parked in a bay right behind the queue: off the lane between start and end, on it afterwards
    bay = cars + [("b", "bus", 80.0, 0.0)]
    assert _tailback(tmp_path, bay, {"b": [(0.0, 9.0)]}) == 13.5
    assert _tailback(tmp_path, bay, {"b": [(0.0, 5.0)]}) == 32


def test_parse_stops(tmp_path):
    f = tmp_path / "stops.xml"
    f.write_text('<stops><stopinfo id="b" started="3.00" ended="23.00"/><stopinfo id="b" started="60" ended="80"/></stops>')
    assert metrics.parse_stops(f) == {"b": [(3.0, 23.0), (60.0, 80.0)]}


def test_backlog_and_speed():
    assert metrics.backlog_m(10, 2, 7.5) == 37.5
    with pytest.raises(ValueError):
        metrics.backlog_m(1, 0, 7.5)
    assert metrics.weighted_speed([30, 60], [100, 300]) == pytest.approx(52.5)
    assert metrics.weighted_speed([30, None], [100, 300]) == 30
    assert math.isnan(metrics.weighted_speed([None], [5]))


def test_trip_summary_window_and_arithmetic():
    trips = [
        {"vtype": "car", "intended": 10, "depart_delay": 2, "duration": 50, "time_loss": 8},
        {"vtype": "car", "intended": 20, "depart_delay": 0, "duration": 70, "time_loss": 20},
        {"vtype": "car", "intended": 5, "depart_delay": 0, "duration": 999, "time_loss": 999},
        {"vtype": "bus", "intended": 30, "depart_delay": 1, "duration": 100, "time_loss": 9},
    ]
    s = metrics.trip_summary(trips, 10, 3610)
    assert s["cars"] == 2 and s["buses"] == 1
    assert s["car_delay_s"] == 15
    assert s["car_delay_veh_h_per_h"] == pytest.approx(30 / 3600)
    assert s["car_travel_time_s"] == 61
    assert s["bus_travel_time_s"] == 101 and s["bus_delay_s"] == 10


def test_pairing_matches_seeds_not_order():
    base = [{"seed": 1, "x": 10}, {"seed": 2, "x": 20}]
    other = [{"seed": 2, "x": 25}, {"seed": 1, "x": 11}]
    assert stats.pair(base, other, "x") == [1, 5]


def test_pairing_rejects_missing_and_duplicate_seeds():
    with pytest.raises(ValueError):
        stats.pair([{"seed": 1, "x": 1}], [{"seed": 2, "x": 1}], "x")
    with pytest.raises(ValueError):
        stats.pair([{"seed": 1, "x": 1}, {"seed": 1, "x": 2}], [{"seed": 1, "x": 1}], "x")
    with pytest.raises(ValueError):
        stats.pair([{"seed": 1, "x": 1}], [{"seed": 1, "x": 1}, {"seed": 1, "x": 3}], "x")


def test_mean_ci():
    ci = stats.mean_ci([1.0, 2.0, 3.0, 4.0])
    assert ci["mean"] == 2.5 and ci["n"] == 4
    half = 3.182 * math.sqrt(5 / 3) / 2
    assert ci["hi"] == pytest.approx(2.5 + half) and ci["lo"] == pytest.approx(2.5 - half)
    assert stats.t975(19) == 2.093 and stats.t975(100) == 1.96
    with pytest.raises(ValueError):
        stats.mean_ci([1.0])


def test_separate_queues_are_not_joined():
    # a queue that does not fill its element must not chain into the next one
    assert metrics.longest_chain([30, 50, 0], [100, 100, 100]) == (50, False)


def test_pairing_rejects_partial_overlap():
    base = [{"seed": 1, "x": 1}, {"seed": 2, "x": 1}]
    with pytest.raises(ValueError):
        stats.pair(base, [{"seed": 1, "x": 2}], "x")
