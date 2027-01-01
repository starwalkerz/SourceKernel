```python
"""
SourceKernel: A minimal, provider-neutral external data
acquisition and observation utility.

SourceKernel provides:

    - Explicit source identities and source descriptors.
    - Structural data and field descriptors.
    - Provider-neutral data type classifications.
    - Immutable JSON-compatible data handling.
    - Explicit source capability declarations.
    - Immutable observation and provenance records.
    - Provider-neutral source adapter contracts.
    - Deterministic adapter registration and selection.
    - Deterministic JSON serialization.
    - Structural and provenance validation.
    - A unified acquisition client.

SourceKernel preserves acquired data and its recorded provenance.
It does not establish factual truth, source trustworthiness,
accuracy, completeness, or reliability.

The core package uses the Python standard library exclusively.

External integrations and provider-specific adapters remain
independent of the core package.
"""

from .adapters import SourceAdapter
from .capabilities import Capability, CapabilitySet
from .client import (
    ObservationValidationError,
    SourceClient,
)
from .descriptors import (
    DataDescriptor,
    FieldDescriptor,
)
from .observations import (
    Observation,
    ObservationProvenance,
)
from .primitives import (
    DataType,
    JSONScalar,
    JSONValue,
    ValueType,
    freeze_json,
    require_identifier,
    thaw_json,
)
from .registry import AdapterRegistry
from .serialization import (
    capability_set_to_dict,
    dumps,
    dumps_capabilities,
    dumps_observation,
    dumps_observations,
    dumps_provenance,
    observation_to_dict,
    observations_to_dict,
    provenance_to_dict,
)
from .sources import (
    Source,
    SourceDescriptor,
)
from .validation import (
    ValidationIssue,
    ValidationResult,
    validate_adapter,
    validate_observation,
    validate_observations,
)

__all__ = [
    "AdapterRegistry",
    "Capability",
    "CapabilitySet",
    "DataDescriptor",
    "DataType",
    "FieldDescriptor",
    "JSONScalar",
    "JSONValue",
    "Observation",
    "ObservationProvenance",
    "ObservationValidationError",
    "Source",
    "SourceAdapter",
    "SourceClient",
    "SourceDescriptor",
    "ValidationIssue",
    "ValidationResult",
    "ValueType",
    "capability_set_to_dict",
    "dumps",
    "dumps_capabilities",
    "dumps_observation",
    "dumps_observations",
    "dumps_provenance",
    "freeze_json",
    "observation_to_dict",
    "observations_to_dict",
    "provenance_to_dict",
    "require_identifier",
    "thaw_json",
    "validate_adapter",
    "validate_observation",
    "validate_observations",
]
```