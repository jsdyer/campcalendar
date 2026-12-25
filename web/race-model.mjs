import {annualCells} from "./model.mjs";

// The game reads the same grouped RV records as the year-by-year table.
// Keep the opening question fixed as the archive grows.
export const starter = {year:2024, park:"Caribou Munroes", compare:"Rissers Beach", month:8, day:"weekend"};
export const groups = {weekend:"Friday or Saturday",weekday:"Sunday to Thursday",all:"Any day"};
export const months = status => [0,...status.months];

export function state(status, params) {
  const options = {
    year:status.years, park:status.parks, compare:status.parks, month:months(status), day:Object.keys(groups)
  };
  let invalid = params.has("type") && params.get("type") !== "RV";
  const result = {};
  for (const [key,values] of Object.entries(options)) {
    const value = values.find(item => String(item) === params.get(key));
    if (params.has(key) && value === undefined) invalid = true;
    result[key] = value ?? (values.includes(starter[key]) ? starter[key] : values.at(-1));
  }
  if (invalid) return {...state(status,new URLSearchParams()), invalid:true};
  return {...result, invalid, revealed:params.get("race")==="answer"};
}

export function query({park,compare,month,day}) {
  return {park,compare,month:String(month),type:"RV",day};
}

export function link(round) {
  return "?" + new URLSearchParams({race:round.revealed?"answer":"play",year:round.year,...query(round)});
}

export function race(data,years,round) {
  const parks = [round.park,round.compare];
  const rows = annualCells(data,parks,years,"RV",round.day);
  const row = rows.find(r => r.year===round.year);
  if (!row) throw new Error("Unknown arrival year");
  const {pair} = row;
  const same = parks[0]===parks[1];
  const playable = !same && pair.every(Boolean);
  const diff = playable ? pair[0].median - pair[1].median : null;
  const winner = !playable ? null : diff===0 ? "tie" : parks[diff>0 ? 0 : 1];
  // Use a common fixed scale when switching years for a pair.
  const max = Math.max(1,...rows.flatMap(r=>r.pair.map(s=>s?.median ?? 0)));
  const scale = 30*Math.ceil(max/30);
  const options = rows.filter(r=>r.pair.every(Boolean) && !same).map(r=>r.year);
  const previous = options.filter(y=>y<round.year).at(-1);
  const next = options.find(y=>y>round.year);
  return {parks,pair,playable,same,diff,winner,scale,previous,next};
}

// Sample from valid parks for this month and day selection. Unsupported
// years, withheld cells and missing months never turn into zero-day answers.
export function surprise(data,status,round,random=Math.random) {
  const candidates = status.years.map(year=>({
    year, parks:status.parks.filter(k=>Array.isArray(data[k]?.["RV/"+round.day]?.[year]))
  })).filter(r=>r.parks.length>=2);
  if (!candidates.length) return null;
  const pick = list=>list.splice(Math.floor(random()*list.length),1)[0];
  const {year,parks}=pick(candidates);
  return {...round,year,park:pick(parks),compare:pick(parks),revealed:false,invalid:false};
}
