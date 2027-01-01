
"""
Structural validation for SourceKernel.

This module validates the structural integrity and internal
consistency of SourceKernel records.

Three validation dimensions are distinguished:

    Structural validation:
        Records satisfy their expected data contracts.

    Provenance validation:
        Source identity and acquisition operation are consistent.

    Collection validation:
        Observation identifiers are unique, parent references
        are resolvable, and provenance relationships are acyclic.

Validation does not establish factual accuracy, source
reliability, completeness, freshness, or truth.

Validation is deterministic and performs no external
source access or mutation.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from .adapters import SourceAdapter
from .capabilities import Capability, CapabilitySet
from .observations import Observation, ObservationProvenance


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """
    Describe a structural or consistency validation failure.

    code:
        Stable machine-readable issue identifier.

    message:
        Human-readable explanation.

    subject:
        Optional identifier of the affected record.
    """

    code: str
    message: str
    subject: str | None = None


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """
    Represent the result of a validation operation.

    A result is valid when no validation issues were found.
    """

    issues: tuple[ValidationIssue, ...] = ()

    @property
    def valid(self) -> bool:
        """Return whether validation succeeded."""

        return not self.issues

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        """Return all validation issues."""

        return self.issues


def _inspect_adapter(
    adapter: SourceAdapter,
) -> tuple[
    ValidationResult,
    str | None,
    CapabilitySet | None,
]:
    """
    Inspect an adapter declaration.

    Adapter properties are retrieved at most once.

    Property-access failures are represented as validation
    issues rather than escaping as exceptions.

    Returns:

        Validation result.
        Retrieved identifier, when validly retrieved.
        Retrieved capabilities, when validly retrieved.
    """

    issues: list[ValidationIssue] = []

    try:
        identifier = adapter.identifier
    except Exception:
        issues.append(
            ValidationIssue(
                code="adapter.identifier.unavailable",
                message="Adapter identifier could not be retrieved.",
            )
        )
        identifier = None

    if not isinstance(identifier, str):
        issues.append(
            ValidationIssue(
                code="adapter.identifier.invalid",
                message="Adapter identifier must be a string.",
            )
        )
        identifier = None

    elif not identifier.strip():
        issues.append(
            ValidationIssue(
                code="adapter.identifier.empty",
                message="Adapter identifier must not be empty.",
            )
        )

    try:
        capabilities = adapter.capabilities
    except Exception:
        issues.append(
            ValidationIssue(
                code="adapter.capabilities.unavailable",
                message="Adapter capabilities could not be retrieved.",
                subject=identifier,
            )
        )
        capabilities = None

    if not isinstance(capabilities, CapabilitySet):
        issues.append(
            ValidationIssue(
                code="adapter.capabilities.invalid",
                message="Adapter capabilities must be a CapabilitySet.",
                subject=identifier,
            )
        )
        capabilities = None

    return (
        ValidationResult(
            issues=tuple(issues)
        ),
        identifier,
        capabilities,
    )


def validate_adapter(
    adapter: SourceAdapter,
) -> ValidationResult:
    """
    Validate an adapter's structural declaration.

    Checks:

        - Adapter type.
        - Non-empty stable identifier.
        - CapabilitySet declaration.

    Does not check source availability or execution success.
    """

    if not isinstance(adapter, SourceAdapter):
        raise TypeError(
            "adapter must be a SourceAdapter."
        )

    result, _, _ = _inspect_adapter(adapter)

    return result


def _validate_timestamp(
    timestamp: datetime,
    subject: str | None,
) -> tuple[ValidationIssue, ...]:
    """
    Validate a retrieval timestamp.

    Requires a datetime with a valid timezone offset.

    Custom timezone implementations may raise during offset
    evaluation. Such failures are reported structurally.
    """

    if not isinstance(timestamp, datetime):
        return (
            ValidationIssue(
                code="provenance.timestamp.invalid",
                message="Retrieval timestamp must be a datetime.",
                subject=subject,
            ),
        )

    if timestamp.tzinfo is None:
        return (
            ValidationIssue(
                code="provenance.timestamp.naive",
                message="Retrieval timestamp must be timezone-aware.",
                subject=subject,
            ),
        )

    try:
        offset = timestamp.utcoffset()
    except Exception:
        return (
            ValidationIssue(
                code="provenance.timestamp.invalid_offset",
                message="Retrieval timestamp has an invalid UTC offset.",
                subject=subject,
            ),
        )

    if offset is None:
        return (
            ValidationIssue(
                code="provenance.timestamp.naive",
                message="Retrieval timestamp must be timezone-aware.",
                subject=subject,
            ),
        )

    return ()


def validate_observation(
    observation: Observation,
    adapter: SourceAdapter | None = None,
) -> ValidationResult:
    """
    Validate an individual observation.

    Optionally validate its provenance against a particular
    adapter declaration.

    Checks:

        - Observation identity.
        - Provenance structure.
        - Source identity.
        - Acquisition operation.
        - Timestamp validity.
        - Declared capability consistency when an adapter
          is supplied.

    Parent references are not resolved here because an
    individual observation does not establish the complete
    observation collection.
    """

    if not isinstance(observation, Observation):
        raise TypeError(
            "observation must be an Observation."
        )

    if adapter is not None:
        if not isinstance(adapter, SourceAdapter):
            raise TypeError(
                "adapter must be a SourceAdapter or None."
            )

        adapter_result, adapter_identifier, adapter_capabilities = (
            _inspect_adapter(adapter)
        )
    else:
        adapter_result = ValidationResult()
        adapter_identifier = None
        adapter_capabilities = None

    issues: list[ValidationIssue] = list(
        adapter_result.issues
    )

    identifier = observation.identifier
    provenance = observation.provenance

    subject = (
        identifier
        if isinstance(identifier, str)
        else None
    )

    if not isinstance(identifier, str):
        issues.append(
            ValidationIssue(
                code="observation.identifier.invalid",
                message="Observation identifier must be a string.",
            )
        )

    elif not identifier.strip():
        issues.append(
            ValidationIssue(
                code="observation.identifier.empty",
                message="Observation identifier must not be empty.",
            )
        )

    if not isinstance(provenance, ObservationProvenance):
        issues.append(
            ValidationIssue(
                code="observation.provenance.invalid",
                message=(
                    "Observation provenance must be an "
                    "ObservationProvenance."
                ),
                subject=subject,
            )
        )

        return ValidationResult(
            issues=tuple(issues)
        )

    if not isinstance(provenance.source, str):
        issues.append(
            ValidationIssue(
                code="provenance.source.invalid",
                message="Provenance source must be a string.",
                subject=subject,
            )
        )

    elif not provenance.source.strip():
        issues.append(
            ValidationIssue(
                code="provenance.source.empty",
                message="Provenance source must not be empty.",
                subject=subject,
            )
        )

    if not isinstance(provenance.operation, Capability):
        issues.append(
            ValidationIssue(
                code="provenance.operation.invalid",
                message="Provenance operation must be a Capability.",
                subject=subject,
            )
        )

    issues.extend(
        _validate_timestamp(
            provenance.retrieved_at,
            subject,
        )
    )

    if not isinstance(provenance.parents, tuple):
        issues.append(
            ValidationIssue(
                code="provenance.parents.invalid",
                message="Parent references must be a tuple.",
                subject=subject,
            )
        )

    else:
        for parent in provenance.parents:
            if not isinstance(parent, str):
                issues.append(
                    ValidationIssue(
                        code="provenance.parent.invalid",
                        message="Parent references must be strings.",
                        subject=subject,
                    )
                )

            elif not parent.strip():
                issues.append(
                    ValidationIssue(
                        code="provenance.parent.empty",
                        message="Parent references must not be empty.",
                        subject=subject,
                    )
                )

    if provenance.context is not None:
        if not isinstance(provenance.context, str):
            issues.append(
                ValidationIssue(
                    code="provenance.context.invalid",
                    message="Provenance context must be a string or None.",
                    subject=subject,
                )
            )

        elif not provenance.context.strip():
            issues.append(
                ValidationIssue(
                    code="provenance.context.empty",
                    message="Provenance context must not be empty.",
                    subject=subject,
                )
            )

    if adapter is not None:
        if (
            adapter_identifier is not None
            and isinstance(provenance.source, str)
            and provenance.source != adapter_identifier
        ):
            issues.append(
                ValidationIssue(
                    code="provenance.source.mismatch",
                    message=(
                        "Observation source does not match "
                        "adapter identity."
                    ),
                    subject=subject,
                )
            )

        if (
            isinstance(provenance.operation, Capability)
            and adapter_capabilities is not None
            and not adapter_capabilities.supports(
                provenance.operation
            )
        ):
            issues.append(
                ValidationIssue(
                    code="provenance.capability.undeclared",
                    message=(
                        "Observation operation is not declared "
                        "by the adapter."
                    ),
                    subject=subject,
                )
            )

    return ValidationResult(
        issues=tuple(issues)
    )


def validate_observations(
    observations: Iterable[Observation],
) -> ValidationResult:
    """
    Validate a collection of observations.

    Checks:

        - Every item is an Observation.
        - Individual observation structure.
        - Unique observation identifiers.
        - Unique parent references per observation.
        - Resolvable parent references.
        - Absence of self-references.
        - Absence of cycles in parent relationships.

    Parent references must resolve within the supplied
    collection. External references require a separate
    validation context and are not implicitly accepted.

    Identifiers occurring more than once are considered
    ambiguous and are excluded from parent graph resolution.
    """

    if isinstance(observations, (str, bytes)):
        raise TypeError(
            "observations must be an iterable of Observation instances."
        )

    try:
        items = tuple(observations)
    except TypeError as error:
        raise TypeError(
            "observations must be iterable."
        ) from error

    issues: list[ValidationIssue] = []

    indexed: dict[str, Observation] = {}
    duplicate_identifiers: set[str] = set()

    for observation in items:
        if not isinstance(observation, Observation):
            issues.append(
                ValidationIssue(
                    code="collection.observation.invalid",
                    message=(
                        "Collection contains a non-Observation value."
                    ),
                )
            )
            continue

        result = validate_observation(observation)
        issues.extend(result.issues)

        identifier = observation.identifier

        if not isinstance(identifier, str) or not identifier.strip():
            continue

        if identifier in indexed:
            duplicate_identifiers.add(identifier)

            issues.append(
                ValidationIssue(
                    code="collection.identifier.duplicate",
                    message="Observation identifier is duplicated.",
                    subject=identifier,
                )
            )

        else:
            indexed[identifier] = observation

    for identifier, observation in indexed.items():
        provenance = observation.provenance

        if not isinstance(provenance, ObservationProvenance):
            continue

        if not isinstance(provenance.parents, tuple):
            continue

        seen_parents: set[str] = set()

        for parent in provenance.parents:
            if not isinstance(parent, str) or not parent.strip():
                continue

            if parent in seen_parents:
                issues.append(
                    ValidationIssue(
                        code="collection.parent.duplicate",
                        message=(
                            "Observation contains a repeated "
                            "parent reference."
                        ),
                        subject=identifier,
                    )
                )
                continue

            seen_parents.add(parent)

            if parent == identifier:
                issues.append(
                    ValidationIssue(
                        code="collection.parent.self_reference",
                        message=(
                            "Observation cannot reference itself "
                            "as a parent."
                        ),
                        subject=identifier,
                    )
                )

            elif parent in duplicate_identifiers:
                issues.append(
                    ValidationIssue(
                        code="collection.parent.ambiguous",
                        message=(
                            "Parent observation identifier is "
                            "duplicated in the collection."
                        ),
                        subject=identifier,
                    )
                )

            elif parent not in indexed:
                issues.append(
                    ValidationIssue(
                        code="collection.parent.unresolved",
                        message=(
                            "Parent observation does not exist "
                            "in the collection."
                        ),
                        subject=identifier,
                    )
                )

    unique_indexed = {
        identifier: observation
        for identifier, observation in indexed.items()
        if identifier not in duplicate_identifiers
    }

    issues.extend(
        _validate_parent_cycles(unique_indexed)
    )

    return ValidationResult(
        issues=tuple(issues)
    )


def _validate_parent_cycles(
    observations: dict[str, Observation],
) -> tuple[ValidationIssue, ...]:
    """
    Detect cycles in the observation parent relationships.

    Uses deterministic depth-first traversal.

    A completed node is not revisited. Each detected cycle
    is reported once using its lexicographically smallest
    participating identifier as its subject.

    Only resolvable, unique identifiers participate in
    graph traversal.
    """

    parents: dict[str, tuple[str, ...]] = {}

    for identifier, observation in observations.items():
        provenance = observation.provenance

        if not isinstance(provenance, ObservationProvenance):
            continue

        if not isinstance(provenance.parents, tuple):
            continue

        parents[identifier] = tuple(
            parent
            for parent in provenance.parents
            if (
                isinstance(parent, str)
                and parent in observations
                and parent != identifier
            )
        )

    completed: set[str] = set()
    active: list[str] = []
    active_positions: dict[str, int] = {}
    cycles: set[tuple[str, ...]] = set()

    def visit(identifier: str) -> None:
        if identifier in completed:
            return

        active_positions[identifier] = len(active)
        active.append(identifier)

        for parent in sorted(set(parents.get(identifier, ()))):
            if parent in active_positions:
                cycle = active[
                    active_positions[parent]:
                ]

                cycles.add(
                    tuple(sorted(set(cycle)))
                )

            elif parent not in completed:
                visit(parent)

        active.pop()
        active_positions.pop(identifier)
        completed.add(identifier)

    for identifier in sorted(observations):
        if identifier not in completed:
            visit(identifier)

    return tuple(
        ValidationIssue(
            code="collection.parent.cycle",
            message=(
                "Observation parent relationships contain a cycle."
            ),
            subject=cycle[0],
        )
        for cycle in sorted(cycles)
    )
