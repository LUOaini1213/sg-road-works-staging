"""Temporary traffic management layout from the LTA Code of Practice values held in config/scheme.yaml."""
import math


def lookup(table, speed):
    """Exact-speed lookup; a speed missing from the code's table is an error, never interpolated."""
    t = {int(k): v for k, v in table.items()}
    if int(speed) not in t:
        raise KeyError(f"speed {speed} km/h not in table {sorted(t)}")
    return t[int(speed)]


def cones(length_m, spacing_m):
    """Cones along a line of given length at the given spacing, both ends included."""
    if length_m < 0 or spacing_m <= 0:
        raise ValueError("length must be >= 0 and spacing > 0")
    return int(math.floor(length_m / spacing_m + 1e-9)) + 1


def layout(rules, phase, speed_kmh, lane_width_m):
    """Longitudinal layout of one lane closure, distances in metres.

    Chainage 0 is the start of the merging taper; negative chainages are upstream (advance warning zone).
    """
    taper = lookup(rules["merging_taper_m"]["value"], speed_kmh)
    lb = lookup(rules["longitudinal_buffer_m"]["value"], speed_kmh)
    lat = lookup(rules["lateral_buffer_m"]["value"], speed_kmh)
    signs = lookup(rules["sign_distance_m"]["value"], speed_kmh)
    end_taper = max(lookup(rules["end_taper_m"]["value"], speed_kmh), rules["end_taper_min_m"]["value"],
                    10 * lane_width_m)   # Table 3-7: 1:10 or at least 30 m, whichever governs
    work = phase["work_area_m"]
    sp = rules["cone_spacing_m"]["value"]
    if sorted(signs, reverse=True) != list(signs):
        raise ValueError("sign distances must decrease from 1st to 3rd sign")
    end_of_work = taper + lb + work
    return {
        "taper_m": taper,
        "longitudinal_buffer_m": lb,
        "lateral_buffer_desirable_m": lat["desirable"],
        "lateral_buffer_absolute_m": lat["absolute"],
        "work_area_m": work,
        "end_taper_m": end_taper,
        "sign_chainage_m": [-s for s in signs],
        "closed_from_m": taper,
        "closed_to_m": end_of_work,
        "zone_length_m": signs[0] + end_of_work + end_taper,
        "cones": cones(taper, sp["taper"]) + cones(lb + work, sp["activity"]) + cones(end_taper, sp["taper"]),
    }
