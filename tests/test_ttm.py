import pytest

from roadworks import ttm
from roadworks.network import load_cfg

CFG = load_cfg()
RULES = CFG["ttm_rules"]


def test_lookup_exact_and_missing():
    assert ttm.lookup(RULES["merging_taper_m"]["value"], 60) == 80
    with pytest.raises(KeyError):
        ttm.lookup(RULES["merging_taper_m"]["value"], 65)


def test_official_values_at_60_kmh():
    # Values read from the April 2026 COP: Tables 3-3, 3-1, 3-2, 3-6 and App. II Table 18
    lay = ttm.layout(RULES, {"work_area_m": 30}, 60, 3.5)
    assert lay["taper_m"] == 80 and lay["longitudinal_buffer_m"] == 20
    assert (lay["lateral_buffer_desirable_m"], lay["lateral_buffer_absolute_m"]) == (0.5, 0.3)
    assert lay["sign_chainage_m"] == [-320, -240, -160]
    assert lay["end_taper_m"] == 40
    assert lay["closed_from_m"] == 80 and lay["closed_to_m"] == 130
    assert lay["zone_length_m"] == 320 + 130 + 40


def test_end_taper_takes_the_governing_rule():
    rules = dict(RULES, end_taper_m={"value": {60: 20}})
    assert ttm.layout(rules, {"work_area_m": 10}, 60, 3.5)["end_taper_m"] == 35   # 1:10 of 3.5 m
    assert ttm.layout(rules, {"work_area_m": 10}, 60, 2.0)["end_taper_m"] == 30   # minimum 30 m


def test_cone_count():
    assert ttm.cones(80, 3) == 27
    assert ttm.cones(0, 6) == 1
    assert ttm.cones(12, 6) == 3
    with pytest.raises(ValueError):
        ttm.cones(10, 0)
    with pytest.raises(ValueError):
        ttm.cones(-1, 3)
    lay = ttm.layout(RULES, {"work_area_m": 30}, 60, 3.5)
    assert lay["cones"] == ttm.cones(80, 3) + ttm.cones(50, 6) + ttm.cones(40, 3)


def test_sign_order_checked():
    rules = dict(RULES, sign_distance_m={"value": {60: [160, 240, 320]}})
    with pytest.raises(ValueError):
        ttm.layout(rules, {"work_area_m": 30}, 60, 3.5)


def test_every_rule_cites_a_clause_and_page():
    for name, rule in RULES.items():
        assert rule.get("ref"), name
        assert "(p" in rule["ref"] or "pdf" in rule["ref"], name
        assert any(doc in rule["ref"] for doc in ("TTC", "WPS")), name


def test_missing_speed_message_names_the_table():
    with pytest.raises(KeyError, match="not in table"):
        ttm.lookup({60: 1}, 50)
