import pytest

from roadworks import cpm


def acts(**kw):
    return {k: {"dur": v[0], "pred": v[1], "lag": v[2] if len(v) > 2 else 0} for k, v in kw.items()}


def test_textbook_network():
    a = acts(A=(3, []), B=(2, ["A"]), C=(4, ["A"]), D=(2, ["B", "C"]), E=(1, ["B"]))
    res, length = cpm.schedule(a)
    assert length == 9
    assert (res["C"]["es"], res["C"]["ef"]) == (3, 7)
    assert res["B"]["float"] == 2 and res["E"]["float"] == 3
    assert res["E"]["lf"] == 9 and res["E"]["ls"] == 8
    assert [k for k in res if res[k]["critical"]] == ["A", "C", "D"]
    assert cpm.critical_path(res, a) == ["A", "C", "D"]


def test_lag_shifts_successor():
    a = acts(A=(2, []), B=(1, ["A"], 3))
    res, length = cpm.schedule(a)
    assert res["B"]["es"] == 5 and length == 6
    assert res["A"]["float"] == 0 and res["A"]["lf"] == 2


def test_cycle_and_unknown_predecessor():
    with pytest.raises(ValueError):
        cpm.schedule(acts(A=(1, ["B"]), B=(1, ["A"])))
    with pytest.raises(KeyError):
        cpm.schedule(acts(A=(1, ["Z"])))


def test_parallel_end_activities():
    a = acts(A=(2, []), B=(5, []), C=(1, ["A"]))
    res, length = cpm.schedule(a)
    assert length == 5
    assert res["C"]["float"] == 2 and res["B"]["critical"] and not res["A"]["critical"]


def test_float_of_one_is_not_critical():
    a = acts(A=(2, []), B=(1, []), C=(1, ["A", "B"]))
    res, _ = cpm.schedule(a)
    assert res["B"]["float"] == 1 and not res["B"]["critical"]
