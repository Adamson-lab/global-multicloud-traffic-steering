# Global Load Balancing and Traffic Steering Across Clouds

Request-as-code validation, policy rules, Terraform module skeletons, and deterministic `.tfvars.json` compilation for global traffic steering across AWS Global Accelerator, Azure Traffic Manager, and Google Cloud DNS/load balancing.

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Routing global traffic across multiple cloud providers often breaks down when endpoint weights, TTL values, and failover rules are edited in separate consoles without shared validation. This repository defines traffic steering routes as YAML files under `routes/*.yaml`, validates fields and bounds (`weight` in `1..100`, `ttl_seconds` in `5..300`, supported providers and routing policies) via `glbctl`, and compiles deterministic `.tfvars.json` files into `generated/`.

It separates route validation and deterministic compilation from live cloud API calls so teams can review route changes in Git and run local checks without cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Inconsistent traffic weights, overly long TTLs, and unreviewed steering edits across cloud providers |
| Stakeholders | Global network engineers, platform reliability teams, security and release reviewers |
| Drivers | Predictable traffic steering, fast failover bounds, auditable route changes |
| Constraints | Local validation and tests run without cloud credentials; external `terraform`/`tofu` and `opa` binaries are optional |
| Validation scope | Route validation, negative checks, `.tfvars.json` compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### Multicloud Steering Topology

```mermaid
flowchart TB
    subgraph ClientEdge["Global Client Traffic"]
        Clients["Clients and Resolvers"]
    end

    subgraph SteeringPlane["Validation and Compilation"]
        Routes["routes/*.yaml"]
        CLI["glbctl.cli"]
        Chain["SteeringAuditChain"]
        Routes --> CLI
        CLI --> Chain
    end

    subgraph CloudTargets["Multicloud Steering Targets"]
        AWS["aws-global-accelerator"]
        Azure["azure-traffic-manager"]
        GCP["gcp-cloud-dns-glb"]
        Gen["generated/*/*.tfvars.json"]
        CLI --> Gen
        Gen --> AWS
        Gen --> Azure
        Gen --> GCP
    end

    Clients -->|"Anycast / DNS Steering"| AWS
    Clients -->|"Weighted / Failover DNS"| Azure
    Clients -->|"Geo / Latency Routing"| GCP
```

### Validation and Compilation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Dev as Operator or CI
    participant CLI as glbctl.cli
    participant Chain as SteeringAuditChain
    participant Gen as generated/*.tfvars.json

    Dev->>CLI: validate routes/*.yaml
    alt Invalid field or weight/TTL out of range
        CLI-->>Dev: exit 1 with field error
    else Valid route manifest
        CLI->>Gen: write sorted tfvars.json
        CLI->>Chain: append(compiled_route)
        Chain-->>CLI: verified record_hash
        CLI-->>Dev: exit 0 with compilation summary
    end
```

### Route Compilation State Machine

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Validated: validate_route() passes
    Draft --> Rejected: schema or range check fails
    Validated --> Compiled: compile_routes() writes tfvars.json
    Compiled --> Verified: SteeringAuditChain.verify() ok
    Rejected --> [*]
    Verified --> [*]
```

### Manifest Processing Pipeline

```mermaid
flowchart LR
    Yaml["routes/*.yaml"] --> Parser["parse_route_yaml"]
    Parser --> Validator["validate_route"]
    Validator --> Compiler["compile_routes"]
    Compiler --> Tfvars["generated/*/*.tfvars.json"]
    Compiler --> Hasher["SteeringAuditChain"]
```

### Control and IaC Boundaries

```mermaid
flowchart TB
    subgraph ControlBoundary["Repository Control Plane"]
        Cfg["config/steering_defaults.json"]
        Schema["schema/traffic_route.schema.json"]
        Doc["scripts/doctor.py"]
        Policy["policies/traffic_steering.rego"]
    end

    subgraph IaCBoundary["Terraform Modules and Stack"]
        PoolMod["infra/modules/health-weighted-pool"]
        GeoMod["infra/modules/geo-latency-routing"]
        Stack["infra/stacks/global-steering"]
        PoolMod --> Stack
        GeoMod --> Stack
    end

    Doc --> Cfg
    Doc --> Schema
    Policy -.->|"Policy rule reference"| PoolMod
```

Full diagram sources are also saved in `diagrams/` (`01-multicloud-topology.mmd` through `05-control-and-iac-boundaries.mmd`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Route manifest format | YAML files under `routes/*.yaml` validated by `glbctl` | Ad-hoc console edits or untyped JSON snippets |
| Weight and TTL bounds | Enforce `weight` in `1..100` and `ttl_seconds` in `5..300` | Unbounded weights or multi-hour DNS TTLs |
| Compiled artifacts | Write deterministic `.tfvars.json` per provider under `generated/` | Runtime-only generation with no committed output files |
| Audit chain | SHA-256 hash chain in `ledger/steering_chain.py` | Unlinked log entries |

## 5. Scope

- In scope: YAML route parsing, route validation and negative tests, deterministic `.tfvars.json` compilation, SHA-256 audit chain verification, Rego policy definition, Terraform module/stack skeletons, and 48 reference documents under `docs/`.
- Out of scope: live AWS/Azure/GCP API mutations, live BGP or Anycast BGP community announcements, or automated production Terraform apply.
- Assumptions: `routes/*.yaml` manifests use flat `key: value` lines and valid provider/policy identifiers.

## 6. Technology stack and why

| Component | Choice | Why |
| --- | --- | --- |
| Validator and compiler | Python 3.11+ (`glbctl`) | Uses Python standard library (`json`, `hashlib`, `unittest`) with zero external runtime packages |
| Policy rules | Open Policy Agent Rego (`policies/traffic_steering.rego`) | Expresses traffic steering constraints cleanly alongside code |
| IaC modules | Terraform HCL (`infra/modules/*`, `infra/stacks/global-steering`) | Provides standard Terraform module/stack layout for weighted pools and routing policy |
| Documentation set | Markdown under `docs/` (`46` files) | Breaks architecture, ADRs, runbooks, security, steering, observability, and testing into focused files |

## 7. Quick start (no cloud credentials needed)

```bash
git clone https://github.com/Adamson-lab/global-multicloud-traffic-steering && cd global-multicloud-traffic-steering
PYTHONPATH=src python3 -m glbctl.cli validate
PYTHONPATH=src python3 -m glbctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `terraform`/`tofu` and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `routes/` | Multicloud traffic steering manifests (`*.yaml`) |
| `schema/`, `config/` | Route JSON Schema and steering defaults (`steering_defaults.json`) |
| `src/glbctl/` | YAML parser, route validator, and `.tfvars.json` compiler |
| `ledger/` | SHA-256 hash-chained record log (`SteeringAuditChain`) |
| `generated/` | Compiled `.tfvars.json` outputs grouped by cloud steering provider |
| `infra/modules/`, `infra/stacks/` | Terraform modules (`health-weighted-pool`, `geo-latency-routing`) and stack |
| `policies/` | Rego policy rules (`policies/traffic_steering.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`) and evidence runner (`scripts/collect_evidence.py`) |
| `diagrams/`, `docs/` | 5 Mermaid diagram sources and 46 operational/architecture/security/testing docs |
| `tests/` | Unit, negative validation, compilation, tamper-detection, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| Range and schema safety | Reject invalid weights, TTLs, providers, or policies | `test_validate_and_reject_invalid_routes` |
| Determinism | Repeated compiles produce identical `.tfvars.json` output | `test_compile_and_steering_chain` |
| Tamper detection | Mutating a hash-chained record fails `verify()` | `test_yaml_parser_and_chain_tamper_detection` |
| Zero cloud lock-in at test time | Full test suite runs locally without cloud credentials | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- Traffic steering docs: `docs/05-traffic-steering/`
- Observability docs: `docs/06-observability/`
- Testing and chaos docs: `docs/07-testing-and-chaos/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| Route validation and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m glbctl.cli validate` and `tests/test_glbctl.py` |
| Deterministic `.tfvars.json` compilation | Tested | Verified via `PYTHONPATH=src python3 -m glbctl.cli compile` |
| Hash chain tamper detection | Tested | Verified via `tests/test_glbctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `opa eval` against `policies/traffic_steering.rego` | Not run here | Requires `opa` binary in PATH |
| Live AWS, Azure, or GCP traffic steering changes | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_route_yaml` parses flat `key: value` YAML lines and does not parse nested YAML lists or multi-line blocks.
- `SteeringAuditChain` runs in memory during compilation and does not persist state to an external database.
- `infra/modules/*` and `infra/stacks/global-steering` provide Terraform module structure without running live cloud APIs.
- `policies/traffic_steering.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu` and `opa` checks when those binaries are installed.
- Add aggregate weight-sum validation across routes sharing the same hostname.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
