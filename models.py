from dataclasses import dataclass
from pathlib import Path
import polars as pl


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
        minutes = int(self.avg_pace_sec // 60)
        seconds = int(round(self.avg_pace_sec % 60))
        if seconds == 60:
            minutes += 1
            seconds = 0
        return f"{minutes}:{seconds:02d} /mi"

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

    def __init__(self, runs_path: str = "data/strava_runs.csv", gym_path: str = "data/gym_log.csv"):
        self.runs_path = Path(runs_path)
        self.gym_path = Path(gym_path)
        self.df: pl.DataFrame = pl.DataFrame()
        self.sessions: list[RunSession] = []

    def load_and_clean(self) -> None:
        """Read both CSVs with Polars and join them by date."""
        if not self.runs_path.exists() or not self.gym_path.exists():
            raise FileNotFoundError("Missing data/strava_runs.csv or data/gym_log.csv.")

        raw_runs = pl.read_csv(self.runs_path)
        raw_gym = pl.read_csv(self.gym_path)

        # Initial join before cleaning split casing/whitespace or filtering Walk rows
        clean_runs = raw_runs.with_columns(
            pl.col("training_load").fill_null(0).cast(pl.Int64),
            pl.col("location").fill_null("Indoor / Treadmill"),
        )

        clean_gym = raw_gym.with_columns(
            pl.col("total_sets").fill_null(0).cast(pl.Int64),
        ).select(["date", "split", "total_sets"])

        joined = clean_runs.join(clean_gym, on="date", how="left").with_columns(
            pl.col("split").fill_null("Rest"),
            pl.col("total_sets").fill_null(0),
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