
"""
Tests for SourceKernel structural validation.

These tests verify:

    - ValidationIssue and ValidationResult contracts.
    - Adapter declaration validation.
    - Adapter property-access failures.
    - Observation identity validation.
    - Provenance structure and consistency.
    - Timestamp validation.
    - Adapter capability consistency.
    - Collection identifier uniqueness.
    - Parent reference resolution.
    - Duplicate parent detection.
    - Self-reference detection.
    - Provenance cycle detection.
    - Deterministic cycle reporting.
    - Non-mutation of supplied records.

Validation must remain deterministic, provider-neutral,
and independent of external source access.

Validation does not establish factual accuracy or truth.
"""

from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from sourcekernel.adapters import SourceAdapter
from sourcekernel.capabilities import Capability, CapabilitySet
from sourcekernel.observations import (
    Observation,
    ObservationProvenance,
)
from sourcekernel.validation import (
    ValidationIssue,
    ValidationResult,
    validate_adapter,
    validate_observation,
    validate_observations,
)


# ---------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------


class ConcreteAdapter(SourceAdapter):
    """Minimal concrete adapter for validation tests."""

    def _acquire(
        self,
        operation,
        request=None,
    ):
        return iter(())


def make_adapter(
    identifier="test-source",
    capabilities=None,
):
    """Create a valid adapter declaration."""

    if capabilities is None:
        capabilities = CapabilitySet(
            (
                Capability.DESCRIBE,
                Capability.READ,
                Capability.QUERY,
            )
        )

    return ConcreteAdapter(
        identifier=identifier,
        capabilities=capabilities,
    )


def make_provenance(
    source="test-source",
    operation=Capability.READ,
    retrieved_at=None,
    request=None,
    parents=(),
    context=None,
):
    """Create valid observation provenance."""

    if retrieved_at is None:
        retrieved_at = datetime(
            2027,
            1,
            1,
            12,
            0,
            tzinfo=timezone.utc,
        )

    return ObservationProvenance(
        source=source,
        operation=operation,
        retrieved_at=retrieved_at,
        request=request,
        parents=parents,
        context=context,
    )


def make_observation(
    identifier="observation-001",
    value=None,
    provenance=None,
):
    """Create a valid observation."""

    if provenance is None:
        provenance = make_provenance()

    return Observation(
        identifier=identifier,
        value=value,
        provenance=provenance,
    )


def issue_codes(result):
    """Return issue codes without changing their order."""

    return tuple(
        issue.code
        for issue in result.issues
    )


def has_issue(result, code):
    """Check whether a validation result contains an issue."""

    return any(
        issue.code == code
        for issue in result.issues
    )


# ---------------------------------------------------------------------
# ValidationIssue
# ---------------------------------------------------------------------


def test_validation_issue_fields():
    """Validation issues retain their declared fields."""

    issue = ValidationIssue(
        code="observation.identifier.invalid",
        message="Observation identifier must be a string.",
        subject="observation-001",
    )

    assert issue.code == "observation.identifier.invalid"

    assert issue.message == (
        "Observation identifier must be a string."
    )

    assert issue.subject == "observation-001"


def test_validation_issue_optional_subject():
    """Validation issue subjects are optional."""

    issue = ValidationIssue(
        code="adapter.identifier.invalid",
        message="Invalid identifier.",
    )

    assert issue.subject is None


def test_validation_issue_is_immutable():
    """Validation issues cannot be modified after construction."""

    issue = ValidationIssue(
        code="test.invalid",
        message="Invalid.",
    )

    with pytest.raises(AttributeError):
        issue.code = "test.changed"


# ---------------------------------------------------------------------
# ValidationResult
# ---------------------------------------------------------------------


def test_validation_result_defaults_to_valid():
    """An empty validation result represents success."""

    result = ValidationResult()

    assert result.valid is True
    assert result.errors == ()
    assert result.issues == ()


def test_validation_result_with_issues_is_invalid():
    """A result containing issues is invalid."""

    issue = ValidationIssue(
        code="observation.identifier.empty",
        message="Identifier is empty.",
    )

    result = ValidationResult(
        issues=(issue,)
    )

    assert result.valid is False
    assert result.errors == (issue,)
    assert result.issues == (issue,)


def test_validation_result_preserves_issue_order():
    """Issue ordering is preserved."""

    first = ValidationIssue(
        code="first",
        message="First issue.",
    )

    second = ValidationIssue(
        code="second",
        message="Second issue.",
    )

    result = ValidationResult(
        issues=(first, second)
    )

    assert result.issues == (
        first,
        second,
    )


# ---------------------------------------------------------------------
# Adapter validation
# ---------------------------------------------------------------------


def test_validate_adapter_accepts_valid_adapter():
    """A valid adapter declaration passes validation."""

    result = validate_adapter(
        make_adapter()
    )

    assert result.valid is True
    assert result.issues == ()


def test_validate_adapter_accepts_canonical_capabilities():
    """Canonical capability declarations remain valid."""

    adapter = make_adapter(
        capabilities=CapabilitySet(
            (
                Capability.READ,
                Capability.DESCRIBE,
                Capability.QUERY,
            )
        )
    )

    result = validate_adapter(adapter)

    assert result.valid is True


def test_validate_adapter_rejects_invalid_argument():
    """The adapter argument must be a SourceAdapter."""

    with pytest.raises(
        TypeError,
        match="adapter must be a SourceAdapter",
    ):
        validate_adapter(object())


def test_validate_adapter_rejects_empty_identifier():
    """An empty adapter identifier is invalid."""

    class EmptyIdentifierAdapter(ConcreteAdapter):

        @property
        def identifier(self):
            return "   "

    adapter = EmptyIdentifierAdapter(
        identifier="temporary",
        capabilities=CapabilitySet(
            (Capability.READ,)
        ),
    )

    result = validate_adapter(adapter)

    assert result.valid is False

    assert has_issue(
        result,
        "adapter.identifier.empty",
    )


def test_validate_adapter_rejects_non_string_identifier():
    """A non-string adapter identifier is invalid."""

    class InvalidIdentifierAdapter(ConcreteAdapter):

        @property
        def identifier(self):
            return 42

    adapter = InvalidIdentifierAdapter(
        identifier="temporary",
        capabilities=CapabilitySet(
            (Capability.READ,)
        ),
    )

    result = validate_adapter(adapter)

    assert has_issue(
        result,
        "adapter.identifier.invalid",
    )


def test_validate_adapter_handles_identifier_property_failure():
    """Identifier access failures become validation issues."""

    class FailingIdentifierAdapter(ConcreteAdapter):

        @property
        def identifier(self):
            raise RuntimeError("identifier unavailable")

    adapter = FailingIdentifierAdapter(
        identifier="temporary",
        capabilities=CapabilitySet(
            (Capability.READ,)
        ),
    )

    result = validate_adapter(adapter)

    assert has_issue(
        result,
        "adapter.identifier.unavailable",
    )


def test_validate_adapter_handles_capability_property_failure():
    """Capability access failures become validation issues."""

    class FailingCapabilitiesAdapter(ConcreteAdapter):

        @property
        def capabilities(self):
            raise RuntimeError("capabilities unavailable")

    adapter = FailingCapabilitiesAdapter(
        identifier="test-source",
        capabilities=CapabilitySet(
            (Capability.READ,)
        ),
    )

    result = validate_adapter(adapter)

    assert has_issue(
        result,
        "adapter.capabilities.unavailable",
    )

    assert has_issue(
        result,
        "adapter.capabilities.invalid",
    )


def test_validate_adapter_retrieves_properties_once():
    """Each adapter property is retrieved at most once."""

    class CountingAdapter(ConcreteAdapter):

        def __init__(self):
            super().__init__(
                identifier="test-source",
                capabilities=CapabilitySet(
                    (Capability.READ,)
                ),
            )

            self.identifier_reads = 0
            self.capability_reads = 0

        @property
        def identifier(self):
            self.identifier_reads += 1
            return self._identifier

        @property
        def capabilities(self):
            self.capability_reads += 1
            return self._capabilities

    adapter = CountingAdapter()

    result = validate_adapter(adapter)

    assert result.valid is True
    assert adapter.identifier_reads == 1
    assert adapter.capability_reads == 1


# ---------------------------------------------------------------------
# Observation validation
# ---------------------------------------------------------------------


def test_validate_observation_accepts_valid_observation():
    """A structurally valid observation passes validation."""

    result = validate_observation(
        make_observation()
    )

    assert result.valid is True
    assert result.issues == ()


def test_validate_observation_rejects_invalid_argument():
    """The observation argument must be an Observation."""

    with pytest.raises(
        TypeError,
        match="observation must be an Observation",
    ):
        validate_observation({})


def test_validate_observation_rejects_invalid_adapter_argument():
    """An optional adapter must be a SourceAdapter."""

    with pytest.raises(
        TypeError,
        match="adapter must be a SourceAdapter",
    ):
        validate_observation(
            make_observation(),
            adapter=object(),
        )


def test_validate_observation_rejects_empty_identifier():
    """Observation identifiers cannot be empty."""

    observation = make_observation(
        identifier="   ",
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "observation.identifier.empty",
    )


def test_validate_observation_rejects_non_string_identifier():
    """Observation identifiers must be strings."""

    observation = make_observation(
        identifier=42,
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "observation.identifier.invalid",
    )


def test_validate_observation_rejects_invalid_provenance():
    """Observation provenance must have the expected type."""

    observation = Observation(
        identifier="observation-001",
        value={"value": 42},
        provenance=None,
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "observation.provenance.invalid",
    )


def test_validate_observation_rejects_empty_source():
    """Provenance source identifiers cannot be empty."""

    observation = make_observation(
        provenance=make_provenance(
            source=" ",
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.source.empty",
    )


def test_validate_observation_rejects_non_string_source():
    """Provenance source identifiers must be strings."""

    observation = make_observation(
        provenance=make_provenance(
            source=42,
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.source.invalid",
    )


def test_validate_observation_rejects_invalid_operation():
    """Provenance operations must be Capability values."""

    observation = make_observation(
        provenance=make_provenance(
            operation="read",
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.operation.invalid",
    )


# ---------------------------------------------------------------------
# Timestamp validation
# ---------------------------------------------------------------------


def test_validate_observation_accepts_utc_timestamp():
    """Timezone-aware UTC timestamps are valid."""

    observation = make_observation()

    result = validate_observation(observation)

    assert not has_issue(
        result,
        "provenance.timestamp.naive",
    )


def test_validate_observation_accepts_positive_offset():
    """Positive UTC offsets are valid."""

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at=datetime(
                2027,
                1,
                1,
                15,
                0,
                tzinfo=timezone(timedelta(hours=3)),
            )
        )
    )

    assert validate_observation(observation).valid is True


def test_validate_observation_accepts_negative_offset():
    """Negative UTC offsets are valid."""

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at=datetime(
                2027,
                1,
                1,
                7,
                0,
                tzinfo=timezone(timedelta(hours=-5)),
            )
        )
    )

    assert validate_observation(observation).valid is True


def test_validate_observation_rejects_naive_timestamp():
    """Naive datetimes are invalid."""

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at=datetime(
                2027,
                1,
                1,
                12,
                0,
            )
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.timestamp.naive",
    )


def test_validate_observation_rejects_non_datetime_timestamp():
    """Retrieval timestamps must be datetime instances."""

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at="2027-01-01T12:00:00Z",
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.timestamp.invalid",
    )


def test_validate_observation_handles_invalid_timezone_offset():
    """Exceptions from custom timezone implementations are contained."""

    class FailingTimezone(tzinfo):

        def utcoffset(self, dt):
            raise RuntimeError("invalid timezone")

        def dst(self, dt):
            return None

        def tzname(self, dt):
            return "FAILING"

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at=datetime(
                2027,
                1,
                1,
                12,
                0,
                tzinfo=FailingTimezone(),
            )
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.timestamp.invalid_offset",
    )


def test_validate_observation_handles_missing_timezone_offset():
    """A timezone without an offset is considered naive."""

    class MissingOffset(tzinfo):

        def utcoffset(self, dt):
            return None

        def dst(self, dt):
            return None

        def tzname(self, dt):
            return "MISSING"

    observation = make_observation(
        provenance=make_provenance(
            retrieved_at=datetime(
                2027,
                1,
                1,
                12,
                0,
                tzinfo=MissingOffset(),
            )
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.timestamp.naive",
    )


# ---------------------------------------------------------------------
# Parent and context structure
# ---------------------------------------------------------------------


def test_validate_observation_accepts_valid_parents():
    """Valid parent identifiers are accepted individually."""

    observation = make_observation(
        provenance=make_provenance(
            parents=(
                "parent-001",
                "parent-002",
            )
        )
    )

    result = validate_observation(observation)

    assert not has_issue(
        result,
        "provenance.parents.invalid",
    )

    assert not has_issue(
        result,
        "provenance.parent.invalid",
    )


def test_validate_observation_rejects_non_tuple_parents():
    """Parent references must be stored as a tuple."""

    observation = make_observation(
        provenance=make_provenance(
            parents=["parent-001"],
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.parents.invalid",
    )


def test_validate_observation_rejects_non_string_parent():
    """Parent identifiers must be strings."""

    observation = make_observation(
        provenance=make_provenance(
            parents=(42,),
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.parent.invalid",
    )


def test_validate_observation_rejects_empty_parent():
    """Parent identifiers cannot be empty."""

    observation = make_observation(
        provenance=make_provenance(
            parents=(" ",),
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.parent.empty",
    )


def test_validate_observation_accepts_none_context():
    """An absent provenance context is valid."""

    observation = make_observation(
        provenance=make_provenance(
            context=None,
        )
    )

    assert validate_observation(observation).valid is True


def test_validate_observation_accepts_string_context():
    """A non-empty provenance context is valid."""

    observation = make_observation(
        provenance=make_provenance(
            context="weather-observation",
        )
    )

    assert validate_observation(observation).valid is True


def test_validate_observation_rejects_non_string_context():
    """Provenance context must be a string or None."""

    observation = make_observation(
        provenance=make_provenance(
            context=42,
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.context.invalid",
    )


def test_validate_observation_rejects_empty_context():
    """An explicitly supplied context cannot be empty."""

    observation = make_observation(
        provenance=make_provenance(
            context=" ",
        )
    )

    result = validate_observation(observation)

    assert has_issue(
        result,
        "provenance.context.empty",
    )


# ---------------------------------------------------------------------
# Adapter and provenance consistency
# ---------------------------------------------------------------------


def test_validate_observation_accepts_matching_adapter():
    """Matching source identity and declared capability are valid."""

    adapter = make_adapter()

    observation = make_observation(
        provenance=make_provenance(
            source="test-source",
            operation=Capability.READ,
        )
    )

    result = validate_observation(
        observation,
        adapter=adapter,
    )

    assert result.valid is True


def test_validate_observation_detects_source_mismatch():
    """Provenance source must match adapter identity."""

    observation = make_observation(
        provenance=make_provenance(
            source="another-source",
        )
    )

    result = validate_observation(
        observation,
        adapter=make_adapter(),
    )

    assert has_issue(
        result,
        "provenance.source.mismatch",
    )


def test_validate_observation_detects_undeclared_capability():
    """The adapter must declare the recorded operation."""

    adapter = make_adapter(
        capabilities=CapabilitySet(
            (Capability.DESCRIBE,)
        )
    )

    observation = make_observation(
        provenance=make_provenance(
            operation=Capability.READ,
        )
    )

    result = validate_observation(
        observation,
        adapter=adapter,
    )

    assert has_issue(
        result,
        "provenance.capability.undeclared",
    )


def test_validate_observation_includes_adapter_issues():
    """Adapter structural issues are included in the result."""

    class InvalidIdentifierAdapter(ConcreteAdapter):

        @property
        def identifier(self):
            return " "

    adapter = InvalidIdentifierAdapter(
        identifier="temporary",
        capabilities=CapabilitySet(
            (Capability.READ,)
        ),
    )

    observation = make_observation()

    result = validate_observation(
        observation,
        adapter=adapter,
    )

    assert has_issue(
        result,
        "adapter.identifier.empty",
    )


def test_validate_observation_does_not_reread_adapter_properties():
    """Adapter properties are retrieved only once per operation."""

    class CountingAdapter(ConcreteAdapter):

        def __init__(self):
            super().__init__(
                identifier="test-source",
                capabilities=CapabilitySet(
                    (Capability.READ,)
                ),
            )

            self.identifier_reads = 0
            self.capability_reads = 0

        @property
        def identifier(self):
            self.identifier_reads += 1
            return self._identifier

        @property
        def capabilities(self):
            self.capability_reads += 1
            return self._capabilities

    adapter = CountingAdapter()

    result = validate_observation(
        make_observation(),
        adapter=adapter,
    )

    assert result.valid is True
    assert adapter.identifier_reads == 1
    assert adapter.capability_reads == 1


# ---------------------------------------------------------------------
# Collection validation
# ---------------------------------------------------------------------


def test_validate_observations_accepts_empty_collection():
    """An empty observation collection is valid."""

    result = validate_observations(())

    assert result.valid is True


def test_validate_observations_accepts_valid_collection():
    """A valid collection with resolvable parents is accepted."""

    parent = make_observation(
        identifier="parent-001",
    )

    child = make_observation(
        identifier="child-001",
        provenance=make_provenance(
            parents=("parent-001",),
        ),
    )

    result = validate_observations(
        (
            parent,
            child,
        )
    )

    assert result.valid is True


def test_validate_observations_accepts_generator():
    """Any iterable of observations can be supplied."""

    observations = (
        make_observation(identifier="first"),
        make_observation(identifier="second"),
    )

    result = validate_observations(
        item for item in observations
    )

    assert result.valid is True


def test_validate_observations_rejects_non_iterable():
    """A non-iterable collection argument raises TypeError."""

    with pytest.raises(
        TypeError,
        match="observations must be iterable",
    ):
        validate_observations(None)


@pytest.mark.parametrize(
    "value",
    [
        "observation",
        b"observation",
    ],
)
def test_validate_observations_rejects_string_arguments(value):
    """Strings and bytes are not observation collections."""

    with pytest.raises(
        TypeError,
        match="iterable of Observation instances",
    ):
        validate_observations(value)


def test_validate_observations_reports_invalid_members():
    """Non-observation collection members produce issues."""

    result = validate_observations(
        (
            make_observation(),
            "invalid",
        )
    )

    assert has_issue(
        result,
        "collection.observation.invalid",
    )


def test_validate_observations_detects_duplicate_identifiers():
    """Observation identifiers must be unique."""

    first = make_observation(
        identifier="duplicate",
    )

    second = make_observation(
        identifier="duplicate",
    )

    result = validate_observations(
        (
            first,
            second,
        )
    )

    assert has_issue(
        result,
        "collection.identifier.duplicate",
    )


def test_validate_observations_detects_multiple_duplicates():
    """Repeated identifiers are consistently rejected."""

    observations = (
        make_observation(identifier="duplicate"),
        make_observation(identifier="duplicate"),
        make_observation(identifier="duplicate"),
    )

    result = validate_observations(observations)

    duplicates = [
        issue
        for issue in result.issues
        if issue.code == "collection.identifier.duplicate"
    ]

    assert len(duplicates) == 2


# ---------------------------------------------------------------------
# Parent resolution
# ---------------------------------------------------------------------


def test_validate_observations_detects_unresolved_parent():
    """Every parent must exist in the supplied collection."""

    child = make_observation(
        identifier="child",
        provenance=make_provenance(
            parents=("missing-parent",),
        ),
    )

    result = validate_observations(
        (child,)
    )

    assert has_issue(
        result,
        "collection.parent.unresolved",
    )


def test_validate_observations_detects_self_reference():
    """An observation cannot reference itself."""

    observation = make_observation(
        identifier="observation-001",
        provenance=make_provenance(
            parents=("observation-001",),
        ),
    )

    result = validate_observations(
        (observation,)
    )

    assert has_issue(
        result,
        "collection.parent.self_reference",
    )


def test_validate_observations_detects_duplicate_parents():
    """Repeated parent references are rejected."""

    parent = make_observation(
        identifier="parent",
    )

    child = make_observation(
        identifier="child",
        provenance=make_provenance(
            parents=(
                "parent",
                "parent",
            ),
        ),
    )

    result = validate_observations(
        (
            parent,
            child,
        )
    )

    assert has_issue(
        result,
        "collection.parent.duplicate",
    )


def test_validate_observations_detects_ambiguous_parent():
    """A duplicated identifier cannot resolve a parent reference."""

    first = make_observation(
        identifier="parent",
    )

    second = make_observation(
        identifier="parent",
    )

    child = make_observation(
        identifier="child",
        provenance=make_provenance(
            parents=("parent",),
        ),
    )

    result = validate_observations(
        (
            first,
            second,
            child,
        )
    )

    assert has_issue(
        result,
        "collection.identifier.duplicate",
    )

    assert has_issue(
        result,
        "collection.parent.ambiguous",
    )


# ---------------------------------------------------------------------
# Provenance cycle detection
# ---------------------------------------------------------------------


def test_validate_observations_accepts_acyclic_chain():
    """A linear provenance chain is valid."""

    first = make_observation(
        identifier="first",
    )

    second = make_observation(
        identifier="second",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    third = make_observation(
        identifier="third",
        provenance=make_provenance(
            parents=("second",),
        ),
    )

    result = validate_observations(
        (
            first,
            second,
            third,
        )
    )

    assert result.valid is True


def test_validate_observations_detects_two_node_cycle():
    """A two-node parent cycle is rejected."""

    first = make_observation(
        identifier="first",
        provenance=make_provenance(
            parents=("second",),
        ),
    )

    second = make_observation(
        identifier="second",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    result = validate_observations(
        (
            first,
            second,
        )
    )

    assert has_issue(
        result,
        "collection.parent.cycle",
    )


def test_validate_observations_detects_three_node_cycle():
    """A longer provenance cycle is rejected."""

    first = make_observation(
        identifier="first",
        provenance=make_provenance(
            parents=("third",),
        ),
    )

    second = make_observation(
        identifier="second",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    third = make_observation(
        identifier="third",
        provenance=make_provenance(
            parents=("second",),
        ),
    )

    result = validate_observations(
        (
            first,
            second,
            third,
        )
    )

    assert has_issue(
        result,
        "collection.parent.cycle",
    )


def test_validate_observations_reports_canonical_cycle_subject():
    """A cycle uses its smallest identifier as its subject."""

    observations = (
        make_observation(
            identifier="z",
            provenance=make_provenance(
                parents=("x",),
            ),
        ),
        make_observation(
            identifier="x",
            provenance=make_provenance(
                parents=("y",),
            ),
        ),
        make_observation(
            identifier="y",
            provenance=make_provenance(
                parents=("z",),
            ),
        ),
    )

    result = validate_observations(observations)

    cycle_issues = [
        issue
        for issue in result.issues
        if issue.code == "collection.parent.cycle"
    ]

    assert len(cycle_issues) == 1
    assert cycle_issues[0].subject == "x"


def test_validate_observations_reports_cycle_once():
    """A simple cycle is not reported repeatedly."""

    first = make_observation(
        identifier="first",
        provenance=make_provenance(
            parents=("second",),
        ),
    )

    second = make_observation(
        identifier="second",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    result = validate_observations(
        (
            first,
            second,
        )
    )

    cycles = [
        issue
        for issue in result.issues
        if issue.code == "collection.parent.cycle"
    ]

    assert len(cycles) == 1


def test_validate_observations_cycle_detection_is_deterministic():
    """Collection ordering does not alter cycle reporting."""

    first = make_observation(
        identifier="first",
        provenance=make_provenance(
            parents=("second",),
        ),
    )

    second = make_observation(
        identifier="second",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    third = make_observation(
        identifier="third",
    )

    first_result = validate_observations(
        (
            first,
            second,
            third,
        )
    )

    second_result = validate_observations(
        (
            third,
            second,
            first,
        )
    )

    first_cycles = tuple(
        issue
        for issue in first_result.issues
        if issue.code == "collection.parent.cycle"
    )

    second_cycles = tuple(
        issue
        for issue in second_result.issues
        if issue.code == "collection.parent.cycle"
    )

    assert first_cycles == second_cycles


def test_validate_observations_excludes_duplicate_ids_from_cycle_graph():
    """Ambiguous identifiers do not participate in cycle traversal."""

    first = make_observation(
        identifier="first",
        provenance=make_provenance(
            parents=("duplicate",),
        ),
    )

    duplicate_one = make_observation(
        identifier="duplicate",
        provenance=make_provenance(
            parents=("first",),
        ),
    )

    duplicate_two = make_observation(
        identifier="duplicate",
    )

    result = validate_observations(
        (
            first,
            duplicate_one,
            duplicate_two,
        )
    )

    assert has_issue(
        result,
        "collection.identifier.duplicate",
    )

    assert has_issue(
        result,
        "collection.parent.ambiguous",
    )

    assert not has_issue(
        result,
        "collection.parent.cycle",
    )


# ---------------------------------------------------------------------
# Non-mutation
# ---------------------------------------------------------------------


def test_validate_observation_does_not_modify_value():
    """Observation values remain unchanged after validation."""

    value = {
        "measurements": [1, 2, 3],
        "metadata": {
            "location": "Helsinki",
        },
    }

    original = {
        "measurements": [1, 2, 3],
        "metadata": {
            "location": "Helsinki",
        },
    }

    observation = make_observation(
        value=value,
    )

    validate_observation(observation)

    assert observation.value == original


def test_validate_observations_does_not_modify_collection():
    """Collection validation does not reorder or mutate records."""

    observations = [
        make_observation(identifier="third"),
        make_observation(identifier="first"),
        make_observation(identifier="second"),
    ]

    original = tuple(observations)

    validate_observations(observations)

    assert tuple(observations) == original


def test_validate_observations_does_not_modify_provenance():
    """Provenance parent order is retained."""

    parents = (
        "third-parent",
        "first-parent",
        "second-parent",
    )

    observation = make_observation(
        identifier="child",
        provenance=make_provenance(
            parents=parents,
        ),
    )

    validate_observations(
        (
            make_observation(identifier="first-parent"),
            make_observation(identifier="second-parent"),
            make_observation(identifier="third-parent"),
            observation,
        )
    )

    assert observation.provenance.parents == parents
