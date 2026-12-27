"""Download raw data, build the SQL model, and compute every analysis table."""
import subprocess
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "work-at-olist-data" / "datasets"
SNAPSHOT = pd.Timestamp("2018-09-01")
INACTIVE_DAYS = 180


def download():
    if not RAW.exists():
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/olist/work-at-olist-data.git",
                        str(RAW.parent)], check=True)


def build_db(db=":memory:"):
    download()
    con = duckdb.connect(db)
    for f in ("01_staging.sql", "02_marts.sql"):
        con.execute((ROOT / "sql" / f).read_text().replace("{raw}", RAW.as_posix()))
    return con


def named_queries():
    blocks = (ROOT / "sql" / "03_analysis.sql").read_text().split("-- name: ")[1:]
    return {b.split("\n", 1)[0].strip(): b.split("\n", 1)[1] for b in blocks}


def rfm(orders: pd.DataFrame) -> pd.DataFrame:
    """RFM per customer. R and M are quintiles. F is NOT a quintile: ~97% of customers
    bought once, so quintiles would split identical customers at random."""
    g = orders.groupby("customer_id").agg(
        last_order=("order_date", "max"), frequency=("order_id", "nunique"),
        monetary=("revenue", "sum"), state=("state", "last"))
    g["recency_days"] = (SNAPSHOT - pd.to_datetime(g["last_order"])).dt.days
    quint = lambda s: np.ceil(s.rank(method="average", pct=True) * 5).clip(1, 5).astype(int)
    g["R"] = quint(-g["recency_days"])
    g["M"] = quint(g["monetary"])
    g["F"] = g["frequency"].clip(upper=3)
    repeat, hi = g.frequency >= 2, g.M >= 4
    conditions = [repeat & (g.R >= 4), repeat & (g.R == 3), repeat,
                  (g.R >= 4) & hi, g.R >= 4, (g.R <= 2) & hi, g.R == 3]
    names = ["Champions", "Loyal repeat", "At-risk repeat", "New high-value", "Recent one-time",
             "Lapsed high-value", "Cooling off"]
    g["segment"] = np.select(conditions, names, default="Lapsed low-value")
    g["inactive"] = g.recency_days > INACTIVE_DAYS
    return g.reset_index()


ACTIONS = {
    "Champions": "Early access and referral invites; no discounts needed",
    "Loyal repeat": "Cross-sell adjacent categories",
    "At-risk repeat": "Personal win-back message; test a time-limited offer",
    "New high-value": "Second-order journey within 30 days of delivery",
    "Recent one-time": "Low-cost email with related products",
    "Lapsed high-value": "Win-back test with a holdout group",
    "Cooling off": "Category reminder before they pass 180 days",
    "Lapsed low-value": "Exclude from paid retargeting",
}


def segment_summary(r):
    s = r.groupby("segment").agg(customers=("customer_id", "size"), revenue=("monetary", "sum"),
                                 avg_spend=("monetary", "mean"), avg_recency=("recency_days", "mean"),
                                 avg_orders=("frequency", "mean"))
    s["customer_share"] = s.customers / s.customers.sum()
    s["revenue_share"] = s.revenue / s.revenue.sum()
    s["action"] = s.index.map(ACTIONS)
    return s.sort_values("revenue", ascending=False).reset_index()


def cohorts(orders, horizon=6):
    """Share of each first-purchase month that ordered again in month +k.
    Cells not yet observable are NaN, never zero."""
    m = pd.to_datetime(orders.month)
    idx = m.dt.year * 12 + m.dt.month
    d = orders.assign(idx=idx, first=idx.groupby(orders.customer_id).transform("min"))
    d["k"] = d.idx - d["first"]
    size = d[d.k == 0].groupby("first").customer_id.nunique()
    last = d.idx.max()
    rows = []
    for first, n in size.items():
        x = d[d["first"] == first]
        row = {"cohort": f"{(first - 1) // 12}-{(first - 1) % 12 + 1:02d}", "customers": int(n)}
        for k in range(1, horizon + 1):
            row[f"m{k}"] = x[x.k == k].customer_id.nunique() / n if first + k <= last else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def repeat_metrics(orders):
    per = orders.groupby("customer_id").agg(n=("order_id", "nunique"), days=("order_date", "nunique"),
                                            revenue=("revenue", "sum"), first=("order_date", "min"))
    out = {"customers": len(per), "repeat_customers": int((per.n >= 2).sum()),
           "repeat_rate": float((per.n >= 2).mean()),
           "repeat_rate_distinct_days": float((per.days >= 2).mean()),
           "repeat_revenue_share": float(per[per.n >= 2].revenue.sum() / per.revenue.sum())}
    dates = orders[["customer_id", "order_date"]].drop_duplicates().copy()
    dates["order_date"] = pd.to_datetime(dates.order_date)
    first = dates.groupby("customer_id").order_date.min()
    later = dates.join(first.rename("first"), on="customer_id")
    later = later[later.order_date > later["first"]]
    gap = (later.order_date - later["first"]).dt.days.groupby(later.customer_id).min()
    end = dates.order_date.max()
    for h in (90, 180):
        eligible = first[first <= end - pd.Timedelta(days=h)].index
        out[f"returned_within_{h}d"] = float((gap.reindex(eligible) <= h).mean())
    out["median_days_to_second_day"] = float(gap.median())
    return out


def yoy_decomposition(y):
    a, b = y.iloc[0], y.iloc[1]
    return {"revenue_2017": float(a.revenue), "revenue_2018": float(b.revenue),
            "growth": float(b.revenue / a.revenue - 1),
            "orders_2017": int(a.orders), "orders_2018": int(b.orders),
            "aov_2017": float(a.aov), "aov_2018": float(b.aov),
            "from_orders": float((b.orders - a.orders) * a.aov),
            "from_aov": float((b.aov - a.aov) * b.orders)}


def late_review_test(orders):
    d = orders.dropna(subset=["is_late", "review_score"])
    low = (d.review_score <= 2).astype(int)
    late = d.is_late.astype(bool)
    p1, p0, n1, n0 = low[late].mean(), low[~late].mean(), late.sum(), (~late).sum()
    se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return {"low_rate_late": float(p1), "low_rate_on_time": float(p0), "diff": float(p1 - p0),
            "ci_low": float(p1 - p0 - 1.96 * se), "ci_high": float(p1 - p0 + 1.96 * se),
            "n_late": int(n1), "n_on_time": int(n0)}


def run():
    con = build_db()
    t = {name: con.execute(sql).df() for name, sql in named_queries().items()}
    t["orders"] = con.execute("SELECT * FROM fact_orders ORDER BY order_date, order_id").df()
    t["items"] = con.execute("SELECT * FROM fact_items ORDER BY order_date, order_id, order_item_id").df()
    t["delay"] = con.execute("""SELECT order_id, date_diff('day', CAST(order_estimated_delivery_date AS DATE),
        CAST(order_delivered_customer_date AS DATE)) AS delay FROM orders""").df()
    t["rfm"] = rfm(t["orders"])
    t["segments"] = segment_summary(t["rfm"])
    t["cohorts"] = cohorts(t["orders"])
    t["repeat"] = repeat_metrics(t["orders"])
    t["yoy"] = yoy_decomposition(t["yoy_drivers"])
    t["late_test"] = late_review_test(t["orders"])
    return t
