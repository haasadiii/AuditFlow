from __future__ import annotations
import sqlite3, datetime
import pandas as pd


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(
            """CREATE TABLE IF NOT EXISTS txn(id TEXT PRIMARY KEY, minor INTEGER, invalid INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS finding(id TEXT PRIMARY KEY, txn_id TEXT NOT NULL REFERENCES txn(id), procedure TEXT NOT NULL, evidence TEXT NOT NULL); CREATE TABLE IF NOT EXISTS review(seq INTEGER PRIMARY KEY AUTOINCREMENT, finding_id TEXT NOT NULL REFERENCES finding(id), status TEXT NOT NULL, reviewer TEXT NOT NULL, notes TEXT NOT NULL, evidence_ref TEXT NOT NULL, resolution TEXT NOT NULL, approver TEXT NOT NULL, timestamp TEXT NOT NULL); CREATE VIEW IF NOT EXISTS population AS SELECT count(*) AS rows,coalesce(sum(minor),0) AS signed_minor,sum(invalid) AS invalid_rows FROM txn;"""
        )

    def load(self, d, f):
        with self.db:
            self.db.executemany(
                "INSERT INTO txn VALUES(?,?,?)",
                (
                    (a, int(b) if pd.notna(b) else None, int(c))
                    for a, b, c in d[["transaction_id", "amount_minor", "invalid"]].itertuples(
                        index=False, name=None
                    )
                ),
            )
            self.db.executemany(
                "INSERT INTO finding VALUES(?,?,?,?)",
                f[["finding_id", "transaction_id", "test_id", "evidence"]].itertuples(
                    index=False, name=None
                ),
            )
        assert self.db.execute("SELECT rows,signed_minor FROM population").fetchone() == (
            len(d),
            int(d.amount_minor.sum()),
        )

    def history(self, fid):
        cur = self.db.execute(
            "SELECT status,reviewer,notes,evidence_ref,resolution,approver,timestamp FROM review WHERE finding_id=? ORDER BY seq",
            (fid,),
        )
        return [dict(zip([x[0] for x in cur.description], r)) for r in cur.fetchall()]

    def review(self, fid, status, reviewer, notes, evidence_ref="", resolution="", approver=""):
        if not self.db.execute("SELECT 1 FROM finding WHERE id=?", (fid,)).fetchone():
            raise ValueError("Unknown finding")
        if (
            not all(
                isinstance(s, str) and len(s) <= 2000
                for s in (status, reviewer, notes, evidence_ref, resolution, approver)
            )
            or not reviewer.strip()
            or not notes.strip()
        ):
            raise ValueError("Reviewer and notes required")
        history = self.history(fid)
        previous = history[-1]["status"] if history else "Open"
        trans = {
            "Open": {"Under Review", "Escalated"},
            "Under Review": {"Explained", "Escalated"},
            "Explained": {"Closed", "Under Review"},
            "Escalated": {"Under Review"},
            "Closed": {"Under Review"},
        }
        if status not in trans[previous]:
            raise ValueError(f"Invalid transition from {previous}")
        if status in ("Explained", "Closed") and (
            not evidence_ref.strip() or not resolution.strip()
        ):
            raise ValueError("Evidence reference and resolution required")
        if status == "Closed" and (
            not approver.strip() or approver.strip().casefold() == reviewer.strip().casefold()
        ):
            raise ValueError("Distinct named approver required; local demonstration only")
        with self.db:
            self.db.execute(
                "INSERT INTO review(finding_id,status,reviewer,notes,evidence_ref,resolution,approver,timestamp) VALUES(?,?,?,?,?,?,?,?)",
                (
                    fid,
                    status,
                    reviewer,
                    notes,
                    evidence_ref,
                    resolution,
                    approver,
                    datetime.datetime.now(datetime.timezone.utc).isoformat(),
                ),
            )
        return self.history(fid)
