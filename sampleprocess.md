# Sample End-to-End Judging Process Walkthrough

This standalone guide traces a realistic **6-team hackathon batch** (see [`sampleprocess.csv`](./sampleprocess.csv)) from raw Devfolio/Devpost export to final calibrated organizer handoff—showing exactly where deterministic code stops and pure human engineering judgment begins.

---

## Process Flow at a Glance

```text
Step 1: Intake (submissions.csv — 6 teams)
   │
   ▼
Step 2: Stage 0 Hygiene CLI (scripts/triage_repo.py)
   │     • Zero LLM calls · Zero scores · Zero rankings
   │     • Flags ONLY objective hygiene failures (G1–G4)
   │
   ▼
Step 3: Deterministic Router (scripts/route_survivors.py)
   ├──► 4 Survivors (PASS / BORDERLINE) ──► finalists.md (Alphabetical, Unranked)
   └──► 2 Hard Fails (FLAGGED_OUT)       ──► triage_flagged.md (Exact Evidence for Organizers)
   │
   ▼
Step 4: Pure Human Audit (Code Read + Live Run + 3-Min Q&A)
   │     • Manual 25-point scoring via RUBRIC.md & QA_PLAYBOOK.md
   │     • Cross-batch calibration & tie-break verification
   │
   ▼
Step 5: Organizer Handoff (SCORECARD.csv + Actionable Team Feedback)
```

---

## Step-by-Step Trace (Using `sampleprocess.csv`)

### Step 1 — Batch Intake
Organizers export `submissions.csv` with `team_name`, `track`, `submission_url`, `repo_url`, and local cloned path `repo_path` for 6 teams (`Team Aegis`, `Team EdgeQuant`, `Team FlashDump`, `Team KubeLite`, `Team LeakBot`, `Team StudyChat`) with official hackathon window `2026-12-11T12:00:00Z` to `2026-12-13T12:00:00Z`.

### Step 2 — Deterministic Stage 0 Hygiene Audit (`scripts/triage_repo.py`)
Running the stdlib-only CLI evaluates only objective hygiene signals in seconds:

- **`Team Aegis` → `PASS`:** 31 incremental commits inside window, 1,420 custom LOC, clean `pyproject.toml`, zero secrets, zero hardcoded OS paths.
- **`Team KubeLite` → `PASS`:** 24 commits inside window, 1,160 custom LOC, clean `Makefile`, zero hygiene traps.
- **`Team StudyChat` → `PASS`:** 12 commits inside window, 410 custom LOC. *Notice:* Even though this turns out to be a lightweight LLM wrapper, **Stage 0 never judges architecture or originality**—honest builders always reach human review.
- **`Team EdgeQuant` → `BORDERLINE`:** 19 commits, 980 custom LOC, but triggered **G4** (`bench.py:14` contains a hardcoded `/home/dev/...` path). Still routed to human evaluation with a non-blocking warning tag.
- **`Team FlashDump` → `FLAGGED_OUT` (G1):** Single commit adding 2,400 LOC pushed 14 minutes before deadline.
- **`Team LeakBot` → `FLAGGED_OUT` (G2):** Committed `.env` file + live API key prefix detected in `src/config.py:9`.

### Step 3 — Neutral Survivor Routing (`scripts/route_survivors.py`)
The router reads `artifacts/triage_report.json` and writes two clean Markdown files:

1. **`finalists.md` (4 Survivors — Alphabetical Order Only):**
   - Lists `Team Aegis`, `Team EdgeQuant`, `Team KubeLite`, and `Team StudyChat` strictly A–Z so neither commit count nor LOC creates anchoring bias.
   - Generates blank 25-point rubric tables and 3-minute Q&A checklists ready for manual completion.
2. **`triage_flagged.md` (2 Flagged Teams — Transparent Audit Trail):**
   - Logs `Team FlashDump` (commit hash + timestamp delta) and `Team LeakBot` (`src/config.py:9` + `.env`) for organizer review.
   - Organizers immediately notify `Team LeakBot` to rotate their leaked key and check whether `Team FlashDump` has a valid squash-merge exception.

### Step 4 — Pure Human Repository Review & 3-Minute Q&A
I read every surviving repository directly in code, verify run claims, conduct 3-minute diagnostic Q&A (`QA_PLAYBOOK.md`), and score manually against `RUBRIC.md`:

| Team | Arch (/5) | Exec (/5) | Orig (/5) | Sec (/5) | Viab (/5) | Total (/25) | Outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Team Aegis** | 5 | 4 | 5 | 5 | 4 | **23** | Top 3 — Winner Track |
| **Team KubeLite** | 4 | 4 | 4 | 4 | 4 | **20** | Shortlist — Finalist |
| **Team EdgeQuant** | 4 | 4 | 4 | 3 | 4 | **19** | Shortlist — Finalist |
| **Team StudyChat** | 2 | 3 | 3 | 2 | 2 | **12** | Reviewed — Did Not Advance |

### Step 5 — Final Calibration & Organizer Delivery
- **Calibration Pass:** Verified that `Team EdgeQuant` (`19/25`) and `Team KubeLite` (`20/25`) reflect identical `4/5` standards on Execution and Originality, with `Team EdgeQuant`'s `-1` on Security/Portability reflecting the real hardcoded path warning.
- **Deliverables Returned to Organizers:** Completed `SCORECARD.csv` (matching [`sampleprocess.csv`](./sampleprocess.csv)) + 2-line constructive feedback per team (one verified strength, one actionable fix) + `triage_flagged.md` exception queue.