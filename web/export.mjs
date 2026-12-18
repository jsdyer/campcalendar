import {bands} from './model.mjs';

const pine = '#103f38', cream = '#fffaf0', gold = '#ffd174', sea = '#12636b';
const numbers = new Intl.NumberFormat('en-CA');
const serif = 'Georgia, "Times New Roman", serif';
const sans = 'Arial, Helvetica, sans-serif';

// Draw the masthead locally. A view of the coast illustrates the kind of trip,
// without implying that it is a photograph or a map of either selected park.
function coast(ctx, equipment) {
  ctx.save();
  ctx.translate(1060, 0);
  const fill = (colour, d) => {
    ctx.fillStyle = colour;
    ctx.fill(new Path2D(d));
  };
  const box = (colour, x, y, w, h, radius = 0) => {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, radius);
    ctx.fillStyle = colour;
    ctx.fill();
  };
  const sun = ctx.createLinearGradient(0, 0, 0, 245);
  sun.addColorStop(0, '#6cb6ae');
  sun.addColorStop(.7, '#f6d68e');
  sun.addColorStop(1, '#ff9b65');
  box(sun, 0, 0, 860, 316);
  box('#fff2b4', 444, 54, 138, 138, 69);
  fill('#fff4cd', 'M211 92h80q24-20 52-8l20 8h31l-8 5H207zM561 113h55q36-25 64 0h45l10 5H567z');
  fill('#629f94', 'M0 106L125 89Q205 135 297 139L367 158L438 179H605L720 116L860 75V193H0Z');
  fill('#35796f', 'M0 155L160 118L248 134Q324 147 381 186H562Q635 143 724 144L860 113V194H0Z');
  box('#54aaa5', 0, 185, 860, 131);
  for (const [x,y,w] of [[432,185,169],[458,193,87],[486,203,93],[476,213,65],[490,225,28],[538,225,18],[505,236,27]]) {
    box('#ffe698', x, y, w, 4, 2);
  }
  for (const [x,y,w] of [[316,205,90],[395,215,35],[350,233,91],[411,242,54],[605,205,52],[574,215,95]]) {
    box('#a4d8bf', x, y, w, 3, 2);
  }
  fill(pine, 'M351 58q20-8 35 5q11-18 36-17q-26 6-34 28q-13-17-37-16M416 91q12-7 23 0q7-12 22-13q-16 6-21 21q-12-10-24-8');
  fill('#245d50', 'M0 138Q242 164 329 196L297 208H0ZM860 133L652 168L591 193L704 204L860 200Z');
  const spruce = (x, ground, h, colour) => {
    ctx.save();
    ctx.translate(x, ground);
    ctx.scale(h / 100, h / 100);
    fill(colour, 'M0-100L-13-65L-7-67L-19-43L-11-46L-25-15L-3-19L-3 0H3V-19L24-15L10-46L18-42L6-68L12-65Z');
    ctx.restore();
  };
  for (let i = 0; i < 11; i++) {
    spruce(648 + i * 21, 189, 54 + 23 * Math.sin(3 * i + .5), '#245d50');
  }
  fill(pine, 'M0 0H184L196 166L238 215L340 240Q454 257 552 259L700 220L860 208V316H0Z');
  spruce(290, 244, 145, '#285f51');
  spruce(232, 255, 243, pine);
  spruce(170, 255, 342, pine);
  spruce(815, 239, 272, pine);
  spruce(730, 238, 158, pine);
  if (equipment !== 'RV') {
    ctx.save();
    ctx.translate(equipment === 'Tent' ? 380 : 282, 0);
    fill('#e98a47', 'M0 255L78 146L208 157L266 265Z');
    fill(gold, 'M0 255L78 146L156 260Z');
    fill(pine, 'M40 256L78 178L118 260Z');
    fill(cream, 'M78 146L83 139L158 259L154 260Z');
    ctx.restore();
  }
  if (equipment !== 'Tent') {
    ctx.save();
    ctx.translate(equipment === 'RV' ? 346 : 514, 0);
    // A small travel trailer, with a tow bar, roof vent and wheel.
    box('#e7a35d', 71, 116, 54, 11, 4);
    box(pine, 201, 235, 86, 10, 3);
    box(cream, 0, 125, 243, 117, [46, 46, 13, 13]);
    box('#ef9c4c', 0, 206, 243, 36, [0, 0, 12, 12]);
    box(pine, 0, 201, 243, 5);
    box(pine, 29, 151, 87, 36, 7);
    box('#609f97', 35, 157, 36, 24, 3);
    box('#8fc2b0', 75, 157, 35, 24, 3);
    box(pine, 149, 145, 53, 97, [9, 9, 0, 0]);
    box('#f6c96f', 153, 149, 45, 89, [6, 6, 0, 0]);
    box(sea, 159, 156, 33, 32, 4);
    box(pine, 158, 203, 10, 5, 2);
    box(pine, 57, 215, 58, 58, 29);
    box(cream, 68, 226, 36, 36, 18);
    box(pine, 76, 234, 20, 20, 10);
    box('#d8b981', 267, 239, 5, 20);
    ctx.restore();
  }
  fill('#256353', 'M46 316Q200 269 384 295L598 316ZM673 316Q807 254 860 260V316Z');
  ctx.restore();
}

function comparisonChart({parks, stats, month, equipment, day, years, retrieved}) {
  const canvas = document.createElement('canvas');
  canvas.width = 1920;
  canvas.height = 1200;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('This browser cannot draw the comparison.');
  const rect = (colour, x, y, w, h) => {
    ctx.fillStyle = colour;
    ctx.fillRect(x, y, w, h);
  };
  function label(value, x, y, size, colour, maxWidth, align = 'center', family = sans, weight = 400) {
    ctx.fillStyle = colour;
    ctx.textAlign = align;
    ctx.font = weight + ' ' + size + 'px ' + family;
    ctx.fillText(value, x, y, maxWidth);
  }

  rect(cream, 0, 0, 1920, 1200);
  rect(pine, 0, 0, 1060, 316);
  coast(ctx, equipment);
  label('CAMP CALENDAR    /    NOVA SCOTIA    /    ' + years, 86, 81, 32, gold, 1050, 'left', sans, 700);
  label('How early did campers book?', 80, 181, 86, cream, 1100, 'left', serif);
  const arrivals = day === 'Any day' ? 'Arrivals on any day' : day + ' arrivals';
  label([month, equipment, arrivals].join('   ·   '), 86, 259, 40, cream, 1095, 'left');
  rect(gold, 0, 316, 1920, 7);

  for (const [i, x] of [444, 1476].entries()) {
    const {count, median} = stats[i];
    const colour = i === 0 ? pine : sea;
    label(parks[i], x, 405, 59, colour, 725, 'center', serif);
    label(median + (median === 1 ? ' day' : ' days'), x, 514, 105, colour, 700, 'center', sans, 700);
    label(numbers.format(count) + ' reservations', x, 571, 34, '#355b55', 700);
  }
  rect('#b59b61', 850, 414, 220, 3);
  label('MEDIAN DAYS', 960, 466, 28, pine, 320, 'center', sans, 700);
  label('BEFORE ARRIVAL', 960, 506, 28, pine, 320, 'center', sans, 700);
  rect('#b59b61', 850, 547, 220, 3);

  rect('#acc4b7', 84, 636, 415, 2);
  label('Share of reservations by days before arrival', 960, 650, 39, pine, 875, 'center', sans, 700);
  rect('#acc4b7', 1421, 636, 415, 2);
  for (const [j, band] of bands.entries()) {
    const y = 714 + j * 61;
    label(band, 960, y + 12, 34, pine, 225);
    for (const [i, row] of stats.entries()) {
      const {pct} = row.buckets[j];
      const start = i === 0 ? 820 : 1100;
      // Both bars start next to the shared label and use the full 0–100% scale.
      const width = i === 0 ? -590 : 590;
      const colour = i === 0 ? pine : sea;
      rect('#e3e8db', start, y - 16, width, 32);
      rect(colour, start, y - 16, width * pct / 100, 32);
      label(pct.toFixed(1) + '%', i === 0 ? 203 : 1717, y + 12, 34, colour, 133,
        i === 0 ? 'right' : 'left', sans, 700);
    }
  }

  label('These historical bookings cannot tell us when a park sold out or which sites are available now.',
    960, 1040, 30, '#355b55', 1750);
  rect(pine, 0, 1080, 1920, 120);
  label('By Jeffrey Dyer', 84, 1150, 32, cream, 276, 'left', sans, 700);
  label('Nova Scotia Open Data  ·  4zt7-x443  ·  Retrieved ' + retrieved,
    895, 1132, 29, cream, 960);
  label('Contains information licensed under the Open Government Licence – Nova Scotia',
    895, 1170, 25, '#d3e7d8', 978);
  label('coolcode.ca/campcalendar/', 1836, 1150, 32, gold, 456, 'right', sans, 700);
  return canvas;
}

export async function exportComparison(selection) {
  if (selection.stats.length !== 2 || selection.stats.some(row => !(row?.count >= 5))) {
    throw new Error('Choose two groups with at least five reservations each.');
  }
  const canvas = comparisonChart(selection);
  const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
  if (!blob) throw new Error('Unable to create a PNG.');
  const {parks, month, equipment, day} = selection;
  const name = ['camp-calendar', ...parks, month, equipment, day].join('-')
    .toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name + '.png';
  document.body.append(link);
  try {
    link.click();
    return link.download;
  } finally {
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }
}
