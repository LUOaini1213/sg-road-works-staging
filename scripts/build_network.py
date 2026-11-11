"""Rebuild network/ (plain XML + base.net.xml) from data/osm/utr_amk1.osm."""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from roadworks import network  # noqa: E402

work = ROOT / "build" / "base"
print(network.build_base(work))
shutil.rmtree(work, ignore_errors=True)
