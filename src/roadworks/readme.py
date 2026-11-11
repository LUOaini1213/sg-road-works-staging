"""README rendering: every number in README.md is a {{file:key.path|format}} placeholder filled from results/.

Literal text that must contain digits (clause numbers, dates, versions) is wrapped in [[...]] in the template.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER = re.compile(r"\{\{([^{}|:]+):([^{}|]+)(?:\|([^{}]*))?\}\}")
LITERAL = re.compile(r"\[\[(.*?)\]\]", re.S)


def lookup(obj, path):
    for part in path.split("."):
        if isinstance(obj, list):
            obj = obj[int(part)]
        elif part in obj:
            obj = obj[part]
        else:
            raise KeyError(f"{part} not found in path {path}")
    return obj


def fmt(value, spec):
    if spec in (None, ""):
        return str(value)
    if spec == "pct":
        return f"{100 * value:.0f}%"
    if spec == "signed1":
        return f"{value:+.1f}"
    if spec == "signed0":
        return f"{value:+.0f}"
    return format(value, spec)


def render(template, results_dir=None):
    results_dir = Path(results_dir or ROOT / "results")
    cache = {}

    def sub(m):
        name, path, spec = m.group(1).strip(), m.group(2).strip(), m.group(3)
        if name not in cache:
            cache[name] = json.loads((results_dir / name).read_text(encoding="utf-8"))
        return fmt(lookup(cache[name], path), spec)

    return LITERAL.sub(lambda m: m.group(1), PLACEHOLDER.sub(sub, template))


def stray_digits(template):
    """Digits in the template that are neither in a placeholder nor in a [[literal]]."""
    stripped = LITERAL.sub("", PLACEHOLDER.sub("", template))
    return re.findall(r"[^\n]{0,30}\d[^\n]{0,30}", stripped)
