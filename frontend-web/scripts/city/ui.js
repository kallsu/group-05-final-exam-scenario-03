export function valueLabel(reading){
  return reading?.value == null ? 'No reading available' : String(reading.value)+' '+reading.unit;
}
export function feedback(action, commands){
  const c=commands.find(item=>item.action===action);
  if(!c) return 'No command sent';
  if(c.status==='confirmed') return 'Confirmed · '+c.reported_state;
  return c.status==='pending' ? 'Pending device report' : 'Delivery unknown · inspect the device';
}
export function airSummary(items){
  return items.map(([loc,entry])=>loc+' · '+(entry ? valueLabel(entry)+' · '+entry.status : 'no reading')).join('   |   ');
}
