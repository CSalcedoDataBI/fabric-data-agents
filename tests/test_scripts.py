"""Tests for the verified-ai-instructions scripts, on synthetic Contoso data only."""
import importlib.util, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "verified-ai-instructions", "scripts")
MODEL = os.path.join(ROOT, "examples", "contoso-retail", "model", "ContosoRetail.SemanticModel")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "contoso-margin.extract.json")


def _load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_domain_inventory_lists_fields_dependencies_and_gaps(tmp_path):
    di = _load("domain-inventory")
    assert di.main(["--domain", "Margin", FIXTURE, "--model", MODEL, "--out", str(tmp_path)]) == 0
    md = (tmp_path / "domain-inventory.md").read_text(encoding="utf-8")
    # field parameter members are expanded, the parameter table is not a dimension
    assert "_Measures[Margin %]" in md and "_Measures[Gross Margin]" in md
    assert "| Metric Selector[" not in md
    # the slicer and the report filter are listed with their selection
    assert "saved selection: Online" in md and "DimDate[Year] in (2024)" in md
    # measures referenced by the used ones, and the columns under them, are dependencies
    assert "measure _Measures[Total Sales]" in md and "measure _Measures[Orders]" in md
    assert "column FactSales[NetPrice]" in md
    # a field the model does not have is reported, never silently kept
    assert "- _Measures[Returns Rate]" in md

    schema = json.loads((tmp_path / "ai-data-schema.draft.json").read_text(encoding="utf-8"))
    vis = {(t["name"], o["name"]): o["visibility"]
           for t in schema["tables"] for o in t.get("columns", []) + t.get("measures", [])}
    assert vis[("_Measures", "Margin %")] == "Visible"
    assert vis[("_Measures", "Total Cost")] == "Visible"          # dependency of Gross Margin
    assert vis[("_Measures", "Sales per Customer")] == "Hidden"   # not used by this domain
    assert vis[("DimStore", "CountryName")] == "Hidden"
    assert vis[("FactSales", "Channel")] == "Visible"


def test_domain_inventory_without_model_writes_no_schema(tmp_path):
    di = _load("domain-inventory")
    assert di.main(["--domain", "Margin", FIXTURE, "--out", str(tmp_path)]) == 0
    assert (tmp_path / "domain-inventory.md").exists()
    assert not (tmp_path / "ai-data-schema.draft.json").exists()


def test_apply_instructions_round_trip(tmp_path):
    culture = tmp_path / "en-US.tmdl"
    culture.write_bytes(b"\xef\xbb\xbfcultureInfo en-US\n\n\tlinguisticMetadata =\n\t\t\t{\n"
                        b'\t\t\t  "Version": "4.2.0",\n\t\t\t  "CustomInstructions": "old"\n\t\t\t}\n')
    text = tmp_path / "instr.txt"
    text.write_text('## Ventas\n- Use [Total Sales]; "quoted" \\ back\n- Categoría', encoding="utf-8")
    script = os.path.join(SCRIPTS, "apply-instructions.py")
    r = subprocess.run([sys.executable, script, str(culture), str(text)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    raw = culture.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    body = raw.decode("utf-8-sig")
    assert "\\n- Use [Total Sales]; \\\"quoted\\\" \\\\ back" in body and "Categoría" in body


def test_apply_instructions_refuses_over_limit(tmp_path):
    culture = tmp_path / "c.tmdl"
    culture.write_text('{"CustomInstructions": ""}', encoding="utf-8")
    text = tmp_path / "t.txt"
    text.write_text("x" * 10001, encoding="utf-8")
    script = os.path.join(SCRIPTS, "apply-instructions.py")
    r = subprocess.run([sys.executable, script, str(culture), str(text)], capture_output=True, text=True)
    assert r.returncode == 1 and "limit" in r.stdout


def test_domain_inventory_missing_input_is_a_clean_error(tmp_path, capsys):
    di = _load("domain-inventory")
    assert di.main(["--domain", "X", str(tmp_path / "nope.json"), "--out", str(tmp_path)]) == 2
    assert "input not found" in capsys.readouterr().err


def test_domain_inventory_warns_on_empty_or_invalid_extract(tmp_path, capsys):
    di = _load("domain-inventory")
    empty = tmp_path / "empty.json"
    empty.write_text("{}", encoding="utf-8")
    assert di.main(["--domain", "X", str(empty), "--out", str(tmp_path)]) == 0
    assert "WARNING" in capsys.readouterr().err
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    assert di.main(["--domain", "X", str(bad), "--out", str(tmp_path)]) == 2
    assert "not a report-metadata extract" in capsys.readouterr().err


def test_domain_inventory_marks_missing_and_counts_a_slicer_once(tmp_path):
    di = _load("domain-inventory")
    assert di.main(["--domain", "Margin", FIXTURE, "--model", MODEL, "--out", str(tmp_path)]) == 0
    md = (tmp_path / "domain-inventory.md").read_text(encoding="utf-8")
    assert "| _Measures[Returns Rate] | MISSING |" in md
    assert "| FactSales[Channel] | yes | 1 |" in md


def test_domain_inventory_corrupt_workbook_is_a_clean_error(tmp_path, capsys):
    import pytest
    pytest.importorskip("openpyxl")
    di = _load("domain-inventory")
    bad = tmp_path / "bad.xlsx"
    bad.write_bytes(b"not a zip")
    assert di.main(["--domain", "X", str(bad), "--out", str(tmp_path)]) == 2
    assert "not a report-metadata extract" in capsys.readouterr().err
