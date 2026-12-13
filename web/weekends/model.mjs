export const arrivalYear = r => r.monday.slice(0,4);
export function series(rows, {park, equipment, name}) {
  return rows.filter(r => r.park === park && r.equipment === equipment && r.name === name)
    .sort((a,b) => b.monday.localeCompare(a.monday));
}
export function weekend(monday, offset) {
  const date = new Date(monday + 'T00:00:00Z');
  const when = n => new Date(date.getTime() + (7*offset+n)*86400000)
    .toLocaleDateString('en-CA',{month:'short',day:'numeric',timeZone:'UTC'});
  return when(-3) + ' & ' + when(-2);
}
export function contrast(row) {
  if (!row.adjacent) return 'Too few records for one or both neighbouring weekends. Compare available years below.';
  const diff = row.holiday.days-row.adjacent.days;
  const lead = diff ? Math.abs(diff) + (Math.abs(diff)===1?' day ':' days ') + (diff>0?'earlier':'later') : 'the same number of days ahead';
  return 'Campers booked ' + lead + ' for ' + row.name + ' than for the two nearby weekends combined.'
    .replace('than for',diff ? 'than for' : 'as for');
}
