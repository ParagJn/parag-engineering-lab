"""Data analysis: a plain look at the uploaded data, with no dashboard story and no model call.

Same engine as the dashboard (every chart is a compiled panel with its SQL and an evidence-backed title), but
the selection is the standard exploratory set instead of a narrative: how big and how complete the data is, what
each column holds, how values are spread, what the records are made of, how groups compare, what moves
together and how things change over time. Deterministic: the same data always gives the same analysis.
"""

import itertools
import time

from fmt import compact, fmt_pct, fmt_range
from insights import _significance
from model import BOUND_NAME, dimensions
from panels import Ctx, compile_panel
from profile import q

SECTIONS = [
    ("time", "Over time", "How the number of records and the main measures move across the period."),
    ("categories", "What the records are made of", "How many records fall in each group of the main category columns."),
    ("distributions", "How values are spread", "The shape of each numeric column: the typical value, the spread and any extreme values."),
    ("groups", "How groups compare", "The average of the main measure in each group. Groups with few records are not ranked."),
    ("relationships", "What moves together", "Pairs of numeric columns that rise or fall together. This shows association, not cause."),
]
MAX_PER_SECTION = {"time": 3, "categories": 6, "distributions": 6, "groups": 3, "relationships": 3}


def _strength(r: float) -> str:
    a = abs(r)
    return "strong" if a >= 0.7 else "moderate" if a >= 0.5 else "weak"


def analyse(ds, scope: dict) -> dict:
    ctx = Ctx(ds, scope)
    cols = scope["columns"]
    profiles = {(c["table"], c["name"]): c for plist in (ds.state.get("profiles") or {}).values() for c in plist}

    nums = [m for m in ctx.measures.values() if m["agg"] in ("sum", "avg") and not BOUND_NAME.search(m["name"])]
    nums.sort(key=lambda m: bool(m.get("lookup")))  # the file's own measures before attributes joined from lookups
    dims = dimensions(scope)
    # a column that repeats another one (same label, same summary) is the same chart twice
    seen_cols: set = set()

    def fresh(items: list[dict]) -> list[dict]:
        out = []
        for it in items:
            c = ctx.cols.get(it["name"]) or {}
            st = c.get("stats") or {}
            key = (it["label"].strip().lower(), st.get("min"), st.get("max"), st.get("mean"), c.get("distinct"))
            if key in seen_cols:
                continue
            seen_cols.add(key)
            out.append(it)
        return out

    nums = fresh(nums)
    seen_cols.clear()
    dims = fresh(dims)

    panels: list[dict] = []
    by_section: dict[str, list[str]] = {k: [] for k, _, _ in SECTIONS}

    def add(section: str, recipe: dict):
        if len(by_section[section]) >= MAX_PER_SECTION[section]:
            return
        try:
            p = compile_panel(ctx, recipe)
        except Exception as err:  # one chart that can't be drawn never blocks the analysis
            print(f"[analysis] skipped {recipe}: {err}", flush=True)
            return
        if not (p.get("data") or {}).get("rows"):
            return
        st = p.get("stats") or {}
        if p["chart"] == "histogram" and (st.get("q1") == st.get("q3") or st.get("p90") == st.get("q1") and st.get("median") == st.get("q1")):
            return  # almost every value is the same: a one-bar chart says nothing
        if any(q["title"] == p["title"] and q["chart"] == p["chart"] for q in panels):
            return  # the same finding twice adds nothing
        p["id"] = f"a{len(panels) + 1}"
        p["section"] = section
        panels.append(p)
        by_section[section].append(p["id"])

    if scope.get("time"):
        add("time", {"kind": "timeseries", "measure": "__records"})
        for m in nums[:2]:
            add("time", {"kind": "timeseries", "measure": m["name"]})

    for d in dims[:6]:
        add("categories", {"kind": "breakdown", "measure": "__records", "dim": d["name"], "top_n": 10})
    for m in nums[:6]:
        add("distributions", {"kind": "distribution", "measure": m["name"]})

    group_dims = [d for d in dims if 3 <= d["distinct"] <= 25]
    if nums:
        lead = nums[0]
        ctx.measures[lead["name"]] = {**lead, "agg": "avg", "kind": "avg"}  # compare groups by the average, not the sum
        for d in group_dims[:3]:
            add("groups", {"kind": "breakdown", "measure": lead["name"], "dim": d["name"], "top_n": 10})

    relationships = []
    pool = nums[:8]
    pairs = list(itertools.combinations(pool, 2))
    if pairs:
        sql = "SELECT " + ", ".join(f"corr({q(a['name'])}, {q(b['name'])})" for a, b in pairs) + f" FROM {q(scope['view'])}"
        try:
            row = ds.con.execute(sql).fetchone()
        except Exception as err:
            print(f"[analysis] correlations failed: {err}", flush=True)
            row = [None] * len(pairs)
        found = sorted(((abs(r), r, a, b) for r, (a, b) in zip(row, pairs)
                        if r is not None and r == r and abs(r) >= 0.3 and a["label"].strip().lower() != b["label"].strip().lower()),
                       key=lambda t: -t[0])
        for _, r, a, b in found[:6]:
            relationships.append({"x": a["label"], "y": b["label"], "r": round(r, 2), "strength": _strength(r)})
        for _, r, a, b in found[:3]:
            add("relationships", {"kind": "scatter", "x": a["name"], "y": b["name"]})

    # ---- overview
    roles: dict[str, int] = {}
    for c in cols:
        roles[c["role"]] = roles.get(c["role"], 0) + 1
    completeness = 1 - (sum(c["missing_pct"] for c in cols) / len(cols)) if cols else 1
    meta_time = scope.get("time")
    period = None
    if meta_time:
        grain = "month" if meta_time.get("grain") in ("hour", "day", "week", "month") else meta_time.get("grain", "month")
        period = fmt_range(meta_time.get("min"), meta_time.get("max"), grain)

    observations = [{"text": f"{compact(scope['rows'])} records across {len(cols)} columns"
                             + (f", covering {period}" if period else "") + "."}]
    gappy = sorted((c for c in cols if c["missing_pct"] >= 0.2), key=lambda c: -c["missing_pct"])
    if gappy:
        worst = ", ".join(f"{c['label']} ({fmt_pct(c['missing_pct'])})" for c in gappy[:3])
        observations.append({"text": f"The data is {fmt_pct(completeness)} complete overall; the biggest gaps are in {worst}."})
    else:
        observations.append({"text": f"The data is {fmt_pct(completeness)} complete, with no column missing more than 20% of its values."})
    for c in cols:
        if c.get("unrated"):
            observations.append({"text": f"{compact(c['unrated'])} records have no {c['label'].lower()} (recorded as 0) and are left out of its figures."})
    seen = {o["text"] for o in observations}
    ranked = []
    for p in panels:
        try:
            ranked.append((_significance(p), p))
        except Exception:
            continue
    per_kind: dict[str, int] = {}
    for _, p in sorted(ranked, key=lambda t: -t[0]):
        if len(observations) >= 8:
            break
        kind = p["recipe"]["kind"]
        if p["title"] in seen or per_kind.get(kind, 0) >= (2 if kind in ("timeseries", "distribution") else 3):
            continue
        per_kind[kind] = per_kind.get(kind, 0) + 1
        seen.add(p["title"])
        observations.append({"text": p["title"], "panel": p["id"]})
    if scope["rows"] < 1000:
        observations.append({"text": f"With {compact(scope['rows'])} records, treat these patterns as indicative rather than conclusive."})

    columns = []
    for c in cols:
        prof = profiles.get((c.get("source"), c["name"]))
        top = []
        if prof and prof.get("top_values") and prof.get("count") and c["role"] in ("dimension", "flag"):
            top = [[str(v), n / prof["count"]] for v, n in prof["top_values"][:3]]
        columns.append({"name": c["name"], "label": c["label"], "role": c["role"], "dtype": c["dtype"], "unit": c.get("unit"),
                        "missing_pct": c["missing_pct"], "distinct": c.get("distinct"), "stats": c.get("stats") or {},
                        "top": top, "unrated": c.get("unrated", 0)})

    return {
        "scope": scope["id"], "label": scope["label"], "generated": time.time(),
        "overview": {"rows": scope["rows"], "columns": len(cols), "completeness": completeness, "period": period, "roles": roles},
        "observations": observations,
        "columns": columns,
        "relationships": relationships,
        "sections": [{"key": k, "heading": h, "blurb": b, "panels": by_section[k]} for k, h, b in SECTIONS if by_section[k]],
        "panels": {p["id"]: p for p in panels},
    }
