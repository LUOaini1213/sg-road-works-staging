"""Write results/tests.json with the number of collected tests (used in the README)."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=ROOT,
                     capture_output=True, text=True).stdout
n = int(re.search(r"(\d+) tests? collected", out).group(1))
(ROOT / "results" / "tests.json").write_text(json.dumps({"collected": n}) + "\n", encoding="utf-8")
print(n)
