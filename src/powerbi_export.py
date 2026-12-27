"""Export a clean star schema for Power BI."""
import pandas as pd
from pipeline import ROOT


def build(t):
    out = ROOT / "powerbi" / "data"
    out.mkdir(parents=True, exist_ok=True)
    o = t["orders"].copy()
    o["is_late"] = o.is_late.astype("Int64")
    for c in ("order_date", "month"):
        o[c] = o[c].astype(str).str[:10]
    o.to_csv(out / "fact_orders.csv", index=False)
    i = t["items"].drop(columns="month").copy()
    i["order_date"] = i.order_date.astype(str).str[:10]
    i.to_csv(out / "fact_items.csv", index=False)
    t["rfm"][["customer_id", "segment", "recency_days", "frequency", "monetary", "R", "F", "M", "inactive"]]\
        .assign(inactive=lambda d: d.inactive.astype(int)).to_csv(out / "dim_customer.csv", index=False)
    i[["product_id", "category"]].drop_duplicates("product_id").to_csv(out / "dim_product.csv", index=False)
    pd.DataFrame({"state": sorted(o.state.unique())}).to_csv(out / "dim_state.csv", index=False)
    d = pd.DataFrame({"date": pd.date_range("2017-01-01", "2018-08-31")})
    d["year"], d["month_no"] = d.date.dt.year, d.date.dt.month
    d["month_name"], d["year_month"] = d.date.dt.strftime("%b"), d.date.dt.strftime("%Y-%m")
    d.to_csv(out / "dim_date.csv", index=False, date_format="%Y-%m-%d")
