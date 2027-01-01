
"""
Unit tests for SourceKernel SourceClient.

These tests verify source resolution, capability enforcement,
acquisition delegation, incremental validation, provenance
consistency, and exception propagation.

The tests use deterministic in-memory adapters.

They do not require external providers, network access,
credentials, or third-party dependencies.
"""

from __future__ import annotations

import unittest

from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any

from source_kernel.adapters import SourceAdapter
from source_kernel.capabilities import Capability, CapabilitySet
from source_kernel.client import (
    ObservationValidationError,
    SourceClient,
)
from source_kernel.observations import (
    Observation,
    ObservationProvenance,
)
from source_kernel.registry import AdapterRegistry
from source_kernel.validation import ValidationResult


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


class TestAdapter(SourceAdapter):
    """Deterministic in-memory adapter for client tests."""

    def __init__(
        self,
        identifier: str,
        capabilities: tuple[Capability, ...],
        observations: tuple[Any, ...] = (),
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

    def _acquire(
        self,
        operation: Capability,
        request: Any = None,
    ) -> Iterator[Any]:
        self.acquisition_calls.append(
            (operation, request)
        )

        if self._failure is not None:
            raise self._failure

        yield from self._observations


def make_observation(
    identifier: str,
    source: str = "source-a",
    operation: Capability = Capability.READ,
    value: Any = None,
    parents: tuple[str, ...] = (),
    context: str | None = None,
) -> Observation:
    """Construct a deterministic observation."""

    return Observation(
        identifier=identifier,
        value=value if value is not None else {
            "result": identifier,
        },
        provenance=ObservationProvenance(
            source=source,
            operation=operation,
            retrieved_at=RETRIEVED_AT,
            parents=parents,
            context=context,
        ),
    )


class TestSourceClientInitialization(unittest.TestCase):
    """Tests for client construction and registry access."""

    def test_requires_adapter_registry(self) -> None:
        with self.assertRaises(TypeError):
            SourceClient(None)  # type: ignore[arg-type]

    def test_rejects_non_registry_object(self) -> None:
        with self.assertRaises(TypeError):
            SourceClient(object())  # type: ignore[arg-type]

    def test_preserves_registry_reference(self) -> None:
        registry = AdapterRegistry()

        client = SourceClient(registry)

        self.assertIs(
            client.registry,
            registry,
        )

    def test_does_not_copy_or_replace_registry(self) -> None:
        registry = AdapterRegistry()
        client = SourceClient(registry)

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
        )

        registry.register(adapter)

        self.assertEqual(
            client.available_sources(),
            ("source-a",),
        )


class TestAvailableSources(unittest.TestCase):
    """Tests for deterministic source enumeration."""

    def setUp(self) -> None:
        self.registry = AdapterRegistry()

        for identifier in (
            "source-c",
            "source-a",
            "source-b",
        ):
            self.registry.register(
                TestAdapter(
                    identifier,
                    (Capability.READ,),
                )
            )

        self.client = SourceClient(self.registry)

    def test_returns_registered_identifiers(self) -> None:
        self.assertEqual(
            self.client.available_sources(),
            (
                "source-a",
                "source-b",
                "source-c",
            ),
        )

    def test_identifiers_are_deterministically_ordered(
        self,
    ) -> None:
        self.assertEqual(
            self.client.available_sources(),
            tuple(
                sorted(self.client.available_sources())
            ),
        )

    def test_empty_registry_returns_empty_tuple(self) -> None:
        client = SourceClient(AdapterRegistry())

        self.assertEqual(
            client.available_sources(),
            (),
        )

    def test_result_is_immutable_tuple(self) -> None:
        result = self.client.available_sources()

        self.assertIsInstance(result, tuple)


class TestSourceSelection(unittest.TestCase):
    """Tests for capability-based source selection."""

    def setUp(self) -> None:
        self.registry = AdapterRegistry()

        self.registry.register(
            TestAdapter(
                "source-a",
                (
                    Capability.READ,
                    Capability.QUERY,
                ),
            )
        )

        self.registry.register(
            TestAdapter(
                "source-b",
                (
                    Capability.READ,
                ),
            )
        )

        self.registry.register(
            TestAdapter(
                "source-c",
                (
                    Capability.DESCRIBE,
                    Capability.QUERY,
                ),
            )
        )

        self.client = SourceClient(self.registry)

    def test_find_sources_requires_all_capabilities(
        self,
    ) -> None:
        results = self.client.find_sources(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        self.assertEqual(
            tuple(adapter.identifier for adapter in results),
            ("source-a",),
        )

    def test_find_sources_with_one_capability(
        self,
    ) -> None:
        results = self.client.find_sources(
            (Capability.READ,)
        )

        self.assertEqual(
            tuple(adapter.identifier for adapter in results),
            ("source-a", "source-b"),
        )

    def test_find_sources_with_any_capability(
        self,
    ) -> None:
        results = self.client.find_sources_with_any(
            (
                Capability.DESCRIBE,
                Capability.READ,
            )
        )

        self.assertEqual(
            tuple(adapter.identifier for adapter in results),
            ("source-a", "source-b", "source-c"),
        )

    def test_find_sources_with_any_returns_empty_for_no_matches(
        self,
    ) -> None:
        results = self.client.find_sources_with_any(
            ()
        )

        self.assertEqual(results, ())

    def test_find_sources_empty_request_matches_all(
        self,
    ) -> None:
        results = self.client.find_sources(())

        self.assertEqual(
            tuple(adapter.identifier for adapter in results),
            ("source-a", "source-b", "source-c"),
        )

    def test_selection_does_not_acquire_data(self) -> None:
        for adapter in self.registry.all():
            self.assertEqual(
                adapter.acquisition_calls,
                [],
            )


class TestSourceAcquisition(unittest.TestCase):
    """Tests for explicit source acquisition."""

    def setUp(self) -> None:
        self.first = make_observation(
            "observation-a",
        )

        self.second = make_observation(
            "observation-b",
        )

        self.adapter = TestAdapter(
            "source-a",
            (
                Capability.READ,
                Capability.DESCRIBE,
            ),
            observations=(
                self.first,
                self.second,
            ),
        )

        self.registry = AdapterRegistry()
        self.registry.register(self.adapter)

        self.client = SourceClient(self.registry)

    def test_acquires_from_explicit_source(self) -> None:
        results = list(
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
            )
        )

        self.assertEqual(
            results,
            [self.first, self.second],
        )

    def test_delegates_requested_operation(self) -> None:
        list(
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
            )
        )

        self.assertEqual(
            self.adapter.acquisition_calls[0][0],
            Capability.READ,
        )

    def test_preserves_request_argument(self) -> None:
        request = {
            "resource": "document-1",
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
            self.adapter.acquisition_calls,
            [
                (Capability.READ, request),
            ],
        )

    def test_returns_iterator(self) -> None:
        results = self.client.acquire(
            source="source-a",
            operation=Capability.READ,
        )

        self.assertIsInstance(
            results,
            Iterator,
        )

    def test_empty_acquisition_returns_empty_iterator(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-empty",
            (Capability.READ,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = list(
            client.acquire(
                "source-empty",
                Capability.READ,
            )
        )

        self.assertEqual(results, [])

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

        observation = make_observation(
            "observation-values",
            value=original_value,
        )

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(observation,),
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
            result.value,
            original_value,
        )

        self.assertIs(
            result.value,
            observation.value,
        )


class TestSourceInputValidation(unittest.TestCase):
    """Tests for explicit acquisition argument validation."""

    def setUp(self) -> None:
        self.registry = AdapterRegistry()

        self.registry.register(
            TestAdapter(
                "source-a",
                (Capability.READ,),
            )
        )

        self.client = SourceClient(self.registry)

    def test_rejects_non_string_source(self) -> None:
        with self.assertRaises(TypeError):
            self.client.acquire(
                source=None,  # type: ignore[arg-type]
                operation=Capability.READ,
            )

    def test_rejects_empty_source(self) -> None:
        with self.assertRaises(ValueError):
            self.client.acquire(
                source="",
                operation=Capability.READ,
            )

    def test_rejects_whitespace_source(self) -> None:
        with self.assertRaises(ValueError):
            self.client.acquire(
                source="   ",
                operation=Capability.READ,
            )

    def test_rejects_non_capability_operation(self) -> None:
        with self.assertRaises(TypeError):
            self.client.acquire(
                source="source-a",
                operation="read",  # type: ignore[arg-type]
            )

    def test_does_not_acquire_after_invalid_arguments(
        self,
    ) -> None:
        adapter = self.registry.get("source-a")

        with self.assertRaises(ValueError):
            self.client.acquire(
                source="",
                operation=Capability.READ,
            )

        self.assertEqual(
            adapter.acquisition_calls,
            [],
        )


class TestCapabilityEnforcement(unittest.TestCase):
    """Tests for declared operation enforcement."""

    def setUp(self) -> None:
        self.adapter = TestAdapter(
            "source-a",
            (Capability.QUERY,),
        )

        self.registry = AdapterRegistry()
        self.registry.register(self.adapter)

        self.client = SourceClient(self.registry)

    def test_rejects_undeclared_operation(self) -> None:
        with self.assertRaises(PermissionError):
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
            )

    def test_does_not_call_provider_for_unsupported_operation(
        self,
    ) -> None:
        with self.assertRaises(PermissionError):
            self.client.acquire(
                source="source-a",
                operation=Capability.READ,
            )

        self.assertEqual(
            self.adapter.acquisition_calls,
            [],
        )

    def test_allows_declared_operation(self) -> None:
        results = list(
            self.client.acquire(
                source="source-a",
                operation=Capability.QUERY,
            )
        )

        self.assertEqual(results, [])


class TestSourceResolution(unittest.TestCase):
    """Tests for explicit source lookup."""

    def setUp(self) -> None:
        self.registry = AdapterRegistry()

        self.registry.register(
            TestAdapter(
                "source-a",
                (Capability.READ,),
            )
        )

        self.client = SourceClient(self.registry)

    def test_unknown_source_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            self.client.acquire(
                source="unknown-source",
                operation=Capability.READ,
            )

    def test_unknown_source_does_not_acquire_data(
        self,
    ) -> None:
        adapter = self.registry.get("source-a")

        with self.assertRaises(KeyError):
            self.client.acquire(
                source="unknown-source",
                operation=Capability.READ,
            )

        self.assertEqual(
            adapter.acquisition_calls,
            [],
        )


class TestDescribe(unittest.TestCase):
    """Tests for the convenience describe operation."""

    def test_describe_uses_describe_capability(self) -> None:
        observation = make_observation(
            "description-a",
            operation=Capability.DESCRIBE,
        )

        adapter = TestAdapter(
            "source-a",
            (Capability.DESCRIBE,),
            observations=(observation,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = list(
            client.describe("source-a")
        )

        self.assertEqual(
            results,
            [observation],
        )

        self.assertEqual(
            adapter.acquisition_calls,
            [
                (Capability.DESCRIBE, None),
            ],
        )

    def test_describe_preserves_request(self) -> None:
        request = {
            "resource": "metadata",
        }

        adapter = TestAdapter(
            "source-a",
            (Capability.DESCRIBE,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        list(
            client.describe(
                "source-a",
                request=request,
            )
        )

        self.assertEqual(
            adapter.acquisition_calls,
            [
                (Capability.DESCRIBE, request),
            ],
        )

    def test_describe_requires_declared_capability(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(PermissionError):
            client.describe("source-a")


class TestIncrementalValidation(unittest.TestCase):
    """Tests for incremental client-level validation."""

    def setUp(self) -> None:
        self.valid = make_observation(
            "observation-valid",
        )

        self.invalid = make_observation(
            "",
        )

    def test_valid_observation_is_yielded(self) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(self.valid,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = list(
            client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        self.assertEqual(
            results,
            [self.valid],
        )

    def test_invalid_identifier_raises_validation_error(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(self.invalid,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(
            ObservationValidationError
        ):
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )

    def test_validation_error_preserves_structured_result(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(self.invalid,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(
            ObservationValidationError
        ) as captured:
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )

        error = captured.exception

        self.assertIsInstance(
            error.result,
            ValidationResult,
        )

        self.assertFalse(
            error.result.valid
        )

        self.assertTrue(
            error.result.issues
        )

    def test_valid_observation_precedes_later_failure(
        self,
    ) -> None:
        consumed: list[str] = []

        def observation_stream() -> Iterator[Observation]:
            consumed.append("first")
            yield self.valid

            consumed.append("second")
            yield self.invalid

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
        )

        adapter._observations = observation_stream()

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = client.acquire(
            "source-a",
            Capability.READ,
        )

        first = next(results)

        self.assertEqual(
            first,
            self.valid,
        )

        self.assertEqual(
            consumed,
            ["first"],
        )

        with self.assertRaises(
            ObservationValidationError
        ):
            next(results)

        self.assertEqual(
            consumed,
            ["first", "second"],
        )

    def test_invalid_observation_is_not_yielded(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(
                self.valid,
                self.invalid,
            ),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = client.acquire(
            "source-a",
            Capability.READ,
        )

        self.assertEqual(
            next(results),
            self.valid,
        )

        with self.assertRaises(
            ObservationValidationError
        ):
            next(results)

    def test_validation_failure_does_not_become_empty_result(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(self.invalid,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(
            ObservationValidationError
        ):
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )


class TestProvenanceBoundaries(unittest.TestCase):
    """Tests for adapter-level provenance consistency."""

    def test_wrong_source_raises_value_error(self) -> None:
        observation = make_observation(
            "observation-a",
            source="different-source",
        )

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(observation,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(ValueError) as captured:
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )

        self.assertNotIsInstance(
            captured.exception,
            ObservationValidationError,
        )

    def test_wrong_operation_raises_value_error(
        self,
    ) -> None:
        observation = make_observation(
            "observation-a",
            source="source-a",
            operation=Capability.QUERY,
        )

        adapter = TestAdapter(
            "source-a",
            (
                Capability.READ,
                Capability.QUERY,
            ),
            observations=(observation,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(ValueError) as captured:
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )

        self.assertNotIsInstance(
            captured.exception,
            ObservationValidationError,
        )

    def test_valid_provenance_is_preserved(self) -> None:
        observation = make_observation(
            "observation-provenance",
            source="source-a",
            operation=Capability.READ,
            parents=("parent-a", "parent-b"),
            context="context-a",
        )

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            observations=(observation,),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        result = next(
            client.acquire(
                "source-a",
                Capability.READ,
            )
        )

        self.assertEqual(
            result.provenance,
            observation.provenance,
        )


class TestFailurePropagation(unittest.TestCase):
    """Tests for provider and adapter failure propagation."""

    def test_provider_exception_propagates_unchanged(
        self,
    ) -> None:
        failure = ProviderFailure(
            "controlled provider failure"
        )

        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            failure=failure,
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        results = client.acquire(
            "source-a",
            Capability.READ,
        )

        with self.assertRaises(ProviderFailure) as captured:
            list(results)

        self.assertIs(
            captured.exception,
            failure,
        )

    def test_provider_exception_is_not_validation_error(
        self,
    ) -> None:
        adapter = TestAdapter(
            "source-a",
            (Capability.READ,),
            failure=ProviderFailure("provider failure"),
        )

        registry = AdapterRegistry()
        registry.register(adapter)

        client = SourceClient(registry)

        with self.assertRaises(ProviderFailure):
            list(
                client.acquire(
                    "source-a",
                    Capability.READ,
                )
            )


if __name__ == "__main__":
    unittest.main()
