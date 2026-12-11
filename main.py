from models import RunSession


def main() -> None:
    sample_double = RunSession(
        activity_id="21280734193",
        date="2026-12-08",
        name="Evening Run",
        distance_mi=3.11,
        moving_time_sec=1901,
        avg_pace_sec=610.35,
        elevation_ft=0.0,
        training_load=56,
        location="Chelsea, MA",
        gym_split="Legs",
        gym_sets=21,
    )

    sample_rest = RunSession(
        activity_id="19900504329",
        date="2026-08-25",
        name="Evening Run",
        distance_mi=3.01,
        moving_time_sec=1489,
        avg_pace_sec=494.19,
        elevation_ft=23.0,
        training_load=77,
        location="Chelsea, MA",
    )

    for session in (sample_double, sample_rest):
        print(session)
        print(
            f"  -> Pace: {session.formatted_pace()} | "
            f"Double Day: {session.is_double_day()} | "
            f"Fatigue Index: {session.fatigue_index()}"
        )


if __name__ == "__main__":
    main()