import {arrivalYear, series, weekend, contrast} from './model.mjs';
const $ = id => document.getElementById(id);
const fields = ['park','equipment','name','year'];
const current = () => Object.fromEntries(fields.map(k=>[k,$(k).value]));
const add = (root,tag,text) => {
  const child = document.createElement(tag);
  child.textContent = text;
  root.append(child);
  return child;
};
const count = n => n.toLocaleString('en-CA');
function options(k, values, def) {
  $(k).replaceChildren(...values.map(s=>new Option(s,s)));
  if (values.includes(def)) $(k).value = def;
}
function cards(row) {
  $('story').textContent = row.park + ' · ' + arrivalYear(row) + ' · ' + contrast(row);
  $('cards').replaceChildren();
  for (const [label, stats, offset] of [['Week before',row.previous,-1],[row.name,row.holiday,0],['Week after',row.following,1]]) {
    const card = add($('cards'),'div','');
    add(card,'b',label);
    add(card,'small',weekend(row.monday,offset));
    if (stats) {
      add(card,'strong',stats.days+(stats.days===1?' day':' days'));
      add(card,'small','Median lead · '+count(stats.n)+' bookings');
      add(card,'small','Middle half · '+stats.low+'–'+stats.high+' days');
    } else add(card,'p','Fewer than five stays or no records.');
  }
  if (row.adjacent) $('story').textContent += ' Median lead times were '+row.holiday.days+' and '+row.adjacent.days+' days respectively.';
}
function chart(rows) {
  const max = Math.max(1,...rows.map(r=>Math.max(r.holiday.days,r.adjacent?.days||0)));
  $('series').replaceChildren();
  $('long').textContent = $('name').value;
  for (const r of rows) {
    const btn=add($('series'),'button','');
    btn.type='button';
    btn.value=arrivalYear(r);
    add(btn,'strong',btn.value);
    const group=add(btn,'span','');
    for (const obj of [r.holiday,r.adjacent]) {
      const line = add(group,'i','');
      line.style.width = ((obj?.days||0)/max*100)+'%';
    }
    add(btn,'span',r.holiday.days+' vs '+(r.adjacent?.days??'—'));
    btn.setAttribute('aria-label',btn.value+', '+r.name+' '+r.holiday.days+' days, nearby weekends '+(r.adjacent?r.adjacent.days+' days':'unavailable'));
    btn.onclick=()=>{
      $('year').value=btn.value;
      selectYear(rows);
      $('story').scrollIntoView({block:'center'});
    };
  }
}
function selectYear(rows) {
  const row=rows.find(r=>arrivalYear(r)===$('year').value);
  $('plots').hidden=!row;
  if (row) {
    cards(row);
    for (const b of $('series').children) b.setAttribute('aria-pressed',b.value===$('year').value);
  } else $('story').textContent='Too few bookings for this combination. Try a different park or equipment type.';
  const path='?'+new URLSearchParams(current());
  $('share').href=path;
  history.replaceState(null,'',path);
}
async function start() {
  const {rows,retrieved}=await (await fetch('../data/weekends.json')).json();
  $('date').textContent='Nova Scotia provincial parks · Retrieved '+retrieved+'.';
  const initial = new URLSearchParams(location.search);
  for (const [key,def] of [['park','Rissers Beach'],['name','Labour Day']]) {
    options(key,[...new Set(rows.map(r=>r[key]))].sort(),initial.get(key)||def);
  }
  if (['Tent','RV'].includes(initial.get('equipment'))) $('equipment').value=initial.get('equipment');
  const refresh = year=>{
    const chosen = series(rows,current());
    options('year',chosen.map(arrivalYear),year);
    chart(chosen);
    selectYear(chosen);
  };
  $('picker').onchange=()=>refresh($('year').value);
  refresh(initial.get('year')||'2024');
}
start().catch(()=>{$('story').textContent='Unable to open the saved history. Try again or see the source below.';});
