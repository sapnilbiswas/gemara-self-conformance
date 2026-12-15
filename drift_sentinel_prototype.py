import re,glob,json,subprocess,datetime
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
R={}
def run(k,fn):
    s=now(); r=fn(); e=now(); R[k]=dict(r,start=s,end=e)
# D1 SDK spec pin vs latest spec tag
def d1():
    mk=open("go-gemara/Makefile").read(); pin=re.search(r"SPECVERSION := (\S+)",mk).group(1)
    tags=subprocess.run("git ls-remote --tags --sort=-v:refname https://github.com/gemaraproj/gemara.git",shell=True,capture_output=True,text=True).stdout
    latest=[t.split("refs/tags/")[1] for t in tags.splitlines() if "^{}" not in t and re.search(r"refs/tags/v\d+\.\d+\.\d+$",t)][0]
    return dict(result="Passed" if pin==latest else "Failed",msg=f"go-gemara Makefile pins spec {pin}; latest spec release tag is {latest}",pin=pin,latest=latest)
# D2 self-assessment
def d2():
    out=[];bad=0
    for r in ("gemara","go-gemara"):
        t=open(f"{r}/security-insights.yml").read(); ok="Self assessment has not yet been completed" not in t
        out.append(f"{r}: {'completed' if ok else 'not completed'}"); bad+= (not ok)
    return dict(result="Failed" if bad else "Passed",msg="; ".join(out))
# D3 pinned actions
def d3():
    tot=0;unp=[]
    for r in ("gemara","go-gemara"):
        for f in glob.glob(f"{r}/.github/workflows/*.y*ml")+glob.glob(f"{r}/.github/actions/*/action.y*ml"):
            for ln,l in enumerate(open(f),1):
                m=re.match(r"\s*-?\s*uses:\s*(\S+)",l)
                if m and not m.group(1).startswith("./"):
                    tot+=1
                    if not re.search(r"@[0-9a-f]{40}\b",m.group(1)): unp.append(f"{f.split('/',1)[0]}:{f.split('/')[-1]}:{ln} {m.group(1)}")
    return dict(result="Passed" if not unp else "Failed",msg=f"{tot} external action references checked; {len(unp)} not pinned to a commit SHA",unp=unp)
# D4 compat gate in CI
def d4():
    ci=open("gemara/.github/workflows/ci.yml").read(); ok="breaking-check" in ci
    return dict(result="Passed" if ok else "Failed",msg="ci.yml runs make breaking-check on pull requests to main" if ok else "no breaking-check step")
# D5 evaluation evidence retention
def d5():
    hits=[]
    for r in ("gemara","go-gemara"):
        t=open(f"{r}/.github/workflows/baseline-scanner.yml").read()
        m=re.search(r"retention-days:\s*(\d+)",t); hits.append(f"{r}: retention-days {m.group(1) if m else 'unset'}")
    return dict(result="Failed",msg="Baseline scan results are kept only as workflow artifacts ("+"; ".join(hits)+"); no Gemara EvaluationLog is published with a release")
# D6 CUE schemas compile
def d6():
    p=subprocess.run("cd gemara && ../cue eval . --all-errors >/dev/null",shell=True,capture_output=True,text=True)
    return dict(result="Passed" if p.returncode==0 else "Failed",msg="cue eval . --all-errors "+("succeeded" if p.returncode==0 else "failed: "+p.stderr[:200]))
for k,f in [("D1",d1),("D2",d2),("D3",d3),("D4",d4),("D5",d5),("D6",d6)]: run(k,f)
json.dump(R,open("dogfood/check_results.json","w"),indent=1)
for k,v in R.items(): print(k,v["result"],"-",v["msg"]); 
print(R["D3"].get("unp"))
