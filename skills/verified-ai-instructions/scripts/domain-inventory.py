"""Build the inventory of ONE domain of a semantic model from its reports' metadata.

Input: the report-metadata extract of every report that belongs to the domain — `extract.json`
(preferred) or the `report-metadata.xlsx` workbook with the sheets "Measures", "Dimensions" and
"Slicers & filters" (needs openpyxl) — and, optionally, the model's TMDL folder.

Output (in --out):
  domain-inventory.md        the measures, dimensions and slicers/filters the domain's reports use,
                             with how often and where; fields the model does not have; and, with
                             --model, the measures/columns those measures depend on.
  ai-data-schema.draft.json  a DRAFT field list for "Prep data for AI > Simplify the data schema":
                             fields the domain uses (plus their dependencies) Visible, the rest of
                             the model Hidden (only with --model). A draft to review, not to apply
                             blindly: the report shows what people look at, not what they ask.

It never writes into the model and never queries data. Usage:

  python domain-inventory.py --domain Sales report1.extract.json report2.extract.json \
      --model path/to/Model.SemanticModel --out out/sales
"""
import argparse, json, os, re, sys
from collections import defaultdict

# ---------------------------------------------------------------- reading the report metadata

def _field_key(table, name):
    return (table or "", name or "")

def load_extract_json(path):
    """Return (measures, columns, filters) rows from one extract.json."""
    with open(path, encoding="utf-8-sig") as f:
        doc = json.load(f)
    report = (doc.get("source") or {}).get("report") or os.path.basename(path)
    measures, columns, filters = [], [], []

    def add_field(fd, page, visual):
        members = fd.get("members") or []
        if fd.get("field_parameter") and members:
            for m in members:
                row = {"report": report, "page": page, "visual": visual,
                       "table": m.get("table"), "name": m.get("name"),
                       "role": f"{fd.get('role')} (field parameter {fd.get('field_parameter')})",
                       "in_model": fd.get("in_model")}
                (measures if m.get("kind") == "Measure" else columns).append(row)
            return
        row = {"report": report, "page": page, "visual": visual, "table": fd.get("table"),
               "name": fd.get("name"), "role": fd.get("role"), "in_model": fd.get("in_model")}
        if fd.get("is_measure") or fd.get("kind") == "Measure":
            measures.append(row)
        elif fd.get("kind") in ("Column", "HierarchyLevel", "Aggregation"):
            columns.append(row)

    def add_filter(flt, page, visual):
        filters.append({"report": report, "page": page, "visual": visual,
                         "scope": flt.get("scope"), "field": flt.get("field"),
                         "table": flt.get("table"), "name": flt.get("column"),
                         "kind": flt.get("kind"), "predicate": flt.get("predicate")})

    for flt in doc.get("report_filters") or []:
        add_filter(flt, "(report)", "")
    for page in doc.get("pages") or []:
        pname = page.get("name") or page.get("id")
        for flt in page.get("filters") or []:
            add_filter(flt, pname, "")
        for v in page.get("visuals") or []:
            vname = v.get("title") or v.get("id")
            for fd in v.get("fields") or []:
                add_field(fd, pname, vname)
            for flt in v.get("filters") or []:
                add_filter(flt, pname, vname)
            if v.get("is_slicer"):
                sel = (v.get("selection") or {}).get("text")
                for fd in v.get("fields") or []:
                    if fd.get("usage", "projection") != "projection" or fd.get("is_measure"):
                        continue
                    filters.append({"report": report, "page": pname, "visual": vname,
                                    "scope": "slicer", "field": f"{fd.get('table')}[{fd.get('name')}]",
                                    "table": fd.get("table"), "name": fd.get("name"),
                                    "kind": fd.get("kind"),
                                    "predicate": v.get("composed_predicate") or
                                                 (f"saved selection: {sel}" if sel else "no saved selection")})
    params = {fp.get("table") for fp in doc.get("field_parameters") or [] if fp.get("table")}
    return measures, columns, filters, params

def load_workbook(path):
    try:
        import openpyxl
    except ImportError:
        sys.exit("ERROR: reading .xlsx needs openpyxl (pip install openpyxl), or pass extract.json")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    report = os.path.splitext(os.path.basename(path))[0]

    def rows(sheet):
        if sheet not in wb.sheetnames:
            return []
        it = wb[sheet].iter_rows(values_only=True)
        head = [str(h) if h is not None else "" for h in next(it, [])]
        return [dict(zip(head, r)) for r in it]

    measures = [{"report": report, "page": r.get("Page"), "visual": r.get("Visual title") or r.get("Visual id"),
                 "table": r.get("Table"), "name": r.get("Measure"), "role": r.get("Role"),
                 "in_model": r.get("In model")} for r in rows("Measures") if r.get("Measure")]
    columns = []
    for r in rows("Dimensions"):
        base = {"report": report, "page": r.get("Page"),
                "visual": r.get("Visual title") or r.get("Visual id"), "role": r.get("Role"),
                "in_model": r.get("In model")}
        members = r.get("Members (label = field)")
        if r.get("Field parameter") and members:
            # "Month = Date[Month]; Quarter = Date[Quarter]"
            for part in str(members).split(";"):
                m = re.search(r"=\s*(.+?)\[(.+?)\]\s*$", part.strip())
                if m:
                    columns.append(dict(base, table=m.group(1).strip("' "), name=m.group(2),
                                        role=f"{r.get('Role')} (field parameter {r.get('Field parameter')})"))
            continue
        if r.get("Column"):
            columns.append(dict(base, table=r.get("Table"), name=r.get("Column")))
    filters = []
    for r in rows("Slicers & filters"):
        fld = r.get("Field") or ""
        m = re.match(r"^'?(.+?)'?\[(.+)\]$", str(fld))
        filters.append({"report": report, "page": r.get("Page"), "visual": r.get("Visual title") or "",
                        "scope": r.get("Scope"), "field": fld,
                        "table": m.group(1) if m else None, "name": m.group(2) if m else None,
                        "kind": None,
                        "predicate": r.get("Composed predicate") or r.get("Saved selection")})
    params = {r.get("Table") for r in rows("Dimensions") if r.get("Field parameter") and r.get("Table")}
    return measures, columns, filters, params

# ---------------------------------------------------------------- reading the model (TMDL)

_OBJ = re.compile(r"^\t(measure|column|calculationItem)\s+('(?:[^']|'')+'|[^=\s]+)\s*(=\s*(.*))?$")
_TABLE = re.compile(r"^table\s+('(?:[^']|'')+'|\S+)")

def _unquote(n):
    n = n.strip()
    return n[1:-1].replace("''", "'") if n.startswith("'") and n.endswith("'") else n

def load_model(model_dir):
    """Return {table: {"measures": {name: expr}, "columns": set}} from <Model>.SemanticModel."""
    tdir = os.path.join(model_dir, "definition", "tables")
    if not os.path.isdir(tdir):
        sys.exit(f"ERROR: no definition/tables folder under {model_dir}")
    model = {}
    for fn in sorted(os.listdir(tdir)):
        if not fn.endswith(".tmdl"):
            continue
        with open(os.path.join(tdir, fn), encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
        table, cur = None, None
        for ln in lines:
            m = _TABLE.match(ln)
            if m:
                table = _unquote(m.group(1))
                model.setdefault(table, {"measures": {}, "columns": set()})
                continue
            if table is None:
                continue
            m = _OBJ.match(ln)
            if m:
                kind, name = m.group(1), _unquote(m.group(2))
                if kind == "measure":
                    model[table]["measures"][name] = m.group(4) or ""
                    cur = (table, name)
                else:
                    if kind == "column":
                        model[table]["columns"].add(name)
                    cur = None
                continue
            if ln.startswith("\t") and not ln.startswith("\t\t"):
                cur = None   # another object at table level
            elif cur and ln.startswith("\t\t"):
                model[cur[0]]["measures"][cur[1]] += "\n" + ln.strip()
    return model

_REF = re.compile(r"(?:'((?:[^']|'')+)'|([A-Za-z_][\w ]*?))?\[([^\]]+)\]")

def dependencies(model, measures):
    """Close a set of (table, measure) over the measures and columns their DAX references."""
    where = {}
    for t, obj in model.items():
        for mname in obj["measures"]:
            where.setdefault(mname, t)
    seen_m, cols, todo = set(), set(), list(measures)
    while todo:
        t, m = todo.pop()
        if (t, m) in seen_m:
            continue
        seen_m.add((t, m))
        expr = model.get(t, {}).get("measures", {}).get(m, "")
        for q, plain, ref in _REF.findall(expr):
            tbl = _unquote(f"'{q}'") if q else (plain.strip() or None)
            if tbl and tbl in model and ref in model[tbl]["columns"]:
                cols.add((tbl, ref))
            elif tbl and tbl in model and ref in model[tbl]["measures"]:
                todo.append((tbl, ref))
            elif not tbl and ref in where:
                todo.append((where[ref], ref))
    return seen_m, cols

# ---------------------------------------------------------------- output

def summarize(rows):
    agg = defaultdict(lambda: {"uses": 0, "pages": set(), "roles": set(), "in_model": set()})
    for r in rows:
        a = agg[_field_key(r.get("table"), r.get("name"))]
        a["uses"] += 1
        a["pages"].add(f"{r.get('report')} › {r.get('page')}")
        if r.get("role"):
            a["roles"].add(str(r["role"]))
        if r.get("in_model"):
            a["in_model"].add(str(r["in_model"]))
    return sorted(agg.items(), key=lambda kv: (-kv[1]["uses"], kv[0]))

def _md_table(head, body):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in body:
        out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |")
    return out

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inputs", nargs="+", help="extract.json or report-metadata.xlsx, one per report")
    ap.add_argument("--domain", required=True, help="domain name, e.g. Sales")
    ap.add_argument("--model", help="the <Model>.SemanticModel folder (TMDL)")
    ap.add_argument("--out", default=".", help="output folder")
    a = ap.parse_args(argv)

    measures, columns, filters, params = [], [], [], set()
    for p in a.inputs:
        if not os.path.isfile(p):
            print(f"ERROR: input not found: {p}", file=sys.stderr)
            return 2
        try:
            m, c, f, fp = load_workbook(p) if p.lower().endswith(".xlsx") else load_extract_json(p)
        except Exception as e:  # a corrupt workbook raises zipfile/openpyxl errors
            print(f"ERROR: {p} is not a report-metadata extract ({e.__class__.__name__}: {e})", file=sys.stderr)
            return 2
        if not (m or c or f):
            print(f"WARNING: {p} has no measures, columns or filters: is it the right file?", file=sys.stderr)
        measures += m; columns += c; filters += f; params |= fp
    # field parameter tables are report mechanics: their members are listed, the table itself is not
    columns = [r for r in columns if r.get("table") not in params]
    # a slicer's own field is already counted as a visual field; only real filters add uses
    filters_fields = [r for r in filters if r.get("kind") != "Measure" and r.get("name")
                      and r.get("table") not in params and r.get("scope") != "slicer"]
    model = load_model(a.model) if a.model else None

    used_m = summarize(measures)
    used_c = summarize(columns + filters_fields)
    missing = sorted({f"{t}[{n}]" for (t, n), v in used_m + used_c
                      if (model is not None and (t not in model or (n not in model[t]["measures"]
                          and n not in model[t]["columns"])))
                      or (model is None and "MISSING" in v["in_model"])})

    dep_m, dep_c = set(), set()
    if model is not None:
        dep_m, dep_c = dependencies(model, [k for k, _ in used_m if k[0] in model])
        dep_m -= {k for k, _ in used_m}
        dep_c -= {k for k, _ in used_c}

    os.makedirs(a.out, exist_ok=True)
    md = [f"# Domain inventory — {a.domain}", "",
          f"From {len(a.inputs)} report extract(s). Draft input for the domain's AI instructions and",
          "AI data schema: every line still has to be verified against the model and its data.", "",
          "## Measures the domain's reports use", ""]
    def in_model(t, n, v):
        return "MISSING" if f"{t}[{n}]" in missing else "yes"

    md += _md_table(["Measure", "In model", "Uses", "Roles", "Where"],
                    [(f"{t}[{n}]", in_model(t, n, v), v["uses"], ", ".join(sorted(v["roles"])),
                      "; ".join(sorted(v["pages"]))) for (t, n), v in used_m])
    md += ["", "## Dimensions (columns in visuals, slicers and filters)", ""]
    md += _md_table(["Column", "In model", "Uses", "Roles", "Where"],
                    [(f"{t}[{n}]", in_model(t, n, v), v["uses"], ", ".join(sorted(v["roles"])),
                      "; ".join(sorted(v["pages"]))) for (t, n), v in used_c])
    md += ["", "## Slicers and filters (saved selections and predicates)", ""]
    md += _md_table(["Scope", "Field", "Where", "Predicate / selection"],
                    [(r.get("scope"), r.get("field"), f"{r.get('report')} › {r.get('page')}"
                      + (f" › {r['visual']}" if r.get("visual") else ""), r.get("predicate") or "")
                     for r in filters])
    if model is not None:
        md += ["", "## Dependencies to keep visible (referenced by the measures above)", ""]
        md += [f"- measure {t}[{n}]" for t, n in sorted(dep_m)] or ["- none"]
        md += [f"- column {t}[{n}]" for t, n in sorted(dep_c)]
    if params:
        md += ["", "## Field parameters (report mechanics: keep their tables hidden in the schema)", ""]
        md += [f"- {p}" for p in sorted(params)]
    md += ["", "## Fields the model does not have", ""]
    md += [f"- {x}" for x in missing] or ["- none"]
    md += ["", "## Not decided by this file", "",
           "- Which questions the domain answers that no visual shows (ask the domain owner).",
           "- Business definitions, default period, quarter convention, currency: verify in the data.",
           "- Out-of-scope domains: name them in the instructions; the reports cannot tell you."]
    with open(os.path.join(a.out, "domain-inventory.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    if model is not None:
        vis_m = {k for k, _ in used_m} | dep_m
        vis_c = {k for k, _ in used_c} | dep_c
        tables = []
        for t in sorted(model):
            cols = [{"name": c, "visibility": "Visible" if (t, c) in vis_c else "Hidden"}
                    for c in sorted(model[t]["columns"])]
            mes = [{"name": m, "visibility": "Visible" if (t, m) in vis_m else "Hidden"}
                   for m in sorted(model[t]["measures"])]
            any_vis = t not in params and any(x["visibility"] == "Visible" for x in cols + mes)
            if t in params:
                for x in cols + mes:
                    x["visibility"] = "Hidden"
            entry = {"name": t, "visibility": "Visible" if any_vis else "Hidden"}
            if cols:
                entry["columns"] = cols
            if mes:
                entry["measures"] = mes
            tables.append(entry)
        schema = {"_comment": f"DRAFT for domain '{a.domain}'. Review, then apply in Prep data for AI.",
                  "tables": tables}
        with open(os.path.join(a.out, "ai-data-schema.draft.json"), "w", encoding="utf-8") as f:
            json.dump(schema, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print(f"{a.domain}: {len(used_m)} measures, {len(used_c)} columns, {len(filters)} filters/slicers, "
          f"{len(missing)} missing from the model -> {a.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
