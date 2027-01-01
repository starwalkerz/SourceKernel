
"""
Source client for SourceKernel.

SourceClient coordinates registered adapters, capability
declarations, acquisition, and observation validation.

The client provides an explicit entry point for external
data acquisition.

It does not:

    - Automatically select sources.
    - Establish source trust or authority.
    - Perform authentication independently.
    - Interpret acquired data.
    - Retry failed operations.
    - Cache observations.
    - Modify adapter capability declarations.

Source selection and acquisition remain explicit.

Observations are validated incrementally before being
returned to the caller.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any

from .adapters import SourceAdapter
from .capabilities import Capability
from .observations import Observation
from .registry import AdapterRegistry
from .validation import (
    ValidationResult,
    validate_observation,
)


class ObservationValidationError(ValueError):
    """
    Raised when an acquired observation fails validation.

    The complete validation result remains available
    through the result attribute.
    """

    def __init__(
        self,
        result: ValidationResult,
    ) -> None:
        if not isinstance(result, ValidationResult):
            raise TypeError(
                "result must be a ValidationResult."
            )

        self.result = result

        messages = "; ".join(
            issue.message
            for issue in result.issues
        )

        super().__init__(
            f"Observation validation failed: {messages}"
        )


class SourceClient:
    """
    Coordinate source adapter selection and acquisition.

    A client operates on an explicitly supplied adapter registry.

    It does not own the adapters or establish their operational
    availability.

    Acquisition returns an iterator so observations can be
    processed incrementally.
    """

    __slots__ = ("_registry",)

    def __init__(
        self,
        registry: AdapterRegistry,
    ) -> None:
        if not isinstance(registry, AdapterRegistry):
            raise TypeError(
                "registry must be an AdapterRegistry."
            )

        self._registry = registry

    @property
    def registry(self) -> AdapterRegistry:
        """Return the registry used by this client."""

        return self._registry

    def available_sources(self) -> tuple[str, ...]:
        """
        Return registered adapter identifiers.

        The result follows deterministic identifier order.

        Registration does not imply operational availability.
        """

        return tuple(
            adapter.identifier
            for adapter in self._registry.all()
        )

    def find_sources(
        self,
        capabilities: Iterable[Capability],
    ) -> tuple[SourceAdapter, ...]:
        """
        Find adapters declaring every requested capability.

        This performs structural selection only.
        No external source is contacted.
        """

        return self._registry.find_all(
            capabilities
        )

    def find_sources_with_any(
        self,
        capabilities: Iterable[Capability],
    ) -> tuple[SourceAdapter, ...]:
        """
        Find adapters declaring at least one requested capability.

        This performs structural selection only.
        """

        return self._registry.find_any(
            capabilities
        )

    def acquire(
        self,
        source: str,
        operation: Capability,
        request: Any = None,
    ) -> Iterator[Observation]:
        """
        Acquire observations from an explicitly identified source.

        The source must already be registered.

        The requested operation must be declared by the adapter.

        Each observation is validated against the adapter before
        it is yielded to the caller.

        Acquisition and validation remain incremental.
        """

        if not isinstance(source, str):
            raise TypeError(
                "source must be a string."
            )

        if not source.strip():
            raise ValueError(
                "source must not be empty."
            )

        if not isinstance(operation, Capability):
            raise TypeError(
                "operation must be a Capability value."
            )

        adapter = self._registry.get(source)

        observations = adapter.acquire(
            operation=operation,
            request=request,
        )

        return self._validated_stream(
            adapter,
            observations,
        )

    def describe(
        self,
        source: str,
        request: Any = None,
    ) -> Iterator[Observation]:
        """
        Retrieve description observations from a named source.

        The adapter must explicitly declare DESCRIBE.
        """

        return self.acquire(
            source=source,
            operation=Capability.DESCRIBE,
            request=request,
        )

    @staticmethod
    def _validated_stream(
        adapter: SourceAdapter,
        observations: Iterator[Observation],
    ) -> Iterator[Observation]:
        """
        Validate acquired observations incrementally.

        Invalid observations are not returned to consumers.

        Validation failures retain their complete structured
        validation result.
        """

        for observation in observations:
            result = validate_observation(
                observation,
                adapter=adapter,
            )

            if not result.valid:
                raise ObservationValidationError(
                    result
                )

            yield observation
