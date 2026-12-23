// Nova Scotia c6mf-qy4u · 5 May 2026 · Camping only · latitude, longitude.
const pins = new Map([
  ["Amherst Shore", [45.96121, -63.87911]],
  ["Battery", [45.657007, -60.866743]],
  ["Blomidon", [45.255903, -64.352157]],
  ["Boylston", [45.426835, -61.510601]],
  ["Cape Chignecto", [45.349566, -64.823332]],
  ["Caribou Munroes", [45.721793, -62.656938]],
  ["Dollar Lake", [44.94633, -63.31522]],
  ["Ellenwood Lake", [43.929484, -66.005701]],
  ["Five Islands", [45.407772, -64.02164]],
  ["Graves Island", [44.56625, -64.217837]],
  ["Laurie", [44.878085, -63.602355]],
  ["Mira River", [46.026091, -60.037249]],
  ["Porters Lake", [44.691092, -63.309162]],
  ["Rissers Beach", [44.232366, -64.423938]],
  ["Salsman", [45.236857, -61.767187]],
  ["Smileys", [45.013929, -63.96124]],
  ["The Islands", [43.765144, -65.340364]],
  ["Thomas Raddall", [43.844752, -64.91974]],
  ["Valleyview", [44.869135, -65.317992]],
  ["Whycocomagh", [45.966557, -61.104624]],
]);

function kilometres([lat1, lon1], [lat2, lon2]) {
  const rad = Math.PI / 180;
  const a = Math.sin((lat2-lat1)*rad/2)**2 +
    Math.cos(lat1*rad)*Math.cos(lat2*rad)*Math.sin((lon2-lon1)*rad/2)**2;
  return 2*6371*Math.asin(Math.sqrt(a));
}

export function entrance(park, other, parks) {
  const start = pins.get(park);
  if (!start) return null;
  const [lat, lon] = start;
  const url = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=15/${lat}/${lon}`;
  const [nearby] = parks.filter(p => p !== park && p !== other && pins.has(p))
    .map(name => ({name, km:kilometres(start, pins.get(name))}))
    .sort((a,b) => a.km-b.km);
  return {url, nearby};
}
