"""Committed results must be reproducible from config + committed run tables, and the README must match them."""
import importlib.util
import json
import re
import shutil
from pathlib import Path

import pytest
import yaml

from roadworks import readme
from roadworks.network import ROOT, load_cfg

RES = ROOT / "results"
CFG = load_cfg()
# drive:\\Users (also JSON-escaped), drive:/Users, /c/Users, /Users and /home, written so that this file does not match
LOCAL_PATH = re.compile(r"(?:[A-Za-z]:[\\/]+|/[A-Za-z]/|(?<![\w.])/)U[s]ers[\\/]|(?<![\w.])/h[o]me/")


def load_analyse():
    spec = importlib.util.spec_from_file_location("analyse", ROOT / "scripts" / "analyse.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_results_regenerate_identically(tmp_path):
    an = load_analyse()
    for f in ("runs_scenarios.csv", "runs_sweep.csv", "calibration.json", "validation_speeds.json"):
        shutil.copy(RES / f, tmp_path / f)
    an.RES = tmp_path
    an.plan(CFG)
    an.traffic(CFG)
    an.assumptions(CFG)
    for f in ("ttm_layouts.json", "quantities.json", "schedule.json", "traffic_summary.json", "assumptions.json"):
        assert json.loads((tmp_path / f).read_text()) == json.loads((RES / f).read_text()), f


def test_paired_sample_sizes():
    t = json.loads((RES / "traffic_summary.json").read_text())
    assert t["seeds"] >= 20
    for w in ("am", "night"):
        for p in ("P1", "P2", "P3", "P4"):
            assert t[w][p]["car_delay_s"]["n"] == t["seeds"]


def test_calibrated_speeds_inside_the_speed_band():
    a = json.loads((RES / "assumptions.json").read_text())
    assert abs(a["sim_sb"] - a["target_sb"]) <= 5.0
    assert abs(a["sim_nb"] - a["target_nb"]) <= 5.0


def test_no_teleports_in_scenarios():
    t = json.loads((RES / "traffic_summary.json").read_text())
    assert all(t[w][p]["teleports"] == 0 for w in ("am", "night") for p in ("P1", "P2", "P3", "P4"))


def test_worded_conclusions_match_the_runs():
    """The README words these outcomes itself ("no run", "every run", "did not breach"), so pin them here."""
    t = json.loads((RES / "traffic_summary.json").read_text())
    assert all(t["night"][p]["share_over_trigger"] == 0 for p in ("P1", "P2", "P3", "P4"))
    sw = t["night_sweep"]
    assert sw["P1"]["first_breach_share"] == 1 and sw["P1"][f"{sw['P1']['highest_ok_fraction']:g}"]["share_over_trigger"] == 0
    for p in ("P2", "P3", "P4"):
        assert all(sw[p][f"{f:g}"]["share_over_trigger"] == 0 for f in CFG["demand"]["night_fraction_sweep"]), p
    assert t["sweep_unbreached"]["phases"] == ["P2", "P3", "P4"]
    acts = json.loads((RES / "schedule.json").read_text())["activities"]
    assert acts["C"]["ef"] <= acts["P1"]["es"]   # an earlier waiver for P1 would not lengthen the programme


def test_readme_is_rendered_from_results():
    tpl = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
    assert readme.render(tpl) == (ROOT / "README.md").read_text(encoding="utf-8")


def test_template_has_no_hand_typed_numbers():
    tpl = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
    assert readme.stray_digits(tpl) == []


def test_render_formats_and_lookup(tmp_path):
    (tmp_path / "r.json").write_text(json.dumps({"a": {"b": [1.234, 0.5]}}))
    out = readme.render("x {{r.json:a.b.0|.1f}} y {{r.json:a.b.1|pct}} [[6.11.2]]", tmp_path)
    assert out == "x 1.2 y 50% 6.11.2"
    with pytest.raises(KeyError):
        readme.render("{{r.json:a.c}}", tmp_path)
    assert readme.stray_digits("ok {{r.json:a}} [[3-5.3]] fine") == []
    assert len(readme.stray_digits("ok {{r.json:a}} [[3-5.3]] bad 7")) == 1


def test_ci_workflow_is_valid_and_pins_sumo():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text())
    steps = wf["jobs"]["test"]["steps"]
    assert any("pytest" in s.get("run", "") for s in steps)
    req = (ROOT / "requirements.txt").read_text()
    assert "eclipse-sumo==" in req and "sumolib==" in req
    assert all("==" in line for line in req.splitlines() if line.strip())


def test_committed_files_have_no_absolute_paths():
    bad = []
    for p in ROOT.rglob("*"):
        if any(part in (".git", ".venv", "build", "__pycache__", ".pytest_cache") for part in p.parts):
            continue
        if p.is_file() and p.suffix != ".pyc":
            text = p.read_text(encoding="utf-8", errors="ignore")
            if LOCAL_PATH.search(text):
                bad.append(str(p.relative_to(ROOT)))
    assert bad == []


def test_local_path_pattern_sees_every_spelling():
    u = "Users"
    for text in ("C:" + "\\" + u + "\\x", "C:" + "\\\\" + u + "\\\\x", "d:/" + u + "/x", "/c/" + u + "/x", "/" + "home/x"):
        assert LOCAL_PATH.search(text), text
    assert not LOCAL_PATH.search("https://example.org/users/x and results/home.json")
