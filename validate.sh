#!/usr/bin/env bash
# Validate the six artifacts against the Gemara schemas, then check cross-file references.
# Usage: ./validate.sh [path-to-gemara-checkout]   (default: ../gemara)
set -euo pipefail
SPEC="${1:-../gemara}"
cd "$(dirname "$0")"
v(){ (cd "$SPEC" && cue vet -c -d "#$2" . "$OLDPWD/$1") && echo "ok  $1  (#$2)"; }
v 1-guidance-catalog.yaml   GuidanceCatalog
v 2-capability-catalog.yaml CapabilityCatalog
v 3-threat-catalog.yaml     ThreatCatalog
v 4-control-catalog.yaml    ControlCatalog
v 5-policy.yaml             Policy
v 6-evaluation-log.yaml     EvaluationLog
v 7-audit-log.yaml          AuditLog
python3 check_refs.py
