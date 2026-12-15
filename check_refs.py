#!/usr/bin/env python3
"""Cross-file reference check for the Gemara self-conformance artifacts.
cue vet validates each file's shape; this checks that ids referenced across files exist."""
import yaml, sys
L=lambda f: yaml.safe_load(open(f))
g,c,t,k,p,e=[L(f) for f in ("1-guidance-catalog.yaml","2-capability-catalog.yaml","3-threat-catalog.yaml","4-control-catalog.yaml","5-policy.yaml","6-evaluation-log.yaml")]
ids=lambda items:{i["id"] for i in items}
guid=ids(g["guidelines"]); caps=ids(c["capabilities"]); thr=ids(t["threats"])
ctl=ids(k["controls"]); ars={a["id"] for x in k["controls"] for a in x["assessment-requirements"]}
err=[]
def chk(kind,val,pool,where):
    if val not in pool: err.append(f"{where}: {kind} '{val}' not found")
for x in t["threats"]:
    for m in x["capabilities"]:
        for en in m["entries"]: chk("capability",en["reference-id"],caps,x["id"])
for x in k["controls"]:
    for m in x.get("guidelines",[]):
        for en in m["entries"]: chk("guideline",en["reference-id"],guid,x["id"])
    for m in x.get("threats",[]):
        for en in m["entries"]: chk("threat",en["reference-id"],thr,x["id"])
for m in p["imports"]["catalogs"]:
    if m["reference-id"]=="GEMARA-SELF-CONTROLS":
        for cn in m["constraints"]: chk("control",cn["target-id"],ctl,cn["id"])
for o in p["adherence"].get("retention-obligations",[]): chk("requirement",o["implements"]["entry-id"],ars,o["id"])
seen=set()
for ev in e["evaluations"]:
    chk("control",ev["control"]["entry-id"],ctl,ev["name"])
    for a in ev["assessment-logs"]:
        chk("requirement",a["requirement"]["entry-id"],ars,ev["name"]); seen.add(a["requirement"]["entry-id"])
for a in sorted(ars-seen): err.append(f"requirement {a} is never evaluated in the evaluation log")
# every threat should be addressed by some control (coverage)
covered={en["reference-id"] for x in k["controls"] for m in x.get("threats",[]) for en in m["entries"]}
for th in sorted(thr-covered): err.append(f"coverage: threat {th} has no control")
import os
if os.path.exists("7-audit-log.yaml"):
    au=L("7-audit-log.yaml"); rids=set()
    for r in au["results"]:
        for en in r["criteria-reference"]["entries"]: chk("control",en["reference-id"],ctl,r["id"])
        for ev_ in r.get("evidence",[]): chk("requirement",ev_["source"]["entry-id"],ars,r["id"])
        if r["id"] in rids: err.append("duplicate audit result id "+r["id"])
        rids.add(r["id"])
    recs=[x["id"] for r in au["results"] for x in r.get("recommendations",[])]
    if len(recs)!=len(set(recs)): err.append("duplicate recommendation ids in audit log")
    for r in au["results"]:
        if r["type"] in ("Finding","Gap") and not r.get("recommendations"): err.append(r["id"]+": finding or gap without a recommendation")
print("\n".join(err) if err else "all cross-references resolve; every requirement is evaluated; every threat has a control")
sys.exit(1 if err else 0)
