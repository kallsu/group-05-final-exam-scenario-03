import test from 'node:test';
import assert from 'node:assert/strict';
import {valueLabel,feedback,airSummary} from '../frontend-web/scripts/city/ui.js';
import health from '../frontend-web/scripts/city/features/health.js';
test('render zero, absent reading and source unit distinctly',()=>{
 assert.equal(valueLabel({value:0,unit:'persons/min'}),'0 persons/min');
 assert.equal(valueLabel(null),'No reading available');
});
test('separate a pending light command from its actual report',()=>{
 assert.equal(feedback('turn lights on',[{action:'turn lights on',status:'pending'}]),'Pending device report');
 assert.equal(feedback('turn lights on',[{action:'turn lights on',status:'confirmed',reported_state:'on'}]),'Confirmed · on');
});
test('show stale and safe timing together',()=>{
 assert.equal(health.value({status:'stale'}),'Stale');assert.match(health.detail(null,{last_safe_green_s:30}),/30 s/);
 assert.match(health.detail(null,{last_safe_green_s:null}),/unknown/);
});
test('two locations remain identifiable',()=>{
 const line=airSummary([['LOC-01',{value:160,unit:'AQI',status:'poor air'}],['LOC-02',{value:40,unit:'AQI',status:'normal'}]]);
 assert.match(line,/LOC-01.*160 AQI.*poor air.*LOC-02.*40 AQI.*normal/);
});
