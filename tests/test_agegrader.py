import json
from pathlib import Path

import pytest

from agegrader import AgeGrader
from agegrader.cli import main
from agegrader.utils import (
    kilometers_to_miles,
    miles_to_kilometers,
    next_highest_in_list,
    next_lowest_in_list,
    seconds_to_duration,
)

TEST_DATA = Path(__file__).parent / "test_data.json"


@pytest.fixture(scope="module")
def grader() -> AgeGrader:
    return AgeGrader(edition="2015")


def test_performance_factor(grader):
    assert round(grader.age_graded_performance_factor(15, "M", 5.0, 1234), 3) == 0.654


def test_gender_is_case_insensitive(grader):
    assert grader.age_graded_performance_factor(
        15, "m", 5.0, 1234
    ) == grader.age_graded_performance_factor(15, "M", 5.0, 1234)


def test_none_if_age_not_found():
    with open(TEST_DATA) as dat:
        a = AgeGrader(dat)
    assert a.age_graded_performance_factor(15, "M", 5.0, 1234) is None


def test_data_file_path_accepted():
    a = AgeGrader(TEST_DATA)
    assert a.age_graded_performance_factor(5, "M", 5.0, 1286) == pytest.approx(1.0)
    assert AgeGrader(str(TEST_DATA)).distances == [5.0]


def test_exact_table_distance_record(grader):
    assert grader.gender_distance_record("M", 5.0) == 779
    assert grader.gender_distance_record("F", 42.195) == 8125


def test_interpolated_distance_record(grader):
    # 7.0 km sits between the 4 mile (6.4374 km, 1014 s) and 8 km (1272 s) tables.
    ratio = (7.0 - 6.4374) / (8.0 - 6.4374)
    assert grader.gender_distance_record("M", 7.0) == pytest.approx(
        1014 + (1272 - 1014) * ratio
    )


def test_distance_outside_tables_clamps(grader):
    assert grader.gender_distance_record("M", 1.0) == 779
    assert grader.gender_distance_record("M", 500.0) == 52800


def test_finish_time_and_pace_consistent(grader):
    agft = grader.age_graded_finish_time(40, "F", 10.0, 2400)
    pace = grader.age_graded_seconds_per_mile(40, "F", 10.0, 2400)
    assert pace == pytest.approx(agft / kilometers_to_miles(10.0))


def test_unknown_age_returns_none(grader):
    assert grader.age_graded_finish_time(2, "M", 5.0, 1234) is None
    assert grader.age_graded_seconds_per_mile(2, "M", 5.0, 1234) is None


def test_unknown_gender_raises(grader):
    with pytest.raises(ValueError):
        grader.gender_distance_record("X", 5.0)


def test_utils():
    values = [10, 5, 20]
    assert next_highest_in_list(values, 6) == 10
    assert next_highest_in_list(values, 99) == 20
    assert next_lowest_in_list(values, 6) == 5
    assert next_lowest_in_list(values, 1) == 5
    assert values == [10, 5, 20]  # not mutated
    assert seconds_to_duration(3725) == "1:02:05"
    assert miles_to_kilometers(kilometers_to_miles(5)) == pytest.approx(5)


def test_cli(capsys):
    assert main(["15", "m", "5", "1234", "--edition", "2015"]) == 0
    assert capsys.readouterr().out.strip() == (
        "Age Graded Performance: 65.4% 19:51 6:23/mile"
    )


def test_cli_unknown_age(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["2", "m", "5", "1234", "--edition", "2015"])
    assert exc.value.code == 1


def test_data_shape(grader):
    assert {e["gender"] for e in grader.age_grading_data} == {"M", "F"}
    assert len(grader.age_grading_data) == 40
    json.dumps(grader.age_grading_data)
