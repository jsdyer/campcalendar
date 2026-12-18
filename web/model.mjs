export const bands=["Same day","1–7 days","8–30 days","31–90 days","91+ days"];
export function summarize(cells,park,type,day){
  const state=cells[park]?.[type+"/"+day];
  if(!state)return null;
  const [count,lower,median,upper,...buckets]=state;
  return {count,lower,median,upper,buckets:buckets.map(n=>({n,pct:100*n/count}))};
}

export function days(n) {
  return n + (n === 1 ? " day" : " days");
}

export function difference(parks, stats) {
  if (parks[0] === parks[1]) return "Same park selected. Choose another park to compare.";
  if (!stats.some(Boolean)) return "No recorded stays match these filters.";
  if (!stats.every(Boolean)) return "Only " + parks[stats[0] ? 0 : 1] + " has matching stays.";
  if (stats.some(s => s.count < 5)) return "Very few matching stays. Try a broader selection.";
  const gap = stats[0].median - stats[1].median;
  if (!gap) return "Both parks had the same median booking lead.";
  return "The median was " + days(Math.abs(gap)) + " earlier at " + parks[gap > 0 ? 0 : 1] + ".";
}

export function annualCells(data, parks, years, type, day) {
  return years.map(year => {
    const pair = parks.map(park => {
      const value = data[park]?.[type + "/" + day]?.[year];
      if (value === null || value === undefined) return value;
      if (!Array.isArray(value) || value.length !== 2) throw new Error("Invalid annual summary");
      const [count, median] = value;
      if (!Number.isSafeInteger(count) || count < 5 || !Number.isSafeInteger(median) || median < 0)
        throw new Error("Invalid annual summary");
      return {count,median};
    });
    return {year,pair};
  });
}
