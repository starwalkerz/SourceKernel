
"""
Access capabilities for SourceKernel.

Capabilities describe which operations an adapter supports.

They do not guarantee source availability, successful execution,
authorization, or the existence of a particular resource.

The capability model is provider-neutral and contains no
provider-specific connection or authentication logic.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import Enum


class Capability(str, Enum):
    """Operations that a source adapter may support."""

    DESCRIBE = "describe"
    DISCOVER = "discover"
    INSPECT = "inspect"
    READ = "read"
    QUERY = "query"
    STREAM = "stream"
    SUBSCRIBE = "subscribe"
    SNAPSHOT = "snapshot"
    READ_METADATA = "read_metadata"


def _normalize_capabilities(
    values: Iterable[Capability],
) -> tuple[Capability, ...]:
    """
    Validate and deterministically normalize capabilities.

    Duplicate declarations are removed. The resulting tuple
    follows the enum declaration order.
    """

    if isinstance(values, (str, bytes)):
        raise TypeError(
            "Capabilities must be an iterable of Capability values."
        )

    try:
        items = tuple(values)
    except TypeError as error:
        raise TypeError(
            "Capabilities must be iterable."
        ) from error

    declared: set[Capability] = set()

    for item in items:
        if not isinstance(item, Capability):
            raise TypeError(
                "Every capability must be a Capability value."
            )

        declared.add(item)

    return tuple(
        capability
        for capability in Capability
        if capability in declared
    )


@dataclass(frozen=True, slots=True)
class CapabilitySet:
    """
    Declare the operations supported by an adapter.

    An empty capability set is valid and represents an adapter
    that currently declares no supported operations.

    Capabilities are declarations, not execution permissions.

    The normalized declaration is immutable and deterministic.
    """

    supported: tuple[Capability, ...] = ()

    def __post_init__(self) -> None:
        normalized = _normalize_capabilities(
            self.supported
        )

        object.__setattr__(
            self,
            "supported",
            normalized,
        )

    def supports(
        self,
        capability: Capability,
    ) -> bool:
        """Return whether a capability is declared."""

        if not isinstance(capability, Capability):
            raise TypeError(
                "capability must be a Capability value."
            )

        return capability in self.supported

    def supports_all(
        self,
        capabilities: Iterable[Capability],
    ) -> bool:
        """Return whether every requested capability is declared."""

        requested = _normalize_capabilities(
            capabilities
        )

        return all(
            capability in self.supported
            for capability in requested
        )

    def supports_any(
        self,
        capabilities: Iterable[Capability],
    ) -> bool:
        """Return whether at least one requested capability is declared."""

        requested = _normalize_capabilities(
            capabilities
        )

        return any(
            capability in self.supported
            for capability in requested
        )

    def missing(
        self,
        capabilities: Iterable[Capability],
    ) -> tuple[Capability, ...]:
        """Return requested capabilities that are not declared."""

        requested = _normalize_capabilities(
            capabilities
        )

        return tuple(
            capability
            for capability in requested
            if capability not in self.supported
        )

    def __contains__(
        self,
        capability: object,
    ) -> bool:
        """Support capability membership testing."""

        return (
            isinstance(capability, Capability)
            and capability in self.supported
        )

    def __iter__(self) -> Iterator[Capability]:
        """Iterate over declared capabilities in enum order."""

        return iter(self.supported)

    def __len__(self) -> int:
        """Return the number of declared capabilities."""

        return len(self.supported)
