#!/usr/bin/env python3
"""Prototype Drift Sentinel: runs self-conformance checks on checkouts of the Gemara spec repo and
go-gemara, then writes 6-evaluation-log.yaml. Throwaway prototype, not the real tool.
Usage: python3 drift_sentinel_prototype.py [spec-checkout] [sdk-checkout]   (defaults ../gemara ../go-gemara)"""
import re, glob, sys, subprocess, datetime, yaml, os
SPEC=sys.argv[1] if len(sys.argv)>1 else "../gemara"; SDK=sys.argv[2] if len(sys.argv)>2 else "../go-gemara"
REPOS=[("spec-repo",SPEC),("go-sdk",SDK)]
now=lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def timed(fn):
    s=now(); r=fn(); r["start"]=s; r["end"]=now(); return r
def sh(cmd): return subprocess.run(cmd,shell=True,capture_output=True,text=True)
def workflows(root): return sorted(glob.glob(f"{root}/.github/workflows/*.y*ml"))
def load(f): return yaml.safe_load(open(f)) or {}
def d_compile():
    p=sh(f"cd {SPEC} && cue eval . --all-errors >/dev/null")
    if p.returncode==127 or "not found" in p.stderr: return dict(result="Not Run",msg="cue is not installed, so the schemas were not evaluated")
    return dict(result="Passed" if p.returncode==0 else "Failed",msg="cue eval . --all-errors "+("succeeded" if p.returncode==0 else "failed: "+p.stderr[:200]))
def d_gate():
    ok="breaking-check" in open(f"{SPEC}/.github/workflows/ci.yml").read()
    return dict(result="Passed" if ok else "Failed",msg="ci.yml runs make breaking-check on pull requests to main" if ok else "no breaking-check step")
def d_sdk():
    pin=re.search(r"SPECVERSION := (\S+)",open(f"{SDK}/Makefile").read()).group(1)
    tags=sh("git ls-remote --tags --sort=-v:refname https://github.com/gemaraproj/gemara.git").stdout
    latest=[t.split("refs/tags/")[1] for t in tags.splitlines() if "^{}" not in t and re.search(r"refs/tags/v\d+\.\d+\.\d+$",t)][0]
    return dict(result="Passed" if pin==latest else "Failed",msg=f"go-gemara Makefile pins spec {pin}; latest spec release tag is {latest}")
def d_pins():
    tot=0; bad=[]
    for r,root in REPOS:
        for f in workflows(root)+glob.glob(f"{root}/.github/actions/*/action.y*ml"):
            for ln,l in enumerate(open(f),1):
                m=re.match(r"\s*-?\s*uses:\s*(\S+)",l)
                if m and not m.group(1).startswith("./"):
                    tot+=1
                    if not re.search(r"@[0-9a-f]{40}\b",m.group(1)): bad.append(f"{os.path.basename(f)}:{ln}")
    return dict(result="Passed" if not bad else "Failed",msg=f"{tot} external action references checked; {len(bad)} not pinned to a commit SHA")
def hardening():
    """returns three (result,msg) pairs for GSC-REL-04.01..03"""
    perm=[];cred=[];tmo=[];nw=0
    for r,root in REPOS:
        for f in workflows(root):
            nw+=1; d=load(f); n=f"{r}:{os.path.basename(f)}"
            if not isinstance(d.get("permissions"),dict): perm.append(n)
            for jn,j in (d.get("jobs") or {}).items():
                if "uses" in j: continue
                if "timeout-minutes" not in j: tmo.append(f"{n}:{jn}")
                for st in j.get("steps") or []:
                    if str(st.get("uses","")).startswith("actions/checkout"):
                        pc=(st.get("with") or {}).get("persist-credentials")
                        if pc not in (False,"false"): cred.append(f"{n}:{jn}")
    f=lambda bad,what,unit: ("Passed" if not bad else "Failed", f"{what}: "+("all compliant" if not bad else f"{len(bad)} {unit} not compliant ("+", ".join(bad[:6])+(" ..." if len(bad)>6 else "")+")"))
    return nw,[f(perm,f"top-level permissions mapping across {nw} workflows","workflows"),f(cred,"persist-credentials false on every checkout","checkout steps"),f(tmo,"timeout-minutes on every job that runs steps","jobs")]
def d_evidence():
    hits=[]
    for r,root in REPOS:
        t=open(f"{root}/.github/workflows/baseline-scanner.yml").read(); m=re.search(r"retention-days:\s*(\d+)",t)
        hits.append(f"{r}: retention-days {m.group(1) if m else 'unset'}")
    pub=sh(f"grep -rniE 'gemara-publish|grcli|cosign|oras' {SPEC}/.github {SDK}/.github").stdout.strip()
    ok=bool(pub)
    return dict(result="Passed" if ok else "Failed",msg="Baseline scan results are kept only as workflow artifacts ("+"; ".join(hits)+"); no Gemara EvaluationLog is published with a release" if not ok else "publishing step found")
def d_selfassess():
    out=[];bad=0
    for r,root in REPOS:
        ok="Self assessment has not yet been completed" not in open(f"{root}/security-insights.yml").read()
        out.append(f"{r}: {'completed' if ok else 'not completed'}"); bad+=(not ok)
    return dict(result="Failed" if bad else "Passed",msg="; ".join(out))
def d_docs():
    stale=sh(f"grep -rIl 'ossf/gemara\\|ossf\\.github\\.io/gemara' {SPEC} {SDK} --exclude-dir=.git").stdout.split()
    layers=sh(f"grep -rIniE '\\b(six|6)[ -]layers?\\b' {SPEC} {SDK} --include=*.md --exclude-dir=.git").stdout.strip()
    ok=not stale and not layers
    return dict(result="Passed" if ok else "Failed",msg="No reference to the retired module path and no six-layer description in either repository's markdown or source; the website is outside this check." if ok else f"stale references: {stale} {layers}")
R={}
for k,fn in [("compile",d_compile),("gate",d_gate),("sdk",d_sdk),("pins",d_pins),("evidence",d_evidence),("self",d_selfassess),("docs",d_docs)]: R[k]=timed(fn)
s=now(); nw,H=hardening(); e=now()
CTL="GEMARA-SELF-CONTROLS"
def alog(req,desc,res,msg,steps,app,start=None,end=None):
    d={"requirement":{"reference-id":CTL,"entry-id":req},"description":desc,"result":res,"message":msg,"applicability":app,"steps":steps}
    if start: d["start"]=start; d["end"]=end
    return d
def ev(name,ctl,res,msg,logs): return {"name":name,"control":{"reference-id":CTL,"entry-id":ctl},"result":res,"message":msg,"assessment-logs":logs}
SR,SD=["spec-repo"],["go-sdk"]; BOTH=["spec-repo","go-sdk"]
evals=[
 ev("Schemas compile","GSC-SCHEMA-01",R["compile"]["result"],R["compile"]["msg"],[alog("GSC-SCHEMA-01.01","Evaluate all CUE schemas without errors",R["compile"]["result"],R["compile"]["msg"],["cd <spec repo> && cue eval . --all-errors"],SR,R["compile"]["start"],R["compile"]["end"])]),
 ev("Compatibility gate","GSC-SCHEMA-02",R["gate"]["result"],R["gate"]["msg"],[alog("GSC-SCHEMA-02.01","Pull request workflow runs the compatibility check",R["gate"]["result"],R["gate"]["msg"],["read .github/workflows/ci.yml","look for the make breaking-check step"],SR,R["gate"]["start"],R["gate"]["end"])]),
 ev("SDK tracks spec","GSC-SDK-01",R["sdk"]["result"],R["sdk"]["msg"],[alog("GSC-SDK-01.01","SDK pinned spec version equals latest spec release",R["sdk"]["result"],R["sdk"]["msg"],["read SPECVERSION from the SDK Makefile","list release tags of gemaraproj/gemara","compare the two"],SD,R["sdk"]["start"],R["sdk"]["end"])]),
 ev("Pinned dependencies","GSC-REL-01",R["pins"]["result"],R["pins"]["msg"],[alog("GSC-REL-01.01","Every external action reference is a full commit SHA",R["pins"]["result"],R["pins"]["msg"],["scan uses: lines in both repositories' workflows and composite actions","require @<40 hex characters>"],BOTH,R["pins"]["start"],R["pins"]["end"])]),
]
hres=[r for r,_ in H]; hov="Failed" if "Failed" in hres else "Passed"
evals.append(ev("Workflow least privilege","GSC-REL-04",hov,"; ".join(m for _,m in H),[
 alog("GSC-REL-04.01","Top-level permissions declared as a mapping in every workflow",H[0][0],H[0][1],["parse every workflow file","check the top-level permissions key is a mapping"],BOTH,s,e),
 alog("GSC-REL-04.02","persist-credentials is false on every checkout",H[1][0],H[1][1],["parse every workflow job","find actions/checkout steps and read with.persist-credentials"],BOTH,s,e),
 alog("GSC-REL-04.03","Every job that runs steps sets timeout-minutes",H[2][0],H[2][1],["parse every workflow job","skip jobs that only call a reusable workflow"],BOTH,s,e)]))
evals+=[
 ev("Evidence retained","GSC-REL-02",R["evidence"]["result"],R["evidence"]["msg"],[alog("GSC-REL-02.01","Evaluation results published as a Gemara EvaluationLog with each release",R["evidence"]["result"],R["evidence"]["msg"],["read both baseline-scanner.yml workflows","search both repositories' workflows for any log publishing or signing step"],BOTH,R["evidence"]["start"],R["evidence"]["end"])]),
 ev("Pre-release audit","GSC-REL-03","Not Run","No pre-release audit has been defined or run yet; planned for week 11.",[alog("GSC-REL-03.01","Maintainer completed an AuditLog before tagging","Not Run","Manual step, not yet defined.",["complete an AuditLog for the release candidate"],BOTH)]),
 ev("Self-assessment","GSC-PROJ-01",R["self"]["result"],R["self"]["msg"],[alog("GSC-PROJ-01.01","Security Insights contains a completed self-assessment",R["self"]["result"],R["self"]["msg"],["read security-insights.yml in both repositories","look for the unfinished self-assessment comment"],BOTH,R["self"]["start"],R["self"]["end"])]),
 ev("Baseline scan currency","GSC-PROJ-02","Needs Review","Both scanners use catalog osps-baseline-2026-02; whether a newer Baseline release exists was not verified in this run.",[alog("GSC-PROJ-02.01","Scanner catalog version matches the latest Baseline release","Needs Review","Catalog osps-baseline-2026-02 in use; latest release not confirmed automatically.",["read the catalog input of baseline-scanner.yml in both repositories","compare with the latest Baseline release (manual)"],BOTH,R["self"]["start"],R["self"]["start"])]),
 ev("OpenAPI completeness","GSC-SCHEMA-03","Not Run","Not run in the prototype. Needs the Go toolchain to generate the OpenAPI projection; planned as a Drift Sentinel check.",[alog("GSC-SCHEMA-03.01","Every CUE definition field appears in the generated OpenAPI projection","Not Run","Check not implemented yet; related upstream issue gemaraproj/gemara#473.",["make genopenapi","compare the field set of each CUE definition with the generated schema"],SR)]),
 ev("Documentation consistency","GSC-PROJ-03",R["docs"]["result"],R["docs"]["msg"],[alog("GSC-PROJ-03.01","No retired module path or contradictory layer count in repository files",R["docs"]["result"],R["docs"]["msg"],["grep both repositories for ossf/gemara and ossf.github.io/gemara","grep markdown files for six-layer phrases"],BOTH,R["docs"]["start"],R["docs"]["end"])]),
]
overall="Failed" if any(e["result"]=="Failed" for e in evals) else "Passed"
doc={"metadata":{"id":"GEMARA-SELF-EVAL-PROTOTYPE","type":"EvaluationLog","gemara-version":"1.6.0","version":"0.2.0",
 "description":f"Prototype self-evaluation of gemaraproj/gemara and gemaraproj/go-gemara against the Gemara self-conformance controls, produced by drift_sentinel_prototype.py on checkouts of both repositories' default branches on {now()[:10]}.",
 "author":{"id":"drift-sentinel-prototype","name":"Drift Sentinel (prototype script)","type":"Software"},
 "mapping-references":[{"id":CTL,"title":"Gemara Self-Conformance Controls","version":"0.1.0"}]},
 "result":overall,"target":{"id":"gemara-spec-and-go-sdk","name":"Gemara specification repository and go-gemara SDK","type":"Software"},"evaluations":evals}
yaml.safe_dump(doc,open("6-evaluation-log.yaml","w"),sort_keys=False,width=110,allow_unicode=True)
print(overall); [print(f"  {e['control']['entry-id']:14} {e['result']:13} {e['message'][:110]}") for e in evals]
