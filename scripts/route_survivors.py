#!/usr/bin/env python3
"""
Deterministic Stage 0 Survivor Router (Pure-Human Evaluation Boundary).

Reads artifacts/triage_report.json produced by scripts/triage_repo.py and emits:
  1. finalists.md       — PASS & BORDERLINE teams in strict alphabetical order
                          (NEVER ranked by commits or LOC), with blank 25-point
                          human evaluation cards and live Q&A checkboxes.
  2. triage_flagged.md  — FLAGGED_OUT teams with exact Stage 0 rule evidence and
                          transparent organizer override notes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def render_finalists_md(report: dict[str, Any]) -> str:
    submissions = report.get("submissions", [])
    survivors = [
        s for s in submissions if s.get("stage0_status") in {"PASS", "BORDERLINE"}
    ]
    # Strictly alphabetical order to eliminate any automated ranking bias
    survivors.sort(key=lambda s: (s.get("team_name") or "").casefold())

    lines: list[str] = [
        "# Stage 0 Survivors — Pure Human Technical Evaluation Queue",
        "",
        "> **Evaluation Policy:** Teams below cleared deterministic Stage 0 hygiene checks and are ordered **strictly alphabetically (A–Z)**. No automated tool has scored or ranked any submission—all rigor, architecture, and Q&A evaluation below is 100% human-judged.",
        "",
        f"- **Generated (UTC):** `{report.get('generated_at_utc', 'N/A')}`",
        f"- **Survivors Routed to Human Audit:** `{len(survivors)}` of `{report.get('summary', {}).get('total', len(submissions))}` total submissions",
        "- **Rubric Reference:** [`RUBRIC.md`](./RUBRIC.md) · **Live Q&A Guide:** [`QA_PLAYBOOK.md`](./QA_PLAYBOOK.md)",
        "",
        "---",
        "",
    ]

    if not survivors:
        lines.append("_No submissions passed Stage 0 hygiene triage in this batch._")
        lines.append("")
        return "\n".join(lines)

    for idx, team in enumerate(survivors, start=1):
        name = team.get("team_name", "Unnamed Team")
        track = team.get("track", "General")
        status = team.get("stage0_status", "PASS")
        repo_url = team.get("repo_url") or team.get("repo_path") or "N/A"
        sub_url = team.get("submission_url") or "N/A"
        git_t = team.get("git_telemetry") or {}
        file_t = team.get("file_telemetry") or {}
        warnings = team.get("warnings") or []

        lines.extend([
            f"## {idx}. {name}",
            "",
            f"- **Track:** {track}",
            f"- **Stage 0 Status:** `{status}`",
            f"- **Repository:** {repo_url}",
            f"- **Submission Link:** {sub_url}",
            f"- **Stage 0 Factual Telemetry:** `{git_t.get('total_commits', 0)}` total commits (`{git_t.get('commits_in_window', 0)}` in window) · `{file_t.get('custom_loc', 0)}` custom LOC · manifests: `{', '.join(file_t.get('manifests_found') or ['none'])}`",
        ])

        if warnings:
            lines.append("- **Stage 0 Non-Blocking Warnings to Verify Manually:**")
            for w in warnings:
                lines.append(f"  - {w}")

        lines.extend([
            "",
            "### Human Rubric Scorecard (Fill Manually — 25 Points Total)",
            "",
            "| Axis | Human Score (0–5) | Direct Code / Runtime Evidence |",
            "| :--- | :---: | :--- |",
            "| **1. Core Architecture & Invariants** | ` / 5` | _Pending human code read_ |",
            "| **2. Live Execution & Resource Proof** | ` / 5` | _Pending live execution / benchmark check_ |",
            "| **3. Code Originality & Author Ownership** | ` / 5` | _Pending commit & diff audit_ |",
            "| **4. Security & Failure Handling** | ` / 5` | _Pending failure-mode inspection_ |",
            "| **5. Real-World Deployment Viability** | ` / 5` | _Pending viability review_ |",
            "| **Human Total** | **` / 25`** | **Decision:** `[ ] Finalist  [ ] Honorable Mention  [ ] Do Not Advance` |",
            "",
            "### 3-Minute Live Q&A Checklist",
            "- [ ] **Bug-to-Commit Trace:** Author identified a specific bug and exact fix commit.",
            "- [ ] **Core File Walkthrough:** Author traced primary custom logic cleanly.",
            "- [ ] **Failure-Mode / 50x Bottleneck:** Author demonstrated honest resilience & systems awareness.",
            "- [ ] **Constructive Notes Logged:** 1 verified strength + 1 concrete fix written for team.",
            "",
            "**Human Auditor Notes:**",
            "- **Verified Strength:** _TBD_",
            "- **Concrete Next Fix:** _TBD_",
            "",
            "---",
            "",
        ])

    return "\n".join(lines)


def render_flagged_md(report: dict[str, Any]) -> str:
    submissions = report.get("submissions", [])
    flagged = [s for s in submissions if s.get("stage0_status") == "FLAGGED_OUT"]
    flagged.sort(key=lambda s: (s.get("team_name") or "").casefold())

    lines: list[str] = [
        "# Stage 0 Hygiene Flags — Organizer Review & Override Queue",
        "",
        "> **Transparency Policy:** Teams listed below triggered an objective Stage 0 hygiene rule (last-minute bulk dump, pre-event re-upload, leaked secret, or minimal boilerplate floor). Organizers have full authority to inspect the exact evidence below and promote any team with a legitimate exception directly into `finalists.md`.",
        "",
        f"- **Generated (UTC):** `{report.get('generated_at_utc', 'N/A')}`",
        f"- **Flagged Submissions:** `{len(flagged)}` of `{report.get('summary', {}).get('total', len(submissions))}` total submissions",
        "",
        "---",
        "",
    ]

    if not flagged:
        lines.append("_Zero submissions were flagged out during Stage 0 hygiene triage._")
        lines.append("")
        return "\n".join(lines)

    for idx, team in enumerate(flagged, start=1):
        name = team.get("team_name", "Unnamed Team")
        track = team.get("track", "General")
        repo_url = team.get("repo_url") or team.get("repo_path") or "N/A"
        hard_flags = team.get("hard_flags") or []
        warnings = team.get("warnings") or []

        lines.extend([
            f"## {idx}. {name} (`{track}`)",
            "",
            f"- **Repository:** {repo_url}",
            "- **Stage 0 Hard Rules Triggered:**",
        ])
        for flag in hard_flags:
            lines.append(f"  - {flag}")

        if warnings:
            lines.append("- **Additional Non-Blocking Warnings:**")
            for w in warnings:
                lines.append(f"  - {w}")

        lines.extend([
            "- **Organizer Action:** `[ ] Confirm Disqualification  [ ] Override & Promote to finalists.md`",
            "- **Organizer Note:** _TBD_",
            "",
            "---",
            "",
        ])

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Route Stage 0 triage survivors to finalists.md and hard failures to triage_flagged.md."
    )
    parser.add_argument("--report", type=Path, required=True, help="Input triage_report.json from triage_repo.py.")
    parser.add_argument("--finalists-out", type=Path, default=Path("finalists.md"), help="Output Markdown for human-eval survivors.")
    parser.add_argument("--flagged-out", type=Path, default=Path("triage_flagged.md"), help="Output Markdown for flagged organizer review.")

    args = parser.parse_args(argv)
    report = json.loads(args.report.read_text(encoding="utf-8"))

    args.finalists_out.parent.mkdir(parents=True, exist_ok=True)
    args.flagged_out.parent.mkdir(parents=True, exist_ok=True)

    args.finalists_out.write_text(render_finalists_md(report), encoding="utf-8")
    args.flagged_out.write_text(render_flagged_md(report), encoding="utf-8")

    summary = report.get("summary", {})
    survivors_count = summary.get("pass", 0) + summary.get("borderline", 0)
    flagged_count = summary.get("flagged_out", 0)

    print(f"[route_survivors] Routed {survivors_count} survivor(s) -> {args.finalists_out}")
    print(f"[route_survivors] Routed {flagged_count} flagged repo(s) -> {args.flagged_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())