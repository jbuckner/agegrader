"""Small helpers for time and distance conversion and list lookups."""

from __future__ import annotations

from collections.abc import Sequence

MILES_PER_KM = 0.621371


def seconds_to_duration(seconds: float) -> str:
    """Format seconds as ``H:MM:SS``."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def miles_to_kilometers(miles: float) -> float:
    return miles / MILES_PER_KM


def kilometers_to_miles(km: float) -> float:
    return km * MILES_PER_KM


def next_highest_in_list(number_list: Sequence[float], target: float) -> float:
    """Smallest value >= ``target``, or the largest value if none is."""
    ordered = sorted(number_list)
    for number in ordered:
        if number >= target:
            return number
    return ordered[-1]


def next_lowest_in_list(number_list: Sequence[float], target: float) -> float:
    """Largest value <= ``target``, or the smallest value if none is."""
    ordered = sorted(number_list, reverse=True)
    for number in ordered:
        if number <= target:
            return number
    return ordered[-1]
