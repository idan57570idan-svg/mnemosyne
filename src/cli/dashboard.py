"""Rich CLI dashboard for Mnemosyne."""
from __future__ import annotations
import os
import sys
import time
import argparse
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.progress import track
from rich import box
from src.memory.store import MemoryStore
from src.memory.forgetting import apply_forgetting
from src.agents.memory_agent import run as agent_run

console = Console()


def _store() -> MemoryStore:
    db = Path(os.environ.get("MNEMOSYNE_DB", "mnemosyne.db"))
    return MemoryStore(db)


def cmd_remember(args) -> None:
    store = _store()
    with console.status("[bold cyan]Storing memory...[/bold cyan]"):
        result = agent_run("ingest", content=args.text, session_id=args.session, store=store)

    console.print(Panel(
        f"[green]Stored[/green] memory_id=[bold]{result.get('memory_id','?')[:12]}...[/bold]\n"
        f"Salience: [yellow]{result.get('salience', 0):.2f}[/yellow]",
        title="[bold cyan]Mnemosyne — Remember[/bold cyan]",
        border_style="cyan",
    ))


def cmd_recall(args) -> None:
    store = _store()
    with console.status("[bold cyan]Recalling memories...[/bold cyan]"):
        result = agent_run("recall", content=args.query, token_budget=args.budget,
                           session_id=args.session, store=store)

    memories = result.get("memories", [])
    table = Table(
        title=f"[bold cyan]Recall Results[/bold cyan]  "
              f"[dim]({result.get('tokens_used',0)} / {args.budget} tokens)[/dim]",
        box=box.ROUNDED, show_lines=True,
    )
    table.add_column("Tier", style="magenta", width=10)
    table.add_column("Score", style="yellow", width=7)
    table.add_column("Retention", style="green", width=9)
    table.add_column("Content", style="white")

    for m in memories:
        tier = m.get("tier", m.get("category", "sem"))
        score = f"{m.get('_recall_score', 0):.3f}"
        ret = f"{m.get('retention', m.get('confidence', 1.0)):.2f}"
        content = m.get("content", "")[:120]
        table.add_row(tier, score, ret, content)

    console.print(table)
    console.print(
        f"[dim]Candidates scanned: {result.get('total_candidates', 0)} | "
        f"Strategy: {result.get('strategy', '?')} | "
        f"Budget remaining: {result.get('budget_remaining', 0)} tokens[/dim]"
    )


def cmd_consolidate(args) -> None:
    store = _store()
    with console.status("[bold magenta]Running consolidation (sleep phase)...[/bold magenta]"):
        result = agent_run("consolidate", store=store)

    console.print(Panel(
        f"Clusters processed: [bold]{result.get('clusters', 0)}[/bold]\n"
        f"New semantic facts: [bold green]{result.get('new_facts', 0)}[/bold green]\n"
        f"Contradictions resolved: [bold yellow]{result.get('contradictions_resolved', 0)}[/bold yellow]",
        title="[bold magenta]Consolidation Complete[/bold magenta]",
        border_style="magenta",
    ))


def cmd_forget(args) -> None:
    store = _store()
    with console.status("[bold red]Applying forgetting engine...[/bold red]"):
        result = agent_run("forget", store=store)

    console.print(Panel(
        f"[green]Active:  {result.get('active', 0)}[/green]\n"
        f"[yellow]Soft-deleted: {result.get('soft_deleted', 0)}[/yellow]\n"
        f"[orange1]Archived: {result.get('archived', 0)}[/orange1]\n"
        f"[red]Pruned: {result.get('pruned', 0)}[/red]",
        title="[bold red]Forgetting Engine Results[/bold red]",
        border_style="red",
    ))


def cmd_stats(args) -> None:
    store = _store()
    ep_active = store.count_episodic("active")
    ep_soft = store.count_episodic("soft_deleted")
    ep_arch = store.count_episodic("archived")
    ep_pruned = store.count_episodic("pruned")
    sem_active = store.count_semantic()

    ep_panel = Panel(
        f"Active:       [green]{ep_active}[/green]\n"
        f"Soft-deleted: [yellow]{ep_soft}[/yellow]\n"
        f"Archived:     [orange1]{ep_arch}[/orange1]\n"
        f"Pruned:       [red]{ep_pruned}[/red]",
        title="[bold]Episodic Store[/bold]",
        border_style="blue",
    )
    sem_panel = Panel(
        f"Active facts: [bold green]{sem_active}[/bold green]",
        title="[bold]Semantic Store[/bold]",
        border_style="green",
    )
    console.print(Columns([ep_panel, sem_panel]))


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mnemosyne",
        description="[bold cyan]Mnemosyne[/bold cyan] — Cognitive Memory Fabric for Qwen Agents",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("remember", help="Store a new memory")
    p.add_argument("text", help="Memory content")
    p.add_argument("--session", default="default")

    p = sub.add_parser("recall", help="Recall memories for a query")
    p.add_argument("query", help="Query string")
    p.add_argument("--budget", type=int, default=2048, help="Token budget")
    p.add_argument("--session", default="default")

    sub.add_parser("consolidate", help="Run consolidation (sleep) pass")
    sub.add_parser("forget", help="Run forgetting engine")
    sub.add_parser("stats", help="Show memory store statistics")

    args = parser.parse_args()
    dispatch = {
        "remember": cmd_remember,
        "recall": cmd_recall,
        "consolidate": cmd_consolidate,
        "forget": cmd_forget,
        "stats": cmd_stats,
    }
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
