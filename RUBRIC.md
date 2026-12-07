# Dual-Mode Human Technical Evaluation Rubric

This rubric enforces a strict boundary between **Stage 0 deterministic hygiene triage** (handled by `scripts/triage_repo.py`) and **Stage 1/2 technical judgment** (performed 100% by a human engineer).

Every anchor is calibrated for **constructive rigor**: protecting honest student and indie builders against boilerplate/last-minute dumps while respecting the real constraints of 24–48 hour sprints.

---

## Stage 0 — Binary Hygiene Triage (Automated Pre-Screening, Zero Scoring)

Before human evaluation begins, `scripts/triage_repo.py` checks **four strictly objective hygiene gates**:

| Gate | Rule Checked | Outcome on Failure |
| :--- | :--- | :--- |
| **G1. Window & Commit Integrity** | Rejects single-commit bulk dumps uploaded in the final 60 minutes (`<= 2` commits carrying `> 90%` of custom LOC) and pre-event re-uploads (`> 70%` of commits predating the official start timestamp). | `FLAGGED_OUT` → `triage_flagged.md` |
| **G2. Secret Hygiene** | Scans for committed `.env` files or live API key/token patterns inside tracked source files. | `FLAGGED_OUT` → `triage_flagged.md` |
| **G3. Custom Code Floor & Anti-Boilerplate** | Excludes `node_modules`, lockfiles, `.venv`, and build artifacts; requires at least `--min-custom-loc` (default `80`) custom source lines and flags untouched default starter templates (`create-react-app`, default `create-next-app`). | `FLAGGED_OUT` → `triage_flagged.md` |
| **G4. Portability & Reproducibility** | Checks for hardcoded local machine paths (`/Users/...`, `C:\Users\...`, `/home/...`) and presence of a dependency/build manifest (`requirements.txt`, `package.json`, `CMakeLists.txt`, `Cargo.toml`, `Makefile`, `Dockerfile`, etc.). | `BORDERLINE` warning (still routes to `finalists.md` with warning tag) |

> **Organizer Override Rule:** Every `FLAGGED_OUT` entry in `triage_flagged.md` cites the exact file path, line number, or commit hash that tripped the rule. Organizers can promote any flagged team straight into `finalists.md` if a legitimate exception applies (e.g., an authorized pre-built template or squash-merge).

---

## Mode A — 24–48 Hour Hackathon Builds (25-Point Human Rubric)

Used for Devfolio / Devpost events (e.g., AI/ML, Systems, and Cybersecurity tracks). **Baseline calibration:** `3 / 5` represents a solid, honest working hackathon prototype; `5 / 5` is reserved for genuinely rare execution within the event window.

### 1. Core Architecture & Invariants (`0–5`)
- **0–1:** Hardcoded mock outputs, broken entrypoint, or a single API prompt wrapped in starter UI.
- **2:** Working integration of standard libraries with minimal custom state or control logic.
- **3:** Solid working prototype with clear module boundaries and genuine custom engineering.
- **4:** Thoughtful architecture—explicit invariants, clean state management, and non-trivial systems or ML engineering.
- **5:** Exceptional structural discipline—measurable architectural advantages and clear engineering tradeoffs built cleanly inside the hackathon window.

### 2. Live Execution & Resource Proof (`0–5`)
- **0–1:** Fails to run or relies purely on static slides/mocked video.
- **2:** Runs strictly on one scripted happy-path prompt; no reproducible setup notes.
- **3:** Reproducible run instructions and survives standard live testing without crashing.
- **4:** Handles unscripted edge inputs cleanly and reports observed latency, memory, or token cost.
- **5:** Verified execution under stress/edge cases with reproducible benchmarks (latency, RAM/VRAM footprint, throughput, or cost-per-request).

### 3. Code Originality & Author Ownership (`0–5`)
- **0–1:** Copied boilerplate or unreviewed generated bloat the authors cannot trace.
- **2:** Heavy scaffolding with modest customization confined to styling or prompt text.
- **3:** Clear incremental git history and honest ownership of primary features.
- **4:** Crisp, purposeful diffs with visible debugging iterations and minimal dead code.
- **5:** Distinct problem formulation, clean custom core logic, and effortless author comprehension during live Q&A.

### 4. Security & Failure Handling (`0–5`)
- **0–1:** Raw injection/exec risks, silent crashes on empty/malformed input, or unsafe secret handling.
- **2:** Minimal happy-path error handling; fragile under upstream API timeouts or bad payloads.
- **3:** Clean environment-variable hygiene, basic input validation, and graceful user-facing errors.
- **4:** Defensive boundaries—schema validation, bounded retries/timeouts, and fallback paths when upstream services fail.
- **5:** Defense-in-depth—prompt-injection/SQL/memory guards, deterministic fallbacks, and automated sanity/regression tests.

### 5. Real-World Deployment Viability (`0–5`)
- **0–1:** Novelty demo with no authentic user bottleneck or unusable unit economics.
- **2:** Addresses a real problem conceptually but requires a ground-up rewrite for real users.
- **3:** Practical MVP addressing a clear pain point with a believable next-step deployment path.
- **4:** Well-scoped target user, sensible runtime cost, and clean packaging (CLI, container, binary, or live endpoint).
- **5:** Immediately usable artifact solving an acute bottleneck beyond localhost.

---

## Mode B — Open-Source PR & Contribution Sprints (25-Point Human Rubric)

Used for GitHub PR festivals and maintainer sprints (e.g., multi-week open-source contribution programs).

| Axis | Weight | What Earns a 4–5 / 5 |
| :--- | :---: | :--- |
| **1. Root-Cause Precision** | `0–5` | Fixes the underlying invariant/bug directly rather than masking symptoms with brittle conditionals. |
| **2. Diff Minimality & Code Style** | `0–5` | Surgical, idiomatic diff matching upstream conventions; zero unrelated formatting churn or dead files. |
| **3. Verification & Regression Tests** | `0–5` | Includes a pre-fix reproduction and deterministic unit/regression tests covering the fixed failure mode. |
| **4. Build, CI & Safety Hygiene** | `0–5` | Clean local/CI test evidence, zero memory/concurrency regressions, and clear failure handling. |
| **5. Author Comprehension & Review Etiquette** | `0–5` | Clear PR write-up explaining *why* the fix works, honest tool disclosure, and thoughtful responses to review feedback. |

---

## Calibration, Tie-Breaking & Conflict-of-Interest (COI) Pledge

1. **Cross-Batch Calibration:** Before finalizing any shortlist, I review the top 10 scored cards side-by-side to confirm a `4/5` on submission #3 reflects the exact same engineering bar as a `4/5` on submission #45.
2. **Deterministic Tie-Breaking:** If two teams share an identical `/25` total on the finalist cutoff, ties break in strict order:
   1. Higher **Core Architecture & Invariants** score.
   2. Higher **Live Execution & Resource Proof** score.
   3. Higher **Code Originality & Author Ownership** score.
3. **Constructive Feedback Mandate:** Every team evaluated receives at least **one verified technical strength** and **one concrete, actionable next fix**—never dismissive remarks.
4. **Conflict-of-Interest (COI) Recusal:** I immediately recuse myself from scoring any team with whom I share a school, active collaboration, or personal affiliation, flagging it to organizers for reassignment.
5. **Confidentiality:** Private repositories, datasets, and organizer score sheets are never retained, shared, or fed into external training pipelines after judging concludes.