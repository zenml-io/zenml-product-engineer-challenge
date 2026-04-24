# ZenML Product Engineer Challenge - Resume a Durable Agent

We do not like whiteboard interviews or weekend-filling coding challenges. You are a product-minded engineer, so this challenge gives you a small but realistic product problem: take a rough Python developer experience, make it durable, make it pleasant, and explain the trade-offs.

This challenge is for the **Product Engineer - ZenML & Kitaru** role. It is intentionally Python-first, product-facing, and scoped so you can show velocity without hiding behind a giant architecture.

## Summary

**Target time:** 2-3 hours  
**Submission window:** 7 days  
**Deliverable:** A private GitHub repository with your solution and clear run instructions  
**Primary signal:** High-quality Python shipped fast, with strong product taste

## Scenario

Kitaru is ZenML's durable execution layer for Python agents. It gives agent builders primitives such as flows, checkpoints, replay, crash recovery, and human-in-the-loop gates.

Imagine a user in our community says:

> "I have a support triage agent. It drafts replies, sometimes asks a human for approval, and occasionally crashes after an expensive LLM call. I need to resume from the last completed step and inspect what happened without re-running everything."

You are given a deliberately simple local prototype of that agent in `src/zenml_product_challenge`. It has a nice-looking API, but the important product behavior is missing.

Your job is to implement the smallest useful version of that product loop: **resume completed checkpoints and show the developer what happened**.

## Your Task

### 1. Resume from completed checkpoints

Implement persistence for the `@checkpoint` decorator in `src/zenml_product_challenge/runtime.py`.

When a flow is re-run with the same `run_id`, completed checkpoints should be loaded from the local store instead of executing again. This should work after a Python process exits or crashes.

Requirements:

- Store enough checkpoint metadata to explain what happened. At minimum: checkpoint name, key, status, timestamps, and output.
- Use only local persistence. SQLite, JSON, JSONL, or another simple local format is fine if it is robust enough for this exercise.
- Make checkpoint identity predictable enough that a developer can understand what will be reused. At minimum, checkpoint identity should account for the function name and serialized inputs so different inputs do not accidentally reuse stale outputs.
- Do not re-run completed expensive work during resume.
- Make it visible whether a checkpoint was executed or restored during the latest run. Store this as `last_action: "executed"` or `last_action: "restored"` on the checkpoint record.
- Surface clear errors when a checkpoint cannot be restored.

### 2. Replay and inspection

Add a developer-facing way to inspect a run.

At minimum, the CLI should support:

```bash
python -m zenml_product_challenge.cli run --ticket-id t-001
python -m zenml_product_challenge.cli status --run-id <run_id>
```

You may keep or improve the starter `replay` command if you like. A good `status` output or replay timeline should make it obvious which checkpoints ran, which ones were restored, and why the run failed or completed.

### 3. Walkthrough video

Record a Loom or similar screen recording, **maximum 5 minutes**. Treat it like you are walking a ZenML engineer through your PR.

Show:

- the simulated crash,
- the resume using the same `run_id`,
- the run inspection UX,
- one important design trade-off,
- and one note about how you used or did not use AI tooling.

We are not grading video production quality. We are looking for clarity of thinking and ownership of the implementation.

### 4. Product polish

Make the tool feel good for a Python developer:

- Clear function names and type hints.
- Helpful CLI output.
- Friendly failure modes.
- Tests that cover the resume behavior and the run inspection output/data.
- A short `SOLUTION.md` explaining how to run it, how you designed it, what trade-offs you made, and linking your walkthrough video.

### 5. AI diary

AI coding tools are allowed and encouraged. They are part of how we work.

Add a short **AI Diary** section to `SOLUTION.md`:

- Which tools you used.
- What you asked them to do.
- What you accepted, changed, or rejected.
- One place where you caught or corrected the AI.

If you did not use AI, write: `No AI used.`

## Optional Extensions

Pick at most one if you have time. We care more about a polished core than a sprawling demo.

- Implement the starter human-in-the-loop pause/approve flow for `t-002`.
- Add a tiny FastAPI endpoint or React view for run inspection.
- Add a ZenML pipeline wrapper around the support agent flow.
- Add a new framework-adapter-style API, for example wrapping a function that looks like an OpenAI SDK or PydanticAI call.
- Add observability: structured logs, spans, or an exportable timeline.

## Getting Started

Install dependencies with `uv`:

```bash
uv sync --extra dev
```

Run the starter flow:

```bash
uv run python -m zenml_product_challenge.cli run --ticket-id t-001
```

Simulate the crash/resume loop:

```bash
CRASH_AFTER_DRAFT=1 uv run python -m zenml_product_challenge.cli run --ticket-id t-001 --run-id demo-crash
uv run python -m zenml_product_challenge.cli run --ticket-id t-001 --run-id demo-crash
uv run python -m zenml_product_challenge.cli status --run-id demo-crash
```

Run the tests:

```bash
uv run pytest
```

If you do not have `uv` installed yet:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The starter tests describe the required contract. The starter suite should begin with one failing test: `test_resume_reuses_completed_checkpoints`. That failure is intentional and should pass once checkpoint reuse is implemented.

## Repository Structure

```text
.
├── README.md
├── SOLUTION_TEMPLATE.md
├── data/
│   └── tickets.json
├── pyproject.toml
├── src/
│   └── zenml_product_challenge/
│       ├── agent.py
│       ├── cli.py
│       ├── runtime.py
│       └── store.py
└── tests/
    └── test_runtime_contract.py
```

## Deliverables

Submit a private GitHub repo. Add collaborators: `htahir1`, `stefannica`, and `AlexejPenner`.

Your repository should contain:

1. Your implemented code.
2. Tests for the core behavior.
3. A `SOLUTION.md` based on `SOLUTION_TEMPLATE.md`.
4. A link to your maximum 5-minute walkthrough video.
5. Any notes needed to run and evaluate your solution.

Please do not commit secrets, virtual environments, cache folders, or large generated files.

## Evaluation Criteria

We are looking for the engineer who makes the small thing excellent.

- **Python craft:** clean API, type hints, simple design, readable code.
- **Product sense:** the CLI and errors feel obvious to a Python developer.
- **Durability model:** resume and inspection semantics are coherent.
- **Testing judgment:** the risky paths are covered without excessive ceremony.
- **Ownership:** your video and writeup show you understand the implementation and trade-offs.
- **Velocity with quality:** the solution is scoped, finished, and easy to run.
- **AI discipline:** you can use agents while still owning every line.

## Time Management

If you run out of time, stop coding and write a short note in `SOLUTION.md`:

- what works,
- what is incomplete,
- where the design would go next,
- and what specific issue blocked you.

That note is useful signal. We value clear engineering judgment more than theatrical completeness.

Good luck. We are excited to see how you shape the developer experience.
