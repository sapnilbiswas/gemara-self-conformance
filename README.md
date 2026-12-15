# Gemara self-conformance artifacts (draft 0.2.0)

Draft work for the LFX Gemara mentorship application: Gemara applied to itself, for the specification repo
([gemaraproj/gemara](https://github.com/gemaraproj/gemara)) and the SDK ([gemaraproj/go-gemara](https://github.com/gemaraproj/go-gemara)).
These are proposals for mentor review, not agreed project policy.

| File | Gemara artifact | Project work |
|---|---|---|
| 1-guidance-catalog.yaml | GuidanceCatalog | Initiative objectives (7) |
| 2-capability-catalog.yaml | CapabilityCatalog | Initiative features (11) |
| 3-threat-catalog.yaml | ThreatCatalog | Initiative failure modes (9) |
| 4-control-catalog.yaml | ControlCatalog | CI self-check and pre-release requirements (11 controls, 13 assessment requirements) |
| 5-policy.yaml | Policy | Contributor and maintainer requirements (12 constraints) |
| 6-evaluation-log.yaml | EvaluationLog | CI check results (prototype run, 2026-12-15) |
| 7-audit-log.yaml | AuditLog | Prototype pre-release audit composed from the evaluation log |

`drift_sentinel_prototype.py` runs the checks and writes file 6. `audit_composer_prototype.py` builds file 7 from files 4 and 6.
Both are throwaway prototypes, not the planned tools.

## Validate
```
./validate.sh ../gemara     # needs cue v0.15.x, Python 3 with PyYAML, and a checkout of gemaraproj/gemara
```
`cue vet -c -d` checks each file against the real schema. `check_refs.py` then checks what the schema cannot: every
cross-file id resolves, every requirement is evaluated, every failure mode has a control, audit ids are unique and every
finding or gap has a recommendation.

## Prototype results (default branches of both repos, 2026-12-15)
| Control | Result |
|---|---|
| GSC-SCHEMA-01 schemas compile | Passed |
| GSC-SCHEMA-02 breaking-change gate on PRs | Passed |
| GSC-SCHEMA-03 OpenAPI completeness | Not Run (check not built yet; see upstream #473) |
| GSC-SDK-01 SDK tracks latest spec release | **Failed** (pins v1.5.0, latest v1.6.0) |
| GSC-REL-01 workflow dependencies pinned | Passed |
| GSC-REL-02 results retained and published | **Failed** (30-day workflow artifacts only) |
| GSC-REL-03 pre-release audit | Not Run (process not defined yet) |
| GSC-REL-04 workflows run with least privilege | **Failed** (see upstream #732 and PR #733) |
| GSC-PROJ-01 self-assessment completed | **Failed** (both repos say not completed) |
| GSC-PROJ-02 scanner uses current Baseline | Needs Review |
| GSC-PROJ-03 docs match the model | Passed (repos only; website not covered) |

## Caveats
- Validated against the schemas on the spec repo's main branch, not a tagged release module.
- The one-year retention, the controls and the thresholds are proposals for mentor review.
- Checks ran on shallow clones; the website and Baseline catalog currency were not verified.
