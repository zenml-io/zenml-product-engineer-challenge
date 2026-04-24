from __future__ import annotations

import json
from pathlib import Path

from zenml_product_challenge.agent import run_support_flow
from zenml_product_challenge.runtime import reset_store_for_tests

import pytest


@pytest.fixture(autouse=True)
def isolated_store(tmp_path: Path) -> None:
    reset_store_for_tests(str(tmp_path))


def load_run(tmp_path: Path, run_id: str) -> dict:
    return json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8"))


def test_resume_reuses_completed_checkpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A crashed run should not repeat already completed checkpoints."""

    run_id = "resume-contract"
    monkeypatch.setenv("CRASH_AFTER_DRAFT", "1")

    with pytest.raises(RuntimeError):
        run_support_flow(ticket_id="t-001", run_id=run_id)

    failed_run = load_run(tmp_path, run_id)
    completed_before_resume = list(failed_run["checkpoints"])
    assert [step["name"] for step in completed_before_resume] == ["classify_ticket"]

    monkeypatch.delenv("CRASH_AFTER_DRAFT")
    run_support_flow(ticket_id="t-001", run_id=run_id)

    resumed_run = load_run(tmp_path, run_id)
    completed_after_resume = resumed_run["checkpoints"]

    assert resumed_run["status"] == "completed"
    assert [step["name"] for step in completed_after_resume].count("classify_ticket") == 1
    assert any(step.get("last_action") == "restored" for step in completed_after_resume)


def test_run_state_is_human_readable(tmp_path: Path) -> None:
    run_id = "replay-contract"
    run_support_flow(ticket_id="t-001", run_id=run_id)

    stored = load_run(tmp_path, run_id)

    assert stored["run_id"] == run_id
    assert stored["status"] == "completed"
    assert len(stored["checkpoints"]) >= 3
    assert all("name" in checkpoint for checkpoint in stored["checkpoints"])
    assert all("status" in checkpoint for checkpoint in stored["checkpoints"])


def test_checkpoint_identity_accounts_for_inputs(tmp_path: Path) -> None:
    first_run_id = "input-contract-a"
    second_run_id = "input-contract-b"

    first = run_support_flow(ticket_id="t-001", run_id=first_run_id)
    second = run_support_flow(ticket_id="t-003", run_id=second_run_id)

    first_run = load_run(tmp_path, first_run_id)
    second_run = load_run(tmp_path, second_run_id)
    first_classification = next(
        step for step in first_run["checkpoints"] if step["name"] == "classify_ticket"
    )
    second_classification = next(
        step for step in second_run["checkpoints"] if step["name"] == "classify_ticket"
    )

    assert first_classification["key"] != second_classification["key"]
    assert first["response"] != second["response"]
