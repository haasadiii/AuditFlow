"""Synthetic reconciliation; signed cents, unique IDs, deterministic unique candidates."""

from itertools import combinations
import pandas as pd


def fixtures():
    b = [
        ("B1", "2025-04-01", 10000, "A"),
        ("B2", "2025-04-02", 20001, "B"),
        ("B3", "2025-04-06", 30000, "C"),
        ("B4", "2025-04-08", 50000, "D"),
        ("B5", "2025-04-10", 2000, "E"),
        ("B6", "2025-04-10", 3000, "E"),
        ("B7", "2025-04-12", -500, "FEE"),
        ("B8", "2025-04-13", -7500, "X"),
    ]
    g = [
        ("G1", "2025-04-01", 10000, "A"),
        ("G2", "2025-04-03", 20000, "B"),
        ("G3", "2025-04-01", 30000, "C"),
        ("G4", "2025-04-08", 20000, "D"),
        ("G5", "2025-04-08", 30000, "D"),
        ("G6", "2025-04-10", 5000, "E"),
        ("G7", "2025-04-30", -12000, "OUT"),
        ("G8", "2025-04-30", -12000, "OUT"),
    ]
    return tuple(pd.DataFrame(x, columns=["id", "date", "minor", "reference"]) for x in (b, g))


def reconcile(bank, gl, days=2, tolerance=1):
    for frame in (bank, gl):
        if frame.id.duplicated().any():
            raise ValueError("Nonunique reconciliation IDs")
    b = {r.id: r for r in bank.sort_values("id").itertuples()}
    g = {r.id: r for r in gl.sort_values("id").itertuples()}
    out = []

    def delta(a, z):
        return abs((pd.Timestamp(a.date) - pd.Timestamp(z.date)).days)

    def add(bids, gids, kind):
        bv = sum(b[i].minor for i in bids)
        gv = sum(g[i].minor for i in gids)
        out.append(
            dict(
                match_type=kind,
                bank_ids="|".join(bids),
                gl_ids="|".join(gids),
                bank_minor=bv,
                gl_minor=gv,
                difference_minor=bv - gv,
            )
        )
        [b.pop(i) for i in bids]
        [g.pop(i) for i in gids]

    for kind, predicate in [
        (
            "Exact",
            lambda a, z: a.minor == z.minor and delta(a, z) == 0 and a.reference == z.reference,
        ),
        (
            "Tolerance",
            lambda a, z: (
                abs(a.minor - z.minor) <= tolerance
                and delta(a, z) <= days
                and a.reference == z.reference
            ),
        ),
        (
            "Reference timing",
            lambda a, z: a.reference == z.reference and bool(a.reference) and a.minor == z.minor,
        ),
    ]:
        pairs = [(i, j) for i, a in b.items() for j, z in g.items() if predicate(a, z)]
        for i, j in pairs:
            if sum(x == i for x, y in pairs) == 1 and sum(y == j for x, y in pairs) == 1:
                add([i], [j], kind)
    for reverse in [False, True]:
        left, right = (g, b) if reverse else (b, g)
        candidates = []
        for i, a in left.items():
            pool = [
                j
                for j, z in right.items()
                if a.reference
                and a.reference == z.reference
                and delta(a, z) <= days
                and a.minor * z.minor > 0
            ]
            for js in combinations(pool, 2):
                if sum(right[j].minor for j in js) == a.minor:
                    candidates.append((i, js))
        for i, js in candidates:
            if sum(x == i for x, y in candidates) == 1 and all(
                sum(j in y for x, y in candidates) == 1 for j in js
            ):
                add(list(js), [i], "Many-to-one") if reverse else add([i], list(js), "One-to-many")
    for i, a in list(b.items()):
        add([i], [], "Bank charge candidate" if a.reference == "FEE" else "Unmatched bank")
    for j, z in list(g.items()):
        add([], [j], "Outstanding candidate" if z.reference == "OUT" else "Unmatched GL")
    result = pd.DataFrame(out)
    assert result.bank_minor.sum() == bank.minor.sum() and result.gl_minor.sum() == gl.minor.sum()
    return result
