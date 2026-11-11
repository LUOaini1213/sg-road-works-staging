"""Pure metric functions (unit-tested) used on SUMO outputs."""
import math
import xml.etree.ElementTree as ET


def longest_chain(queues, lengths, tol=7.5):
    """Longest contiguous queue along a path ordered downstream -> upstream.

    queues[i] is the queue (m) at the downstream end of element i. A queue continues into element i+1 only when
    it fills element i to within `tol`. Returns (length_m, reached_last) where reached_last says the chain filled
    the last (upstream boundary) element.
    """
    if len(queues) != len(lengths):
        raise ValueError("queues and lengths differ in size")
    best, best_reach = 0.0, False
    for i, q in enumerate(queues):
        if q <= 0:
            continue
        total, j = min(q, lengths[i]), i
        while total and queues[j] >= lengths[j] - tol and j + 1 < len(queues):
            j += 1
            total += min(queues[j], lengths[j])
            if queues[j] <= 0:
                break
        reach = j == len(queues) - 1 and queues[j] >= lengths[j] - tol
        if total > best:
            best, best_reach = total, reach
    return best, best_reach


def backlog_m(n_waiting, lanes, space_m):
    """Queue length represented by vehicles waiting to enter at the model boundary."""
    if lanes <= 0:
        raise ValueError("lanes must be positive")
    return n_waiting * space_m / lanes


def weighted_speed(speeds, weights):
    """Length-weighted mean speed, the same aggregation as the speed-band screen (band speed x segment length)."""
    pairs = [(s, w) for s, w in zip(speeds, weights) if w > 0 and s is not None and s > 0]
    if not pairs:
        return float("nan")
    return sum(s * w for s, w in pairs) / sum(w for _, w in pairs)


def trip_summary(trips, t0, t1):
    """Delay and travel-time summary for trips whose intended departure lies in [t0, t1).

    Each trip is a dict with keys vtype, intended, depart_delay, duration, time_loss.
    Delay = time loss on the network + waiting time before insertion.
    """
    cars = [t for t in trips if t0 <= t["intended"] < t1 and t["vtype"] != "bus"]
    buses = [t for t in trips if t0 <= t["intended"] < t1 and t["vtype"] == "bus"]
    hours = (t1 - t0) / 3600.0
    car_delay = [t["time_loss"] + t["depart_delay"] for t in cars]
    bus_tt = [t["duration"] + t["depart_delay"] for t in buses]
    bus_delay = [t["time_loss"] + t["depart_delay"] for t in buses]
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    return {
        "cars": len(cars),
        "car_delay_s": mean(car_delay),
        "car_delay_veh_h_per_h": sum(car_delay) / 3600.0 / hours,
        "car_travel_time_s": mean([t["duration"] + t["depart_delay"] for t in cars]),
        "buses": len(buses),
        "bus_travel_time_s": mean(bus_tt),
        "bus_delay_s": mean(bus_delay),
    }


def parse_tripinfo(path, intended):
    trips = []
    for _, el in ET.iterparse(path):
        if el.tag == "tripinfo":
            vid = el.get("id")
            trips.append({
                "id": vid, "vtype": "bus" if el.get("vType") == "bus" else "car",
                "intended": intended[vid], "depart_delay": float(el.get("departDelay")),
                "duration": float(el.get("duration")), "time_loss": float(el.get("timeLoss")),
                "depart": float(el.get("depart")),
            })
            el.clear()
    return trips


def tailbacks(queue_file, paths, lane_map, lengths, trips, intended_by_entry, entry_lanes, space_m, t0, t1):
    """Maximum tailback (m) per queue path over [t0, t1), including the boundary backlog when the queue is full."""
    depart_actual = {t["id"]: t["depart"] for t in trips}
    best = {name: 0.0 for name in paths}
    reached = {name: False for name in paths}
    for _, el in ET.iterparse(queue_file):
        if el.tag != "data":
            continue
        t = float(el.get("timestep"))
        if t0 <= t < t1:
            q = {}
            for ln in el.iter("lane"):
                e = lane_map.get(ln.get("id"))
                if e:
                    q[e] = max(q.get(e, 0.0), float(ln.get("queueing_length")))
            for name, edges in paths.items():
                L, reach = longest_chain([q.get(e, 0.0) for e in edges], [lengths[e] for e in edges])
                if reach:
                    entry = edges[-1]
                    waiting = sum(1 for vid, ti in intended_by_entry.get(entry, [])
                                  if ti <= t and depart_actual.get(vid, math.inf) > t)
                    L += backlog_m(waiting, entry_lanes[entry], space_m)
                    reached[name] = True
                best[name] = max(best[name], L)
        el.clear()
    return best, reached
