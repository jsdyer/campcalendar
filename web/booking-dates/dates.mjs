const form = document.querySelector('#launch-filters');
const {q, region} = form.elements;
const status = document.querySelector('#launch-count');
const list = document.querySelector('#dates');
const normalize = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
  .replace(/[’']/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const provinces = {
  ab:'Alberta', bc:'British Columbia', mb:'Manitoba', nb:'New Brunswick',
  nl:'Newfoundland and Labrador', ns:'Nova Scotia', nt:'Northwest Territories',
  on:'Ontario', pe:'Prince Edward Island', pei:'Prince Edward Island', qc:'Quebec',
  sk:'Saskatchewan', yt:'Yukon'
};

// Group by calendar day only. Agency time labels are never converted.
const now = new Date();
const today = [now.getFullYear(), String(now.getMonth()+1).padStart(2,'0'),
  String(now.getDate()).padStart(2,'0')].join('-');
const month = new Intl.DateTimeFormat('en-CA', {month:'long',timeZone:'UTC'});
const entries = [...list.querySelectorAll('li')].map(row => {
  const day = row.querySelector('time')?.dateTime;
  const aliases = day ? day + ' ' + month.format(new Date(day)) : '';
  const text = normalize(row.textContent + ' ' + aliases);
  if (day && day < today) {
    const label = document.createElement('span');
    label.className = 'earlier';
    label.textContent = 'Earlier date';
    row.querySelector('.opening').prepend(label);
    list.append(row);
  }
  return {row, text};
});

function restore() {
  const params = new URLSearchParams(location.hash.slice(1));
  q.value = params.get('q') || '';
  region.value = params.get('region') || '';
  if (region.selectedIndex < 0) region.value = '';
  filter();
}
function filter() {
  const phrase = normalize(q.value);
  const exactRegion = Object.hasOwn(provinces, phrase) && provinces[phrase];
  const terms = phrase.split(' ');
  let count = 0;
  for (const {row, text} of entries) {
    row.hidden = Boolean(region.value && row.dataset.region !== region.value) ||
      (exactRegion ? row.dataset.region !== exactRegion : !terms.every(term => text.includes(term)));
    if (!row.hidden) count++;
  }
  status.textContent = count
    ? count + ' of ' + entries.length + ' listings' + (count < entries.length ? ' · Copy the page address to share this search.' : '')
    : 'No matching listings. Try a shorter name or show all regions. Provincial parks have separate schedules.';
  const showDraw = region.value === 'British Columbia' || exactRegion === 'British Columbia' ||
    /yoho|ohara|bus|draw/.test(phrase.replace(/ /g, ''));
  document.querySelector('#draw').hidden = !showDraw;
}
function change() {
  filter();
  const params = new URLSearchParams();
  if (q.value.trim()) params.set('q', q.value.trim());
  if (region.value) params.set('region', region.value);
  history.replaceState(null, '', location.pathname + location.search + (params.size ? '#' + params : ''));
}
form.addEventListener('input', change);
form.addEventListener('submit', e => e.preventDefault());
form.addEventListener('reset', e => {
  e.preventDefault();
  q.value = '';
  region.value = '';
  change();
  q.focus();
});
window.addEventListener('hashchange', restore);
restore();
form.hidden = false;
