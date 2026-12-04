const form = document.querySelector('form');
const {q, region} = form.elements;
const status = document.querySelector('[role=status]');
const normalize = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[’']/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const entries = [...document.querySelectorAll('#dates li')].map(row => ({
  row, text: normalize(row.textContent)
}));
function restore() {
  const params = new URLSearchParams(location.hash.slice(1));
  q.value = params.get('q') || '';
  region.value = params.get('region') || '';
  if (region.selectedIndex < 0) region.value = '';
  filter();
}
function filter() {
  const terms = normalize(q.value).split(' ');
  let count = 0;
  for (const {row, text} of entries) {
    row.hidden = Boolean(region.value && row.dataset.region !== region.value) ||
      !terms.every(term => text.includes(term));
    if (!row.hidden) count++;
  }
  status.textContent = count
    ? count + ' of ' + entries.length + ' listings · Copy this page address to share your selection.'
    : 'No matching listings. Try a shorter name or show all regions. Provincial park systems have separate schedules.';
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
});
window.addEventListener('hashchange', restore);
restore();
form.hidden = false;
