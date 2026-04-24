"""Naive flow/checkpoint primitives for candidates to improve."""

from __future__ import annotations

import functools
import hashlib
import json
import os
import time
from collections.abc import Callable
from contextvars import ContextVar
from typing import Any, TypeVar, cast
from uuid import uuid4

from zenml_product_challenge.store import LocalStore

F = TypeVar("F", bound=Callable[..., Any])

_CURRENT_RUN_ID: ContextVar[str | None] = ContextVar("current_run_id", default=None)
_STORE = LocalStore()


class WaitingForReview(RuntimeError):
    """Raised when a flow needs a human decision before it can continue."""

    def __init__(self, run_id: str, prompt: str, draft: str) -> None:
        super().__init__(f"Run {run_id} is waiting for human review.")
        self.run_id = run_id
        self.prompt = prompt
        self.draft = draft


def stable_hash(value: Any) -> str:
    """Return a short, stable-ish hash for JSON-serializable values."""

    encoded = json.dumps(value, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:12]


def flow(func: F) -> F:
    """Wrap a function in a run context.

    Starter behavior:
    - creates or accepts a run_id
    - stores only a top-level run status

    Candidate behavior should add coherent resume semantics.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, run_id: str | None = None, **kwargs: Any) -> Any:
        resolved_run_id = run_id or f"run-{uuid4().hex[:8]}"
        token = _CURRENT_RUN_ID.set(resolved_run_id)
        run = _STORE.load_run(resolved_run_id)
        run["status"] = "running"
        run["started_at"] = run.get("started_at", time.time())
        _STORE.save_run(resolved_run_id, run)

        try:
            result = func(*args, **kwargs)
        except WaitingForReview as exc:
            run = _STORE.load_run(resolved_run_id)
            run["status"] = "waiting_for_review"
            run["review"] = {"prompt": exc.prompt, "draft": exc.draft}
            _STORE.save_run(resolved_run_id, run)
            raise
        except Exception as exc:
            run = _STORE.load_run(resolved_run_id)
            run["status"] = "failed"
            run["error"] = repr(exc)
            _STORE.save_run(resolved_run_id, run)
            raise
        else:
            run = _STORE.load_run(resolved_run_id)
            run["status"] = "completed"
            run["result"] = result
            run["completed_at"] = time.time()
            _STORE.save_run(resolved_run_id, run)
            return result
        finally:
            _CURRENT_RUN_ID.reset(token)

    return cast(F, wrapper)


def checkpoint(func: F) -> F:
    """Mark a function as a durable checkpoint.

    Starter behavior records that the function ran, but it does not restore
    cached outputs. This is the core gap candidates should close.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        run_id = _CURRENT_RUN_ID.get()
        if run_id is None:
            return func(*args, **kwargs)

        checkpoint_key = f"{func.__name__}:{stable_hash({'args': args, 'kwargs': kwargs})}"
        started_at = time.time()
        result = func(*args, **kwargs)

        run = _STORE.load_run(run_id)
        run.setdefault("checkpoints", []).append(
            {
                "name": func.__name__,
                "key": checkpoint_key,
                "status": "completed",
                "started_at": started_at,
                "completed_at": time.time(),
                "output": result,
            }
        )
        _STORE.save_run(run_id, run)
        return result

    return cast(F, wrapper)


def request_review(prompt: str, draft: str) -> str:
    """Pause for human review unless an approval has already been recorded."""

    run_id = _CURRENT_RUN_ID.get()
    if run_id is None:
        return draft

    run = _STORE.load_run(run_id)
    decision = run.get("review_decision")
    if decision:
        return str(decision["response"])

    raise WaitingForReview(run_id=run_id, prompt=prompt, draft=draft)


def approve(run_id: str, response: str | None = None) -> None:
    """Record a human approval.

    This helper is deliberately minimal. Candidates should decide whether it
    belongs here, in the store, or behind a stronger command/API boundary.
    """

    run = _STORE.load_run(run_id)
    review = run.get("review") or {}
    run["review_decision"] = {
        "response": response or review.get("draft") or "",
        "approved_at": time.time(),
    }
    run["status"] = "approved"
    _STORE.save_run(run_id, run)


def reset_store_for_tests(root: str) -> None:
    """Point the module-level store at a test directory."""

    global _STORE
    os.environ["KITARU_CHALLENGE_STORE"] = root
    _STORE = LocalStore(root)
