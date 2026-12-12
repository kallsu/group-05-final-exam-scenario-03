export default {
  key:'health', title:'Connection and safe timing',
  value(reading){return reading ? (reading.status==='stale'?'Stale':'Online') : 'Unknown'},
  detail(reading,snapshot){
    const t=snapshot.last_safe_green_s;
    return t==null ? 'Last safe green phase unknown' : 'Last safe green phase '+t+' s';
  }
};
