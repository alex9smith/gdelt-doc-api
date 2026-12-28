from typing import Union

import json
import re
from datetime import datetime, timezone

Date = Union[str, datetime]


def load_json(json_message: Union[str, bytes], max_characters_to_remove: int = 100):
    """
    tries to load a JSON formatted string and removes offending characters if present.

    :param json_message: The JSON string to load.
    :param max_characters_to_remove: How many characters to remove before giving up.
    :return: The parsed JSON object.
    """
    if isinstance(json_message, bytes):
        json_message = json_message.decode(errors="replace")

    characters_removed = 0
    while True:
        try:
            return json.loads(json_message)

        except json.JSONDecodeError as e:
            # The message ended too early so there's no character to remove
            if e.pos >= len(json_message):
                raise ValueError(
                    f"The API response was empty or incomplete: {e}"
                ) from e

            if characters_removed >= max_characters_to_remove:
                raise ValueError(
                    "Couldn't parse the API response after removing "
                    f"{characters_removed} characters: {e}"
                ) from e

            json_message = json_message[: e.pos] + " " + json_message[e.pos + 1 :]
            characters_removed += 1


def format_date(date: Date) -> str:
    """
    Takes a date as a string in YYYY-MM-DD format or as a datetime and returns it
    as a string formatted for the API (YYYYMMDDHHMMSS)

    Datetimes with a timezone are converted to UTC. Those without one are assumed
    to already be in UTC.
    """
    if type(date) == str:
        try:
            date = datetime.strptime(date, "%Y-%m-%d")
        except ValueError as e:
            raise ValueError(f"Date {date} is invalid. Must be in YYYY-MM-DD format") from e

    if isinstance(date, datetime):
        if date.tzinfo is not None:
            date = date.astimezone(timezone.utc)

        return date.strftime("%Y%m%d%H%M%S")
    else:
        raise ValueError(f"Unsupported type for date: {type(date), {date}}")


def encode_special_characters(value: str) -> str:
    """
    Percent-encode the characters that have a special meaning in a URL, so they're
    sent as part of the query rather than ending it early.

    Values that have already been percent-encoded are left as they are.
    """
    value = re.sub(r"%(?![0-9A-Fa-f]{2})", "%25", value)
    return value.replace("&", "%26").replace("#", "%23").replace("+", "%2B")
