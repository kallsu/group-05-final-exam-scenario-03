"""Set the course roster after the five members have verified their own IDs."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];p=ROOT/"group.yml"
def main():
    try:g=json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError:raise SystemExit("This file already uses hand-edited YAML. Follow the guide’s group.yml checklist; no file was changed.")
    group=input("Exact course group_id (for example group-05, confirm from roster): ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+",group):raise SystemExit("Use the actual course group ID.")
    people=[]
    for name in ["Luke-117","thuhannyisan","Kalyar02","charlie-dd","kirabb08"]:
        sid=input("Verified student ID for "+name+": ").strip()
        if not re.fullmatch(r"\d{4,20}",sid) or sid in [m["student_id"] for m in people]:raise SystemExit("Enter five distinct verified student IDs. No file was changed.")
        people.append({"student_id":sid,"github_username":name})
    g.update(group_id=group,scenario_id="S03",members=people)
    services=g["runtime"]["services"]
    for name in ("city-ingest","city-simulator"):
        if name not in services:services.append(name)
    ft=g["commands"]["frontend_tests"]
    if "tests/test_city_frontend.mjs" not in ft:ft.append("tests/test_city_frontend.mjs")
    if input("Write the verified roster and test settings to group.yml? Type YES: ")!="YES":raise SystemExit("No changes.")
    p.write_text(json.dumps(g,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
