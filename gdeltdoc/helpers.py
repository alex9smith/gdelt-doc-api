from typing import Union

import json
import re
from datetime import datetime, timezone

Date = Union[str, datetime]


def load_json(json_message, max_recursion_depth: int = 100, recursion_depth: int = 0):
    """
    tries to load a JSON formatted string and removes offending characters if present.

    :param json_message: The JSON string to load.
    :param max_recursion_depth: The maximum recursion depth allowed.
    :param recursion_depth: The current recursion depth.
    :return: The parsed JSON object.
    """
    try:
        if isinstance(json_message, bytes):
            json_message = json_message.decode()
        result = json.loads(json_message)

    except ValueError as e:
        if recursion_depth >= max_recursion_depth:
            raise ValueError("Max recursion depth is reached.")

        idx_to_replace = int(e.args[0].split(" ")[-1][:-1])
        json_message = (
            json_message[:idx_to_replace] + " " + json_message[idx_to_replace + 1 :]  # type: ignore
        )
        return load_json(json_message, max_recursion_depth, recursion_depth + 1)

    return result


def format_date(date: Date) -> str:
    """
    Takes a date as a string in YYYY-MM-DD format or as a datetime and returns it
    as a string formatted for the API (YYYYMMDDHHMMSS)

    Datetimes with a timezone are converted to UTC. Those without one are assumed
    to already be in UTC.
    """
    if type(date) == str:
        return f'{date.replace("-", "")}000000'
    elif isinstance(date, datetime):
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
