# Pipeline Simulation Tests & Sample Walkthrough

This is a **standalone branch** (independent of `main`) holding end-to-end sample outputs from the `dev-erebus/judge` evaluation workflow. You can browse or clone it directly without pulling the main tooling codebase:

```bash
git clone --branch pipeline-simulation-tests --single-branch https://github.com/dev-erebus/judge.git
```

## Files Included

| File | What It Shows |
| :--- | :--- |
| [`sampleprocess.md`](./sampleprocess.md) | Step-by-step walkthrough of a realistic 6-team batch from CSV intake to final calibrated organizer handoff. |
| [`sampleprocess.csv`](./sampleprocess.csv) | Complete dataset for all 6 simulated teams (Stage 0 outcome, routing, human rubric scores, Q&A notes, final decisions). |
| [`finalists.md`](./finalists.md) | Actual router output for the 4 Stage 0 survivors—sorted strictly A–Z with blank human evaluation cards. |
| [`triage_flagged.md`](./triage_flagged.md) | Actual router output for the 2 hard-flagged repos—citing exact commit/file evidence for transparent organizer override. |
| [`SAMPLE_AUDIT.md`](./SAMPLE_AUDIT.md) | Example of the constructive, human-written repository audit and feedback delivered to teams. |

To inspect the full rubric or run the 7 automated unit tests locally, switch back to [`main`](https://github.com/dev-erebus/judge/tree/main).
