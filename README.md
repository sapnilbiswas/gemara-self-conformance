# Gemara self-conformance artifacts (draft 0.1.0)

`audit_composer_prototype.py` generates 7-audit-log.yaml from files 4 and 6. `drift_sentinel_prototype.py` produced the check results behind file 6.

Gemara applied to itself: the specification repo (gemaraproj/gemara) and the go-gemara SDK.

| File | Gemara artifact | Project work |
|---|---|---|
| 1-guidance-catalog.yaml | GuidanceCatalog | Initiative objectives (7) |
| 2-capability-catalog.yaml | CapabilityCatalog | Initiative features (11) |
| 3-threat-catalog.yaml | ThreatCatalog | Initiative failure modes (9) |
| 4-control-catalog.yaml | ControlCatalog | Requirements for CI self-checks and pre-release steps (10 controls) |
| 5-policy.yaml | Policy | Contributor and maintainer requirements (11 constraints) |
| 6-evaluation-log.yaml | EvaluationLog | CI check results (prototype run, 2026-12-14) |
| 7-audit-log.yaml | AuditLog | Prototype pre-release audit composed from the evaluation log (4 strengths, 3 findings, 2 gaps, 1 observation) |

## Validate
```
./validate.sh ../gemara     # needs cue v0.15.x and a checkout of gemaraproj/gemara
```
`cue vet -c -d` checks each file against the real schema. `check_refs.py` then checks what the schema cannot:
every cross-file id resolves, every requirement is evaluated, every failure mode has a control.

## Prototype results (shallow clones of both repos, default branch)
| Control | Result |
|---|---|
| GSC-SCHEMA-01 schemas compile | Passed |
| GSC-SCHEMA-02 breaking-change gate on PRs | Passed |
| GSC-SCHEMA-03 OpenAPI completeness | Not Run (check not built yet; see upstream #473) |
| GSC-SDK-01 SDK tracks latest spec release | **Failed** (pins v1.5.0, latest v1.6.0) |
| GSC-REL-01 workflow dependencies pinned | Passed (43 references, 0 unpinned) |
| GSC-REL-02 results retained and published | **Failed** (30-day workflow artifacts only; no log published) |
| GSC-REL-03 pre-release audit | Not Run (process not defined yet) |
| GSC-PROJ-01 self-assessment completed | **Failed** (both repos say not completed) |
| GSC-PROJ-02 scanner uses current Baseline | Needs Review (catalog osps-baseline-2026-02, latest not confirmed) |
| GSC-PROJ-03 docs match the model | Passed (repos only; website not covered) |

## Caveats
- Validated against the schemas on the repo's main branch (VERSION file reads v0.17.0-dev), not a tagged release module.
- Retention of one year, controls and thresholds are proposals for mentor review, not agreed policy.
- `drift_sentinel_prototype.py` is a throwaway script that produced the log. The real tool is a project deliverable.
- Checks run on shallow clones; Baseline currency and website docs were not verified.
