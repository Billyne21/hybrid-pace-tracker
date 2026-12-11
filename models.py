from dataclasses import dataclass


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