"""Critical path method (activity-on-node, finish-to-start with lag)."""


def topo_order(acts):
    order, state = [], {}

    def visit(a):
        if state.get(a) == 1:
            raise ValueError(f"cycle at {a}")
        if state.get(a) == 2:
            return
        state[a] = 1
        for p in acts[a]["pred"]:
            if p not in acts:
                raise KeyError(f"unknown predecessor {p} of {a}")
            visit(p)
        state[a] = 2
        order.append(a)

    for a in acts:
        visit(a)
    return order


def schedule(acts):
    """acts: {id: {"dur": d, "pred": [...], "lag": l}} -> {id: es, ef, ls, lf, float, critical}, project length."""
    order = topo_order(acts)
    es, ef = {}, {}
    for a in order:
        es[a] = max((ef[p] + acts[a].get("lag", 0) for p in acts[a]["pred"]), default=0)
        ef[a] = es[a] + acts[a]["dur"]
    length = max(ef.values())
    succ = {a: [] for a in acts}
    for a in acts:
        for p in acts[a]["pred"]:
            succ[p].append(a)
    ls, lf = {}, {}
    for a in reversed(order):
        lf[a] = min((ls[s] - acts[s].get("lag", 0) for s in succ[a]), default=length)
        ls[a] = lf[a] - acts[a]["dur"]
    out = {a: {"es": es[a], "ef": ef[a], "ls": ls[a], "lf": lf[a], "float": ls[a] - es[a],
               "critical": ls[a] - es[a] == 0} for a in order}
    return out, length


def critical_path(res, acts):
    """One critical chain from a start activity to the project end, following zero-float links."""
    end = max((a for a in res if res[a]["critical"]), key=lambda a: res[a]["ef"])
    chain = [end]
    while True:
        cur = chain[-1]
        prev = [p for p in acts[cur]["pred"]
                if res[p]["critical"] and res[p]["ef"] + acts[cur].get("lag", 0) == res[cur]["es"]]
        if not prev:
            break
        chain.append(sorted(prev)[0])
    return list(reversed(chain))
