
"""
Deterministic serialization for SourceKernel.

This module defines the JSON interchange representation
of SourceKernel records.

Serialization preserves recorded values and provenance
without interpreting their meaning or establishing their truth.

The representation is deterministic:

    - Object keys are sorted.
    - JSON separators are consistent.
    - Timestamps are normalized to UTC.
    - Enumerations use their declared string values.
    - Unsupported values are rejected.
    - Non-finite floating-point values are rejected.

Only explicitly supported SourceKernel structures and
JSON-compatible values are serialized.

The module uses the Python standard library exclusively.
"""

from __future__ import annotations

import json
import math

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from .capabilities import CapabilitySet
from .observations import Observation, ObservationProvenance


def _normalize_value(
    value: Any,
    active: set[int] | None = None,
) -> Any:
    """
    Convert a value into a JSON-compatible representation.

    Supported values:

        None
        bool
        int
        finite float
        str
        list
        tuple
        dictionaries with string keys

    Tuples are represented as JSON arrays.

    Unsupported objects, non-string dictionary keys,
    non-finite numbers, and cyclic structures are rejected.

    No implicit string conversion is performed.
    """

    if value is None:
        return None

    if isinstance(value, bool):
        return value

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(
                "Non-finite floating-point values cannot be serialized."
            )

        return value

    if isinstance(value, str):
        return value

    if active is None:
        active = set()

    if isinstance(value, (list, tuple, Mapping)):
        identity = id(value)

        if identity in active:
            raise ValueError(
                "Cyclic structures cannot be serialized."
            )

        active.add(identity)

        try:
            if isinstance(value, (list, tuple)):
                return [
                    _normalize_value(item, active)
                    for item in value
                ]

            normalized: dict[str, Any] = {}

            for key, item in value.items():
                if not isinstance(key, str):
                    raise TypeError(
                        "Dictionary keys must be strings."
                    )

                normalized[key] = _normalize_value(
                    item,
                    active,
                )

            return normalized

        finally:
            active.remove(identity)

    raise TypeError(
        f"Unsupported serialization type: "
        f"{type(value).__name__}."
    )


def _normalize_timestamp(
    timestamp: datetime,
) -> str:
    """
    Normalize a timezone-aware timestamp to UTC.

    The output uses ISO 8601 representation with a Z suffix.
    """

    if not isinstance(timestamp, datetime):
        raise TypeError(
            "timestamp must be a datetime."
        )

    if timestamp.tzinfo is None:
        raise ValueError(
            "timestamp must be timezone-aware."
        )

    if timestamp.utcoffset() is None:
        raise ValueError(
            "timestamp must have a valid UTC offset."
        )

    normalized = timestamp.astimezone(timezone.utc)

    return (
        normalized
        .isoformat()
        .replace("+00:00", "Z")
    )


def capability_set_to_dict(
    capabilities: CapabilitySet,
) -> dict[str, Any]:
    """
    Serialize a capability declaration.

    Capabilities retain their canonical declaration order.
    """

    if not isinstance(capabilities, CapabilitySet):
        raise TypeError(
            "capabilities must be a CapabilitySet."
        )

    return {
        "supported": [
            capability.value
            for capability in capabilities.supported
        ]
    }


def provenance_to_dict(
    provenance: ObservationProvenance,
) -> dict[str, Any]:
    """
    Serialize observation provenance.

    Acquisition timestamps are normalized to UTC.
    Optional fields are retained explicitly.
    """

    if not isinstance(provenance, ObservationProvenance):
        raise TypeError(
            "provenance must be an ObservationProvenance."
        )

    return {
        "source": provenance.source,
        "operation": provenance.operation.value,
        "retrieved_at": _normalize_timestamp(
            provenance.retrieved_at
        ),
        "request": _normalize_value(
            provenance.request
        ),
        "parents": list(provenance.parents),
        "context": provenance.context,
    }


def observation_to_dict(
    observation: Observation,
) -> dict[str, Any]:
    """
    Serialize an individual observation.

    The observation value is preserved as a JSON-compatible
    structure. Unsupported Python objects are rejected.
    """

    if not isinstance(observation, Observation):
        raise TypeError(
            "observation must be an Observation."
        )

    return {
        "identifier": observation.identifier,
        "value": _normalize_value(
            observation.value
        ),
        "provenance": provenance_to_dict(
            observation.provenance
        ),
    }


def observations_to_dict(
    observations: tuple[Observation, ...],
) -> dict[str, Any]:
    """
    Serialize a collection of observations.

    Collection order is preserved because observation order
    may represent acquisition or source-defined sequence.
    """

    if not isinstance(observations, tuple):
        raise TypeError(
            "observations must be a tuple."
        )

    return {
        "observations": [
            observation_to_dict(observation)
            for observation in observations
        ]
    }


def dumps(
    value: Any,
) -> str:
    """
    Serialize a supported structure as deterministic JSON.

    Object keys are sorted recursively.
    Output uses compact separators.
    Unicode characters are preserved.

    NaN and infinity are rejected.
    """

    normalized = _normalize_value(value)

    return json.dumps(
        normalized,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def dumps_capabilities(
    capabilities: CapabilitySet,
) -> str:
    """Serialize a capability declaration as deterministic JSON."""

    return dumps(
        capability_set_to_dict(capabilities)
    )


def dumps_provenance(
    provenance: ObservationProvenance,
) -> str:
    """Serialize observation provenance as deterministic JSON."""

    return dumps(
        provenance_to_dict(provenance)
    )


def dumps_observation(
    observation: Observation,
) -> str:
    """Serialize an observation as deterministic JSON."""

    return dumps(
        observation_to_dict(observation)
    )


def dumps_observations(
    observations: tuple[Observation, ...],
) -> str:
    """Serialize multiple observations as deterministic JSON."""

    return dumps(
        observations_to_dict(observations)
    )
