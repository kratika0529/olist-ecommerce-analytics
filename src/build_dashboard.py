"""Aggregate the model into additive cubes and write the self-contained web dashboard."""
import json
from pipeline import ROOT, ACTIONS


def payload(t):
    o = t["orders"].copy()
    o["m"] = o.month.astype(str).str[:7]
    late = o.is_late.astype("boolean")
    o["late"] = late.fillna(False).astype(int)
    o["late_n"] = late.notna().astype(int)
    o["rs"] = o.review_score.fillna(0)
    o["rn"] = o.review_score.notna().astype(int)
    cube = o.groupby(["m", "state"]).agg(o=("order_id", "size"), rev=("revenue", "sum"), fr=("freight", "sum"),
                                         late=("late", "sum"), ln=("late_n", "sum"), rs=("rs", "sum"),
                                         rn=("rn", "sum")).reset_index()
    i = t["items"].copy()
    i["m"] = i.month.astype(str).str[:7]
    cats = i.groupby(["m", "state", "category"]).agg(rev=("revenue", "sum"), n=("revenue", "size")).reset_index()
    # delivery delay buckets (days after the promised date)
    d = o.merge(t["delay"], on="order_id").dropna(subset=["delay", "review_score"])
    d["b"] = 0
    d.loc[d.delay > 0, "b"] = 1
    d.loc[d.delay > 3, "b"] = 2
    d.loc[d.delay > 7, "b"] = 3
    d["low"] = (d.review_score <= 2).astype(int)
    deliv = d.groupby(["m", "state", "b"]).agg(n=("low", "size"), low=("low", "sum"), rs=("rs", "sum")).reset_index()
    r = t["rfm"].copy()
    r["rep"] = (r.frequency >= 2).astype(int)
    r["ina"] = r.inactive.astype(int)
    seg = r.groupby(["state", "segment"]).agg(c=("customer_id", "size"), rev=("monetary", "sum"),
                                              rep=("rep", "sum"), ina=("ina", "sum")).reset_index()
    rows = lambda df: [[round(v, 2) if isinstance(v, float) else v for v in x] for x in df.values.tolist()]
    coh = t["cohorts"].astype(object).where(t["cohorts"].notna(), None)
    return {"cube": rows(cube), "cats": rows(cats), "deliv": rows(deliv), "seg": rows(seg),
            "cohorts": coh.values.tolist(), "actions": ACTIONS, "repeat": t["repeat"], "yoy": t["yoy"],
            "late": t["late_test"]}


def build(t):
    html = (ROOT / "src" / "dashboard_template.html").read_text()
    data = json.dumps(payload(t), separators=(",", ":"), default=lambda v: v.item())
    (ROOT / "docs" / "index.html").write_text(html.replace("__DATA__", data.replace("</", "<\\/")))
