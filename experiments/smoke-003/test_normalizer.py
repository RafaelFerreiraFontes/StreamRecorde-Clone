"""Unit tests for the SMOKE-003 experimental normalizer.

Inputs are synthetic and written inline. Run from the Task worktree root:

    py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v
"""

from __future__ import annotations

import copy
import threading
import unittest
from collections.abc import Iterator

from normalizer import SUPPORTED_PLATFORMS, NormalizationError, normalize_records


class SuccessfulNormalizationTests(unittest.TestCase):
    def test_empty_collection_returns_empty_list(self) -> None:
        self.assertEqual(normalize_records([]), [])

    def test_lowercases_platform(self) -> None:
        result = normalize_records([{"id": "a1", "platform": "TWITCH"}])
        self.assertEqual(result, [{"id": "a1", "platform": "twitch"}])

    def test_accepts_all_supported_platforms_in_any_case(self) -> None:
        records = [
            {"id": "1", "platform": "Twitch"},
            {"id": "2", "platform": "YOUTUBE"},
            {"id": "3", "platform": "kIcK"},
        ]
        result = normalize_records(records)
        self.assertEqual(
            result,
            [
                {"id": "1", "platform": "twitch"},
                {"id": "2", "platform": "youtube"},
                {"id": "3", "platform": "kick"},
            ],
        )

    def test_strips_surrounding_whitespace_from_platform(self) -> None:
        result = normalize_records([{"id": "x", "platform": "  \tYouTube \n"}])
        self.assertEqual(result, [{"id": "x", "platform": "youtube"}])

    def test_id_is_kept_unchanged(self) -> None:
        result = normalize_records([{"id": "  Mixed-Case 01 ", "platform": "kick"}])
        self.assertEqual(result[0]["id"], "  Mixed-Case 01 ")

    def test_removes_duplicates_by_id_and_normalized_platform(self) -> None:
        records = [
            {"id": "a", "platform": "twitch"},
            {"id": "a", "platform": "TWITCH"},
            {"id": "a", "platform": " twitch "},
        ]
        self.assertEqual(normalize_records(records), [{"id": "a", "platform": "twitch"}])

    def test_same_id_on_different_platforms_is_kept(self) -> None:
        records = [
            {"id": "a", "platform": "twitch"},
            {"id": "a", "platform": "kick"},
        ]
        self.assertEqual(
            normalize_records(records),
            [{"id": "a", "platform": "twitch"}, {"id": "a", "platform": "kick"}],
        )

    def test_preserves_order_of_first_occurrence(self) -> None:
        records = [
            {"id": "b", "platform": "kick"},
            {"id": "a", "platform": "twitch"},
            {"id": "b", "platform": "KICK"},
            {"id": "c", "platform": "youtube"},
            {"id": "a", "platform": "twitch"},
        ]
        self.assertEqual(
            normalize_records(records),
            [
                {"id": "b", "platform": "kick"},
                {"id": "a", "platform": "twitch"},
                {"id": "c", "platform": "youtube"},
            ],
        )


    def test_accepts_any_iterable_including_generator(self) -> None:
        def generate() -> Iterator[dict[str, str]]:
            yield {"id": "g1", "platform": "twitch"}
            yield {"id": "g1", "platform": "twitch"}

        self.assertEqual(
            normalize_records(generate()), [{"id": "g1", "platform": "twitch"}]
        )

    def test_accepts_tuple_input(self) -> None:
        records = ({"id": "t", "platform": "youtube"},)
        self.assertEqual(normalize_records(records), [{"id": "t", "platform": "youtube"}])

    def test_supported_platforms_constant(self) -> None:
        self.assertEqual(SUPPORTED_PLATFORMS, frozenset({"twitch", "youtube", "kick"}))


class PlatformWhitespaceTests(unittest.TestCase):
    """R10: surrounding whitespace is removed from the platform, on its own."""

    def test_removes_leading_whitespace(self) -> None:
        result = normalize_records([{"id": "a", "platform": "   kick"}])
        self.assertEqual(result, [{"id": "a", "platform": "kick"}])

    def test_removes_trailing_whitespace(self) -> None:
        result = normalize_records([{"id": "a", "platform": "kick   "}])
        self.assertEqual(result, [{"id": "a", "platform": "kick"}])

    def test_removes_leading_and_trailing_tabs_and_newlines(self) -> None:
        result = normalize_records([{"id": "a", "platform": "\t\nTwitch\r\n"}])
        self.assertEqual(result, [{"id": "a", "platform": "twitch"}])

    def test_whitespace_only_platform_is_rejected_as_empty(self) -> None:
        with self.assertRaises(NormalizationError) as context:
            normalize_records([{"id": "a", "platform": " \t "}])
        self.assertEqual(str(context.exception), "record[0]: 'platform' must not be empty")

    def test_id_leading_and_trailing_whitespace_is_not_removed(self) -> None:
        result = normalize_records([{"id": " a ", "platform": "kick"}])
        self.assertEqual(result, [{"id": " a ", "platform": "kick"}])

    def test_whitespace_is_part_of_deduplication_only_after_platform_normalization(self) -> None:
        records = [
            {"id": "a", "platform": "kick"},
            {"id": "a", "platform": "  KICK  "},
        ]
        self.assertEqual(normalize_records(records), [{"id": "a", "platform": "kick"}])


class ExtraFieldsTests(unittest.TestCase):
    """R11: extra fields are kept in the output."""

    def test_extra_fields_are_kept_in_output(self) -> None:
        records = [{"id": "a", "platform": "kick", "title": "x", "viewers": 3}]
        self.assertEqual(
            normalize_records(records),
            [{"id": "a", "platform": "kick", "title": "x", "viewers": 3}],
        )

    def test_output_key_order_is_id_platform_then_extras_in_input_order(self) -> None:
        records = [{"zeta": 1, "platform": "kick", "alpha": 2, "id": "a"}]
        result = normalize_records(records)
        self.assertEqual(list(result[0].keys()), ["id", "platform", "zeta", "alpha"])

    def test_extra_fields_keep_their_values_unchanged(self) -> None:
        records = [{"id": "a", "platform": "kick", "tags": ["x", " y "], "note": None}]
        self.assertEqual(
            normalize_records(records)[0],
            {"id": "a", "platform": "kick", "tags": ["x", " y "], "note": None},
        )

    def test_extra_mutable_values_are_copied_not_aliased(self) -> None:
        tags = ["x"]
        records = [{"id": "a", "platform": "kick", "tags": tags}]
        result = normalize_records(records)
        result[0]["tags"].append("changed")
        self.assertEqual(tags, ["x"])
        self.assertEqual(records[0]["tags"], ["x"])

    def test_extra_fields_do_not_affect_validation_of_required_keys(self) -> None:
        with self.assertRaises(NormalizationError) as context:
            normalize_records([{"title": "x", "platform": "kick"}])
        self.assertEqual(str(context.exception), "record[0]: missing key 'id'")


class DeduplicationFirstRecordTests(unittest.TestCase):
    """R12: the first complete record is kept with all its fields."""

    def test_first_record_with_its_extra_fields_is_kept(self) -> None:
        records = [
            {"id": "a", "platform": "kick", "title": "first", "viewers": 1},
            {"id": "a", "platform": "KICK", "title": "second", "viewers": 2},
        ]
        self.assertEqual(
            normalize_records(records),
            [{"id": "a", "platform": "kick", "title": "first", "viewers": 1}],
        )

    def test_later_duplicate_extra_fields_are_discarded(self) -> None:
        records = [
            {"id": "a", "platform": "kick"},
            {"id": "a", "platform": "kick", "extra_only_in_duplicate": "gone"},
        ]
        result = normalize_records(records)
        self.assertEqual(result, [{"id": "a", "platform": "kick"}])
        self.assertNotIn("extra_only_in_duplicate", result[0])

    def test_first_occurrence_order_holds_with_extra_fields(self) -> None:
        records = [
            {"id": "b", "platform": "kick", "n": 1},
            {"id": "a", "platform": "twitch", "n": 2},
            {"id": "b", "platform": "kick", "n": 3},
        ]
        self.assertEqual(
            normalize_records(records),
            [
                {"id": "b", "platform": "kick", "n": 1},
                {"id": "a", "platform": "twitch", "n": 2},
            ],
        )

    def test_duplicate_detection_ignores_extra_fields(self) -> None:
        records = [
            {"id": "a", "platform": "kick", "title": "x"},
            {"id": "a", "platform": "kick", "title": "y"},
        ]
        self.assertEqual(len(normalize_records(records)), 1)

    def test_uncopyable_extra_value_on_later_duplicate_is_discarded_without_error(self) -> None:
        # F1 regression (R12): extra values of a discarded duplicate are never
        # copied, so a threading.Lock (not deep-copyable) must not raise and
        # must not displace the first complete record.
        records = [
            {"id": "a", "platform": "kick", "title": "first"},
            {"id": "a", "platform": "KICK", "title": "second", "lock": threading.Lock()},
        ]
        self.assertEqual(
            normalize_records(records),
            [{"id": "a", "platform": "kick", "title": "first"}],
        )

    def test_uncopyable_extra_value_on_retained_record_raises_copy_error(self) -> None:
        # Documented limitation: a retained record's uncopyable value makes the
        # call raise the copy.deepcopy exception, not NormalizationError.
        records = [{"id": "a", "platform": "kick", "lock": threading.Lock()}]
        with self.assertRaises(TypeError) as context:
            normalize_records(records)
        self.assertNotIsInstance(context.exception, NormalizationError)


class ImmutabilityTests(unittest.TestCase):
    def test_input_collection_and_records_are_not_modified(self) -> None:
        records = [
            {"id": "a", "platform": " Twitch ", "extra": ["keep"]},
            {"id": "a", "platform": "twitch"},
            {"id": "b", "platform": "KICK"},
        ]
        snapshot = copy.deepcopy(records)
        normalize_records(records)
        self.assertEqual(records, snapshot)
        self.assertEqual(len(records), 3)

    def test_output_records_are_new_objects(self) -> None:
        original = {"id": "a", "platform": "kick"}
        result = normalize_records([original])
        self.assertIsNot(result[0], original)
        result[0]["platform"] = "changed"
        self.assertEqual(original, {"id": "a", "platform": "kick"})


class RejectionTests(unittest.TestCase):
    def assertRejected(self, records: object, message: str, index: int | None) -> None:
        with self.assertRaises(NormalizationError) as context:
            normalize_records(records)  # type: ignore[arg-type]
        self.assertEqual(str(context.exception), message)
        self.assertEqual(context.exception.index, index)
        self.assertIsInstance(context.exception, ValueError)

    def test_none_input_is_rejected(self) -> None:
        self.assertRejected(None, "input: must be an iterable of mappings, got NoneType", None)

    def test_non_iterable_input_is_rejected(self) -> None:
        self.assertRejected(5, "input: must be an iterable of mappings, got int", None)

    def test_string_input_is_rejected(self) -> None:
        self.assertRejected("twitch", "input: must be an iterable of mappings, got str", None)

    def test_bytes_input_is_rejected(self) -> None:
        self.assertRejected(b"abc", "input: must be an iterable of mappings, got bytes", None)

    def test_mapping_input_is_rejected(self) -> None:
        self.assertRejected(
            {"id": "a", "platform": "kick"},
            "input: must be an iterable of mappings, got dict",
            None,
        )

    def test_non_mapping_record_is_rejected_with_index(self) -> None:
        records = [{"id": "a", "platform": "kick"}, ["id", "a"]]
        self.assertRejected(records, "record[1]: must be a mapping, got list", 1)

    def test_missing_id_key_is_rejected(self) -> None:
        self.assertRejected([{"platform": "kick"}], "record[0]: missing key 'id'", 0)

    def test_missing_platform_key_is_rejected(self) -> None:
        self.assertRejected([{"id": "a"}], "record[0]: missing key 'platform'", 0)

    def test_non_string_id_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": 7, "platform": "kick"}],
            "record[0]: 'id' must be a string, got int",
            0,
        )

    def test_none_id_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": None, "platform": "kick"}],
            "record[0]: 'id' must be a string, got NoneType",
            0,
        )

    def test_empty_id_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": "", "platform": "kick"}], "record[0]: 'id' must not be empty", 0
        )

    def test_whitespace_only_id_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": "   ", "platform": "kick"}], "record[0]: 'id' must not be empty", 0
        )

    def test_non_string_platform_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": "a", "platform": 1}],
            "record[0]: 'platform' must be a string, got int",
            0,
        )

    def test_empty_platform_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": "a", "platform": "  "}],
            "record[0]: 'platform' must not be empty",
            0,
        )

    def test_unsupported_platform_is_rejected(self) -> None:
        self.assertRejected(
            [{"id": "a", "platform": " Vimeo "}],
            "record[0]: unsupported platform 'vimeo'; "
            "expected one of ['kick', 'twitch', 'youtube']",
            0,
        )

    def test_platform_with_inner_whitespace_is_unsupported(self) -> None:
        self.assertRejected(
            [{"id": "a", "platform": "you tube"}],
            "record[0]: unsupported platform 'you tube'; "
            "expected one of ['kick', 'twitch', 'youtube']",
            0,
        )

    def test_whole_input_is_rejected_when_a_later_record_is_invalid(self) -> None:
        records = [
            {"id": "a", "platform": "twitch"},
            {"id": "b", "platform": "kick"},
            {"id": "c", "platform": "rumble"},
        ]
        with self.assertRaises(NormalizationError) as context:
            normalize_records(records)
        self.assertEqual(context.exception.index, 2)

    def test_rejection_does_not_modify_input(self) -> None:
        records = [{"id": "a", "platform": " KICK "}, {"id": 3, "platform": "kick"}]
        snapshot = copy.deepcopy(records)
        with self.assertRaises(NormalizationError):
            normalize_records(records)
        self.assertEqual(records, snapshot)


if __name__ == "__main__":
    unittest.main()
