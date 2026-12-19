import json
from pathlib import Path

import pytest

from agegrader import DEFAULT_EDITION, EDITIONS, AgeGrader
from agegrader.cli import main

HERE = Path(__file__).parent


def test_default_edition_is_2025():
    assert DEFAULT_EDITION == "2025"
    assert AgeGrader().edition == "2025"
    assert AgeGrader().interpolation == "log"
    assert AgeGrader(edition="2015").interpolation == "linear"


def test_unknown_edition():
    with pytest.raises(ValueError):
        AgeGrader(edition="1999")


def test_custom_file_has_no_edition():
    g = AgeGrader(HERE / "test_data.json")
    assert g.edition is None
    assert g.interpolation == "linear"


def test_2015_matches_results_from_before_editions_existed():
    """Exact (bit-for-bit) results produced by the pre-edition implementation."""
    g = AgeGrader(edition="2015")
    cases = json.loads((HERE / "golden_2015.json").read_text())
    assert len(cases) > 900
    for age, sex, dist, secs, *expected in cases:
        got = [
            g.age_graded_performance_factor(age, sex, dist, secs),
            g.age_graded_finish_time(age, sex, dist, secs),
            g.age_graded_seconds_per_mile(age, sex, dist, secs),
            g.age_gender_distance_record(age, sex, dist),
            g.gender_distance_record(sex, dist),
        ]
        assert got == expected, (age, sex, dist, secs)


# Values read directly from the published spreadsheets (AgeStdSec sheets).
# (edition, gender, distance km) -> open-class seconds
OPEN_CLASS = {
    ("2015", "M", 5.0): 779,
    ("2020", "M", 5.0): 771,
    ("2020", "M", 10.0): 1584,
    ("2020", "M", 42.195): 7299,
    ("2025", "M", 5.0): 769,
    ("2025", "M", 10.0): 1584,
    ("2025", "M", 42.195): 7235,
}
# (edition, gender, age, distance km) -> age standard seconds
AGE_STANDARD = {
    ("2015", "M", 5, 5.0): 1286,
    ("2020", "M", 5, 5.0): 1272,
    ("2020", "M", 10, 5.0): 922,
    ("2025", "M", 8, 5.0): 1000,
    ("2025", "M", 35, 5.0): 783,
    ("2025", "M", 35, 10.0): 1599,
}


@pytest.mark.parametrize(("key", "expected"), OPEN_CLASS.items())
def test_open_class_spot_checks(key, expected):
    edition, gender, distance = key
    assert AgeGrader(edition=edition).gender_distance_record(gender, distance) == (
        expected
    )


@pytest.mark.parametrize(("key", "expected"), AGE_STANDARD.items())
def test_age_standard_spot_checks(key, expected):
    edition, gender, age, distance = key
    got = AgeGrader(edition=edition).age_gender_distance_record(age, gender, distance)
    assert got == expected


@pytest.mark.parametrize("edition", EDITIONS)
def test_editions_are_complete(edition):
    g = AgeGrader(edition=edition)
    for gender in "MF":
        tables = [e for e in g.age_grading_data if e["gender"] == gender]
        assert len(tables) == len(g.distances)
        assert all([a["age"] for a in t["ages"]] == list(range(5, 101)) for t in tables)


def test_editions_differ():
    results = {
        e: AgeGrader(edition=e).age_graded_performance_factor(50, "M", 5.0, 1000)
        for e in EDITIONS
    }
    assert len(set(results.values())) == 3


CORE = (5.0, 10.0, 21.0975, 42.195)


def _factor_errors(interpolation, gender, edition="2025"):
    """Rebuild the non-core columns from the four core distances only.

    The 2025 standards are published for every distance, but were derived from
    the 5 km, 10 km, half marathon and marathon tables. Remove all other
    columns, estimate them back, and return the sorted relative errors of the
    age factors (open-class time divided by age standard) against the
    published columns.
    """
    full = AgeGrader(edition=edition)
    core = AgeGrader(edition=edition, interpolation=interpolation)
    core.age_grading_data = [e for e in full.age_grading_data if e["distance"] in CORE]
    core.distances = sorted(CORE)
    errors = []
    for entry in full.age_grading_data:
        d = entry["distance"]
        if entry["gender"] != gender or d in CORE or not 5.0 < d < 42.195:
            continue
        for a in entry["ages"]:
            est = core.age_gender_distance_record(a["age"], gender, d)
            est_factor = core.gender_distance_record(gender, d) / est
            errors.append(abs(est_factor / (entry["seconds"] / a["seconds"]) - 1))
    return sorted(errors)


@pytest.mark.parametrize("gender", ["M", "F"])
def test_2025_log_interpolation_reproduces_published_columns(gender):
    log_errors = _factor_errors("log", gender)
    linear_errors = _factor_errors("linear", gender)
    median = len(log_errors) // 2
    p99 = int(len(log_errors) * 0.99)
    assert log_errors[median] < 0.001
    assert log_errors[p99] < 0.005
    assert log_errors[median] < linear_errors[median] / 5


def test_log_interpolation_is_exact_at_table_distances():
    g = AgeGrader(edition="2025")
    for e in g.age_grading_data:
        for a in e["ages"][::10]:
            assert (
                g.age_gender_distance_record(a["age"], e["gender"], e["distance"])
                == a["seconds"]
            )


def test_cli_edition_flag(capsys):
    assert main(["50", "m", "5", "1000", "--edition", "2015"]) == 0
    out_2015 = capsys.readouterr().out
    assert main(["50", "m", "5", "1000"]) == 0
    out_default = capsys.readouterr().out
    assert out_2015 != out_default
    assert main(["50", "m", "5", "1000", "--edition", "2025"]) == 0
    assert capsys.readouterr().out == out_default
