#!/usr/bin/env python3
"""Shared path resolution for private job-search data (cloud-agnostic).

Resolution order for JOB_SEARCH_DATA_DIR:
  1. Explicit `override` argument (e.g. CLI --data-dir)
  2. JOB_SEARCH_DATA_DIR environment variable
  3. JOB_SEARCH_DATA_DIR inside <repo_root>/.env
  4. Default: <repo_root>/private

Usage:
    python3 scripts/data_paths.py [--print-env]
"""

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv_file(env_path: Path | None = None) -> dict[str, str]:
    """Parse simple KEY=VALUE entries from .env without external dependencies."""
    path = env_path or (REPO_ROOT / ".env")
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def get_env(key: str, default: str = "") -> str:
    """Read a config key from os.environ first, falling back to <repo_root>/.env."""
    if key in os.environ and os.environ[key].strip() != "":
        return os.environ[key].strip()
    dotenv = load_dotenv_file()
    return dotenv.get(key, default).strip()


def get_data_dir(override: str | Path | None = None) -> Path:
    """Resolve the active private data directory (absolute Path)."""
    if override is not None and str(override).strip() != "":
        raw = str(override).strip()
    else:
        raw = get_env("JOB_SEARCH_DATA_DIR", "")
    if not raw:
        return (REPO_ROOT / "private").resolve()
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = REPO_ROOT / p
    return p.resolve()


def get_config_dir(data_dir: Path | None = None) -> Path:
    return get_data_dir(data_dir) / "config"


def load_candidate_config(
    data_dir: Path | None = None,
    config_path: str | Path | None = None,
) -> dict:
    """Load candidate.json containing name, contact bar items, and filename prefix."""
    path = Path(config_path).expanduser().resolve() if config_path else (get_config_dir(data_dir) / "candidate.json")
    if not path.is_file():
        raise FileNotFoundError(
            f"Candidate config not found at {path}. "
            "Sync private data from Google Drive (`python3 scripts/sync_drive.py pull`), "
            "set JOB_SEARCH_DATA_DIR, or pass --config examples/config/candidate.example.json."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Print resolved job-search data paths.")
    parser.add_argument("--data-dir", type=str, help="Override JOB_SEARCH_DATA_DIR.")
    parser.add_argument("--print-env", action="store_true", help="Print shell export lines.")
    args = parser.parse_args()

    data_dir = get_data_dir(args.data_dir)
    if args.print_env:
        print(f"export JOB_SEARCH_DATA_DIR={data_dir}")
        return 0

    info = {
        "repo_root": str(REPO_ROOT),
        "data_dir": str(data_dir),
        "exists": data_dir.exists(),
        "config_dir": str(data_dir / "config"),
        "profile_dir": str(data_dir / "profile"),
        "tracker_dir": str(data_dir / "tracker"),
        "applications_dir": str(data_dir / "applications"),
        "gdrive_root_folder_name": get_env("GDRIVE_ROOT_FOLDER_NAME", "job-search-private"),
        "gdrive_root_folder_id": get_env("GDRIVE_ROOT_FOLDER_ID", ""),
    }
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
