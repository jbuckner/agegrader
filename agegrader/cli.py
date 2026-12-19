"""Command line interface: ``agegrader age gender distance_km seconds``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from .agegrader import DEFAULT_EDITION, EDITIONS, AgeGrader


def _format_time(total_seconds: float) -> str:
    minutes, seconds = divmod(round(total_seconds), 60)
    return f"{minutes}:{seconds:02d}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agegrader")
    parser.add_argument("age", help="athlete's age", type=int)
    parser.add_argument("gender", help="M or F", choices=["m", "f", "M", "F"])
    parser.add_argument("distance_in_km", help="distance in kilometers", type=float)
    parser.add_argument(
        "finish_time_in_seconds", help="finish time in seconds", type=float
    )
    parser.add_argument(
        "--file_path", help="optional data file path to override the default data"
    )
    parser.add_argument(
        "--edition",
        choices=EDITIONS,
        default=DEFAULT_EDITION,
        help="bundled WMA/USATF standards edition (default: %(default)s); "
        "ignored with --file_path",
    )
    args = parser.parse_args(argv)

    grader = AgeGrader(data_file=args.file_path, edition=args.edition)
    gender = args.gender.upper()
    params = (args.age, gender, args.distance_in_km, args.finish_time_in_seconds)

    agpf = grader.age_graded_performance_factor(*params)
    agft = grader.age_graded_finish_time(*params)
    pace = grader.age_graded_seconds_per_mile(*params)
    if agpf is None or agft is None or pace is None:
        parser.exit(1, "No age grading data for that age.\n")

    print(
        f"Age Graded Performance: {round(agpf * 100, 1)}% "
        f"{_format_time(agft)} {_format_time(pace)}/mile"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
