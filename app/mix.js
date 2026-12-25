/* Puts a picture of a room together from separately rendered pieces, so any piece can stand with any other.
   A folder (see render/mixpack.py) holds base.jpg, the room with every slot empty, and for each slot a sheet of
   its pieces one under the other: <sheet>.jpg, each piece's crop of the picture, and <sheet>.png, the same crops
   as data: red is how much of the pixel the piece covers, green its distance from the camera (1 near to 255 far),
   blue the shadow it throws on the room (at a quarter of the size, in the crop's top left corner; 255 elsewhere).
   layers.json says where each crop sits in the picture and in its sheet:
   {"size": [w, h], "layers": {name: [x, y, w, h]}, "in": {name: [sheet, y]}}.

   Mix.show(canvas, folder, names) draws base.jpg darkened by every piece's shadow, then the pieces over it,
   farthest first, pixel by pixel. It resolves to {missing: [names not in the folder yet]}.
   Mix.sheet(canvas, folder, names, frame) does the same for one view of a walkaround, whose files hold several views each. */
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
// of `data`, whose rows are `stride` pixels long
function shade(data, stride, w, h) {
  const qw = Math.ceil(w / 4), qh = Math.ceil(h / 4), out = new Uint8Array(w * h);
  const i0 = new Int32Array(w), i1 = new Int32Array(w), fx = new Float32Array(w);
  for (let i = 0; i < w; i++) { const u = Math.min(qw - 1, Math.max(0, (i + 0.5) / 4 - 0.5)); i0[i] = Math.floor(u); i1[i] = Math.min(qw - 1, i0[i] + 1); fx[i] = u - i0[i]; }
  for (let j = 0; j < h; j++) {
    const v = Math.min(qh - 1, Math.max(0, (j + 0.5) / 4 - 0.5)), j0 = Math.floor(v), j1 = Math.min(qh - 1, j0 + 1), fy = v - j0, r0 = j0 * stride, r1 = j1 * stride, o = j * w;
    for (let i = 0; i < w; i++) {
      const a = data[(r0 + i0[i]) * 4 + 2], b = data[(r0 + i1[i]) * 4 + 2], c = data[(r1 + i0[i]) * 4 + 2], d = data[(r1 + i1[i]) * 4 + 2];
      out[o + i] = (a + (b - a) * fx[i]) * (1 - fy) + (c + (d - c) * fx[i]) * fy + 0.5;
    }
  }
  return out;
}
/* A piece ready to draw: {x, y, w, h, col, dep, dw, half, dark, depth}. col: its pixels, with its cover as their
   alpha. dep: its distance from the camera, in rows of dw; half says that dep is at half the size. dark: its shadow
   on the room at full size. depth: its middle distance, to order the pieces from far to near. */
function piece(x, y, w, h, col, dep, dw, half, dark) {
  let sum = 0, n = 0;
  for (let j = 0; j < h; j += 2) for (let i = (j >> 1) % 2; i < w; i += 2) if (col[(j * w + i) * 4 + 3] > 128) { sum += dep[half ? (j >> 1) * dw + (i >> 1) : j * dw + i]; n++; }
  return { x, y, w, h, col, dep, dw, half, dark, depth: n ? sum / n : 255 };
}
// from a still's two crops: the colour, and the data (red cover, green distance, blue shadow)
function fromData(x, y, w, h, col, data) {
  const dep = new Uint8Array(w * h);
  for (let k = 0, s = 0; k < w * h; k++, s += 4) { col[s + 3] = data[s]; dep[k] = data[s + 1]; }
  return piece(x, y, w, h, col, dep, w, false, shade(data, w, w, h));
}
// from a walkaround's two crops: the colour with its cover, and the half-size data (green distance, blue shadow)
function fromAux(x, y, w, h, col, aux) {
  const hw = Math.ceil(w / 2), hh = Math.ceil(h / 2), dep = new Uint8Array(hw * hh);
  for (let k = 0, s = 1; k < hw * hh; k++, s += 4) dep[k] = aux[s];
  return piece(x, y, w, h, col, dep, hw, true, shade(aux, hw, w, h));
}
// base: {data, W, H}; parts: pieces as piece() makes them
function compose(canvas, base, parts) {
  const W = base.W, H = base.H, out = new Uint8ClampedArray(base.data);
  for (const p of parts) {                                   // shadows on the room
    const dark = p.dark;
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
    const col = p.col, dep = p.dep, dw = p.dw, half = p.half;
    for (let j = 0; j < p.h; j++) {
      let s = j * p.w * 4, o = (p.y + j) * W + p.x;
      const row = half ? (j >> 1) * dw : j * dw;
      for (let i = 0; i < p.w; i++, s += 4, o++) {
        const a = col[s + 3] / 255;
        if (a === 0) continue;
        const d = dep[half ? row + (i >> 1) : row + i], q = o * 3;
        if (d <= Z[o]) {                                       // in front of what is already there
          P[q] = col[s] * a + P[q] * (1 - a); P[q + 1] = col[s + 1] * a + P[q + 1] * (1 - a); P[q + 2] = col[s + 2] * a + P[q + 2] * (1 - a);
          C[o] = a + C[o] * (1 - a);
          if (a > 0.5) Z[o] = d;
        } else {                                               // behind it: only where it does not cover
          const t = (1 - C[o]) * a;
          P[q] += col[s] * t; P[q + 1] += col[s + 1] * t; P[q + 2] += col[s + 2] * t;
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
  const parts = have.map((n, k) => { const [x, y, w, h] = meta.layers[n];
    return fromData(x, y, w, h, pixels(ims[2 * k], 0, at(n)[1], w, h), pixels(ims[2 * k + 1], 0, at(n)[1], w, h)); });
  const base = await once(folder + 'base#px', async () => ({ W, H, data: pixels(baseIm, 0, 0, W, H) }));
  compose(canvas, base, parts);
  return { missing };
}
/* One frame of a walkaround. The folder's layers.json is {"v": 2, "size": [w, h], "frames": n, "per": k,
   "base_per": b, "aux_cols": c, "layers": {name: {"cell": [w, h], "at": [[x, y, w, h] for each frame]}}}.
   base.<g>.jpg has frames g*b to g*b+b-1 side by side, each w wide. <name>.<g>.webp has frames g*k to g*k+k-1 of a
   piece side by side, in cells cell[0] wide with the frame's crop in the top left corner and the piece's cover as
   the picture's alpha. <name>.png has every frame, c to a row, in cells half that size: green is the distance,
   blue the shadow. Without "v" it is the first form: <name>.<g>.jpg (colour) and <name>.<g>.png (data, full size). */
async function sheet(canvas, folder, names, frame) {
  const mine = {}; turn.set(canvas, mine);
  const meta = await info(folder), [W, H] = meta.size, g = Math.floor(frame / meta.per), c = frame % meta.per, bp = meta.base_per, v2 = meta.v === 2;
  const have = names.filter(n => meta.layers[n]), missing = names.filter(n => !meta.layers[n]);
  const files = n => v2 ? [image(folder + n + '.' + g + '.webp'), image(folder + n + '.png')] : [image(folder + n + '.' + g + '.jpg'), image(folder + n + '.' + g + '.png')];
  const [baseIm, ...ims] = await Promise.all([image(folder + 'base.' + Math.floor(frame / bp) + '.jpg'), ...have.flatMap(files)]);
  if (turn.get(canvas) !== mine) return { missing, stale: true };
  const parts = have.map((n, k) => { const L = meta.layers[n], [x, y, w, h] = L.at[frame], sx = c * L.cell[0], col = pixels(ims[2 * k], sx, 0, w, h);
    if (!v2) return fromData(x, y, w, h, col, pixels(ims[2 * k + 1], sx, 0, w, h));
    const hw = Math.ceil(L.cell[0] / 2), hh = Math.ceil(L.cell[1] / 2), ac = meta.aux_cols;
    return fromAux(x, y, w, h, col, pixels(ims[2 * k + 1], (frame % ac) * hw, Math.floor(frame / ac) * hh, Math.ceil(w / 2), Math.ceil(h / 2))); });
  compose(canvas, { W, H, data: pixels(baseIm, (frame % bp) * W, 0, W, H) }, parts);
  return { missing };
}
window.Mix = { show, sheet, info };
})();
