/* Pick pieces view: real furniture, two at a time.
   Reads window.SR ({h, dbReady}) from the main page and window.GOODS from goods.js.
   One document per category under picks/<category>: { duels: [{a, b, w, t}], votes: {id: 1 | -1}, note, t }.
   w is 'a' or 'b' (that side won), 'tie' (liked both the same) or 'none' (neither; both get a downvote). */
(() => {
'use strict';
const { h, dbReady } = window.SR;
const GOODS = window.GOODS || [];
const GROUPS = [
  ['Bedroom', [['bed', 'Bed frame'], ['dresser', 'Dresser'], ['nightstand', 'Nightstand'], ['bedchair', 'Bedroom chair'], ['desk', 'Bedroom desk']]],
  ['Living room', [['sofa', 'Sofa'], ['coffee', 'Coffee table'], ['livingchair', 'Living room chair']]],
  ['Dining room', [['dtable', 'Dining table'], ['dchair', 'Dining chairs'], ['nook', 'Corner dining bench'], ['post', 'Table for the corner bench'], ['sideboard', 'Sideboard']]],
].map(([g, cs]) => [g, cs.filter(([c]) => GOODS.some(x => x.cat === c))]).filter(([, cs]) => cs.length);
const CATS = GROUPS.flatMap(g => g[1].map(c => c[0]));
const LABEL = Object.fromEntries(GROUPS.flatMap(g => g[1]));
const BY = new Map(GOODS.map(g => [g.id, g]));
const items = c => GOODS.filter(g => g.cat === c);
const LS_KEY = 'stylerefresh.picks.v1', CAT_KEY = 'stylerefresh.pickcat', OUTCOMES = ['a', 'b', 'tie', 'none'];
const target = c => { const n = items(c).length; return Math.min(14, n * (n - 1) / 2); };   // duels that give a usable ranking

let data = {}, db = null, failed = false, root = null, cat = CATS[0], mode = 'duel', pair = null, busy = false;
const more = new Set();   // categories where the user chose to keep comparing past the target
try { const c = localStorage.getItem(CAT_KEY); if (CATS.includes(c)) cat = c; } catch (e) { /* storage may be unavailable */ }

/* ---------- data ---------- */
function clean(c, r) {
  // Saved data is untrusted: keep only the fields and shapes this page writes.
  if (!r || typeof r !== 'object') r = {};
  const ids = new Set(items(c).map(g => g.id)), votes = {};
  const duels = Array.isArray(r.duels) ? r.duels.filter(d => d && ids.has(d.a) && ids.has(d.b) && d.a !== d.b && OUTCOMES.includes(d.w)).slice(0, 200)
    .map(d => ({ a: d.a, b: d.b, w: d.w, t: Number(d.t) || 0 })) : [];
  if (r.votes && typeof r.votes === 'object') for (const [k, v] of Object.entries(r.votes)) if (ids.has(k) && (v === 1 || v === -1)) votes[k] = v;
  return { duels, votes, note: String(r.note || '').slice(0, 2000), t: Number(r.t) || 0 };
}
function get(c) { if (!data[c]) data[c] = clean(c, {}); return data[c]; }
function saveLocal() { try { localStorage.setItem(LS_KEY, JSON.stringify(data)); } catch (e) { /* storage may be unavailable */ } }
const writers = new Map(); let noteTimer = null;
function push(c) {
  if (!db) return;
  const w = writers.get(c) || { busy: false, dirty: false };
  writers.set(c, w);
  if (w.busy) { w.dirty = true; return; }   // one write at a time per document
  w.busy = true;
  db.doc('picks/' + c).set(JSON.parse(JSON.stringify(data[c]))).then(() => { failed = false; }, () => { failed = true; })
    .finally(() => { w.busy = false; if (w.dirty) { w.dirty = false; push(c); } status(); });
}
function save(c) { clearTimeout(noteTimer); noteTimer = null; get(c).t = Date.now(); saveLocal(); push(c); status(); }
function status() {
  const el = document.getElementById('pick-status'); if (!el) return;
  el.textContent = !db ? 'Your picks are saved in this browser only. Use the copy button under Ranking to send them to Claude.'
    : failed ? 'The last pick did not save. It is kept in this browser and will be retried on your next pick.'
    : 'Your picks save as you go. Claude reads them from here.';
}
async function connect() {
  const d = await dbReady;
  if (!d) { status(); return; }
  try {
    const snap = await d.collection('picks').limit(100).get();
    db = d;
    const remote = {};
    for (const doc of snap.docs) if (CATS.includes(doc.id)) remote[doc.id] = clean(doc.id, doc.data());
    let changed = false;
    for (const [c, r] of Object.entries(remote)) if (!data[c] || r.t > data[c].t) { data[c] = r; changed = true; }
    saveLocal();
    for (const c of CATS) if (data[c] && data[c].t && (!remote[c] || data[c].t > remote[c].t)) push(c);
    if (root && changed && !busy) { pair = null; build(); }
  } catch (e) { db = null; }
  status();
}

/* ---------- scoring ---------- */
const pk = (a, b) => (a < b ? a + '|' + b : b + '|' + a);
function stats(c) {
  // Elo ratings replayed over the duels in the order they happened
  const S = new Map(items(c).map(g => [g.id, { elo: 1000, w: 0, l: 0, d: 0, n: 0 }])), met = new Set();
  for (const d of get(c).duels) {
    met.add(pk(d.a, d.b));
    if (d.w === 'none') continue;
    const A = S.get(d.a), B = S.get(d.b), ea = 1 / (1 + Math.pow(10, (B.elo - A.elo) / 400)), sa = d.w === 'a' ? 1 : d.w === 'b' ? 0 : 0.5;
    A.elo += 32 * (sa - ea); B.elo -= 32 * (sa - ea); A.n++; B.n++;
    if (sa === 1) { A.w++; B.l++; } else if (sa === 0) { B.w++; A.l++; } else { A.d++; B.d++; }
  }
  return { S, met };
}
// Pieces added after a category was ranked: each needs a few rounds before it has a place in the ranking.
const NEW_ROUNDS = 4;
function owed(c) {
  const { S, met } = stats(c), v = get(c).votes, act = items(c).filter(g => v[g.id] !== -1);
  return act.filter(g => g.added && S.get(g.id).n < NEW_ROUNDS && act.some(o => o.id !== g.id && !met.has(pk(g.id, o.id))));
}
function ranked(c) {
  const { S } = stats(c), v = get(c).votes;
  const all = items(c).map(g => Object.assign({ g, vote: v[g.id] || 0 }, S.get(g.id)));
  const order = (x, y) => (y.elo - x.elo) || (y.vote - x.vote) || (y.n - x.n);
  return { live: all.filter(x => x.vote !== -1).sort(order), out: all.filter(x => x.vote === -1).sort(order) };
}
function nextPair(c) {
  // Two pieces still in the running that have not met: prefer the ones seen least, then the closest in rating.
  const { S, met } = stats(c), v = get(c).votes, act = items(c).filter(g => v[g.id] !== -1);
  const fresh = new Set(owed(c).map(g => g.id));   // while a new piece is short of rounds, every pair has one in it
  let best = null, bs = Infinity;
  for (let i = 0; i < act.length; i++) for (let j = i + 1; j < act.length; j++) {
    const a = act[i].id, b = act[j].id; if (met.has(pk(a, b))) continue;
    if (fresh.size && !fresh.has(a) && !fresh.has(b)) continue;
    const s = (S.get(a).n + S.get(b).n) * 0.6 + Math.abs(S.get(a).elo - S.get(b).elo) / 100 + Math.random() * 0.5;
    if (s < bs) { bs = s; best = Math.random() < 0.5 ? [a, b] : [b, a]; }
  }
  return best;
}
function validPair(c) {
  if (!pair) return false;
  const v = get(c).votes, { met } = stats(c);
  return BY.get(pair[0]).cat === c && v[pair[0]] !== -1 && v[pair[1]] !== -1 && !met.has(pk(pair[0], pair[1]));
}

/* ---------- actions ---------- */
function decide(w) {
  if (busy || !pair) return;
  const r = get(cat), [a, b] = pair;
  r.duels.push({ a, b, w, t: Date.now() });
  if (w === 'none') { r.votes[a] = -1; r.votes[b] = -1; }
  save(cat);
  const cards = root.querySelectorAll('.duel .gcard');
  if (cards.length === 2) { cards[0].dataset.result = w === 'a' || w === 'tie' ? 'won' : 'lost'; cards[1].dataset.result = w === 'b' || w === 'tie' ? 'won' : 'lost'; }
  busy = true;
  setTimeout(() => { busy = false; pair = null; build(); }, 320);
}
function undo() {
  if (busy) return;
  const r = get(cat), d = r.duels.pop(); if (!d) return;
  if (d.w === 'none') { delete r.votes[d.a]; delete r.votes[d.b]; }
  save(cat); pair = [d.a, d.b]; build();
}
function setVote(id, v) {
  if (busy) return;
  const c = BY.get(id).cat, r = get(c);
  if (r.votes[id] === v) delete r.votes[id]; else r.votes[id] = v;
  save(c); build();
}
function setCat(c) {
  if (busy || !CATS.includes(c)) return;
  if (noteTimer) save(cat);
  cat = c; pair = null;
  try { localStorage.setItem(CAT_KEY, c); } catch (e) { /* storage may be unavailable */ }
  build();
}
const nextCat = () => CATS.slice(CATS.indexOf(cat) + 1).concat(CATS).find(c => c !== cat && (get(c).duels.length < target(c) || owed(c).length) && nextPair(c));

/* ---------- view ---------- */
const usd = n => '$' + Math.round(n).toLocaleString('en-US');
function priceLine(g) {
  if (!g.shown) return g.pmax > g.pmin ? usd(g.pmin) + ' to ' + usd(g.pmax) : usd(g.price);
  if (g.pmin < g.price) return usd(g.price) + ' as shown · from ' + usd(g.pmin);
  if (g.pmax > g.price) return usd(g.price) + ' as shown · up to ' + usd(g.pmax);
  return usd(g.price);
}
const storeLink = g => h('a', { class: 'store', href: g.url, target: '_blank', rel: 'noopener' }, 'See it at ' + g.store);
function voteBtns(g, labels) {
  const v = get(g.cat).votes[g.id] || 0;
  return h('div', { class: 'gv', role: 'group', 'aria-label': 'Your vote on ' + g.name },
    h('button', { class: 'gvb up', 'aria-pressed': v === 1, 'aria-label': 'Upvote', title: 'Upvote: I would live with this whatever it is up against', onclick: e => { e.stopPropagation(); setVote(g.id, 1); } }, '▲', labels ? h('span', null, ' Upvote') : null),
    h('button', { class: 'gvb down', 'aria-pressed': v === -1, 'aria-label': 'Rule out', title: 'Downvote: rule it out, do not show it again', onclick: e => { e.stopPropagation(); setVote(g.id, -1); } }, '▼', labels ? h('span', null, ' Rule out') : null));
}
function card(g, side) {
  return h('article', { class: 'gcard' },
    h('button', { class: 'gphoto', 'aria-label': 'Pick the ' + g.name + ' from ' + g.store, onclick: () => decide(side) },
      goodsPic(g, { alt: g.name + ', ' + g.store, width: g.w, height: g.h })),
    h('div', { class: 'gbody' },
      h('h3', null, g.name, g.added && !stats(g.cat).S.get(g.id).n ? h('span', { class: 'gnew' }, 'New') : null),
      h('p', { class: 'gmeta' }, g.store + ' · ' + priceLine(g)),
      g.shown ? h('p', { class: 'gshown' }, 'Shown: ' + g.shown) : null,
      h('button', { class: 'gpick', onclick: () => decide(side) }, 'This one'),
      h('div', { class: 'grow' }, voteBtns(g, true), storeLink(g))));
}
function topThree(c) {
  return h('ol', { class: 'podium' }, ranked(c).live.slice(0, 3).map(x => h('li', null,
    goodsPic(x.g, { alt: '', loading: 'lazy' }), h('div', null, h('b', null, x.g.name), h('span', null, x.g.store + ' · ' + priceLine(x.g))))));
}
function duelView() {
  const r = get(cat), n = r.duels.length, T = target(cat), label = LABEL[cat].toLowerCase(), fresh = owed(cat).length;
  if (!validPair(cat)) pair = nextPair(cat);
  const head = h('div', { class: 'dhead' },
    h('p', { class: 'dq' }, 'Which ' + (cat === 'dchair' ? 'dining chair' : label) + ' would you rather live with?'),
    h('span', { class: 'dcount' }, n < T ? 'Round ' + (n + 1) + ' of ' + T : fresh ? n + ' rounds done · ' + fresh + (fresh === 1 ? ' new piece' : ' new pieces') + ' to place' : n + ' rounds done'),
    h('button', { class: 'ghost', disabled: !n, onclick: undo }, 'Undo last'));
  const nc = nextCat();
  const onward = extra => h('div', { class: 'drow' },
    nc ? h('button', { class: 'gpick wide', onclick: () => setCat(nc) }, 'Next: ' + LABEL[nc].toLowerCase()) : null, extra,
    h('button', { class: 'ghost', onclick: () => { mode = 'rank'; build(); } }, 'See the ranking'));
  if (!pair) return [head, h('div', { class: 'callout' },
    h('p', null, items(cat).filter(g => r.votes[g.id] !== -1).length < 2 ? 'You have ruled out all but one of these, so there is nothing left to compare. Undo a downvote under Ranking to bring a piece back.'
      : 'You have compared every pair that is still in the running. That is as much as these can tell me.'), topThree(cat), onward(null))];
  if (n >= T && !fresh && !more.has(cat)) return [head, h('div', { class: 'callout' },
    h('p', null, 'That is enough to rank these. Your front-runners so far:'), topThree(cat),
    onward(h('button', { class: 'ghost', onclick: () => { more.add(cat); build(); } }, 'Keep comparing these')))];
  const [a, b] = pair.map(id => BY.get(id));
  return [head,
    h('div', { class: 'duel' }, card(a, 'a'), card(b, 'b')),
    h('div', { class: 'drow mid' },
      h('button', { class: 'ghost', onclick: () => decide('tie') }, 'I like both the same'),
      h('button', { class: 'ghost', onclick: () => decide('none') }, 'Neither')),
    h('p', { class: 'keys' }, h('kbd', null, '←'), ' left · ', h('kbd', null, '→'), ' right · ', h('kbd', null, '↑'), ' both · ', h('kbd', null, '↓'), ' neither')];
}
function record(x) {
  if (!x.n) return 'Not compared yet';
  return x.w + (x.w === 1 ? ' win' : ' wins') + ' · ' + x.l + (x.l === 1 ? ' loss' : ' losses') + (x.d ? ' · ' + x.d + (x.d === 1 ? ' tie' : ' ties') : '');
}
function summary() {
  const L = ['StyleRefresh furniture picks (head to head)', ''];
  for (const c of CATS) {
    const r = get(c); if (!r.duels.length && !Object.keys(r.votes).length && !r.note.trim()) continue;
    const { live, out } = ranked(c);
    L.push(LABEL[c] + ' (' + r.duels.length + ' rounds):');
    live.forEach((x, i) => L.push('  ' + (i + 1) + '. ' + x.g.name + ' (' + x.g.store + ', ' + usd(x.g.price) + ') ' + record(x).toLowerCase() + (x.vote === 1 ? ' · upvoted' : '')));
    if (out.length) L.push('  Ruled out: ' + out.map(x => x.g.name + ' (' + x.g.store + ')').join('; '));
    if (r.note.trim()) L.push('  Note: ' + r.note.trim());
    L.push('');
  }
  return L.join('\n');
}
function rankView() {
  const r = get(cat), { live, out } = ranked(cat);
  const row = (x, i) => h('li', { class: 'rrow' + (x.vote === -1 ? ' out' : '') },
    h('span', { class: 'rn' }, x.vote === -1 ? '–' : String(i + 1)),
    goodsPic(x.g, { alt: '', loading: 'lazy' }),
    h('div', { class: 'rbody' }, h('b', null, x.g.name), h('span', null, x.g.store + ' · ' + priceLine(x.g)), h('span', null, record(x), ' · ', storeLink(x.g))),
    voteBtns(x.g, false));
  const box = h('textarea', { class: 'copybox', readonly: true, hidden: true, 'aria-label': 'Your picks as text' });
  const copy = h('button', { class: 'ghost', onclick: async () => { const t = summary();
    try { await navigator.clipboard.writeText(t); copy.textContent = 'Copied'; } catch (e) { box.hidden = false; box.value = t; box.select(); copy.textContent = 'Select the text below and copy it'; } } }, 'Copy all my picks as text');
  return [
    h('p', { class: 'sub' }, r.duels.length ? 'Ordered by how each piece did in your ' + r.duels.length + (r.duels.length === 1 ? ' round' : ' rounds') + ', weighted by what it was up against. The arrows are your own verdict: ▲ keeps a piece on the shortlist, ▼ rules it out.'
      : 'Nothing compared here yet, so this is just the list. The arrows work on their own: ▲ keeps a piece on the shortlist, ▼ rules it out.'),
    h('ol', { class: 'rlist' }, live.map(row)),
    out.length ? h('h2', { class: 'rhead' }, 'Ruled out') : null,
    out.length ? h('ol', { class: 'rlist' }, out.map(row)) : null,
    h('h2', { class: 'rhead' }, h('label', { for: 'pick-note' }, 'Anything these have in common, or that none of them get right?')),
    h('textarea', { id: 'pick-note', placeholder: 'e.g. I keep picking the low ones with visible legs. Nothing here is cheap enough.',
      oninput: e => { r.note = e.target.value; r.t = Date.now(); saveLocal(); clearTimeout(noteTimer); const c = cat; noteTimer = setTimeout(() => save(c), 700); },
      onblur: () => { if (noteTimer) save(cat); } }, r.note),
    h('div', { class: 'callout', style: 'margin-top:22px' }, h('p', null, 'When you have been through the categories you care about, tell Claude in the chat. The next room drafts get built around the winners.'), h('p', null, copy), box)];
}
function build() {
  const stores = [...new Set(GOODS.map(g => g.store))];
  const chips = GROUPS.map(([g, cs]) => h('div', { class: 'cgroup' }, h('span', { class: 'tl' }, g),
    cs.map(([c, name]) => { const n = get(c).duels.length, T = target(c), f = owed(c).length;
      return h('button', { class: 'chip', 'aria-pressed': c === cat, onclick: () => setCat(c) }, name,
        f && n >= T ? h('i', null, ' +' + f + ' new') : n ? h('i', { class: n >= T ? 'done' : '' }, n >= T ? ' ✓' : ' ' + n + '/' + T) : null); })));
  const modes = h('div', { class: 'seg2', role: 'group', 'aria-label': 'View' },
    h('button', { 'aria-pressed': mode === 'duel', onclick: () => { mode = 'duel'; build(); } }, 'Head to head'),
    h('button', { 'aria-pressed': mode === 'rank', onclick: () => { mode = 'rank'; build(); } }, 'Ranking'));
  const y = root.scrollTop;
  root.replaceChildren(h('div', { class: 'wrap picks' },
    h('p', { class: 'lede' }, 'Real pieces, two at a time'),
    h('p', { class: 'sub' }, 'Each card is a piece you can buy today, with the store’s own photo and price. Pick the one you would rather live with. About fourteen rounds ranks a category. Twenty more pieces were added on 25 December: a category marked “+2 new” needs about four rounds for each new piece to find its place among the ones you have ranked. The corner dining benches and the tables that go with them are new categories, all unranked.'),
    h('div', { class: 'cats' }, chips),
    h('div', { class: 'modebar' }, h('h2', { class: 'ptitle' }, LABEL[cat]), modes),
    mode === 'duel' ? duelView() : rankView(),
    h('p', { class: 'savenote', id: 'pick-status' }),
    h('p', { class: 'fine' }, 'Prices are what each store listed on 6 December 2026, or on 25 December 2026 for the twenty pieces marked New and 1 January 2027 for the corner dining benches and their tables, and will drift; “as shown” is the finish in the photo. Dining chairs sold in pairs say so in the name. The pieces come from ' +
      stores.slice(0, -1).join(', ') + ' and ' + stores[stores.length - 1] + '. West Elm, Pottery Barn, CB2, Crate & Barrel and Article do not let a program read their pages, so they are not here, except for two pieces from Article: the Rosin bench, which is from your own photo and screenshot, and the Hendrick table, whose price comes from a web search.')));
  root.scrollTop = y;
  status();
}

document.addEventListener('keydown', e => {
  if (!root || root.hidden || mode !== 'duel' || !pair || e.metaKey || e.ctrlKey || e.altKey) return;
  if (/^(TEXTAREA|INPUT|SELECT)$/.test(e.target.tagName)) return;
  if (!root.querySelector('.duel')) return;
  const w = { ArrowLeft: 'a', ArrowRight: 'b', ArrowUp: 'tie', ArrowDown: 'none' }[e.key];
  if (w) { e.preventDefault(); decide(w); }
});

try { const raw = JSON.parse(localStorage.getItem(LS_KEY) || '{}') || {}; for (const c of CATS) if (raw[c]) data[c] = clean(c, raw[c]); } catch (e) { data = {}; }
window.Duels = { mount(el) { if (!root) { root = el; } build(); } };
connect();
})();
