"""Reconcile the model against an independent pandas calculation on the raw CSVs."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_dashboard  # noqa: E402
import pipeline  # noqa: E402


@pytest.fixture(scope="module")
def t():
    return pipeline.run()


@pytest.fixture(scope="module")
def raw(t):
    read = lambda n: pd.read_csv(pipeline.RAW / f"olist_{n}_dataset.csv")
    o = read("orders")
    o = o[(o.order_status == "delivered") & (o.order_purchase_timestamp >= "2017-01-01")
          & (o.order_purchase_timestamp < "2018-09-01")]
    return o.merge(read("customers"), on="customer_id"), read("order_items")


def test_revenue_orders_customers_reconcile(t, raw):
    o, items = raw
    assert t["orders"].revenue.sum() == pytest.approx(items[items.order_id.isin(o.order_id)].price.sum())
    assert len(t["orders"]) == o.order_id.nunique()
    assert len(t["rfm"]) == o.customer_unique_id.nunique()
    assert t["repeat"]["repeat_customers"] == (o.groupby("customer_unique_id").size() >= 2).sum()


def test_one_row_per_order(t):
    assert t["orders"].order_id.is_unique


def test_item_and_order_facts_agree(t):
    assert t["items"].revenue.sum() == pytest.approx(t["orders"].revenue.sum())


def test_segments_cover_every_customer_once(t):
    assert t["segments"].customers.sum() == len(t["rfm"])
    assert t["rfm"].segment.isin(pipeline.ACTIONS).all()
    assert t["segments"].revenue.sum() == pytest.approx(t["orders"].revenue.sum())


def test_unobservable_cohort_cells_are_blank(t):
    last = t["cohorts"].iloc[-1]
    assert all(pd.isna(last[f"m{k}"]) for k in range(1, 7))


def test_revenue_decomposition_adds_up(t):
    y = t["yoy"]
    assert y["revenue_2017"] + y["from_orders"] + y["from_aov"] == pytest.approx(y["revenue_2018"])


def test_dashboard_cubes_match_model(t):
    d = build_dashboard.payload(t)
    total = t["orders"].revenue.sum()
    assert sum(r[3] for r in d["cube"]) == pytest.approx(total, abs=5)
    assert sum(r[3] for r in d["cats"]) == pytest.approx(total, abs=50)
    assert sum(r[2] for r in d["cube"]) == len(t["orders"])
