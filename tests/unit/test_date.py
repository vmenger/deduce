import pytest

from deduce.date import DatePrecision, ParsedDate, parse_date


class TestDatePrecision:
    def test_from_string(self):
        assert DatePrecision("none") == DatePrecision.NONE
        assert DatePrecision("year") == DatePrecision.YEAR
        assert DatePrecision("month") == DatePrecision.MONTH
        assert DatePrecision("full") == DatePrecision.FULL

    def test_from_invalid_string(self):
        with pytest.raises(ValueError):
            DatePrecision("quarter")


class TestParseDate:
    @pytest.mark.parametrize(
        "text, expected",
        [
            # dmy, numeric month
            ("24-07-1966", ParsedDate(day=24, month=7, year=1966)),
            ("6-7-1958", ParsedDate(day=6, month=7, year=1958)),
            ("31-05-2009", ParsedDate(day=31, month=5, year=2009)),
            ("9-9-1999", ParsedDate(day=9, month=9, year=1999)),
            ("30/5/22", ParsedDate(day=30, month=5, year=2022)),
            ("8.1.2022", ParsedDate(day=8, month=1, year=2022)),
            ("23 10 2011", ParsedDate(day=23, month=10, year=2011)),
            # dmy, month name
            ("1 augustus 2019", ParsedDate(day=1, month=8, year=2019)),
            ("17 mei 2011", ParsedDate(day=17, month=5, year=2011)),
            ("17-mei-2011", ParsedDate(day=17, month=5, year=2011)),
            ("1 aug 2012", ParsedDate(day=1, month=8, year=2012)),
            ("15.jan.1928", ParsedDate(day=15, month=1, year=1928)),
            ("15- jan 1928", ParsedDate(day=15, month=1, year=1928)),
            # ymd, numeric month
            ("1958-7-6", ParsedDate(day=6, month=7, year=1958)),
            ("2009-05-31", ParsedDate(day=31, month=5, year=2009)),
            ("1999-9-9", ParsedDate(day=9, month=9, year=1999)),
            ("2022.1.8", ParsedDate(day=8, month=1, year=2022)),
            ("2011 10 23", ParsedDate(day=23, month=10, year=2011)),
            # ymd, month name
            ("2019 augustus 1", ParsedDate(day=1, month=8, year=2019)),
            ("2011 mei 17", ParsedDate(day=17, month=5, year=2011)),
            ("2011-mei-17", ParsedDate(day=17, month=5, year=2011)),
            ("1928.jan.15", ParsedDate(day=15, month=1, year=1928)),
            ("1928- jan 15", ParsedDate(day=15, month=1, year=1928)),
            ("2018- AUGUSTUS 1", ParsedDate(day=1, month=8, year=2018)),
        ],
    )
    def test_parse_date(self, text, expected):
        assert parse_date(text) == expected

    @pytest.mark.parametrize(
        "text, expected",
        [
            ("4 JAN 1999", ParsedDate(day=4, month=1, year=1999)),
            ("1 AUGUSTUS 2018", ParsedDate(day=1, month=8, year=2018)),
            ("1999 JAN 4", ParsedDate(day=4, month=1, year=1999)),
        ],
    )
    def test_parse_date_case_insensitive(self, text, expected):
        assert parse_date(text) == expected

    @pytest.mark.parametrize(
        "text, expected",
        [
            ("12-04-'02", ParsedDate(day=12, month=4, year=2002)),
            ("30-5-`22", ParsedDate(day=30, month=5, year=2022)),
            ("17 mei '11", ParsedDate(day=17, month=5, year=2011)),
            ("'02-04-12", ParsedDate(day=12, month=4, year=2002)),
        ],
    )
    def test_parse_date_quoted_year(self, text, expected):
        assert parse_date(text) == expected

    @pytest.mark.parametrize(
        "text, expected_year",
        [
            ("1-1-00", 2000),
            ("1-1-21", 2021),
            ("1-1-30", 2030),
            ("1-1-31", 1931),
            ("1-1-99", 1999),
        ],
    )
    def test_parse_date_two_digit_year(self, text, expected_year):
        parsed = parse_date(text)

        assert parsed is not None
        assert parsed.year == expected_year

    @pytest.mark.parametrize(
        "text",
        [
            "",
            "geen datum",
            "1966",
            "juli 1966",
            # out of range day/month
            "32-01-2018",
            "01-13-2018",
            "2018-01-32",
            "2018-13-01",
            "38 augustus 2018",
            "2018 augustus 38",
            # out of range year
            "01-01-3018",
            "8/12/1899",
            "3018-01-01",
            "1899/12/8",
        ],
    )
    def test_parse_date_unparseable(self, text):
        assert parse_date(text) is None

    def test_parse_date_strips_whitespace(self):
        assert parse_date("  24-07-1966  ") == ParsedDate(day=24, month=7, year=1966)
