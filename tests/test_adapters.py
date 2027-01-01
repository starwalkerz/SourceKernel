
"""
Tests for SourceKernel source adapters.
"""

from datetime import datetime, timezone

import pytest

from source_kernel.adapters import SourceAdapter
from source_kernel.capabilities import Capability, CapabilitySet
from source_kernel.observations import (
    Observation,
    ObservationProvenance,
)


class StaticAdapter(SourceAdapter):
    """Minimal adapter returning a predefined collection of observations."""

    def __init__(
        self,
        identifier="test-source",
        capabilities=None,
        observations=None,
    ):
        super().__init__(
            identifier=identifier,
            capabilities=(
                capabilities
                if capabilities is not None
                else CapabilitySet((Capability.READ,))
            ),
        )

        self._observations = (
            observations
            if observations is not None
            else ()
        )

    def _acquire(self, operation, request=None):
        return iter(self._observations)


def make_observation(
    source="test-source",
    operation=Capability.READ,
    identifier="observation-001",
):
    return Observation(
        identifier=identifier,
        value={"result": "ok"},
        provenance=ObservationProvenance(
            source=source,
            operation=operation,
            retrieved_at=datetime(
                2027,
                1,
                1,
                tzinfo=timezone.utc,
            ),
        ),
    )


class TestSourceAdapterInterface:
    """Tests for the abstract adapter interface."""

    def test_source_adapter_is_abstract(self):
        with pytest.raises(TypeError):
            SourceAdapter(
                identifier="test-source",
                capabilities=CapabilitySet((Capability.READ,)),
            )

    def test_missing_acquisition_method_is_rejected(self):
        class IncompleteAdapter(SourceAdapter):
            pass

        with pytest.raises(TypeError):
            IncompleteAdapter(
                identifier="incomplete",
                capabilities=CapabilitySet((Capability.READ,)),
            )


class TestAdapterIdentity:
    """Tests for adapter identity validation."""

    def test_valid_identifier(self):
        adapter = StaticAdapter()

        assert adapter.identifier == "test-source"

    @pytest.mark.parametrize(
        "identifier",
        [
            "",
            " ",
            "   ",
        ],
    )
    def test_invalid_identifier_is_rejected(self, identifier):
        with pytest.raises(ValueError):
            StaticAdapter(identifier=identifier)

    def test_non_string_identifier_is_rejected(self):
        with pytest.raises(TypeError):
            StaticAdapter(identifier=123)

    def test_identifier_cannot_be_reassigned(self):
        adapter = StaticAdapter()

        with pytest.raises(AttributeError):
            adapter._identifier = "another-source"

    def test_identifier_property_is_read_only(self):
        adapter = StaticAdapter()

        with pytest.raises(AttributeError):
            adapter.identifier = "another-source"

    def test_identifier_remains_stable_after_acquisition(self):
        adapter = StaticAdapter()

        tuple(adapter.acquire(Capability.READ))

        assert adapter.identifier == "test-source"


class TestAdapterCapabilities:
    """Tests for declared adapter capabilities."""

    def test_valid_capability_declaration(self):
        adapter = StaticAdapter(
            capabilities=CapabilitySet(
                (
                    Capability.READ,
                    Capability.DESCRIBE,
                )
            )
        )

        assert adapter.capabilities.supports(Capability.READ)
        assert adapter.capabilities.supports(Capability.DESCRIBE)

    def test_capability_declaration_must_be_capability_set(self):
        with pytest.raises(TypeError):
            StaticAdapter(capabilities="read")

    def test_invalid_capability_declaration_is_rejected(self):
        with pytest.raises(TypeError):
            StaticAdapter(capabilities=("read",))

    def test_capabilities_cannot_be_reassigned(self):
        adapter = StaticAdapter()

        with pytest.raises(AttributeError):
            adapter._capabilities = CapabilitySet(
                (Capability.QUERY,)
            )

    def test_capabilities_property_is_read_only(self):
        adapter = StaticAdapter()

        with pytest.raises(AttributeError):
            adapter.capabilities = CapabilitySet(
                (Capability.QUERY,)
            )

    def test_capabilities_remain_stable_after_acquisition(self):
        adapter = StaticAdapter()

        tuple(adapter.acquire(Capability.READ))

        assert adapter.capabilities.supports(Capability.READ)
        assert not adapter.capabilities.supports(Capability.QUERY)

    def test_undeclared_operation_is_rejected(self):
        adapter = StaticAdapter(
            capabilities=CapabilitySet((Capability.READ,))
        )

        with pytest.raises(ValueError):
            adapter.acquire(Capability.QUERY)

    def test_invalid_operation_type_is_rejected(self):
        adapter = StaticAdapter()

        with pytest.raises(TypeError):
            adapter.acquire("read")

    def test_undeclared_operation_does_not_invoke_acquisition(self):
        class TrackingAdapter(StaticAdapter):
            def __init__(self):
                super().__init__()
                self.acquisition_called = False

            def _acquire(self, operation, request=None):
                self.acquisition_called = True
                return ()

        adapter = TrackingAdapter()

        with pytest.raises(ValueError):
            adapter.acquire(Capability.QUERY)

        assert adapter.acquisition_called is False

    def test_declared_operation_invokes_acquisition(self):
        class TrackingAdapter(StaticAdapter):
            def __init__(self):
                super().__init__()
                self.received_operation = None

            def _acquire(self, operation, request=None):
                self.received_operation = operation
                return ()

        adapter = TrackingAdapter()

        tuple(adapter.acquire(Capability.READ))

        assert adapter.received_operation is Capability.READ


class TestAdapterAcquisition:
    """Tests for acquisition behavior and result validation."""

    def test_valid_observation_is_returned(self):
        observation = make_observation()

        adapter = StaticAdapter(
            observations=(observation,)
        )

        results = tuple(adapter.acquire(Capability.READ))

        assert results == (observation,)

    def test_acquisition_returns_an_iterator(self):
        adapter = StaticAdapter(
            observations=(make_observation(),)
        )

        results = adapter.acquire(Capability.READ)

        assert iter(results) is results

    def test_empty_acquisition_is_valid(self):
        adapter = StaticAdapter()

        assert tuple(adapter.acquire(Capability.READ)) == ()

    def test_request_is_forwarded(self):
        class RequestAdapter(StaticAdapter):
            def __init__(self):
                super().__init__()
                self.received_request = None

            def _acquire(self, operation, request=None):
                self.received_request = request
                return ()

        adapter = RequestAdapter()
        request = {"query": "example"}

        tuple(adapter.acquire(Capability.READ, request=request))

        assert adapter.received_request is request

    def test_request_is_forwarded_without_modification(self):
        class RequestAdapter(StaticAdapter):
            def __init__(self):
                super().__init__()
                self.received_request = None

            def _acquire(self, operation, request=None):
                self.received_request = request
                return ()

        adapter = RequestAdapter()

        request = {
            "query": "example",
            "filters": ["first", "second"],
            "limit": 10,
        }

        tuple(adapter.acquire(Capability.READ, request=request))

        assert adapter.received_request == request
        assert adapter.received_request is request

    def test_observation_from_another_source_is_rejected(self):
        observation = make_observation(source="another-source")

        adapter = StaticAdapter(
            observations=(observation,)
        )

        with pytest.raises(ValueError):
            tuple(adapter.acquire(Capability.READ))

    def test_observation_from_another_operation_is_rejected(self):
        observation = make_observation(
            operation=Capability.QUERY
        )

        adapter = StaticAdapter(
            observations=(observation,)
        )

        with pytest.raises(ValueError):
            tuple(adapter.acquire(Capability.READ))

    @pytest.mark.parametrize(
        "invalid_result",
        [
            None,
            "invalid",
            b"invalid",
            123,
        ],
    )
    def test_non_iterable_or_string_result_is_rejected(
        self,
        invalid_result,
    ):
        class InvalidResultAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                return invalid_result

        adapter = InvalidResultAdapter()

        with pytest.raises(TypeError):
            adapter.acquire(Capability.READ)

    def test_invalid_result_is_rejected_before_iteration(self):
        class InvalidResultAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                return 123

        adapter = InvalidResultAdapter()

        with pytest.raises(TypeError):
            adapter.acquire(Capability.READ)

    def test_invalid_observation_item_is_rejected(self):
        class InvalidItemAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                return iter(("not-an-observation",))

        adapter = InvalidItemAdapter()

        with pytest.raises(TypeError):
            tuple(adapter.acquire(Capability.READ))

    def test_lazy_observation_validation(self):
        events = []

        class LazyAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                def generate():
                    events.append("first")
                    yield make_observation(
                        identifier="first"
                    )

                    events.append("second")
                    yield make_observation(
                        identifier="second"
                    )

                return generate()

        adapter = LazyAdapter()

        results = adapter.acquire(Capability.READ)

        assert events == []

        first = next(results)

        assert first.identifier == "first"
        assert events == ["first"]

        second = next(results)

        assert second.identifier == "second"
        assert events == ["first", "second"]

    def test_invalid_observation_is_rejected_lazily(self):
        events = []

        class LazyInvalidAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                def generate():
                    events.append("first")
                    yield make_observation(
                        identifier="first"
                    )

                    events.append("invalid")
                    yield "not-an-observation"

                    events.append("third")
                    yield make_observation(
                        identifier="third"
                    )

                return generate()

        adapter = LazyInvalidAdapter()
        results = adapter.acquire(Capability.READ)

        first = next(results)

        assert first.identifier == "first"
        assert events == ["first"]

        with pytest.raises(TypeError):
            next(results)

        assert events == ["first", "invalid"]

    def test_observation_from_another_source_is_rejected_lazily(self):
        events = []

        class LazySourceMismatchAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                def generate():
                    events.append("first")
                    yield make_observation(
                        identifier="first"
                    )

                    events.append("second")
                    yield make_observation(
                        source="another-source",
                        identifier="second",
                    )

                return generate()

        adapter = LazySourceMismatchAdapter()
        results = adapter.acquire(Capability.READ)

        first = next(results)

        assert first.identifier == "first"
        assert events == ["first"]

        with pytest.raises(ValueError):
            next(results)

        assert events == ["first", "second"]

    def test_generator_exception_propagates(self):
        class FailingAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                def generate():
                    yield make_observation()
                    raise RuntimeError("external source failed")

                return generate()

        adapter = FailingAdapter()
        results = adapter.acquire(Capability.READ)

        first = next(results)

        assert first.identifier == "observation-001"

        with pytest.raises(
            RuntimeError,
            match="external source failed",
        ):
            next(results)

    def test_generator_exception_preserves_exception_type(self):
        original_error = OSError("source unavailable")

        class FailingAdapter(StaticAdapter):
            def _acquire(self, operation, request=None):
                def generate():
                    raise original_error
                    yield

                return generate()

        adapter = FailingAdapter()
        results = adapter.acquire(Capability.READ)

        with pytest.raises(OSError) as captured:
            next(results)

        assert captured.value is original_error

    def test_describe_uses_describe_capability(self):
        class DescribeAdapter(StaticAdapter):
            def __init__(self):
                super().__init__(
                    capabilities=CapabilitySet(
                        (Capability.DESCRIBE,)
                    )
                )
                self.received_operation = None

            def _acquire(self, operation, request=None):
                self.received_operation = operation
                return ()

        adapter = DescribeAdapter()

        assert tuple(adapter.describe()) == ()
        assert adapter.received_operation is Capability.DESCRIBE

    def test_describe_requires_declared_capability(self):
        adapter = StaticAdapter(
            capabilities=CapabilitySet((Capability.READ,))
        )

        with pytest.raises(ValueError):
            tuple(adapter.describe())

    def test_describe_does_not_invoke_unsupported_acquisition(self):
        class TrackingAdapter(StaticAdapter):
            def __init__(self):
                super().__init__(
                    capabilities=CapabilitySet((Capability.READ,))
                )
                self.acquisition_called = False

            def _acquire(self, operation, request=None):
                self.acquisition_called = True
                return ()

        adapter = TrackingAdapter()

        with pytest.raises(ValueError):
            tuple(adapter.describe())

        assert adapter.acquisition_called is False
