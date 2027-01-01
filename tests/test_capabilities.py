
"""
Tests for SourceKernel capability declarations.
"""

import pytest

from source_kernel.capabilities import (
    Capability,
    CapabilitySet,
)


class TestCapability:
    """Tests for capability enumeration."""

    def test_capability_values_are_strings(self):
        for capability in Capability:
            assert isinstance(capability.value, str)

    def test_capability_values_are_unique(self):
        values = [
            capability.value
            for capability in Capability
        ]

        assert len(values) == len(set(values))

    def test_capability_declaration_order_is_stable(self):
        assert list(Capability) == [
            Capability.DESCRIBE,
            Capability.DISCOVER,
            Capability.INSPECT,
            Capability.READ,
            Capability.QUERY,
            Capability.STREAM,
            Capability.SUBSCRIBE,
            Capability.SNAPSHOT,
            Capability.READ_METADATA,
        ]


class TestCapabilitySet:
    """Tests for CapabilitySet behavior."""

    def test_empty_capability_set_is_valid(self):
        capabilities = CapabilitySet()

        assert capabilities.supported == ()
        assert len(capabilities.supported) == 0
        assert len(capabilities) == 0
        assert tuple(capabilities) == ()

    def test_single_capability(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert capabilities.supported == (
            Capability.READ,
        )

    def test_multiple_capabilities(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
                Capability.DISCOVER,
            )
        )

        assert capabilities.supported == (
            Capability.DISCOVER,
            Capability.READ,
            Capability.QUERY,
        )

    def test_capabilities_are_normalized(self):
        capabilities = CapabilitySet(
            (
                Capability.QUERY,
                Capability.READ,
                Capability.DISCOVER,
            )
        )

        expected = tuple(
            capability
            for capability in Capability
            if capability in {
                Capability.QUERY,
                Capability.READ,
                Capability.DISCOVER,
            }
        )

        assert capabilities.supported == expected

    def test_duplicate_capabilities_are_removed(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
                Capability.READ,
                Capability.READ,
            )
        )

        assert capabilities.supported == (
            Capability.READ,
            Capability.QUERY,
        )

    def test_input_order_does_not_change_normalized_result(self):
        first = CapabilitySet(
            (
                Capability.QUERY,
                Capability.READ,
                Capability.DISCOVER,
            )
        )

        second = CapabilitySet(
            (
                Capability.DISCOVER,
                Capability.QUERY,
                Capability.READ,
            )
        )

        assert first == second

    def test_string_input_is_rejected(self):
        with pytest.raises(TypeError):
            CapabilitySet("read")

    def test_bytes_input_is_rejected(self):
        with pytest.raises(TypeError):
            CapabilitySet(b"read")

    def test_non_iterable_input_is_rejected(self):
        with pytest.raises(TypeError):
            CapabilitySet(None)

    def test_invalid_capability_is_rejected(self):
        with pytest.raises(TypeError):
            CapabilitySet(
                ("read",)
            )

    def test_mixed_valid_and_invalid_capabilities_are_rejected(self):
        with pytest.raises(TypeError):
            CapabilitySet(
                (
                    Capability.READ,
                    "query",
                )
            )

    def test_generator_input_is_supported(self):
        capabilities = CapabilitySet(
            capability
            for capability in (
                Capability.QUERY,
                Capability.READ,
                Capability.DISCOVER,
            )
        )

        assert capabilities.supported == (
            Capability.DISCOVER,
            Capability.READ,
            Capability.QUERY,
        )

    def test_capability_set_is_immutable(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        with pytest.raises(AttributeError):
            capabilities.supported = (
                Capability.QUERY,
            )

    def test_supports_declared_capability(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert capabilities.supports(
            Capability.READ
        )

    def test_supports_undeclared_capability(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert not capabilities.supports(
            Capability.STREAM
        )

    def test_supports_rejects_invalid_argument(self):
        capabilities = CapabilitySet()

        with pytest.raises(TypeError):
            capabilities.supports("read")

    def test_supports_all(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
                Capability.DISCOVER,
            )
        )

        assert capabilities.supports_all(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

    def test_supports_all_returns_false_when_missing(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert not capabilities.supports_all(
            (
                Capability.READ,
                Capability.STREAM,
            )
        )

    def test_supports_all_empty_request(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert capabilities.supports_all(())

    def test_supports_all_rejects_invalid_capabilities(self):
        capabilities = CapabilitySet()

        with pytest.raises(TypeError):
            capabilities.supports_all(
                ("read",)
            )

    def test_supports_any(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert capabilities.supports_any(
            (
                Capability.STREAM,
                Capability.READ,
            )
        )

    def test_supports_any_returns_false_when_none_match(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert not capabilities.supports_any(
            (
                Capability.STREAM,
                Capability.SUBSCRIBE,
            )
        )

    def test_supports_any_empty_request(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert not capabilities.supports_any(())

    def test_supports_any_rejects_invalid_capabilities(self):
        capabilities = CapabilitySet()

        with pytest.raises(TypeError):
            capabilities.supports_any(
                ("read",)
            )

    def test_missing_capabilities(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        missing = capabilities.missing(
            (
                Capability.READ,
                Capability.QUERY,
                Capability.STREAM,
            )
        )

        assert missing == (
            Capability.QUERY,
            Capability.STREAM,
        )

    def test_missing_preserves_canonical_order(self):
        capabilities = CapabilitySet()

        missing = capabilities.missing(
            (
                Capability.SUBSCRIBE,
                Capability.READ,
                Capability.DISCOVER,
            )
        )

        assert missing == (
            Capability.DISCOVER,
            Capability.READ,
            Capability.SUBSCRIBE,
        )

    def test_missing_empty_request(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert capabilities.missing(()) == ()

    def test_missing_rejects_invalid_capabilities(self):
        capabilities = CapabilitySet()

        with pytest.raises(TypeError):
            capabilities.missing(
                ("read",)
            )

    def test_membership_contains_declared_capability(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert Capability.READ in capabilities

    def test_membership_excludes_undeclared_capability(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert Capability.STREAM not in capabilities

    def test_membership_returns_false_for_invalid_object(self):
        capabilities = CapabilitySet(
            (Capability.READ,)
        )

        assert "read" not in capabilities
        assert None not in capabilities

    def test_iteration_preserves_canonical_order(self):
        capabilities = CapabilitySet(
            (
                Capability.QUERY,
                Capability.READ_METADATA,
                Capability.DISCOVER,
            )
        )

        assert tuple(capabilities) == (
            Capability.DISCOVER,
            Capability.QUERY,
            Capability.READ_METADATA,
        )

    def test_iteration_returns_capability_values(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert all(
            isinstance(capability, Capability)
            for capability in capabilities
        )

    def test_length_returns_number_of_capabilities(self):
        capabilities = CapabilitySet(
            (
                Capability.READ,
                Capability.QUERY,
                Capability.READ,
                Capability.DISCOVER,
            )
        )

        assert len(capabilities) == 3

    def test_capability_set_equality(self):
        first = CapabilitySet(
            (Capability.READ, Capability.QUERY)
        )

        second = CapabilitySet(
            (Capability.READ, Capability.QUERY)
        )

        assert first == second

    def test_capability_set_hashability(self):
        first = CapabilitySet(
            (Capability.READ,)
        )

        second = CapabilitySet(
            (Capability.READ,)
        )

        assert hash(first) == hash(second)

    def test_equal_capability_sets_work_as_dictionary_keys(self):
        first = CapabilitySet(
            (Capability.READ,)
        )

        second = CapabilitySet(
            (Capability.READ,)
        )

        declarations = {
            first: "adapter",
        }

        assert declarations[second] == "adapter"
