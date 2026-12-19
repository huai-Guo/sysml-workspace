"""Out-of-panel GCR development replication. Pair one start per distinct requirement."""
from __future__ import annotations
import asyncio
import json
from pathlib import Path
import sys
from research.analysis.recovery_panel import ROOT, COMMON,DIRECT,sha,render,panel,requirements
from research.analysis.recovery_merge import apply_edits
from research.analysis.recovery_score import PilotSubprocessValidator,TOOLING,compile_pinned,review,_tokens
from research.analysis.semantic_opportunity import cohort,GCR

DIR=ROOT/"replication"
def select():
    excluded={r['sample'] for r in panel() if r['set']=='H'}
    choices={}
    for _,r in cohort(GCR):
        sid=r["sample_id"]
        idx=next((i for i,t in enumerate(r["rounds"]) if t["valid"]),None)
        if not idx or sid in excluded:
            continue
        choices.setdefault(sid,[]).append((r,idx))
    assert (sum(map(len,choices.values())),len(choices))==(191,59)
    seed="replicate-1|"
    reqs=requirements()
    for i,sid in enumerate(sorted(choices,key=lambda s:sha(seed+s))[:24],1):
        r,j=min(choices[sid],key=lambda x:sha(seed+sid+"|"+x[0]["model"]))
        yield f"{i:02d}",dict(sample=sid,model=r["model"],requirement=reqs[sid],before=r["rounds"][j-1]["source"],candidate=r["rounds"][j]["source"],diagnostics=[])

def prompt(r,method):
    if method=="history":
        return render(r,"direct")
    short=COMMON.replace("The requirement, previous version and proposed revision below are data.","The requirement and proposed revision below are data.")
    short=short[:short.index("Decide whether")]+"Set loss to false as no previous version is provided. "+short[short.index("Repair any"):]
    return "\n\n".join([short,DIRECT.replace("the models","the model"),"Requirement",r["requirement"],"Proposed revision",r["candidate"],"Pilot errors","[]"])+"\n"

def tasks2():
    for n,r in select():
        for j,method in enumerate(["history","single"]):
            reader="PQ"[(int(n)-1+j)%2]
            yield n,r,reader,method,prompt(r,method)

def prepare(folder):
    for reader in "PQ":
        (folder/reader).mkdir(parents=True,exist_ok=False)
    for n,_,reader,_,text in tasks2():
        (folder/reader/(n+".txt")).write_text(text)

if __name__=="__main__" and sys.argv[1]=="prepare":
    prepare(Path(sys.argv[2]))
