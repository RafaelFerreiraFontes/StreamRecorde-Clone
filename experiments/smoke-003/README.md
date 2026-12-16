# SMOKE-003 experimental normalizer

Synthetic, isolated module built for Task SMOKE-003 (Harness operational acceptance). It is **not** part of the StreamRecorder product, has no runtime dependencies, and uses only the Python 3.12 standard library.

## Usage

```python
from normalizer import NormalizationError, normalize_records

records = [
    {"id": "a1", "platform": " Twitch "},
    {"id": "a1", "platform": "TWITCH"},
    {"id": "b2", "platform": "kick", "title": "kept"},
]

try:
    result = normalize_records(records)
except NormalizationError as error:
    print(error)

# result == [
#     {"id": "a1", "platform": "twitch"},
#     {"id": "b2", "platform": "kick", "title": "kept"},
# ]
```

Run the tests from the repository root (Task worktree), with bytecode writing disabled:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v
```

## Public interface

```python
def normalize_records(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]: ...
```

- `normalize_records(records)` validates every record, normalizes it, removes duplicates and returns a new `list` of new `dict` objects.
- `SUPPORTED_PLATFORMS: frozenset[str]` is `{"twitch", "youtube", "kick"}`.
- Invalid input raises `NormalizationError`, a subclass of `ValueError`. The one exception to this is an extra value on a retained record that cannot be deep-copied: that call raises the exception from `copy.deepcopy` instead (see Limitations).

## Output record shape

Each output element is a new `dict` with these keys, in this order:

| Key        | Type  | Value                                                                 |
| ---------- | ----- | --------------------------------------------------------------------- |
| `id`       | `str` | The input `id`, unchanged (no stripping, no case change).              |
| `platform` | `str` | The input `platform` after `strip()` and `lower()`; one of the three supported names. |
| extra keys | any   | Every other key of the kept input record, in input order, with a deep copy of its value (R11). |

The result is a list in the order of first occurrence of each `(id, platform)` pair. Each element is the whole first record for its key (R12).

## Input rules

The whole input is validated; the first violation rejects the call. No partial result is returned.

### Collection level

1. `records` must be an iterable. `str`, `bytes`, `bytearray` and `Mapping` objects (for example a `dict`) are rejected even though some are iterable. Non-iterable values such as `None` or `5` are rejected.
2. Generators and other one-shot iterators are accepted, but they are consumed by the call.

### Record level (checked in this order for each record, by position)

1. The record must be a `Mapping`. Lists, tuples, strings and other types are rejected.
2. The key `id` must be present.
3. The key `platform` must be present.
4. `id` must be a `str`. `None`, numbers and other types are rejected.
5. `id` must not be empty after `strip()`. `""` and whitespace-only values are rejected. A non-empty `id` is kept unchanged, so `"a"` and `" a"` are different ids.
6. `platform` must be a `str`.
7. `platform` is stripped and lowercased. The result must not be empty.
8. The normalized `platform` must be one of `twitch`, `youtube`, `kick`. Anything else is rejected, including names with inner whitespace such as `"you tube"`.

Extra keys on a record are allowed and are kept in the output (R11). Their values are deep-copied, so mutating the output never changes the input. Extra keys may have any name except `id` and `platform`, which are always the validated required fields.

### Duplicates (R4, R5, R12)

A record is a duplicate when its `id` and its normalized `platform` both equal those of an earlier accepted record. Duplicate detection uses only `(id, platform)`; extra fields do not affect it.

For each key, the first record found is kept with all its fields. Later duplicates are discarded entirely, including any extra field that appears only on a duplicate. Duplicates are checked only after the record has passed validation. A record that fails validation rejects the whole call, so the first accepted record for a key is also the first complete record for that key. Extra values are copied only for retained records: a discarded duplicate's extra values are never copied, so an uncopyable value on a discarded duplicate does not raise (F1 fix).

### Platform whitespace (R10)

Leading and trailing whitespace of `platform` is removed before the supported-name check, so `"  \tKick\n"` is accepted as `kick`. Whitespace-only platforms are rejected as empty. Whitespace inside the name, such as `"you tube"`, is rejected as unsupported. Whitespace in `id` is not removed.

## Errors

`NormalizationError(ValueError)` exposes two attributes:

- `index`: zero-based position of the offending record, or `None` for a collection-level rejection.
- `reason`: the violated rule, without the prefix.

The message format is exact:

| Situation                          | Message                                                        |
| ---------------------------------- | -------------------------------------------------------------- |
| Collection not iterable, or a `str`, `bytes`, `bytearray` or `Mapping` | `input: must be an iterable of mappings, got <TypeName>` |
| Record not a mapping               | `record[<i>]: must be a mapping, got <TypeName>`               |
| Missing key                        | `record[<i>]: missing key 'id'` or `record[<i>]: missing key 'platform'` |
| `id` not a string                  | `record[<i>]: 'id' must be a string, got <TypeName>`           |
| `id` empty                         | `record[<i>]: 'id' must not be empty`                          |
| `platform` not a string            | `record[<i>]: 'platform' must be a string, got <TypeName>`     |
| `platform` empty after strip       | `record[<i>]: 'platform' must not be empty`                    |
| Unsupported platform               | `record[<i>]: unsupported platform '<normalized>'; expected one of ['kick', 'twitch', 'youtube']` |

`<TypeName>` is `type(value).__name__`. `<normalized>` is the platform after `strip()` and `lower()`, shown with `repr`. Messages contain only the rule and the type or normalized platform name. They never echo a record's `id`.

## Guarantees

- The input collection and its records are never modified, including when the call fails.
- Each output record is a new object, and its extra values are deep copies. Changing an output record does not affect the input.
- Only the standard library is used (`collections.abc`, `copy`, `typing`).

## Limitations

- Only the three platform names are accepted. Adding a platform requires editing `SUPPORTED_PLATFORMS`.
- `id` is compared exactly. Case and whitespace differences in `id` produce distinct records.
- Duplicate detection holds a set of `(id, platform)` pairs in memory, so memory grows with the number of distinct records.
- Extra values of retained records are deep-copied with `copy.deepcopy`. A value on a retained record that cannot be deep-copied makes the call raise that exception (for example `TypeError` for a `threading.Lock`). It is not wrapped in `NormalizationError`. Values of discarded duplicates are never copied and cannot raise.
- Output shape is not fixed: extra keys vary per record. Consumers must not assume a key set beyond `id` and `platform`.
- Validation is fail-fast: the first invalid record is reported; later invalid records are not listed.
- Non-ASCII case folding uses `str.lower()`. Only the exact supported names are accepted after folding.
- This is a synthetic experiment. It has no I/O, no persistence and no integration with the StreamRecorder API, Worker or database.
