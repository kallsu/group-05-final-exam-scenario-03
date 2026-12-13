"""Run the target project's real feature, store, rule and simulator code with SQLite."""
import copy,json,sys,uuid
from pathlib import Path
from .cases import FIXTURES,Wrong

class Local:
    mode='logic with temporary SQLite and in-process messages'
    def __init__(self,project,temp):
        sys.path.insert(0,str(Path(project)/'backend-api'))
        from app.city import model,control,store
        self.model,self.control,self.store=model,control,store
        self.run='reference-'+uuid.uuid4().hex[:12]
        self.db=store.Store('sqlite:'+str(Path(temp)/'run.sqlite3'));self.db.initialize()
        self.key=uuid.uuid4().hex;self.gw=uuid.uuid4().hex
        self.env=model.CityEnvironment(self.run,self.key);self.reset()
    def reset(self):
        self.db.reset(self.run);self.env.reset();self.bus=[]
    def publish(self,run,loc,msg):
        self.bus.append(('command',msg.copy()))
        report=self.env.apply(msg,loc)
        if report is not None:
            self.bus.append(('state',report.copy()));self.db.report(run,loc,report,self.key)
    def put(self,p):
        p=dict(p,run_id=self.run);self.env.input(p);ev=self.control.gateway_envelope(p,self.gw)
        self.bus.append(('telemetry',ev.copy()));loc=p['device_id']
        s=self.db.accept(self.run,loc,ev)
        if s=='processed':self.control.apply_rule(self.db,self.run,loc,ev,self.key,self.gw,self.publish)
        return p['event_id']
    def inject(self,fid,eid=None,number=None,drop=None):
        p=copy.deepcopy(FIXTURES[fid])
        if eid:p['event_id']=eid
        if number is not None:
            key=next(k for k in ('value','ambient_light_lux','traffic_count_vehicles_min','pedestrian_count_persons_min','air_quality_index','last_green_phase_s') if k in p)
            p[key]=number
        if drop:p.pop(drop,None)
        return self.put(p)
    def seen(self,kind,eid,n=1):
        matches=[e for t,e in self.bus if t==kind and e.get('source_command_id' if kind=='state' else 'event_id')==eid]
        if len(matches)<n:raise Wrong('Missing observed '+kind+' event '+eid)
        return matches[-1]
    def wait(self,eid,stage):
        if not any(t['stage']==stage for t in self.inspect(eid)['trace']):raise Wrong(f'{eid}: missing stage {stage}')
    def count(self,eid):
        with self.db.tx() as q:
            return tuple(q('SELECT count(*) AS n FROM '+t+' WHERE run_id=? AND event_id=?',(self.run,eid)).fetchone()['n'] for t in ('city_raw','city_readings'))
    def dash(self,loc='LOC-01'):return self.db.dashboard(self.run,loc)
    def state(self,loc='LOC-01'):return self.env.places[loc].copy()
    def inspect(self,eid):return self.db.inspect(self.run,eid)
    def api_event(self,eid):
        try:return 200,self.db.inspect(self.run,eid,public=True)
        except self.store.ReadUnavailable:return 503,{'detail':'City data is temporarily unavailable.'}
    def command(self,action,cid,allowed=True):
        try:
            self.control.request_command(self.db,self.run,'LOC-01',action,cid,allowed,self.key,self.publish)
            return 202
        except self.control.Denied:return 403
        except self.control.Conflict:return 409
    def confirm(self,cid):
        m=next((x for x in self.dash()['commands'] if x['event_id']==cid and x['status']=='confirmed'),None)
        if not m:raise Wrong('No confirmed matching command '+cid)
        return m
    def no_command(self,cid):
        if any(c['event_id']==cid for c in self.dash()['commands']):raise Wrong('Unexpected command '+cid)
    def fault(self,mode,eid='s03-failure-02'):
        kind,switch=mode.split('-');self.db.fault(self.run,kind,(eid if kind=='write' else '*') if switch=='on' else None)
    def fresh(self):return self.put(FIXTURES['S03-X24']['fresh_payload'])
    def seed_air(self):
        for f,loc,val in [('S03-X30','LOC-01',160),('S03-X31','LOC-02',40)]:
            p=FIXTURES[f];self.put({'device_id':loc,'event_id':p['event_id'],'timestamp':p['timestamp'],'sensor_field':'air_quality_index','unit':'AQI','value':val})
    def manual_air(self):
        with self.db.tx() as q:return [dict(r) for r in q("SELECT location,value,unit FROM city_readings WHERE run_id=? AND event_id IN (?,?) ORDER BY location",(self.run,'s03-cost-30','s03-cost-31')).fetchall()]
