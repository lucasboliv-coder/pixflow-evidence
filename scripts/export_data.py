"""Exports every table the Evidence site reads (sources/pixflow/*.csv) from the
PixFlow repo, using the repo's own modules, so the numbers match the Streamlit
app exactly. Only what the public app already shows: masked monthly aggregates
and ratios (real blocks), the synthetic history, and the masked financial model.

    python scripts/export_data.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent / "pix-analytics-portfolio"
OUT = HERE / "sources" / "pixflow"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE / "scripts"))

import capture_streamlit  # noqa: E402,F401  (installs the streamlit stand-in used by data_gen)
import pandas as pd  # noqa: E402

os.chdir(REPO)
from data_gen.chain_real import BRIDGE_MONTHLY, SNAPSHOT  # noqa: E402
from data_gen.fiat_real import FIAT_MONTHLY, FUNNEL_2025, METHOD_MIX_2025, SEP_2025, USERS_MONTHLY  # noqa: E402
from data_gen.financials import COMPANIES, COST_BREAKDOWN_KPIS, SCENARIOS, YEARS, load_financials  # noqa: E402
from data_gen.generator import END_DATE, START_DATE, load_data  # noqa: E402
from data_gen.plan_vs_actual import ACTUAL_TO_PLAN, SEEDED_THROUGH  # noqa: E402
from theme.narrative import estimate_gaps  # noqa: E402

OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("*.csv"):
    old.unlink()


def save(df: pd.DataFrame, name: str) -> None:
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name}: {len(df):,} rows")


# ---------------------------------------------------------------- real, masked
u = pd.DataFrame(USERS_MONTHLY)
u["yoy_pct"] = u["active_users"].pct_change(12) * 100
save(u, "real_users_monthly")
save(pd.DataFrame(FIAT_MONTHLY), "real_fiat_monthly")
save(pd.DataFrame(FUNNEL_2025), "real_funnel_2025")

mix = pd.DataFrame(METHOD_MIX_2025).T
mix["revenue_weight"] = mix["share_of_volume_pct"] * mix["take_rate_pct"]
mix["share_of_revenue_pct"] = mix["revenue_weight"] / mix["revenue_weight"].sum() * 100
mix = mix.reset_index(names="rail")
mix["ord"] = range(len(mix))
save(mix.drop(columns="revenue_weight"), "real_method_mix")

wd = pd.Series(SEP_2025["weekday_share_of_value_pct"])
save(pd.DataFrame({"day": wd.index, "ord": range(7), "share_pct": wd.values,
                   "is_peak": wd.index == wd.idxmax()}), "real_weekday_sep2025")

b = pd.DataFrame(BRIDGE_MONTHLY)
months = pd.period_range(b["month"].min(), b["month"].max(), freq="M").astype(str)
bf = b.set_index("month").reindex(months)
bf["volume_plot"] = bf["volume_usd"].combine_first(estimate_gaps(bf["volume_usd"], follow_growth=True))
bf["take_rate_plot"] = bf["take_rate_pct"].combine_first(estimate_gaps(bf["take_rate_pct"], follow_growth=False))
bf["estimated"] = bf["volume_usd"].isna()
save(bf.reset_index(names="month")[["month", "volume_plot", "take_rate_plot", "estimated"]], "real_bridge_monthly")

dec, jan = b.iloc[-2], b.iloc[-1]
vol_ratio = jan["volume_usd"] / dec["volume_usd"]
vol_eff = (vol_ratio - 1) * 100
rate_eff = vol_ratio * (jan["take_rate_pct"] / dec["take_rate_pct"] - 1) * 100
total = 100 + vol_eff + rate_eff
steps = [(f"{dec['month']} revenue", 0, 100, "total"),
         ("Volume effect", min(100, 100 + vol_eff), abs(vol_eff), "up" if vol_eff >= 0 else "down"),
         ("Rate effect", min(100 + vol_eff, total), abs(rate_eff), "up" if rate_eff >= 0 else "down"),
         (f"{jan['month']} revenue", 0, total, "total")]
labels = ["100", f"{vol_eff:+.0f}", f"{rate_eff:+.0f}", f"{total:.0f}"]
save(pd.DataFrame([{"step": s, "ord": i, "base": base, "size": size, "kind": k, "label": lab}
                   for i, ((s, base, size, k), lab) in enumerate(zip(steps, labels))]), "real_bridge_waterfall")

sym = pd.Series(SNAPSHOT["symbol_share_of_transactions_pct"])
save(pd.DataFrame({"symbol": sym.index, "share_pct": sym.values}), "real_symbol_mix")
out_share, bridge_share = SNAPSHOT["blockchain_out_share_of_usd_pct"], SNAPSHOT["bridge_share_of_usd_pct"]
save(pd.DataFrame([
    {"split": "Direction (blockchain)", "part": "In", "pct": 100 - out_share},
    {"split": "Direction (blockchain)", "part": "Out", "pct": out_share},
    {"split": "Route", "part": "Blockchain", "pct": 100 - bridge_share},
    {"split": "Route", "part": "Bridge", "pct": bridge_share},
]), "real_value_split")

# ---------------------------------------------------------------- synthetic
data = load_data()
frames = []
for name, direction in (("pix_in", "In"), ("pix_out", "Out")):
    df = data[name][["user_id", "amount_brl", "fee_brl", "status", "created_at"]].copy()
    df["direction"] = direction
    frames.append(df)
tx = pd.concat(frames, ignore_index=True)
tx["created_at"] = tx["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
save(tx, "pix_transactions")

ch = data["chain"].copy()
ch["tx_hash"] = ch["tx_hash"].str[:18] + "..."
ch["timestamp"] = ch["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
save(ch, "chain_transactions")

save(pd.DataFrame([{"start_date": str(START_DATE), "end_date": str(END_DATE),
                    "unique_wallets": int(data["users"]["wallet"].nunique())}]), "meta")

# ---------------------------------------------------------------- financials
fin = load_financials()
yearly, scenario = fin["yearly"], fin["scenario"]
save(yearly, "fin_yearly")
save(scenario, "fin_scenario")

rows = []
for kpi in yearly["kpi"].unique():
    is_margin = kpi == "Estimated EBITDA"
    base_year = YEARS[1] if kpi in {"Retail Clients (EoP)", "Institutional Clients (EoP)"} else YEARS[0]
    for c in COMPANIES:
        s = yearly[(yearly.company == c) & (yearly.kpi == kpi)].set_index("year")["value"].sort_index()
        if s.empty:
            continue
        if is_margin:
            rev = yearly[(yearly.company == c) & (yearly.kpi == "Gross Revenue")].set_index("year")["value"]
            cost = yearly[(yearly.company == c) & (yearly.kpi == "Total Costs")].set_index("year")["value"]
            shown = (rev - cost) / rev * 100
            change = shown.diff()
        else:
            s = s.loc[base_year:]
            shown = s / s.iloc[0] * 100
            change = s.pct_change() * 100
        for y in shown.index:
            rows.append({"kpi": kpi, "company": c, "year": int(y), "shown": shown[y],
                         "change": change.get(y), "change_label": f"{y - 1}→{str(y)[2:]}"})
save(pd.DataFrame(rows), "fin_trend")

ROWS = ["Retail Clients (EoP)", "Volume Processed", "Gross Revenue", "Revenue per client", "Total Costs",
        "Estimated EBITDA"]
ROW_LABELS = {"Retail Clients (EoP)": "Clients (end-2029)", "Volume Processed": "Volume", "Gross Revenue": "Revenue",
              "Revenue per client": "Revenue per client (5-year)", "Total Costs": "Total costs",
              "Estimated EBITDA": "EBITDA"}
ix_rows, m_rows = [], []
for c in COMPANIES:
    s = scenario[scenario.company == c].pivot(index="kpi", columns="scenario", values="value")[SCENARIOS]
    s.loc["Revenue per client"] = s.loc["Gross Revenue"] / s.loc["Retail Clients (EoP)"]
    ix = s.div(s["Conservative"], axis=0) * 100
    for i, r in enumerate(ROWS):
        for sc in SCENARIOS:
            ix_rows.append({"company": c, "row": ROW_LABELS[r], "ord": i, "scenario": sc, "index": ix.loc[r, sc]})
    margin = (s.loc["Gross Revenue"] - s.loc["Total Costs"]) / s.loc["Gross Revenue"] * 100
    for sc in ("Pessimistic", "Conservative", "Optimistic"):
        m_rows.append({"company": c, "scenario": sc, "margin": margin[sc]})
save(pd.DataFrame(ix_rows), "fin_scenario_index")
save(pd.DataFrame(m_rows), "fin_scenario_margin")

cost_rows, share_rows, cl_rows, mult_rows = [], [], [], []
for c in COMPANIES:
    yc = yearly[yearly.company == c].pivot(index="kpi", columns="year", values="value")
    rev, cost = yc.loc["Gross Revenue"], yc.loc["Total Costs"]
    for y in YEARS:
        cost_rows.append({"company": c, "year": y, "revenue": rev[y], "costs": cost[y], "ratio": cost[y] / rev[y] * 100})
    lines = COST_BREAKDOWN_KPIS[c]
    comp = yc.loc[lines].copy()
    comp.loc["Not itemized in the model"] = cost - comp.sum()
    for i, line in enumerate(comp.index):
        for y in YEARS:
            share_rows.append({"company": c, "line": line, "ord": i, "year": y,
                               "share": comp.loc[line, y] / cost[y] * 100})
    f = yearly[(yearly.company == c) & (yearly.year >= YEARS[1])].pivot(index="year", columns="kpi", values="value")
    f["Clients"] = f["Retail Clients (EoP)"] + f["Institutional Clients (EoP)"]
    f["Volume per client"] = f["Volume Processed"] / f["Clients"]
    f["Revenue per client"] = f["Gross Revenue"] / f["Clients"]
    f["Take rate"] = f["Gross Revenue"] / f["Volume Processed"]
    series = {"Retail clients": "Retail Clients (EoP)", "Institutional clients": "Institutional Clients (EoP)",
              "Volume processed": "Volume Processed", "Revenue per client (yearly)": "Revenue per client"}
    for i, (label, col) in enumerate(series.items()):
        for y in f.index:
            cl_rows.append({"company": c, "series": label, "ord": i, "year": int(y),
                            "ix": f.loc[y, col] / f[col].iloc[0] * 100})
    for i, m in enumerate(["Clients", "Volume per client", "Revenue per client", "Take rate"]):
        mult_rows.append({"company": c, "metric": f"{m} (yearly)" if m == "Revenue per client" else m, "ord": i,
                          "mult": f[m].iloc[-1] / f[m].iloc[0]})
save(pd.DataFrame(cost_rows), "fin_costs")
save(pd.DataFrame(share_rows), "fin_cost_share")
save(pd.DataFrame(cl_rows), "fin_clients_index")
save(pd.DataFrame(mult_rows), "fin_multiples")

pva_all = pd.DataFrame(ACTUAL_TO_PLAN)
pm = list(pd.period_range("2025-01", pva_all["month"].iloc[-1], freq="M").astype(str))
ratio = pd.Series(float("nan"), index=pm)
ratio[[m for m in pm if m <= SEEDED_THROUGH]] = 100.0
ratio[pva_all["month"]] = pva_all["actual_to_plan"].values * 100
est = estimate_gaps(ratio, follow_growth=True)
realized = set(pva_all["month"])
kind = ["Seeded (matches by construction)" if m <= SEEDED_THROUGH else ("Realized" if m in realized else "Gap rule")
        for m in pm]
save(pd.DataFrame({"month": pm, "ord": range(len(pm)), "value": ratio.combine_first(est).values, "kind": kind}),
     "fin_plan_vs_actual")
