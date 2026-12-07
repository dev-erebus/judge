#!/usr/bin/env python3
"""
Stage 0 Deterministic Repository Hygiene CLI (Zero Dependencies).

Design Invariant:
    This tool NEVER calls an LLM, NEVER scores engineering quality, and NEVER
    ranks participants. It checks strictly objective Stage 0 hygiene signals
    (commit-window integrity, leaked secrets, hardcoded local OS paths,
    dependency manifests, and untouched boilerplate thresholds) so human
    judges spend 100% of their time reading genuine submissions.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Directories excluded from custom LOC and hygiene scans
IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    "target",
    ".next",
    ".nuxt",
    ".cache",
    "vendor",
    "third_party",
    ".pytest_cache",
    ".mypy_cache",
}

# Files excluded from custom LOC counts (lockfiles, minified bundles, binaries)
IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Cargo.lock",
    "go.sum",
    "composer.lock",
}

SOURCE_EXTENSIONS = {
    ".py", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp",
    ".rs", ".go", ".java", ".kt", ".js", ".jsx", ".ts", ".tsx",
    ".sh", ".bash", ".ps1", ".sql", ".cu", ".wgsl", ".metal",
    ".rb", ".php", ".cs", ".swift", ".dart", ".scala",
}

MANIFEST_FILES = {
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "package.json",
    "CMakeLists.txt",
    "Makefile",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "environment.yml",
}

# Untouched starter README signatures
BOILERPLATE_README_MARKERS = [
    "This project was bootstrapped with [Create React App]",
    "This is a [Next.js](https://nextjs.org",
    "Getting Started with Create React App",
]

# Secret-detection regexes (constructed cleanly without real credentials)
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub classic PAT", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

# Hardcoded local OS path patterns inside source code
HARDCODED_PATH_PATTERN = re.compile(
    r"""(?<![A-Za-z0-9_])(?:[A-Za-z]:\\Users\\[^\s"'`]+|/Users/[A-Za-z0-9._-]+/[^\s"'`]+|/home/[A-Za-z0-9._-]+/[^\s"'`]+)"""
)


def parse_iso_utc(ts: str) -> dt.datetime:
    """Parse ISO-8601 UTC timestamp string into aware datetime."""
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(cleaned)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def run_git(repo_path: Path, args: list[str]) -> tuple[int, str, str]:
    """Execute a git command safely without shell interpolation."""
    proc = subprocess.run(
        ["git", "-C", str(repo_path), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


def inspect_git_history(
    repo_path: Path,
    window_start: dt.datetime | None,
    window_end: dt.datetime | None,
    dump_window_minutes: int,
) -> dict[str, Any]:
    """Extract deterministic commit telemetry (no quality scoring)."""
    rc, out, err = run_git(repo_path, ["rev-parse", "--is-inside-work-tree"])
    if rc != 0 or out.strip().lower() != "true":
        return {
            "is_git_repo": False,
            "error": err.strip() or "Not a valid git repository",
            "total_commits": 0,
            "commits_before_window": 0,
            "commits_in_window": 0,
            "authors": [],
            "largest_commit_share": 0.0,
            "last_minute_dump": False,
            "pre_event_reupload": False,
            "evidence": [],
        }

    # Format: HASH|UNIX_TS|AUTHOR_NAME
    rc, log_out, _ = run_git(
        repo_path,
        ["log", "--numstat", "--format=__COMMIT__|%H|%ct|%an"],
    )
    if rc != 0:
        return {
            "is_git_repo": True,
            "error": "Unable to read git log (empty repository?)",
            "total_commits": 0,
            "commits_before_window": 0,
            "commits_in_window": 0,
            "authors": [],
            "largest_commit_share": 0.0,
            "last_minute_dump": False,
            "pre_event_reupload": False,
            "evidence": [],
        }

    commits: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in log_out.splitlines():
        if line.startswith("__COMMIT__|"):
            parts = line.split("|", 3)
            if len(parts) == 4:
                current = {
                    "hash": parts[1][:10],
                    "timestamp": dt.datetime.fromtimestamp(int(parts[2]), tz=dt.timezone.utc),
                    "author": parts[3].strip(),
                    "added_lines": 0,
                }
                commits.append(current)
        elif current is not None and "\t" in line:
            cols = line.split("\t")
            if len(cols) >= 3:
                added_str, _, file_rel = cols[0], cols[1], cols[2]
                if added_str.isdigit():
                    p = Path(file_rel)
                    if not any(part in IGNORED_DIRS for part in p.parts) and p.name not in IGNORED_FILES:
                        current["added_lines"] += int(added_str)

    total_commits = len(commits)
    authors = sorted({c["author"] for c in commits})
    total_added = sum(c["added_lines"] for c in commits)
    largest_commit = max(commits, key=lambda c: c["added_lines"]) if commits else None
    largest_share = (
        round(largest_commit["added_lines"] / total_added, 4)
        if largest_commit and total_added > 0
        else 0.0
    )

    commits_before = 0
    commits_in = 0
    for c in commits:
        ts = c["timestamp"]
        if window_start is not None and ts < window_start:
            commits_before += 1
        elif window_start is not None and (window_end is None or ts <= window_end):
            commits_in += 1
        elif window_start is None:
            commits_in += 1

    evidence: list[str] = []
    last_minute_dump = False
    pre_event_reupload = False

    # Rule G1a: Pre-event re-upload (>70% commits before hackathon start)
    if window_start is not None and total_commits > 0:
        before_ratio = commits_before / total_commits
        if before_ratio > 0.70:
            pre_event_reupload = True
            evidence.append(
                f"G1 pre-event re-upload: {commits_before}/{total_commits} commits "
                f"({before_ratio:.0%}) predate window_start ({window_start.isoformat()})"
            )

    # Rule G1b: Last-minute single/dual bulk dump
    if total_commits <= 2 and largest_commit is not None and largest_share >= 0.90 and total_added >= 100:
        if window_end is not None:
            delta_mins = (window_end - largest_commit["timestamp"]).total_seconds() / 60.0
            if -15 <= delta_mins <= dump_window_minutes:
                last_minute_dump = True
                evidence.append(
                    f"G1 last-minute bulk dump: commit {largest_commit['hash']} added "
                    f"{largest_commit['added_lines']} lines ({largest_share:.0%} of repo) "
                    f"{max(delta_mins, 0):.1f} mins before deadline"
                )
        elif total_commits == 1 and total_added >= 500:
            last_minute_dump = True
            evidence.append(
                f"G1 single-commit bulk dump: commit {largest_commit['hash']} added "
                f"{largest_commit['added_lines']} lines in 1 total commit"
            )

    return {
        "is_git_repo": True,
        "total_commits": total_commits,
        "commits_before_window": commits_before,
        "commits_in_window": commits_in,
        "authors": authors,
        "largest_commit_share": largest_share,
        "last_minute_dump": last_minute_dump,
        "pre_event_reupload": pre_event_reupload,
        "evidence": evidence,
    }


def scan_repository_files(repo_path: Path, min_custom_loc: int) -> dict[str, Any]:
    """Scan tracked/working files for secrets, hardcoded paths, manifest, and custom LOC."""
    custom_loc = 0
    source_file_count = 0
    manifests_found: list[str] = []
    secret_hits: list[str] = []
    hardcoded_path_hits: list[str] = []
    boilerplate_readme_hit: str | None = None

    for root, dirs, filenames in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        root_path = Path(root)

        for fname in filenames:
            if fname in IGNORED_FILES:
                continue
            fpath = root_path / fname
            rel_path = fpath.relative_to(repo_path).as_posix()

            # Check committed .env files (allow .env.example / .env.sample / .env.template)
            if fname == ".env" or (
                fname.startswith(".env.")
                and not any(fname.endswith(suf) for suf in (".example", ".sample", ".template"))
            ):
                secret_hits.append(f"Committed environment file: {rel_path}")

            if fname in MANIFEST_FILES:
                manifests_found.append(rel_path)

            # Skip oversized files (> 1 MB) for text scanning
            try:
                if fpath.stat().st_size > 1_000_000:
                    continue
            except OSError:
                continue

            suffix = fpath.suffix.lower()
            is_readme = fname.lower().startswith("readme")
            is_source = suffix in SOURCE_EXTENSIONS
            is_scannable_text = is_source or is_readme or suffix in {".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".env", ".txt", ".md"}

            if not is_scannable_text:
                continue

            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            lines = text.splitlines()

            if is_readme and boilerplate_readme_hit is None:
                for marker in BOILERPLATE_README_MARKERS:
                    if marker in text:
                        boilerplate_readme_hit = f"Untouched starter README marker in {rel_path}"
                        break

            if is_source:
                source_file_count += 1
                non_empty = sum(1 for ln in lines if ln.strip())
                custom_loc += non_empty

            for lineno, ln in enumerate(lines, start=1):
                for label, pat in SECRET_PATTERNS:
                    if pat.search(ln):
                        secret_hits.append(f"{label} detected in {rel_path}:{lineno}")
                if is_source and HARDCODED_PATH_PATTERN.search(ln):
                    hardcoded_path_hits.append(f"Hardcoded local OS path in {rel_path}:{lineno}")

    return {
        "custom_loc": custom_loc,
        "source_file_count": source_file_count,
        "manifests_found": sorted(manifests_found),
        "secret_hits": secret_hits,
        "hardcoded_path_hits": hardcoded_path_hits[:10],
        "hardcoded_path_total": len(hardcoded_path_hits),
        "boilerplate_readme_hit": boilerplate_readme_hit,
        "below_min_loc": custom_loc < min_custom_loc,
        "min_custom_loc": min_custom_loc,
    }


def evaluate_repo(
    team_name: str,
    repo_path: Path,
    track: str = "General",
    submission_url: str = "",
    repo_url: str = "",
    window_start: dt.datetime | None = None,
    window_end: dt.datetime | None = None,
    min_custom_loc: int = 80,
    dump_window_minutes: int = 60,
) -> dict[str, Any]:
    """Run all Stage 0 deterministic hygiene checks for a single repository."""
    hard_flags: list[str] = []
    warnings: list[str] = []

    if not repo_path.exists() or not repo_path.is_dir():
        hard_flags.append(f"G0 missing repository path: {repo_path}")
        return {
            "team_name": team_name,
            "track": track,
            "submission_url": submission_url,
            "repo_url": repo_url,
            "repo_path": str(repo_path),
            "stage0_status": "FLAGGED_OUT",
            "hard_flags": hard_flags,
            "warnings": warnings,
            "git_telemetry": {},
            "file_telemetry": {},
        }

    git_info = inspect_git_history(repo_path, window_start, window_end, dump_window_minutes)
    file_info = scan_repository_files(repo_path, min_custom_loc)

    # G1: Commit-window & bulk-dump checks
    if not git_info.get("is_git_repo"):
        hard_flags.append(f"G1 invalid git history: {git_info.get('error', 'not a git repo')}")
    else:
        if git_info.get("pre_event_reupload") or git_info.get("last_minute_dump"):
            hard_flags.extend(git_info.get("evidence", []))

    # G2: Secret hygiene (always hard flag)
    for hit in file_info["secret_hits"]:
        hard_flags.append(f"G2 secret hygiene: {hit}")

    # G3: Custom LOC floor & untouched starter boilerplate
    if file_info["below_min_loc"]:
        hard_flags.append(
            f"G3 boilerplate/minimal-code floor: {file_info['custom_loc']} custom LOC "
            f"(minimum required: {min_custom_loc})"
        )
    if file_info["boilerplate_readme_hit"] and file_info["custom_loc"] < (min_custom_loc * 2):
        hard_flags.append(f"G3 untouched starter template: {file_info['boilerplate_readme_hit']}")
    elif file_info["boilerplate_readme_hit"]:
        warnings.append(f"G3 note: {file_info['boilerplate_readme_hit']} (custom code exceeds 2x floor)")

    # G4: Portability & reproducibility warnings (never auto-disqualify; surface for human judge)
    if file_info["hardcoded_path_total"] > 0:
        sample = "; ".join(file_info["hardcoded_path_hits"][:3])
        warnings.append(
            f"G4 portability ({file_info['hardcoded_path_total']} hardcoded OS path(s)): {sample}"
        )
    if not file_info["manifests_found"]:
        warnings.append("G4 reproducibility: no standard dependency/build manifest detected")

    if hard_flags:
        status = "FLAGGED_OUT"
    elif warnings:
        status = "BORDERLINE"
    else:
        status = "PASS"

    return {
        "team_name": team_name,
        "track": track,
        "submission_url": submission_url,
        "repo_url": repo_url,
        "repo_path": str(repo_path),
        "stage0_status": status,
        "hard_flags": hard_flags,
        "warnings": warnings,
        "git_telemetry": {
            "total_commits": git_info.get("total_commits", 0),
            "commits_in_window": git_info.get("commits_in_window", 0),
            "commits_before_window": git_info.get("commits_before_window", 0),
            "authors": git_info.get("authors", []),
            "largest_commit_share": git_info.get("largest_commit_share", 0.0),
        },
        "file_telemetry": {
            "custom_loc": file_info["custom_loc"],
            "source_file_count": file_info["source_file_count"],
            "manifests_found": file_info["manifests_found"],
            "hardcoded_path_total": file_info["hardcoded_path_total"],
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 0 deterministic repository hygiene CLI (no LLM, no scoring)."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--repo", type=Path, help="Path to a single local cloned repository.")
    mode.add_argument("--csv", type=Path, help="Path to submissions CSV (team_name,track,submission_url,repo_url,repo_path).")

    parser.add_argument("--team-name", default="Unnamed Team", help="Team name when using --repo mode.")
    parser.add_argument("--track", default="General", help="Track name when using --repo mode.")
    parser.add_argument("--window-start", default=None, help="Official event start UTC ISO-8601 (e.g. 2026-12-11T12:00:00Z).")
    parser.add_argument("--window-end", default=None, help="Official event end UTC ISO-8601 (e.g. 2026-12-13T12:00:00Z).")
    parser.add_argument("--min-custom-loc", type=int, default=80, help="Minimum custom source LOC floor (default: 80).")
    parser.add_argument("--dump-window-minutes", type=int, default=60, help="Last-minute bulk-dump window in minutes (default: 60).")
    parser.add_argument("--out", type=Path, default=Path("artifacts/triage_report.json"), help="Output JSON report path.")

    args = parser.parse_args(argv)

    window_start = parse_iso_utc(args.window_start) if args.window_start else None
    window_end = parse_iso_utc(args.window_end) if args.window_end else None

    results: list[dict[str, Any]] = []

    if args.repo:
        results.append(
            evaluate_repo(
                team_name=args.team_name,
                repo_path=args.repo,
                track=args.track,
                window_start=window_start,
                window_end=window_end,
                min_custom_loc=args.min_custom_loc,
                dump_window_minutes=args.dump_window_minutes,
            )
        )
    else:
        csv_dir = args.csv.parent
        with args.csv.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                raw_path = (row.get("repo_path") or "").strip()
                repo_path = Path(raw_path)
                if not repo_path.is_absolute():
                    repo_path = (csv_dir / repo_path).resolve()
                results.append(
                    evaluate_repo(
                        team_name=(row.get("team_name") or "Unnamed Team").strip(),
                        repo_path=repo_path,
                        track=(row.get("track") or "General").strip(),
                        submission_url=(row.get("submission_url") or "").strip(),
                        repo_url=(row.get("repo_url") or "").strip(),
                        window_start=window_start,
                        window_end=window_end,
                        min_custom_loc=args.min_custom_loc,
                        dump_window_minutes=args.dump_window_minutes,
                    )
                )

    summary = {
        "total": len(results),
        "pass": sum(1 for r in results if r["stage0_status"] == "PASS"),
        "borderline": sum(1 for r in results if r["stage0_status"] == "BORDERLINE"),
        "flagged_out": sum(1 for r in results if r["stage0_status"] == "FLAGGED_OUT"),
    }

    report = {
        "generated_at_utc": dt.datetime.now(tz=dt.timezone.utc).isoformat(),
        "policy": "Stage 0 hygiene triage only — zero automated scoring or ranking.",
        "config": {
            "window_start": args.window_start,
            "window_end": args.window_end,
            "min_custom_loc": args.min_custom_loc,
            "dump_window_minutes": args.dump_window_minutes,
        },
        "summary": summary,
        "submissions": results,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"[triage_repo] Audited {summary['total']} repo(s): "
        f"PASS={summary['pass']} | BORDERLINE={summary['borderline']} | FLAGGED_OUT={summary['flagged_out']}"
    )
    print(f"[triage_repo] Report saved -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())