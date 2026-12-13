from rich.console import Console
from rich.panel import Panel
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


def main() -> None:
    log = TrainingLog()
    log.load_and_clean()
    show_summary(log)
    show_split_comparison(log)


if __name__ == "__main__":
    main()