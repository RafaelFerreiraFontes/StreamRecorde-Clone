"""SMOKE-003 experimental record normalizer.

Standard library only (Python 3.12). Synthetic, isolated, not part of the
StreamRecorder product. See README.md for the full contract.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from typing import Any

__all__ = ["NormalizationError", "SUPPORTED_PLATFORMS", "normalize_records"]

SUPPORTED_PLATFORMS: frozenset[str] = frozenset({"twitch", "youtube", "kick"})

_REQUIRED_KEYS: tuple[str, ...] = ("id", "platform")


class NormalizationError(ValueError):
    """Raised when the input to :func:`normalize_records` is rejected.

    Attributes:
        index: Zero-based position of the offending record, or ``None`` when
            the rejection concerns the input collection itself.
        reason: Human-readable rule that was violated (without the prefix).

    Message format:
        ``input: <reason>`` for collection-level rejections, and
        ``record[<index>]: <reason>`` for record-level rejections.
    """

    def __init__(self, reason: str, index: int | None = None) -> None:
        self.index = index
        self.reason = reason
        if index is None:
            message = f"input: {reason}"
        else:
            message = f"record[{index}]: {reason}"
        super().__init__(message)


def _type_name(value: object) -> str:
    return type(value).__name__


def _validate_collection(records: object) -> None:
    if isinstance(records, (str, bytes, bytearray, Mapping)):
        raise NormalizationError(
            f"must be an iterable of mappings, got {_type_name(records)}"
        )
    if not isinstance(records, Iterable):
        raise NormalizationError(
            f"must be an iterable of mappings, got {_type_name(records)}"
        )


def _validate_record(record: object, index: int) -> tuple[str, str]:
    """Validate the required fields and return ``(id, normalized platform)``.

    Extra values are not touched here: they are copied only once the record is
    known to be retained (see :func:`_build_record`).
    """
    if not isinstance(record, Mapping):
        raise NormalizationError(
            f"must be a mapping, got {_type_name(record)}", index
        )

    for key in _REQUIRED_KEYS:
        if key not in record:
            raise NormalizationError(f"missing key {key!r}", index)

    record_id = record["id"]
    if not isinstance(record_id, str):
        raise NormalizationError(
            f"'id' must be a string, got {_type_name(record_id)}", index
        )
    if record_id.strip() == "":
        raise NormalizationError("'id' must not be empty", index)

    platform = record["platform"]
    if not isinstance(platform, str):
        raise NormalizationError(
            f"'platform' must be a string, got {_type_name(platform)}", index
        )
    normalized_platform = platform.strip().lower()
    if normalized_platform == "":
        raise NormalizationError("'platform' must not be empty", index)
    if normalized_platform not in SUPPORTED_PLATFORMS:
        raise NormalizationError(
            f"unsupported platform {normalized_platform!r}; "
            f"expected one of {sorted(SUPPORTED_PLATFORMS)}",
            index,
        )

    return record_id, normalized_platform


def _build_record(
    record: Mapping[str, Any], record_id: str, normalized_platform: str
) -> dict[str, Any]:
    """Build the output record for a retained input record.

    Extra keys (amendment A1, R11) are kept. Their values are deep-copied so the
    output never aliases mutable input objects. Called only for retained
    records, so a discarded duplicate's extra values are never copied (F1, R12).
    """
    normalized: dict[str, Any] = {"id": record_id, "platform": normalized_platform}
    for key, value in record.items():
        if key in _REQUIRED_KEYS:
            continue
        normalized[key] = copy.deepcopy(value)
    return normalized


def normalize_records(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Validate, normalize and de-duplicate ``records``.

    Each input record must be a mapping with keys ``id`` and ``platform``.
    The platform is stripped of surrounding whitespace, lowercased, and must be
    one of :data:`SUPPORTED_PLATFORMS`. The ``id`` is kept unchanged. Extra keys
    are kept with their values (deep-copied). Records are de-duplicated by
    ``(id, platform)``: the first complete record for a key is kept with all its
    fields, and later duplicates, including their extra fields, are discarded.
    The order of first occurrences is preserved.

    The input collection and its records are never modified. Each output
    record is a new ``dict``: ``"id"`` and ``"platform"`` first, then the extra
    keys in input order.

    Raises:
        NormalizationError: if the input is not an iterable of mappings, or if
            any record violates a rule. The whole input is rejected; no partial
            result is returned.
    """
    _validate_collection(records)

    result: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for index, record in enumerate(records):
        record_id, normalized_platform = _validate_record(record, index)
        key = (record_id, normalized_platform)
        if key in seen:
            continue
        result.append(_build_record(record, record_id, normalized_platform))
        seen.add(key)
    return result
