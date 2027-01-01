
"""
Tests for deterministic SourceKernel serialization.

These tests verify:

    - Deterministic JSON output.
    - Recursive object-key ordering.
    - Unicode preservation.
    - JSON-compatible value normalization.
    - Mapping support and string-key enforcement.
    - Tuple conversion.
    - Shared-reference handling.
    - Cyclic-structure rejection.
    - Non-finite floating-point rejection.
    - Strict rejection of unsupported objects.
    - Timezone-aware timestamp normalization.
    - Capability serialization and canonical ordering.
    - Observation provenance preservation.
    - Individual and collection serialization.
    - Deterministic record-specific JSON output.

Serialization must preserve recorded information without
silently coercing, interpreting, or discarding values.
"""

from collections import UserDict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum

import math
import pytest

from sourcekernel.capabilities import Capability, CapabilitySet
from sourcekernel.observations import (
    Observation,
    ObservationProvenance,
)
from sourcekernel.serialization import (
    _normalize_timestamp,
    _normalize_value,
    capability_set_to_dict,
    dumps,
    dumps_capabilities,
    dumps_observation,
    dumps_observations,
    dumps_provenance,
    observation_to_dict,
    observations_to_dict,
    provenance_to_dict,
)


def make_provenance(
    retrieved_at=None,
    request=None,
    parents=(),
    context=None,
):
    """Create valid observation provenance."""

    if retrieved_at is None:
        retrieved_at = datetime(
            2027,
            1,
            1,
            12,
            0,
            tzinfo=timezone.utc,
        )

    return ObservationProvenance(
        source="test-source",
        operation=Capability.READ,
        retrieved_at=retrieved_at,
        request=request,
        parents=parents,
        context=context,
    )


def make_observation(
    identifier="observation-001",
    value=None,
    provenance=None,
):
    """Create a valid observation."""

    if provenance is None:
        provenance = make_provenance()

    return Observation(
        identifier=identifier,
        value=value,
        provenance=provenance,
    )


# ---------------------------------------------------------------------
# Generic value normalization
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        False,
        0,
        1,
        -1,
        123456789,
        0.0,
        1.5,
        -3.25,
        "",
        "SourceKernel",
        "Finnish: ääkköset",
        "日本語",
        "Δοκιμή",
    ],
)
def test_normalize_supported_scalar_values(value):
    """Supported scalar values are preserved."""

    assert _normalize_value(value) == value


def test_normalize_nested_lists():
    """Nested lists retain their structure and order."""

    value = [
        1,
        [2, 3],
        ["four", None, True],
    ]

    assert _normalize_value(value) == value


def test_normalize_tuples_as_lists():
    """Tuples are represented as JSON-compatible arrays."""

    value = (
        1,
        "two",
        (
            3,
            4,
        ),
    )

    assert _normalize_value(value) == [
        1,
        "two",
        [
            3,
            4,
        ],
    ]


def test_normalize_nested_mappings():
    """Nested mappings retain their values and structure."""

    value = {
        "outer": {
            "inner": {
                "number": 42,
                "enabled": True,
            }
        },
        "items": [1, 2, 3],
    }

    assert _normalize_value(value) == value


def test_normalize_arbitrary_string_key_mappings():
    """Any Mapping with string keys is supported."""

    value = UserDict(
        {
            "name": "SourceKernel",
            "metadata": UserDict(
                {
                    "version": "0.1.0",
                }
            ),
        }
    )

    assert _normalize_value(value) == {
        "name": "SourceKernel",
        "metadata": {
            "version": "0.1.0",
        },
    }


def test_normalize_empty_containers():
    """Empty lists, tuples, and mappings are supported."""

    assert _normalize_value([]) == []
    assert _normalize_value(()) == []
    assert _normalize_value({}) == {}


def test_normalize_preserves_shared_references():
    """Repeated references are valid when no cycle exists."""

    shared = {
        "value": 42,
    }

    value = {
        "first": shared,
        "second": shared,
    }

    assert _normalize_value(value) == {
        "first": {
            "value": 42,
        },
        "second": {
            "value": 42,
        },
    }


def test_normalize_rejects_direct_list_cycle():
    """A list containing itself is rejected."""

    value = []
    value.append(value)

    with pytest.raises(
        ValueError,
        match="Cyclic structures",
    ):
        _normalize_value(value)


def test_normalize_rejects_indirect_list_cycle():
    """Indirect recursive list references are rejected."""

    first = []
    second = [first]

    first.append(second)

    with pytest.raises(
        ValueError,
        match="Cyclic structures",
    ):
        _normalize_value(first)


def test_normalize_rejects_mapping_cycle():
    """A mapping containing itself is rejected."""

    value = {}
    value["self"] = value

    with pytest.raises(
        ValueError,
        match="Cyclic structures",
    ):
        _normalize_value(value)


def test_normalize_rejects_nested_mapping_cycle():
    """Cycles crossing mapping and list boundaries are rejected."""

    value = {
        "items": [],
    }

    value["items"].append(value)

    with pytest.raises(
        ValueError,
        match="Cyclic structures",
    ):
        _normalize_value(value)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_normalize_rejects_non_finite_floats(value):
    """NaN and positive or negative infinity are rejected."""

    with pytest.raises(
        ValueError,
        match="Non-finite floating-point",
    ):
        _normalize_value(value)


@pytest.mark.parametrize(
    "value",
    [
        {1: "integer key"},
        {None: "null key"},
        {("tuple",): "tuple key"},
    ],
)
def test_normalize_rejects_non_string_mapping_keys(value):
    """Mappings with non-string keys are rejected."""

    with pytest.raises(
        TypeError,
        match="keys must be strings",
    ):
        _normalize_value(value)


class UnsupportedValue:
    """Example of an unsupported Python object."""


@pytest.mark.parametrize(
    "value",
    [
        UnsupportedValue(),
        Decimal("1.25"),
        datetime(2027, 1, 1, tzinfo=timezone.utc),
        Capability.READ,
        object(),
        {1, 2, 3},
    ],
)
def test_normalize_rejects_unsupported_objects(value):
    """Unsupported Python objects are never implicitly converted."""

    with pytest.raises(
        TypeError,
        match="Unsupported serialization type",
    ):
        _normalize_value(value)


class CustomEnum(str, Enum):
    """Example of an unrelated enum."""

    VALUE = "value"


def test_normalize_rejects_arbitrary_enum_instances():
    """Enum conversion is restricted to record-specific serializers."""

    with pytest.raises(
        TypeError,
        match="Unsupported serialization type",
    ):
        _normalize_value(CustomEnum.VALUE)


# ---------------------------------------------------------------------
# Timestamp normalization
# ---------------------------------------------------------------------


def test_normalize_timestamp_utc():
    """UTC timestamps use the Z suffix."""

    timestamp = datetime(
        2027,
        1,
        1,
        12,
        30,
        45,
        tzinfo=timezone.utc,
    )

    assert _normalize_timestamp(timestamp) == (
        "2027-01-01T12:30:45Z"
    )


def test_normalize_timestamp_positive_offset():
    """Positive timezone offsets are converted to UTC."""

    timestamp = datetime(
        2027,
        1,
        1,
        15,
        0,
        0,
        tzinfo=timezone(timedelta(hours=3)),
    )

    assert _normalize_timestamp(timestamp) == (
        "2027-01-01T12:00:00Z"
    )


def test_normalize_timestamp_negative_offset():
    """Negative timezone offsets are converted to UTC."""

    timestamp = datetime(
        2027,
        1,
        1,
        7,
        0,
        0,
        tzinfo=timezone(timedelta(hours=-5)),
    )

    assert _normalize_timestamp(timestamp) == (
        "2027-01-01T12:00:00Z"
    )


def test_normalize_timestamp_preserves_microseconds():
    """Timestamp precision is retained."""

    timestamp = datetime(
        2027,
        1,
        1,
        12,
        0,
        0,
        123456,
        tzinfo=timezone.utc,
    )

    assert _normalize_timestamp(timestamp) == (
        "2027-01-01T12:00:00.123456Z"
    )


def test_normalize_timestamp_rejects_non_datetime():
    """Non-datetime timestamp values are rejected."""

    with pytest.raises(
        TypeError,
        match="timestamp must be a datetime",
    ):
        _normalize_timestamp("2027-01-01T12:00:00Z")


def test_normalize_timestamp_rejects_naive_datetime():
    """Naive datetimes are rejected."""

    timestamp = datetime(
        2027,
        1,
        1,
        12,
        0,
    )

    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        _normalize_timestamp(timestamp)


def test_normalize_timestamp_rejects_invalid_utc_offset():
    """Timezone implementations without a valid offset are rejected."""

    class InvalidTimezone(timezone.__class__):
        pass

    class MissingOffset:
        def utcoffset(self, dt):
            return None

        def dst(self, dt):
            return None

        def tzname(self, dt):
            return "INVALID"

    timestamp = datetime(
        2027,
        1,
        1,
        12,
        0,
        tzinfo=MissingOffset(),
    )

    with pytest.raises(
        ValueError,
        match="valid UTC offset",
    ):
        _normalize_timestamp(timestamp)


# ---------------------------------------------------------------------
# Deterministic JSON output
# ---------------------------------------------------------------------


def test_dumps_sorts_object_keys():
    """Object keys are sorted recursively."""

    value = {
        "z": 1,
        "a": {
            "y": 2,
            "b": 3,
        },
        "m": 4,
    }

    assert dumps(value) == (
        '{"a":{"b":3,"y":2},"m":4,"z":1}'
    )


def test_dumps_uses_compact_separators():
    """JSON output contains no unnecessary whitespace."""

    assert dumps(
        {
            "name": "SourceKernel",
            "value": 42,
        }
    ) == '{"name":"SourceKernel","value":42}'


def test_dumps_preserves_unicode():
    """Unicode is emitted directly rather than escaped."""

    value = {
        "finnish": "ääkköset",
        "greek": "δοκιμή",
        "japanese": "日本語",
    }

    result = dumps(value)

    assert "ääkköset" in result
    assert "δοκιμή" in result
    assert "日本語" in result
    assert "\\u" not in result


def test_dumps_preserves_collection_order():
    """List and tuple ordering is retained."""

    value = {
        "items": (
            "third",
            "first",
            "second",
        )
    }

    assert dumps(value) == (
        '{"items":["third","first","second"]}'
    )


def test_dumps_is_deterministic():
    """Equivalent mappings produce identical JSON."""

    first = {
        "z": 3,
        "a": 1,
        "m": 2,
    }

    second = {
        "m": 2,
        "z": 3,
        "a": 1,
    }

    assert dumps(first) == dumps(second)


def test_dumps_rejects_non_finite_values():
    """JSON serialization cannot introduce NaN or infinity."""

    with pytest.raises(
        ValueError,
        match="Non-finite floating-point",
    ):
        dumps(
            {
                "value": math.nan,
            }
        )


def test_dumps_rejects_unsupported_values():
    """Unsupported objects cannot cross the JSON boundary."""

    with pytest.raises(
        TypeError,
        match="Unsupported serialization type",
    ):
        dumps(
            {
                "value": UnsupportedValue(),
            }
        )


# ---------------------------------------------------------------------
# Capability serialization
# ---------------------------------------------------------------------


def test_capability_set_to_dict():
    """Capability declarations are represented explicitly."""

    capabilities = CapabilitySet(
        (
            Capability.READ,
            Capability.DESCRIBE,
        )
    )

    result = capability_set_to_dict(capabilities)

    assert result == {
        "supported": [
            capability.value
            for capability in capabilities.supported
        ]
    }


def test_capability_set_uses_canonical_order():
    """Input ordering does not alter canonical capability ordering."""

    first = CapabilitySet(
        (
            Capability.READ,
            Capability.DESCRIBE,
            Capability.DISCOVER,
        )
    )

    second = CapabilitySet(
        (
            Capability.DISCOVER,
            Capability.READ,
            Capability.DESCRIBE,
        )
    )

    assert first.supported == second.supported

    assert capability_set_to_dict(first) == (
        capability_set_to_dict(second)
    )


def test_capability_set_rejects_invalid_type():
    """The capability serializer requires a CapabilitySet."""

    with pytest.raises(
        TypeError,
        match="capabilities must be a CapabilitySet",
    ):
        capability_set_to_dict(("read",))


def test_dumps_capabilities_is_deterministic():
    """Capability declarations have deterministic JSON output."""

    capabilities = CapabilitySet(
        (
            Capability.READ,
            Capability.DESCRIBE,
            Capability.DISCOVER,
        )
    )

    expected = dumps(
        capability_set_to_dict(capabilities)
    )

    assert dumps_capabilities(capabilities) == expected


# ---------------------------------------------------------------------
# Observation provenance serialization
# ---------------------------------------------------------------------


def test_provenance_to_dict():
    """Provenance fields are retained explicitly."""

    provenance = make_provenance(
        request={
            "resource": "temperature",
            "unit": "celsius",
        },
        parents=(
            "parent-001",
            "parent-002",
        ),
        context="weather-observation",
    )

    result = provenance_to_dict(provenance)

    assert result == {
        "source": "test-source",
        "operation": Capability.READ.value,
        "retrieved_at": "2027-01-01T12:00:00Z",
        "request": {
            "resource": "temperature",
            "unit": "celsius",
        },
        "parents": [
            "parent-001",
            "parent-002",
        ],
        "context": "weather-observation",
    }


def test_provenance_retains_optional_none_fields():
    """Absent optional fields remain explicitly represented."""

    provenance = make_provenance()

    result = provenance_to_dict(provenance)

    assert result["request"] is None
    assert result["parents"] == []
    assert result["context"] is None


def test_provenance_preserves_parent_order():
    """Parent ordering is not modified."""

    provenance = make_provenance(
        parents=(
            "parent-c",
            "parent-a",
            "parent-b",
        )
    )

    result = provenance_to_dict(provenance)

    assert result["parents"] == [
        "parent-c",
        "parent-a",
        "parent-b",
    ]


def test_provenance_normalizes_timestamp():
    """Provenance timestamps are normalized to UTC."""

    provenance = make_provenance(
        retrieved_at=datetime(
            2027,
            1,
            1,
            15,
            0,
            tzinfo=timezone(timedelta(hours=3)),
        )
    )

    result = provenance_to_dict(provenance)

    assert result["retrieved_at"] == (
        "2027-01-01T12:00:00Z"
    )


def test_provenance_rejects_unsupported_request_values():
    """Unsupported request payloads are not silently discarded."""

    provenance = make_provenance(
        request={
            "resource": UnsupportedValue(),
        }
    )

    with pytest.raises(
        TypeError,
        match="Unsupported serialization type",
    ):
        provenance_to_dict(provenance)


def test_provenance_rejects_non_string_request_keys():
    """Invalid request mapping keys are rejected."""

    provenance = make_provenance(
        request={
            1: "invalid",
        }
    )

    with pytest.raises(
        TypeError,
        match="keys must be strings",
    ):
        provenance_to_dict(provenance)


def test_provenance_rejects_cyclic_request():
    """Cyclic request payloads are rejected."""

    request = {}
    request["self"] = request

    provenance = make_provenance(
        request=request,
    )

    with pytest.raises(
        ValueError,
        match="Cyclic structures",
    ):
        provenance_to_dict(provenance)


def test_provenance_rejects_invalid_type():
    """The provenance serializer requires ObservationProvenance."""

    with pytest.raises(
        TypeError,
        match="provenance must be an ObservationProvenance",
    ):
        provenance_to_dict({})


def test_dumps_provenance_is_deterministic():
    """Provenance JSON output is deterministic."""

    provenance = make_provenance(
        request={
            "z": 2,
            "a": 1,
        },
        parents=(
            "parent-001",
            "parent-002",
        ),
    )

    expected = dumps(
        provenance_to_dict(provenance)
    )

    assert dumps_provenance(provenance) == expected


# ---------------------------------------------------------------------
# Individual observation serialization
# ---------------------------------------------------------------------


def test_observation_to_dict():
    """Observation identifiers, values, and provenance are preserved."""

    observation = make_observation(
        identifier="observation-001",
        value={
            "temperature": 21.5,
            "unit": "celsius",
        },
    )

    result = observation_to_dict(observation)

    assert result == {
        "identifier": "observation-001",
        "value": {
            "temperature": 21.5,
            "unit": "celsius",
        },
        "provenance": provenance_to_dict(
            observation.provenance
        ),
    }


def test_observation_preserves_nested_values():
    """Nested observation values retain their structure."""

    value = {
        "measurements": (
            {
                "name": "temperature",
                "value": 21.5,
            },
            {
                "name": "humidity",
                "value": 60,
            },
        ),
        "metadata": {
            "location": "Helsinki",
        },
    }

    observation = make_observation(value=value)

    result = observation_to_dict(observation)

    assert result["value"] == {
        "measurements": [
            {
                "name": "temperature",
                "value": 21.5,
            },
            {
                "name": "humidity",
                "value": 60,
            },
        ],
        "metadata": {
            "location": "Helsinki",
        },
    }


def test_observation_preserves_unicode_values():
    """Observation values retain their Unicode content."""

    observation = make_observation(
        value={
            "description": "Helsinki – ääkköset – 日本語",
        }
    )

    result = observation_to_dict(observation)

    assert result["value"]["description"] == (
        "Helsinki – ääkköset – 日本語"
    )


def test_observation_rejects_unsupported_values():
    """Unsupported observation payloads are rejected."""

    observation = make_observation(
        value={
            "payload": UnsupportedValue(),
        }
    )

    with pytest.raises(
        TypeError,
        match="Unsupported serialization type",
    ):
        observation_to_dict(observation)


def test_observation_rejects_invalid_type():
    """The observation serializer requires an Observation."""

    with pytest.raises(
        TypeError,
        match="observation must be an Observation",
    ):
        observation_to_dict({})


def test_dumps_observation_is_deterministic():
    """Individual observation JSON is deterministic."""

    observation = make_observation(
        value={
            "z": 2,
            "a": 1,
        }
    )

    expected = dumps(
        observation_to_dict(observation)
    )

    assert dumps_observation(observation) == expected


# ---------------------------------------------------------------------
# Observation collection serialization
# ---------------------------------------------------------------------


def test_observations_to_dict():
    """Observation collections use an explicit container."""

    first = make_observation(
        identifier="observation-001",
        value={"value": 1},
    )

    second = make_observation(
        identifier="observation-002",
        value={"value": 2},
    )

    result = observations_to_dict(
        (
            first,
            second,
        )
    )

    assert result == {
        "observations": [
            observation_to_dict(first),
            observation_to_dict(second),
        ]
    }


def test_observations_preserve_collection_order():
    """Observation order is retained exactly."""

    observations = (
        make_observation(identifier="observation-c"),
        make_observation(identifier="observation-a"),
        make_observation(identifier="observation-b"),
    )

    result = observations_to_dict(observations)

    assert [
        item["identifier"]
        for item in result["observations"]
    ] == [
        "observation-c",
        "observation-a",
        "observation-b",
    ]


def test_observations_accept_empty_tuple():
    """An empty observation collection is valid."""

    result = observations_to_dict(())

    assert result == {
        "observations": [],
    }


def test_observations_reject_list():
    """Observation collections must be tuples."""

    with pytest.raises(
        TypeError,
        match="observations must be a tuple",
    ):
        observations_to_dict([])


def test_observations_reject_invalid_member():
    """Invalid collection members are rejected."""

    with pytest.raises(
        TypeError,
        match="observation must be an Observation",
    ):
        observations_to_dict(
            (
                make_observation(),
                {},
            )
        )


def test_dumps_observations_is_deterministic():
    """Observation collection JSON is deterministic."""

    observations = (
        make_observation(
            identifier="observation-001",
            value={"value": 1},
        ),
        make_observation(
            identifier="observation-002",
            value={"value": 2},
        ),
    )

    expected = dumps(
        observations_to_dict(observations)
    )

    assert dumps_observations(observations) == expected


def test_dumps_observations_preserves_order():
    """JSON serialization does not reorder observations."""

    observations = (
        make_observation(identifier="third"),
        make_observation(identifier="first"),
        make_observation(identifier="second"),
    )

    result = dumps_observations(observations)

    assert result.index('"third"') < result.index('"first"')
    assert result.index('"first"') < result.index('"second"')
