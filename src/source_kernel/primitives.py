```python
"""
Fundamental primitives for SourceKernel.

This module defines the provider-neutral structural vocabulary
and immutable JSON-compatible data handling.

It contains no source adapters, external dependencies, or
provider-specific assumptions.
"""

from __future__ import annotations

import math

from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType
from typing import Any, TypeAlias


JSONScalar: TypeAlias = None | bool | int | float | str

JSONValue: TypeAlias = (
    JSONScalar
    | tuple["JSONValue", ...]
    | Mapping[str, "JSONValue"]
)


class DataType(str, Enum):
    """Primary structural categories of data."""

    SCALAR = "scalar"
    RECORD = "record"
    COLLECTION = "collection"
    TABULAR = "tabular"
    DOCUMENT = "document"
    BINARY = "binary"
    UNKNOWN = "unknown"


class ValueType(str, Enum):
    """Provider-neutral types for individual values."""

    NULL = "null"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    DECIMAL = "decimal"
    STRING = "string"
    DATE = "date"
    TIME = "time"
    DATETIME = "datetime"
    BINARY = "binary"
    RECORD = "record"
    COLLECTION = "collection"
    UNKNOWN = "unknown"


def require_identifier(
    value: object,
    field_name: str = "identity",
) -> str:
    """
    Validate a non-empty string identity.

    Identity values are preserved exactly. Whitespace is not
    removed or normalized.
    """

    if not isinstance(value, str):
        raise TypeError(
            f"{field_name} must be a string."
        )

    if not value.strip():
        raise ValueError(
            f"{field_name} cannot be empty."
        )

    return value


def freeze_json(value: object) -> JSONValue:
    """
    Recursively freeze JSON-compatible data.

    Mappings become read-only mapping proxies.
    Lists and tuples become tuples.

    Mapping keys must be strings. Floating-point values must
    be finite.

    Unsupported Python objects are rejected.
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
                "Non-finite floating-point values are not supported."
            )

        return value

    if isinstance(value, str):
        return value

    if isinstance(value, Mapping):
        frozen: dict[str, JSONValue] = {}

        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    "JSON mapping keys must be strings."
                )

            frozen[key] = freeze_json(item)

        return MappingProxyType(frozen)

    if isinstance(value, (list, tuple)):
        return tuple(
            freeze_json(item)
            for item in value
        )

    raise TypeError(
        f"Unsupported data type: {type(value).__name__}."
    )


def thaw_json(value: object) -> Any:
    """
    Convert immutable JSON-compatible data into ordinary
    dictionaries and lists.

    The original value is not modified.
    """

    if isinstance(value, Mapping):
        return {
            key: thaw_json(item)
            for key, item in value.items()
        }

    if isinstance(value, tuple):
        return [
            thaw_json(item)
            for item in value
        ]

    if (
        value is None
        or isinstance(value, (bool, int, float, str))
    ):
        return value

    raise TypeError(
        f"Unsupported data type: {type(value).__name__}."
    )
```