"""Independent expectations transcribed from Scenario 03. No student observations."""
import json, os
from pathlib import Path
FIXTURES={x['id']:x['payload'] for x in json.loads((Path(os.environ['GROUP5_PROJECT'])/'fixtures'/'scenario-cases.yml').read_text(encoding='utf-8-sig'))['fixtures']}
FEATURES={
 'lighting':('S03-X01','lux',40,'dark','turn lights on','on','street_lights','on'),
 'traffic':('S03-X02','vehicles/min',80,'heavy','extend green phase','green_45_s','green_phase_s',45),
 'crossing':('S03-X03','persons/min',20,'busy','extend crossing phase','crossing_30_s','crossing_s',30),
 'air':('S03-X04','AQI',160,'poor air','show poor-air warning','warning','display','warning')}
# Title, fixtures, observable pass condition, first place to inspect if different.
CASES=[
 ('Phone reading','X20','LOC-01 shows s03-trace-01 and 40 lux. The raw and processed counts are 1 each.','Compare the source ID at the observer, raw store, typed row and phone.'),
 ('Turn street lights on','X01','40 lux remains visible. The command reports on and the simulated lights are on.','Check the operator permission, matching command ID and device state.'),
 ('Extend the green phase','X02','80 vehicles/min leads to green_45_s and a 45-second green phase.','Keep the input count separate from the reported duration.'),
 ('Extend the crossing','X03','20 persons/min leads to crossing_30_s and a 30-second crossing.','Check the pedestrian unit and which simulated actuator changed.'),
 ('Lighting threshold','X05','49 lux turns lights on. On a fresh seed, 50 lux leaves them off.','Use a strict below-50 rule and a fresh state for each boundary.'),
 ('Traffic threshold','X06','60 vehicles/min leaves green at 30 s. At 61, green becomes 45 s.','Use a strict above-60 comparison and wait for the state report.'),
 ('Crossing threshold','X07','15 persons/min leaves the seeded crossing unchanged. At 16, it becomes 30 s.','Use a strict above-15 comparison and reset between cases.'),
 ('Show the poor-air warning','X04','160 AQI remains visible. The public display reports warning and shows it.','Check the per-location AQI lookup and the display actuator.'),
 ('AQI threshold','X08','149 AQI leaves the display clear. 150 and 160 produce a warning.','The threshold includes 150. Make sure both candidate runs start clear.'),
 ('Stale link and last safe phase','X09','Stale remains visible alongside the last safe 30 s. A new command is blocked.','Keep historical timing visible without accepting new control on a stale link.'),
 ('Command feedback','X22','A viewer is denied. A permitted lights-on command has a matching on report and effect.','Correlate the run, location, source command ID, reported state and effect.'),
 ('Reject malformed readings','X21','Malformed and missing numeric values are rejected. Both database counts stay zero.','Validate before the raw commit and capture the rejection reason.'),
 ('Ignore duplicate delivery','X23','Two deliveries of s03-failure-01 produce one raw row, one typed row and a duplicate trace.','Check the unique run/source-ID key and the duplicate branch.'),
 ('Recover from a failed write','X24','The failed ID stays raw-only (1/0). The fresh ID has both records (1/1).','Inspect both IDs after restoring writes. A fresh success cannot establish a replay.'),
 ('Reject invalid numeric input','X25','The invalid light value has a rejection reason and raw/typed counts of 0/0.','Inspect the invalid value before converting or storing it.'),
 ('Read outage and recovery','X26','The API returns a safe 503 during the fault. The same original event is readable after recovery.','Confirm the same ID before and after. Look for leaked database detail in the error.'),
 ('Compare task times','X30 + X31','Both methods identify LOC-01 (160 AQI) vs LOC-02 (40 AQI). Timing requires a person.','Use the same operator, task and stopwatch. Calculate prototype minus manual.')]
OWNERS=['Luke-117','Luke-117','thuhannyisan','Kalyar02','Luke-117','thuhannyisan','Kalyar02','charlie-dd','charlie-dd','kirabb08','kirabb08','Kalyar02','Luke-117','thuhannyisan','Kalyar02','kirabb08','charlie-dd']
MANUAL={1:'At a named 390 px portrait profile verify the location, ID, value, status and no horizontal scroll or clipping.',2:'Tap the lights-on control in that same phone viewport and verify visible feedback.',16:'Check the readable safe error and restored event in that same phone profile.',17:'Measure the same operator reaching the correct location by manual lookup and by dashboard. Record both seconds and the signed difference.'}
class Wrong(Exception): pass
def eq(label,got,want):
    if got!=want:raise Wrong(f"{label}: expected {want!r}, observed {got!r}")
def only(x,what):
    if not x:raise Wrong(what)

def prove_read(io,key,fid):
    _,unit,val,status,*_=FEATURES[key];eid=io.inject(fid)
    io.wait(eid,'processed');raw,typed=io.count(eid);eq('raw / processed row counts',(raw,typed),(1,1))
    r=io.dash()['readings'][key];eq('dashboard ID/value/unit/status',(r['event_id'],r['value'],r['unit'],r['status']),(eid,val,unit,status))
    e=io.inspect(eid);payload=e['raw']['payload'];payload=json.loads(payload) if isinstance(payload,str) else payload
    eq('raw source/value',(payload['event_id'],payload['value']),(eid,val))
    eq('typed value/unit',(e['processed']['value'],e['processed']['unit']),(val,unit))
    io.seen('telemetry',eid);return eid

def exercise(n,io):
    if n==1:
        eid=prove_read(io,'lighting','S03-X20');code,e=io.api_event(eid)
        eq('lookup status',code,200);eq('lookup source',e['processed']['event_id'],'s03-trace-01')
        return 's03-trace-01 · 40 lux · raw 1 / typed 1'
    if n in (2,3,4,8):
        key={2:'lighting',3:'traffic',4:'crossing',8:'air'}[n]
        fid,unit,val,_,action,rep,attr,effect=FEATURES[key]
        prove_read(io,key,fid);cid=f'case-{n}-command';eq('command accepted',io.command(action,cid),202)
        c=io.confirm(cid);eq('reported state',c['reported_state'],rep);eq('device effect',io.state()[attr],effect)
        msg=io.seen('state',cid);eq('reported command ID',msg['source_command_id'],cid);io.seen('command',cid)
        return f'{val} {unit} · {rep} · {attr} = {effect}'
    if n in (5,6,7,9):
        key={5:'lighting',6:'traffic',7:'crossing',9:'air'}[n]
        vals={5:[(50,False),(49,True),(40,True)],6:[(60,False),(61,True),(80,True)],7:[(15,False),(16,True),(20,True)],9:[(149,False),(150,True),(160,True)]}[n]
        fid={5:'S03-X05',6:'S03-X06',7:'S03-X07',9:'S03-X08'}[n]
        _,unit,_,active,action,report,attr,on=FEATURES[key];texts=[]
        for val,hit in vals:
            io.reset();before=io.state()[attr];eid=io.inject(fid,number=val);io.wait(eid,'processed')
            eq('reading status',io.dash()['readings'][key]['status'],active if hit else 'normal')
            if hit:
                cid='rule-'+eid;eq('reported rule result',io.confirm(cid)['reported_state'],report);io.seen('state',cid)
            else:io.no_command('rule-'+eid)
            after=io.state()[attr];eq('effect',after,on if hit else before)
            texts.append(f'{val} {unit} → {after}')
        return ' / '.join(texts)
    if n==10:
        eid=io.inject('S03-X09');io.wait(eid,'processed');d=io.dash()
        eq('link status',d['readings']['health']['status'],'stale');eq('last safe green',d['last_safe_green_s'],30)
        eq('new control on stale link',io.command('turn lights on','blocked-stale'),409)
        eq('simulated green',io.state()['green_phase_s'],30)
        return 'stale · last safe 30 s · new command 409'
    if n==11:
        eq('viewer request',io.command('turn lights on','viewer-test',False),403)
        cid='s03-command-01';eq('operator request',io.command('turn lights on',cid),202)
        eq('confirmed command',io.confirm(cid)['reported_state'],'on');msg=io.seen('state',cid)
        eq('report ID',msg['source_command_id'],cid);eq('device illumination',io.state()['street_lights'],'on')
        return 'viewer 403 · operator 202 · matched on · simulated lights on'
    if n in (12,15):
        tests=[('S03-X21',None,None),('S03-X03','s03-check-missing','value')] if n==12 else [('S03-X25',None,None)]
        for f,e,drop in tests:
            eid=io.inject(f,eid=e,drop=drop);io.wait(eid,'rejected');eq('rejected counts',io.count(eid),(0,0))
            only(any(t['stage']=='rejected' and t['detail'] for t in io.inspect(eid)['trace']),'No rejection reason')
        return 'rejected with reason · raw 0 / typed 0'
    if n==13:
        eid=io.inject('S03-X23');io.wait(eid,'processed');io.inject('S03-X23');io.wait(eid,'duplicate');eq('duplicate counts',io.count(eid),(1,1))
        io.seen('telemetry',eid,2);eq('duplicate side effect',io.dash()['commands'],[])
        return '2 deliveries · raw 1 / typed 1 · duplicate recorded · no extra action'
    if n==14:
        old='s03-failure-02';fresh=old+'-fresh';eq('initial old',io.count(old),(0,0));eq('initial fresh',io.count(fresh),(0,0))
        io.fault('write-on',old)
        try:io.inject('S03-X24');io.wait(old,'write_failed')
        finally:io.fault('write-off',old)
        eq('original after restoring writes',io.count(old),(1,0));io.fresh();io.wait(fresh,'processed')
        eq('new after restore',io.count(fresh),(1,1));eq('old after fresh',io.count(old),(1,0))
        io.seen('telemetry',old);io.seen('telemetry',fresh)
        return 'original raw 1 / typed 0 · fresh raw 1 / typed 1'
    if n==16:
        eid=io.inject('S03-X26');io.wait(eid,'processed');eq('before failure',io.api_event(eid)[0],200)
        io.fault('read-on')
        try:
            code,r=io.api_event(eid);eq('read fault HTTP status',code,503)
            eq('safe message',r.get('detail'),'City data is temporarily unavailable.')
        finally:io.fault('read-off')
        code,r=io.api_event(eid);eq('restored status',code,200);eq('restored same source',r['processed']['event_id'],eid)
        return 'same source s03-failure-04 · 200 → 503 → 200'
    if n==17:
        io.seed_air();io.wait('s03-cost-30','processed');io.wait('s03-cost-31','processed')
        actual=sorted((r['location'],r['value'],r['unit']) for r in io.manual_air())
        eq('manual lookup results',actual,[('LOC-01',160,'AQI'),('LOC-02',40,'AQI')])
        for loc,val,expected in [('LOC-01',160,'poor air'),('LOC-02',40,'normal')]:
            r=io.dash(loc)['readings']['air'];eq(loc+' dashboard',(r['value'],r['status']),(val,expected))
        return 'manual and dashboard agree · LOC-01 160 AQI, LOC-02 40 AQI · seconds unmeasured'
    raise ValueError(n)
