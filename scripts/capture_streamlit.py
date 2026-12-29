"""Runs the real Streamlit pages of the portfolio against a recording stand-in
for `streamlit`, so the Evidence site reuses every text, KPI card and caption
exactly as the app computes it (no retyping, no drift).

Each page runs once per combination of the widget values passed in, and the
events (in order, with the tab/column they sit in) go to
scripts/captured/<name>.json.

    python scripts/capture_streamlit.py
"""
from __future__ import annotations

import json
import re
import runpy
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "pix-analytics-portfolio"
OUT = HERE / "captured"
sys.path.insert(0, str(REPO))

EVENTS: list[dict] = []
STACK: list[str] = []
OVERRIDES: dict = {}


def _clean(text):
    return re.sub(r":material/[a-z_]+:\s*", "", text) if isinstance(text, str) else text


def rec(kind, **data):
    EVENTS.append({"kind": kind, "path": list(STACK), **{k: _clean(v) for k, v in data.items()}})


class Ctx:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        STACK.append(self.label)
        return self

    def __exit__(self, *a):
        STACK.pop()

    def __getattr__(self, name):          # col.markdown(...) etc.
        return getattr(fake, name)


def _widget(label, options=None, default=None, key=None, **_):
    k = key or label
    if k in OVERRIDES:
        val = OVERRIDES[k]
    elif options is not None:
        val = list(options)[0]
    else:
        val = default
    rec("widget", label=label, key=k, options=[str(o) for o in options] if options is not None else None,
        value=str(val))
    return val


fake = types.ModuleType("streamlit")
fake.title = lambda t, *a, **k: rec("title", text=t)
fake.header = lambda t, *a, **k: rec("header", text=t)
fake.subheader = lambda t, *a, **k: rec("subheader", text=t)
fake.markdown = lambda t, *a, **k: rec("markdown", text=t, html=bool(k.get("unsafe_allow_html")))
fake.write = lambda t, *a, **k: rec("markdown", text=str(t))
fake.caption = lambda t, *a, **k: rec("caption", text=t)
fake.info = lambda t, *a, **k: rec("info", text=t)
fake.warning = lambda t, *a, **k: rec("warning", text=t)
fake.divider = lambda *a, **k: rec("divider")
fake.link_button = lambda label, url, *a, **k: rec("link", label=label, url=url)
fake.page_link = lambda page, label=None, *a, **k: rec("page_link", page=page, label=label)
fake.dataframe = lambda df, *a, **k: rec("dataframe", columns=[str(c) for c in getattr(getattr(df, "data", df), "columns", [])])
fake.logo = lambda *a, **k: None
fake.set_page_config = lambda *a, **k: None


def _plotly(fig, *a, **k):
    d = fig.to_plotly_json()
    lay = d.get("layout", {})
    title = lay.get("title", {}).get("text") if isinstance(lay.get("title"), dict) else lay.get("title")
    rec("chart", title=title, traces=[{"type": t.get("type"), "name": t.get("name")} for t in d.get("data", [])])


fake.plotly_chart = _plotly
fake.selectbox = lambda label, options, index=0, key=None, **k: _widget(label, options, key=key)
fake.radio = lambda label, options, index=0, key=None, **k: _widget(label, options, key=key)
fake.date_input = lambda label, value=None, key=None, **k: _widget(label, None, value, key=key)
fake.slider = lambda label, min_value=None, max_value=None, value=None, key=None, **k: _widget(label, None, value, key=key)


def _columns(spec, *a, **k):
    n = spec if isinstance(spec, int) else len(spec)
    return [Ctx(f"col{i + 1}/{n}") for i in range(n)]


fake.columns = _columns
fake.tabs = lambda names: [Ctx("tab:" + _clean(n)) for n in names]
fake.container = lambda *a, key=None, **k: Ctx(f"container:{key}")
fake.expander = lambda label, *a, **k: Ctx("expander:" + _clean(label))


def _cache_data(fn=None, **_):
    if callable(fn):
        return fn
    return lambda f: f


fake.cache_data = _cache_data
fake.sidebar = types.SimpleNamespace(header=lambda t, *a, **k: rec("sidebar_header", text=t),
                                     date_input=fake.date_input, selectbox=fake.selectbox, slider=fake.slider,
                                     radio=fake.radio, markdown=fake.markdown)
sys.modules["streamlit"] = fake

import theme.style as style  # noqa: E402

style.kpi_grid = lambda cards: rec("kpis", cards=[{k: _clean(v) for k, v in c.items() if k != "icon"} for c in cards])
style.section_header = lambda icon, title: rec("section", text=title)
style.period_badge = lambda text: rec("period", text=text)
style.inject_css = lambda: None


def capture(name, page, overrides=None):
    EVENTS.clear()
    OVERRIDES.clear()
    OVERRIDES.update(overrides or {})
    runpy.run_path(str(REPO / "pages" / page), run_name="__main__")
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(EVENTS, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"{name}: {len(EVENTS)} events")


if __name__ == "__main__":
    import os
    os.chdir(REPO)
    from data_gen.financials import COMPANIES, HEADLINE_KPIS

    capture("home", "home.py")
    capture("users", "users_and_ticket.py")
    capture("pix", "pix_in_out.py")
    for d in ("In", "Out"):
        capture(f"pix_dir_{d}", "pix_in_out.py", {"Direction": d})
    capture("chain", "blockchain.py")
    for c in COMPANIES:
        for kpi in HEADLINE_KPIS:
            capture(f"fin__{c}__{kpi}", "financial_projections.py",
                    {"Company (KPI cards)": c, "trend_kpi": kpi, "cost_company": c, "cv_company": c,
                     "data_company": c})
