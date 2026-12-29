"""Builds pages/*.md from scripts/templates/*.md and the texts captured from the
Streamlit app (scripts/captured/*.json, made by capture_streamlit.py).

Placeholders in a template:
  @@COMMON@@                 shared JS helpers (templates/common.js)
  @@EV:<capture>:<a>[-<b>]@@ events a..b of a capture, rendered as HTML
                             (texts, KPI cards, captions, section titles)

    python scripts/build_pages.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
CAP = HERE / "captured"
TPL = HERE / "templates"
PAGES = HERE.parent / "pages"

PAGE_FILES = {
    "home.md": "index.md",
    "users.md": "users-and-ticket.md",
    "pix.md": "pix-traded.md",
    "chain.md": "blockchain.md",
    "fin.md": "financial-projections.md",
}

_cache: dict[str, list] = {}


def events(name: str) -> list[dict]:
    if name not in _cache:
        _cache[name] = json.loads((CAP / f"{name}.json").read_text(encoding="utf-8"))
    return _cache[name]


def svelte_safe(html: str) -> str:
    return html.replace("{", "&#123;").replace("}", "&#125;")


# The Evidence site has its filters inline above each modeled block, not in a sidebar.
WORDING = {
    "The sidebar filters don't apply to this block.": "The filters further down don't apply to this block.",
    "The sidebar filters apply from here down.": "The filters apply from here down.",
    "The sidebar filters don't apply to this block.": "The filters further down don't apply to this block.",
}


def md(text: str, inline: bool = False) -> str:
    text = text.replace("\\$", "$")
    for a, b in WORDING.items():
        text = text.replace(a, b)
    html = markdown.markdown(text, extensions=["sane_lists"])
    if inline and html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return svelte_safe(html)


def js(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def kpi_cards(cards: list[dict]) -> str:
    out = []
    for c in cards:
        d = {"label": c["label"], "value": c["value"]}
        if c.get("delta"):
            d["delta"] = c["delta"]
        if "positive" in c:
            d["positive"] = c["positive"] in (True, "True")
        out.append(d)
    return f"<KpiGrid cards={{{js(out)}}} />"


def render_one(e: dict, special=None) -> str:
    k = e["kind"]
    if special and k in ("chart", "dataframe", "widget"):
        return special(e)
    if k == "title":
        return f"<h1>{svelte_safe(e['text'])}</h1>"
    if k == "section":
        t = e["text"]
        if t.startswith("Real data"):
            return f'<SourceBanner kind="real" title={{{js(t)}}} />'
        if t.startswith("Modeled activity"):
            return f'<SourceBanner kind="synthetic" title={{{js(t)}}} />'
        return f"<h2>{svelte_safe(t)}</h2>"
    if k == "markdown":
        if e["text"].strip() == "---":
            return "<hr/>"
        if e["text"].lstrip().startswith("####"):
            return f"<h4>{md(e['text'].lstrip('# ').strip(), inline=True)}</h4>"
        return md(e["text"])
    if k == "caption":
        return f'<p class="pf-caption">{md(e["text"], inline=True)}</p>'
    if k in ("info", "warning"):
        return f'<PfCallout kind="{k}">{md(e["text"])}</PfCallout>'
    if k == "kpis":
        return kpi_cards(e["cards"])
    if k == "divider":
        return "<hr/>"
    if k == "period":
        return f'<span class="pf-period">{svelte_safe(e["text"])}</span>'
    return ""  # widgets, charts, dataframes: placed by hand in the templates


def render(evs: list[dict], depth: int = 0, special=None) -> str:
    """Renders events, wrapping runs of st.columns children in a CSS grid."""
    out, i = [], 0
    while i < len(evs):
        e = evs[i]
        key = e["path"][depth] if len(e["path"]) > depth else None
        if key and key.startswith("col"):
            n = int(key.split("/")[1])
            cols: dict[str, list] = {}
            while i < len(evs) and len(evs[i]["path"]) > depth and evs[i]["path"][depth].startswith("col"):
                cols.setdefault(evs[i]["path"][depth], []).append(evs[i])
                i += 1
            cells = "".join(f"<div>\n{render(cols.get(f'col{j + 1}/{n}', []), depth + 1, special)}\n</div>" for j in range(n))
            out.append(f'<div class="pf-grid{n if n in (2,) else "n"}" style="--cols:{n}">{cells}</div>')
            continue
        html = render_one(e, special)
        if html:
            out.append(html)
        i += 1
    return "\n\n".join(out)


def expand(match: re.Match) -> str:
    flat, name, rng = match.group(1) == "EVF", match.group(2), match.group(3)
    a, _, b = rng.partition("-")
    evs = events(name)[int(a): int(b or a) + 1]
    if flat:  # ignore st.columns placement (the template lays it out)
        evs = [{**e, "path": []} for e in evs]
    return render(evs)


NAV = [
    ("/", "Home"),
    ("/users-and-ticket", "Users & Ticket"),
    ("/pix-traded", "PIX Traded"),
    ("/blockchain", "Blockchain"),
    ("/financial-projections", "Financial Projections"),
]
SOURCES = {
    "users-and-ticket.md": "Real block: monthly aggregates, counts masked, rates kept real. Modeled block: synthetic transactions (fixed seed).",
    "pix-traded.md": "Real block: monthly aggregates, amounts masked, shares and take rates kept real. Modeled block: synthetic transactions (fixed seed).",
    "blockchain.md": "Real block: monthly aggregates, amounts masked, shares kept real. Modeled block: synthetic on-chain transactions (fixed seed).",
    "financial-projections.md": "Real financial models, company names fictionalized and every figure run through a random per-company operation before publishing.",
}
REPO_URL = "https://github.com/lucasboliv-coder/pix-analytics-portfolio"


def esc(t: str) -> str:
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace("{", "&#123;").replace("}", "&#125;").replace("$", "&#36;"))


def page_end(text: str, out: str) -> str:
    """Closing block: the page's SQL (collapsed), source note, prev/next links, stack line.
    Written without blank lines so markdown leaves the HTML untouched."""
    queries = re.findall(r"^```sql (\w+)\n(.*?)^```", text, flags=re.S | re.M)
    items = []
    for name, sql in queries:
        body = "\n".join(l for l in sql.rstrip().splitlines() if l.strip())
        items.append(f'<details class="pf-sql"><summary><code>{name}</code></summary><pre>{esc(body)}</pre></details>')
    idx = [u for u, _ in NAV].index("/" + out[:-3])
    prev, nxt = NAV[idx - 1], NAV[(idx + 1) % len(NAV)]
    return "\n\n" + "\n".join([
        '<section class="pf-end">',
        '<h2>Behind this page</h2>',
        f'<p class="pf-end-source"><strong>Data:</strong> {esc(SOURCES[out])}</p>',
        f'<details class="pf-details pf-sql-all"><summary>SQL queries ({len(items)}) — DuckDB, run in your browser</summary>',
        *items,
        '</details>',
        '<nav class="pf-pager">',
        f'<a href="{prev[0]}"><span>← Previous</span><strong>{esc(prev[1])}</strong></a>',
        f'<a class="next" href="{nxt[0]}"><span>Next →</span><strong>{esc(nxt[1])}</strong></a>',
        '</nav>',
        f'<p class="pf-caption pf-foot">PixFlow Analytics · Lucas Bastos · Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python. <a href="{REPO_URL}" target="_blank" rel="noopener">Source code on GitHub</a>.</p>',
        '</section>',
    ]) + "\n"


def build() -> None:
    common = (TPL / "common.js").read_text(encoding="utf-8")
    for tpl, out in PAGE_FILES.items():
        path = TPL / tpl
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8").replace("@@COMMON@@", common)
        text = re.sub(r"@@(EVF?):([^:@]+):([0-9]+(?:-[0-9]+)?)@@", expand, text)
        left = re.findall(r"@@[A-Z]+[^@]*@@", text)
        if left:
            raise SystemExit(f"{tpl}: unresolved placeholders {left}")
        if out in SOURCES:
            text += page_end(text, out)
        (PAGES / out).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", out)
    import build_fin
    fin = build_fin.build(common)
    fin += page_end(fin, "financial-projections.md")
    (PAGES / "financial-projections.md").write_text(fin, encoding="utf-8", newline="\n")
    print("wrote financial-projections.md")


if __name__ == "__main__":
    build()
