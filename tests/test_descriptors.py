```python
"""Tests for SourceKernel structural data descriptors."""

import unittest
from types import MappingProxyType

from source_kernel.descriptors import (
    DataDescriptor,
    FieldDescriptor,
)
from source_kernel.primitives import (
    DataType,
    ValueType,
)


class TestFieldDescriptor(unittest.TestCase):
    def test_creates_field_with_defaults(self):
        field = FieldDescriptor(name="identifier")

        self.assertEqual(field.name, "identifier")
        self.assertIs(field.value_type, ValueType.UNKNOWN)
        self.assertIsNone(field.source_type)
        self.assertIsNone(field.nullable)
        self.assertIsNone(field.metadata)

    def test_accepts_explicit_field_attributes(self):
        field = FieldDescriptor(
            name="created_at",
            value_type=ValueType.DATETIME,
            source_type="timestamp with time zone",
            nullable=False,
            metadata={"origin": "provider"},
        )

        self.assertEqual(field.name, "created_at")
        self.assertIs(field.value_type, ValueType.DATETIME)
        self.assertEqual(
            field.source_type,
            "timestamp with time zone",
        )
        self.assertIs(field.nullable, False)
        self.assertEqual(
            field.metadata["origin"],
            "provider",
        )

    def test_rejects_non_string_name(self):
        with self.assertRaises(TypeError):
            FieldDescriptor(name=123)

    def test_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            FieldDescriptor(name="")

    def test_rejects_whitespace_only_name(self):
        with self.assertRaises(ValueError):
            FieldDescriptor(name="   ")

    def test_preserves_name_exactly(self):
        field = FieldDescriptor(name="  field name  ")

        self.assertEqual(field.name, "  field name  ")

    def test_rejects_invalid_value_type(self):
        with self.assertRaises(TypeError):
            FieldDescriptor(
                name="identifier",
                value_type="integer",
            )

    def test_rejects_invalid_source_type(self):
        with self.assertRaises(TypeError):
            FieldDescriptor(
                name="identifier",
                source_type=123,
            )

    def test_rejects_empty_source_type(self):
        with self.assertRaises(ValueError):
            FieldDescriptor(
                name="identifier",
                source_type="",
            )

    def test_accepts_none_source_type(self):
        field = FieldDescriptor(
            name="identifier",
            source_type=None,
        )

        self.assertIsNone(field.source_type)

    def test_rejects_non_boolean_nullable_value(self):
        for value in (0, 1, "true", "false"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    FieldDescriptor(
                        name="identifier",
                        nullable=value,
                    )

    def test_accepts_boolean_nullable_values(self):
        self.assertIs(
            FieldDescriptor(
                name="required",
                nullable=False,
            ).nullable,
            False,
        )

        self.assertIs(
            FieldDescriptor(
                name="optional",
                nullable=True,
            ).nullable,
            True,
        )

    def test_rejects_non_mapping_metadata(self):
        with self.assertRaises(TypeError):
            FieldDescriptor(
                name="identifier",
                metadata=["invalid"],
            )

    def test_freezes_metadata(self):
        original = {
            "provider": "example",
            "details": {
                "declared": True,
            },
        }

        field = FieldDescriptor(
            name="identifier",
            metadata=original,
        )

        self.assertIsInstance(field.metadata, MappingProxyType)
        self.assertIsInstance(
            field.metadata["details"],
            MappingProxyType,
        )

        with self.assertRaises(TypeError):
            field.metadata["provider"] = "changed"

        with self.assertRaises(TypeError):
            field.metadata["details"]["declared"] = False

        self.assertEqual(original["provider"], "example")

    def test_rejects_unsupported_metadata_values(self):
        with self.assertRaises(TypeError):
            FieldDescriptor(
                name="identifier",
                metadata={"value": object()},
            )

    def test_field_descriptor_is_immutable(self):
        field = FieldDescriptor(name="identifier")

        with self.assertRaises(AttributeError):
            field.name = "changed"


class TestDataDescriptor(unittest.TestCase):
    def test_creates_descriptor_with_defaults(self):
        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
        )

        self.assertIs(descriptor.primary_type, DataType.RECORD)
        self.assertEqual(descriptor.characteristics, ())
        self.assertEqual(descriptor.fields, ())
        self.assertIsNone(descriptor.source_type)
        self.assertIsNone(descriptor.element_type)
        self.assertIsNone(descriptor.metadata)

    def test_accepts_explicit_attributes(self):
        fields = (
            FieldDescriptor(
                name="identifier",
                value_type=ValueType.INTEGER,
                nullable=False,
            ),
            FieldDescriptor(
                name="label",
                value_type=ValueType.STRING,
                nullable=True,
            ),
        )

        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            characteristics=("nested", "ordered"),
            fields=fields,
            source_type="provider-record",
            metadata={"provider": "example"},
        )

        self.assertIs(descriptor.primary_type, DataType.RECORD)
        self.assertEqual(
            descriptor.characteristics,
            ("nested", "ordered"),
        )
        self.assertEqual(descriptor.fields, fields)
        self.assertEqual(
            descriptor.source_type,
            "provider-record",
        )
        self.assertEqual(
            descriptor.metadata["provider"],
            "example",
        )

    def test_rejects_invalid_primary_type(self):
        with self.assertRaises(TypeError):
            DataDescriptor(primary_type="record")

    def test_normalizes_characteristics_deterministically(self):
        descriptor = DataDescriptor(
            primary_type=DataType.COLLECTION,
            characteristics=[
                "temporal",
                "ordered",
                "nested",
                "ordered",
            ],
        )

        self.assertEqual(
            descriptor.characteristics,
            ("nested", "ordered", "temporal"),
        )

    def test_deduplicates_characteristics(self):
        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            characteristics=("ordered", "ordered"),
        )

        self.assertEqual(
            descriptor.characteristics,
            ("ordered",),
        )

    def test_rejects_string_characteristics(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics="ordered",
            )

    def test_rejects_bytes_characteristics(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics=b"ordered",
            )

    def test_rejects_mapping_characteristics(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics={"ordered": True},
            )

    def test_rejects_non_iterable_characteristics(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics=123,
            )

    def test_rejects_empty_characteristic(self):
        with self.assertRaises(ValueError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics=("",),
            )

    def test_rejects_non_string_characteristics(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                characteristics=("ordered", 123),
            )

    def test_accepts_iterable_characteristics(self):
        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            characteristics=iter(("temporal", "ordered")),
        )

        self.assertEqual(
            descriptor.characteristics,
            ("ordered", "temporal"),
        )

    def test_rejects_string_fields(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                fields="identifier",
            )

    def test_rejects_bytes_fields(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                fields=b"identifier",
            )

    def test_rejects_non_iterable_fields(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                fields=123,
            )

    def test_rejects_invalid_field_entries(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                fields=("identifier",),
            )

    def test_rejects_duplicate_field_names(self):
        with self.assertRaises(ValueError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                fields=(
                    FieldDescriptor(name="identifier"),
                    FieldDescriptor(name="identifier"),
                ),
            )

    def test_preserves_field_order(self):
        fields = (
            FieldDescriptor(name="second"),
            FieldDescriptor(name="first"),
        )

        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            fields=fields,
        )

        self.assertEqual(
            tuple(field.name for field in descriptor.fields),
            ("second", "first"),
        )

    def test_accepts_iterable_fields(self):
        fields = (
            field
            for field in (
                FieldDescriptor(name="identifier"),
                FieldDescriptor(name="label"),
            )
        )

        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            fields=fields,
        )

        self.assertEqual(
            tuple(field.name for field in descriptor.fields),
            ("identifier", "label"),
        )

    def test_rejects_invalid_source_type(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                source_type=123,
            )

    def test_rejects_empty_source_type(self):
        with self.assertRaises(ValueError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                source_type="",
            )

    def test_rejects_invalid_element_type(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.COLLECTION,
                element_type="integer",
            )

    def test_accepts_element_type_for_collection(self):
        descriptor = DataDescriptor(
            primary_type=DataType.COLLECTION,
            element_type=ValueType.INTEGER,
        )

        self.assertIs(
            descriptor.element_type,
            ValueType.INTEGER,
        )

    def test_rejects_element_type_for_non_collection(self):
        for data_type in (
            DataType.SCALAR,
            DataType.RECORD,
            DataType.TABULAR,
            DataType.DOCUMENT,
            DataType.BINARY,
            DataType.UNKNOWN,
        ):
            with self.subTest(data_type=data_type):
                with self.assertRaises(ValueError):
                    DataDescriptor(
                        primary_type=data_type,
                        element_type=ValueType.STRING,
                    )

    def test_accepts_collection_without_element_type(self):
        descriptor = DataDescriptor(
            primary_type=DataType.COLLECTION,
        )

        self.assertIsNone(descriptor.element_type)

    def test_rejects_non_mapping_metadata(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                metadata=["invalid"],
            )

    def test_freezes_metadata(self):
        original = {
            "provider": "example",
            "structure": {
                "nested": True,
            },
        }

        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
            metadata=original,
        )

        self.assertIsInstance(
            descriptor.metadata,
            MappingProxyType,
        )

        self.assertIsInstance(
            descriptor.metadata["structure"],
            MappingProxyType,
        )

        with self.assertRaises(TypeError):
            descriptor.metadata["provider"] = "changed"

        self.assertEqual(original["provider"], "example")

    def test_rejects_unsupported_metadata_values(self):
        with self.assertRaises(TypeError):
            DataDescriptor(
                primary_type=DataType.RECORD,
                metadata={"value": object()},
            )

    def test_descriptor_is_immutable(self):
        descriptor = DataDescriptor(
            primary_type=DataType.RECORD,
        )

        with self.assertRaises(AttributeError):
            descriptor.primary_type = DataType.COLLECTION


if __name__ == "__main__":
    unittest.main()
```