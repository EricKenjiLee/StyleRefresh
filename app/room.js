/* Room draft view. Reads window.SR ({h, dbReady}) and window.PHOTOS from the main page.
   Verdicts and answers are stored one document per card under design/<key>. */
(() => {
'use strict';
const LS_KEY = 'stylerefresh.design.v1';
const VERDICTS = [['yes', 'Yes'], ['maybe', 'Not sure'], ['no', 'No']];
const SOFAS = { leather: 'Cognac leather', moss: 'Moss green fabric' };
const WALLS = { white: 'Warm white', sage: 'Pale sage behind the sofa' };
const BRIEF = [
  ['room', 'Which room is this, and is it a studio, one-bedroom or larger?', 'e.g. living room of a one-bedroom'],
  ['size', 'Rough size of the room, and of the longest clear wall', 'e.g. about 12 × 15 ft, 11 ft wall'],
  ['light', 'Where are the windows, and which way do they face?', 'e.g. one big window, faces west'],
  ['poster', 'Size of the warbler poster', 'the sketch assumes 18 × 24 in'],
  ['budget', 'Budget for the whole room', 'a range is fine'],
  ['keep', 'Furniture you already own and are keeping', 'e.g. desk, TV, nothing'],
  ['paint', 'Can you paint, or is it a rental with white walls?', ''],
];

const PIECES = [
  { key: 'poster', n: 1, title: 'The warbler poster, framed',
    spec: 'A thin walnut frame and no mat, since the poster already has its own white border. Hung left of center above the sofa.',
    why: 'It is the only dark object in a light room, so the eye lands on it first. Everything else on the wall is paler and smaller.' },
  { key: 'cajal', n: 2, title: 'Cajal’s bird-brain drawings',
    spec: 'Three ink drawings in thin black frames with cream mats: Purkinje cells from a pigeon’s cerebellum (1899), cells of the chick cerebellum (1905), and the hippocampus.',
    why: 'Cajal drew bird brains. Two of these three come from birds, so the neuroscience on your wall is about your other subject. The scans shown are small public-domain copies; I would find print-quality ones in the next round.' },
  { key: 'photos', n: 3, title: 'Your own photos, mixed in',
    spec: 'Six frames in pale oak between the prints, shown here as colored blocks: birding trips, people, and one image from your own research.',
    why: 'Your pin on plate 13: “I want this interspersed with more personal pictures.” They also bring the color you missed on plate 42.' },
  { key: 'sofa', n: 4, title: 'Sofa',
    spec: 'About 84 inches, low arms, loose cushions, on a visible wood base. Either cognac leather or a moss-green weave. Use the switch above the sketch to compare.',
    why: 'You upvoted both: cognac leather on plates 5, 22, 27 and 54, moss green on 14, 28 and 32. Leather would be the most expensive thing in the room, so a used one is the budget route.' },
  { key: 'pillows', n: 5, title: 'Pillows',
    spec: 'Four, in colors taken from the poster: sage, slate blue, warbler yellow and one rust.',
    why: 'Your pin on plate 31: “cohesive but contrasting pillows.” Pulling their colors from the poster ties the sofa to the wall, which is what you praised on plates 40 and 55.' },
  { key: 'rug', n: 6, title: 'Rug',
    spec: 'Flat-woven wool, ivory with a faint pattern, about 6 × 9 feet. No pile.',
    why: '“Hate shag rugs!” You liked the flat rug on plate 17, and plate 1 had “too many lines”, so no stripes either.' },
  { key: 'table', n: 7, title: 'Coffee table',
    spec: 'Walnut, rectangular, tapered legs, a slatted shelf underneath, about 48 inches long.',
    why: 'The table from plates 28 and 32. It stays well away from the turned-stump tables you disliked on plate 50.' },
  { key: 'chair', n: 8, title: 'Lounge chair',
    spec: 'A wood frame with a curved arm and ochre cushions, low and slightly reclined.',
    why: 'Plate 32 has a chair like it, and on plate 29 you liked “the curve of the chairs with the lamp and all the wood tones”. Nothing like the carved side chairs on plate 58.' },
  { key: 'lamp', n: 9, title: 'Arc floor lamp',
    spec: 'Matte black with a dome shade that reaches over the end of the sofa. Warm bulbs throughout the room.',
    why: 'Plates 14, 28 and 32 all have one, and you singled out the lighting on plate 30.' },
  { key: 'bookcase', n: 10, title: 'Bookcase',
    spec: 'Open walnut shelving, about 36 inches wide and 72 tall. Two-thirds books, one-third objects, with some gaps left empty.',
    why: 'You loved the shelving on plate 15. Keeping it part empty avoids the “messy bookstore” of plate 25, and there are no pipe brackets (plate 49).' },
  { key: 'objects', n: 11, title: 'Scientific objects on the shelves',
    spec: 'A few real tools rather than curios: your binoculars on a stack of field guides, a vintage student microscope, one anatomical brain model.',
    why: 'This is where the room could tip into the castle study you called disgusting, so the rule is three objects on plain shelves and nothing under glass.' },
  { key: 'plants', n: 12, title: 'Plants',
    spec: 'Two. A tall bird of paradise beside the sofa and one small plant on a shelf.',
    why: '“Wayyy too many plants” on plate 12, but you liked the leather against greenery on plate 22. One big plant gives that contrast.' },
  { key: 'tape', n: 13, title: 'A taped strip of field notes', hidden: true,
    spec: 'Not in the sketch. A changing row of 4 × 6 prints held up with paper tape near the door or a desk: recent sightings, postcards, a figure you like.',
    why: 'Your pin on plate 31: “The taped on photos with carpentry tape I sort of love.”' },
  { key: 'walls', n: 14, title: 'Walls',
    spec: 'Warm white, or one pale sage wall behind the sofa. Use the switch above the sketch to compare.',
    why: 'You liked colored walls behind a sofa on plates 17, 22 and 55 but found plate 4 too dark, so the green here is pale. White needs no landlord.' },
];

const EVIDENCE = [
  [32, '“This one is sublime… Best I’ve seen in the deck so far.”'],
  [27, '“This again is the type of photo arrangement I love.”'],
  [22, '“Love the couch color and contrast with the greenery.”'],
  [17, '“I love the wall and sofa contrast with a flat rug.”'],
];

/* ---------- the sketch: front view of the sofa wall, 10 units to the inch ---------- */
const WOOD = '#8a5a3c', WOOD_DK = '#6e452c', OAK = '#c9a36f', INK = '#1b1d1c';
function frame(x, y, w, h, color, mat, inner) {
  const b = 5;
  return `<rect x="${x}" y="${y + 4}" width="${w}" height="${h}" fill="rgba(0,0,0,.13)"/>` +
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}"/>` +
    `<rect x="${x + b}" y="${y + b}" width="${w - 2 * b}" height="${h - 2 * b}" fill="#f3ecdb"/>` +
    inner(x + b + mat, y + b + mat, w - 2 * (b + mat), h - 2 * (b + mat));
}
const pic = (href, fit) => (x, y, w, h) => `<image href="${href}" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid ${fit || 'slice'}"/>`;
const scene = (sky, land, sun) => (x, y, w, h) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${sky}"/>` +
  (sun ? `<circle cx="${x + w * 0.7}" cy="${y + h * 0.36}" r="${Math.min(w, h) * 0.11}" fill="${sun}"/>` : '') +
  `<path d="M${x} ${y + h * 0.62} Q${x + w * 0.3} ${y + h * 0.4} ${x + w * 0.55} ${y + h * 0.6} T${x + w} ${y + h * 0.5} V${y + h} H${x} Z" fill="${land}"/>`;
function gallery() {
  const gx = 390, gy = 150, at = (x, y, w, h, c, m, inner) => frame(gx + x, gy + y, w, h, c, m, inner);
  return [
    at(0, 0, 130, 160, OAK, 14, scene('#9fb7c4', '#5f7f5a')),
    at(0, 185, 130, 95, OAK, 10, scene('#e7c98a', '#b9673f', '#f6e7b8')),
    at(0, 305, 130, 95, OAK, 10, scene('#c9d6cf', '#3f5b4c')),
    at(155, 0, 190, 250, WOOD_DK, 0, pic('art/warblers-poster.jpg')),
    at(155, 275, 190, 125, INK, 10, pic('art/cajal-cerebellum-chick.jpg')),
    at(370, 0, 160, 200, INK, 16, pic('art/cajal-purkinje-pigeon.jpg')),
    at(370, 225, 160, 175, OAK, 16, scene('#23302b', '#7fb069', '#e8c23f')),
    at(555, 0, 225, 130, INK, 10, pic('art/cajal-hippocampus.jpg')),
    at(555, 155, 100, 120, OAK, 10, scene('#d8c7a5', '#7b6a4f')),
    at(680, 155, 100, 120, OAK, 10, scene('#a9c1d6', '#e3b83a')),
    at(555, 300, 225, 100, OAK, 10, scene('#f0d9b0', '#6f8f62', '#e07a4f')),
  ].join('');
}
function plant() {
  const leaves = [[-30, 300], [-16, 420], [-4, 520], [9, 470], [22, 380], [35, 290]];
  let s = '';
  leaves.forEach(([a, len], i) => {
    const r = a * Math.PI / 180, tx = Math.sin(r) * len, ty = -Math.cos(r) * len;
    const cx = Math.sin(r) * len * 0.74, cy = -Math.cos(r) * len * 0.74;
    s += `<path d="M0 0 Q${tx * 0.2} ${ty * 0.55} ${tx} ${ty}" stroke="#3f6b3c" stroke-width="7" fill="none"/>` +
      `<ellipse cx="${cx}" cy="${cy}" rx="46" ry="${len * 0.29}" transform="rotate(${a} ${cx} ${cy})" fill="${i % 2 ? '#4f8a4a' : '#3f7541'}"/>` +
      `<path d="M${Math.sin(r) * len * 0.47} ${-Math.cos(r) * len * 0.47} L${tx} ${ty}" stroke="#2f5a33" stroke-width="3"/>`;
  });
  return `<g transform="translate(182 880)">${s}</g>` +
    `<path d="M112 868 H252 L238 972 H126 Z" fill="#e6dccb"/><path d="M112 868 H252 L250 884 H114 Z" fill="#d5c8b2"/>`;
}
function books(x, base, list) {
  let s = '';
  for (const [w, h, c] of list) { s += `<rect x="${x}" y="${base - h}" width="${w}" height="${h}" fill="${c}"/>`; x += w + 2; }
  return s;
}
function bookcase() {
  const x = 1390, w = 360, top = 240, shelves = [240, 375, 510, 645, 780, 915];
  const B = ['#c9b68f', '#7c8c7a', '#b45f3c', '#e3d8c0', '#51626b', '#d9a441', '#8a9a86', '#3d4a45', '#c8beab', '#9c6b4a'];
  const row = (n, off) => Array.from({ length: n }, (_, i) => [15 + (i * 7 + off) % 9, 84 + (i * 13 + off * 5) % 34, B[(i + off) % B.length]]);
  let s = `<rect x="${x}" y="${top}" width="12" height="720" fill="${WOOD}"/><rect x="${x + w - 12}" y="${top}" width="12" height="720" fill="${WOOD}"/>`;
  // bay 1: books and the small plant
  s += books(x + 22, 375, row(9, 0)) + `<path d="M${x + 262} 375 h56 l-6 -42 h-44 Z" fill="#d9cdb8"/>` +
    `<path d="M${x + 290} 333 q-34 -30 -52 -8 M${x + 290} 333 q4 -46 -18 -62 M${x + 290} 333 q28 -44 54 -22 M${x + 290} 333 q40 -8 46 22" stroke="#4f8a4a" stroke-width="9" fill="none" stroke-linecap="round"/>`;
  // bay 2: microscope, field guides with binoculars
  s += `<g fill="#2a2d2b"><rect x="${x + 40}" y="498" width="74" height="12" rx="3"/><rect x="${x + 96}" y="420" width="10" height="80"/><rect x="${x + 52}" y="470" width="50" height="6"/>` +
    `<rect x="${x + 62}" y="398" width="16" height="66" rx="3" transform="rotate(-14 ${x + 70} 431)"/><rect x="${x + 80}" y="414" width="24" height="10"/></g>` +
    `<rect x="${x + 190}" y="494" width="124" height="16" fill="#51626b"/><rect x="${x + 198}" y="478" width="110" height="16" fill="#d9a441"/><rect x="${x + 194}" y="462" width="118" height="16" fill="#e3d8c0"/>` +
    `<g fill="#2a2d2b"><rect x="${x + 222}" y="428" width="26" height="34" rx="6"/><rect x="${x + 256}" y="428" width="26" height="34" rx="6"/><rect x="${x + 244}" y="438" width="16" height="10"/></g>`;
  // bay 3: books with a gap
  s += books(x + 22, 645, row(6, 3)) + books(x + 214, 645, row(5, 6));
  // bay 4: brain model, a few books
  s += `<rect x="${x + 70}" y="766" width="60" height="14" rx="3" fill="${WOOD_DK}"/><rect x="${x + 96}" y="748" width="8" height="20" fill="${WOOD_DK}"/>` +
    `<ellipse cx="${x + 100}" cy="716" rx="56" ry="38" fill="#e2b9a0"/><path d="M${x + 56} 712 q22 -22 44 -4 t44 -6 M${x + 62} 730 q20 -14 40 0 t38 -4 M${x + 100} 680 v20" stroke="#b98670" stroke-width="4" fill="none"/>` +
    books(x + 200, 780, row(6, 1));
  // bay 5: two boxes
  s += `<rect x="${x + 24}" y="812" width="146" height="103" fill="#d9cdb8"/><rect x="${x + 190}" y="812" width="146" height="103" fill="#d9cdb8"/>` +
    `<rect x="${x + 80}" y="832" width="34" height="8" rx="4" fill="#b7a98f"/><rect x="${x + 246}" y="832" width="34" height="8" rx="4" fill="#b7a98f"/>`;
  for (const y of shelves) s += `<rect x="${x}" y="${y}" width="${w}" height="12" fill="${WOOD}"/>`;
  s += `<rect x="${x + 6}" y="927" width="12" height="33" fill="${WOOD_DK}"/><rect x="${x + w - 18}" y="927" width="12" height="33" fill="${WOOD_DK}"/>`;
  return s;
}
function sofa() {
  const pillow = (x, y, s, rot, v) => `<rect x="${x}" y="${y}" width="${s}" height="${s}" rx="20" fill="var(${v})" transform="rotate(${rot} ${x + s / 2} ${y + s / 2})"/>`;
  return `<g>` +
    `<rect x="400" y="630" width="760" height="230" rx="22" fill="var(--sofa-dk)"/>` +
    `<rect x="412" y="640" width="364" height="170" rx="18" fill="var(--sofa)"/><rect x="784" y="640" width="364" height="170" rx="18" fill="var(--sofa)"/>` +
    `<rect x="360" y="712" width="62" height="184" rx="20" fill="var(--sofa)"/><rect x="1138" y="712" width="62" height="184" rx="20" fill="var(--sofa)"/>` +
    `<rect x="418" y="786" width="360" height="66" rx="16" fill="var(--sofa-lt)"/><rect x="782" y="786" width="360" height="66" rx="16" fill="var(--sofa-lt)"/>` +
    `<rect x="400" y="848" width="760" height="48" fill="var(--sofa-dk)"/>` +
    `<rect x="372" y="894" width="816" height="14" fill="${WOOD}"/>` +
    `<path d="M384 908 h22 l-5 52 h-12 Z M1174 908 h22 l-5 52 h-12 Z M770 908 h22 l-5 52 h-12 Z" fill="${WOOD_DK}"/>` +
    pillow(432, 648, 158, -7, '--p1') + pillow(556, 672, 136, 6, '--p2') + pillow(1008, 650, 150, 6, '--p3') + pillow(906, 676, 130, -8, '--p4') + `</g>`;
}
const table = () => `<g><rect x="610" y="950" width="150" height="12" fill="#51626b"/><rect x="622" y="938" width="126" height="12" fill="#e3d8c0"/>` +
  `<path d="M880 962 q46 -34 92 0 Z" fill="#e6dccb"/>` +
  `<rect x="548" y="962" width="504" height="18" rx="4" fill="${WOOD}"/>` +
  `<path d="M574 980 h20 l-12 118 h-10 Z M1006 980 h20 l2 118 h-10 Z" fill="${WOOD_DK}"/>` +
  `<rect x="590" y="1046" width="420" height="7" fill="${WOOD}"/><rect x="590" y="1060" width="420" height="7" fill="${WOOD}"/></g>`;
const lamp = () => `<g><ellipse cx="1296" cy="962" rx="56" ry="9" fill="${INK}"/>` +
  `<path d="M1296 958 V470 C1296 250 1262 232 1230 296" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>` +
  `<path d="M1172 356 a58 62 0 0 1 116 0 Z" fill="${INK}"/><ellipse cx="1230" cy="357" rx="58" ry="7" fill="#f4e3b0"/></g>`;
const chair = () => `<g stroke-linecap="round"><path d="M1736 1062 L1702 934 L1744 762" stroke="${WOOD}" stroke-width="16" fill="none"/>` +
  `<path d="M1516 1062 L1532 880" stroke="${WOOD}" stroke-width="16" fill="none"/>` +
  `<path d="M1658 772 l58 8 l-20 150 l-52 -10 Z" fill="var(--chair)"/><path d="M1522 894 l172 14 v44 l-172 -10 Z" fill="var(--chair)"/>` +
  `<path d="M1530 946 L1702 954" stroke="${WOOD}" stroke-width="14"/><path d="M1516 876 Q1620 842 1732 858" stroke="${WOOD}" stroke-width="16" fill="none"/></g>`;
const rug = () => `<path d="M250 986 H1470 L1580 1112 H140 Z" fill="#efe8d8"/><path d="M286 1000 H1436 L1516 1098 H204 Z" fill="none" stroke="#d6cab2" stroke-width="5"/>` +
  [[420, 1050], [640, 1068], [1120, 1066], [1330, 1048], [300, 1078], [1420, 1082]].map(([x, y]) => `<path d="M${x} ${y - 9} l16 9 l-16 9 l-16 -9 Z" fill="#d6cab2"/>`).join('');
function spots() {
  const P = { 1: [735, 152], 2: [920, 152], 3: [520, 152], 4: [780, 742], 5: [448, 652], 6: [240, 1066], 7: [1052, 970], 8: [1752, 770], 9: [1300, 520], 10: [1756, 246], 11: [1500, 446], 12: [96, 420], 14: [70, 70] };
  return Object.entries(P).map(([n, [x, y]]) => `<g class="spot" data-n="${n}" tabindex="0" role="button" aria-label="Piece ${n}"><circle cx="${x}" cy="${y}" r="25"/><text x="${x}" y="${y + 8}" text-anchor="middle">${n}</text></g>`).join('');
}
const sketch = () => `<svg id="sketch" viewBox="0 0 1840 1130" role="img" aria-label="Front view of the sofa wall: a framed gallery of the warbler poster, three Cajal drawings and personal photos above a sofa, with a plant on the left and an arc lamp, bookcase and lounge chair on the right">
  <rect width="1840" height="960" fill="var(--wall)"/>
  <rect y="924" width="1840" height="36" fill="#f4efe4"/><rect y="922" width="1840" height="3" fill="rgba(0,0,0,.08)"/>
  <rect y="960" width="1840" height="170" fill="#c8a47a"/><path d="M0 1010 H1840 M0 1066 H1840" stroke="rgba(90,60,30,.18)" stroke-width="2"/>
  ${rug()}${gallery()}${plant()}${bookcase()}${sofa()}${lamp()}${table()}${chair()}${spots()}
</svg>`;

/* ---------- data ---------- */
const { h, dbReady } = window.SR;
const PHOTOS = window.PHOTOS || [];
let data = {}, db = null, failed = false, root = null;
const text = (v, n) => String(v == null ? '' : v).slice(0, n);
function clean(key, r) {
  if (!r || typeof r !== 'object') return null;
  const t = Number(r.t) || 0;
  if (key === 'choices') return { sofa: SOFAS[r.sofa] ? r.sofa : 'leather', wall: WALLS[r.wall] ? r.wall : 'white', t };
  if (key === 'brief') { const o = { t }; for (const [k] of BRIEF) o[k] = text(r[k], 300); return o; }
  return { verdict: VERDICTS.some(v => v[0] === r.verdict) ? r.verdict : '', comment: text(r.comment, 2000), t };
}
const KEYS = ['overall', 'choices', 'brief', ...PIECES.map(p => p.key)];
function get(key) {
  if (!data[key]) data[key] = clean(key, {});
  return data[key];
}
function saveLocal() { try { localStorage.setItem(LS_KEY, JSON.stringify(data)); } catch (e) { /* storage may be unavailable */ } }
const writers = new Map(), timers = new Map();
function push(key) {
  if (!db) return;
  const w = writers.get(key) || { busy: false, dirty: false };
  writers.set(key, w);
  if (w.busy) { w.dirty = true; return; }
  w.busy = true;
  db.doc('design/' + key).set(JSON.parse(JSON.stringify(data[key]))).then(() => { failed = false; }, () => { failed = true; })
    .finally(() => { w.busy = false; if (w.dirty) { w.dirty = false; push(key); } status(); });
}
function save(key) { clearTimeout(timers.get(key)); get(key).t = Date.now(); saveLocal(); push(key); status(); }
function saveSoon(key) { clearTimeout(timers.get(key)); get(key).t = Date.now(); saveLocal(); timers.set(key, setTimeout(() => save(key), 700)); }
function status() {
  const el = document.getElementById('room-status'); if (!el) return;
  el.textContent = !db ? 'Your answers are saved in this browser only. Use the copy button at the bottom to send them to Claude.'
    : failed ? 'The last change did not save. It is kept in this browser and will be retried on your next change.'
    : 'Your answers save as you go. Claude reads them from here.';
}
async function connect() {
  const d = await dbReady;
  if (!d) { status(); return; }
  try {
    const snap = await d.collection('design').limit(100).get();
    db = d;
    const remote = {};
    for (const doc of snap.docs) if (KEYS.includes(doc.id)) { const c = clean(doc.id, doc.data()); if (c) remote[doc.id] = c; }
    for (const [k, r] of Object.entries(remote)) if (!data[k] || r.t >= data[k].t) data[k] = r;
    saveLocal();
    for (const k of KEYS) if (data[k] && data[k].t && (!remote[k] || data[k].t > remote[k].t)) push(k);
    if (root) build();
  } catch (e) { db = null; }
  status();
}

/* ---------- view ---------- */
function verdictRow(key, label) {
  const r = get(key);
  const row = h('div', { class: 'verdict', role: 'group', 'aria-label': label });
  for (const [v, name] of VERDICTS) row.append(h('button', { class: 'vbtn', 'data-v': v, 'aria-pressed': r.verdict === v,
    onclick: () => { r.verdict = r.verdict === v ? '' : v; save(key); row.querySelectorAll('.vbtn').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === r.verdict))); } }, name));
  return row;
}
const commentBox = (key, label, placeholder) => h('textarea', { id: 'c-' + key, 'aria-label': label, placeholder,
  oninput: e => { get(key).comment = e.target.value; saveSoon(key); }, onblur: () => { if (timers.get(key)) save(key); } }, get(key).comment);
function applyChoices() {
  const c = get('choices'), s = document.getElementById('sketch'); if (!s) return;
  const leather = c.sofa === 'leather';
  const shot = document.getElementById('render-img');
  if (shot) { shot.src = 'render/' + (leather ? 'leather' : 'moss') + '-' + (c.wall === 'sage' ? 'sage' : 'white') + '.jpg';
    shot.alt = 'Rendered view of the sofa wall: ' + (leather ? 'cognac leather' : 'moss green') + ' sofa against a ' + (c.wall === 'sage' ? 'pale sage' : 'warm white') + ' wall'; }
  const set = (k, v) => s.style.setProperty(k, v);
  set('--wall', c.wall === 'sage' ? '#b9c7ae' : '#f2ede2');
  set('--sofa', leather ? '#b5683a' : '#6f8250'); set('--sofa-dk', leather ? '#9a5630' : '#5c6e42'); set('--sofa-lt', leather ? '#c0744a' : '#7b8f5a');
  set('--p1', leather ? '#8fa37f' : '#c8683f'); set('--p2', leather ? '#5d7482' : '#ecdfc6');
  set('--p3', '#dcae3c'); set('--p4', leather ? '#c35f3a' : '#5d7482');
  set('--chair', '#d7a23f');
}
function toggle(field, options, label) {
  const c = get('choices');
  const g = h('div', { class: 'seg2', role: 'group', 'aria-label': label });
  for (const [v, name] of Object.entries(options)) g.append(h('button', { 'data-v': v, 'aria-pressed': c[field] === v,
    onclick: () => { c[field] = v; save('choices'); applyChoices(); g.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); } }, name));
  return h('div', { class: 'togglerow' }, h('span', { class: 'tl' }, label), g);
}
function summary() {
  const L = ['StyleRefresh room draft 1, my answers', ''];
  const c = get('choices'); L.push('Sofa: ' + SOFAS[c.sofa] + '. Walls: ' + WALLS[c.wall] + '.');
  const line = (name, r) => '- ' + name + ': ' + (r.verdict || 'no verdict') + (r.comment.trim() ? ' / ' + r.comment.trim() : '');
  L.push(line('Overall direction', get('overall')));
  for (const p of PIECES) L.push(line(p.n + ' ' + p.title, get(p.key)));
  L.push('', 'About the room:');
  for (const [k, q] of BRIEF) if (get('brief')[k].trim()) L.push('- ' + q + ' ' + get('brief')[k].trim());
  return L.join('\n');
}
function build() {
  const sw = (c, name) => h('li', null, h('i', { style: 'background:' + c }), name);
  const box = h('textarea', { class: 'copybox', readonly: true, hidden: true, 'aria-label': 'Your answers as text' });
  const copy = h('button', { class: 'ghost', onclick: async () => { const t = summary();
    try { await navigator.clipboard.writeText(t); copy.textContent = 'Copied'; } catch (e) { box.hidden = false; box.value = t; box.select(); copy.textContent = 'Select the text below and copy it'; } } }, 'Copy my answers as text');
  const holder = h('div', { class: 'sketch' }); holder.innerHTML = sketch();   // static markup written above, no outside data
  const cards = PIECES.map(p => h('article', { class: 'piece', id: 'piece-' + p.n },
    h('h3', null, h('span', { class: 'pn' }, String(p.n)), p.title),
    h('p', { class: 'spec' }, p.spec), h('p', { class: 'why' }, p.why),
    verdictRow(p.key, 'Verdict on ' + p.title), commentBox(p.key, 'Comment on ' + p.title, 'What would you change?')));
  root.replaceChildren(h('div', { class: 'wrap room' },
    h('p', { class: 'eyebrow' }, 'Draft 1, from your first 57 votes'),
    h('h2', { class: 'title' }, 'Daylight naturalist'),
    h('p', { class: 'lead' }, 'Your votes describe a bright mid-century room: warm wood, a cognac or moss sofa, a tidy wall of frames, a flat rug, a couple of plants. They also reject the usual home for bird prints and neuron drawings, the dark ornate study. So this draft keeps the naturalist’s subjects and drops the gloom. The room stays light, and your warbler poster is the one dark thing in it.'),
    h('p', { class: 'savenote', id: 'room-status' }),
    h('div', { class: 'evidence' }, EVIDENCE.map(([plate, quote]) => { const p = PHOTOS[plate - 1];
      return h('figure', null, p ? h('img', { src: p.file, alt: 'Plate ' + plate, loading: 'lazy' }) : null, h('figcaption', null, quote, h('span', null, 'Plate ' + plate))); })),
    h('section', { class: 'steer' },
      h('div', null, h('h4', null, 'Building on'), h('p', null, 'Mid-century shapes (6 of 7 upvoted). Leather against greenery. Frames hung close and orderly. Wood tones. Rooms that feel lived in.')),
      h('div', null, h('h4', null, 'Staying away from'), h('p', null, 'Dark walls and moody light. Cabins, castles and anything Japanese-inspired. Shag, macramé, antlers, pipe shelving. Crowds of plants. Bare minimal rooms.'))),
    h('h3', { class: 'sec' }, 'The sofa wall'),
    h('div', { class: 'controls' }, toggle('sofa', SOFAS, 'Sofa'), toggle('wall', WALLS, 'Walls')),
    h('figure', { class: 'render' }, h('img', { id: 'render-img', width: 1920, height: 1200 }),
      h('figcaption', { class: 'cap' }, 'A 3D model of this layout, built from real furniture models and photographed materials and lit by an assumed window on the left with afternoon sun. It follows the two switches above. The pieces are free library models close to each spec, not the exact products you would buy, and the landscapes in the oak frames stand in for your own photos. ',
        h('a', { href: 'https://claude.ai/artifact/FWLSbBs6fcMZpkB6W5CfWZ', target: '_blank', rel: 'noopener' }, 'Walk around this room'), ' to see it from other angles.')),
    holder,
    h('p', { class: 'cap' }, 'A flat front view, drawn to scale at an assumed 15-foot wall. Numbers match the cards below; click one to jump to it. A floor plan comes once I know the room’s size.'),
    h('ul', { class: 'swatches' }, sw('#f2ede2', 'Warm white'), sw('#8a5a3c', 'Walnut'), sw('#b5683a', 'Cognac'), sw('#6f8250', 'Moss'), sw('#172019', 'Poster black-green'), sw('#dcae3c', 'Warbler yellow'), sw('#5d7482', 'Slate blue'), sw('#c35f3a', 'Rust')),
    h('article', { class: 'piece overall' }, h('h3', null, 'The overall direction'),
      h('p', { class: 'spec' }, 'Before the details: is this the right kind of room?'),
      verdictRow('overall', 'Verdict on the overall direction'), commentBox('overall', 'Comment on the overall direction', 'Too safe? Too much? Missing something?')),
    h('h3', { class: 'sec' }, 'The pieces'),
    h('div', { class: 'pieces' }, cards),
    h('h3', { class: 'sec' }, 'What I still need to know'),
    h('p', { class: 'lead small' }, 'These decide sizes and the shopping list. Answer what you can.'),
    h('div', { class: 'brief' }, BRIEF.map(([k, q, ph]) => h('div', null, h('label', { for: 'b-' + k }, q),
      h('input', { id: 'b-' + k, type: 'text', value: get('brief')[k], placeholder: ph, oninput: e => { get('brief')[k] = e.target.value; saveSoon('brief'); }, onblur: () => { if (timers.get('brief')) save('brief'); } })))),
    h('div', { class: 'callout' }, h('p', null, 'When you have gone through the cards, tell Claude in the chat. The next round turns the pieces you approve into real products with prices, sized to your room.'), h('p', null, copy), box)));
  root.querySelectorAll('.spot').forEach(s => { const go = () => { const card = document.getElementById('piece-' + s.dataset.n); if (!card) return;
      card.scrollIntoView({ behavior: 'smooth', block: 'center' }); card.classList.add('flash'); setTimeout(() => card.classList.remove('flash'), 1400); };
    s.addEventListener('click', go); s.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }); });
  applyChoices(); status();
}

try { const raw = JSON.parse(localStorage.getItem(LS_KEY) || '{}') || {}; for (const k of KEYS) { const c = raw[k] ? clean(k, raw[k]) : null; if (c) data[k] = c; } } catch (e) { data = {}; }
window.RoomDraft = { mount(el) { if (root) return; root = el; build(); } };
connect();
})();
