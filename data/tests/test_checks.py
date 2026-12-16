"""
Tests for the checks on text, working hours and dates in data/checks.py. The
tests of the collections that use them cover the other checks.
"""
import calendar
from datetime import date, time, timedelta
from itertools import combinations, product

import pytest

from data.checks import (DAYS, END, MAX_TEXT, START, WEEK, check_date,
                         check_fields, check_hours)

FIELD = 'open_hours'
HOURS = {DAYS: ['Mon', 'Wed', 'Sat'], START: '09:00', END: '17:00'}

BAD_DAYS = ([], None, 'Mon', {'Mon': 1}, ['Monday'], ['mon'], ['Mon', None],
            ['Mon', 'Tue', 'Mon'], [['Mon']], [{}])
ARABIC_NINE = '0٩:00'  # a digit, but it sorts after every other one
BAD_TIMES = ('9:00', '24:00', '12:60', '0900', '09:00:00', '09:00\n', ' 09:00',
             ARABIC_NINE, '', 9, None, ['09:00'])
BAD_HOURS = [
    None, True, 5, 'weekdays', [], {}, [HOURS],
    {DAYS: HOURS[DAYS]},
    {**HOURS, 'holidays': False},
    *({**HOURS, DAYS: days} for days in BAD_DAYS),
    *({**HOURS, field: value} for field in (START, END)
      for value in BAD_TIMES),
]
# The first three are dates too, and Python reads them
BAD_DATES = ('20270111', '2027-W02-1', '2027W021', '2027-1-11', '27-01-11',
             '01/11/2027', '2027-02-29', '2027-13-01', '2027-01-11\n',
             ' 2027-01-11', '2027-01-11T00:00', '٢٠٢٧-٠١-١١', 'Monday', '',
             None, 20270111, True, ['2027-01-11'], {'$gt': ''})


def as_text(clock_time):
    return clock_time.strftime('%H:%M')


def is_refused(hours):
    try:
        check_hours(FIELD, hours)
    except ValueError as reason:
        assert FIELD in str(reason)
        return True
    return False


@pytest.mark.parametrize('field', ['name', 'address'])
def test_how_long_text_can_be(field):
    """The reason names the field, and doesn't repeat the text."""
    for letter in 'a', 'é', '注':  # one character each, whatever it takes
        doc = {'name': 'Van', 'address': '', field: letter * MAX_TEXT}
        check_fields(doc, tuple(doc), tuple(doc))
        doc[field] += letter
        with pytest.raises(ValueError, match=field) as error:
            check_fields(doc, tuple(doc), tuple(doc))
        assert letter * 2 not in str(error.value)


def test_the_week_is_the_calendars():
    """In its order, too."""
    assert WEEK == tuple(calendar.day_abbr)


def test_any_days_of_the_week():
    for count in range(1, len(WEEK) + 1):
        for days in combinations(WEEK, count):
            assert not is_refused({**HOURS, DAYS: list(days)})


def test_any_time_of_the_day():
    minutes = [time(hour, minute) for hour in range(24)
               for minute in range(60)]
    for start, end in zip(minutes, minutes[1:]):
        assert not is_refused(
            {**HOURS, START: as_text(start), END: as_text(end)})


def test_the_start_is_before_the_end():
    for start, end in product([time(hour) for hour in range(24)], repeat=2):
        assert is_refused({**HOURS, START: as_text(start),
                           END: as_text(end)}) == (start >= end)


@pytest.mark.parametrize('hours', BAD_HOURS, ids=str)
def test_hours_in_another_format(hours):
    assert is_refused(hours)


def test_any_day_of_the_year():
    """In a leap year, so with a 29 February."""
    for number in range(366):
        day = date(2028, 1, 1) + timedelta(number)
        assert check_date(FIELD, f'{day:%Y-%m-%d}') == day


@pytest.mark.parametrize('value', BAD_DATES, ids=repr)
def test_a_date_in_another_format(value):
    with pytest.raises(ValueError, match=FIELD):
        check_date(FIELD, value)
