#!/usr/bin/env python3
"""Compile a Three Reasons cover-letter markdown file into a clean 1-page Helvetica PDF.

Loads candidate name and contact links from $JOB_SEARCH_DATA_DIR/config/candidate.json
(or an explicit --config JSON file).

Usage:
    python3 templates/build_cover_letter.py <cover-letter.md> <output.pdf> [--config candidate.json] [--data-dir DIR] [--no-location]
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.data_paths import load_candidate_config  # noqa: E402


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


def render_contact(contact_items: list[dict], include_location: bool = True) -> str:
    parts = []
    for item in contact_items:
        if not include_location and item.get("is_location"):
            continue
        text = tex_escape(str(item.get("text", "")))
        url = item.get("url")
        if url:
            parts.append(rf"\href{{{url}}}{{\underline{{{text}}}}}")
        elif text:
            parts.append(text)
    return " \\,|\\, ".join(parts)


def render_body(md_text: str) -> str:
    """Parse cover-letter.md into paragraphs and numbered Three Reasons items."""
    lines = md_text.splitlines()
    blocks: list[str] = []
    enum_items: list[tuple[str, str]] = []
    para_lines: list[str] = []

    def flush_para() -> None:
        nonlocal para_lines
        if para_lines:
            blocks.append(rf"{tex_escape(' '.join(para_lines))}\par")
            para_lines = []

    def flush_enum() -> None:
        nonlocal enum_items
        if enum_items:
            items_tex = [r"\begin{enumerate}[leftmargin=18pt, itemsep=6pt, topsep=2pt]"]
            for label, body in enum_items:
                items_tex.append(rf"  \item \textbf{{{tex_escape(label)}:}} {tex_escape(body)}")
            items_tex.append(r"\end{enumerate}")
            blocks.append("\n".join(items_tex))
            enum_items = []

    numbered_re = re.compile(r"^\d+\.\s+(?:\*\*([^*:]+):\*\*|([^:]+):)\s*(.*)$")

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            flush_para()
            continue
        m = numbered_re.match(stripped)
        if m:
            flush_para()
            label = (m.group(1) or m.group(2)).strip()
            body = m.group(3).strip()
            enum_items.append((label, body))
        else:
            flush_enum()
            para_lines.append(stripped)

    flush_para()
    flush_enum()
    return "\n\n".join(blocks)


def render_latex(md_text: str, candidate: dict, include_location: bool = True) -> str:
    name = tex_escape(str(candidate.get("name", "")))
    contact_items = list(candidate.get("contact") or [])
    body_tex = render_body(md_text)
    return "\n".join([
        r"\documentclass[10pt,letterpaper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[scaled=0.92]{helvet}",
        r"\renewcommand{\familydefault}{\sfdefault}",
        r"\usepackage[left=0.75in,right=0.75in,top=0.75in,bottom=0.75in]{geometry}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage{enumitem}",
        r"\pagestyle{empty}",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{8pt}",
        r"\begin{document}",
        "",
        rf"{{\Large\bfseries {name}}}\par",
        r"\vspace{-4pt}",
        rf"{{\footnotesize {render_contact(contact_items, include_location=include_location)}}}\par",
        r"\vspace{-2pt}",
        r"\hrule height 0.5pt",
        r"\vspace{14pt}",
        "",
        body_tex,
        "",
        r"\end{document}",
        "",
    ])


def compile_pdf(
    md_path: Path,
    output_pdf: Path,
    candidate: dict,
    include_location: bool = True,
) -> int:
    md_text = md_path.read_text(encoding="utf-8")
    tex_source = render_latex(md_text, candidate=candidate, include_location=include_location)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        tex_file = tmp / "cover_letter.tex"
        tex_file.write_text(tex_source, encoding="utf-8")

        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "cover_letter.tex"],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print("pdflatex failed:\n", proc.stdout[-1500:], proc.stderr, file=sys.stderr)
            return proc.returncode

        built_pdf = tmp / "cover_letter.pdf"
        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(built_pdf, output_pdf)

        log_text = (tmp / "cover_letter.log").read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"Output written on cover_letter\.pdf \((\d+) page", log_text)
        pages = int(m.group(1)) if m else -1

    print(f"Built {output_pdf} ({pages} page{'s' if pages != 1 else ''})")
    if pages != 1:
        print(
            f"WARNING: Cover letter is {pages} pages! Trim content to fit strictly on 1 page.",
            file=sys.stderr,
        )
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile a Three Reasons cover letter PDF.")
    parser.add_argument("input_md", type=Path, help="Path to cover-letter.md")
    parser.add_argument("output_pdf", type=Path, help="Output PDF path")
    parser.add_argument("--config", type=Path, help="Path to candidate.json (overrides DATA_DIR/config/candidate.json)")
    parser.add_argument("--data-dir", type=str, help="Override JOB_SEARCH_DATA_DIR")
    parser.add_argument("--no-location", action="store_true", help="Omit contact items marked is_location=true")
    args = parser.parse_args()
    candidate = load_candidate_config(data_dir=args.data_dir, config_path=args.config)
    return compile_pdf(args.input_md, args.output_pdf, candidate=candidate, include_location=not args.no_location)


if __name__ == "__main__":
    sys.exit(main())
