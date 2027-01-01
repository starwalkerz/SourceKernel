```python
"""Tests for SourceKernel source identities and descriptors."""

import unittest
from types import MappingProxyType

from source_kernel.sources import (
    Source,
    SourceDescriptor,
)


class TestSource(unittest.TestCase):
    def test_creates_source_with_required_attributes(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
        )

        self.assertEqual(source.source_id, "source-1")
        self.assertEqual(source.provider, "example-provider")
        self.assertEqual(source.name, "Example Source")
        self.assertIsNone(source.endpoint)
        self.assertIsNone(source.description)
        self.assertIsNone(source.metadata)

    def test_accepts_optional_attributes(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            endpoint="https://example.com/api",
            description="External data source",
            metadata={"region": "eu"},
        )

        self.assertEqual(
            source.endpoint,
            "https://example.com/api",
        )
        self.assertEqual(
            source.description,
            "External data source",
        )
        self.assertEqual(
            source.metadata["region"],
            "eu",
        )

    def test_rejects_non_string_source_identity(self):
        with self.assertRaises(TypeError):
            Source(
                source_id=123,
                provider="example-provider",
                name="Example Source",
            )

    def test_rejects_empty_source_identity(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="",
                provider="example-provider",
                name="Example Source",
            )

    def test_rejects_whitespace_only_source_identity(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="   ",
                provider="example-provider",
                name="Example Source",
            )

    def test_rejects_non_string_provider(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider=123,
                name="Example Source",
            )

    def test_rejects_empty_provider(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="",
                name="Example Source",
            )

    def test_rejects_non_string_name(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name=123,
            )

    def test_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="",
            )

    def test_preserves_identity_values_exactly(self):
        source = Source(
            source_id=" source-1 ",
            provider=" example-provider ",
            name=" Example Source ",
        )

        self.assertEqual(source.source_id, " source-1 ")
        self.assertEqual(source.provider, " example-provider ")
        self.assertEqual(source.name, " Example Source ")

    def test_accepts_http_endpoint(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            endpoint="http://example.com/data",
        )

        self.assertEqual(
            source.endpoint,
            "http://example.com/data",
        )

    def test_accepts_https_endpoint_with_port(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            endpoint="https://example.com:8443/data",
        )

        self.assertEqual(
            source.endpoint,
            "https://example.com:8443/data",
        )

    def test_accepts_local_resource_scheme(self):
        source = Source(
            source_id="source-1",
            provider="local-provider",
            name="Local Source",
            endpoint="file:///var/data/source.json",
        )

        self.assertEqual(
            source.endpoint,
            "file:///var/data/source.json",
        )

    def test_accepts_relative_resource_identifier(self):
        source = Source(
            source_id="source-1",
            provider="local-provider",
            name="Local Source",
            endpoint="data/source.json",
        )

        self.assertEqual(
            source.endpoint,
            "data/source.json",
        )

    def test_accepts_none_endpoint(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            endpoint=None,
        )

        self.assertIsNone(source.endpoint)

    def test_rejects_empty_endpoint(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint="",
            )

    def test_rejects_non_string_endpoint(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint=123,
            )

    def test_rejects_http_endpoint_without_authority(self):
        invalid_endpoints = (
            "http:///data",
            "https:///data",
        )

        for endpoint in invalid_endpoints:
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ValueError):
                    Source(
                        source_id="source-1",
                        provider="example-provider",
                        name="Example Source",
                        endpoint=endpoint,
                    )

    def test_rejects_http_endpoint_without_hostname(self):
        invalid_endpoints = (
            "http://",
            "https://",
        )

        for endpoint in invalid_endpoints:
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ValueError):
                    Source(
                        source_id="source-1",
                        provider="example-provider",
                        name="Example Source",
                        endpoint=endpoint,
                    )

    def test_rejects_invalid_http_port(self):
        invalid_endpoints = (
            "http://example.com:invalid/data",
            "https://example.com:70000/data",
        )

        for endpoint in invalid_endpoints:
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ValueError):
                    Source(
                        source_id="source-1",
                        provider="example-provider",
                        name="Example Source",
                        endpoint=endpoint,
                    )

    def test_rejects_malformed_url(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint="https://[invalid",
            )

    def test_rejects_embedded_username(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint="https://user@example.com/data",
            )

    def test_rejects_embedded_password(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint="https://user:password@example.com/data",
            )

    def test_rejects_embedded_credentials_for_non_http_scheme(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                endpoint="custom://user:password@example.com/resource",
            )

    def test_rejects_non_string_description(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                description=123,
            )

    def test_rejects_empty_description(self):
        with self.assertRaises(ValueError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                description="",
            )

    def test_accepts_none_description(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            description=None,
        )

        self.assertIsNone(source.description)

    def test_rejects_non_mapping_metadata(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                metadata=["invalid"],
            )

    def test_freezes_metadata(self):
        original = {
            "region": "eu",
            "details": {
                "version": 1,
            },
        }

        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
            metadata=original,
        )

        self.assertIsInstance(source.metadata, MappingProxyType)
        self.assertIsInstance(
            source.metadata["details"],
            MappingProxyType,
        )

        with self.assertRaises(TypeError):
            source.metadata["region"] = "changed"

        with self.assertRaises(TypeError):
            source.metadata["details"]["version"] = 2

        self.assertEqual(original["region"], "eu")
        self.assertEqual(original["details"]["version"], 1)

    def test_rejects_unsupported_metadata_values(self):
        with self.assertRaises(TypeError):
            Source(
                source_id="source-1",
                provider="example-provider",
                name="Example Source",
                metadata={"value": object()},
            )

    def test_source_is_immutable(self):
        source = Source(
            source_id="source-1",
            provider="example-provider",
            name="Example Source",
        )

        with self.assertRaises(AttributeError):
            source.name = "Changed Source"


class TestSourceDescriptor(unittest.TestCase):
    def test_creates_descriptor_with_required_attribute(self):
        descriptor = SourceDescriptor(
            provider="example-provider",
        )

        self.assertEqual(
            descriptor.provider,
            "example-provider",
        )
        self.assertIsNone(descriptor.description)
        self.assertIsNone(descriptor.version)
        self.assertIsNone(descriptor.metadata)

    def test_accepts_optional_attributes(self):
        descriptor = SourceDescriptor(
            provider="example-provider",
            description="Example provider implementation",
            version="1.2.0",
            metadata={"protocol": "https"},
        )

        self.assertEqual(
            descriptor.description,
            "Example provider implementation",
        )
        self.assertEqual(descriptor.version, "1.2.0")
        self.assertEqual(
            descriptor.metadata["protocol"],
            "https",
        )

    def test_rejects_non_string_provider(self):
        with self.assertRaises(TypeError):
            SourceDescriptor(provider=123)

    def test_rejects_empty_provider(self):
        with self.assertRaises(ValueError):
            SourceDescriptor(provider="")

    def test_rejects_whitespace_only_provider(self):
        with self.assertRaises(ValueError):
            SourceDescriptor(provider="   ")

    def test_preserves_provider_exactly(self):
        descriptor = SourceDescriptor(
            provider=" example-provider ",
        )

        self.assertEqual(
            descriptor.provider,
            " example-provider ",
        )

    def test_rejects_non_string_description(self):
        with self.assertRaises(TypeError):
            SourceDescriptor(
                provider="example-provider",
                description=123,
            )

    def test_rejects_empty_description(self):
        with self.assertRaises(ValueError):
            SourceDescriptor(
                provider="example-provider",
                description="",
            )

    def test_accepts_none_description(self):
        descriptor = SourceDescriptor(
            provider="example-provider",
            description=None,
        )

        self.assertIsNone(descriptor.description)

    def test_rejects_non_string_version(self):
        with self.assertRaises(TypeError):
            SourceDescriptor(
                provider="example-provider",
                version=123,
            )

    def test_rejects_empty_version(self):
        with self.assertRaises(ValueError):
            SourceDescriptor(
                provider="example-provider",
                version="",
            )

    def test_accepts_none_version(self):
        descriptor = SourceDescriptor(
            provider="example-provider",
            version=None,
        )

        self.assertIsNone(descriptor.version)

    def test_rejects_non_mapping_metadata(self):
        with self.assertRaises(TypeError):
            SourceDescriptor(
                provider="example-provider",
                metadata=["invalid"],
            )

    def test_freezes_metadata(self):
        original = {
            "protocol": "https",
            "details": {
                "supported": True,
            },
        }

        descriptor = SourceDescriptor(
            provider="example-provider",
            metadata=original,
        )

        self.assertIsInstance(
            descriptor.metadata,
            MappingProxyType,
        )

        self.assertIsInstance(
            descriptor.metadata["details"],
            MappingProxyType,
        )

        with self.assertRaises(TypeError):
            descriptor.metadata["protocol"] = "changed"

        self.assertEqual(original["protocol"], "https")

    def test_rejects_unsupported_metadata_values(self):
        with self.assertRaises(TypeError):
            SourceDescriptor(
                provider="example-provider",
                metadata={"value": object()},
            )

    def test_descriptor_is_immutable(self):
        descriptor = SourceDescriptor(
            provider="example-provider",
        )

        with self.assertRaises(AttributeError):
            descriptor.provider = "changed-provider"


if __name__ == "__main__":
    unittest.main()
```