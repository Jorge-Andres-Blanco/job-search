#!/usr/bin/env python3
"""Zero-dependency job-search Excel (.xlsx) and CSV tracker manager.

Maintains $JOB_SEARCH_DATA_DIR/tracker/applications.csv (default: ./private/tracker/)
and generates a formatted applications.xlsx workbook with an Applications sheet
and Scoring Rubric sheet.

Usage:
    python3 tracker/update_tracker.py --add-json path/to/entry.json
    python3 tracker/update_tracker.py --update-status "Acme Corp" "Data Analyst" --status "Interview"
    python3 tracker/update_tracker.py --rebuild
    python3 tracker/update_tracker.py --data-dir /path/to/private --rebuild
"""

import argparse
import csv
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.data_paths import get_data_dir  # noqa: E402

DATA_DIR = get_data_dir()
TRACKER_DIR = DATA_DIR / "tracker"
CSV_PATH = TRACKER_DIR / "applications.csv"
XLSX_PATH = TRACKER_DIR / "applications.xlsx"

COLUMNS = [
    ("Date", 12),
    ("Company", 18),
    ("Role", 26),
    ("Location", 18),
    ("Work Mode", 12),
    ("Link", 26),
    ("Source", 14),
    ("Status", 14),
    ("Follow-up Date", 14),
    ("Skills Demanded", 32),
    ("Skills Emphasized in CV", 32),
    ("CV Track & Version", 22),
    ("Cover Letter Reasons", 38),
    ("My Expectation", 18),
    ("Estimated Market Range", 22),
    ("Salary Estimate Source", 24),
    ("Skills Fit (0-10)", 14),
    ("Education Fit (0-10)", 16),
    ("Salary Fit (0-10)", 14),
    ("Location/Mode Fit (0-10)", 18),
    ("Growth Fit (0-10)", 14),
    ("Overall Fit (avg)", 15),
]

SCORE_COLS = [
    "Skills Fit (0-10)",
    "Education Fit (0-10)",
    "Salary Fit (0-10)",
    "Location/Mode Fit (0-10)",
    "Growth Fit (0-10)",
]

KEY_ALIASES = {
    "Skills Fit": "Skills Fit (0-10)",
    "Education Fit": "Education Fit (0-10)",
    "Salary Fit": "Salary Fit (0-10)",
    "Location/Mode Fit": "Location/Mode Fit (0-10)",
    "Growth Fit": "Growth Fit (0-10)",
    "Overall Fit": "Overall Fit (avg)",
}


def normalize_entry(entry: dict) -> dict:
    """Normalize known short key aliases to canonical column names and warn on unknown keys."""
    valid_cols = {c[0] for c in COLUMNS}
    normalized: dict = {}
    for k, v in entry.items():
        if k in valid_cols:
            normalized[k] = v
        elif k in KEY_ALIASES:
            canonical = KEY_ALIASES[k]
            if canonical not in entry:
                normalized[canonical] = v
        else:
            print(f"WARNING: Unknown tracker key ignored: {k!r}", file=sys.stderr)
    return normalized

RUBRIC_ROWS = [
    ["Score", "Meaning", "Guidance"],
    ["9-10", "Exceptional match", "Meets all hard requirements + most pluses; ideal mode, location, and growth."],
    ["7-8", "Strong match", "Meets core hard requirements with minor learnable gaps."],
    ["5-6", "Moderate / stretch", "Meets ~60-70% of core requirements; noticeable gap to address before interview."],
    ["3-4", "Weak match", "Missing multiple hard requirements or poor location/salary alignment."],
    ["0-2", "Poor match", "Fundamentally misaligned with career tracks or requirements."],
]


def col_letter(idx_1based: int) -> str:
    res = ""
    n = idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def compute_overall(row: dict) -> str:
    vals = []
    for col in SCORE_COLS:
        raw = str(row.get(col, "")).strip()
        if raw != "":
            try:
                vals.append(float(raw))
            except ValueError:
                pass
    if not vals:
        return ""
    return f"{sum(vals) / len(vals):.1f}"


def load_rows() -> list[dict]:
    if not CSV_PATH.exists():
        return []
    with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def clean_cell(val: object) -> str:
    if val is None:
        return ""
    return " ".join(str(val).replace("\r", " ").replace("\n", " ").split())


def save_csv(rows: list[dict]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [c[0] for c in COLUMNS]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            clean = {k: clean_cell(r.get(k, "")) for k in fieldnames}
            clean["Overall Fit (avg)"] = compute_overall(clean)
            writer.writerow(clean)


def build_sheet_xml(headers: list[str], widths: list[int], data_rows: list[list], numeric_cols: set[int]) -> str:
    cols_xml = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
        for i, w in enumerate(widths, start=1)
    )

    xml_rows = []
    # Header row (style 1)
    hdr_cells = []
    for c_idx, val in enumerate(headers, start=1):
        ref = f"{col_letter(c_idx)}1"
        hdr_cells.append(f'<c r="{ref}" t="inlineStr" s="1"><is><t>{escape(str(val))}</t></is></c>')
    xml_rows.append(f'<row r="1" ht="24" customHeight="1">{"".join(hdr_cells)}</row>')

    # Data rows (style 2 wrapped text, style 3 numeric)
    for r_idx, row_vals in enumerate(data_rows, start=2):
        cells = []
        for c_idx, val in enumerate(row_vals, start=1):
            ref = f"{col_letter(c_idx)}{r_idx}"
            sval = "" if val is None else str(val).strip()
            if c_idx in numeric_cols and sval != "":
                try:
                    float(sval)
                    cells.append(f'<c r="{ref}" s="3"><v>{sval}</v></c>')
                    continue
                except ValueError:
                    pass
            cells.append(f'<c r="{ref}" t="inlineStr" s="2"><is><t>{escape(sval)}</t></is></c>')
        xml_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    last_col = col_letter(len(headers))
    last_row = max(1, len(data_rows) + 1)

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView></sheetViews>'
        '<sheetFormatPr defaultRowHeight="20"/>'
        f'<cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(xml_rows)}</sheetData>'
        f'<autoFilter ref="A1:{last_col}{last_row}"/>'
        '</worksheet>'
    )


def build_xlsx(rows: list[dict]) -> None:
    headers = [c[0] for c in COLUMNS]
    widths = [c[1] for c in COLUMNS]
    numeric_cols = {i for i, (name, _) in enumerate(COLUMNS, start=1) if "(0-10)" in name or "(avg)" in name}

    app_data = []
    for r in rows:
        r_copy = dict(r)
        r_copy["Overall Fit (avg)"] = compute_overall(r_copy)
        app_data.append([r_copy.get(h, "") for h in headers])

    sheet1_xml = build_sheet_xml(headers, widths, app_data, numeric_cols)
    sheet2_xml = build_sheet_xml(RUBRIC_ROWS[0], [10, 22, 72], RUBRIC_ROWS[1:], set())

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>'
        '<sheet name="Applications" sheetId="1" r:id="rId1"/>'
        '<sheet name="Scoring Rubric" sheetId="2" r:id="rId2"/>'
        '</sheets>'
        '</workbook>'
    )

    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="10"/><name val="Arial"/></font>'
        '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border>'
        '<left style="thin"><color rgb="FFD9D9D9"/></left>'
        '<right style="thin"><color rgb="FFD9D9D9"/></right>'
        '<top style="thin"><color rgb="FFD9D9D9"/></top>'
        '<bottom style="thin"><color rgb="FFD9D9D9"/></bottom>'
        '<diagonal/>'
        '</border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="4">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="top"/></xf>'
        '</cellXfs>'
        '</styleSheet>'
    )

    XLSX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(XLSX_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1_xml)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2_xml)


def main() -> int:
    global DATA_DIR, TRACKER_DIR, CSV_PATH, XLSX_PATH
    parser = argparse.ArgumentParser(description="Update job-search tracker CSV and XLSX.")
    parser.add_argument("--data-dir", type=str, help="Override JOB_SEARCH_DATA_DIR (default: ./private).")
    parser.add_argument("--add-json", type=Path, help="Path to JSON file with a tracker row.")
    parser.add_argument("--update-status", nargs=2, metavar=("COMPANY", "ROLE"), help="Update status for Company + Role.")
    parser.add_argument("--status", type=str, help="New status value.")
    parser.add_argument("--follow-up", type=str, help="New follow-up date (YYYY-MM-DD).")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild XLSX from CSV.")
    args = parser.parse_args()

    DATA_DIR = get_data_dir(args.data_dir)
    TRACKER_DIR = DATA_DIR / "tracker"
    CSV_PATH = TRACKER_DIR / "applications.csv"
    XLSX_PATH = TRACKER_DIR / "applications.xlsx"

    rows = load_rows()

    if args.add_json:
        entry = normalize_entry(json.loads(args.add_json.read_text(encoding="utf-8")))
        # Upsert by Company + Role (case-insensitive)
        comp = str(entry.get("Company", "")).strip().lower()
        role = str(entry.get("Role", "")).strip().lower()
        replaced = False
        for i, r in enumerate(rows):
            if r.get("Company", "").strip().lower() == comp and r.get("Role", "").strip().lower() == role:
                rows[i] = {**r, **entry}
                replaced = True
                break
        if not replaced:
            rows.append(entry)
        save_csv(rows)
        build_xlsx(rows)
        print(f"{'Updated' if replaced else 'Added'} row for {entry.get('Company')} - {entry.get('Role')}. Total rows: {len(rows)}")
        return 0

    if args.update_status:
        comp, role = args.update_status[0].strip().lower(), args.update_status[1].strip().lower()
        found = False
        for r in rows:
            if r.get("Company", "").strip().lower() == comp and r.get("Role", "").strip().lower() == role:
                if args.status:
                    r["Status"] = args.status
                if args.follow_up:
                    r["Follow-up Date"] = args.follow_up
                found = True
                break
        if not found:
            print(f"No matching row found for {args.update_status[0]} - {args.update_status[1]}", file=sys.stderr)
            return 1
        save_csv(rows)
        build_xlsx(rows)
        print(f"Updated status for {args.update_status[0]} - {args.update_status[1]}.")
        return 0

    if args.rebuild or not XLSX_PATH.exists():
        save_csv(rows)
        build_xlsx(rows)
        print(f"Rebuilt {XLSX_PATH} ({len(rows)} rows).")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
