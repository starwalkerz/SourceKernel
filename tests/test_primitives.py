```python
"""Tests for SourceKernel fundamental primitives."""

import math
import unittest
from types import MappingProxyType

from source_kernel.primitives import (
    DataType,
    ValueType,
    freeze_json,
    require_identifier,
    thaw_json,
)


class TestDataType(unittest.TestCase):
    def test_declared_values(self):
        self.assertEqual(DataType.SCALAR.value, "scalar")
        self.assertEqual(DataType.RECORD.value, "record")
        self.assertEqual(DataType.COLLECTION.value, "collection")
        self.assertEqual(DataType.TABULAR.value, "tabular")
        self.assertEqual(DataType.DOCUMENT.value, "document")
        self.assertEqual(DataType.BINARY.value, "binary")
        self.assertEqual(DataType.UNKNOWN.value, "unknown")


class TestValueType(unittest.TestCase):
    def test_declared_values(self):
        self.assertEqual(ValueType.NULL.value, "null")
        self.assertEqual(ValueType.BOOLEAN.value, "boolean")
        self.assertEqual(ValueType.INTEGER.value, "integer")
        self.assertEqual(ValueType.DECIMAL.value, "decimal")
        self.assertEqual(ValueType.STRING.value, "string")
        self.assertEqual(ValueType.DATE.value, "date")
        self.assertEqual(ValueType.TIME.value, "time")
        self.assertEqual(ValueType.DATETIME.value, "datetime")
        self.assertEqual(ValueType.BINARY.value, "binary")
        self.assertEqual(ValueType.RECORD.value, "record")
        self.assertEqual(ValueType.COLLECTION.value, "collection")
        self.assertEqual(ValueType.UNKNOWN.value, "unknown")


class TestRequireIdentifier(unittest.TestCase):
    def test_accepts_non_empty_string(self):
        self.assertEqual(
            require_identifier("source-1"),
            "source-1",
        )

    def test_preserves_whitespace(self):
        self.assertEqual(
            require_identifier("  source-1  "),
            "  source-1  ",
        )

    def test_rejects_empty_string(self):
        with self.assertRaises(ValueError):
            require_identifier("")

    def test_rejects_whitespace_only_string(self):
        with self.assertRaises(ValueError):
            require_identifier(" \t\n ")

    def test_rejects_non_string_values(self):
        for value in (None, 1, 1.5, True, b"source"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    require_identifier(value)

    def test_uses_supplied_field_name_in_error(self):
        with self.assertRaisesRegex(TypeError, "provider"):
            require_identifier(123, "provider")

        with self.assertRaisesRegex(ValueError, "provider"):
            require_identifier("", "provider")


class TestFreezeJson(unittest.TestCase):
    def test_freezes_json_scalars(self):
        values = (
            None,
            True,
            False,
            0,
            42,
            -12,
            1.25,
            "value",
            "",
        )

        for value in values:
            with self.subTest(value=value):
                self.assertEqual(freeze_json(value), value)

    def test_freezes_nested_mappings(self):
        original = {
            "name": "source",
            "details": {
                "enabled": True,
                "count": 3,
            },
        }

        frozen = freeze_json(original)

        self.assertIsInstance(frozen, MappingProxyType)
        self.assertIsInstance(frozen["details"], MappingProxyType)
        self.assertEqual(frozen["name"], "source")
        self.assertEqual(frozen["details"]["enabled"], True)
        self.assertEqual(frozen["details"]["count"], 3)

    def test_frozen_mappings_are_read_only(self):
        frozen = freeze_json({"name": "source"})

        with self.assertRaises(TypeError):
            frozen["name"] = "changed"

    def test_freezes_lists_as_tuples(self):
        frozen = freeze_json([1, "two", True])

        self.assertEqual(frozen, (1, "two", True))
        self.assertIsInstance(frozen, tuple)

    def test_freezes_nested_sequences(self):
        frozen = freeze_json([
            1,
            [2, 3],
            {"value": [4, 5]},
        ])

        self.assertEqual(
            frozen,
            (
                1,
                (2, 3),
                MappingProxyType({"value": (4, 5)}),
            ),
        )

        self.assertIsInstance(frozen[1], tuple)
        self.assertIsInstance(frozen[2], MappingProxyType)
        self.assertIsInstance(frozen[2]["value"], tuple)

    def test_rejects_non_string_mapping_keys(self):
        with self.assertRaises(TypeError):
            freeze_json({1: "value"})

    def test_rejects_nested_non_string_mapping_keys(self):
        with self.assertRaises(TypeError):
            freeze_json({
                "nested": {
                    1: "value",
                },
            })

    def test_rejects_non_finite_floats(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    freeze_json(value)

    def test_rejects_nested_non_finite_floats(self):
        with self.assertRaises(ValueError):
            freeze_json({
                "values": [1.0, math.nan],
            })

    def test_rejects_unsupported_objects(self):
        for value in (set(), object(), b"binary"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    freeze_json(value)

    def test_rejects_unsupported_nested_objects(self):
        with self.assertRaises(TypeError):
            freeze_json({
                "value": object(),
            })

    def test_does_not_modify_original_mapping(self):
        original = {
            "values": [1, 2, 3],
        }

        freeze_json(original)

        self.assertEqual(
            original,
            {"values": [1, 2, 3]},
        )

        self.assertIsInstance(original["values"], list)


class TestThawJson(unittest.TestCase):
    def test_thaws_mapping_proxy_to_dictionary(self):
        frozen = freeze_json({
            "name": "source",
            "enabled": True,
        })

        thawed = thaw_json(frozen)

        self.assertEqual(
            thawed,
            {
                "name": "source",
                "enabled": True,
            },
        )

        self.assertIsInstance(thawed, dict)

    def test_thaws_tuples_to_lists(self):
        frozen = freeze_json((1, 2, 3))

        thawed = thaw_json(frozen)

        self.assertEqual(thawed, [1, 2, 3])
        self.assertIsInstance(thawed, list)

    def test_thaws_nested_structures(self):
        frozen = freeze_json({
            "items": (
                {"value": 1},
                {"value": 2},
            ),
        })

        thawed = thaw_json(frozen)

        self.assertEqual(
            thawed,
            {
                "items": [
                    {"value": 1},
                    {"value": 2},
                ],
            },
        )

        self.assertIsInstance(thawed["items"], list)
        self.assertIsInstance(thawed["items"][0], dict)

    def test_thaws_scalars_without_changing_values(self):
        values = (
            None,
            True,
            42,
            1.5,
            "value",
        )

        for value in values:
            with self.subTest(value=value):
                self.assertEqual(thaw_json(value), value)

    def test_rejects_unsupported_objects(self):
        with self.assertRaises(TypeError):
            thaw_json(set())


if __name__ == "__main__":
    unittest.main()
```