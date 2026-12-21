"""Odoo 20 static module validator for e:\\Odoo\\custom_addons.

Usage:
    python.exe e:\\Odoo\\custom_addons\\.agents\\scripts\\check_module.py employee_attendance
    python.exe e:\\Odoo\\custom_addons\\.agents\\scripts\\check_module.py contact_extension hr_extension
    python.exe e:\\Odoo\\custom_addons\\.agents\\scripts\\check_module.py --all
"""

import ast
import csv
import os
import py_compile
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from lxml import etree as lxml_etree
except ImportError:
    lxml_etree = None

CUSTOM_ADDONS = Path(r"e:\Odoo\custom_addons")
RNG_DIR = Path(r"C:\Program Files\Odoo 20.0.20261210\server\odoo\addons\base\rng")
EXPECTED_ACCESS_HEADER = ["id", "name", "model_id", "group_id/id", "operation", "domain"]

RNG_MAP = {
    "list": "list_view.rng",
    "search": "search_view.rng",
    "calendar": "calendar_view.rng",
    "graph": "graph_view.rng",
    "pivot": "pivot_view.rng",
}


def load_rng_validators():
    validators = {}
    if not lxml_etree or not RNG_DIR.exists():
        return validators
    for tag, filename in RNG_MAP.items():
        rng_path = RNG_DIR / filename
        if rng_path.exists():
            validators[tag] = lxml_etree.RelaxNG(lxml_etree.parse(str(rng_path)))
    return validators


def check_manifest(mod_dir: Path, errors: list[str]):
    manifest_path = mod_dir / "__manifest__.py"
    if not manifest_path.exists():
        errors.append(f"Missing __manifest__.py in {mod_dir}")
        return
    try:
        manifest = ast.literal_eval(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"__manifest__.py parse error: {exc}")
        return

    for rel_path in manifest.get("data", []):
        if not (mod_dir / rel_path).exists():
            errors.append(f"Manifest data file missing: {rel_path}")

    mod_prefix = f"{mod_dir.name}/"
    for bundle, entries in manifest.get("assets", {}).items():
        for entry in entries:
            if isinstance(entry, str) and entry.startswith(mod_prefix) and "*" not in entry:
                if not (CUSTOM_ADDONS / entry).exists():
                    errors.append(f"Manifest asset missing ({bundle}): {entry}")


def check_python_files(mod_dir: Path, errors: list[str], warnings: list[str]):
    for py_file in sorted(mod_dir.rglob("*.py")):
        rel = py_file.relative_to(mod_dir)
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Python syntax error in {rel}: {exc.msg}")
            continue

        text = py_file.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if re.search(r"\b_sql_constraints\s*=", line):
                errors.append(f"{rel}:{idx} uses legacy _sql_constraints (use models.Constraint)")
            if re.search(r"type\s*=\s*['\"]json['\"]", line):
                errors.append(f"{rel}:{idx} uses type='json' (use type='jsonrpc' in Odoo 20)")
            if re.search(r"['\"]ir\.(model\.access|rule)['\"]", line):
                warnings.append(f"{rel}:{idx} references legacy ir.model.access/ir.rule (use ir.access)")


def check_access_csv(mod_dir: Path, errors: list[str]):
    csv_path = mod_dir / "security" / "ir.access.csv"
    legacy_csv = mod_dir / "security" / "ir.model.access.csv"
    if legacy_csv.exists():
        errors.append("Legacy file security/ir.model.access.csv found (use security/ir.access.csv)")
    if not csv_path.exists():
        return

    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        errors.append("security/ir.access.csv is empty")
        return
    if rows[0] != EXPECTED_ACCESS_HEADER:
        errors.append(
            f"security/ir.access.csv header mismatch: got {rows[0]}, expected {EXPECTED_ACCESS_HEADER}"
        )
    for idx, row in enumerate(rows[1:], 2):
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) != 6:
            errors.append(f"security/ir.access.csv:{idx} has {len(row)} columns (expected 6)")


def check_xml_files(mod_dir: Path, rng_validators: dict, errors: list[str], warnings: list[str]):
    for xml_file in sorted(mod_dir.rglob("*.xml")):
        rel = xml_file.relative_to(mod_dir)
        is_owl = "static" in rel.parts and "src" in rel.parts

        try:
            ET.parse(str(xml_file))
        except ET.ParseError as exc:
            errors.append(f"XML parse error in {rel}: {exc}")
            continue

        text = xml_file.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            if "<!--" in line and "-->" in line and line.strip().startswith("<!--"):
                continue
            if re.search(r"\bt-esc\s*=", line):
                errors.append(f"{rel}:{idx} uses legacy t-esc (use t-out in Odoo 20)")
            if "decoration-secondary" in line:
                errors.append(f"{rel}:{idx} uses invalid decoration-secondary (use decoration-muted)")
            if re.search(r'name\s*=\s*["\']report_file["\']', line):
                errors.append(f"{rel}:{idx} uses removed field report_file on ir.actions.report")
            if re.search(r'model\s*=\s*["\']ir\.(rule|model\.access)["\']', line):
                errors.append(f"{rel}:{idx} uses legacy model ir.rule/ir.model.access (use ir.access)")
            if not is_owl and re.search(r"<tree[\s>]", line):
                errors.append(f"{rel}:{idx} uses legacy <tree> tag (use <list> in Odoo 20)")
            if is_owl:
                if re.search(r"(?<![.\w])state\.", line):
                    errors.append(f"{rel}:{idx} uses bare state.* in OWL 3 template (prefix with this.state.)")
                if re.search(r"\bt-model\s*=", line):
                    warnings.append(f"{rel}:{idx} uses t-model= (use t-model.proxy= for proxy() state in OWL 3)")

        if not is_owl and rng_validators:
            try:
                doc = lxml_etree.parse(str(xml_file))
                for record in doc.xpath("//record[@model='ir.ui.view']"):
                    if record.xpath("./field[@name='inherit_id']"):
                        continue
                    for arch in record.xpath("./field[@name='arch']"):
                        for child in arch:
                            if child.tag in rng_validators:
                                try:
                                    rng_validators[child.tag].assertValid(child)
                                except lxml_etree.DocumentInvalid as exc:
                                    rec_id = record.get("id", "<no-id>")
                                    errors.append(f"RNG validation failed ({rel}, {rec_id}, <{child.tag}>): {exc}")
            except Exception as exc:
                warnings.append(f"RNG check skipped for {rel}: {exc}")


def check_module(mod_dir: Path, rng_validators: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    check_manifest(mod_dir, errors)
    check_python_files(mod_dir, errors, warnings)
    check_access_csv(mod_dir, errors)
    check_xml_files(mod_dir, rng_validators, errors, warnings)
    return errors, warnings


def resolve_targets(args: list[str]) -> list[Path]:
    if not args or "--all" in args:
        return sorted(
            p for p in CUSTOM_ADDONS.iterdir()
            if p.is_dir() and (p / "__manifest__.py").exists()
        )
    targets = []
    for arg in args:
        candidate = Path(arg)
        if not candidate.is_absolute():
            candidate = CUSTOM_ADDONS / arg
        targets.append(candidate)
    return targets


def main():
    targets = resolve_targets(sys.argv[1:])
    if not targets:
        print("No Odoo modules found to validate.")
        sys.exit(1)

    rng_validators = load_rng_validators()
    if not rng_validators:
        print("[WARN] Odoo 20 RNG validators unavailable; skipping RNG schema checks.")

    total_errors = 0
    for mod_dir in targets:
        if not mod_dir.is_dir():
            print(f"[FAIL] Module directory not found: {mod_dir}")
            total_errors += 1
            continue
        errors, warnings = check_module(mod_dir, rng_validators)
        status = "PASS" if not errors else "FAIL"
        print(f"[{status}] {mod_dir.name} ({len(errors)} error(s), {len(warnings)} warning(s))")
        for err in errors:
            print(f"  ERROR: {err}")
        for warn in warnings:
            print(f"  WARN:  {warn}")
        total_errors += len(errors)

    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
