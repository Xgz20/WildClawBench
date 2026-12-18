import pytest
from datetime import datetime, timedelta, tzinfo
import pytz
import re
import six


def check_bad_url_raises(value):
    from flask_restful import inputs
    with pytest.raises(ValueError) as e:
        inputs.url(value)
    assert str(e.value) == f"{value} is not a valid URL"

def check_url_error_message(value):
    from flask_restful import inputs
    with pytest.raises(ValueError) as e:
        inputs.url(value)
    msg = str(e.value)
    if 'Did you mean:' in msg:
        assert msg == f"{value} is not a valid URL. Did you mean: http://{value}"
    else:
        assert msg == f"{value} is not a valid URL"

@pytest.mark.parametrize("date_string,expected", [
    ("Sat, 01 Jan 2011 00:00:00 -0000", datetime(2011, 1, 1, tzinfo=pytz.utc)),
    ("Sat, 01 Jan 2011 23:59:59 -0000", datetime(2011, 1, 1, 23, 59, 59, tzinfo=pytz.utc)),
    ("Sat, 01 Jan 2011 21:59:59 -0200", datetime(2011, 1, 1, 23, 59, 59, tzinfo=pytz.utc)),
])
def test_reverse_rfc822_datetime(date_string, expected):
    from flask_restful import inputs
    assert inputs.datetime_from_rfc822(date_string) == expected

@pytest.mark.parametrize("date_string,expected", [
    ("2011-01-01T00:00:00+00:00", datetime(2011, 1, 1, tzinfo=pytz.utc)),
    ("2011-01-01T23:59:59+00:00", datetime(2011, 1, 1, 23, 59, 59, tzinfo=pytz.utc)),
    ("2011-01-01T23:59:59.001000+00:00", datetime(2011, 1, 1, 23, 59, 59, 1000, tzinfo=pytz.utc)),
    ("2011-01-01T23:59:59+02:00", datetime(2011, 1, 1, 21, 59, 59, tzinfo=pytz.utc)),
])
def test_reverse_iso8601_datetime(date_string, expected):
    from flask_restful import inputs
    assert inputs.datetime_from_iso8601(date_string) == expected

@pytest.mark.parametrize("value", [
    'http://www.djangoproject.com/',
    'http://localhost/',
    'http://example.com/',
    'http://www.example.com/',
    'http://www.example.com:8000/test',
    'http://valid-with-hyphens.com/',
    'http://subdomain.example.com/',
    'http://200.8.9.10/',
    'http://200.8.9.10:8000/test',
    'http://valid-----hyphens.com/',
    'http://example.com?something=value',
    'http://example.com/index.php?something=value&another=value2',
    'http://foo:bar@example.com',
    'http://foo:@example.com',
    'http://foo:@2001:db8:85a3::8a2e:370:7334',
    'http://foo2:qd1%r@example.com',
])
def test_urls(value):
    from flask_restful import inputs
    assert inputs.url(value) == value

@pytest.mark.parametrize("value", [
    'foo',
    'http://',
    'http://example',
    'http://example.',
    'http://.com',
    'http://invalid-.com',
    'http://-invalid.com',
    'http://inv-.alid-.com',
    'http://inv-.-alid.com',
    'foo bar baz',
    u'foo 3',
    'http://@foo:bar@example.com',
    'http://:bar@example.com',
    'http://bar:bar:bar@example.com',
])
def test_bad_urls(value):
    check_bad_url_raises(value)

@pytest.mark.parametrize("value", [
    'google.com',
    'domain.google.com',
    'kevin:pass@google.com/path?query',
    u'google.com/path? 3',
])
def test_bad_url_error_message(value):
    check_url_error_message(value)

@pytest.mark.parametrize("value", [
    'abc',
    '123abc',
    'abc123',
    '',
])
def test_regex_bad_input(value):
    from flask_restful import inputs
    num_only = inputs.regex(r'^[0-9]+$')
    with pytest.raises(ValueError):
        num_only(value)

@pytest.mark.parametrize("value", [
    '123',
    '1234567890',
    '00000',
])
def test_regex_good_input(value):
    from flask_restful import inputs
    num_only = inputs.regex(r'^[0-9]+$')
    assert num_only(value) == value

@pytest.mark.parametrize("value", [
    'abcd',
    'ABCabc',
    'ABC',
])
def test_regex_flags_good_input(value):
    from flask_restful import inputs
    case_insensitive = inputs.regex(r'^[A-Z]+$', re.IGNORECASE)
    assert case_insensitive(value) == value

@pytest.mark.parametrize("value", [
    'abcd',
    'ABCabc',
])
def test_regex_flags_bad_input(value):
    from flask_restful import inputs
    case_sensitive = inputs.regex(r'^[A-Z]+$')
    with pytest.raises(ValueError):
        case_sensitive(value)


class TypesTestCase(object):

    def test_boolean_false(self):
        from flask_restful import inputs
        assert inputs.boolean("False") == False

    def test_boolean_is_false_for_0(self):
        from flask_restful import inputs
        assert inputs.boolean("0") == False

    def test_boolean_true(self):
        from flask_restful import inputs
        assert inputs.boolean("true") == True

    def test_boolean_is_true_for_1(self):
        from flask_restful import inputs
        assert inputs.boolean("1") == True

    def test_boolean_upper_case(self):
        from flask_restful import inputs
        assert inputs.boolean("FaLSE") == False

    def test_boolean(self):
        from flask_restful import inputs
        assert inputs.boolean("FaLSE") == False

    def test_boolean_with_python_bool(self):
        from flask_restful import inputs
        """Input that is already a native python `bool` should be passed through
        without extra processing."""
        assert inputs.boolean(True) == True
        assert inputs.boolean(False) == False

    def test_bad_boolean(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.boolean("blah")

    def test_date_later_than_1900(self):
        from flask_restful import inputs
        assert inputs.date("1900-01-01") == datetime(1900, 1, 1)

    def test_date_input_error(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.date("2008-13-13")

    def test_date_input(self):
        from flask_restful import inputs
        assert inputs.date("2008-08-01") == datetime(2008, 8, 1)

    def test_natual_negative(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.natural(-1)

    def test_natural(self):
        from flask_restful import inputs
        assert inputs.natural(3) == 3

    def test_natual_string(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.natural('foo')

    def test_positive(self):
        from flask_restful import inputs
        assert inputs.positive(1) == 1
        assert inputs.positive(10000) == 10000

    def test_positive_zero(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.positive(0)

    def test_positive_negative_input(self):
        from flask_restful import inputs
        with pytest.raises(ValueError):
            inputs.positive(-1)

    def test_int_range_good(self):
        from flask_restful import inputs
        int_range = inputs.int_range(1, 5)
        assert int_range(3) == 3

    def test_int_range_inclusive(self):
        from flask_restful import inputs
        int_range = inputs.int_range(1, 5)
        assert int_range(5) == 5

    def test_int_range_low(self):
        from flask_restful import inputs
        int_range = inputs.int_range(0, 5)
        with pytest.raises(ValueError):
            int_range(-1)

    def test_int_range_high(self):
        from flask_restful import inputs
        int_range = inputs.int_range(0, 5)
        with pytest.raises(ValueError):
            int_range(6)


def test_isointerval():
    from flask_restful import inputs
    intervals = [
        (
            # Full precision with explicit UTC.
            "2013-01-01T12:30:00Z/P1Y2M3DT4H5M6S",
            (
                datetime(2013, 1, 1, 12, 30, 0, tzinfo=pytz.utc),
                datetime(2014, 3, 5, 16, 35, 6, tzinfo=pytz.utc),
            ),
        ),
        (
            # Full precision with alternate UTC indication
            "2013-01-01T12:30+00:00/P2D",
            (
                datetime(2013, 1, 1, 12, 30, 0, tzinfo=pytz.utc),
                datetime(2013, 1, 3, 12, 30, 0, tzinfo=pytz.utc),
            ),
        ),
        (
            # Implicit UTC with time
            "2013-01-01T15:00/P1M",
            (
                datetime(2013, 1, 1, 15, 0, 0, tzinfo=pytz.utc),
                datetime(2013, 1, 31, 15, 0, 0, tzinfo=pytz.utc),
            ),
        ),
        (
            # TZ conversion
            "2013-01-01T17:00-05:00/P2W",
            (
                datetime(2013, 1, 1, 22, 0, 0, tzinfo=pytz.utc),
                datetime(2013, 1, 15, 22, 0, 0, tzinfo=pytz.utc),
            ),
        ),
        (
            # Date upgrade to midnight-midnight period
            "2013-01-01/P3D",
            (
                datetime(2013, 1, 1, 0, 0, 0, tzinfo=pytz.utc),
                datetime(2013, 1, 4, 0, 0, 0, 0, tzinfo=pytz.utc),
            ),
        ),
        (
            # Start/end with UTC
            "2013-01-01T12:00:00Z/2013-02-01T12:00:00Z",
            (
                datetime(2013, 1, 1, 12, 0, 0, tzinfo=pytz.utc),
                datetime(2013, 2, 1, 12, 0, 0, tzinfo=pytz.utc),
            ),
        ),
        (
            # Start/end with time upgrade
            "2013-01-01/2013-06-30",
            (
                datetime(2013, 1, 1, tzinfo=pytz.utc),
                datetime(2013, 6, 30, tzinfo=pytz.utc),
            ),
        ),
        (
            # Start/end with TZ conversion
            "2013-02-17T12:00:00-07:00/2013-02-28T15:00:00-07:00",
            (
                datetime(2013, 2, 17, 19, 0, 0, tzinfo=pytz.utc),
                datetime(2013, 2, 28, 22, 0, 0, tzinfo=pytz.utc),
            ),
        ),
        # Resolution expansion for single date(time)
        (
            # Second with UTC
            "2013-01-01T12:30:45Z",
            (
                datetime(2013, 1, 1, 12, 30, 45, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 12, 30, 46, tzinfo=pytz.utc),
            ),
        ),
        (
            # Second with tz conversion
            "2013-01-01T12:30:45+02:00",
            (
                datetime(2013, 1, 1, 10, 30, 45, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 10, 30, 46, tzinfo=pytz.utc),
            ),
        ),
        (
            # Second with implicit UTC
            "2013-01-01T12:30:45",
            (
                datetime(2013, 1, 1, 12, 30, 45, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 12, 30, 46, tzinfo=pytz.utc),
            ),
        ),
        (
            # Minute with UTC
            "2013-01-01T12:30+00:00",
            (
                datetime(2013, 1, 1, 12, 30, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 12, 31, tzinfo=pytz.utc),
            ),
        ),
        (
            # Minute with conversion
            "2013-01-01T12:30+04:00",
            (
                datetime(2013, 1, 1, 8, 30, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 8, 31, tzinfo=pytz.utc),
            ),
        ),
        (
            # Minute with implicit UTC
            "2013-01-01T12:30",
            (
                datetime(2013, 1, 1, 12, 30, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 12, 31, tzinfo=pytz.utc),
            ),
        ),
        (
            # Hour, explicit UTC
            "2013-01-01T12Z",
            (
                datetime(2013, 1, 1, 12, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 13, tzinfo=pytz.utc),
            ),
        ),
        (
            # Hour with offset
            "2013-01-01T12-07:00",
            (
                datetime(2013, 1, 1, 19, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 20, tzinfo=pytz.utc),
            ),
        ),
        (
            # Hour with implicit UTC
            "2013-01-01T12",
            (
                datetime(2013, 1, 1, 12, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 13, tzinfo=pytz.utc),
            ),
        ),
        (
            # Interval with trailing zero fractional seconds should
            # be accepted.
            "2013-01-01T12:00:00.0/2013-01-01T12:30:00.000000",
            (
                datetime(2013, 1, 1, 12, tzinfo=pytz.utc),
                datetime(2013, 1, 1, 12, 30, tzinfo=pytz.utc),
            ),
        ),
    ]

    for value, expected in intervals:
        assert inputs.iso8601interval(value) == expected


def test_invalid_isointerval_error():
    from flask_restful import inputs
    try:
        inputs.iso8601interval('2013-01-01/blah')
    except ValueError as error:
        assert str(error) == "Invalid argument: 2013-01-01/blah. argument must be a valid ISO8601 " \
                             "date/time interval."
        return
    assert False, 'Should raise a ValueError'


def test_bad_isointervals():
    from flask_restful import inputs
    bad_intervals = [
        '2013-01T14:',
        '',
        'asdf',
        '01/01/2013',
    ]

    for bad_interval in bad_intervals:
        with pytest.raises(Exception):
            inputs.iso8601interval(bad_interval)

if __name__ == '__main__':
    pytest.main()
