"""Single-user loopback HTTP application. No deployment, no external services."""

from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import base64, hashlib, hmac, json, secrets, tempfile, logging, sys, csv, zipfile
import pandas as pd
from auditflow.app.core import read_upload, analyse, risk, sample, MAX_BYTES
from auditflow.app.store import Store
from auditflow.app.exports import csv_bytes, workbook_bytes, pdf_bytes
from auditflow.app.real import load_real


def records(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso"))


class Workspace:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="auditflow4-")
        self.raw = None
        self.d = None
        self.store = None
        self.s = None
        self.token = secrets.token_urlsafe(32)

    def upload(self, body):
        raw = base64.b64decode(body["content"], validate=True)
        self.raw = read_upload(raw, body["kind"])
        self.digest = hashlib.sha256(raw).hexdigest()
        return {
            "columns": list(self.raw.columns),
            "preview": records(self.raw.head(5)),
            "rows": len(self.raw),
            "sha256": self.digest,
        }

    def install(self, d, f, m, c):
        if self.store:
            self.store.db.close()
        p = Path(self.tmp.name) / ("run-" + secrets.token_hex(8) + ".sqlite")
        self.store = Store(p)
        self.store.load(d, f)
        self.d, self.f, self.m, self.c = d, f, m, c
        self.s = None
        self.sc = None
        self.r = risk(d, self.risk_findings())
        return self.summary()

    def risk_findings(self):
        return self.f[self.f.targeted] if "targeted" in self.f else self.f

    def require(self):
        if self.d is None:
            raise ValueError("Run analysis first")

    def summary(self):
        self.require()
        d = self.d
        r = self.r
        f = self.f
        valid = d[~d.invalid]
        annual = valid.groupby("fiscal_year").amount_minor.agg(["size", "sum"]).reset_index()
        months = valid.groupby("month").amount_minor.agg(["size", "sum"]).reset_index()
        sup = (
            valid[valid.amount_minor.gt(0)]
            .groupby("supplier")
            .amount_minor.sum()
            .nlargest(10)
            .reset_index()
        )
        cat = valid.groupby("category").amount_minor.sum().nlargest(10).reset_index()
        return {
            "controls": self.c,
            "pairs": len(f),
            "high": int(r.priority.eq("High").sum()),
            "routes": r.priority.value_counts().to_dict(),
            "procedures": records(self.m[["test_id", "name", "status", "exceptions"]]),
            "annual": records(annual),
            "months": records(months),
            "suppliers": records(sup),
            "categories": records(cat),
            "capacity": int(r.capacity_selected.sum()),
            "overlap": r.indicators.value_counts().sort_index().to_dict(),
            "review_events": self.store.db.execute("SELECT count(*) FROM review").fetchone()[0],
        }

    def act(self, path, b):
        if path == "/upload":
            return self.upload(b)
        if path == "/run":
            if self.raw is None:
                raise ValueError("Upload first")
            return self.install(
                *analyse(
                    self.raw,
                    b["mapping"],
                    self.digest,
                    b["date_format"],
                    b.get("assume_gbp") is True,
                    float(b["threshold"]),
                    b.get("selected"),
                )
            )
        if path == "/baseline":
            return self.install(*load_real())
        self.require()
        if path == "/risk":
            args = dict(
                weights=b["weights"],
                materiality=float(b["materiality"]),
                priority=float(b["priority"]),
                capacity=int(b["capacity"]),
                escalation=float(b["escalation"]),
            )
            self.r = risk(self.d, self.risk_findings(), **args)
            s = self.summary()
            s["sensitivity"] = {
                str(x): int((self.r.score.ge(x) & self.r.indicators.gt(0)).sum())
                for x in [
                    max(1, args["priority"] - 10),
                    args["priority"],
                    min(100, args["priority"] + 10),
                ]
            }
            return s
        if path == "/sample":
            self.s, self.sc = sample(
                self.d, self.r, b["method"], int(b["n"]), int(b["seed"]), float(b["materiality"])
            )
            return {"controls": self.sc, "rows": records(self.s.head(100))}
        if path == "/search":
            q = str(b.get("query", ""))[:200]
            t = str(b.get("test", ""))
            a = self.f if not t else self.f[self.f.test_id.eq(t)]
            d = self.d[
                [
                    "transaction_id",
                    "supplier",
                    "publisher_transaction_no",
                    "amount_minor",
                    "source_line",
                ]
            ]
            a = a.merge(d, on="transaction_id").merge(
                self.r[["transaction_id", "score", "priority"]].rename(
                    columns={"priority": "configured_priority"}
                ),
                on="transaction_id",
            )
            if q:
                a = a[
                    a[["transaction_id", "supplier", "publisher_transaction_no", "finding_id"]]
                    .astype(str)
                    .apply(lambda x: x.str.contains(q, case=False, regex=False))
                    .any(axis=1)
                ]
            if b.get("high"):
                a = a[a.configured_priority.eq("High")]
            return {
                "count": len(a),
                "rows": records(
                    a.sort_values(["score", "finding_id"], ascending=[False, True]).head(100)
                ),
            }
        if path == "/detail":
            f = self.f[self.f.finding_id.eq(str(b["id"]))]
            if f.empty:
                raise ValueError("Unknown finding")
            tid = f.transaction_id.iloc[0]
            return {
                "finding": records(f)[0],
                "transaction": records(self.d[self.d.transaction_id.eq(tid)])[0],
                "risk": records(self.r[self.r.transaction_id.eq(tid)])[0],
                "history": self.store.history(str(b["id"])),
            }
        if path == "/review":
            return {
                "history": self.store.review(
                    str(b["id"]),
                    *[
                        b.get(k, "")
                        for k in [
                            "status",
                            "reviewer",
                            "notes",
                            "evidence_ref",
                            "resolution",
                            "approver",
                        ]
                    ],
                )
            }
        raise ValueError("Unknown operation")

    def download(self, kind):
        self.require()
        if kind == "exceptions.csv":
            return csv_bytes(self.f), "text/csv"
        if kind == "quarantine.csv":
            return csv_bytes(self.d[self.d.invalid]), "text/csv"
        if kind == "transactions.csv":
            return csv_bytes(self.d), "text/csv"
        if kind == "risk.csv":
            return csv_bytes(self.r), "text/csv"
        if kind == "sample.csv" and self.s is not None:
            return csv_bytes(self.s), "text/csv"
        if kind == "reviews.csv":
            return csv_bytes(
                pd.read_sql_query("SELECT * FROM review ORDER BY seq", self.store.db)
            ), "text/csv"
        if kind == "working-papers.xlsx":
            return workbook_bytes(
                self.c, self.m, self.r, self.s
            ), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if kind == "report.pdf":
            return pdf_bytes(self.c, self.m, self.r), "application/pdf"
        raise ValueError("Unknown download or no sample")


def make_server(port=8765):
    w = Workspace()

    class Handler(BaseHTTPRequestHandler):
        def permitted(self):
            return self.headers.get("Host") in (
                f"127.0.0.1:{self.server.server_port}",
                f"localhost:{self.server.server_port}",
            )

        def send(self, data, code=200, typ="application/json", name=None):
            if not isinstance(data, bytes):
                data = json.dumps(data, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
            if name:
                self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if not self.permitted():
                return self.send({"error": "Loopback only"}, 403)
            if self.path == "/":
                return self.send(
                    (
                        Path(__file__)
                        .with_name("ui.html")
                        .read_text()
                        .replace("__TOKEN__", w.token)
                    ).encode(),
                    typ="text/html; charset=utf-8",
                )
            self.send({"error": "Not found"}, 404)

        def do_POST(self):
            if not self.permitted() or not hmac.compare_digest(
                self.headers.get("X-AuditFlow-Token", ""), w.token
            ):
                return self.send({"error": "Forbidden"}, 403)
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{self.headers.get('Host')}":
                return self.send({"error": "Origin rejected"}, 403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n <= 0 or n > MAX_BYTES * 4 // 3 + 65536:
                    raise ValueError("Invalid request length")
                if self.headers.get("Content-Type") != "application/json":
                    raise ValueError("JSON required")
                b = json.loads(self.rfile.read(n))
                path = urlparse(self.path).path
                if path == "/download":
                    data, typ = w.download(b["name"])
                    return self.send(data, typ=typ, name=b["name"])
                self.send(w.act(path, b))
            except (
                ValueError,
                KeyError,
                TypeError,
                OverflowError,
                UnicodeError,
                FileNotFoundError,
                csv.Error,
                zipfile.BadZipFile,
            ) as e:
                self.send({"error": str(e)[:300]}, 400)
            except Exception:
                logging.exception("Operation failed")
                self.send({"error": "Operation failed; inspect local console"}, 500)

    server = HTTPServer(("127.0.0.1", port), Handler)
    server.workspace = w
    return server


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    server = make_server(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"AuditFlow V4: http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
