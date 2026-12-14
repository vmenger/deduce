from typing import Optional, Union

import docdeid as dd
from rapidfuzz.distance import DamerauLevenshtein

from deduce.date import DatePrecision, parse_date


class DeduceRedactor(dd.process.SimpleRedactor):
    """
    Implements the redacting logic of Deduce:

    - All annotations with "patient" tag are replaced with <PATIENT>
    - Annotations with a date tag are replaced according to ``date_precision``, which
        by default removes the date entirely
    - All other annotations are replaced with <TAG-n>, with n identifying a group
        of annotations with a similar text (edit_distance <= 1).

    Args:
        open_char: The open char to use for the replacement tag.
        close_char: The close char to use for the replacement tag.
        check_overlap: Whether to check whether annotations overlap.
        date_precision: The precision at which dates are kept, see
            :class:`.DatePrecision`. With the default ``none``, dates are removed
            entirely. Use ``month`` or ``year`` to keep a coarser version of the date,
            which is useful when the month or year carries meaning for analysis, while
            the exact day does not. Note that keeping any part of a date reduces the
            level of de-identification, so validate on your own data before using it.
        date_tags: The tags that are treated as dates, and to which ``date_precision``
            is applied.
    """

    def __init__(  # pylint: disable=R0913, R0917
        self,
        open_char: str = "[",
        close_char: str = "]",
        check_overlap: bool = True,
        date_precision: Union[DatePrecision, str] = DatePrecision.NONE,
        date_tags: Optional[tuple[str, ...]] = ("datum",),
    ) -> None:
        super().__init__(
            open_char=open_char, close_char=close_char, check_overlap=check_overlap
        )

        self.date_precision = DatePrecision(date_precision)
        self.date_tags = tuple(date_tags or ())

    def _redact_date(self, annotation: dd.Annotation) -> Optional[str]:
        """
        Compute the replacement for a date annotation, based on ``date_precision``.

        Args:
            annotation: The date annotation.

        Returns:
            The replacement string, or ``None`` when the date should be redacted with
            the regular numbered tag, which is the case when the date cannot be parsed.
        """

        if self.date_precision == DatePrecision.FULL:
            return annotation.text

        if self.date_precision == DatePrecision.NONE:
            return None

        date = parse_date(annotation.text)

        if date is None:
            return None

        if self.date_precision == DatePrecision.MONTH:
            kept = f"{date.month:02}-{date.year}"
        else:
            kept = str(date.year)

        return f"{self.open_char}{annotation.tag.upper()}-{kept}{self.close_char}"

    @staticmethod
    def _find_similar_replacement(
        annotation: dd.Annotation, replacements: dict[dd.Annotation, str]
    ) -> Optional[str]:
        """
        Find the replacement of an annotation with a similar text, so that annotations
        referring to the same entity get the same replacement.

        Args:
            annotation: The annotation to find a replacement for.
            replacements: The replacements assigned so far, within the same tag.

        Returns:
            The replacement of the first annotation with an edit distance of at most 1,
            or ``None`` when there is no such annotation.
        """

        for annotation_match, replacement in replacements.items():
            if (
                DamerauLevenshtein.distance(
                    annotation.text, annotation_match.text, score_cutoff=1
                )
                <= 1
            ):
                return replacement

        return None

    def redact(self, text: str, annotations: dd.AnnotationSet) -> str:
        annotations_to_intext_replacement = {}

        for tag, annotation_group in self._group_annotations_by_tag(
            annotations
        ).items():
            annotations_to_replacement_group: dict[dd.Annotation, str] = {}
            counter = 1

            for annotation in sorted(
                annotation_group, key=lambda a: a.get_sort_key(by=("end_char",))
            ):
                if tag == "patient":
                    annotations_to_intext_replacement[annotation] = (
                        f"{self.open_char}" f"PATIENT" f"{self.close_char}"
                    )

                else:
                    date_replacement = (
                        self._redact_date(annotation) if tag in self.date_tags else None
                    )

                    if date_replacement is not None:
                        annotations_to_intext_replacement[annotation] = date_replacement

                    else:
                        # Check match with any
                        replacement = self._find_similar_replacement(
                            annotation, annotations_to_replacement_group
                        )

                        if replacement is None:
                            replacement = (
                                f"{self.open_char}"
                                f"{annotation.tag.upper()}"
                                f"-"
                                f"{counter}"
                                f"{self.close_char}"
                            )

                            counter += 1

                        annotations_to_replacement_group[annotation] = replacement

                annotations_to_intext_replacement |= annotations_to_replacement_group

        return self._replace_annotations_in_text(
            text, annotations, annotations_to_intext_replacement
        )
