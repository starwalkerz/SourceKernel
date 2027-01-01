
"""
Tests for the SourceKernel adapter registry.
"""

import pytest

from source_kernel.adapters import SourceAdapter
from source_kernel.capabilities import Capability, CapabilitySet
from source_kernel.registry import AdapterRegistry


class StaticAdapter(SourceAdapter):
    """Minimal adapter used for registry tests."""

    def __init__(
        self,
        identifier="test-source",
        capabilities=None,
    ):
        self._identifier = identifier
        self._capabilities = (
            capabilities
            if capabilities is not None
            else CapabilitySet((Capability.READ,))
        )
        self.acquisition_count = 0

    @property
    def identifier(self):
        return self._identifier

    @property
    def capabilities(self):
        return self._capabilities

    def _acquire(self, operation, request=None):
        self.acquisition_count += 1
        return ()


def make_adapter(
    identifier,
    *capabilities,
):
    """Create an adapter with the supplied capabilities."""

    return StaticAdapter(
        identifier=identifier,
        capabilities=CapabilitySet(
            capabilities or (Capability.READ,)
        ),
    )


class TestAdapterRegistration:
    """Tests for adapter registration."""

    def test_register_valid_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        assert len(registry) == 1
        assert registry.contains("source-a")

    def test_register_returns_none(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        result = registry.register(adapter)

        assert result is None

    def test_registered_adapter_is_retrievable(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        assert registry.get("source-a") is adapter

    def test_registered_adapter_is_preserved(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        assert registry.all() == (adapter,)

    def test_multiple_adapters_can_be_registered(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-b")
        third = make_adapter("source-c")

        registry.register(first)
        registry.register(second)
        registry.register(third)

        assert len(registry) == 3

        assert registry.contains("source-a")
        assert registry.contains("source-b")
        assert registry.contains("source-c")

    def test_duplicate_identifier_is_rejected(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-a")

        registry.register(first)

        with pytest.raises(ValueError):
            registry.register(second)

    def test_duplicate_registration_preserves_original_adapter(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-a")

        registry.register(first)

        with pytest.raises(ValueError):
            registry.register(second)

        assert registry.get("source-a") is first
        assert len(registry) == 1

    def test_non_adapter_registration_is_rejected(self):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.register(object())

    @pytest.mark.parametrize(
        "identifier",
        [
            "",
            " ",
            "   ",
        ],
    )
    def test_empty_adapter_identifier_is_rejected(self, identifier):
        registry = AdapterRegistry()
        adapter = make_adapter(identifier)

        with pytest.raises(ValueError):
            registry.register(adapter)

        assert len(registry) == 0

    def test_non_string_adapter_identifier_is_rejected(self):
        registry = AdapterRegistry()
        adapter = make_adapter(123)

        with pytest.raises(TypeError):
            registry.register(adapter)

        assert len(registry) == 0


class TestAdapterLookup:
    """Tests for adapter lookup and membership."""

    def test_get_returns_registered_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        assert registry.get("source-a") is adapter

    def test_get_unknown_identifier_raises_key_error(self):
        registry = AdapterRegistry()

        with pytest.raises(
            KeyError,
            match="No adapter registered",
        ):
            registry.get("unknown-source")

    def test_contains_registered_identifier(self):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        assert registry.contains("source-a")

    def test_contains_unregistered_identifier(self):
        registry = AdapterRegistry()

        assert not registry.contains("unknown-source")

    @pytest.mark.parametrize(
        "identifier",
        [
            "",
            " ",
            "   ",
        ],
    )
    def test_lookup_rejects_empty_identifier(self, identifier):
        registry = AdapterRegistry()

        with pytest.raises(ValueError):
            registry.get(identifier)

        with pytest.raises(ValueError):
            registry.contains(identifier)

    def test_lookup_rejects_non_string_identifier(self):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.get(123)

        with pytest.raises(TypeError):
            registry.contains(123)

    def test_membership_operator(self):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        assert "source-a" in registry
        assert "source-b" not in registry

    @pytest.mark.parametrize(
        "identifier",
        [
            None,
            123,
            b"source-a",
            ("source-a",),
        ],
    )
    def test_membership_operator_rejects_non_string_values(
        self,
        identifier,
    ):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        assert identifier not in registry


class TestCapabilitySelection:
    """Tests for capability-based adapter selection."""

    def test_find_all_matches_single_capability(self):
        registry = AdapterRegistry()

        read_adapter = make_adapter(
            "read-source",
            Capability.READ,
        )

        query_adapter = make_adapter(
            "query-source",
            Capability.QUERY,
        )

        registry.register(read_adapter)
        registry.register(query_adapter)

        results = registry.find_all((Capability.READ,))

        assert results == (read_adapter,)

    def test_find_all_matches_every_requested_capability(self):
        registry = AdapterRegistry()

        read_adapter = make_adapter(
            "read-source",
            Capability.READ,
        )

        multi_adapter = make_adapter(
            "multi-source",
            Capability.READ,
            Capability.QUERY,
        )

        registry.register(read_adapter)
        registry.register(multi_adapter)

        results = registry.find_all(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert results == (multi_adapter,)

    def test_find_all_rejects_partial_capability_matches(self):
        registry = AdapterRegistry()

        read_adapter = make_adapter(
            "read-source",
            Capability.READ,
        )

        query_adapter = make_adapter(
            "query-source",
            Capability.QUERY,
        )

        registry.register(read_adapter)
        registry.register(query_adapter)

        results = registry.find_all(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert results == ()

    def test_find_all_empty_request_matches_every_adapter(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a", Capability.READ)
        second = make_adapter("source-b", Capability.QUERY)
        third = make_adapter("source-c", Capability.DESCRIBE)

        registry.register(first)
        registry.register(second)
        registry.register(third)

        results = registry.find_all(())

        assert results == (
            first,
            second,
            third,
        )

    def test_find_any_matches_at_least_one_capability(self):
        registry = AdapterRegistry()

        read_adapter = make_adapter(
            "read-source",
            Capability.READ,
        )

        query_adapter = make_adapter(
            "query-source",
            Capability.QUERY,
        )

        describe_adapter = make_adapter(
            "describe-source",
            Capability.DESCRIBE,
        )

        registry.register(read_adapter)
        registry.register(query_adapter)
        registry.register(describe_adapter)

        results = registry.find_any(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert results == (
            read_adapter,
            query_adapter,
        )

    def test_find_any_matches_multi_capability_adapter_once(self):
        registry = AdapterRegistry()

        adapter = make_adapter(
            "multi-source",
            Capability.READ,
            Capability.QUERY,
        )

        registry.register(adapter)

        results = registry.find_any(
            (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert results == (adapter,)

    def test_find_any_empty_request_matches_no_adapters(self):
        registry = AdapterRegistry()

        registry.register(
            make_adapter("source-a", Capability.READ)
        )

        registry.register(
            make_adapter("source-b", Capability.QUERY)
        )

        assert registry.find_any(()) == ()

    def test_find_all_with_no_registered_adapters(self):
        registry = AdapterRegistry()

        assert registry.find_all((Capability.READ,)) == ()

    def test_find_any_with_no_registered_adapters(self):
        registry = AdapterRegistry()

        assert registry.find_any((Capability.READ,)) == ()

    def test_find_all_rejects_invalid_capability(self):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.find_all(("read",))

    def test_find_any_rejects_invalid_capability(self):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.find_any(("read",))

    def test_find_all_accepts_generator(self):
        registry = AdapterRegistry()

        adapter = make_adapter(
            "read-query-source",
            Capability.READ,
            Capability.QUERY,
        )

        registry.register(adapter)

        requested = (
            capability
            for capability in (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert registry.find_all(requested) == (adapter,)

    def test_find_any_accepts_generator(self):
        registry = AdapterRegistry()

        adapter = make_adapter(
            "read-source",
            Capability.READ,
        )

        registry.register(adapter)

        requested = (
            capability
            for capability in (
                Capability.READ,
                Capability.QUERY,
            )
        )

        assert registry.find_any(requested) == (adapter,)

    @pytest.mark.parametrize(
        "capabilities",
        [
            "read",
            b"read",
            None,
            123,
        ],
    )
    def test_find_all_rejects_invalid_capability_collections(
        self,
        capabilities,
    ):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.find_all(capabilities)

    @pytest.mark.parametrize(
        "capabilities",
        [
            "read",
            b"read",
            None,
            123,
        ],
    )
    def test_find_any_rejects_invalid_capability_collections(
        self,
        capabilities,
    ):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.find_any(capabilities)


class TestRegistryOrdering:
    """Tests for deterministic adapter ordering."""

    def test_all_uses_lexicographic_identifier_order(self):
        registry = AdapterRegistry()

        source_c = make_adapter("source-c")
        source_a = make_adapter("source-a")
        source_b = make_adapter("source-b")

        registry.register(source_c)
        registry.register(source_a)
        registry.register(source_b)

        assert registry.all() == (
            source_a,
            source_b,
            source_c,
        )

    def test_iteration_uses_lexicographic_identifier_order(self):
        registry = AdapterRegistry()

        source_c = make_adapter("source-c")
        source_a = make_adapter("source-a")
        source_b = make_adapter("source-b")

        registry.register(source_c)
        registry.register(source_a)
        registry.register(source_b)

        assert tuple(registry) == (
            source_a,
            source_b,
            source_c,
        )

    def test_find_all_uses_lexicographic_identifier_order(self):
        registry = AdapterRegistry()

        source_c = make_adapter(
            "source-c",
            Capability.READ,
        )

        source_a = make_adapter(
            "source-a",
            Capability.READ,
        )

        source_b = make_adapter(
            "source-b",
            Capability.READ,
        )

        registry.register(source_c)
        registry.register(source_a)
        registry.register(source_b)

        assert registry.find_all((Capability.READ,)) == (
            source_a,
            source_b,
            source_c,
        )

    def test_find_any_uses_lexicographic_identifier_order(self):
        registry = AdapterRegistry()

        source_c = make_adapter(
            "source-c",
            Capability.READ,
        )

        source_a = make_adapter(
            "source-a",
            Capability.QUERY,
        )

        source_b = make_adapter(
            "source-b",
            Capability.READ,
        )

        registry.register(source_c)
        registry.register(source_a)
        registry.register(source_b)

        assert registry.find_any(
            (
                Capability.READ,
                Capability.QUERY,
            )
        ) == (
            source_a,
            source_b,
            source_c,
        )

    def test_order_is_independent_of_registration_order(self):
        first_registry = AdapterRegistry()
        second_registry = AdapterRegistry()

        identifiers = (
            "source-c",
            "source-a",
            "source-b",
        )

        for identifier in identifiers:
            first_registry.register(make_adapter(identifier))

        for identifier in reversed(identifiers):
            second_registry.register(make_adapter(identifier))

        assert tuple(
            adapter.identifier
            for adapter in first_registry
        ) == tuple(
            adapter.identifier
            for adapter in second_registry
        )


class TestAdapterRemoval:
    """Tests for adapter removal."""

    def test_unregister_existing_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        result = registry.unregister("source-a")

        assert result is True
        assert len(registry) == 0

    def test_unregister_unknown_adapter(self):
        registry = AdapterRegistry()

        result = registry.unregister("unknown-source")

        assert result is False
        assert len(registry) == 0

    def test_unregistered_adapter_is_no_longer_retrievable(self):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        registry.unregister("source-a")

        with pytest.raises(KeyError):
            registry.get("source-a")

    def test_unregistered_adapter_is_no_longer_contained(self):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        registry.unregister("source-a")

        assert not registry.contains("source-a")
        assert "source-a" not in registry

    def test_unregister_preserves_other_adapters(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-b")
        third = make_adapter("source-c")

        registry.register(first)
        registry.register(second)
        registry.register(third)

        registry.unregister("source-b")

        assert registry.all() == (
            first,
            third,
        )

    def test_removed_identifier_can_be_registered_again(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-a")

        registry.register(first)
        registry.unregister("source-a")
        registry.register(second)

        assert registry.get("source-a") is second

    def test_unregister_rejects_empty_identifier(self):
        registry = AdapterRegistry()

        with pytest.raises(ValueError):
            registry.unregister("")

    def test_unregister_rejects_non_string_identifier(self):
        registry = AdapterRegistry()

        with pytest.raises(TypeError):
            registry.unregister(123)


class TestRegistryIteration:
    """Tests for registry enumeration and collection behavior."""

    def test_all_returns_tuple(self):
        registry = AdapterRegistry()
        registry.register(make_adapter("source-a"))

        assert isinstance(registry.all(), tuple)

    def test_all_returns_empty_tuple_for_empty_registry(self):
        registry = AdapterRegistry()

        assert registry.all() == ()

    def test_iteration_returns_adapter_objects(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        results = tuple(registry)

        assert len(results) == 1
        assert results[0] is adapter

    def test_length_tracks_registration(self):
        registry = AdapterRegistry()

        assert len(registry) == 0

        registry.register(make_adapter("source-a"))

        assert len(registry) == 1

        registry.register(make_adapter("source-b"))

        assert len(registry) == 2

    def test_length_tracks_removal(self):
        registry = AdapterRegistry()

        registry.register(make_adapter("source-a"))
        registry.register(make_adapter("source-b"))

        registry.unregister("source-a")

        assert len(registry) == 1

    def test_iteration_is_a_snapshot_of_current_registry(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-b")

        registry.register(first)

        iterator = iter(registry)

        registry.register(second)

        assert tuple(iterator) == (first,)
        assert tuple(registry) == (
            first,
            second,
        )

    def test_all_returns_independent_collection(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        registry.register(first)

        results = registry.all()

        registry.unregister("source-a")

        assert results == (first,)
        assert registry.all() == ()


class TestRegistryIsolation:
    """Tests for independent registry instances."""

    def test_registries_have_independent_collections(self):
        first_registry = AdapterRegistry()
        second_registry = AdapterRegistry()

        adapter = make_adapter("source-a")

        first_registry.register(adapter)

        assert first_registry.contains("source-a")
        assert not second_registry.contains("source-a")

    def test_unregister_does_not_affect_another_registry(self):
        first_registry = AdapterRegistry()
        second_registry = AdapterRegistry()

        adapter = make_adapter("source-a")

        first_registry.register(adapter)
        second_registry.register(adapter)

        first_registry.unregister("source-a")

        assert not first_registry.contains("source-a")
        assert second_registry.get("source-a") is adapter

    def test_same_identifier_can_exist_in_separate_registries(self):
        first_registry = AdapterRegistry()
        second_registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-a")

        first_registry.register(first)
        second_registry.register(second)

        assert first_registry.get("source-a") is first
        assert second_registry.get("source-a") is second


class TestRegistryExecutionBoundary:
    """Tests that registry operations do not execute adapters."""

    def test_registration_does_not_execute_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)

        assert adapter.acquisition_count == 0

    def test_lookup_does_not_execute_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)
        registry.get("source-a")

        assert adapter.acquisition_count == 0

    def test_enumeration_does_not_execute_adapters(self):
        registry = AdapterRegistry()

        first = make_adapter("source-a")
        second = make_adapter("source-b")

        registry.register(first)
        registry.register(second)

        registry.all()
        tuple(registry)

        assert first.acquisition_count == 0
        assert second.acquisition_count == 0

    def test_capability_selection_does_not_execute_adapters(self):
        registry = AdapterRegistry()

        first = make_adapter(
            "source-a",
            Capability.READ,
        )

        second = make_adapter(
            "source-b",
            Capability.READ,
            Capability.QUERY,
        )

        registry.register(first)
        registry.register(second)

        registry.find_all((Capability.READ,))
        registry.find_any((Capability.QUERY,))

        assert first.acquisition_count == 0
        assert second.acquisition_count == 0

    def test_removal_does_not_execute_adapter(self):
        registry = AdapterRegistry()
        adapter = make_adapter("source-a")

        registry.register(adapter)
        registry.unregister("source-a")

        assert adapter.acquisition_count == 0
