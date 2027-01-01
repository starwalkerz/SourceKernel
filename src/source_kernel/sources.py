```python
"""
Source identities and descriptive metadata for SourceKernel.

This module represents external data sources independently of
their access mechanisms.

A source identifies an external provider or resource. It does
not establish authority over the data and does not contain
credentials or connection state.

Provider-specific connection details belong in optional
adapters and their external configuration.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit
from typing import Any

from .primitives import (
    freeze_json,
    require_identifier,
)


def _optional_string(
    value: object,
    field_name: str,
) -> str | None:
    """Validate an optional non-empty string."""

    if value is None:
        return None

    return require_identifier(value, field_name)


def _validate_endpoint(value: object) -> str | None:
    """
    Validate an optional source endpoint.

    Network endpoints must have a scheme and authority.

    Local resource identifiers may use non-network schemes.

    Embedded username and password credentials are rejected.

    Authentication material must be supplied separately by the
    adapter or its external execution environment.
    """

    endpoint = _optional_string(
        value,
        "endpoint",
    )

    if endpoint is None:
        return None

    try:
        parsed = urlsplit(endpoint)

        if parsed.scheme in {"http", "https"}:
            if not parsed.netloc or not parsed.hostname:
                raise ValueError(
                    "Network endpoints must include a valid authority."
                )

            parsed.port

        if (
            parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError(
                "Endpoint must not contain embedded credentials."
            )

    except ValueError as error:
        raise ValueError(
            "Endpoint is not a valid resource identifier."
        ) from error

    return endpoint


def _freeze_metadata(
    value: object,
    field_name: str,
) -> Mapping[str, Any] | None:
    """Validate and freeze optional metadata."""

    if value is None:
        return None

    if not isinstance(value, Mapping):
        raise TypeError(
            f"{field_name} must be a mapping or None."
        )

    return freeze_json(value)


@dataclass(frozen=True, slots=True)
class Source:
    """
    Identify an external data source.

    source_id:
        Stable identity assigned to this source within the
        consuming system.

    provider:
        Provider or source implementation identifier.

    name:
        Human-readable source name.

    endpoint:
        Optional resource location or connection endpoint.
        Credentials must not be embedded in this value.

    description:
        Optional descriptive information.

    metadata:
        Optional source metadata.

    Source identity does not imply that the source is reachable,
    available, trusted, or authoritative.
    """

    source_id: str
    provider: str
    name: str
    endpoint: str | None = None
    description: str | None = None
    metadata: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        source_id = require_identifier(
            self.source_id,
            "source identity",
        )

        provider = require_identifier(
            self.provider,
            "provider",
        )

        name = require_identifier(
            self.name,
            "source name",
        )

        endpoint = _validate_endpoint(
            self.endpoint
        )

        description = _optional_string(
            self.description,
            "source description",
        )

        metadata = _freeze_metadata(
            self.metadata,
            "Source metadata",
        )

        object.__setattr__(
            self,
            "source_id",
            source_id,
        )

        object.__setattr__(
            self,
            "provider",
            provider,
        )

        object.__setattr__(
            self,
            "name",
            name,
        )

        object.__setattr__(
            self,
            "endpoint",
            endpoint,
        )

        object.__setattr__(
            self,
            "description",
            description,
        )

        object.__setattr__(
            self,
            "metadata",
            metadata,
        )


@dataclass(frozen=True, slots=True)
class SourceDescriptor:
    """
    Describe the characteristics of a source implementation.

    provider:
        Provider or adapter identifier.

    description:
        Optional description of the source implementation.

    version:
        Optional provider or adapter version as reported or
        declared by the implementation.

    metadata:
        Optional descriptive metadata.

    This descriptor does not declare access capabilities.
    Those are represented independently by the capability model.
    """

    provider: str
    description: str | None = None
    version: str | None = None
    metadata: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        provider = require_identifier(
            self.provider,
            "provider",
        )

        description = _optional_string(
            self.description,
            "source description",
        )

        version = _optional_string(
            self.version,
            "source version",
        )

        metadata = _freeze_metadata(
            self.metadata,
            "Source descriptor metadata",
        )

        object.__setattr__(
            self,
            "provider",
            provider,
        )

        object.__setattr__(
            self,
            "description",
            description,
        )

        object.__setattr__(
            self,
            "version",
            version,
        )

        object.__setattr__(
            self,
            "metadata",
            metadata,
        )
```