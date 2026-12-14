import docdeid as dd
import pytest

from deduce.date import DatePrecision
from deduce.redactor import DeduceRedactor


class TestDeduceRedactor:
    def test_redact_patient(self):
        proc = DeduceRedactor()
        text = "Jan Jansen"

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(text="Jan", start_char=0, end_char=3, tag="patient"),
                dd.Annotation(text="Jansen", start_char=4, end_char=10, tag="patient"),
            ]
        )

        expected_text = "[PATIENT] [PATIENT]"

        assert proc.redact(text, annotations) == expected_text

    def test_redact_mixed(self):
        proc = DeduceRedactor()
        text = "Jan Jansen, wonende in Rotterdam"

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="Jan Jansen", start_char=0, end_char=10, tag="patient"
                ),
                dd.Annotation(
                    text="Rotterdam", start_char=23, end_char=32, tag="woonplaats"
                ),
            ]
        )

        expected_text = "[PATIENT], wonende in [WOONPLAATS-1]"

        assert proc.redact(text, annotations) == expected_text

    def test_redact_count_multiple(self):
        proc = DeduceRedactor()
        text = "Jan Jansen, wonende in Rotterdam, verhuisd vanuit Groningen"

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="Rotterdam", start_char=23, end_char=32, tag="woonplaats"
                ),
                dd.Annotation(
                    text="Groningen", start_char=50, end_char=59, tag="woonplaats"
                ),
            ]
        )

        expected_text = (
            "Jan Jansen, wonende in [WOONPLAATS-1], verhuisd vanuit [WOONPLAATS-2]"
        )

        assert proc.redact(text, annotations) == expected_text

    def test_redact_count_multiple_fuzzy(self):
        proc = DeduceRedactor()
        text = "Jan Jansen, wonende in Ommen, verhuisd vanuit Emmen"

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="Ommen", start_char=23, end_char=28, tag="woonplaats"
                ),
                dd.Annotation(
                    text="Emmen", start_char=46, end_char=51, tag="woonplaats"
                ),
            ]
        )

        expected_text = (
            "Jan Jansen, wonende in [WOONPLAATS-1], verhuisd vanuit [WOONPLAATS-1]"
        )

        assert proc.redact(text, annotations) == expected_text


class TestDeduceRedactorDatePrecision:
    @staticmethod
    def _date_annotations():
        # "Opname op 24-07-1966, controle op 1 augustus 2019."
        return dd.AnnotationSet(
            [
                dd.Annotation(
                    text="24-07-1966", start_char=10, end_char=20, tag="datum"
                ),
                dd.Annotation(
                    text="1 augustus 2019", start_char=34, end_char=49, tag="datum"
                ),
            ]
        )

    text = "Opname op 24-07-1966, controle op 1 augustus 2019."

    def test_default_removes_date_entirely(self):
        proc = DeduceRedactor()

        expected_text = "Opname op [DATUM-1], controle op [DATUM-2]."

        assert proc.redact(self.text, self._date_annotations()) == expected_text

    def test_precision_none_removes_date_entirely(self):
        proc = DeduceRedactor(date_precision="none")

        expected_text = "Opname op [DATUM-1], controle op [DATUM-2]."

        assert proc.redact(self.text, self._date_annotations()) == expected_text

    def test_precision_month_keeps_month_and_year(self):
        proc = DeduceRedactor(date_precision="month")

        expected_text = "Opname op [DATUM-07-1966], controle op [DATUM-08-2019]."

        assert proc.redact(self.text, self._date_annotations()) == expected_text

    def test_precision_year_keeps_year(self):
        proc = DeduceRedactor(date_precision="year")

        expected_text = "Opname op [DATUM-1966], controle op [DATUM-2019]."

        assert proc.redact(self.text, self._date_annotations()) == expected_text

    def test_precision_full_keeps_date(self):
        proc = DeduceRedactor(date_precision="full")

        assert proc.redact(self.text, self._date_annotations()) == self.text

    def test_precision_accepts_enum(self):
        proc = DeduceRedactor(date_precision=DatePrecision.MONTH)

        expected_text = "Opname op [DATUM-07-1966], controle op [DATUM-08-2019]."

        assert proc.redact(self.text, self._date_annotations()) == expected_text

    def test_invalid_precision(self):
        with pytest.raises(ValueError):
            DeduceRedactor(date_precision="quarter")

    def test_same_month_gets_same_replacement(self):
        proc = DeduceRedactor(date_precision="month")
        text = "Van 03-05-2019 tot 28-05-2019."

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="03-05-2019", start_char=4, end_char=14, tag="datum"
                ),
                dd.Annotation(
                    text="28-05-2019", start_char=19, end_char=29, tag="datum"
                ),
            ]
        )

        expected_text = "Van [DATUM-05-2019] tot [DATUM-05-2019]."

        assert proc.redact(text, annotations) == expected_text

    def test_unparseable_date_falls_back_to_numbered_tag(self):
        proc = DeduceRedactor(date_precision="month")
        text = "Opname op 24-07-1966, daarna in voorjaar."

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="24-07-1966", start_char=10, end_char=20, tag="datum"
                ),
                dd.Annotation(text="voorjaar", start_char=32, end_char=40, tag="datum"),
            ]
        )

        expected_text = "Opname op [DATUM-07-1966], daarna in [DATUM-1]."

        assert proc.redact(text, annotations) == expected_text

    def test_date_precision_does_not_affect_other_tags(self):
        proc = DeduceRedactor(date_precision="month")
        text = "Jan Jansen, wonende in Rotterdam, op 24-07-1966"

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="Jan Jansen", start_char=0, end_char=10, tag="patient"
                ),
                dd.Annotation(
                    text="Rotterdam", start_char=23, end_char=32, tag="woonplaats"
                ),
                dd.Annotation(
                    text="24-07-1966", start_char=37, end_char=47, tag="datum"
                ),
            ]
        )

        expected_text = "[PATIENT], wonende in [WOONPLAATS-1], op [DATUM-07-1966]"

        assert proc.redact(text, annotations) == expected_text

    def test_custom_date_tags(self):
        proc = DeduceRedactor(date_precision="month", date_tags=("geboortedatum",))
        text = "Geboren 24-07-1966, opgenomen 1 augustus 2019."

        annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="24-07-1966", start_char=8, end_char=18, tag="geboortedatum"
                ),
                dd.Annotation(
                    text="1 augustus 2019", start_char=30, end_char=45, tag="datum"
                ),
            ]
        )

        expected_text = "Geboren [GEBOORTEDATUM-07-1966], opgenomen [DATUM-1]."

        assert proc.redact(text, annotations) == expected_text

    def test_custom_open_close_char(self):
        proc = DeduceRedactor(open_char="<", close_char=">", date_precision="month")

        expected_text = "Opname op <DATUM-07-1966>, controle op <DATUM-08-2019>."

        assert proc.redact(self.text, self._date_annotations()) == expected_text
