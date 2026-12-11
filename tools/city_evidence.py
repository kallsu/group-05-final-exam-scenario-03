"""Prepare editable course records with no invented results, timings or sign-offs."""
import argparse,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sample(name):return json.loads((ROOT/"template"/(name+".example.yml")).read_text(encoding="utf-8-sig"))
def store(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():print("Keep existing",path.relative_to(ROOT));return
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf-8");print("Created draft",path.relative_to(ROOT))
def group_value():
    text=(ROOT/"group.yml").read_text(encoding="utf-8-sig")
    try:return json.loads(text)
    except ValueError:
        import yaml
        return yaml.safe_load(text)
def prepare():
    g=group_value();members=g["members"]
    if len(members)!=5 or any(m["github_username"].startswith("example-") for m in members):
        raise SystemExit("Confirm the five real roster entries in group.yml first.")
    ids={m["github_username"]:str(m["student_id"]) for m in members}
    ev=ROOT/"evidence";blank="DRAFT - replace with your verified observation and committed evidence path."
    group=sample("group-answer")
    def scrub(x):
        if isinstance(x,dict):return {k:scrub(v) if k not in ("id","evidence_refs","startup_refs") else v for k,v in x.items()}
        if isinstance(x,list):return [scrub(v) for v in x]
        if isinstance(x,str):return blank
        return x
    store(ev/"group-answer.yml",scrub(group))
    dg=sample("debugging")
    for e,owner in zip(dg["cases"],["Luke-117","thuhannyisan","Kalyar02","kirabb08"]):
        e.update(student_id=ids[owner],observed=blank,diagnosis=blank,rerun_outcome=blank)
    store(ev/"debugging.yml",dg)
    c=sample("cost-benefit")
    for k in ("baseline","prototype"):
        c[k].update(value=None,kind="measured",source="DRAFT - add actual stopwatch record after running.")
    c.update(difference=None,annual_benefit=None,annual_net_benefit=None,simple_payback_years=None,assumptions=["DRAFT - document the same operator, task and stopwatch procedure."])
    store(ev/"cost-benefit.yml",c)
    for sid in ids.values():
        store(ev/"ai-use"/(sid+".yml"),{"student_id":sid,"entries":[]})
        store(ev/"individual-reflections"/(sid+".yml"),{"student_id":sid,"reflections":[],"ai_entry_ids":[],"integrity_confirmation":False})
def calc():
    def read_number(label):
        v=float(input(label));assert math.isfinite(v) and v>=0,"Use a finite non-negative measurement.";return v
    a=read_number("Observed manual seconds: ");b=read_number("Observed prototype seconds: ")
    h=read_number("Actual development hours: ")
    print(json.dumps({"baseline_s":a,"prototype_s":b,"difference_s":round(b-a,6),"observed_development_hours":h,
                      "annual_net_benefit":None,"simple_payback_years":None},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["prepare","calculate"]);a=p.parse_args()
    prepare() if a.mode=="prepare" else calc()
