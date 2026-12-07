# 3-Minute Live Finalist Q&A Diagnostic Playbook

Designed for live finalist technical grilling (Discord, Zoom, or in-person booth rounds). The goal is **not** gotcha trivia—it is verifying authentic engineering ownership and depth in under 180 seconds.

---

## Timing Structure (3 Minutes Total)

- **0:00 – 0:25 | Anchor:** Briefly acknowledge one real detail observed in their repo (builds rapport and proves you actually read their code).
- **0:25 – 2:35 | Core Diagnostic:** Pick **3 of the 5 questions below** tailored to their specific track and repository.
- **2:35 – 3:00 | Constructive Close:** Give one specific technical suggestion they can ship after the event.

---

## The 5 Surgical Diagnostic Questions

1. **Bug-to-Commit Trace (Ownership Check)**
   > *"Walk me through the hardest bug you hit during this build—how did you isolate it, and what exact change fixed it?"*
   - **What it tests:** Genuine hands-on debugging vs. unreviewed boilerplate or generated dumps.

2. **Core File Walkthrough (Architecture Check)**
   > *"Point me to the single file in your repo containing your highest-leverage custom logic, and walk me through the data flow in 30 seconds."*
   - **What it tests:** Whether the team understands their own state boundaries and core invariants.

3. **Failure-Mode Probe (Resilience Check)**
   > *"If your upstream LLM/API returns a `429`, times out, or sends malformed JSON right now, what happens inside your code path?"*
   - **What it tests:** Real defensive engineering vs. fragile happy-path demos.

4. **50x Bottleneck & Cost Probe (Systems Realism Check)**
   > *"If 50 concurrent users hit this endpoint (or if this runs on constrained hardware), what breaks first—latency, RAM/VRAM, or API cost—and how would you measure it?"*
   - **What it tests:** Practical systems awareness without penalizing 24-hour prototypes for not running on enterprise clusters.

5. **Deliberate Tradeoff Check (Engineering Taste)**
   > *"What is one architectural shortcut you knowingly took to ship within the hackathon window, and what breaks if you leave it that way in production?"*
   - **What it tests:** Honest self-awareness—strong engineers always know where their own shortcuts live.

---

## Builder vs. Wrapper Signal Matrix

| Dimension | Strong Genuine Builder Signal | Surface-Level Wrapper / Unowned Code Signal |
| :--- | :--- | :--- |
| **Bug Trace** | Names exact file, failure symptom (e.g., streaming JSON cut off, race condition, OOM), and concrete fix. | Vague story (*"we had some prompt/API issues and fixed them"*) with no file or symptom detail. |
| **Core Logic** | Opens one specific backend/model/systems file immediately and explains inputs, state, and outputs cleanly. | Scrolls aimlessly through UI components or quotes README marketing copy verbatim. |
| **Failure Mode** | Honestly states either the implemented fallback/retry or explicitly admits *"it currently throws an unhandled exception at X, here is how we'd guard it."* | Claims *"it automatically handles everything"* with no validation or error handling in code. |
| **Bottlenecks** | Gives rough measured numbers (ms latency, MB RAM, tokens/call) or identifies the exact blocking step. | Quotes arbitrary buzzwords (*"it scales infinitely on the cloud"*). |
| **Tradeoffs** | Candidly flags shortcuts (e.g., SQLite over Postgres, in-memory queue, skipped auth) with clear reasoning. | Refuses to acknowledge any limitation or seems unaware of how core dependencies work. |

---

## Delivery Rules for Judges

- **Reward candor:** A student who cleanly admits *"we skipped rate-limiting to get the quantization pipeline running, and here's where it would break"* scores **higher** on ownership than someone bluffing.
- **Stay specific to their stack:** Don't quiz a frontend/product track team on kernel memory allocators, and don't quiz a C++/systems team on Tailwind animations.
- **Log 2 lines immediately:** Right after the 3-minute slot, jot one verified strength and one concrete fix into `finalists.md` while details are fresh.