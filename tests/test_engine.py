import pandas as pd

from recon.engine import load_csv, reconcile, summarize


def test_small_example():
    a = pd.DataFrame({"order_id": ["1", "2", "3"], "order_total": [10.0, 20.0, 30.0]})
    b = pd.DataFrame({"order_id": ["1", "3", "4"], "order_total": [10.0, 25.0, 40.0]})
    r = reconcile(a, b, "order_id", "order_total")
    assert list(r.only_in_a["order_id"]) == ["2"]
    assert list(r.only_in_b["order_id"]) == ["4"]
    assert list(r.amount_mismatches["order_id"]) == ["3"]
    assert r.value_only_in_a == 20.0
    assert r.value_only_in_b == 40.0
    assert r.mismatch_total == 5.0
    assert r.total_at_risk == 65.0


def test_sample_data_matches_answer_key():
    a = load_csv("sample_data/store_orders.csv", "order_id")
    b = load_csv("sample_data/fulfillment.csv", "order_id")
    r = reconcile(a, b, "order_id", "order_total")
    assert len(r.only_in_a) == 12
    assert len(r.only_in_b) == 0
    assert len(r.amount_mismatches) == 3
    assert r.value_only_in_a == 1073.30
    assert sorted(r.amount_mismatches["order_id"]) == ["ORD-00128", "ORD-00310", "ORD-01034"]
    assert r.total_at_risk == 1088.30
    print(summarize(r, "store orders", "fulfillment"))
