#!/usr/bin/env python3
"""Safely delete downloaded job-description PDFs that are not a strong match.

Usage:
    python3 tracker/cleanup_portal_pdf.py <path1.pdf> [<path2.pdf> ...] [--data-dir DIR]

Only removes regular .pdf files residing inside approved download/temp roots:
  - ~/.gemini/antigravity/brain
  - ~/Downloads
  - system temp directory (e.g., /tmp)
  - $JOB_SEARCH_DATA_DIR/tracker/portal-pdfs
"""

import argparse
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.data_paths import get_data_dir  # noqa: E402


def get_allowed_roots(data_dir: Path) -> tuple[Path, ...]:
    return (
        (Path.home() / ".gemini" / "antigravity" / "brain").resolve(),
        (Path.home() / "Downloads").resolve(),
        Path(tempfile.gettempdir()).resolve(),
        (data_dir / "tracker" / "portal-pdfs").resolve(),
    )


def get_protected_roots(data_dir: Path) -> tuple[Path, ...]:
    return (
        (data_dir / "config").resolve(),
        (data_dir / "profile").resolve(),
        (data_dir / "archive").resolve(),
        (data_dir / "applications").resolve(),
    )


def is_under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def remove_pdf(raw_path: str, allowed_roots: tuple[Path, ...], protected_roots: tuple[Path, ...]) -> bool:
    target = Path(raw_path).expanduser().resolve()
    if not target.exists():
        print(f"REFUSED (not found): {target}", file=sys.stderr)
        return False
    if not target.is_file():
        print(f"REFUSED (not a regular file): {target}", file=sys.stderr)
        return False
    if target.suffix.lower() != ".pdf":
        print(f"REFUSED (not a .pdf file): {target}", file=sys.stderr)
        return False
    if any(is_under(target, root) for root in protected_roots):
        print(f"REFUSED (protected data directory): {target}", file=sys.stderr)
        return False
    if not any(is_under(target, root) for root in allowed_roots):
        print(f"REFUSED (outside allowed download/temp roots): {target}", file=sys.stderr)
        return False

    target.unlink()
    print(f"Removed non-matching PDF: {target}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely delete non-matching downloaded job-description PDFs.")
    parser.add_argument("paths", nargs="+", help="One or more PDF paths to remove.")
    parser.add_argument("--data-dir", type=str, help="Override JOB_SEARCH_DATA_DIR.")
    args = parser.parse_args()

    data_dir = get_data_dir(args.data_dir)
    allowed_roots = get_allowed_roots(data_dir)
    protected_roots = get_protected_roots(data_dir)
    results = [remove_pdf(arg, allowed_roots, protected_roots) for arg in args.paths]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
