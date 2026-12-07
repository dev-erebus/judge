#!/usr/bin/env python3
"""Deterministic unit tests for Stage 0 triage CLI and pure-human survivor router."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import route_survivors  # noqa: E402
import triage_repo  # noqa: E402


def _git(repo: Path, args: list[str], commit_date: str | None = None) -> None:
    env = os.environ.copy()
    if commit_date:
        env["GIT_AUTHOR_DATE"] = commit_date
        env["GIT_COMMITTER_DATE"] = commit_date
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr}")


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, ["init", "-b", "main"])
    _git(repo, ["config", "user.name", "Test Builder"])
    _git(repo, ["config", "user.email", "builder@example.com"])


def _make_python_lines(count: int, prefix: str = "x") -> str:
    return "\n".join(f"{prefix}_{i} = {i}" for i in range(count)) + "\n"


class TestStage0AndRouterPipeline(unittest.TestCase):
    WINDOW_START = "2026-12-11T12:00:00Z"
    WINDOW_END = "2026-12-13T12:00:00Z"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_clean_incremental_repo_passes_and_routes_to_finalists(self) -> None:
        repo = self.tmp_dir / "clean_repo"
        _init_repo(repo)

        (repo / "pyproject.toml").write_text('[project]\nname = "clean"\n', encoding="utf-8")
        (repo / "README.md").write_text("# Clean Systems Prototype\n", encoding="utf-8")
        (repo / "app.py").write_text(_make_python_lines(45, "a"), encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "feat: core router"], "2026-12-11T15:00:00Z")

        (repo / "worker.py").write_text(_make_python_lines(55, "b"), encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "feat: worker pool"], "2026-12-12T10:00:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team Zeta",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "PASS")
        self.assertEqual(res["hard_flags"], [])
        self.assertEqual(res["warnings"], [])
        self.assertEqual(res["file_telemetry"]["custom_loc"], 100)

    def test_last_minute_single_commit_dump_is_flagged(self) -> None:
        repo = self.tmp_dir / "dump_repo"
        _init_repo(repo)
        (repo / "requirements.txt").write_text("pytest\n", encoding="utf-8")
        (repo / "main.py").write_text(_make_python_lines(220, "d"), encoding="utf-8")
        _git(repo, ["add", "."])
        # 15 minutes before deadline
        _git(repo, ["commit", "-m", "final upload"], "2026-12-13T11:45:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team Dump",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "FLAGGED_OUT")
        self.assertTrue(any("G1 last-minute bulk dump" in f for f in res["hard_flags"]))

    def test_pre_event_reupload_is_flagged(self) -> None:
        repo = self.tmp_dir / "old_repo"
        _init_repo(repo)
        (repo / "requirements.txt").write_text("numpy\n", encoding="utf-8")
        (repo / "core.py").write_text(_make_python_lines(60, "old"), encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "old commit 1"], "2026-10-01T10:00:00Z")

        (repo / "extra.py").write_text(_make_python_lines(60, "old2"), encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "old commit 2"], "2026-10-02T10:00:00Z")

        (repo / "README.md").write_text("# Renamed for hackathon\n", encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "old commit 3"], "2026-10-03T10:00:00Z")

        (repo / "tweak.py").write_text("y = 1\n", encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "tiny tweak"], "2026-12-12T08:00:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team OldRepo",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "FLAGGED_OUT")
        self.assertTrue(any("G1 pre-event re-upload" in f for f in res["hard_flags"]))

    def test_leaked_secret_and_env_file_are_flagged(self) -> None:
        repo = self.tmp_dir / "secret_repo"
        _init_repo(repo)
        (repo / "requirements.txt").write_text("requests\n", encoding="utf-8")
        (repo / ".env").write_text("API_MODE=prod\n", encoding="utf-8")
        # Assemble dummy token dynamically so static scanners do not trip on test source
        dummy_token = "sk-" + "dummy" + "0123456789abcdef012345"
        (repo / "config.py").write_text(
            _make_python_lines(90, "s") + f'KEY = "{dummy_token}"\n',
            encoding="utf-8",
        )
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "feat: add config"], "2026-12-12T05:00:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team Secret",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "FLAGGED_OUT")
        self.assertTrue(any("G2 secret hygiene" in f for f in res["hard_flags"]))

    def test_hardcoded_local_path_marks_borderline_and_still_routes_to_human(self) -> None:
        repo = self.tmp_dir / "borderline_repo"
        _init_repo(repo)
        (repo / "requirements.txt").write_text("torch\n", encoding="utf-8")
        (repo / "bench.py").write_text(
            _make_python_lines(95, "b") + 'DATA = "/Users/dev/Desktop/weights.bin"\n',
            encoding="utf-8",
        )
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "feat: add bench"], "2026-12-11T18:00:00Z")
        (repo / "utils.py").write_text(_make_python_lines(20, "u"), encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "feat: utils"], "2026-12-12T09:00:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team Borderline",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "BORDERLINE")
        self.assertTrue(any("G4 portability" in w for w in res["warnings"]))

    def test_minimal_boilerplate_repo_is_flagged(self) -> None:
        repo = self.tmp_dir / "tiny_repo"
        _init_repo(repo)
        (repo / "package.json").write_text('{"name": "starter"}\n', encoding="utf-8")
        (repo / "README.md").write_text(
            "This project was bootstrapped with [Create React App](https://github.com/facebook/create-react-app).\n",
            encoding="utf-8",
        )
        (repo / "index.js").write_text("console.log('hello');\n", encoding="utf-8")
        _git(repo, ["add", "."])
        _git(repo, ["commit", "-m", "init"], "2026-12-12T04:00:00Z")

        res = triage_repo.evaluate_repo(
            team_name="Team Starter",
            repo_path=repo,
            window_start=triage_repo.parse_iso_utc(self.WINDOW_START),
            window_end=triage_repo.parse_iso_utc(self.WINDOW_END),
            min_custom_loc=80,
        )
        self.assertEqual(res["stage0_status"], "FLAGGED_OUT")
        self.assertTrue(any("G3 boilerplate/minimal-code floor" in f for f in res["hard_flags"]))

    def test_end_to_end_cli_and_alphabetical_unranked_router(self) -> None:
        # Build 3 repos: Zebra (PASS, 150 LOC), Alpha (BORDERLINE, 95 LOC), Dump (FLAGGED_OUT)
        zebra = self.tmp_dir / "zebra"
        _init_repo(zebra)
        (zebra / "pyproject.toml").write_text('[project]\nname="z"\n', encoding="utf-8")
        (zebra / "core.py").write_text(_make_python_lines(150, "z"), encoding="utf-8")
        _git(zebra, ["add", "."])
        _git(zebra, ["commit", "-m", "c1"], "2026-12-11T16:00:00Z")
        (zebra / "more.py").write_text(_make_python_lines(20, "z2"), encoding="utf-8")
        _git(zebra, ["add", "."])
        _git(zebra, ["commit", "-m", "c2"], "2026-12-12T04:00:00Z")

        alpha = self.tmp_dir / "alpha"
        _init_repo(alpha)
        (alpha / "requirements.txt").write_text("pydantic\n", encoding="utf-8")
        (alpha / "run.py").write_text(
            _make_python_lines(95, "a") + 'P = "/home/alice/model.gguf"\n',
            encoding="utf-8",
        )
        _git(alpha, ["add", "."])
        _git(alpha, ["commit", "-m", "c1"], "2026-12-11T17:00:00Z")
        (alpha / "helper.py").write_text(_make_python_lines(15, "ah"), encoding="utf-8")
        _git(alpha, ["add", "."])
        _git(alpha, ["commit", "-m", "c2"], "2026-12-12T05:00:00Z")

        dump = self.tmp_dir / "dump"
        _init_repo(dump)
        (dump / "requirements.txt").write_text("flask\n", encoding="utf-8")
        (dump / "huge.py").write_text(_make_python_lines(200, "x"), encoding="utf-8")
        _git(dump, ["add", "."])
        _git(dump, ["commit", "-m", "last min"], "2026-12-13T11:50:00Z")

        manifest = self.tmp_dir / "subs.csv"
        with manifest.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["team_name", "track", "submission_url", "repo_url", "repo_path"])
            writer.writerow(["Team Zebra", "Systems", "https://ex/z", "https://gh/z", str(zebra)])
            writer.writerow(["Team Alpha", "Edge AI", "https://ex/a", "https://gh/a", str(alpha)])
            writer.writerow(["Team Dump", "GenAI", "https://ex/d", "https://gh/d", str(dump)])

        report_path = self.tmp_dir / "triage_report.json"
        finalists_path = self.tmp_dir / "finalists.md"
        flagged_path = self.tmp_dir / "triage_flagged.md"

        rc1 = triage_repo.main([
            "--csv", str(manifest),
            "--window-start", self.WINDOW_START,
            "--window-end", self.WINDOW_END,
            "--out", str(report_path),
        ])
        self.assertEqual(rc1, 0)

        rc2 = route_survivors.main([
            "--report", str(report_path),
            "--finalists-out", str(finalists_path),
            "--flagged-out", str(flagged_path),
        ])
        self.assertEqual(rc2, 0)

        finalists_text = finalists_path.read_text(encoding="utf-8")
        flagged_text = flagged_path.read_text(encoding="utf-8")

        # Alphabetical ordering check: Team Alpha MUST precede Team Zebra despite lower LOC
        pos_alpha = finalists_text.index("## 1. Team Alpha")
        pos_zebra = finalists_text.index("## 2. Team Zebra")
        self.assertLess(pos_alpha, pos_zebra)
        self.assertNotIn("Team Dump", finalists_text)
        self.assertIn("` / 5`", finalists_text)  # Pure blank human rubric slots
        self.assertIn("Team Dump", flagged_text)
        self.assertIn("G1 last-minute bulk dump", flagged_text)


if __name__ == "__main__":
    unittest.main()