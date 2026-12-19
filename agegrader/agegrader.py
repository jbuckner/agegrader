"""Age-graded performance calculations for road races."""

from __future__ import annotations

import json
import math
from importlib import resources
from os import PathLike
from typing import Any, Literal, TextIO

from .utils import (
    kilometers_to_miles,
    next_highest_in_list,
    next_lowest_in_list,
)

EDITIONS = ("2015", "2020", "2025")
DEFAULT_EDITION = "2025"

Interpolation = Literal["linear", "log"]

#: How each bundled edition estimates distances that have no table of their own.
EDITION_INTERPOLATION: dict[str, Interpolation] = {
    "2015": "linear",
    "2020": "linear",
    "2025": "log",
}


class AgeGrader:
    """
    Calculates age graded performance, finish times, and paces.

    Usage::

        age_grader = AgeGrader()

        age_grader.age_graded_performance_factor(age, gender, distance, seconds)
        # the age graded performance factor as a decimal (.83 = 83%)

        age_grader.age_graded_finish_time(age, gender, distance, seconds)
        # the age graded finish time in seconds

        age_grader.age_graded_seconds_per_mile(age, gender, distance, seconds)
        # the age graded pace in seconds per mile

        age_grader.age_gender_distance_record(age, gender, distance)
        # the adjusted record for the given age, gender, and distance

        age_grader.gender_distance_record(gender, distance)
        # the open ("world record") standard for the gender and distance

    ``distance`` is in kilometers and ``gender`` is ``"M"`` or ``"F"``
    (case-insensitive).

    ``edition`` selects the bundled WMA/USATF road standards: ``"2015"``,
    ``"2020"`` or ``"2025"`` (the default)::

        AgeGrader(edition="2015")

    A custom data file (an open file object or a path) may be passed in
    instead; it is interpolated linearly unless ``interpolation="log"``::

        with open('path/to/custom_data.json') as dat:
            a = AgeGrader(dat)

    Interpolation of distances that have no table: ``"linear"`` interpolates
    the standard in seconds linearly in distance (2015, 2020). ``"log"``
    (2025) interpolates the age factor (open-class time divided by the age
    standard) linearly in the logarithm of distance, as the 2025 standards
    do, and the open-class time linearly in distance.
    """

    def __init__(
        self,
        data_file: TextIO | str | PathLike[str] | None = None,
        edition: str = DEFAULT_EDITION,
        interpolation: Interpolation | None = None,
    ):
        self.edition: str | None = None
        if data_file is None:
            if edition not in EDITIONS:
                raise ValueError(f"unknown edition {edition!r}; choose from {EDITIONS}")
            self.edition = edition
            if interpolation is None:
                interpolation = EDITION_INTERPOLATION[edition]
            text = (
                resources.files(__package__)
                .joinpath("data", f"{edition}.json")
                .read_text(encoding="utf-8")
            )
            self.age_grading_data: list[dict[str, Any]] = json.loads(text)
        elif isinstance(data_file, (str, PathLike)):
            with open(data_file, encoding="utf-8") as dat:
                self.age_grading_data = json.load(dat)
        else:
            self.age_grading_data = json.load(data_file)
        self.interpolation: Interpolation = interpolation or "linear"
        self.distances: list[float] = sorted(
            {entry["distance"] for entry in self.age_grading_data}
        )

    def age_graded_performance_factor(
        self, age: int, gender: str, distance: float, seconds: float
    ) -> float | None:
        """
        Age-graded performance factor as a decimal. For instance .83 = 83%

        Returns None if age data not available.
        """
        record = self.age_gender_distance_record(age, gender, distance)
        if record:
            return record / seconds
        return None

    def age_graded_finish_time(
        self, age: int, gender: str, distance: float, seconds: float
    ) -> float | None:
        """
        Age-graded finish time in seconds.

        Returns None if age data not available.
        """
        gdr = self.gender_distance_record(gender, distance)
        agpf = self.age_graded_performance_factor(age, gender, distance, seconds)
        if agpf:
            return gdr / agpf
        return None

    def age_graded_seconds_per_mile(
        self, age: int, gender: str, distance: float, seconds: float
    ) -> float | None:
        """
        Age-graded pace in seconds per mile.

        Returns None if age data not available.
        """
        miles = kilometers_to_miles(distance)
        agft = self.age_graded_finish_time(age, gender, distance, seconds)
        if agft:
            return agft / miles
        return None

    def age_gender_distance_record(
        self, age: int, gender: str, distance: float
    ) -> float | None:
        """
        Record in seconds for the given age, gender, and distance.

        Returns None if age data not available.
        """
        lower = self._lower_distance_entry(gender, distance)
        higher = self._higher_distance_entry(gender, distance)

        lower_age = [item for item in lower["ages"] if item["age"] == age]
        higher_age = [item for item in higher["ages"] if item["age"] == age]

        if not lower_age or not higher_age:
            return None

        lower_seconds = lower_age[0]["seconds"]
        higher_seconds = higher_age[0]["seconds"]
        if self.interpolation == "log":
            if self._distance_ratio(distance) == 0:
                return float(lower_seconds)
            factor_low = lower["seconds"] / lower_seconds
            factor_high = higher["seconds"] / higher_seconds
            factor = factor_low + (factor_high - factor_low) * self._log_ratio(distance)
            return float(self.gender_distance_record(gender, distance) / factor)
        diff = higher_seconds - lower_seconds
        return float(lower_seconds + diff * self._distance_ratio(distance))

    def gender_distance_record(self, gender: str, distance: float) -> float:
        """Open record in seconds for the given gender and distance."""
        lower = self._lower_distance_entry(gender, distance)
        higher = self._higher_distance_entry(gender, distance)
        diff = higher["seconds"] - lower["seconds"]
        return float(lower["seconds"] + self._distance_ratio(distance) * diff)

    def _higher_distance_entry(self, gender: str, distance: float) -> dict[str, Any]:
        return self._gender_distance_entry(gender, self._next_higher_distance(distance))

    def _lower_distance_entry(self, gender: str, distance: float) -> dict[str, Any]:
        return self._gender_distance_entry(gender, self._next_lower_distance(distance))

    def _gender_distance_entry(self, gender: str, distance: float) -> dict[str, Any]:
        for entry in self.age_grading_data:
            if entry["gender"] == gender.upper() and entry["distance"] == distance:
                return entry
        raise ValueError(f"no data for gender {gender!r} at {distance} km")

    def _next_higher_distance(self, distance: float) -> float:
        return next_highest_in_list(self.distances, distance)

    def _next_lower_distance(self, distance: float) -> float:
        return next_lowest_in_list(self.distances, distance)

    def _distance_ratio(self, distance: float) -> float:
        """
        How far ``distance`` sits between the surrounding table distances.

        For 7.5km with 5km and 10km tables this is 0.5. Record times are
        linearly interpolated with it: for a 35-year-old male the 5k record
        is 796 seconds and the 10k is 1618, so 7.5km is
        796 + (1618 - 796) * 0.5 = 1207 seconds.
        """
        lower = self._next_lower_distance(distance)
        upper = self._next_higher_distance(distance)
        diff = upper - lower
        if diff == 0:
            return 0
        return (distance - lower) / diff

    def _log_ratio(self, distance: float) -> float:
        """Like ``_distance_ratio`` but on a log-distance scale."""
        lower = self._next_lower_distance(distance)
        upper = self._next_higher_distance(distance)
        if upper == lower:
            return 0
        return math.log(distance / lower) / math.log(upper / lower)
