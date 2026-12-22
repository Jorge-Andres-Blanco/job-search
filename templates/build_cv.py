#!/usr/bin/env python3
"""Compile a structured CV JSON file into an ATS-friendly 1-page PDF, render a preview PNG, and run QA checks.

Usage:
    python3 templates/build_cv.py <input.json> <output.pdf> [--preview /tmp/cv_preview.png] [--no-preview] [--no-qa]
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def tex_escape(text: str) -> str:
    """Escape special LaTeX characters while preserving readable punctuation."""
    if not text:
        return ""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
        ("—", "---"),
        ("–", "--"),
        ("·", r"\textperiodcentered{}"),
    ]
    out = text
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def render_contact(contact_items: list) -> str:
    parts = []
    for item in contact_items:
        text = tex_escape(item["text"])
        url = item.get("url")
        if url:
            parts.append(rf"\href{{{url}}}{{\underline{{{text}}}}}")
        else:
            parts.append(text)
    return " \\,|\\, ".join(parts)


def render_latex(data: dict) -> str:
    layout = data.get("layout") or {}
    doc_font_pt = layout.get("doc_font_pt", 10)
    helvet_scale = layout.get("helvet_scale", 0.95)
    body_size = layout.get("body_size", "normalsize")
    contact_size = layout.get("contact_size", body_size)
    meta_size = layout.get("meta_size", "small")
    section_size = layout.get("section_size", "normalsize")
    margin_x = layout.get("margin_x", "0.55in")
    margin_y = layout.get("margin_y", "0.45in")
    section_space_pt = layout.get("section_space_pt", 6)
    item_sep_pt = layout.get("item_sep_pt", 1.5)
    entry_space_pt = layout.get("entry_space_pt", 4)

    body_cmd = rf"\{body_size}"
    contact_cmd = rf"\{contact_size}"
    meta_cmd = rf"\{meta_size}"
    section_cmd = rf"\{section_size}"

    lines = [
        rf"\documentclass[{doc_font_pt}pt,letterpaper]{{article}}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        rf"\usepackage[scaled={helvet_scale}]{{helvet}}",
        r"\renewcommand{\familydefault}{\sfdefault}",
        rf"\usepackage[left={margin_x},right={margin_x},top={margin_y},bottom={margin_y}]{{geometry}}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage{enumitem}",
        r"\usepackage{xcolor}",
        r"\pagestyle{empty}",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{0pt}",
        r"\newcommand{\cvsection}[1]{%",
        rf"  \vspace{{{section_space_pt}pt}}%",
        rf"  {{{section_cmd}\bfseries\MakeUppercase{{#1}}}}\par%",
        r"  \vspace{2pt}%",
        r"  \hrule height 0.7pt%",
        r"  \vspace{4pt}%",
        r"}",
        rf"\setlist[itemize]{{leftmargin=14pt, itemsep={item_sep_pt}pt, topsep=2pt, parsep=0pt, partopsep=0pt}}",
        r"\begin{document}",
        "",
        # Header
        rf"{{\LARGE\bfseries {tex_escape(data['name'])}}}\par",
        r"\vspace{3pt}",
        rf"{{\large\bfseries {tex_escape(data['subtitle'])}}}\par",
        r"\vspace{5pt}",
        rf"{{\centering {contact_cmd} {render_contact(data['contact'])}\par}}",
        r"\vspace{2pt}",
    ]

    # Professional Summary
    if data.get("summary"):
        lines.extend([
            r"\cvsection{Professional Summary}",
            rf"{body_cmd} {tex_escape(data['summary'])}\par",
        ])

    # Professional Experience
    if data.get("experience"):
        lines.append(r"\cvsection{Professional Experience}")
        for idx, exp in enumerate(data["experience"]):
            if idx > 0:
                lines.append(rf"\vspace{{{entry_space_pt}pt}}")
            lines.append(
                rf"{{{body_cmd}\bfseries {tex_escape(exp['title'])}}} \hfill {{{body_cmd} {tex_escape(exp['dates'])}}}\par"
            )
            sub_parts = []
            if exp.get("location"):
                sub_parts.append(tex_escape(exp["location"]))
            if exp.get("link_text") and exp.get("link_url"):
                sub_parts.append(
                    rf"\href{{{exp['link_url']}}}{{\underline{{{tex_escape(exp['link_text'])}}}}}"
                )
            if sub_parts:
                lines.append(rf"{{{meta_cmd} {' | '.join(sub_parts)}}}\par")
            if exp.get("bullets"):
                lines.append(rf"\begin{{itemize}}{body_cmd}")
                for b in exp["bullets"]:
                    lines.append(rf"  \item {tex_escape(b)}")
                lines.append(r"\end{itemize}")

    # Projects (optional)
    if data.get("projects"):
        lines.append(r"\cvsection{Projects}")
        for idx, proj in enumerate(data["projects"]):
            if idx > 0:
                lines.append(r"\vspace{3pt}")
            header_parts = [rf"\textbf{{{tex_escape(proj['title'])}}}"]
            if proj.get("meta"):
                header_parts.append(tex_escape(proj["meta"]))
            if proj.get("link_text") and proj.get("link_url"):
                header_parts.append(
                    rf"\href{{{proj['link_url']}}}{{\underline{{{tex_escape(proj['link_text'])}}}}}"
                )
            dates = tex_escape(proj.get("dates", ""))
            lines.append(
                rf"{{{body_cmd} {' | '.join(header_parts)}}} \hfill {{{body_cmd} {dates}}}\par"
            )
            if proj.get("bullets"):
                lines.append(rf"\begin{{itemize}}{body_cmd}")
                for b in proj["bullets"]:
                    lines.append(rf"  \item {tex_escape(b)}")
                lines.append(r"\end{itemize}")

    # Education
    if data.get("education"):
        lines.append(r"\cvsection{Education}")
        for idx, edu in enumerate(data["education"]):
            if idx > 0:
                lines.append(rf"\vspace{{{entry_space_pt}pt}}")
            lines.append(
                rf"{{{body_cmd}\bfseries {tex_escape(edu['degree'])}}} \hfill {{{body_cmd} {tex_escape(edu['dates'])}}}\par"
            )
            if edu.get("institution"):
                lines.append(rf"{{{body_cmd} {tex_escape(edu['institution'])}}}\par")
            if edu.get("details"):
                lines.append(rf"\begin{{itemize}}{body_cmd}")
                for d in edu["details"]:
                    lines.append(rf"  \item {tex_escape(d)}")
                lines.append(r"\end{itemize}")

    # Skills
    if data.get("skills"):
        lines.append(r"\cvsection{Skills}")
        lines.append(rf"\begin{{itemize}}{body_cmd}")
        for sk in data["skills"]:
            lines.append(
                rf"  \item \textbf{{{tex_escape(sk['category'])}:}} {tex_escape(sk['items'])}"
            )
        lines.append(r"\end{itemize}")

    # Certifications & Honors
    if data.get("certifications"):
        lines.append(r"\cvsection{Certifications \& Honors}")
        lines.append(rf"\begin{{itemize}}{body_cmd}")
        for cert in data["certifications"]:
            lines.append(rf"  \item {tex_escape(cert)}")
        lines.append(r"\end{itemize}")

    # Languages
    if data.get("languages"):
        lines.extend([
            r"\cvsection{Languages}",
            rf"{body_cmd} {tex_escape(data['languages'])}\par",
        ])

    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"


SECTION_HEADERS = {
    "PROFESSIONAL SUMMARY",
    "PROFESSIONAL EXPERIENCE",
    "PROJECTS",
    "EDUCATION",
    "SKILLS",
    "CERTIFICATIONS & HONORS",
    "LANGUAGES",
}

BULLET_CHARS = ("•", "·", "-", "◦", "∗", "\u2022", "\u00b7", "\u2217", "–")


def parse_len_pt(value: object, default_pt: float) -> float:
    """Parse a LaTeX length string (in/pt/cm/mm) into points."""
    if value is None:
        return default_pt
    s = str(value).strip().lower()
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*(in|pt|cm|mm)?$", s)
    if not m:
        return default_pt
    num = float(m.group(1))
    unit = m.group(2) or "pt"
    factors = {"pt": 1.0, "in": 72.0, "cm": 72.0 / 2.54, "mm": 72.0 / 25.4}
    return num * factors[unit]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _alpha_tokens(text: str) -> list[str]:
    return [t.lower() for t in re.findall(r"[A-Za-z0-9]+", text)]


def cluster_lines(words: list[dict], y_tol: float = 2.5) -> list[dict]:
    """Group bbox word dicts into top-to-bottom visual lines."""
    if not words:
        return []
    ordered = sorted(words, key=lambda w: (w["yMin"], w["xMin"]))
    groups: list[list[dict]] = []
    for w in ordered:
        if groups and abs(w["yMin"] - groups[-1][0]["yMin"]) <= y_tol:
            groups[-1].append(w)
        else:
            groups.append([w])
    lines = []
    for g in groups:
        g.sort(key=lambda w: w["xMin"])
        text = _norm(" ".join(w["text"] for w in g))
        lines.append({
            "yMin": min(w["yMin"] for w in g),
            "yMax": max(w["yMax"] for w in g),
            "xMin": min(w["xMin"] for w in g),
            "xMax": max(w["xMax"] for w in g),
            "words": g,
            "text": text,
        })
    return lines


def render_preview(output_pdf: Path, preview_path: Path) -> bool:
    """Render page 1 of output_pdf to a 150-DPI PNG preview using pdftoppm."""
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    stem = preview_path.with_suffix("") if preview_path.suffix.lower() == ".png" else preview_path
    proc = subprocess.run(
        ["pdftoppm", "-png", "-r", "150", "-singlefile", str(output_pdf), str(stem)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"WARNING: pdftoppm failed: {proc.stderr.strip()}", file=sys.stderr)
        return False
    actual = Path(f"{stem}.png")
    print(f"Preview PNG: {actual}")
    return True


def run_qa_checks(output_pdf: Path, data: dict, log_text: str) -> list[str]:
    """Run zero-dependency PDF layout & readability QA diagnostics via pdftotext -bbox."""
    warnings: list[str] = []

    # Overfull hbox check from pdflatex log
    overfull_pts = [
        float(m.group(1))
        for m in re.finditer(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", log_text)
        if float(m.group(1)) > 2.0
    ]
    if overfull_pts:
        msg = f"Overfull hboxes (>2pt): {len(overfull_pts)} (max {max(overfull_pts):.1f}pt)"
        warnings.append(msg)
        overfull_str = msg
    else:
        overfull_str = "none (OK)"

    proc = subprocess.run(
        ["pdftotext", "-bbox", str(output_pdf), "-"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        msg = f"pdftotext -bbox failed: {proc.stderr.strip()}"
        print(f"QA: WARNING: {msg}")
        return [msg]

    raw = proc.stdout
    start = raw.find("<doc>")
    end = raw.rfind("</doc>")
    if start == -1 or end == -1:
        msg = "Could not locate <doc>...</doc> in pdftotext -bbox output"
        print(f"QA: WARNING: {msg}")
        return [msg]

    root = ET.fromstring(raw[start : end + len("</doc>")])
    pages = [el for el in root.iter() if el.tag.endswith("page")]
    if not pages:
        msg = "No pages parsed from pdftotext -bbox output"
        print(f"QA: WARNING: {msg}")
        return [msg]

    page1 = pages[0]
    page_h = float(page1.attrib.get("height", "792"))
    words = []
    for el in page1.iter():
        if el.tag.endswith("word") and el.text and el.text.strip():
            words.append({
                "xMin": float(el.attrib["xMin"]),
                "yMin": float(el.attrib["yMin"]),
                "xMax": float(el.attrib["xMax"]),
                "yMax": float(el.attrib["yMax"]),
                "text": el.text.strip(),
            })

    lines = cluster_lines(words)
    if not lines:
        msg = "No text lines detected on page 1"
        print(f"QA: WARNING: {msg}")
        return [msg]

    layout = data.get("layout") or {}
    margin_y_pt = parse_len_pt(layout.get("margin_y"), 0.45 * 72.0)
    min_y = min(ln["yMin"] for ln in lines)
    max_y = max(ln["yMax"] for ln in lines)
    usable_h = max(1.0, page_h - 2.0 * margin_y_pt)
    fill_pct = 100.0 * (max_y - min_y) / usable_h
    bottom_in = (page_h - max_y) / 72.0
    fill_status = "OK"
    if fill_pct < 85.0:
        fill_status = "UNDERFILLED"
        warnings.append(f"Vertical fill is {fill_pct:.1f}% (<85%)")
    elif fill_pct > 100.0:
        fill_status = "TIGHT/OVERFLOW"
        warnings.append(f"Vertical fill is {fill_pct:.1f}% (>100% of nominal usable height)")

    # Locate section header line indices
    section_indices: list[tuple[int, str]] = []
    for idx, ln in enumerate(lines):
        upper = ln["text"].upper()
        if upper in SECTION_HEADERS:
            section_indices.append((idx, upper))

    first_sec_idx = section_indices[0][0] if section_indices else len(lines)

    # Contact line count (between subtitle line and first section header)
    subtitle_tokens = _alpha_tokens(data.get("subtitle", ""))
    subtitle_end_idx = 1 if len(lines) > 1 else 0
    if subtitle_tokens:
        tail = subtitle_tokens[-2:] if len(subtitle_tokens) >= 2 else subtitle_tokens
        for idx in range(1, first_sec_idx):
            toks = _alpha_tokens(lines[idx]["text"])
            if all(t in toks for t in tail):
                subtitle_end_idx = idx
                break
    contact_lines = max(0, first_sec_idx - (subtitle_end_idx + 1))
    contact_status = "OK" if contact_lines == 1 else "CHECK"
    if contact_lines != 1:
        warnings.append(f"Contact bar spans {contact_lines} line(s) (expected 1)")

    # Summary line count
    summary_str = "n/a"
    if data.get("summary"):
        sum_start = None
        sum_end = None
        for pos, (idx, name) in enumerate(section_indices):
            if name == "PROFESSIONAL SUMMARY":
                sum_start = idx + 1
                sum_end = section_indices[pos + 1][0] if pos + 1 < len(section_indices) else len(lines)
                break
        if sum_start is not None and sum_end is not None:
            sum_lines = max(0, sum_end - sum_start)
            sum_status = "OK" if 2 <= sum_lines <= 3 else "CHECK"
            summary_str = f"{sum_lines} ({sum_status})"
            if not (2 <= sum_lines <= 3):
                warnings.append(f"PROFESSIONAL SUMMARY renders as {sum_lines} line(s) (expected 2-3)")

    # Role header wrap check (search inside PROFESSIONAL EXPERIENCE when present)
    exp_start_idx = first_sec_idx
    exp_end_idx = len(lines)
    for pos, (idx, name) in enumerate(section_indices):
        if name == "PROFESSIONAL EXPERIENCE":
            exp_start_idx = idx + 1
            exp_end_idx = section_indices[pos + 1][0] if pos + 1 < len(section_indices) else len(lines)
            break

    role_issues = []
    for exp in data.get("experience", []):
        title_toks = _alpha_tokens(exp.get("title", ""))[:3]
        date_years = re.findall(r"\b(?:19|20)\d{2}\b", exp.get("dates", ""))
        date_tok = exp.get("dates", "").split("–")[0].split("-")[0].strip().lower()
        found_on_same_line = False
        for ln in lines[exp_start_idx:exp_end_idx]:
            ltoks = _alpha_tokens(ln["text"])
            if title_toks and all(t in ltoks for t in title_toks):
                l_lower = ln["text"].lower()
                if (date_years and all(y in l_lower for y in date_years)) or (date_tok and date_tok in l_lower):
                    found_on_same_line = True
                    break
        if not found_on_same_line:
            role_issues.append(exp.get("title", "role"))
            warnings.append(f"Role header may wrap onto multiple lines: {exp.get('title', 'role')}")
    role_str = "OK" if not role_issues else f"{len(role_issues)} wrapped"

    # Orphan-line check (1-word wrapped continuation line)
    section_idx_set = {idx for idx, _ in section_indices}
    orphans = []
    for i in range(first_sec_idx + 1, len(lines)):
        if i in section_idx_set or (i - 1) in section_idx_set:
            continue
        curr = lines[i]
        prev = lines[i - 1]
        gap = curr["yMin"] - prev["yMin"]
        if gap >= 16.0:
            continue
        stripped = curr["text"].strip()
        if not stripped or stripped[0] in BULLET_CHARS:
            continue
        # Ignore standalone bullet token lines or date-only lines
        tokens = [t for t in stripped.split() if t not in BULLET_CHARS]
        if len(tokens) == 1:
            word = tokens[0]
            # Skip lone year/date fragments
            if re.match(r"^(?:19|20)\d{2}\.?$", word):
                continue
            orphans.append(word)
            warnings.append(f"Possible orphan line: {word!r}")
    orphan_str = "none (OK)" if not orphans else ", ".join(repr(o) for o in orphans)

    print(
        f"QA: Fill={fill_pct:.1f}% ({fill_status}) | Bottom={bottom_in:.2f}in | "
        f"Contact={contact_lines} line ({contact_status}) | Summary={summary_str} | "
        f"Roles={role_str} | Orphans={orphan_str} | Overfull={overfull_str}"
    )
    for w in warnings:
        print(f"QA WARNING: {w}", file=sys.stderr)
    return warnings


def compile_pdf(
    json_path: Path,
    output_pdf: Path,
    preview_path: Path | None = Path("/tmp/cv_preview.png"),
    run_qa: bool = True,
) -> int:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    tex_source = render_latex(data)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        tex_file = tmp / "cv.tex"
        tex_file.write_text(tex_source, encoding="utf-8")

        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print("pdflatex failed:\n", proc.stdout[-1500:], proc.stderr, file=sys.stderr)
            return proc.returncode

        built_pdf = tmp / "cv.pdf"
        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(built_pdf, output_pdf)

        log_text = (tmp / "cv.log").read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"Output written on cv\.pdf \((\d+) page", log_text)
        pages = int(m.group(1)) if m else -1

    print(f"Built {output_pdf} ({pages} page{'s' if pages != 1 else ''})")
    if preview_path is not None:
        render_preview(output_pdf, preview_path)
    if run_qa and pages == 1:
        run_qa_checks(output_pdf, data, log_text)
    if pages != 1:
        print(
            f"WARNING: CV is {pages} pages! Trim content to fit strictly on 1 page.",
            file=sys.stderr,
        )
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compile CV JSON to 1-page PDF, render preview PNG, and run QA checks."
    )
    parser.add_argument("input_json", type=Path, help="Path to cv.json")
    parser.add_argument("output_pdf", type=Path, help="Output PDF path")
    parser.add_argument(
        "--preview",
        type=Path,
        default=Path("/tmp/cv_preview.png"),
        help="Path for rendered PNG preview (default: /tmp/cv_preview.png)",
    )
    parser.add_argument("--no-preview", action="store_true", help="Skip rendering preview PNG")
    parser.add_argument("--no-qa", action="store_true", help="Skip pdftotext -bbox QA checks")
    args = parser.parse_args()
    preview_path = None if args.no_preview else args.preview
    return compile_pdf(
        args.input_json,
        args.output_pdf,
        preview_path=preview_path,
        run_qa=not args.no_qa,
    )


if __name__ == "__main__":
    sys.exit(main())
