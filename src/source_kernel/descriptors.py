```python
"""
Structural data descriptors for SourceKernel.

Descriptors describe the observable structure of data without
assigning domain meaning or performing semantic interpretation.

Provider-declared types are retained separately from the
kernel's limited structural classifications.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .primitives import (
    DataType,
    ValueType,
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


def _normalize_characteristics(
    values: object,
) -> tuple[str, ...]:
    """Validate and deterministically normalize characteristics."""

    if isinstance(values, (str, bytes)):
        raise TypeError(
            "Characteristics must be a collection of strings."
        )

    if isinstance(values, Mapping):
        raise TypeError(
            "Characteristics must not be a mapping."
        )

    try:
        items = tuple(values)
    except TypeError as error:
        raise TypeError(
            "Characteristics must be iterable."
        ) from error

    normalized: set[str] = set()

    for item in items:
        characteristic = require_identifier(
            item,
            "characteristic",
        )

        normalized.add(characteristic)

    return tuple(sorted(normalized))


@dataclass(frozen=True, slots=True)
class FieldDescriptor:
    """
    Describe one named field in a data structure.

    name:
        Field identity within its containing structure.

    value_type:
        Provider-neutral classification of the field value.

    source_type:
        Optional type declaration supplied by the provider.

    nullable:
        Optional provider-reported nullability.

    metadata:
        Optional structural metadata supplied by the provider.
    """

    name: str
    value_type: ValueType = ValueType.UNKNOWN
    source_type: str | None = None
    nullable: bool | None = None
    metadata: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        require_identifier(self.name, "field name")

        if not isinstance(self.value_type, ValueType):
            raise TypeError(
                "Field value_type must be a ValueType."
            )

        source_type = _optional_string(
            self.source_type,
            "source type",
        )

        if self.nullable is not None:
            if not isinstance(self.nullable, bool):
                raise TypeError(
                    "Field nullable must be a boolean or None."
                )

        metadata = self.metadata

        if metadata is not None:
            if not isinstance(metadata, Mapping):
                raise TypeError(
                    "Field metadata must be a mapping or None."
                )

            metadata = freeze_json(metadata)

        object.__setattr__(
            self,
            "source_type",
            source_type,
        )

        object.__setattr__(
            self,
            "metadata",
            metadata,
        )


@dataclass(frozen=True, slots=True)
class DataDescriptor:
    """
    Describe the structural characteristics of available data.

    primary_type:
        The primary structural category.

    characteristics:
        Additional structural characteristics, such as temporal,
        ordered, sparse, or nested.

    fields:
        Ordered field descriptors when the structure exposes
        named fields.

    source_type:
        Optional provider-declared resource or data type.

    element_type:
        Optional neutral value classification for collection
        elements.

    metadata:
        Optional provider-supplied structural metadata.

    No domain-level meaning is inferred.
    """

    primary_type: DataType
    characteristics: tuple[str, ...] = ()
    fields: tuple[FieldDescriptor, ...] = ()
    source_type: str | None = None
    element_type: ValueType | None = None
    metadata: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.primary_type, DataType):
            raise TypeError(
                "primary_type must be a DataType."
            )

        characteristics = _normalize_characteristics(
            self.characteristics
        )

        if isinstance(self.fields, (str, bytes)):
            raise TypeError(
                "Fields must be a collection of FieldDescriptor instances."
            )

        try:
            fields = tuple(self.fields)
        except TypeError as error:
            raise TypeError(
                "Fields must be iterable."
            ) from error

        if any(
            not isinstance(field, FieldDescriptor)
            for field in fields
        ):
            raise TypeError(
                "Every field must be a FieldDescriptor."
            )

        field_names = tuple(
            field.name
            for field in fields
        )

        if len(set(field_names)) != len(field_names):
            raise ValueError(
                "Field names must be unique within a descriptor."
            )

        source_type = _optional_string(
            self.source_type,
            "source type",
        )

        if self.element_type is not None:
            if not isinstance(self.element_type, ValueType):
                raise TypeError(
                    "element_type must be a ValueType or None."
                )

        if (
            self.element_type is not None
            and self.primary_type is not DataType.COLLECTION
        ):
            raise ValueError(
                "element_type is only valid for collection data."
            )

        metadata = self.metadata

        if metadata is not None:
            if not isinstance(metadata, Mapping):
                raise TypeError(
                    "Descriptor metadata must be a mapping or None."
                )

            metadata = freeze_json(metadata)

        object.__setattr__(
            self,
            "characteristics",
            characteristics,
        )

        object.__setattr__(
            self,
            "fields",
            fields,
        )

        object.__setattr__(
            self,
            "source_type",
            source_type,
        )

        object.__setattr__(
            self,
            "metadata",
            metadata,
        )
```