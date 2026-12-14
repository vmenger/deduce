import docdeid as dd
import pytest

from deduce import DatePrecision, Deduce
from deduce.person import Person

text = (
    "betreft: Jan Jansen, bsn 111222333, patnr 000334433. De patient J. Jansen is 64 "
    "jaar oud en woonachtig in Utrecht. Hij werd op 10 oktober 2018 door arts "
    "Peter de Visser ontslagen van de kliniek van het UMCU. Voor nazorg kan hij "
    "worden bereikt via j.JNSEN.123@gmail.com of (06)12345678."
)


class TestDeduce:
    def test_annotate(self, model):
        metadata = {"patient": Person(first_names=["Jan"], surname="Jansen")}
        doc = model.deidentify(text, metadata=metadata)

        expected_annotations = dd.AnnotationSet(
            [
                dd.Annotation(
                    text="(06)12345678",
                    start_char=272,
                    end_char=284,
                    tag="telefoonnummer",
                ),
                dd.Annotation(text="111222333", start_char=25, end_char=34, tag="bsn"),
                dd.Annotation(
                    text="Peter de Visser", start_char=153, end_char=168, tag="persoon"
                ),
                dd.Annotation(
                    text="j.JNSEN.123@gmail.com",
                    start_char=247,
                    end_char=268,
                    tag="emailadres",
                ),
                dd.Annotation(
                    text="J. Jansen", start_char=64, end_char=73, tag="patient"
                ),
                dd.Annotation(
                    text="Jan Jansen", start_char=9, end_char=19, tag="patient"
                ),
                dd.Annotation(
                    text="10 oktober 2018", start_char=127, end_char=142, tag="datum"
                ),
                dd.Annotation(text="64", start_char=77, end_char=79, tag="leeftijd"),
                dd.Annotation(text="000334433", start_char=42, end_char=51, tag="id"),
                dd.Annotation(
                    text="Utrecht", start_char=106, end_char=113, tag="locatie"
                ),
                dd.Annotation(
                    text="UMCU", start_char=202, end_char=206, tag="ziekenhuis"
                ),
            ]
        )

        assert doc.annotations == set(expected_annotations)

    def test_deidentify(self, model):
        metadata = {"patient": Person(first_names=["Jan"], surname="Jansen")}
        doc = model.deidentify(text, metadata=metadata)

        expected_deidentified = (
            "betreft: [PATIENT], bsn [BSN-1], patnr [ID-1]. De patient [PATIENT] is "
            "[LEEFTIJD-1] jaar oud en woonachtig in [LOCATIE-1]. Hij werd op "
            "[DATUM-1] door arts [PERSOON-1] ontslagen van de kliniek van het "
            "[ZIEKENHUIS-1]. Voor nazorg kan hij worden bereikt via [EMAILADRES-1] "
            "of [TELEFOONNUMMER-1]."
        )

        assert doc.deidentified_text == expected_deidentified

    def test_annotate_intext(self, model):
        metadata = {"patient": Person(first_names=["Jan"], surname="Jansen")}
        doc = model.deidentify(text, metadata=metadata)

        expected_intext_annotated = (
            "betreft: <PATIENT>Jan Jansen</PATIENT>, bsn <BSN>111222333</BSN>, "
            "patnr <ID>000334433</ID>. De patient <PATIENT>J. Jansen</PATIENT> is "
            "<LEEFTIJD>64</LEEFTIJD> jaar oud en woonachtig in <LOCATIE>Utrecht"
            "</LOCATIE>. Hij werd op <DATUM>10 oktober 2018</DATUM> door arts "
            "<PERSOON>Peter de Visser</PERSOON> ontslagen van de kliniek van het "
            "<ZIEKENHUIS>UMCU</ZIEKENHUIS>. Voor nazorg kan hij worden bereikt "
            "via <EMAILADRES>j.JNSEN.123@gmail.com</EMAILADRES> of "
            "<TELEFOONNUMMER>(06)12345678</TELEFOONNUMMER>."
        )

        assert dd.utils.annotate_intext(doc) == expected_intext_annotated


class TestDeduceDatePrecision:
    """End-to-end tests for keeping part of a date, see ``DatePrecision``."""

    @pytest.fixture(scope="class")
    @classmethod
    def metadata(cls):
        return {"patient": Person(first_names=["Jan"], surname="Jansen")}

    def test_deidentify_date_precision_month(self, metadata):
        model = Deduce(date_precision="month")
        doc = model.deidentify(text, metadata=metadata)

        assert "[DATUM-10-2018]" in doc.deidentified_text
        assert "10 oktober 2018" not in doc.deidentified_text

    def test_deidentify_date_precision_year(self, metadata):
        model = Deduce(date_precision=DatePrecision.YEAR)
        doc = model.deidentify(text, metadata=metadata)

        assert "[DATUM-2018]" in doc.deidentified_text
        assert "10 oktober 2018" not in doc.deidentified_text

    def test_deidentify_date_precision_full(self, metadata):
        model = Deduce(date_precision="full")
        doc = model.deidentify(text, metadata=metadata)

        assert "10 oktober 2018" in doc.deidentified_text

    def test_deidentify_date_precision_none(self, metadata):
        model = Deduce(date_precision="none")
        doc = model.deidentify(text, metadata=metadata)

        assert "[DATUM-1]" in doc.deidentified_text

    def test_date_precision_from_config(self, metadata):
        model = Deduce(config={"date_precision": "month"})
        doc = model.deidentify(text, metadata=metadata)

        assert "[DATUM-10-2018]" in doc.deidentified_text

    def test_argument_overrides_config(self, metadata):
        model = Deduce(config={"date_precision": "none"}, date_precision="year")
        doc = model.deidentify(text, metadata=metadata)

        assert "[DATUM-2018]" in doc.deidentified_text

    def test_other_phi_still_removed(self, metadata):
        """Keeping part of a date must not affect any other PHI."""
        model = Deduce(date_precision="month")
        doc = model.deidentify(text, metadata=metadata)

        for phi in [
            "Jan Jansen",
            "J. Jansen",
            "111222333",
            "000334433",
            "Utrecht",
            "Peter de Visser",
            "UMCU",
            "j.JNSEN.123@gmail.com",
            "(06)12345678",
        ]:
            assert phi not in doc.deidentified_text
