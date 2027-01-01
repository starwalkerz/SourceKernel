
"""
Source adapter contract for SourceKernel.

Adapters expose external data sources through a minimal,
provider-neutral acquisition interface.

An adapter declares its identity and supported capabilities.
These declarations are established during initialization
and remain immutable throughout the adapter's lifetime.

An adapter does not establish source availability,
authorization, data reliability, or the truth of acquired
observations.

The adapter contract validates the relationship between
declared capabilities, requested operations, and returned
observation provenance.

Provider-specific connection, authentication, transport,
and interpretation logic remain outside this module.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from typing import Any

from .capabilities import Capability, CapabilitySet
from .observations import Observation


class SourceAdapter(ABC):
    """
    Abstract interface for an external data source adapter.

    Concrete adapters implement:

        _acquire():
            Provider-specific acquisition implementation.

    Identity and capability declarations are supplied during
    initialization and cannot subsequently be reassigned.

    Public acquisition methods enforce capability declarations
    and validate returned observation provenance.

    Capability declarations do not guarantee that an operation
    will succeed or that the external source is reachable.
    """

    __slots__ = (
        "_identifier",
        "_capabilities",
    )

    def __init__(
        self,
        identifier: str,
        capabilities: CapabilitySet,
    ) -> None:
        """
        Initialize immutable adapter declarations.

        Raises:
            TypeError:
                If the identifier is not a string or the
                capabilities are not a CapabilitySet.

            ValueError:
                If the identifier is empty or whitespace-only.
        """

        if not isinstance(identifier, str):
            raise TypeError(
                "Adapter identifier must be a string."
            )

        if not identifier.strip():
            raise ValueError(
                "Adapter identifier must not be empty."
            )

        if not isinstance(capabilities, CapabilitySet):
            raise TypeError(
                "Adapter capabilities must be a CapabilitySet."
            )

        object.__setattr__(
            self,
            "_identifier",
            identifier,
        )

        object.__setattr__(
            self,
            "_capabilities",
            capabilities,
        )

    def __setattr__(
        self,
        name: str,
        value: Any,
    ) -> None:
        """
        Prevent reassignment of adapter declarations.

        Other attributes remain available to concrete adapters
        for provider-specific operational state.
        """

        if name in (
            "_identifier",
            "_capabilities",
        ) and hasattr(self, name):
            raise AttributeError(
                f"Adapter declaration {name!r} is immutable."
            )

        object.__setattr__(
            self,
            name,
            value,
        )

    @property
    def identifier(self) -> str:
        """Return the immutable identity of the adapter."""

        return self._identifier

    @property
    def capabilities(self) -> CapabilitySet:
        """Return the immutable capability declaration."""

        return self._capabilities

    @abstractmethod
    def _acquire(
        self,
        operation: Capability,
        request: Any = None,
    ) -> Iterable[Observation]:
        """
        Perform provider-specific data acquisition.

        Implementations receive an explicitly requested
        capability and an optional request description.

        Results must be observations whose provenance identifies
        this adapter and the requested operation.

        Implementations may return generators to support
        incremental retrieval.

        This method does not bypass the public acquisition
        contract.
        """

    def acquire(
        self,
        operation: Capability,
        request: Any = None,
    ) -> Iterator[Observation]:
        """
        Acquire observations using a declared capability.

        Capability validation occurs before acquisition.

        Returned observations are validated incrementally
        as they are consumed.
        """

        if not isinstance(operation, Capability):
            raise TypeError(
                "operation must be a Capability value."
            )

        capabilities = self.capabilities

        if not capabilities.supports(operation):
            raise ValueError(
                f"Adapter {self.identifier!r} does not declare "
                f"the capability {operation.value!r}."
            )

        results = self._acquire(
            operation=operation,
            request=request,
        )

        if isinstance(results, (str, bytes)):
            raise TypeError(
                "_acquire must return an iterable of observations."
            )

        try:
            iterator = iter(results)
        except TypeError as error:
            raise TypeError(
                "_acquire must return an iterable of observations."
            ) from error

        return self._validate_observations(
            iterator,
            operation,
        )

    def describe(
        self,
        request: Any = None,
    ) -> Iterator[Observation]:
        """
        Retrieve source description observations.

        Description is an explicitly declared capability.
        It is not implicitly available to every adapter.
        """

        return self.acquire(
            operation=Capability.DESCRIBE,
            request=request,
        )

    def _validate_observations(
        self,
        observations: Iterator[Observation],
        operation: Capability,
    ) -> Iterator[Observation]:
        """
        Validate observation structure and acquisition provenance.

        Validation is incremental and does not alter observations
        or inspect the truth of their contents.
        """

        for observation in observations:

            if not isinstance(observation, Observation):
                raise TypeError(
                    "Adapters must return Observation instances."
                )

            if observation.source != self.identifier:
                raise ValueError(
                    "Observation source does not match "
                    "the adapter identifier."
                )

            if observation.operation is not operation:
                raise ValueError(
                    "Observation operation does not match "
                    "the requested capability."
                )

            yield observation
