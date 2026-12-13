from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from models import TrainingLog, format_seconds_pace

console = Console()


def show_summary(log: TrainingLog) -> None:
    """Display an executive Rich summary panel of hybrid training load."""
    stats = log.summary_stats()
    body = (
        f"[bold cyan]Total Valid Runs:[/bold cyan] {stats['total_runs']} "
        f"({stats['run_only_count']} Run-Only | {stats['double_day_count']} Lift + Run)\n"
        f"[bold cyan]Total Distance:[/bold cyan] {stats['total_miles']} mi\n"
        f"[bold green]Run-Only Avg Pace:[/bold green] {stats['run_only_avg_pace']}\n"
        f"[bold yellow]Lift + Run Avg Pace:[/bold yellow] {stats['lift_day_avg_pace']} "
        f"([red]+{stats['pace_penalty_sec']}s /mi slower[/red])"
    )
    console.print(Panel(body, title="Hybrid Pace Tracker — Season Overview", border_style="bright_blue"))


def show_split_comparison(log: TrainingLog) -> None:
    """Display a Rich table comparing pace across Rest, Pull, Push, and Legs days."""
    df = log.compare_lift_vs_run_only()
    table = Table(title="Running Pace by Same-Day Gym Split", header_style="bold magenta")
    table.add_column("Gym Split", style="bold")
    table.add_column("Runs", justify="right")
    table.add_column("Avg Distance", justify="right")
    table.add_column("Avg Pace", justify="right")
    table.add_column("Avg Gym Sets", justify="right")

    for row in df.iter_rows(named=True):
        split_label = "Rest (Run-Only)" if row["split"] == "Rest" else row["split"]
        pace_str = format_seconds_pace(row["avg_pace_sec"])
        style = "red" if row["split"] == "Legs" else ("green" if row["split"] == "Rest" else "white")
        table.add_row(
            split_label,
            str(row["run_count"]),
            f"{row['avg_miles']:.2f} mi",
            pace_str,
            f"{row['avg_gym_sets']:.1f}",
            style=style,
        )

    console.print(table)


def show_top_runs(log: TrainingLog) -> None:
    """Prompt for how many runs to rank and display a Rich leaderboard."""
    raw_count = Prompt.ask("How many fastest runs to display?", default="5")
    try:
        limit = int(raw_count)
        if limit <= 0:
            raise ValueError("Count must be at least 1.")
    except ValueError as err:
        console.print(f"[bold red]Invalid number:[/bold red] {err}")
        return

    runs = log.top_runs(limit)
    table = Table(title=f"Top {len(runs)} Fastest Runs", header_style="bold cyan")
    table.add_column("Rank", justify="right")
    table.add_column("Date")
    table.add_column("Workout")
    table.add_column("Distance", justify="right")
    table.add_column("Avg Pace", justify="right", style="bold green")
    table.add_column("Same-Day Lift")
    table.add_column("Fatigue Index", justify="right")

    for idx, session in enumerate(runs, start=1):
        lift_label = f"{session.gym_split} ({session.gym_sets} sets)" if session.is_double_day() else "Rest"
        table.add_row(
            str(idx),
            session.date,
            session.name,
            f"{session.distance_mi:.2f} mi",
            session.formatted_pace(),
            lift_label,
            str(session.fatigue_index()),
        )

    console.print(table)


def handle_log_gym(log: TrainingLog) -> None:
    """Interactively log a new Push/Pull/Legs workout with full input validation."""
    date_str = Prompt.ask("Workout date (YYYY-MM-DD)")
    split = Prompt.ask("Gym split (Push / Pull / Legs)")
    sets_raw = Prompt.ask("Total working sets")
    notes = Prompt.ask("Session notes", default="Logged via CLI")

    try:
        total_sets = int(sets_raw)
        log.append_gym_session(date_str=date_str, split=split, total_sets=total_sets, notes=notes)
        console.print(f"[bold green]Saved {split.title()} session ({total_sets} sets) on {date_str}![/bold green]")
    except ValueError as err:
        console.print(f"[bold red]Could not save workout:[/bold red] {err}")


def main() -> None:
    log = TrainingLog()
    try:
        log.load_and_clean()
    except FileNotFoundError as err:
        console.print(f"[bold red]Startup Error:[/bold red] {err}")
        return

    while True:
        console.print(
            "\n[bold bright_blue]=== Hybrid Pace Tracker Menu ===[/bold bright_blue]\n"
            "  [bold]1.[/bold] Season Overview & Split Comparison\n"
            "  [bold]2.[/bold] Top Fastest Runs Leaderboard\n"
            "  [bold]3.[/bold] Log New Gym Session (Push / Pull / Legs)\n"
            "  [bold]4.[/bold] Exit"
        )
        choice = Prompt.ask("Select an option", choices=["1", "2", "3", "4"], default="1")

        if choice == "1":
            show_summary(log)
            show_split_comparison(log)
        elif choice == "2":
            show_top_runs(log)
        elif choice == "3":
            handle_log_gym(log)
        elif choice == "4":
            console.print("[cyan]Keep pushing the pace. Goodbye![/cyan]")
            break


if __name__ == "__main__":
    main()