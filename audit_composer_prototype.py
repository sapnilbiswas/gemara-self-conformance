#!/usr/bin/env python3
"""Prototype Audit Composer: turns an EvaluationLog + ControlCatalog into a Gemara AuditLog.
Mapping: Failed -> Finding, Not Run -> Gap, Needs Review -> Observation, Passed -> Strength."""
import yaml, datetime, collections
ev=yaml.safe_load(open("6-evaluation-log.yaml")); cc=yaml.safe_load(open("4-control-catalog.yaml"))
ctl={c["id"]:c for c in cc["controls"]}
TYPE={"Failed":"Finding","Not Run":"Gap","Needs Review":"Observation","Passed":"Strength"}
results=[]; counts=collections.Counter()
for n,e in enumerate(ev["evaluations"],1):
    cid=e["control"]["entry-id"]; t=TYPE[e["result"]]; counts[t]+=1
    evid=[]
    for k,a in enumerate(e["assessment-logs"],1):
        w=a.get("end") or ev["metadata"].get("description","")[:0] or None
        w=(w.strftime("%Y-%m-%dT%H:%M:%SZ") if hasattr(w,"strftime") else w) or "2026-12-15T00:00:00Z"
        evid.append({"id":f"EV-{n:02d}-{k}","type":"EvaluationLog","collected-at":w,"source":{"reference-id":"GEMARA-SELF-EVAL-PROTOTYPE","entry-id":a["requirement"]["entry-id"]}})
    r={"id":f"AR-{n:02d}","title":ctl[cid]["title"],"type":t,"description":e["message"],
       "criteria-reference":{"reference-id":"GEMARA-SELF-CONTROLS","entries":[{"reference-id":cid}]},"evidence":evid}
    if t in ("Finding","Gap"):
        rec=next((a.get("recommendation") for a in ctl[cid]["assessment-requirements"] if a.get("recommendation")),None)
        r["recommendations"]=[{"id":f"REC-{n:02d}","text":rec or f"Resolve {cid} before the release is tagged.","required":True}]
    results.append(r)
doc={"metadata":{"id":"GEMARA-SELF-AUDIT-PROTOTYPE","type":"AuditLog","gemara-version":"1.6.0","version":"0.1.0",
  "description":"Prototype pre-release audit of the Gemara spec repo and go-gemara SDK, composed from the prototype evaluation log.",
  "author":{"id":"audit-composer-prototype","name":"Audit Composer (prototype script)","type":"Software"},
  "mapping-references":[{"id":"GEMARA-SELF-POLICY","title":"Gemara Project Self-Conformance Policy","version":"0.1.0"},
    {"id":"GEMARA-SELF-CONTROLS","title":"Gemara Self-Conformance Controls","version":"0.1.0"},
    {"id":"GEMARA-SELF-EVAL-PROTOTYPE","title":"Prototype self-evaluation log","version":"0.1.0"}]},
 "target":ev["target"],
 "summary":f"Prototype audit of {len(results)} controls: {counts['Strength']} strengths, {counts['Finding']} findings, {counts['Gap']} gaps and {counts['Observation']} observation. A release would be blocked until the findings and gaps are resolved or an exception is recorded.",
 "criteria":[{"reference-id":"GEMARA-SELF-POLICY","remarks":"Policy that sets the audit's scope and gates."},{"reference-id":"GEMARA-SELF-CONTROLS","remarks":"Controls each result is scored against."}],
 "results":results}
yaml.safe_dump(doc,open("7-audit-log.yaml","w"),sort_keys=False,width=100,allow_unicode=True)
print(dict(counts))
