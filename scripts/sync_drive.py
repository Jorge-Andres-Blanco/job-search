#!/usr/bin/env python3
"""Selective Google Drive sync helper wrapping Antigravity's `gdrive` CLI.

Keeps cloud/mobile runs fast by defaulting to `config,profile,tracker` and never
downloading `archive/` or old application PDFs unless explicitly requested.

Usage:
    python3 scripts/sync_drive.py status [--folder-id ID]
    python3 scripts/sync_drive.py pull [--scope config,profile,tracker] [--app FOLDER] [--dry-run]
    python3 scripts/sync_drive.py push [--scope config,profile,tracker] [--app FOLDER] [--file RELPATH] [--dry-run]
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.data_paths import get_data_dir, get_env  # noqa: E402

FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_NATIVE_PREFIX = "application/vnd.google-apps."
DEFAULT_SCOPE = "config,profile,tracker"
IGNORED_NAMES = {".DS_Store", "__pycache__", ".git"}


TRANSIENT_ERROR_MARKERS = (
    "rateLimitExceeded",
    "RATE_LIMIT_EXCEEDED",
    "userRateLimitExceeded",
    "429",
    "503",
    "backendError",
)


def run_gdrive(
    args: list[str],
    expect_json: bool = False,
    max_attempts: int = 5,
    base_delay_s: float = 2.0,
) -> tuple[int, str, str]:
    cmd = ["gdrive", *args]
    last_rc, last_out, last_err = 1, "", ""
    for attempt in range(1, max_attempts + 1):
        proc = subprocess.run(cmd, capture_output=True, text=True)
        last_rc, last_out, last_err = proc.returncode, proc.stdout, proc.stderr
        if last_rc == 0:
            return last_rc, last_out, last_err
        combined = f"{last_out}\n{last_err}"
        is_transient = any(marker in combined for marker in TRANSIENT_ERROR_MARKERS)
        if not is_transient or attempt == max_attempts:
            return last_rc, last_out, last_err
        delay = base_delay_s * (2 ** (attempt - 1))
        print(
            f"Transient Drive error on `gdrive {' '.join(args[:2])}` "
            f"(attempt {attempt}/{max_attempts}); retrying in {delay:.0f}s...",
            file=sys.stderr,
        )
        time.sleep(delay)
    return last_rc, last_out, last_err


def ensure_gdrive_cli() -> None:
    if shutil.which("gdrive") is None:
        raise RuntimeError(
            "The `gdrive` CLI is not on this shell's PATH. "
            "Antigravity injects plugin CLIs only into the agent's PATH (not your regular OS terminal). "
            "Ask the Antigravity agent to run `scripts/sync_drive.py`, or use `rclone` / the Google Drive web UI from a regular shell."
        )
    rc, out, err = run_gdrive(["--version"])
    if rc != 0:
        raise RuntimeError(f"`gdrive --version` failed ({rc}): {(err or out).strip()}")


def parse_json_output(raw: str) -> object:
    text = raw.strip()
    if not text:
        return []
    return json.loads(text)


def extract_items(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("files", "items", "results"):
            val = payload.get(key)
            if isinstance(val, list):
                return [x for x in val if isinstance(x, dict)]
        if "id" in payload:
            return [payload]
    return []


def resolve_root_folder_id(explicit_id: str | None = None, create_if_missing: bool = False) -> tuple[str, str]:
    folder_id = (explicit_id or get_env("GDRIVE_ROOT_FOLDER_ID", "")).strip()
    folder_name = get_env("GDRIVE_ROOT_FOLDER_NAME", "job-search-private")
    if folder_id:
        return folder_id, folder_name

    rc, out, err = run_gdrive(
        ["readonly", "search", "--name-exact", folder_name, "--type", "folder", "--json"],
        expect_json=True,
    )
    if rc != 0:
        raise RuntimeError(
            f"Failed to search Google Drive for folder {folder_name!r}: {(err or out).strip()}\n"
            "Ensure the Google Drive plugin is signed in."
        )
    items = [
        item for item in extract_items(parse_json_output(out))
        if item.get("name") == folder_name and item.get("mimeType", FOLDER_MIME) == FOLDER_MIME
    ]
    if items:
        return str(items[0]["id"]), folder_name

    if create_if_missing:
        rc, out, err = run_gdrive(["mutate", "mkdir", folder_name])
        if rc != 0:
            raise RuntimeError(f"Failed to create Drive folder {folder_name!r}: {(err or out).strip()}")
        # Re-resolve via search to be resilient to text/json output formats
        return resolve_root_folder_id(explicit_id=None, create_if_missing=False)

    raise FileNotFoundError(
        f"Google Drive folder {folder_name!r} not found. "
        "Create/upload it first or set GDRIVE_ROOT_FOLDER_ID in .env."
    )


def list_remote_children(folder_id: str) -> list[dict]:
    rc, out, err = run_gdrive(["readonly", "ls", folder_id, "--json"], expect_json=True)
    if rc != 0:
        raise RuntimeError(f"Failed to list Drive folder {folder_id}: {(err or out).strip()}")
    return extract_items(parse_json_output(out))


def ensure_remote_subfolder(parent_id: str, name: str, dry_run: bool = False) -> str:
    children = list_remote_children(parent_id)
    for item in children:
        if item.get("name") == name and item.get("mimeType") == FOLDER_MIME:
            return str(item["id"])
    if dry_run:
        print(f"[DRY-RUN] mkdir remote '{name}' under {parent_id}")
        return f"DRY_RUN:{name}"
    rc, out, err = run_gdrive(["mutate", "mkdir", name, "--parent", parent_id])
    if rc != 0:
        raise RuntimeError(f"Failed to create remote subfolder {name!r}: {(err or out).strip()}")
    # Re-fetch ID
    for item in list_remote_children(parent_id):
        if item.get("name") == name and item.get("mimeType") == FOLDER_MIME:
            return str(item["id"])
    raise RuntimeError(f"Created remote subfolder {name!r} but could not resolve its ID.")


def pull_folder(remote_id: str, local_dir: Path, dry_run: bool = False) -> tuple[int, int]:
    downloaded = 0
    skipped = 0
    children = list_remote_children(remote_id)
    if not dry_run:
        local_dir.mkdir(parents=True, exist_ok=True)

    for item in children:
        name = str(item.get("name", "")).strip()
        item_id = str(item.get("id", "")).strip()
        mime = str(item.get("mimeType", "")).strip()
        if not name or not item_id or name in IGNORED_NAMES:
            continue
        if mime == FOLDER_MIME:
            d, s = pull_folder(item_id, local_dir / name, dry_run=dry_run)
            downloaded += d
            skipped += s
            continue
        if mime.startswith(GOOGLE_NATIVE_PREFIX):
            print(f"SKIP (native Google Workspace item — export manually if needed): {local_dir / name}", file=sys.stderr)
            skipped += 1
            continue
        dest = local_dir / name
        if dry_run:
            print(f"[DRY-RUN] download {item_id} -> {dest}")
            downloaded += 1
            continue
        rc, out, err = run_gdrive(["readonly", "download", item_id, "--out", str(dest)])
        if rc != 0:
            raise RuntimeError(f"Failed to download {name!r} ({item_id}): {(err or out).strip()}")
        print(f"Pulled: {dest}")
        downloaded += 1
    return downloaded, skipped


def push_file(local_path: Path, parent_id: str, existing_children: list[dict], dry_run: bool = False) -> str:
    name = local_path.name
    match = next(
        (c for c in existing_children if c.get("name") == name and c.get("mimeType") != FOLDER_MIME),
        None,
    )
    if match:
        file_id = str(match["id"])
        if dry_run:
            print(f"[DRY-RUN] update {file_id} <- {local_path}")
            return "updated"
        rc, out, err = run_gdrive(["mutate", "update", file_id, str(local_path)])
        if rc != 0:
            raise RuntimeError(f"Failed to update {name!r} ({file_id}): {(err or out).strip()}")
        print(f"Updated remote: {name}")
        return "updated"

    if dry_run:
        print(f"[DRY-RUN] upload {local_path} -> parent {parent_id}")
        return "uploaded"
    rc, out, err = run_gdrive(["mutate", "upload", str(local_path), "--parent", parent_id])
    if rc != 0:
        raise RuntimeError(f"Failed to upload {local_path}: {(err or out).strip()}")
    print(f"Uploaded remote: {name}")
    return "uploaded"


def push_folder(local_dir: Path, remote_id: str, dry_run: bool = False) -> tuple[int, int]:
    uploaded = 0
    updated = 0
    if not local_dir.is_dir():
        print(f"SKIP (local folder missing): {local_dir}", file=sys.stderr)
        return 0, 0
    children = [] if remote_id.startswith("DRY_RUN:") else list_remote_children(remote_id)
    for entry in sorted(local_dir.iterdir()):
        if entry.name in IGNORED_NAMES or entry.name.startswith("~$") or entry.suffix in {".aux", ".log", ".out", ".pyc"}:
            continue
        if entry.is_dir():
            sub_id = ensure_remote_subfolder(remote_id, entry.name, dry_run=dry_run) if not remote_id.startswith("DRY_RUN:") else f"DRY_RUN:{entry.name}"
            u, p = push_folder(entry, sub_id, dry_run=dry_run)
            uploaded += u
            updated += p
        elif entry.is_file():
            action = push_file(entry, remote_id, children, dry_run=dry_run)
            if action == "uploaded":
                uploaded += 1
            else:
                updated += 1
    return uploaded, updated


def parse_scopes(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return ["config", "profile", "tracker", "applications"]
    return [s.strip() for s in raw.split(",") if s.strip()]


def resolve_effective_root(root_id: str, root_name: str) -> tuple[str, str, list[dict]]:
    """Auto-unwrap a nested `private/` folder if the user uploaded the folder itself."""
    children = list_remote_children(root_id)
    expected = {"config", "profile", "tracker"}
    child_names = {str(c.get("name", "")) for c in children if c.get("mimeType") == FOLDER_MIME}
    if not (child_names & expected):
        private_node = next(
            (c for c in children if c.get("name") == "private" and c.get("mimeType") == FOLDER_MIME),
            None,
        )
        if private_node:
            inner_id = str(private_node["id"])
            return inner_id, f"{root_name}/private", list_remote_children(inner_id)
    return root_id, root_name, children


def cmd_status(args: argparse.Namespace) -> int:
    data_dir = get_data_dir(args.data_dir)
    print(f"Local DATA_DIR: {data_dir} (exists={data_dir.exists()})")
    if data_dir.exists():
        print("Local entries:", ", ".join(sorted(p.name for p in data_dir.iterdir())))
    ensure_gdrive_cli()
    root_id, root_name = resolve_root_folder_id(args.folder_id)
    eff_id, eff_name, children = resolve_effective_root(root_id, root_name)
    print(f"Remote Drive root: {eff_name} (id={eff_id})")
    print("Remote entries:", ", ".join(sorted(str(c.get("name")) for c in children)) or "(empty)")
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    data_dir = get_data_dir(args.data_dir)
    ensure_gdrive_cli()
    root_id, root_name = resolve_root_folder_id(args.folder_id)
    eff_id, eff_name, root_children = resolve_effective_root(root_id, root_name)
    print(f"Pulling from Drive '{eff_name}' ({eff_id}) -> {data_dir}")
    total_dl = 0
    total_skip = 0

    for scope in parse_scopes(args.scope):
        match = next((c for c in root_children if c.get("name") == scope and c.get("mimeType") == FOLDER_MIME), None)
        if not match:
            print(f"SKIP (remote subfolder missing): {scope}", file=sys.stderr)
            continue
        d, s = pull_folder(str(match["id"]), data_dir / scope, dry_run=args.dry_run)
        total_dl += d
        total_skip += s

    if args.app:
        apps_node = next((c for c in root_children if c.get("name") == "applications" and c.get("mimeType") == FOLDER_MIME), None)
        if not apps_node:
            print("SKIP (remote 'applications' folder missing)", file=sys.stderr)
        else:
            app_node = next(
                (c for c in list_remote_children(str(apps_node["id"])) if c.get("name") == args.app and c.get("mimeType") == FOLDER_MIME),
                None,
            )
            if not app_node:
                print(f"SKIP (remote app folder missing): {args.app}", file=sys.stderr)
            else:
                d, s = pull_folder(str(app_node["id"]), data_dir / "applications" / args.app, dry_run=args.dry_run)
                total_dl += d
                total_skip += s

    print(f"Pull complete: {total_dl} file(s) downloaded, {total_skip} skipped.")
    return 0


def cmd_push(args: argparse.Namespace) -> int:
    data_dir = get_data_dir(args.data_dir)
    if not data_dir.exists():
        raise FileNotFoundError(f"Local DATA_DIR does not exist: {data_dir}")
    ensure_gdrive_cli()
    root_id, root_name = resolve_root_folder_id(args.folder_id, create_if_missing=True)
    eff_id, eff_name, _ = resolve_effective_root(root_id, root_name)
    print(f"Pushing from {data_dir} -> Drive '{eff_name}' ({eff_id})")
    total_up = 0
    total_upd = 0

    if args.file:
        rel = Path(args.file)
        local_file = (data_dir / rel).resolve()
        try:
            local_file.relative_to(data_dir.resolve())
        except ValueError as exc:
            raise ValueError(f"--file must be relative to DATA_DIR ({data_dir}): {args.file}") from exc
        if not local_file.is_file():
            raise FileNotFoundError(f"Local file not found: {local_file}")
        parent_id = eff_id
        for part in rel.parts[:-1]:
            parent_id = ensure_remote_subfolder(parent_id, part, dry_run=args.dry_run)
        children = [] if parent_id.startswith("DRY_RUN:") else list_remote_children(parent_id)
        action = push_file(local_file, parent_id, children, dry_run=args.dry_run)
        if action == "uploaded":
            total_up += 1
        else:
            total_upd += 1
        print(f"Push complete: {total_up} uploaded, {total_upd} updated.")
        return 0

    for scope in parse_scopes(args.scope):
        if scope == "archive":
            print("SKIP: refusing to sync 'archive' automatically.", file=sys.stderr)
            continue
        sub_id = ensure_remote_subfolder(eff_id, scope, dry_run=args.dry_run)
        u, p = push_folder(data_dir / scope, sub_id, dry_run=args.dry_run)
        total_up += u
        total_upd += p

    if args.app:
        apps_id = ensure_remote_subfolder(eff_id, "applications", dry_run=args.dry_run)
        app_id = ensure_remote_subfolder(apps_id, args.app, dry_run=args.dry_run)
        u, p = push_folder(data_dir / "applications" / args.app, app_id, dry_run=args.dry_run)
        total_up += u
        total_upd += p

    print(f"Push complete: {total_up} uploaded, {total_upd} updated.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Selective Google Drive sync via Antigravity's `gdrive` CLI.")
    parser.add_argument("--data-dir", type=str, help="Override JOB_SEARCH_DATA_DIR.")
    parser.add_argument("--folder-id", type=str, help="Override GDRIVE_ROOT_FOLDER_ID.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show local DATA_DIR and remote Drive root status.")

    p_pull = sub.add_parser("pull", help="Pull selected folders from Google Drive to DATA_DIR.")
    p_pull.add_argument("--scope", default=DEFAULT_SCOPE, help=f"Comma-separated subfolders or 'all' (default: {DEFAULT_SCOPE}).")
    p_pull.add_argument("--app", type=str, help="Also pull one specific applications/<folder>.")
    p_pull.add_argument("--dry-run", action="store_true", help="Print actions without downloading.")

    p_push = sub.add_parser("push", help="Push selected folders or one file from DATA_DIR to Google Drive.")
    p_push.add_argument("--scope", default=DEFAULT_SCOPE, help=f"Comma-separated subfolders or 'all' (default: {DEFAULT_SCOPE}).")
    p_push.add_argument("--app", type=str, help="Also push one specific applications/<folder>.")
    p_push.add_argument("--file", type=str, help="Push a single file relative to DATA_DIR (ignores --scope).")
    p_push.add_argument("--dry-run", action="store_true", help="Print actions without uploading.")

    args = parser.parse_args()
    try:
        if args.command == "status":
            return cmd_status(args)
        if args.command == "pull":
            return cmd_pull(args)
        if args.command == "push":
            return cmd_push(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
