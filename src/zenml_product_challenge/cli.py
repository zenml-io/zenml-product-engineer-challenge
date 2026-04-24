"""Command line interface for the challenge starter."""

from __future__ import annotations

import json

import click

from zenml_product_challenge.agent import run_support_flow
from zenml_product_challenge.runtime import WaitingForReview, approve as approve_run
from zenml_product_challenge.store import LocalStore


@click.group()
def cli() -> None:
    """Run and inspect the durable-agent challenge."""


@cli.command()
@click.option("--ticket-id", required=True, help="Ticket id from data/tickets.json.")
@click.option("--run-id", default=None, help="Optional run id to resume.")
def run(ticket_id: str, run_id: str | None) -> None:
    """Run the support flow."""

    try:
        result = run_support_flow(ticket_id=ticket_id, run_id=run_id)
    except WaitingForReview as exc:
        click.echo(f"Run {exc.run_id} is waiting for review.")
        click.echo(f"Draft: {exc.draft}")
        click.echo(f"Approve with: python -m zenml_product_challenge.cli approve --run-id {exc.run_id}")
        raise click.exceptions.Exit(2)

    click.echo(json.dumps(result, indent=2))


@cli.command()
@click.option("--run-id", required=True)
def status(run_id: str) -> None:
    """Print stored run state."""

    store = LocalStore()
    click.echo(json.dumps(store.load_run(run_id), indent=2, sort_keys=True))


@cli.command()
@click.option("--run-id", required=True)
def replay(run_id: str) -> None:
    """Print a basic replay timeline."""

    store = LocalStore()
    run_payload = store.load_run(run_id)
    click.echo(f"Run: {run_payload['run_id']} ({run_payload.get('status')})")
    for index, checkpoint in enumerate(run_payload.get("checkpoints", []), start=1):
        click.echo(f"{index}. {checkpoint['name']} - {checkpoint['status']}")


@cli.command()
@click.option("--run-id", required=True)
@click.option("--response", default=None, help="Optional edited response.")
def approve(run_id: str, response: str | None) -> None:
    """Approve a waiting run."""

    approve_run(run_id=run_id, response=response)
    click.echo(f"Approved run {run_id}. Re-run the same command with --run-id to resume.")


if __name__ == "__main__":
    cli()
