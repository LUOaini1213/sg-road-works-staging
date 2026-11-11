"""Paired-seed comparison: each phase run is compared with the baseline run that used the same seed."""
import math

# Two-sided 95% Student t critical values, df = 1..30 (standard table values)
T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
        2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048,
        2.045, 2.042]


def t975(df):
    if df < 1:
        raise ValueError("need at least two pairs")
    return T975[df - 1] if df <= len(T975) else 1.96


def pair(base, other, key):
    """Differences other - base matched by seed. base/other: lists of run dicts with 'seed' and `key`."""
    b = {}
    for r in base:
        if r["seed"] in b:
            raise ValueError(f"duplicate baseline seed {r['seed']}")
        b[r["seed"]] = r[key]
    o = {}
    for r in other:
        if r["seed"] in o:
            raise ValueError(f"duplicate scenario seed {r['seed']}")
        o[r["seed"]] = r[key]
    if set(b) != set(o):
        raise ValueError(f"unpaired seeds: {sorted(set(b) ^ set(o))}")
    return [o[s] - b[s] for s in sorted(b)]


def mean_ci(xs):
    n = len(xs)
    m = sum(xs) / n
    if n < 2:
        raise ValueError("need at least two values")
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    h = t975(n - 1) * sd / math.sqrt(n)
    return {"mean": m, "lo": m - h, "hi": m + h, "n": n}
