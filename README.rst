Age Graded Performance
======================

Calculates age-graded performance for running races. Age grading levels the
playing field between runners of different ages and genders by comparing a
finish time with the standard for that age, gender and distance. See the
`USATF Masters age grading overview <https://www.usatfmasters.org/>`_ for
background.

Data
----

The factor tables are the WMA/USATF road running age standards (male and
female, ages 5-100, every distance from 1 mile or 5 km to 200 km), bundled in
three editions. Pick one with ``edition``; the default is **2025**.

- **2015**: approved January 2015 by the USATF Masters Long Distance Running
  committee and WMA. 20 distances (5 km to 200 km). Linear interpolation.
- **2020**: approved 2020-05-20 by the USATF Masters Long Distance Running
  Council. 21 distances (adds 1 mile). Linear interpolation.
- **2025** (default): approved 2025-01-10 by the same council. 22 distances
  (adds 1 mile and 7 mile). Log interpolation.

Source: the spreadsheets in
`AlanLyttonJones/Age-Grade-Tables <https://github.com/AlanLyttonJones/Age-Grade-Tables>`_
(commit ``4aac6737cb9f216c90a0a610355667cd3d921c61``), released under CC0-1.0.
The standards were developed by Alan Jones (with Rex Harvey, and Tom Bernhard
for 2020 and 2025). ``scripts/convert_tables.py`` converts the ``AgeStdSec``
sheets into ``agegrader/data/<edition>.json``; rerun it with the downloaded
spreadsheets to regenerate the data. The 2015 file converts to exactly the data
this package shipped before editions were added.

Interpolation: for a distance with no table of its own (say 7.5 km), the
2015 and 2020 editions interpolate the standard in seconds linearly in
distance. The 2025 edition derives the standards between its core distances
(5 km, 10 km, half marathon, marathon) by interpolating the *age factor*
linearly in the logarithm of distance, so the same is done here. The
open-class time is interpolated linearly in distance in all editions.

A custom table can be supplied with ``AgeGrader(data_file)``, see below.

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

  agegrader age gender distance_in_km finish_time_in_seconds [--edition 2015|2020|2025]

  $ agegrader 15 m 5 1234 --edition 2015
  Age Graded Performance: 65.4% 19:51 6:23/mile

As a module
~~~~~~~~~~~

.. code-block:: python

  from agegrader import AgeGrader

  age_grader = AgeGrader()                   # 2025 standards
  age_grader = AgeGrader(edition="2015")     # or "2020"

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
