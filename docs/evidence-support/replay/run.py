"""Record genuine per-case observations from the target code, using its SQLite store."""
import copy
import datetime as dt
import json
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
import argparse
import os
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project', type=Path, required=True, help='Checkout containing compose.yaml')
parser.add_argument('--output', type=Path, required=True, help='New or empty folder for this run')
args=parser.parse_args()
ROOT=args.project.expanduser().resolve()
OUT=args.output.expanduser().resolve()
if not (ROOT/'fixtures/scenario-cases.yml').is_file():
    parser.error('Choose the team project root.')
if OUT.exists() and (not OUT.is_dir() or any(OUT.iterdir())):
    parser.error('Choose a new or empty output folder to preserve earlier evidence.')
OUT.mkdir(parents=True,exist_ok=True)
os.environ['GROUP5_PROJECT']=str(ROOT)
from checks.cases import CASES, OWNERS, FIXTURES, exercise
from checks.local import Local

import subprocess
try:
    REV=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
except (OSError, subprocess.SubprocessError):
    REV='Local checkout without verified Git revision'
MODE = 'Local isolated replay with project Python, SQL queries and SQLite; in-process messages and status-code adapter.'
def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n')

def redact(value):
    if isinstance(value, list): return [redact(v) for v in value]
    if isinstance(value, dict):
        return {k:redact(v) for k,v in value.items() if k not in {'signature','authorization','operator_token'}}
    return value

class Recorder(Local):
    def __init__(self, project, directory):
        self.seeds=[]
        self.active=False
        super().__init__(project,directory)
    def reset(self):
        if self.active: self.capture()
        self.run=str(uuid.uuid4())
        self.env=self.model.CityEnvironment(self.run,self.key)
        super().reset()
        self.events=[]
        self.lookups=[]
        self.active=True
    def put(self,payload):
        event=super().put(payload)
        self.events.append(event)
        return event
    def api_event(self,eid):
        status,data=super().api_event(eid)
        self.lookups.append({'utc':utc(),'event':eid,'adapter_status':status,'data':data.get('detail') if status!=200 else (data.get('processed') or {}).get('event_id')})
        return status,data
    def capture(self):
        if not self.events and not self.bus and not self.lookups: return
        records={}
        for eid in dict.fromkeys(self.events):
            inspected=self.inspect(eid)
            if inspected['raw']:
                inspected['raw']['payload']=json.loads(inspected['raw']['payload'])
            records[eid]={'raw_typed_counts':self.count(eid),**inspected}
        self.seeds.append(redact({'run_id':self.run,'ended_utc':utc(),'records':records,
          'model_messages':[{'channel':kind,'payload':p} for kind,p in self.bus],
          'lookup_observations':self.lookups,
          'dashboard_data':{loc:self.dash(loc) for loc in ('LOC-01','LOC-02')},
          'simulator_state':{loc:self.state(loc) for loc in ('LOC-01','LOC-02')}}))

def main():
    data=json.loads((ROOT/'fixtures/scenario-cases.yml').read_text(encoding='utf-8-sig'))
    assert FIXTURES=={x['id']:x['payload'] for x in data['fixtures']}
    matrix=[]
    for n,(title,fixtures,want,_) in enumerate(CASES,1):
        ac=f'AC-{n:02}'
        audit={'check':ac,'name':title,'commit':REV,'environment':MODE,'plan_owner':OWNERS[n-1],'fixtures':fixtures,'expected':want,'passes':[]}
        for pass_no in (1,2):
            with tempfile.TemporaryDirectory() as td:
                checker=Recorder(ROOT,td)
                started=utc()
                try:
                    observed=exercise(n,checker)
                    status='match'
                except Exception as exc:
                    status='review'
                    observed=f'{type(exc).__name__}: {exc}'
                checker.capture()
                audit['passes'].append({'pass':pass_no,'began_utc':started,'ended_utc':utc(),'result':status,'observation':observed,'seeds':checker.seeds})
        save(OUT/'checks'/f'{ac}.json',audit)
        matrix.append({'check':ac,'owner':OWNERS[n-1],'result':[a['result'] for a in audit['passes']],'observed':[a['observation'] for a in audit['passes']],'file':f'checks/{ac}.json'})
    save(OUT/'checks-index.json',{'commit':REV,'mode':MODE,'captured_by':'Automated evidence collection for Group 5. The plan owner field identifies responsibility only.','checks':matrix})
    print([(v['check'],v['result']) for v in matrix])
if __name__=='__main__':main()
