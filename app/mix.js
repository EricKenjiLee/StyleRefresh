/* Puts a picture of a room together from separately rendered pieces, so any piece can stand with any other.
   A folder (see render/mixpack.py) holds base.jpg, the room with every slot empty, and for each slot a sheet of
   its pieces one under the other: <sheet>.jpg, each piece's crop of the picture, and <sheet>.png, the same crops
   as data: red is how much of the pixel the piece covers, green its distance from the camera (1 near to 255 far),
   blue the shadow it throws on the room (at a quarter of the size, in the crop's top left corner; 255 elsewhere).
   layers.json says where each crop sits in the picture and in its sheet:
   {"size": [w, h], "layers": {name: [x, y, w, h]}, "in": {name: [sheet, y]}}.

   Mix.show(canvas, folder, names) draws base.jpg darkened by every piece's shadow, then the pieces over it,
   farthest first, pixel by pixel. It resolves to {missing: [names not in the folder yet]}.
   Mix.sheet(canvas, folder, names, frame) does the same for one view of a walkaround, where each file holds a few views side by side. */
(() => {
'use strict';
const cache = new Map();
const once = (key, make) => { if (!cache.has(key)) { const p = make(); p.catch(() => cache.delete(key)); cache.set(key, p); } return cache.get(key); };
const info = folder => once(folder + 'layers.json', () => fetch(folder + 'layers.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error('layers'); return r.json(); }));
const image = url => once(url, () => new Promise((ok, no) => { const im = new Image(); im.decoding = 'async'; im.onload = () => ok(im); im.onerror = () => no(new Error(url)); im.src = url; }));
const scratch = document.createElement('canvas'), sctx = scratch.getContext('2d', { willReadFrequently: true });
// the pixels of part of an image
function pixels(im, sx, sy, w, h) {
  scratch.width = w; scratch.height = h;
  sctx.drawImage(im, sx, sy, w, h, 0, 0, w, h);
  return sctx.getImageData(0, 0, w, h).data;
}
// the shadow of a piece at full size: it is kept at a quarter of the size in the top left corner of the blue channel
function shade(data, w, h) {
  const qw = Math.ceil(w / 4), qh = Math.ceil(h / 4), out = new Uint8Array(w * h);
  const i0 = new Int32Array(w), i1 = new Int32Array(w), fx = new Float32Array(w);
  for (let i = 0; i < w; i++) { const u = Math.min(qw - 1, Math.max(0, (i + 0.5) / 4 - 0.5)); i0[i] = Math.floor(u); i1[i] = Math.min(qw - 1, i0[i] + 1); fx[i] = u - i0[i]; }
  for (let j = 0; j < h; j++) {
    const v = Math.min(qh - 1, Math.max(0, (j + 0.5) / 4 - 0.5)), j0 = Math.floor(v), j1 = Math.min(qh - 1, j0 + 1), fy = v - j0, r0 = j0 * w, r1 = j1 * w, o = j * w;
    for (let i = 0; i < w; i++) {
      const a = data[(r0 + i0[i]) * 4 + 2], b = data[(r0 + i1[i]) * 4 + 2], c = data[(r1 + i0[i]) * 4 + 2], d = data[(r1 + i1[i]) * 4 + 2];
      out[o + i] = (a + (b - a) * fx[i]) * (1 - fy) + (c + (d - c) * fx[i]) * fy + 0.5;
    }
  }
  return out;
}
// the middle depth of a piece, to order the pieces from far to near
function depthOf(data) {
  let sum = 0, n = 0;
  for (let i = 0; i < data.length; i += 16) if (data[i] > 128) { sum += data[i + 1]; n++; }
  return n ? sum / n : 255;
}
// base: {data, W, H}; parts: [{x, y, w, h, col, data}] with col and data the pixels of the two crops
function compose(canvas, base, parts) {
  const W = base.W, H = base.H, out = new Uint8ClampedArray(base.data);
  for (const p of parts) {                                   // shadows on the room
    const dark = shade(p.data, p.w, p.h);
    for (let j = 0; j < p.h; j++) {
      let s = j * p.w, o = ((p.y + j) * W + p.x) * 4;
      for (let i = 0; i < p.w; i++, s++, o += 4) {
        const k = dark[s];
        if (k < 255) { out[o] = out[o] * k / 255; out[o + 1] = out[o + 1] * k / 255; out[o + 2] = out[o + 2] * k / 255; }
      }
    }
  }
  const P = new Float32Array(W * H * 3), C = new Float32Array(W * H), Z = new Uint16Array(W * H).fill(256);
  for (const p of parts.slice().sort((a, b) => b.depth - a.depth)) {      // the pieces, farthest first
    for (let j = 0; j < p.h; j++) {
      let s = j * p.w * 4, o = (p.y + j) * W + p.x;
      for (let i = 0; i < p.w; i++, s += 4, o++) {
        const a = p.data[s] / 255;
        if (a === 0) continue;
        const d = p.data[s + 1], q = o * 3;
        if (d <= Z[o]) {                                       // in front of what is already there
          P[q] = p.col[s] * a + P[q] * (1 - a); P[q + 1] = p.col[s + 1] * a + P[q + 1] * (1 - a); P[q + 2] = p.col[s + 2] * a + P[q + 2] * (1 - a);
          C[o] = a + C[o] * (1 - a);
          if (a > 0.5) Z[o] = d;
        } else {                                               // behind it: only where it does not cover
          const t = (1 - C[o]) * a;
          P[q] += p.col[s] * t; P[q + 1] += p.col[s + 1] * t; P[q + 2] += p.col[s + 2] * t;
          C[o] += t;
        }
      }
    }
  }
  for (let o = 0, q = 0, i = 0; o < W * H; o++, q += 3, i += 4) {
    const c = C[o];
    if (c > 0) { out[i] = P[q] + out[i] * (1 - c); out[i + 1] = P[q + 1] + out[i + 1] * (1 - c); out[i + 2] = P[q + 2] + out[i + 2] * (1 - c); }
  }
  if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
  canvas.getContext('2d').putImageData(new ImageData(out, W, H), 0, 0);
}
const turn = new WeakMap();        // the latest request for each canvas wins
async function show(canvas, folder, names) {
  const mine = {}; turn.set(canvas, mine);
  const meta = await info(folder), [W, H] = meta.size;
  const have = names.filter(n => meta.layers[n]), missing = names.filter(n => !meta.layers[n]);
  const at = n => meta.in[n];                                // [sheet, how far down it]
  const [baseIm, ...ims] = await Promise.all([image(folder + 'base.jpg'), ...have.flatMap(n => [image(folder + at(n)[0] + '.jpg'), image(folder + at(n)[0] + '.png')])]);
  if (turn.get(canvas) !== mine) return { missing, stale: true };
  const parts = have.map((n, k) => { const [x, y, w, h] = meta.layers[n], data = pixels(ims[2 * k + 1], 0, at(n)[1], w, h);
    return { x, y, w, h, col: pixels(ims[2 * k], 0, at(n)[1], w, h), data, depth: depthOf(data) }; });
  const base = await once(folder + 'base#px', async () => ({ W, H, data: pixels(baseIm, 0, 0, W, H) }));
  compose(canvas, base, parts);
  return { missing };
}
/* One frame of a walkaround. The folder's layers.json is {"size": [w, h], "frames": n, "per": k, "base_per": b,
   "layers": {name: {"cell": [w, h], "at": [[x, y, w, h] for each frame]}}}. Each file holds a few frames side by
   side: base.<g>.jpg has frames g*b to g*b+b-1, each w wide, and <name>.<g>.jpg and .png have frames g*k to g*k+k-1
   of a piece, each cell cell[0] wide with the frame's crop in its top left corner. */
async function sheet(canvas, folder, names, frame) {
  const mine = {}; turn.set(canvas, mine);
  const meta = await info(folder), [W, H] = meta.size, g = Math.floor(frame / meta.per), c = frame % meta.per, bp = meta.base_per;
  const have = names.filter(n => meta.layers[n]), missing = names.filter(n => !meta.layers[n]);
  const [baseIm, ...ims] = await Promise.all([image(folder + 'base.' + Math.floor(frame / bp) + '.jpg'), ...have.flatMap(n => [image(folder + n + '.' + g + '.jpg'), image(folder + n + '.' + g + '.png')])]);
  if (turn.get(canvas) !== mine) return { missing, stale: true };
  const parts = have.map((n, k) => { const L = meta.layers[n], [x, y, w, h] = L.at[frame], sx = c * L.cell[0], data = pixels(ims[2 * k + 1], sx, 0, w, h);
    return { x, y, w, h, col: pixels(ims[2 * k], sx, 0, w, h), data, depth: depthOf(data) }; });
  compose(canvas, { W, H, data: pixels(baseIm, (frame % bp) * W, 0, W, H) }, parts);
  return { missing };
}
window.Mix = { show, sheet, info };
})();
