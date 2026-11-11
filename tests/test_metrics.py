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
