"""A small support triage agent used by the challenge."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from zenml_product_challenge.runtime import checkpoint, flow, request_review

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "tickets.json"


def load_ticket(ticket_id: str) -> dict[str, Any]:
    tickets = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            return ticket
    raise ValueError(f"Unknown ticket_id: {ticket_id}")


@checkpoint
def classify_ticket(ticket: dict[str, Any]) -> dict[str, Any]:
    body = ticket["body"].lower()
    if "approval" in body or "review" in body:
        return {"category": "human_review", "confidence": 0.58}
    if "resume" in body or "crashed" in body:
        return {"category": "durability", "confidence": 0.91}
    return {"category": "general", "confidence": 0.72}


@checkpoint
def draft_response(ticket: dict[str, Any], classification: dict[str, Any]) -> str:
    if os.getenv("CRASH_AFTER_DRAFT") == "1":
        raise RuntimeError("Simulated crash after an expensive draft call.")

    if classification["category"] == "durability":
        return (
            "Use durable checkpoints so completed work is restored on resume. "
            "Replay the run timeline to inspect which step completed before the crash."
        )
    if classification["category"] == "human_review":
        return (
            "Your workflow should pause for approval before sending low-confidence "
            "generated replies."
        )
    return "Thanks for the report. We will take a look and follow up."


@checkpoint
def send_response(ticket: dict[str, Any], response: str) -> dict[str, str]:
    return {
        "ticket_id": ticket["id"],
        "status": "sent",
        "response": response,
    }


@flow
def run_support_flow(ticket_id: str) -> dict[str, str]:
    ticket = load_ticket(ticket_id)
    classification = classify_ticket(ticket)
    draft = draft_response(ticket, classification)

    if classification["confidence"] < 0.7:
        draft = request_review(
            prompt=f"Approve response for {ticket['id']}?",
            draft=draft,
        )

    return send_response(ticket, draft)
