"""Domain normalization helpers shared by training and prediction."""

from __future__ import annotations

import re
from urllib.parse import urlsplit


def normalize_domain(raw: str | None) -> str | None:
    if raw is None:
        return None

    value = str(raw).strip().lower()
    if not value:
        return None
    if "://" in value:
        value = urlsplit(value).hostname or ""

    value = value.rstrip(".")
    value = re.sub(r"^www\.", "", value)
    value = re.sub(r"\s+", "", value)
    return value or None


def is_valid_hostname(value: str | None) -> bool:
    if not value:
        return False

    try:
        ascii_value = value.encode("idna").decode("ascii")
    except UnicodeError:
        return False

    if len(ascii_value) > 253:
        return False
    if any(separator in ascii_value for separator in ("://", "/", "?", "#", "@", " ")):
        return False

    labels = ascii_value.split(".")
    if len(labels) < 2:
        return False
    return all(
        label
        and len(label) <= 63
        and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label) is not None
        for label in labels
    )
