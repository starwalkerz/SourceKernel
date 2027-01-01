
"""
Source adapter registry for SourceKernel.

The registry maintains an explicit collection of source adapters.

It provides deterministic registration, removal, lookup,
enumeration, and capability-based selection.

Registration establishes that an adapter is known to the
registry. It does not establish source availability,
authentication, authorization, or operational status.

The registry does not execute adapters, discover external
sources, or modify adapter declarations.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from .adapters import SourceAdapter
from .capabilities import Capability, CapabilitySet


class AdapterRegistry:
    """
    Maintain an explicit collection of source adapters.

    Adapters are indexed by their stable identifiers.

    Enumeration and selection results follow lexicographic
    identifier order, independently of registration order.

    The registry is deliberately local and in-memory.
    It performs no automatic discovery or source execution.
    """

    __slots__ = ("_adapters",)

    def __init__(self) -> None:
        self._adapters: dict[str, SourceAdapter] = {}

    def register(
        self,
        adapter: SourceAdapter,
    ) -> None:
        """
        Register a source adapter.

        Raises:
            TypeError:
                If the supplied object is not a SourceAdapter.

            ValueError:
                If the adapter identifier is empty or already
                registered.
        """

        if not isinstance(adapter, SourceAdapter):
            raise TypeError(
                "adapter must be a SourceAdapter."
            )

        identifier = adapter.identifier

        if not isinstance(identifier, str):
            raise TypeError(
                "Adapter identifier must be a string."
            )

        if not identifier.strip():
            raise ValueError(
                "Adapter identifier must not be empty."
            )

        if identifier in self._adapters:
            raise ValueError(
                f"Adapter {identifier!r} is already registered."
            )

        self._adapters[identifier] = adapter

    def unregister(
        self,
        identifier: str,
    ) -> bool:
        """
        Remove an adapter by identifier.

        Return True if an adapter was removed.
        Return False if the identifier was not registered.
        """

        self._validate_identifier(identifier)

        return self._adapters.pop(
            identifier,
            None,
        ) is not None

    def get(
        self,
        identifier: str,
    ) -> SourceAdapter:
        """
        Retrieve a registered adapter by identifier.

        Raises KeyError if the adapter is not registered.
        """

        self._validate_identifier(identifier)

        try:
            return self._adapters[identifier]
        except KeyError:
            raise KeyError(
                f"No adapter registered with identifier "
                f"{identifier!r}."
            ) from None

    def contains(
        self,
        identifier: str,
    ) -> bool:
        """Return whether an identifier is registered."""

        self._validate_identifier(identifier)

        return identifier in self._adapters

    def find_all(
        self,
        capabilities: Iterable[Capability],
    ) -> tuple[SourceAdapter, ...]:
        """
        Return adapters supporting every requested capability.

        An empty capability request matches every registered
        adapter.

        Results are ordered by adapter identifier.
        """

        requested = CapabilitySet(
            tuple(capabilities)
        )

        return tuple(
            adapter
            for identifier, adapter in sorted(
                self._adapters.items()
            )
            if adapter.capabilities.supports_all(
                requested.supported
            )
        )

    def find_any(
        self,
        capabilities: Iterable[Capability],
    ) -> tuple[SourceAdapter, ...]:
        """
        Return adapters supporting at least one requested
        capability.

        An empty capability request matches no adapters.

        Results are ordered by adapter identifier.
        """

        requested = CapabilitySet(
            tuple(capabilities)
        )

        return tuple(
            adapter
            for identifier, adapter in sorted(
                self._adapters.items()
            )
            if adapter.capabilities.supports_any(
                requested.supported
            )
        )

    def all(self) -> tuple[SourceAdapter, ...]:
        """Return all registered adapters in identifier order."""

        return tuple(
            adapter
            for _, adapter in sorted(
                self._adapters.items()
            )
        )

    def __contains__(
        self,
        identifier: object,
    ) -> bool:
        """Support identifier membership testing."""

        return (
            isinstance(identifier, str)
            and identifier in self._adapters
        )

    def __iter__(self) -> Iterator[SourceAdapter]:
        """Iterate over registered adapters in identifier order."""

        return iter(self.all())

    def __len__(self) -> int:
        """Return the number of registered adapters."""

        return len(self._adapters)

    @staticmethod
    def _validate_identifier(
        identifier: str,
    ) -> None:
        """Validate an adapter identifier."""

        if not isinstance(identifier, str):
            raise TypeError(
                "identifier must be a string."
            )

        if not identifier.strip():
            raise ValueError(
                "identifier must not be empty."
            )
