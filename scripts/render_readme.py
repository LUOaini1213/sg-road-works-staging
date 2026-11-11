"""Fill README.md from docs/README.template.md and results/ (see src/roadworks/readme.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from roadworks import readme  # noqa: E402

tpl = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
stray = readme.stray_digits(tpl)
if stray:
    sys.exit("hand-typed numbers in the template:\n" + "\n".join(stray))
(ROOT / "README.md").write_text(readme.render(tpl), encoding="utf-8", newline="\n")
