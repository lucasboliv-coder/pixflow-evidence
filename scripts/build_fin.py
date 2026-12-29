"""Financial Projections page: every selector value has its own capture of the
Streamlit page, so each tab shows the exact texts for the selected value
({#if} blocks), with the selector itself kept outside the blocks."""
from __future__ import annotations

from build_pages import TPL, events, js, render

COMPANIES = ["PixFlow", "NovaPay Finance"]
KPIS = ["Gross Revenue", "Total Costs", "Estimated EBITDA", "Volume Processed", "Retail Clients (EoP)",
        "Institutional Clients (EoP)"]
TAB_ORDER = ["Scenario Comparison", "5-Year Trend", "Cost Breakdown", "Clients & Volume", "Plan vs. Actual", "Data"]


def cap(company: str, kpi: str = "Gross Revenue") -> list[dict]:
    return events(f"fin__{company}__{kpi}")


def tab(evs: list[dict], name: str) -> list[dict]:
    return [{**e, "path": e["path"][1:]} for e in evs if e["path"][:1] == [f"tab:{name}"]]


def split_widget(evs):
    i = next(i for i, e in enumerate(evs) if e["kind"] == "widget")
    return evs[:i], evs[i], evs[i + 1:]


def chart_for(e: dict, ctx: str) -> str:
    """ctx: the selected company or KPI this block is rendered for."""
    if e["kind"] == "widget":
        return ""
    if e["kind"] == "dataframe":
        return ""  # handled in the Data tab
    title = e.get("title") or ""
    names = [t["name"] for t in e.get("traces") or []]
    if "indexed (" in title or title.startswith("Estimated EBITDA margin"):
        return f'<PfChart option={{optTrend({js(ctx)})}} height={{380}} title={{{js(title)}}} />'
    if names == COMPANIES and e["traces"][0]["type"] == "bar" and ctx in KPIS:
        return f"<PfChart option={{optTrendYoy({js(ctx)})}} height={{320}} />"
    if title in COMPANIES:
        return f'<PfChart option={{optDots({js(title)})}} height={{390}} title={{{js(title)}}} />'
    if names[:3] == ["Pessimistic", "Conservative", "Optimistic"]:
        return "<PfChart option={optMargin} height={340} />"
    if title.endswith("revenue vs. costs"):
        return f'<PfChart option={{optRevCost({js(ctx)})}} height={{360}} title={{{js(title)}}} />'
    if names == COMPANIES and e["traces"][0]["type"] == "scatter":
        return "<PfChart option={optRatio} height={340} />"
    if names and names[-1] == "Not itemized in the model":
        return f"<PfChart option={{optComp({js(ctx)})}} height={{340}} />"
    if title.endswith("indexed, 2026 = 100"):
        return f'<PfChart option={{optClients({js(ctx)})}} height={{360}} title={{{js(title)}}} />'
    if names == COMPANIES and e["traces"][0]["type"] == "bar":
        return "<PfChart option={optMult} height={340} />"
    if title.startswith("Bridge revenue, indexed"):
        return f'<PfChart option={{optPva}} height={{380}} title={{{js(title)}}} />'
    raise SystemExit(f"no chart mapping for {title!r} {names}")


def variants(input_expr: str, blocks: dict[str, str]) -> str:
    out = []
    for i, (value, body) in enumerate(blocks.items()):
        kw = "#if" if i == 0 else ":else if"
        out.append(f"{{{kw} {input_expr} === {js(value)}}}\n\n{body}\n")
    return "\n".join(out) + "{/if}"


def dropdown(name, title, options):
    opts = "\n".join(f"<DropdownOption value={js(o)} />" for o in options)
    return f'<Dropdown name={name} title={js(title)} defaultValue={js(options[0])}>\n{opts}\n</Dropdown>'


def buttons(name, title, options):
    items = "\n".join(f"<ButtonGroupItem valueLabel={js(o)} value={js(o)}{' default' if i == 0 else ''} />"
                      for i, o in enumerate(options))
    return f'<ButtonGroup name={name} title={js(title)} color="#8b5cf6">\n{items}\n</ButtonGroup>'


QUERIES = """
```sql fin_trend
select * from pixflow.fin_trend
```

```sql fin_scenario_index
select * from pixflow.fin_scenario_index
```

```sql fin_scenario_margin
select * from pixflow.fin_scenario_margin
```

```sql fin_costs
select * from pixflow.fin_costs
```

```sql fin_cost_share
select * from pixflow.fin_cost_share
```

```sql fin_clients_index
select * from pixflow.fin_clients_index
```

```sql fin_multiples
select * from pixflow.fin_multiples
```

```sql fin_plan_vs_actual
select * from pixflow.fin_plan_vs_actual order by ord
```

```sql fin_yearly_pivot
select kpi,
  max(case when year = 2025 then value end) as "2025", max(case when year = 2026 then value end) as "2026",
  max(case when year = 2027 then value end) as "2027", max(case when year = 2028 then value end) as "2028",
  max(case when year = 2029 then value end) as "2029"
from pixflow.fin_yearly where company = '${inputs.data_company.value}' group by kpi order by kpi
```

```sql fin_scenario_pivot
select kpi,
  max(case when scenario = 'Conservative' then value end) as Conservative,
  max(case when scenario = 'Pessimistic' then value end) as Pessimistic,
  max(case when scenario = 'Optimistic' then value end) as Optimistic
from pixflow.fin_scenario where company = '${inputs.data_company.value}' group by kpi order by kpi
```
"""


def build(common: str) -> str:
    base = cap("PixFlow")
    parts = ["---\ntitle: Financial Projections\nsidebar_position: 5\n---\n", QUERIES,
             "<script>\n" + common + (TPL / "fin.js").read_text(encoding="utf-8") + "</script>\n"]

    parts.append(render([base[1]]))  # the masking note (st.info)
    # header: sidebar company selector + KPI cards for that company
    parts.append(f'<div class="pf-filters">\n{dropdown("fin_company", "Company (KPI cards)", COMPANIES)}\n</div>')
    parts.append(variants("inputs.fin_company.value",
                          {c: render(cap(c)[4:6]) for c in COMPANIES}))

    tabs = []
    for name in TAB_ORDER:
        if name == "5-Year Trend":
            pre, _, _ = split_widget(tab(base, name))
            body = render(pre) + f'\n\n<div class="pf-filters">\n{dropdown("trend_kpi", "KPI", KPIS)}\n</div>\n\n'
            body += variants("inputs.trend_kpi.value",
                             {k: render(split_widget(tab(cap("PixFlow", k), name))[2], special=lambda e, k=k: chart_for(e, k))
                              for k in KPIS})
        elif name in ("Cost Breakdown", "Clients & Volume"):
            key = "cost_company" if name == "Cost Breakdown" else "cv_company"
            pre, _, _ = split_widget(tab(base, name))
            body = render(pre) + f"\n\n{buttons(key, 'Company', COMPANIES)}\n\n"
            body += variants(f"inputs.{key}",
                             {c: render(split_widget(tab(cap(c), name))[2], special=lambda e, c=c: chart_for(e, c))
                              for c in COMPANIES})
        elif name == "Data":
            pre, _, post = split_widget(tab(base, name))
            body = render(pre) + f'\n\n<div class="pf-filters">\n{dropdown("data_company", "Company", COMPANIES)}\n</div>\n\n'
            body += render([post[0]]) + "\n\n<DataTable data={fin_yearly_pivot} rows=20>\n<Column id=kpi />\n" + \
                "\n".join(f'<Column id="{y}" fmt="#,##0" />' for y in range(2025, 2030)) + "\n</DataTable>\n\n"
            body += render([post[2]]) + "\n\n<DataTable data={fin_scenario_pivot} rows=20>\n<Column id=kpi />\n" + \
                "\n".join(f'<Column id={s} fmt="#,##0" />' for s in ("Conservative", "Pessimistic", "Optimistic")) + \
                "\n</DataTable>"
        else:  # static tabs: Scenario Comparison, Plan vs. Actual
            body = render(tab(base, name), special=lambda e: chart_for(e, "PixFlow"))
        tabs.append(f'<Tab label={js(name)}>\n\n{body}\n\n</Tab>')
    parts.append("<Tabs>\n" + "\n".join(tabs) + "\n</Tabs>")
    return "\n\n".join(parts) + "\n"
