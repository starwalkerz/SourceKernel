
"""
Observation records and provenance for SourceKernel.

An Observation represents data acquired from an external source.

ObservationProvenance records the source identity, operation,
retrieval circumstances, and optional relationships to previous
observations.

Observations describe acquired information. They do not
independently establish its truth, accuracy, completeness,
or continued validity.

The module is provider-neutral and contains no source access,
authentication, execution, or interpretation logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .capabilities import Capability


@dataclass(frozen=True, slots=True)
class ObservationProvenance:
    """
    Describe the circumstances under which an observation
    was acquired.

    source:
        Stable identity of the source adapter or external source.

    operation:
        Capability used to acquire the observation.

    retrieved_at:
        Time at which the observation was acquired.

    request:
        Optional description of the request that produced
        the observation.

    parents:
        Optional identifiers of observations from which
        this observation was derived or assembled.

    context:
        Optional identifier describing the acquisition context.

    Provenance records acquisition history. They do not
    establish the reliability or truth of the acquired data.
    """

    source: str
    operation: Capability
    retrieved_at: datetime

    request: Any = None
    parents: tuple[str, ...] = ()
    context: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source, str):
            raise TypeError(
                "source must be a string."
            )

        if not self.source.strip():
            raise ValueError(
                "source must not be empty."
            )

        if not isinstance(self.operation, Capability):
            raise TypeError(
                "operation must be a Capability value."
            )

        if not isinstance(self.retrieved_at, datetime):
            raise TypeError(
                "retrieved_at must be a datetime."
            )

        if self.retrieved_at.tzinfo is None:
            raise ValueError(
                "retrieved_at must be timezone-aware."
            )

        if self.retrieved_at.utcoffset() is None:
            raise ValueError(
                "retrieved_at must have a valid UTC offset."
            )

        if not isinstance(self.parents, tuple):
            raise TypeError(
                "parents must be a tuple."
            )

        for parent in self.parents:
            if not isinstance(parent, str):
                raise TypeError(
                    "Every parent identifier must be a string."
                )

            if not parent.strip():
                raise ValueError(
                    "Parent identifiers must not be empty."
                )

        if self.context is not None:
            if not isinstance(self.context, str):
                raise TypeError(
                    "context must be a string or None."
                )

            if not self.context.strip():
                raise ValueError(
                    "context must not be empty."
                )


@dataclass(frozen=True, slots=True)
class Observation:
    """
    Represent data acquired from an external source.

    identifier:
        Stable identifier assigned to this observation.

    value:
        Acquired data. Its interpretation is outside
        the responsibility of this record.

    provenance:
        Acquisition provenance connecting the observation
        to its source and retrieval circumstances.

    Observations are descriptive records, not assertions
    that their contents are factually correct.
    """

    identifier: str
    value: Any
    provenance: ObservationProvenance

    def __post_init__(self) -> None:
        if not isinstance(self.identifier, str):
            raise TypeError(
                "identifier must be a string."
            )

        if not self.identifier.strip():
            raise ValueError(
                "identifier must not be empty."
            )

        if not isinstance(
            self.provenance,
            ObservationProvenance,
        ):
            raise TypeError(
                "provenance must be an ObservationProvenance."
            )

    @property
    def source(self) -> str:
        """Return the identity of the originating source."""

        return self.provenance.source

    @property
    def operation(self) -> Capability:
        """Return the operation used to acquire the observation."""

        return self.provenance.operation

    @property
    def retrieved_at(self) -> datetime:
        """Return the acquisition timestamp."""

        return self.provenance.retrieved_at
