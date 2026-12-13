import {valueLabel,feedback,airSummary} from './ui.js';
const names=['lighting','traffic','crossing','air','health'];
const features=[];
for(const n of names){try{features.push((await import('./features/'+n+'.js')).default)}catch{console.warn('City feature unavailable:',n)}}
const byId=id=>document.getElementById(id), elements=new Map();
const loc=byId('location'), token=byId('token'), status=byId('status'), error=byId('error');
let busy=false, version=0;
function tag(type,cls,txt=''){const e=document.createElement(type);if(cls)e.className=cls;e.textContent=txt;return e}
function warn(s){error.hidden=!s;error.textContent=s}
async function data(path,options){
  const r=await fetch('/api/v1/city'+path,{cache:'no-store',...options});
  if(!r.ok)throw new Error(({400:'Invalid request.',403:'Operator permission required.',409:'The action is unavailable for this location.',503:'City data is temporarily unavailable.'})[r.status]||'City request failed.');
  return r.json();
}
async function send(f,btn,text){
  const place=loc.value;btn.disabled=true;
  try{await data('/locations/'+place+'/commands',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token.value.trim()},body:JSON.stringify({command:f.action})});
    text.textContent='Pending device report';await refresh();
  }catch(e){warn(e.message)}finally{btn.disabled=false}
}
for(const f of features){
 const card=tag('article');card.id='card-'+f.key;
 const title=tag('h2','',f.title), value=tag('p','val'),detail=tag('p'),source=tag('p','small'),fb=tag('p','feedback');
 card.append(title,value,detail,source,fb);
 let btn=null;if(f.action){btn=tag('button','',f.button);btn.type='button';btn.addEventListener('click',()=>send(f,btn,fb));card.append(btn)}
 byId('cards').append(card);elements.set(f.key,{value,detail,source,fb,btn});
}
async function refresh(){
 if(busy)return;busy=true;const seq=version,place=loc.value;
 try{
  const [one,two]=await Promise.all(['LOC-01','LOC-02'].map(l=>data('/locations/'+l)));
  if(seq!==version)return;
  const snap=(place==='LOC-01'?one:two);
  byId('overview').textContent=airSummary([['LOC-01',one.readings.air],['LOC-02',two.readings.air]]);
  for(const f of features){
   const e=elements.get(f.key),r=snap.readings[f.key];
   e.value.textContent=f.value?f.value(r,snap):valueLabel(r);e.detail.textContent=f.detail(r,snap);
   e.source.textContent=r?'Source event · '+r.event_id:'Source event unavailable';
   e.fb.textContent=f.action?feedback(f.action,snap.commands):'';
   if(e.btn)e.btn.disabled=!token.value.trim()||snap.readings.health?.status==='stale';
  }
  status.textContent=place+' · latest stored readings';warn('');
 }catch(e){
  if(seq!==version)return;
  warn(e.message);status.textContent=place+' · data unavailable';
  byId('overview').textContent='Temporarily unavailable';
  for(const e of elements.values()){e.value.textContent='Unavailable';e.detail.textContent='';e.source.textContent='';e.fb.textContent='';if(e.btn)e.btn.disabled=true}
 }finally{busy=false;if(seq!==version)refresh()}
}
loc.addEventListener('change',()=>{version++;refresh()});token.addEventListener('input',refresh);
byId('refresh').addEventListener('click',refresh);refresh();setInterval(refresh,2000);
