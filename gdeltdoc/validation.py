from typing import List, Union

Filter = Union[List[str], str]

VALID_SORT_TYPES = ["DateDesc", "DateAsc", "ToneDesc", "ToneAsc", "HybridRel"]


def validate_tone(tone: Filter) -> None:
    if type(tone) == list:
        raise NotImplementedError("Multiple tones are not supported yet")

    if not ("<" in tone or ">" in tone):
        raise ValueError("Tone must contain either greater than or less than")

    if "=" in tone:
        raise ValueError("Tone cannot contain '='")


def validate_sort(sort: str) -> None:
    if sort not in VALID_SORT_TYPES:
        raise ValueError(
            f"Sort type {sort} is invalid. Must be one of {', '.join(VALID_SORT_TYPES)}"
        )
