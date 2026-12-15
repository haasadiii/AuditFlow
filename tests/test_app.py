import io, hashlib, json, threading, urllib.request, urllib.error, sqlite3
import pandas as pd
import pytest
from auditflow.app.core import (
    read_upload,
    analyse,
    mapped,
    risk,
    sample,
    minor,
    ROOT,
)
from auditflow.app.store import Store
from auditflow.app.server import make_server
from auditflow.app.exports import workbook_bytes, pdf_bytes, csv_bytes
from real_data import app_outputs

B = b"supplier,date,amount,category,reference,currency\nAcme,2025-01-01,5000,A,R1,GBP\nAcme,2025-01-01,5000,A,R2,GBP\nOther,2025-01-02,-30,B,R3,GBP\nOther,2025-01-03,1.001,B,R4,GBP\nOther,2025-99-01,50,B,R5,GBP\nOther,2025-01-03,10,B,R6,EUR\n"
MAP = {x: x for x in ["supplier", "date", "amount", "category", "reference", "currency"]}


@pytest.fixture(scope="module")
def run():
    return analyse(read_upload(B, "csv"), MAP, hashlib.sha256(B).hexdigest())


def test_quarantine_and_pence(run):
    d, f, m, c = run
    assert (
        len(d) == 6
        and c["quarantined_rows"] == 3
        and c["processed_gbp_minor"] == 1002000
        and c["quarantined_parseable_gbp_minor"] == 5000
    )
    assert len(f[f.test_id.eq("T09")]) == 3


def test_duplicate(run):
    d, f, m, c = run
    assert len(f[f.test_id.eq("T02")]) == 2 and f.finding_id.is_unique


def test_unavailable_fields():
    raw = read_upload(B, "csv")
    d, f, m, c = analyse(raw, {k: k for k in ["supplier", "date", "amount"]}, "x", assume_gbp=True)
    assert "category" in c["unavailable_fields"]
    assert not f.test_id.isin(["T01", "T12", "T13", "A01", "A03"]).any()
    assert m.set_index("test_id").loc["T11", "status"] == "Insufficient data"


@pytest.mark.parametrize("bad", [b"", b"a,a\n1,2", b"a,b\n1", b'a,b\n"oops,2', b"a,b\n"])
def test_malformed(bad):
    with pytest.raises((ValueError, __import__("csv").Error)):
        read_upload(bad, "csv")


def test_missing_mapping():
    with pytest.raises(ValueError):
        mapped(read_upload(B, "csv"), {"amount": "amount"}, "x")
    with pytest.raises(ValueError):
        mapped(read_upload(B, "csv"), {k: k for k in ["supplier", "date", "amount"]}, "x")


@pytest.mark.parametrize(
    "v,expected",
    [("1.01", 101), ("-1.01", -101), ("0", 0), ("1.001", None), ("NaN", None), ("Infinity", None)],
)
def test_minor(v, expected):
    assert minor(v) == expected


def test_xlsx():
    from openpyxl import Workbook

    w = Workbook()
    s = w.active
    s.append(["supplier", "date", "amount"])
    s.append(["X", "2025-01-01", 5])
    o = io.BytesIO()
    w.save(o)
    assert read_upload(o.getvalue(), "xlsx").iloc[0].amount == "5"
    s["C2"] = "=1+2"
    o = io.BytesIO()
    w.save(o)
    with pytest.raises(ValueError):
        read_upload(o.getvalue(), "xlsx")


def test_risk(run):
    d, f, m, c = run
    r = risk(d, f, capacity=2)
    assert r.capacity_selected.sum() == 2 and r.score.between(0, 100).all() and len(r) == len(d)
    with pytest.raises(ValueError):
        risk(d, f, weights={})


@pytest.mark.parametrize("method", ["random", "stratified", "high-value", "risk"])
def test_sampling(run, method):
    d, f, m, c = run
    r = risk(d, f)
    a, x = sample(d, r, method, 2, 42)
    b, y = sample(d, r, method, 2, 42)
    assert (
        a.equals(b)
        and a.transaction_id.is_unique
        and x["selected_rows"] == 2
        and x["excluded_rows"] == 3
        and x["selected_absolute_minor"] <= x["eligible_absolute_minor"]
    )


def test_review(run):
    d, f, m, c = run
    s = Store(":memory:")
    s.load(d, f)
    fid = f.finding_id.iloc[0]
    with pytest.raises(ValueError):
        s.review(fid, "Closed", "A", "x", "e", "r", "B")
    s.review(fid, "Under Review", "A", "check")
    s.review(fid, "Explained", "A", "checked", "invoice", "valid allocation")
    with pytest.raises(ValueError):
        s.review(fid, "Closed", "A", "checked", "invoice", "valid", "a")
    h = s.review(fid, "Closed", "A", "checked", "invoice", "valid", "B")
    assert len(h) == 3 and h[-1]["status"] == "Closed"
    assert s.db.execute("SELECT rows,signed_minor FROM population").fetchone() == (6, 1002000)
    with pytest.raises(ValueError):
        s.review("' OR 1=1 --", "Under Review", "A", "x")
    s.db.close()


def test_reports(run):
    d, f, m, c = run
    r = risk(d, f)
    x = workbook_bytes(c, m, r)
    from openpyxl import load_workbook

    w = load_workbook(io.BytesIO(x), read_only=True)
    control = dict(list(w["Controls"].values)[1:])
    assert control["processed_gbp_minor"] == "1002000"
    w.close()
    assert pdf_bytes(c, m, r).startswith(b"%PDF")
    assert b"'=2+2" in csv_bytes(pd.DataFrame({"a": ["=2+2"]}))


@app_outputs
def test_real_controls():
    p = ROOT / "outputs_v4"
    s = json.loads((p / "summary.json").read_text())
    assert (
        s["source_rows"] == 131464
        and s["processed_gbp_minor"] == 56360137271
        and s["v31_p1"] == 876
        and s["v31_evidence"] == 299446
    )
    assert s["evidence_pairs"] == s["v31_evidence"] + s["exploratory_pairs"]
    con = sqlite3.connect(p / "review.sqlite")
    assert con.execute("SELECT rows,signed_minor FROM population").fetchone() == (
        131464,
        56360137271,
    )
    assert con.execute("SELECT count(*) FROM finding").fetchone()[0] == s["evidence_pairs"]
    assert not con.execute("PRAGMA foreign_key_check").fetchall()
    con.close()


def test_http():
    import base64

    srv = make_server(0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{srv.server_port}"

    def post(path, b, token=True):
        h = {"Content-Type": "application/json"}
        if token:
            h["X-AuditFlow-Token"] = srv.workspace.token
        return urllib.request.urlopen(urllib.request.Request(url + path, json.dumps(b).encode(), h))

    try:
        assert b"AuditFlow" in urllib.request.urlopen(url).read()
        with pytest.raises(urllib.error.HTTPError) as e:
            post("/upload", {}, False)
        assert e.value.code == 403
        x = json.load(post("/upload", {"content": base64.b64encode(B).decode(), "kind": "csv"}))
        assert x["rows"] == 6
        x = json.load(post("/run", {"mapping": MAP, "date_format": "%Y-%m-%d", "threshold": 5000}))
        assert x["controls"]["retained_rows"] == 6
        x = json.load(post("/search", {"query": "Acme", "test": "T02"}))
        assert x["count"] == 2
        fid = x["rows"][0]["finding_id"]
        assert json.load(post("/detail", {"id": fid}))["transaction"]["supplier"] == "ACME"
        assert (
            json.load(
                post(
                    "/review",
                    {"id": fid, "status": "Under Review", "reviewer": "QA", "notes": "Fixture"},
                )
            )["history"][0]["status"]
            == "Under Review"
        )
        assert (
            json.load(
                post("/sample", {"method": "random", "n": 2, "seed": 42, "materiality": 5000})
            )["controls"]["selected_rows"]
            == 2
        )
        assert post("/download", {"name": "working-papers.xlsx"}).read()[:2] == b"PK"
        with pytest.raises(urllib.error.HTTPError) as e:
            post("/download", {"name": "../../etc/passwd"})
        assert e.value.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
        t.join()
        srv.workspace.store.db.close()
        srv.workspace.tmp.cleanup()
