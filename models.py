from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import polars as pl


def format_seconds_pace(pace_sec: float) -> str:
    """Format a pace in seconds per mile into MM:SS /mi."""
    minutes = int(pace_sec // 60)
    seconds = int(round(pace_sec % 60))
    if seconds == 60:
        minutes += 1
        seconds = 0
    return f"{minutes}:{seconds:02d} /mi"


@dataclass
class RunSession:
    """Represents a single Strava run paired with any same-day gym lifting session."""
    activity_id: str
    date: str
    name: str
    distance_mi: float
    moving_time_sec: int
    avg_pace_sec: float
    elevation_ft: float
    training_load: int
    location: str
    gym_split: str | None = None
    gym_sets: int = 0

    def formatted_pace(self) -> str:
        """Convert raw pace in seconds per mile into MM:SS /mi."""
        return format_seconds_pace(self.avg_pace_sec)

    def is_double_day(self) -> bool:
        """Return True if a Push/Pull/Legs workout happened on the same date."""
        return self.gym_split is not None and self.gym_split != "Rest"

    def fatigue_index(self) -> float:
        """Estimate combined daily strain from run distance, pace, and gym sets."""
        base_run_strain = self.distance_mi * (self.avg_pace_sec / 60.0)
        gym_bonus = self.gym_sets * 1.5 if self.is_double_day() else 0.0
        return round(base_run_strain + gym_bonus, 1)


class TrainingLog:
    """Loads, cleans, and analyzes Strava runs alongside Push/Pull/Legs gym days."""

    VALID_SPLITS = ("Push", "Pull", "Legs")

    def __init__(self, runs_path: str = "data/strava_runs.csv", gym_path: str = "data/gym_log.csv"):
        self.runs_path = Path(runs_path)
        self.gym_path = Path(gym_path)
        self.df: pl.DataFrame = pl.DataFrame()
        self.sessions: list[RunSession] = []

    def load_and_clean(self) -> None:
        """Clean raw CSVs in Polars, join by date, and build RunSession objects."""
        if not self.runs_path.exists() or not self.gym_path.exists():
            raise FileNotFoundError("Missing data/strava_runs.csv or data/gym_log.csv.")

        raw_runs = pl.read_csv(self.runs_path)
        raw_gym = pl.read_csv(self.gym_path)

        clean_runs = (
            raw_runs.filter(pl.col("sport_type") == "Run")
            .with_columns(
                pl.col("date").str.strip_chars(),
                pl.col("training_load").fill_null(0).cast(pl.Int64),
                pl.col("location").fill_null("Indoor / Treadmill"),
            )
        )

        clean_gym = (
            raw_gym.with_columns(
                pl.col("date").str.strip_chars(),
                pl.col("split").str.strip_chars().str.to_titlecase(),
                pl.col("total_sets").fill_null(0).cast(pl.Int64),
            )
            .select(["date", "split", "total_sets"])
        )

        joined = clean_runs.join(clean_gym, on="date", how="left").with_columns(
            pl.col("split").fill_null("Rest"),
            pl.col("total_sets").fill_null(0),
            (pl.col("split").is_not_null() & (pl.col("split") != "Rest")).alias("is_lift_day"),
        )

        self.df = joined
        self.sessions = [
            RunSession(
                activity_id=str(row["activity_id"]),
                date=row["date"],
                name=row["name"],
                distance_mi=float(row["distance_mi"]),
                moving_time_sec=int(row["moving_time_sec"]),
                avg_pace_sec=float(row["avg_pace_sec"]),
                elevation_ft=float(row["elevation_ft"]),
                training_load=int(row["training_load"]),
                location=row["location"],
                gym_split=None if row["split"] == "Rest" else row["split"],
                gym_sets=int(row["total_sets"]),
            )
            for row in joined.iter_rows(named=True)
        ]

    def compare_lift_vs_run_only(self) -> pl.DataFrame:
        """Group runs by whether a Push/Pull/Legs session occurred the same day."""
        return (
            self.df.group_by("split")
            .agg(
                pl.len().alias("run_count"),
                pl.col("distance_mi").mean().round(2).alias("avg_miles"),
                pl.col("avg_pace_sec").mean().round(1).alias("avg_pace_sec"),
                pl.col("total_sets").mean().round(1).alias("avg_gym_sets"),
            )
            .sort("avg_pace_sec")
        )

    def summary_stats(self) -> dict[str, float | int | str]:
        """Compute high-level totals and pace penalty across all loaded runs."""
        total_runs = self.df.height
        total_miles = round(float(self.df["distance_mi"].sum()), 2)
        double_days = self.df.filter(pl.col("is_lift_day"))
        run_only_days = self.df.filter(~pl.col("is_lift_day"))

        rest_pace = float(run_only_days["avg_pace_sec"].mean())
        lift_pace = float(double_days["avg_pace_sec"].mean())
        pace_diff_sec = round(lift_pace - rest_pace, 1)

        return {
            "total_runs": total_runs,
            "total_miles": total_miles,
            "double_day_count": double_days.height,
            "run_only_count": run_only_days.height,
            "run_only_avg_pace": format_seconds_pace(rest_pace),
            "lift_day_avg_pace": format_seconds_pace(lift_pace),
            "pace_penalty_sec": pace_diff_sec,
        }

    def top_runs(self, n: int = 5) -> list[RunSession]:
        """Return the fastest n runs sorted by lowest average pace."""
        return sorted(self.sessions, key=lambda s: s.avg_pace_sec)[:n]

    def append_gym_session(
        self,
        date_str: str,
        split: str,
        total_sets: int,
        intensity: str = "Heavy",
        notes: str = "Logged via CLI",
    ) -> None:
        """Validate a new lifting session, append to gym_log.csv, and reload."""
        clean_date = date_str.strip()
        try:
            datetime.strptime(clean_date, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("Date must be in YYYY-MM-DD format (e.g. 2026-12-13).") from exc

        clean_split = split.strip().title()
        if clean_split not in self.VALID_SPLITS:
            raise ValueError(f"Split must be one of {', '.join(self.VALID_SPLITS)}.")

        if total_sets <= 0 or total_sets > 60:
            raise ValueError("Total sets must be between 1 and 60.")

        clean_notes = notes.strip().replace(",", ";") or "Logged via CLI"
        with self.gym_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"\n{clean_date},{clean_split},{total_sets},{intensity},{clean_notes}")

        self.load_and_clean()