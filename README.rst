Age Graded Performance
======================

Calculates age-graded performance for running races. Age grading levels the
playing field between runners of different ages and genders by comparing a
finish time with the standard for that age, gender and distance. See the
`USATF Masters age grading overview <https://www.usatfmasters.org/>`_ for
background.

Data
----

The factor tables in ``agegrader/age_grading_data.json`` are the
WMA/USATF **2015** road running age standards (male and female, ages 5-100,
20 distances from 5 km to 200 km). Newer editions (2020 and 2025) have been
published; this package does not use them yet. A custom table can be supplied
with ``AgeGrader(data_file)``, see below.

Requirements
------------

Python 3.10 or newer. No runtime dependencies.

Installation
------------

::

  pip install .

Usage
-----

Command line
~~~~~~~~~~~~

::

  agegrader age gender distance_in_km finish_time_in_seconds

  $ agegrader 15 m 5 1234
  Age Graded Performance: 65.4% 19:51 6:23/mile

As a module
~~~~~~~~~~~

.. code-block:: python

  from agegrader import AgeGrader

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

``distance`` is in kilometers, ``gender`` is ``"M"`` or ``"F"``. Methods that
need an age with no table entry return ``None``.

Custom data file
~~~~~~~~~~~~~~~~

.. code-block:: python

  with open('path/to/custom_data.json') as dat:
      a = AgeGrader(dat)
      a.age_graded_performance_factor(age, gender, distance, seconds)

A path (``str`` or ``pathlib.Path``) is also accepted.

Calculation notes
~~~~~~~~~~~~~~~~~

Distances without their own table are estimated by linear interpolation
between the nearest tables below and above. For example there is no 4.5 mile
table, so the record is interpolated between the 4 and 5 mile tables.
Distances outside the table range use the nearest table.

Development
-----------

::

  python -m pip install -e . pytest ruff mypy
  pytest
  ruff check . && ruff format --check . && mypy

License
-------

BSD 2-Clause. See ``LICENSE``.
