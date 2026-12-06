import html

import pandas as pd
import streamlit as st

from recon.engine import reconcile

ID_HINTS = ("order_id", "order id", "order", "id", "name")
AMOUNT_HINTS = ("total", "amount", "price", "value")

st.set_page_config(page_title="Recon", layout="centered")

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Newsreader:wght@400;500&display=swap');
:root { --ink: #1C1B17; --muted: #6B675C; --rule: #D9D3C3; --paper: #F7F4EC; --accent: #1F5C4A; --alert: #B03A20; }
.stApp { background: var(--paper); color: var(--ink); }
.stApp, .stApp p, .stApp label, .stApp li, .stApp button, .stApp input { font-family: 'IBM Plex Sans', sans-serif; }
.stApp .block-container { max-width: 760px; padding-top: 3.5rem; padding-bottom: 5rem; }
.stApp header[data-testid="stHeader"] { background: transparent; }
.stApp footer { display: none; }
.stApp .rc-brand { font-family: 'IBM Plex Mono', monospace; font-size: 0.8rem; letter-spacing: 0.18em; text-transform: uppercase; color: var(--accent); padding-bottom: 0.7rem; border-bottom: 1px solid var(--rule); margin-bottom: 2.4rem; }
.stApp h1.rc-title { font-family: 'Newsreader', serif; font-weight: 500; font-size: 2.9rem; line-height: 1.1; letter-spacing: -0.01em; padding: 0; margin: 0 0 1rem 0; color: var(--ink); }
.stApp p.rc-lede { font-size: 1.05rem; line-height: 1.6; color: var(--muted); max-width: 34rem; margin: 0 0 1.2rem 0; }
.stApp .rc-step { font-family: 'IBM Plex Mono', monospace; font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); margin: 2.6rem 0 0.8rem 0; }
.stApp .rc-step b { color: var(--accent); font-weight: 500; margin-right: 0.7rem; }
.stApp .rc-total { border-top: 2px solid var(--ink); padding: 1.3rem 0 1.4rem 0; margin-top: 0.4rem; }
.stApp .rc-total-label { font-family: 'IBM Plex Mono', monospace; font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
.stApp .rc-total-num { font-family: 'IBM Plex Mono', monospace; font-size: 3.4rem; font-weight: 500; line-height: 1.15; letter-spacing: -0.02em; }
.stApp .rc-total-num.bad { color: var(--alert); }
.stApp .rc-total-num.good { color: var(--accent); }
.stApp .rc-total-sub { color: var(--muted); font-size: 0.95rem; margin-top: 0.3rem; }
.stApp table.rc-ledger { width: 100%; border: 0; border-collapse: collapse; margin: 0.4rem 0 2rem 0; font-size: 0.97rem; }
.stApp .rc-ledger th { text-align: left; background: transparent; border: 0; border-bottom: 1px solid var(--rule); padding: 0.5rem 0; font-weight: 500; font-size: 0.75rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); }
.stApp .rc-ledger td { background: transparent; border: 0; border-bottom: 1px solid var(--rule); padding: 0.75rem 0; }
.stApp .rc-ledger .num { text-align: right; font-family: 'IBM Plex Mono', monospace; font-variant-numeric: tabular-nums; }
.stApp .rc-ledger tr.sum td { border-bottom: 0; border-top: 2px solid var(--ink); font-weight: 600; }
.stApp [data-testid="stFileUploaderDropzone"] { background: transparent; border: 1px dashed #B9B2A0; border-radius: 4px; }
.stApp [data-testid="stFileUploaderDropzone"]:hover { border-color: var(--accent); }
.stApp [data-testid="stExpander"] { background: transparent; border: 1px solid var(--rule); border-radius: 4px; }
.stApp .stDownloadButton button { background: transparent; border: 1px solid var(--ink); border-radius: 2px; color: var(--ink); font-weight: 500; }
.stApp .stDownloadButton button:hover { background: var(--ink); border-color: var(--ink); }
.stApp .stDownloadButton button:hover p { color: var(--paper); }
</style>
"""


def money(x):
    return f"${x:,.2f}"


def step(num, text):
    st.markdown(f'<div class="rc-step"><b>{num}</b>{text}</div>', unsafe_allow_html=True)


def guess(columns, hints):
    for hint in hints:
        for i, col in enumerate(columns):
            if hint in col.lower():
                return i
    return 0


def load(uploaded):
    try:
        return pd.read_csv(uploaded, dtype=str)
    except Exception as e:
        st.error(f"Could not read {uploaded.name}: {e}")
        return None


def to_number(series):
    cleaned = series.astype(str).str.replace(r"[$,\s]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def issues_table(r, name_a, name_b):
    only_a = r.only_in_a.rename(columns={"amount": "amount_a"})
    only_a["issue"] = f"Missing from {name_b}"
    only_b = r.only_in_b.rename(columns={"amount": "amount_b"})
    only_b["issue"] = f"Missing from {name_a}"
    mism = r.amount_mismatches.copy()
    mism["issue"] = "Amounts disagree"
    cols = ["id", "issue", "amount_a", "amount_b", "difference"]
    frames = [f for f in (only_a, only_b, mism) if not f.empty]
    if not frames:
        return pd.DataFrame(columns=cols)
    return pd.concat(frames, ignore_index=True).reindex(columns=cols)


def show(tab, df):
    if df.empty:
        tab.caption("None.")
    else:
        tab.dataframe(df, hide_index=True)


st.markdown(STYLE, unsafe_allow_html=True)
st.markdown(
    '<div class="rc-brand">Recon</div>'
    '<h1 class="rc-title">Do your two systems agree?</h1>'
    '<p class="rc-lede">Upload an export from each one. Recon lists every record that is missing '
    "from one side, every amount that does not match, and what it adds up to in dollars.</p>",
    unsafe_allow_html=True,
)

step("01", "Upload one export from each system")
col1, col2 = st.columns(2)
file_a = col1.file_uploader("System A, for example store orders", type="csv")
file_b = col2.file_uploader("System B, for example fulfillment", type="csv")
st.caption(
    "You only need an ID column and an amount column. Remove customer names and emails first. "
    "Files are processed in memory and never saved. By uploading, you agree to the "
    "[Terms of Use](https://recon-landingon.netlify.app/terms) and "
    "[Privacy Policy](https://recon-landingon.netlify.app/privacy)."
)

with st.expander("No files handy? Use the sample data"):
    for label in ("store_orders.csv", "fulfillment.csv"):
        try:
            with open(f"sample_data/{label}", "rb") as f:
                st.download_button(f"Download {label}", f.read(), file_name=label, mime="text/csv")
        except FileNotFoundError:
            pass

if not (file_a and file_b):
    st.stop()

df_a = load(file_a)
df_b = load(file_b)
if df_a is None or df_b is None:
    st.stop()

step("02", "Match the columns")
c1, c2 = st.columns(2)
cols_a, cols_b = list(df_a.columns), list(df_b.columns)
id_a = c1.selectbox(f"ID column in {file_a.name}", cols_a, index=guess(cols_a, ID_HINTS), key="id_a")
amt_a = c1.selectbox(f"Amount column in {file_a.name}", cols_a, index=guess(cols_a, AMOUNT_HINTS), key="amt_a")
id_b = c2.selectbox(f"ID column in {file_b.name}", cols_b, index=guess(cols_b, ID_HINTS), key="id_b")
amt_b = c2.selectbox(f"Amount column in {file_b.name}", cols_b, index=guess(cols_b, AMOUNT_HINTS), key="amt_b")

a = pd.DataFrame({"id": df_a[id_a], "amount": to_number(df_a[amt_a])})
b = pd.DataFrame({"id": df_b[id_b], "amount": to_number(df_b[amt_b])})

bad_a, bad_b = int(a["amount"].isna().sum()), int(b["amount"].isna().sum())
if bad_a or bad_b:
    st.warning(
        f"Left out rows with a non-numeric amount: {bad_a} in {file_a.name}, "
        f"{bad_b} in {file_b.name}."
    )
a = a.dropna(subset=["amount"])
b = b.dropna(subset=["amount"])

try:
    r = reconcile(a, b, "id", "amount", a_label=file_a.name, b_label=file_b.name)
except ValueError as e:
    st.error(f"Problem with the data: {e}")
    st.stop()

step("03", "Results")
name_a = html.escape(file_a.name)
name_b = html.escape(file_b.name)
n_a, n_b, n_m = len(r.only_in_a), len(r.only_in_b), len(r.amount_mismatches)
n_issues = n_a + n_b + n_m

rows = [
    (f"In {name_a} only", n_a, r.value_only_in_a),
    (f"In {name_b} only", n_b, r.value_only_in_b),
    ("Amounts differ", n_m, r.mismatch_total),
]
body = "".join(
    f'<tr><td>{label}</td><td class="num">{count:,}</td><td class="num">{money(amount)}</td></tr>'
    for label, count, amount in rows
)

tone = "bad" if n_issues else "good"
if n_issues:
    word = "issue" if n_issues == 1 else "issues"
    sub = f"{n_issues:,} {word} found while comparing {len(a):,} records with {len(b):,}."
else:
    sub = f"Every record matches across {len(a):,} and {len(b):,} records."

st.markdown(
    '<div class="rc-total"><div class="rc-total-label">Value at risk</div>'
    f'<div class="rc-total-num {tone}">{money(r.total_at_risk)}</div>'
    f'<div class="rc-total-sub">{sub}</div></div>'
    '<table class="rc-ledger"><tr><th>Issue</th><th class="num">Records</th>'
    '<th class="num">Amount</th></tr>'
    f"{body}"
    f'<tr class="sum"><td>Total</td><td class="num">{n_issues:,}</td>'
    f'<td class="num">{money(r.total_at_risk)}</td></tr></table>',
    unsafe_allow_html=True,
)

t1, t2, t3 = st.tabs([f"Only in {file_a.name}", f"Only in {file_b.name}", "Amounts differ"])
show(t1, r.only_in_a.rename(columns={"id": "ID", "amount": "Amount"}))
show(t2, r.only_in_b.rename(columns={"id": "ID", "amount": "Amount"}))
show(
    t3,
    r.amount_mismatches.rename(
        columns={"id": "ID", "amount_a": "Amount in A", "amount_b": "Amount in B", "difference": "Difference"}
    ),
)

issues = issues_table(r, file_a.name, file_b.name)
st.download_button(
    "Download all issues as CSV",
    issues.to_csv(index=False).encode("utf-8"),
    file_name="recon_issues.csv",
    mime="text/csv",
)
