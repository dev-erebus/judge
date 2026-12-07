# Sample Human Technical Repository Audit (Redacted)

*Demonstrates the depth, tone, and constructive signal delivered to organizers and participating teams after a repo clears Stage 0 hygiene triage.*

---

- **Submission:** `Team Alpha` (Track: AI/ML & Systems)
- **Repository Audited:** `github.com/<redacted>/edge-triage-agent`
- **Stage 0 CLI Triage:** `PASS` (28 incremental commits inside event window · 1,140 custom LOC · 0 secrets · `pyproject.toml` present)
- **Human Final Score:** **`21 / 25`** → **Decision: Shortlist for Finalist Round**

---

### Human Rubric Breakdown

| Axis | Score | Evidence Verified Directly in Repository |
| :--- | :---: | :--- |
| **1. Core Architecture & Invariants** | `4 / 5` | Clean separation between local routing classifier, tool executor, and structured schema validator (`src/router.py`, `src/executor.py`). |
| **2. Live Execution & Resource Proof** | `4 / 5` | Reproducible `Makefile` + benchmark script recording median `420 ms` inference latency and `1.4 GB` RSS on CPU-only execution. |
| **3. Code Originality & Ownership** | `5 / 5` | 28 incremental commits over 36 hours with a clear debugging trail fixing streaming JSON truncation; author traced exact failure commit cleanly during Q&A. |
| **4. Security & Failure Handling** | `4 / 5` | Zero committed secrets, strict schema parsing, and bounded retries; lacks a hard input-byte cap prior to tokenization. |
| **5. Real-World Deployment Viability** | `4 / 5` | Runs offline with zero per-token API spend; container builds cleanly without external credentials. |

---

### Live 3-Minute Q&A Notes
- **Bug Trace:** Immediately opened `src/executor.py:L114` and explained how partial UTF-8 chunks broke their stream parser at hour 19.
- **Tradeoff Candor:** Openly noted in-memory SQLite queue limits concurrency past ~20 simultaneous requests and outlined an async worker queue fix.

### Constructive Feedback for the Team
- **Verified Strength:** Measuring actual RSS memory and routing simple prompts away from the heavyweight model puts this build well ahead of standard API wrappers.
- **Concrete Next Fix:** Enforce a hard input length cap before prompt construction and add one unit test covering malformed UTF-8 and prompt-injection payloads at the tool-call boundary.