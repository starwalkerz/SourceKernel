# SourceKernel

**A minimal, deterministic, provider-neutral kernel for external data acquisition and observation.**

SourceKernel provides a small structural foundation for accessing external data sources, describing their capabilities, acquiring observations, preserving provenance, validating recorded data, and serializing results.

It is designed to be usable by applications, LLMs, agents, and external services without requiring them to adopt a particular provider, framework, or interpretation model.

SourceKernel treats external systems as **sources of data**, not automatically as sources of truth.

## Design principles

- **Provider-neutral:** Core abstractions do not depend on specific external providers.
- **Deterministic:** Registration, selection, validation, and serialization have explicit and predictable behavior.
- **Minimal:** The core uses Python's standard library and avoids mandatory third-party runtime dependencies.
- **Explicit:** Sources and adapters are registered deliberately. External discovery is not performed automatically.
- **Immutable records:** Observations and descriptive structures preserve recorded information without exposing mutable internal state.
- **Provenance-preserving:** Acquired data retains information about its origin and observation context.
- **Composable:** The utility can be integrated into larger applications without requiring those applications to adopt its internal architecture.
- **Structurally conservative:** The kernel describes data and validates defined contracts without inferring domain meaning.

## Scope

SourceKernel provides the infrastructure for describing, accessing, recording, and validating external data.

It does not attempt to determine whether external information is true, reliable, complete, current, or authoritative.

### What SourceKernel provides

- Provider-neutral source identities and source descriptors.
- Structural data descriptors and field descriptions.
- Fundamental data type classifications.
- Immutable JSON-compatible data handling.
- Explicit adapter interfaces.
- Adapter capability declarations.
- Deterministic adapter registration and selection.
- A unified acquisition client.
- Immutable observations and provenance.
- Structural and provenance validation.
- Deterministic JSON serialization.
- A small command-line interface.

### What SourceKernel does not provide

- Automatic provider or source discovery.
- Automatic network connections.
- Credential management or authentication.
- Provider-specific connection implementations in the core.
- Automatic authorization of external operations.
- Semantic interpretation of acquired information.
- Truth, reliability, or trustworthiness assessments.
- Automatic reconciliation of conflicting observations.
- Persistent storage or a database.
- Automatic retries, caching, or background scheduling.
- Guarantees about external source availability or response quality.

These responsibilities belong to the consuming application or optional external integrations.

## Architecture

SourceKernel separates source description, access capability, acquisition, observation, validation, and serialization.

```text
                 Consuming Application
                  LLM / Agent / Service
                           |
                           v
                    SourceKernel
                           |
          +----------------+----------------+
          |                |                |
          v                v                v
     Source Model     Data Descriptors   Primitives
          |                |                |
          +----------------+----------------+
                           |
                           v
                    Adapter Registry
                           |
                           v
                     Source Client
                           |
                           v
                    Source Adapter
                           |
                           v
                  External Data Source
                           |
                           v
                     Acquired Data
                           |
                           v
                      Observation
                           |
              +------------+------------+
              |                         |
              v                         v
         Validation                Provenance
              |                         |
              +------------+------------+
                           |
                           v
                    Serialization
                           |
                           v
                  External Consumer
```

The architecture establishes several independent responsibilities:

| Component | Responsibility |
|---|---|
| Source | Identifies an external provider or resource. |
| SourceDescriptor | Describes a source implementation. |
| DataDescriptor | Describes the observable structure of available data. |
| FieldDescriptor | Describes an individual named field. |
| Primitives | Defines structural classifications and immutable JSON-compatible values. |
| Capability | Identifies an operation an adapter may support. |
| SourceAdapter | Defines the interface for interacting with an external source. |
| AdapterRegistry | Maintains explicitly registered adapters. |
| SourceClient | Coordinates acquisition through registered adapters. |
| Observation | Represents acquired data and its provenance. |
| Validation | Checks defined structural and provenance contracts. |
| Serialization | Produces deterministic JSON representations. |

### Sources and source descriptors

A `Source` identifies an external source independently of its access mechanism.

It contains a stable local identity, provider identifier, human-readable name, and optional endpoint, description, and metadata.

A `SourceDescriptor` describes the characteristics of a source implementation. It does not declare access capabilities or establish that a source is available.

Source identity is not evidence of availability, trustworthiness, or authority.

Endpoints do not contain embedded username or password credentials. HTTP and HTTPS endpoints must include an authority and hostname. Other resource identifiers, including local resource identifiers and non-network schemes, are not restricted to HTTP semantics.

### Structural data descriptors

`DataDescriptor` describes the observable structure of data without assigning domain meaning.

It supports:

- A primary structural classification.
- Additional structural characteristics.
- An ordered collection of field descriptors.
- An optional provider-declared source type.
- An optional collection element type.
- Optional provider-supplied metadata.

`FieldDescriptor` describes an individual field, including its name, neutral value classification, optional provider-declared type, nullability, and metadata.

The distinction between `ValueType` and `source_type` is intentional. A provider may declare a type that SourceKernel does not interpret or normalize into a more specific domain type.

Characteristics are normalized deterministically. Duplicate characteristics are removed and the resulting values are sorted. Field order is preserved.

The descriptors are structural descriptions, not schemas that automatically enforce domain-level semantics.

### Primitives and immutable data

`primitives.py` defines:

- `DataType`: primary structural categories.
- `ValueType`: classifications for individual values.
- `JSONScalar` and `JSONValue`: JSON-compatible type aliases.
- `require_identifier`: non-empty string validation.
- `freeze_json`: recursive conversion to immutable JSON-compatible structures.
- `thaw_json`: conversion back to ordinary dictionaries and lists.

Mappings are represented internally using read-only mapping proxies. Lists and tuples become tuples. Mapping keys must be strings, and non-finite floating-point values are rejected.

Unsupported Python objects are rejected rather than silently converted.

### Capabilities and adapters

Capabilities describe operations an adapter declares that it supports.

A capability declaration does not guarantee that:

- The external source is reachable.
- A particular resource exists.
- Authentication will succeed.
- The operation is authorized.
- An acquisition will succeed.

Adapters provide the provider-specific access implementation. They are registered explicitly.

The core does not discover providers, create provider connections, or manage credentials.

### Registry and client

The adapter registry maintains an explicit collection of known adapters.

It provides deterministic registration, removal, lookup, enumeration, and capability-based selection.

The registry does not execute adapters or establish their operational status.

The source client coordinates acquisition through registered adapters. It provides a common interaction boundary without requiring consuming applications to implement provider-specific logic in their own code.

### Observations and provenance

An observation represents acquired data together with its associated provenance.

Provenance preserves information about the origin and circumstances of an observation. It is not a certification of the source or its contents.

An observation records what was acquired. It does not independently establish that the acquired information is accurate, complete, or current.

### Validation

Validation checks the contracts defined by SourceKernel.

Its purpose is to detect structural inconsistencies and invalid observation or provenance records.

Validation does not:

- Contact external sources.
- Reacquire data.
- Modify recorded observations.
- Infer semantic correctness.
- Resolve conflicting information.
- Establish truth or authority.

### Serialization

Serialization provides deterministic JSON interchange representations for supported SourceKernel structures.

The serialization layer preserves recorded values and provenance without interpreting their meaning.

Unsupported values and invalid serialization inputs are rejected rather than silently discarded or converted.

## Installation

### Requirements

- Python 3.10 or newer.
- No mandatory third-party runtime dependencies.

Install the package from the repository root:

```bash
python -m pip install .
```

For editable development:

```bash
python -m pip install -e .
```

SourceKernel is designed to use the Python standard library for its core functionality.

## Python API

The following examples illustrate the structural interfaces.

### Defining a source

```python
from source_kernel.sources import Source

source = Source(
    source_id="source-001",
    provider="example-provider",
    name="Example Data Source",
    endpoint="https://example.com/api",
    description="An external data source",
    metadata={
        "region": "eu",
        "environment": "development",
    },
)
```

### Describing a source implementation

```python
from source_kernel.sources import SourceDescriptor

source_descriptor = SourceDescriptor(
    provider="example-provider",
    description="Example provider implementation",
    version="1.0",
    metadata={
        "protocol": "https",
    },
)
```

### Describing data structure

```python
from source_kernel.descriptors import (
    DataDescriptor,
    FieldDescriptor,
)
from source_kernel.primitives import (
    DataType,
    ValueType,
)

descriptor = DataDescriptor(
    primary_type=DataType.RECORD,
    characteristics=(
        "ordered",
        "nested",
    ),
    fields=(
        FieldDescriptor(
            name="identifier",
            value_type=ValueType.STRING,
            nullable=False,
        ),
        FieldDescriptor(
            name="measurement",
            value_type=ValueType.DECIMAL,
            nullable=True,
        ),
    ),
    source_type="provider-record",
)
```

### Working with immutable JSON data

```python
from source_kernel.primitives import (
    freeze_json,
    thaw_json,
)

data = {
    "source": "example",
    "measurements": [
        10,
        20,
        30,
    ],
}

frozen = freeze_json(data)

ordinary_data = thaw_json(frozen)
```

The frozen representation cannot be modified through its mapping or sequence interfaces. Thawing produces independent ordinary Python dictionaries and lists.

### Capabilities and adapters

The capability model and adapter interface are separate from source descriptions.

An adapter declares the operations it supports and implements the corresponding access behavior. The registry makes the adapter available to the acquisition client.

Provider-specific acquisition logic remains outside the core structural models.

Consult the corresponding modules for the exact adapter and client interfaces:

- `capabilities.py`
- `adapters.py`
- `registry.py`
- `client.py`

## Command-line interface

SourceKernel provides a minimal command-line interface.

Display general help:

```bash
python -m source_kernel
```

List available capability identifiers:

```bash
python -m source_kernel capabilities
```

The CLI is intentionally small. It does not provide automatic source discovery, provider configuration, or arbitrary external connection execution.

## Package structure

```text
SourceKernel/
├── LICENSE
├── README.md
├── pyproject.toml
├── src/
│   └── source_kernel/
│       ├── __init__.py
│       ├── __main__.py
│       ├── adapters.py
│       ├── capabilities.py
│       ├── cli.py
│       ├── client.py
│       ├── descriptors.py
│       ├── observations.py
│       ├── primitives.py
│       ├── registry.py
│       ├── serialization.py
│       ├── sources.py
│       └── validation.py
└── tests/
    ├── test_adapters.py
    ├── test_capabilities.py
    ├── test_client.py
    ├── test_cli.py
    ├── test_descriptors.py
    ├── test_integration.py
    ├── test_observations.py
    ├── test_primitives.py
    ├── test_registry.py
    ├── test_serialization.py
    ├── test_sources.py
    └── test_validation.py
```

## Testing

SourceKernel uses the standard-library `unittest` framework.

Run the complete test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

Run individual test modules:

```bash
python -m unittest discover -s tests -p "test_primitives.py" -v
python -m unittest discover -s tests -p "test_descriptors.py" -v
python -m unittest discover -s tests -p "test_sources.py" -v
```

The test suite covers the following areas:

| Test module | Coverage |
|---|---|
| `test_primitives.py` | Structural types, identifier validation, immutable JSON handling. |
| `test_descriptors.py` | Field and data descriptor contracts. |
| `test_sources.py` | Source identities, endpoints, metadata, source descriptors. |
| `test_capabilities.py` | Capability declarations and validation. |
| `test_adapters.py` | Adapter interface contracts. |
| `test_registry.py` | Registration, lookup, enumeration, and selection. |
| `test_client.py` | Acquisition client behavior. |
| `test_observations.py` | Observation and provenance structures. |
| `test_validation.py` | Structural and provenance validation. |
| `test_serialization.py` | Deterministic serialization. |
| `test_cli.py` | Command-line behavior. |
| `test_integration.py` | Cross-component integration. |

Tests should use controlled adapters and deterministic fixtures. Unit and integration tests must not accidentally invoke production external services.

No test result is implied by the presence of a test module. Verification should be performed against the actual repository checkout.

## Extension model

SourceKernel is intended to remain independent of provider-specific implementations.

An external integration can implement a SourceKernel adapter and register it with the registry. The integration owns its provider-specific behavior, including:

- Network and protocol handling.
- Authentication and credential retrieval.
- Provider-specific request construction.
- Response handling.
- Provider-specific error translation.
- Resource-specific acquisition logic.

The adapter should return data through the defined SourceKernel interfaces while preserving relevant provenance.

External integrations should not require provider-specific dependencies to be imported by the core package.

This allows different providers and acquisition mechanisms to coexist behind a common interface.

## Design boundary

SourceKernel deliberately separates four questions:

1. **What source is being described?** — Source identity and metadata.
2. **What can an adapter do?** — Capability declarations.
3. **What data was acquired?** — Observations and provenance.
4. **Does the recorded structure satisfy the defined contracts?** — Validation.

These questions are related but not interchangeable.

A registered adapter is not proof of source availability. A declared capability is not proof of successful execution. An observation is not proof of truth. A successful validation is not proof of accuracy.

The consuming system remains responsible for interpreting observations, evaluating source suitability, reconciling evidence, and making decisions.

## Version

**0.1.0 — Research and verification foundation**

The current version establishes the core structural and acquisition interfaces. It is intentionally limited in scope and does not claim to be a complete data integration platform.

## License

SourceKernel is released under the MIT License. See [`LICENSE`](LICENSE) for the full license text.