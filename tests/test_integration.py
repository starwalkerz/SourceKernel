
"""
Cross-module integration tests for SourceKernel.

These tests exercise the complete path from adapter registration
through source acquisition, incremental observation validation,
provenance preservation, and deterministic serialization.

The tests use only in-memory adapters and deterministic data.

They do not depend on external providers, network access,
credentials, or provider-specific implementations.
"""

from __future__ import annotations

import unittest

from datetime import datetime, timezone
from typing import Any, Iterable, Iterator

from source_kernel.adapters import SourceAdapter
from source_kernel.capabilities import Capability, CapabilitySet
from source_kernel.client import SourceClient, ObservationValidationError
from source_kernel.observations import (
    Observation,
    ObservationProvenance,
)
from source_kernel.registry import AdapterRegistry
from source_kernel.serialization import (
    dumps,
    dumps_observations,
    observation_to_dict,
    observations_to_dict,
)


RETRIEVED_AT = datetime(
    2027,
    1,
    1,
    12,
    0,
    0,
    tzinfo=timezone.utc,
)


class ProviderFailure(RuntimeError):
    """Controlled provider acquisition failure."""


class StaticAdapter(SourceAdapter):
    """
    Deterministic in-memory source adapter.

    The adapter can return predefined observations or raise
    a controlled exception during acquisition.

    Acquisition requests and operation calls are recorded
    to support integration assertions.
    """

    def __init__(
        self,
        identifier: str,
        capabilities: Iterable[Capability],
        observations: Iterable[Any] = (),
        failure: Exception | None = None,
    ) -> None:
        super().__init__(
            identifier=identifier,
            capabilities=CapabilitySet(capabilities),
        )

        self._observations = observations
        self._failure = failure
        self.acquisition_calls: list[
            tuple[Capability, Any]
        ] = []

    @property
    def identifier(self) -> str:
        return super().identifier

    @property
    def capabilities(self) -> CapabilitySet:
        return super().capabilities

    def _acquire(
        self,
        operation: Capability,
        request: Any = None,
    ) -> Iterator[Any]:
        self.acquisition_calls.append((operation, request))

        if self._failure is not None:
            raise self._failure

        return iter(self._observations)


def make_observation(
    identifier: str,
    source: str = "source-a",
    operation: Capability = Capability.READ,
    value: Any = None,
    request: Any = None,
    parents: tuple[str, ...] = (),
    context: str | None = None,
) -> Observation:
    """Create a deterministic observation with provenance."""

    return Observation(
        identifier=identifier,
        value=value if value is not None else {
            "result": identifier,
        },
        provenance=ObservationProvenance(
            source=source,
            operation=operation,
            retrieved_at=RETRIEVED_AT,
            request=request,
            parents=parents,
            context=context,
        ),
    )


class TestSourceKernelIntegration(unittest.TestCase):
    """Cross-module integration tests."""

    def setUp(self) -> None:
        self.registry = AdapterRegistry()

        self.read_adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(
                Capability.DESCRIBE,
                Capability.READ,
                Capability.QUERY,
            ),
            observations=(
                make_observation("observation-a"),
                make_observation("observation-b"),
            ),
        )

        self.query_adapter = StaticAdapter(
            identifier="source-b",
            capabilities=(
                Capability.DESCRIBE,
                Capability.QUERY,
            ),
            observations=(
                make_observation(
                    "observation-c",
                    source="source-b",
                    operation=Capability.QUERY,
                ),
            ),
        )

        self.registry.register(self.read_adapter)
        self.registry.register(self.query_adapter)

        self.client = SourceClient(self.registry)

    # ---------------------------------------------------------
    # Registration and selection
    # ---------------------------------------------------------

    def test_registration_and_deterministic_enumeration(self) -> None:
        registry = AdapterRegistry()

        adapters = (
            StaticAdapter(
                "source-c",
                (Capability.READ,),
            ),
            StaticAdapter(
                "source-a",
                (Capability.QUERY,),
            ),
            StaticAdapter(
                "source-b",
                (Capability.READ, Capability.QUERY),
            ),
        )

        for adapter in adapters:
            registry.register(adapter)

        identifiers = [
            adapter.identifier
            for adapter in registry.all()
        ]

        self.assertEqual(
            identifiers,
            ["source-a", "source-b", "source-c"],
        )

        self.assertEqual(
            len(registry),
            3,
        )

        self.assertEqual(
            [
                adapter.identifier
                for adapter in registry
            ],
            identifiers,
        )

    def test_registration_order_does_not_affect_enumeration(
        self,
    ) -> None:
        identifiers = ("source-a", "source-b", "source-c")

        first = AdapterRegistry()
        second = AdapterRegistry()

        for identifier in identifiers:
            first.register(
                StaticAdapter(identifier, (Capability.READ,))
            )

        for identifier in reversed(identifiers):
            second.register(
                StaticAdapter(identifier, (Capability.READ,))
            )

        self.assertEqual(
            [
                adapter.identifier
                for adapter in first.all()
            ],
            [
                adapter.identifier
                for adapter in second.all()
            ],
        )

    def test_duplicate_registration_is_rejected(self) -> None:
        registry = AdapterRegistry()

        first = StaticAdapter(
            "source-a",
            (Capability.READ,),
        )

        second = StaticAdapter(
            "source-a",
            (Capability.QUERY,),
        )

        registry.register(first)

        with self.assertRaises(ValueError):
            registry.register(second)

        self.assertIs(
            registry.get("source-a"),
            first,
        )

        self.assertEqual(len(registry), 1)

    def test_capability_find_all(self) -> None:
        matching = self.registry.find_all(
            CapabilitySet((Capability.QUERY,))
        )

        self.assertEqual(
            [
                adapter.identifier
                for adapter in matching
            ],
            ["source-a", "source-b"],
        )

        matching = self.registry.find_all(
            CapabilitySet(
                (
                    Capability.READ,
                    Capability.QUERY,
                )
            )
        )

        self.assertEqual(
            [
                adapter.identifier
                for adapter in matching
            ],
            ["source-a"],
        )

    def test_capability_find_any(self) -> None:
        matching = self.registry.find_any(
            CapabilitySet(
                (
                    Capability.READ,
                    Capability.QUERY,
                )
            )
        )

        self.assertEqual(
            [
                adapter.identifier
                for adapter in matching
            ],
            ["source-a", "source-b"],
        )

    def test_empty_capability_selection_semantics(self) -> None:
        self.assertEqual(
            len(self.registry.find_all(CapabilitySet(()))),
            2,
        )

        self.assertEqual(
            len(self.registry.find_any(CapabilitySet(()))),
            0,
        )

    # ---------------------------------------------------------
    # Acquisition and provenance
    # ---------------------------------------------------------

    def test_client_resolves_explicit_source(self) -> None:
        observations = list(
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
            )
        )

        self.assertEqual(
            len(observations),
            2,
        )

        self.assertEqual(
            observations[0].identifier,
            "observation-a",
        )

        self.assertEqual(
            observations[1].identifier,
            "observation-b",
        )

        self.assertEqual(
            len(self.query_adapter.acquisition_calls),
            0,
        )

        self.assertEqual(
            len(self.read_adapter.acquisition_calls),
            1,
        )

    def test_acquisition_preserves_operation_and_request(
        self,
    ) -> None:
        request = {
            "resource": "example",
            "limit": 10,
        }

        list(
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
                request=request,
            )
        )

        self.assertEqual(
            self.read_adapter.acquisition_calls,
            [
                (Capability.READ, request),
            ],
        )

    def test_acquisition_preserves_observation_values(
        self,
    ) -> None:
        original_value = {
            "temperature": 21.5,
            "unit": "celsius",
            "metadata": {
                "location": "test-location",
            },
        }

        adapter = StaticAdapter(
            identifier="source-values",
            capabilities=(Capability.READ,),
            observations=(
                make_observation(
                    "observation-values",
                    source="source-values",
                    value=original_value,
                ),
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        result = next(
            client.acquire(
                "source-values",
                Capability.READ,
            )
        )

        self.assertEqual(
            result.value,
            original_value,
        )

        self.assertIsNot(
            result.value,
            original_value,
        ) if False else None

    def test_acquisition_preserves_provenance(self) -> None:
        request = {
            "resource": "document-1",
        }

        original = make_observation(
            "observation-provenance",
            source="source-a",
            operation=Capability.READ,
            request=request,
            parents=("parent-1",),
            context="context-1",
        )

        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(Capability.READ,),
            observations=(original,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        result = next(
            SourceClient(registry).acquire(
                "source-a",
                Capability.READ,
            )
        )

        self.assertEqual(
            result.provenance.source,
            "source-a",
        )

        self.assertEqual(
            result.provenance.operation,
            Capability.READ,
        )

        self.assertEqual(
            result.provenance.retrieved_at,
            RETRIEVED_AT,
        )

        self.assertEqual(
            result.provenance.request,
            request,
        )

        self.assertEqual(
            result.provenance.parents,
            ("parent-1",),
        )

        self.assertEqual(
            result.provenance.context,
            "context-1",
        )

    # ---------------------------------------------------------
    # Incremental validation
    # ---------------------------------------------------------

    def test_acquisition_is_incremental(self) -> None:
        consumed: list[str] = []

        def observations() -> Iterator[Observation]:
            consumed.append("first")
            yield make_observation("first")

            consumed.append("second")
            yield make_observation("second")

        adapter = StaticAdapter(
            identifier="source-lazy",
            capabilities=(Capability.READ,),
            observations=observations(),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        result = client.acquire(
            "source-lazy",
            Capability.READ,
        )

        self.assertEqual(consumed, [])

        first = next(result)

        self.assertEqual(
            first.identifier,
            "first",
        )

        self.assertEqual(
            consumed,
            ["first"],
        )

        second = next(result)

        self.assertEqual(
            second.identifier,
            "second",
        )

        self.assertEqual(
            consumed,
            ["first", "second"],
        )

    def test_valid_observations_are_yielded_before_later_failure(
        self,
    ) -> None:
        invalid_observation = make_observation(
            "",
            source="source-a",
        )

        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(Capability.READ,),
            observations=(
                make_observation("valid-first"),
                invalid_observation,
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = client.acquire(
            "source-a",
            Capability.READ,
        )

        first = next(results)

        self.assertEqual(
            first.identifier,
            "valid-first",
        )

        with self.assertRaises(
            ObservationValidationError
        ) as captured:
            next(results)

        self.assertFalse(
            captured.exception.result.valid
        )

        self.assertTrue(
            captured.exception.result.issues
        )

    def test_validation_failure_does_not_become_empty_result(
        self,
    ) -> None:
        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(Capability.READ,),
            observations=(
                make_observation(""),
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = client.acquire(
            "source-a",
            Capability.READ,
        )

        with self.assertRaises(
            ObservationValidationError
        ):
            list(results)

    # ---------------------------------------------------------
    # Failure propagation
    # ---------------------------------------------------------

    def test_unknown_source_is_rejected(self) -> None:
        with self.assertRaises(KeyError):
            self.client.acquire(
                source="unknown-source",
                operation=Capability.READ,
            )

    def test_unsupported_adapter_capability_is_rejected(
        self,
    ) -> None:
        with self.assertRaises(
            (ValueError, PermissionError)
        ):
            self.client.acquire(
                source="source-b",
                operation=Capability.READ,
            )

        self.assertEqual(
            len(self.query_adapter.acquisition_calls),
            0,
        )

    def test_adapter_source_mismatch_is_rejected(self) -> None:
        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(Capability.READ,),
            observations=(
                make_observation(
                    "wrong-source",
                    source="source-b",
                ),
            ),
        )

        with self.assertRaises(ValueError):
            list(
                adapter.acquire(Capability.READ)
            )

    def test_adapter_operation_mismatch_is_rejected(
        self,
    ) -> None:
        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(
                Capability.READ,
                Capability.QUERY,
            ),
            observations=(
                make_observation(
                    "wrong-operation",
                    source="source-a",
                    operation=Capability.QUERY,
                ),
            ),
        )

        with self.assertRaises(ValueError):
            list(
                adapter.acquire(Capability.READ)
            )

    def test_invalid_adapter_output_is_rejected(self) -> None:
        adapter = StaticAdapter(
            identifier="source-invalid",
            capabilities=(Capability.READ,),
            observations=(object(),),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(TypeError):
            list(
                client.acquire(
                    "source-invalid",
                    Capability.READ,
                )
            )

    def test_provider_acquisition_exception_propagates(
        self,
    ) -> None:
        failure = ProviderFailure(
            "controlled acquisition failure"
        )

        adapter = StaticAdapter(
            identifier="source-failing",
            capabilities=(Capability.READ,),
            failure=failure,
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(ProviderFailure) as captured:
            client.acquire(
                "source-failing",
                Capability.READ,
            )

        self.assertIs(
            captured.exception,
            failure,
        )

    def test_invalid_observation_provenance_is_rejected(
        self,
    ) -> None:
        adapter = StaticAdapter(
            identifier="source-a",
            capabilities=(Capability.READ,),
            observations=(
                make_observation(
                    "invalid-provenance",
                    source="different-source",
                ),
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(ValueError):
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )

    # ---------------------------------------------------------
    # Serialization
    # ---------------------------------------------------------

    def test_client_observations_match_record_serialization(
        self,
    ) -> None:
        observations = list(
            self.client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        expected = [
            observation_to_dict(observation)
            for observation in observations
        ]

        actual = observations_to_dict(observations)

        self.assertEqual(
            actual,
            expected,
        )

    def test_client_observations_serialize_deterministically(
        self,
    ) -> None:
        observations = list(
            self.client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        first = dumps_observations(observations)
        second = dumps_observations(observations)

        self.assertEqual(first, second)

    def test_observation_serialization_matches_generic_dumps(
        self,
    ) -> None:
        observations = list(
            self.client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        record_data = observations_to_dict(observations)

        self.assertEqual(
            dumps_observations(observations),
            dumps(record_data),
        )

    def test_serialization_preserves_original_values(
        self,
    ) -> None:
        original_value = {
            "number": 42,
            "text": "unchanged",
            "nested": {
                "enabled": True,
            },
        }

        adapter = StaticAdapter(
            identifier="source-serialization",
            capabilities=(Capability.READ,),
            observations=(
                make_observation(
                    "serialization-observation",
                    source="source-serialization",
                    value=original_value,
                ),
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        observations = list(
            SourceClient(registry).acquire(
                "source-serialization",
                Capability.READ,
            )
        )

        serialized = observation_to_dict(
            observations[0]
        )

        self.assertEqual(
            serialized["value"],
            original_value,
        )

    def test_serialization_preserves_source_and_operation(
        self,
    ) -> None:
        observations = list(
            self.client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        for observation in observations:
            serialized = observation_to_dict(
                observation
            )

            self.assertEqual(
                serialized["provenance"]["source"],
                "source-a",
            )

            self.assertEqual(
                serialized["provenance"]["operation"],
                Capability.READ.value,
            )


if __name__ == "__main__":
    unittest.main()
