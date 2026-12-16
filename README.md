# Hybrid Pace Tracker

A command-line fitness analytics tool built in Python for **CSC-225: Advanced Python Programming** (Fall 2026). It combines my Strava running history (`data/strava_runs.csv`) with my 3-day Push/Pull/Legs lifting log (`data/gym_log.csv`) to measure how heavy lifting days affect my running pace.

![Architecture Diagram](diagram.jpg)

---

## Features & Findings
* **Polars Data Cleaning & Join:** Filters out non-run activities (`Walk`), standardizes inconsistent gym split labels (`"legs "`, `"PUSH"`), and left-joins 49 Strava runs (168.41 miles total) with 37 lifting sessions by date.
* **Same-Day Split Comparison:** Groups runs by `Rest (Run-Only)`, `Pull`, `Push`, and `Legs` days—showing an average pace of **9:11 /mi** on run-only days versus **10:45 /mi** on lift+run days (`+94.3s /mi` slower overall, and **11:20 /mi** after heavy Legs sessions).
* **Interactive Rich CLI:** Displays a color-coded overview panel, split comparison table, fastest-runs leaderboard with a custom `fatigue_index()`, and an interactive workout logger that validates dates, splits, and set counts before appending to `data/gym_log.csv`.

---

## Setup & How to Run

This project uses [`uv`](https://docs.astral.sh/uv/) for dependency management (`polars` and `rich`).

```bash
git clone https://github.com/Billyne21/hybrid-pace-tracker.git
cd hybrid-pace-tracker
uv run main.py
```