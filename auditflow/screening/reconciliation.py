"""Reference-indexed, conservative matching; capped candidate groups, full allocation."""

from collections import defaultdict, Counter
from itertools import combinations
import pandas as pd


def reconcile(bank, gl, days=2, tolerance=1, max_group=40, max_timing_days=30):
    if days < 0 or tolerance < 0 or max_group < 2:
        raise ValueError("Invalid configuration")

    def prepare(frame):
        x = frame.copy()
        x["id"] = x.id.astype(str)
        x["date"] = pd.to_datetime(x.date, format="%Y-%m-%d", errors="raise")
        x["reference"] = x.reference.fillna("").astype(str).str.strip()
        if (
            frame.id.isna().any()
            or x.id.duplicated().any()
            or x.id.str.contains(r"\|").any()
            or x.id.str.strip().eq("").any()
            or x.date.isna().any()
            or x.minor.isna().any()
            or not pd.api.types.is_integer_dtype(x.minor)
        ):
            raise ValueError("Invalid reconciliation fields")
        return {r.id: r for r in x.sort_values("id").itertuples()}

    b, g = prepare(bank), prepare(gl)
    out = []
    blocked_b = set()
    blocked_g = set()
    notes_b = defaultdict(set)
    notes_g = defaultdict(set)

    def add(bi, gi, kind, note):
        bv = sum(b[i].minor for i in bi)
        gv = sum(g[i].minor for i in gi)
        ref = "|".join(sorted({b[i].reference for i in bi} | {g[i].reference for i in gi}))
        out.append(
            dict(
                match_type=kind,
                bank_ids="|".join(bi),
                gl_ids="|".join(gi),
                bank_minor=bv,
                gl_minor=gv,
                difference_minor=bv - gv,
                reference=ref,
                bank_dates="|".join(str(b[i].date.date()) for i in bi),
                gl_dates="|".join(str(g[i].date.date()) for i in gi),
                evidence=note,
                review_status="Open" if kind != "Exact" else "Matched candidate",
            )
        )
        for i in bi:
            del b[i]
        for i in gi:
            del g[i]

    def index(rows, key, blocked):
        z = defaultdict(list)
        for i, r in rows.items():
            if r.reference and i not in blocked:
                z[key(r)].append(i)
        return z

    def block(bi, gi, note):
        blocked_b.update(bi)
        blocked_g.update(gi)
        for i in bi:
            notes_b[i].add(note)
        for j in gi:
            notes_g[j].add(note)

    key = lambda r: (r.reference, r.date, r.minor)
    bx, gx = index(b, key, blocked_b), index(g, key, blocked_g)
    for k in sorted(bx.keys() & gx.keys()):
        bi, gi = bx[k], gx[k]
        if len(bi) == len(gi) == 1:
            add(bi, gi, "Exact", "Unique exact reference, date and signed amount")
        else:
            block(bi, gi, "Ambiguous exact bucket")

    def groups():
        return index(b, lambda r: r.reference, blocked_b), index(
            g, lambda r: r.reference, blocked_g
        )

    for kind in ["Tolerance", "Reference timing"]:
        bx, gx = groups()
        pairs = []
        for ref in sorted(bx.keys() & gx.keys()):
            bi, gi = bx[ref], gx[ref]
            if max(len(bi), len(gi)) > max_group:
                block(bi, gi, "Reference group exceeds cap")
                continue
            for i in bi:
                for j in gi:
                    a, z = b[i], g[j]
                    gap = abs((a.date - z.date).days)
                    diff = abs(a.minor - z.minor)
                    if (
                        kind == "Tolerance"
                        and gap <= days
                        and diff <= tolerance
                        and a.minor * z.minor > 0
                    ) or (kind == "Reference timing" and gap <= max_timing_days and diff == 0):
                        pairs.append((i, j))
        cb = Counter(i for i, j in pairs)
        cg = Counter(j for i, j in pairs)
        for i, j in pairs:
            if cb[i] == cg[j] == 1:
                add([i], [j], kind, "Unique candidate in both directions")
            else:
                block([i], [j], "Ambiguous " + kind)
    bx, gx = groups()
    cand = []
    for ref in sorted(bx.keys() & gx.keys()):
        bi, gi = bx[ref], gx[ref]
        for reverse in (False, True):
            left, right = (g, b) if reverse else (b, g)
            li, ri = (gi, bi) if reverse else (bi, gi)
            if max(len(li), len(ri)) > max_group:
                continue
            for i in li:
                a = left[i]
                pool = [
                    j
                    for j in ri
                    if a.minor * right[j].minor > 0 and abs((a.date - right[j].date).days) <= days
                ]
                for js in combinations(pool, 2):
                    if sum(right[j].minor for j in js) == a.minor:
                        cand.append(
                            (tuple(js), (i,), "Many-to-one")
                            if reverse
                            else ((i,), tuple(js), "One-to-many")
                        )
    bc = Counter(i for bi, gi, k in cand for i in bi)
    gc = Counter(j for bi, gi, k in cand for j in gi)
    for bi, gi, k in cand:
        if all(bc[i] == 1 for i in bi) and all(gc[j] == 1 for j in gi):
            add(bi, gi, k, "Unique same-sign two-line exact sum, reference and date window")
        else:
            block(bi, gi, "Ambiguous split")
    for i, a in list(b.items()):
        add(
            [i],
            [],
            "Bank charge candidate" if a.reference == "FEE" else "Unmatched bank",
            "; ".join(sorted(notes_b[i])) or "No unique candidate",
        )
    for j, z in list(g.items()):
        add(
            [],
            [j],
            "Outstanding candidate" if z.reference == "OUT" else "Unmatched GL",
            "; ".join(sorted(notes_g[j])) or "No unique candidate",
        )
    r = pd.DataFrame(
        out,
        columns=[
            "match_type",
            "bank_ids",
            "gl_ids",
            "bank_minor",
            "gl_minor",
            "difference_minor",
            "reference",
            "bank_dates",
            "gl_dates",
            "evidence",
            "review_status",
        ],
    )
    for c, frame in [("bank_ids", bank), ("gl_ids", gl)]:
        assert Counter(i for s in r[c] for i in s.split("|") if i) == Counter(frame.id.astype(str))
    assert r.bank_minor.sum() == bank.minor.sum() and r.gl_minor.sum() == gl.minor.sum()
    return r
