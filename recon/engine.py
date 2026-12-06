from dataclasses import dataclass

import pandas as pd


@dataclass
class ReconResult:
    only_in_a: pd.DataFrame
    only_in_b: pd.DataFrame
    amount_mismatches: pd.DataFrame
    value_only_in_a: float
    value_only_in_b: float
    mismatch_total: float
    total_at_risk: float


def load_csv(path, key):
    return pd.read_csv(path, dtype={key: str})


def _clean(df, key, value, label):
    df = df[[key, value]].copy()
    df[key] = df[key].astype(str).str.strip()
    if df[key].duplicated().any():
        examples = list(df[key][df[key].duplicated()].unique()[:5])
        raise ValueError(f"{label} has duplicate {key} values, for example: {examples}")
    return df


def reconcile(a, b, key, value, tolerance=0.01, a_label="A", b_label="B"):
    a = _clean(a, key, value, a_label)
    b = _clean(b, key, value, b_label)

    merged = a.merge(b, on=key, how="outer", suffixes=("_a", "_b"), indicator=True)
    col_a, col_b = f"{value}_a", f"{value}_b"

    only_in_a = merged[merged["_merge"] == "left_only"][[key, col_a]]
    only_in_a = only_in_a.rename(columns={col_a: value}).reset_index(drop=True)

    only_in_b = merged[merged["_merge"] == "right_only"][[key, col_b]]
    only_in_b = only_in_b.rename(columns={col_b: value}).reset_index(drop=True)

    both = merged[merged["_merge"] == "both"].copy()
    both["difference"] = (both[col_a] - both[col_b]).round(2)
    mismatches = both[both["difference"].abs() > tolerance]
    mismatches = mismatches[[key, col_a, col_b, "difference"]].reset_index(drop=True)

    value_a = round(float(only_in_a[value].sum()), 2)
    value_b = round(float(only_in_b[value].sum()), 2)
    mismatch_total = round(float(mismatches["difference"].abs().sum()), 2)

    return ReconResult(
        only_in_a=only_in_a,
        only_in_b=only_in_b,
        amount_mismatches=mismatches,
        value_only_in_a=value_a,
        value_only_in_b=value_b,
        mismatch_total=mismatch_total,
        total_at_risk=round(value_a + value_b + mismatch_total, 2),
    )


def summarize(result, a_name, b_name):
    lines = [
        f"{len(result.only_in_a)} records are in {a_name} but missing from {b_name}, "
        f"worth ${result.value_only_in_a:,.2f}.",
        f"{len(result.only_in_b)} records are in {b_name} but missing from {a_name}, "
        f"worth ${result.value_only_in_b:,.2f}.",
        f"{len(result.amount_mismatches)} records exist in both but the amounts disagree, "
        f"by ${result.mismatch_total:,.2f} in total.",
        f"Total dollar value at risk: ${result.total_at_risk:,.2f}.",
    ]
    return "\n".join(lines)
