from models import TrainingLog


def main() -> None:
    log = TrainingLog()
    log.load_and_clean()
    print(f"Loaded {len(log.sessions)} valid runs.")
    print(log.compare_lift_vs_run_only())


if __name__ == "__main__":
    main()