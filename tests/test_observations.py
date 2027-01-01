
"""
Tests for SourceKernel observations and provenance.
"""

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from source_kernel.capabilities import Capability
from source_kernel.observations import (
    Observation,
    ObservationProvenance,
)


@pytest.fixture
def retrieved_at():
    return datetime(
        2027,
        1,
        1,
        12,
        0,
        0,
        tzinfo=timezone.utc,
    )


@pytest.fixture
def provenance(retrieved_at):
    return ObservationProvenance(
        source="test-source",
        operation=Capability.READ,
        retrieved_at=retrieved_at,
    )


@pytest.fixture
def observation(provenance):
    return Observation(
        identifier="observation-001",
        value={"temperature": 21.5},
        provenance=provenance,
    )


class InvalidTimezone(tzinfo):
    """Timezone implementation without a valid UTC offset."""

    def utcoffset(self, dt):
        return None

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return "INVALID"


class TestObservationProvenance:
    """Tests for observation acquisition provenance."""

    def test_valid_provenance(self, provenance):
        assert provenance.source == "test-source"
        assert provenance.operation is Capability.READ
        assert provenance.retrieved_at.tzinfo is not None

    def test_empty_source_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
            )

    def test_whitespace_source_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="   ",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
            )

    def test_non_string_source_is_rejected(self, retrieved_at):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source=123,
                operation=Capability.READ,
                retrieved_at=retrieved_at,
            )

    def test_invalid_operation_is_rejected(self, retrieved_at):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source="test-source",
                operation="read",
                retrieved_at=retrieved_at,
            )

    def test_invalid_timestamp_type_is_rejected(self):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at="2027-01-01",
            )

    def test_naive_timestamp_is_rejected(self):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=datetime(2027, 1, 1),
            )

    def test_timezone_aware_timestamp_is_accepted(self):
        timestamp = datetime(
            2027,
            1,
            1,
            tzinfo=timezone(timedelta(hours=2)),
        )

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=timestamp,
        )

        assert provenance.retrieved_at is timestamp

    def test_invalid_utc_offset_is_rejected(self):
        timestamp = datetime(
            2027,
            1,
            1,
            tzinfo=InvalidTimezone(),
        )

        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=timestamp,
            )

    def test_timestamp_timezone_is_preserved(self):
        timestamp = datetime(
            2027,
            1,
            1,
            12,
            0,
            0,
            tzinfo=timezone(timedelta(hours=3)),
        )

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=timestamp,
        )

        assert provenance.retrieved_at is timestamp
        assert provenance.retrieved_at.utcoffset() == timedelta(hours=3)

    def test_valid_parent_references(self, retrieved_at):
        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            parents=(
                "observation-001",
                "observation-002",
            ),
        )

        assert provenance.parents == (
            "observation-001",
            "observation-002",
        )

    def test_non_tuple_parents_are_rejected(self, retrieved_at):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                parents=["observation-001"],
            )

    def test_non_string_parent_is_rejected(self, retrieved_at):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                parents=(123,),
            )

    def test_empty_parent_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                parents=("",),
            )

    def test_whitespace_parent_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                parents=("   ",),
            )

    def test_parent_order_is_preserved(self, retrieved_at):
        parents = (
            "observation-003",
            "observation-001",
            "observation-002",
        )

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            parents=parents,
        )

        assert provenance.parents == parents

    def test_duplicate_parent_references_are_preserved(self, retrieved_at):
        parents = (
            "observation-001",
            "observation-001",
        )

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            parents=parents,
        )

        assert provenance.parents == parents

    def test_optional_context(self, retrieved_at):
        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            context="weather-observation",
        )

        assert provenance.context == "weather-observation"

    def test_none_context_is_valid(self, retrieved_at):
        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            context=None,
        )

        assert provenance.context is None

    def test_empty_context_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                context="",
            )

    def test_whitespace_context_is_rejected(self, retrieved_at):
        with pytest.raises(ValueError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                context="   ",
            )

    def test_non_string_context_is_rejected(self, retrieved_at):
        with pytest.raises(TypeError):
            ObservationProvenance(
                source="test-source",
                operation=Capability.READ,
                retrieved_at=retrieved_at,
                context=123,
            )

    def test_arbitrary_request_payload_is_preserved(self, retrieved_at):
        request = {
            "query": "temperature",
            "filters": ["current", "local"],
        }

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            request=request,
        )

        assert provenance.request is request

    def test_request_payload_can_be_none(self, retrieved_at):
        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            request=None,
        )

        assert provenance.request is None

    def test_request_payload_is_not_deeply_immutable(
        self,
        retrieved_at,
    ):
        request = {"query": "temperature"}

        provenance = ObservationProvenance(
            source="test-source",
            operation=Capability.READ,
            retrieved_at=retrieved_at,
            request=request,
        )

        request["query"] = "humidity"

        assert provenance.request["query"] == "humidity"

    def test_provenance_is_frozen(self, provenance):
        with pytest.raises(FrozenInstanceError):
            provenance.source = "another-source"

    def test_provenance_is_hashable(self, provenance):
        assert isinstance(hash(provenance), int)

    def test_equal_provenance_records_have_equal_hashes(
        self,
        provenance,
    ):
        equivalent = ObservationProvenance(
            source=provenance.source,
            operation=provenance.operation,
            retrieved_at=provenance.retrieved_at,
        )

        assert provenance == equivalent
        assert hash(provenance) == hash(equivalent)

    def test_provenance_is_slotted(self, provenance):
        assert not hasattr(provenance, "__dict__")


class TestObservation:
    """Tests for observation records."""

    def test_valid_observation(self, observation):
        assert observation.identifier == "observation-001"
        assert observation.value == {"temperature": 21.5}
        assert isinstance(
            observation.provenance,
            ObservationProvenance,
        )

    def test_empty_identifier_is_rejected(self, provenance):
        with pytest.raises(ValueError):
            Observation(
                identifier="",
                value={"temperature": 21.5},
                provenance=provenance,
            )

    def test_whitespace_identifier_is_rejected(self, provenance):
        with pytest.raises(ValueError):
            Observation(
                identifier="   ",
                value=None,
                provenance=provenance,
            )

    def test_non_string_identifier_is_rejected(self, provenance):
        with pytest.raises(TypeError):
            Observation(
                identifier=123,
                value=None,
                provenance=provenance,
            )

    def test_invalid_provenance_is_rejected(self):
        with pytest.raises(TypeError):
            Observation(
                identifier="observation-001",
                value=None,
                provenance=None,
            )

    def test_none_value_is_valid(self, provenance):
        observation = Observation(
            identifier="observation-001",
            value=None,
            provenance=provenance,
        )

        assert observation.value is None

    def test_scalar_value_is_valid(self, provenance):
        observation = Observation(
            identifier="observation-001",
            value=42,
            provenance=provenance,
        )

        assert observation.value == 42

    def test_nested_value_is_valid(self, provenance):
        value = {
            "temperature": 21.5,
            "location": {
                "latitude": 60.1699,
                "longitude": 24.9384,
            },
            "conditions": ["clear", "dry"],
        }

        observation = Observation(
            identifier="observation-001",
            value=value,
            provenance=provenance,
        )

        assert observation.value == value

    def test_arbitrary_object_value_is_preserved(self, provenance):
        value = object()

        observation = Observation(
            identifier="observation-001",
            value=value,
            provenance=provenance,
        )

        assert observation.value is value

    def test_source_property(self, observation):
        assert observation.source == "test-source"

    def test_operation_property(self, observation):
        assert observation.operation is Capability.READ

    def test_retrieved_at_property(self, observation, retrieved_at):
        assert observation.retrieved_at == retrieved_at

    def test_convenience_properties_match_provenance(
        self,
        observation,
    ):
        assert observation.source == observation.provenance.source
        assert observation.operation is observation.provenance.operation
        assert observation.retrieved_at is observation.provenance.retrieved_at

    def test_observation_is_frozen(self, observation):
        with pytest.raises(FrozenInstanceError):
            observation.identifier = "another-id"

    def test_payload_is_not_deeply_immutable(self, observation):
        observation.value["temperature"] = 25.0

        assert observation.value["temperature"] == 25.0

    def test_payload_mutation_does_not_change_identifier(self, observation):
        original_identifier = observation.identifier

        observation.value["temperature"] = 25.0

        assert observation.identifier == original_identifier

    def test_observation_is_slotted(self, observation):
        assert not hasattr(observation, "__dict__")

    def test_equal_observations_have_equal_hashes(self, provenance):
        first = Observation(
            identifier="observation-001",
            value=42,
            provenance=provenance,
        )

        second = Observation(
            identifier="observation-001",
            value=42,
            provenance=provenance,
        )

        assert first == second
        assert hash(first) == hash(second)

    def test_observation_equality_includes_provenance(
        self,
        provenance,
    ):
        first = Observation(
            identifier="observation-001",
            value=42,
            provenance=provenance,
        )

        different_provenance = ObservationProvenance(
            source="another-source",
            operation=Capability.READ,
            retrieved_at=provenance.retrieved_at,
        )

        second = Observation(
            identifier="observation-001",
            value=42,
            provenance=different_provenance,
        )

        assert first != second
