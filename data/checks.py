"""
Checks on a document's fields that the collections' writes share.
"""
import re
from datetime import date

# Working hours: the days, and the time each of them starts and ends
DAYS = 'days'
START = 'start'
END = 'end'
WEEK = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
TIME = '([01][0-9]|2[0-3]):[0-5][0-9]'  # two digits, so they sort as text

MAX_TEXT = 200  # characters in a name or an address: the longest has 80

# Why a document is rejected
MISSING = 'Missing fields'
UNKNOWN = 'Unknown fields'
NOT_TEXT = 'must be text'
TOO_LONG = f'must have at most {MAX_TEXT} characters'
NOT_HOURS = (f'must be like {{"{DAYS}": ["Mon", "Tue"], "{START}": "09:00", '
             f'"{END}": "17:00"}}, with at least one day, none of them twice, '
             'and the start before the end')
NOT_A_DATE = 'must be a real date like 2027-01-11'


def check_fields(doc, fields, text_fields, optional=()):
    """
    Raise ValueError, with the reason, unless doc has every one of fields
    and no others but optional ones, with text of up to MAX_TEXT characters
    in each of text_fields, which are some of fields. Call this before using
    a field in a query: one that holds a dict would run as part of it.
    """
    missing = set(fields) - set(doc)
    if missing:
        raise ValueError(f'{MISSING}: {sorted(missing)}')
    unknown = set(doc) - set(fields) - set(optional)
    if unknown:
        raise ValueError(f'{UNKNOWN}: {sorted(unknown)}')
    for field in text_fields:
        if not isinstance(doc[field], str):
            raise ValueError(f'{field} {NOT_TEXT}: {doc[field]!r}')
        if len(doc[field]) > MAX_TEXT:
            raise ValueError(f'{field} {TOO_LONG}')


def check_hours(field, hours):
    """
    Raise ValueError, with the reason, unless hours, which a document has in
    this field, are {days, start, end}: a list of some of WEEK, each once,
    and two times of day as HH:MM, the start before the end.
    """
    if not (isinstance(hours, dict) and set(hours) == {DAYS, START, END}
            and isinstance(hours[DAYS], list) and hours[DAYS]
            and all(day in WEEK for day in hours[DAYS])
            and len(set(hours[DAYS])) == len(hours[DAYS])
            and _is_time(hours[START]) and _is_time(hours[END])
            and hours[START] < hours[END]):
        raise ValueError(f'{field} {NOT_HOURS}: {hours!r}')


def check_date(field, value):
    """
    Return the date that a document has in this field, as YYYY-MM-DD. Raise
    ValueError, with the reason, if it isn't one.
    """
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        day = None
    # it reads other formats too, such as 20270111
    if not day or day.isoformat() != value:
        raise ValueError(f'{field} {NOT_A_DATE}: {value!r}')
    return day


def _is_time(value):
    return isinstance(value, str) and re.fullmatch(TIME, value)
