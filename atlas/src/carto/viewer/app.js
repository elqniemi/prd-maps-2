'use strict';
// Offline map viewer. M: tile and label index, ST: stations, PL: station plates, PN: places (data/*.js). Unit of the map: page metres, x right, y down.
const $ = s => document.querySelector(s), cv = $('#map'), cx = cv.getContext('2d', {alpha: false}), N = M.n;
const V = {x: (M.ext[0]+M.ext[2])/2, y: (M.ext[1]+M.ext[3])/2, g: 200, night: 0, real: 0, cut: 1, planned: 0, labels: 1};   // centre, metres per css px, switches
let W = 0, H = 0, R = 1, dirty = true, anim = null;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), hyp = Math.hypot;

// ---- index
const has = (l, z, x, y, I = M.ix) => { const r = I[l]?.[z]?.[y]; if (!r) return false; let a = 0, b = r.length-1; while (a <= b) { const m = (a+b) >> 1; if (x < r[m][0]) b = m-1; else if (x > r[m][1]) a = m+1; else return true; } return false; };
const LV = {}; for (const z in M.lb) { LV[z] = new Map(); for (const k of M.lb[z]) LV[z].set(k, null); }
window.LB = (z, x, y, v) => { LV[z].set(x+'_'+y, v); dirty = true; };

// ---- pictures: least recently used cache
const IM = new Map(); let busy = 0, queue = [];
function image(k) { let e = IM.get(k); if (e) { IM.delete(k); IM.set(k, e); return e.ok ? e.im : null; } queue.push(k); return null; }
function pump() {
  for (const k of queue) { if (busy >= 12) break; if (IM.has(k)) continue; const e = {im: new Image(), ok: false}; IM.set(k, e); busy++; e.im.onload = () => { e.ok = true; busy--; dirty = true; }; e.im.onerror = () => { busy--; dirty = true; }; e.im.src = 'tiles/'+k+(has(...k.split(/[/_](?=\d)/), M.av) ? '.avif' : '.webp'); }
  queue = []; if (IM.size > 900) for (const [k, e] of IM) { if (IM.size <= 700) break; if (e.ok) IM.delete(k); }
}
function nets() { const p = V.real ? (V.cut && V.labels ? ['ghost_planned', 'arrow_planned', 'ghost_uc', 'ghost', 'arrow_uc', 'arrow'] : ['ghost_planned', 'ghost_uc', 'ghost']) : ['rail', 'planned', 'uc', 'lines']; return V.planned ? p : p.filter(l => !l.endsWith('planned')); }
function pictures() {
  const z = clamp(Math.floor(Math.log2(V.g/R/M.g0)+.35), 0, M.nz-1), s = N*M.g0*2**z, q = R/V.g, L = V.x-W/2*V.g, T = V.y-H/2*V.g, day = V.night ? 'n' : 'd', net = nets();
  for (let y = Math.floor(T/s); y*s < T+H*V.g; y++) for (let x = Math.floor(L/s); x*s < L+W*V.g; x++) {
    const X0 = Math.round((x*s-L)*q), Y0 = Math.round((y*s-T)*q), w = Math.round(((x+1)*s-L)*q)-X0, h = Math.round(((y+1)*s-T)*q)-Y0; let src = null;
    for (let k = 0; z+k < M.nz && !src; k++) { const a = x >> k, b = y >> k; if (V.cut && has('cd', z+k, a, b)) src = ['c', k, a, b]; else if (has('bd', z+k, a, b)) src = ['b', k, a, b]; }
    if (!src) continue;
    // while the wanted tile loads, the nearest loaded coarser one stands in
    const paint = (l, k, a, b) => { const im = image(`${l}/${z+k}/${a}_${b}`); if (!im) return false; const f = N/2**k; cx.drawImage(im, (x-(a << k))*f, (y-(b << k))*f, f, f, X0, Y0, w, h); return true; };
    const ready = (l, k, a, b) => IM.get(`${l}/${z+k}/${a}_${b}`)?.ok;
    let [p, k, a, b] = src;
    if (!ready(p+day, k, a, b)) { image(`${p+day}/${z+k}/${a}_${b}`); for (let j = k+1; z+j < M.nz; j++) { const e = x >> j, f = y >> j, c = V.cut && ready('c'+day, j, e, f) ? 'c' : ready('b'+day, j, e, f) ? 'b' : 0; if (c) { p = c; k = j; a = e; b = f; break; } } }
    const wide = p === 'b' && has('b'+day+'l', z+k, a, b), calm = wide && !V.real ? 'l' : '';                                          // overview levels: calm ground under wide ribbons, or thin tracks
    if (wide) { if (paint('b'+day+calm, k, a, b) || calm && paint('b'+day, k, a, b)) for (const n of V.real ? ['real'+V.planned] : net) if (has('b'+day+n, z+k, a, b)) paint('b'+day+n, k, a, b); continue; }
    if (paint(p+day, k, a, b)) for (const n of net) { const l = p+(n[0] === 'a' ? n : day+n); if (has(l, z+k, a, b)) paint(l, k, a, b); }
  }
}

// ---- names: display lists drawn at screen size
const FW = {B: 700, M: 500, R: 400}, FC = {}, col = c => M.tok[c] ? M.tok[c][V.night] : c;
const font = (s, w, reg) => FC[s+w+reg] ??= `${FW[w]} ${s}px ${reg ? 'HK' : 'SC'}`;
function halo(P) {
  for (const p of P) {
    if (p[0] === 't' && p[8]) { cx.font = font(p[3], p[4], p[5]); cx.strokeStyle = col(p[9]); cx.lineWidth = 2*p[8]; cx.strokeText(p[6], p[1], p[2]); if (p[3] > 8) { cx.fillStyle = cx.strokeStyle; cx.fillText(p[6], p[1], p[2]); } }
    else if (p[0] === 'g' && p[6]) { cx.font = font(p[1], p[2], p[3]); cx.strokeStyle = col(p[7]); cx.lineWidth = 2*p[6]; along(p, 'strokeText'); if (p[1] > 8) { cx.fillStyle = cx.strokeStyle; along(p, 'fillText'); } }
  }
}
function along(p, f) { let i = 0; for (const c of p[4]) { const [x, y, a] = p[8][i++] || []; if (c === ' ' || x === undefined) continue; cx.save(); cx.translate(x, y); cx.rotate(a); cx[f](c, 0, 0); cx.restore(); } }
function fill(P) {
  for (const p of P) switch (p[0]) {
    case 't': cx.font = font(p[3], p[4], p[5]); cx.fillStyle = col(p[7]); cx.fillText(p[6], p[1], p[2]); break;
    case 'g': cx.font = font(p[1], p[2], p[3]); cx.fillStyle = col(p[5]); along(p, 'fillText'); break;
    case 'r': cx.beginPath(); cx.roundRect(p[1], p[2], p[3], p[4], p[5]); if (p[6]) { cx.fillStyle = col(p[6]); cx.fill(); } if (p[7]) { cx.strokeStyle = col(p[7]); cx.lineWidth = p[8]; cx.setLineDash(p[9] || []); cx.stroke(); cx.setLineDash([]); } break;
    case 'c': cx.beginPath(); cx.arc(p[1], p[2], p[3], 0, 7); if (p[4]) { cx.fillStyle = col(p[4]); cx.fill(); } if (p[5]) { cx.strokeStyle = col(p[5]); cx.lineWidth = p[6]; cx.stroke(); } break;
    case 'l': cx.beginPath(); p[3].forEach((q, i) => i ? cx.lineTo(...q) : cx.moveTo(...q)); cx.strokeStyle = col(p[1]); cx.lineWidth = p[2]; cx.stroke(); break;
    case 'p': cx.beginPath(); p[4].forEach((q, i) => i ? cx.lineTo(...q) : cx.moveTo(...q)); cx.closePath(); if (p[2]) { cx.strokeStyle = col(p[2]); cx.lineWidth = p[3]; cx.stroke(); } if (p[1]) { cx.fillStyle = col(p[1]); cx.fill(); }
  }
}
let shown = [];
function names() {
  shown = []; if (!V.labels) return;
  const L = V.x-W/2*V.g, T = V.y-H/2*V.g, want = clamp(Math.ceil(Math.log2(V.g/M.g0)-.24), 0, M.nz-1), lv = Object.keys(LV).map(Number); if (!lv.length) return;
  const chunk = z => M.ch*M.g0*2**z, at = z => LV[z].has(Math.floor(V.x/chunk(z))+'_'+Math.floor(V.y/chunk(z)));
  let z = lv.filter(q => q >= want).find(at) ?? lv[lv.length-1]; if (z < want) z = Math.max(...lv);
  const s = chunk(z), S = M.g0*2**z*M.kpx[z], e = S/V.g, f = Math.min(e/M.kpx[z], 1.45)*M.kpx[z]/e, bit = V.real ? (V.cut ? 4 : 8) : (V.cut ? 1 : 2), m = 120*V.g;   // f: names stop growing where no finer level exists
  for (let y = Math.floor((T-m)/s); y*s < T+H*V.g+m; y++) for (let x = Math.floor((L-m)/s); x*s < L+W*V.g+m; x++) {
    const k = x+'_'+y; if (!LV[z].has(k)) continue; const v = LV[z].get(k);
    if (v === null) { LV[z].set(k, []); const t = document.createElement('script'); t.src = `labels/${z}/${k}.js`; document.head.append(t); continue; }
    for (const o of v) { const b = o[4]; if (o[0] & bit && (V.planned ? o[1] !== 2 : o[1] !== 1) && b[2]*S > L && b[0]*S < L+W*V.g && b[3]*S > T && b[1]*S < T+H*V.g) shown.push(o); }
  }
  const set = o => { const a = e*R*f, c = (o[4][0]+o[4][2])/2, d = (o[4][1]+o[4][3])/2; cx.setTransform(a, 0, 0, a, ((c*S-L)/V.g)*R-c*a, ((d*S-T)/V.g)*R-d*a); };
  cx.lineJoin = 'round'; cx.textBaseline = 'alphabetic'; cx.fontKerning = 'none';
  for (const o of shown) { set(o); halo(o[5]); } for (const o of shown) { set(o); fill(o[5]); } cx.setTransform(1, 0, 0, 1, 0, 0);
  shown = shown.map(o => { const c = (o[4][0]+o[4][2])/2*S, d = (o[4][1]+o[4][3])/2*S, w = (o[4][2]-o[4][0])/2*S*f, h = (o[4][3]-o[4][1])/2*S*f; return [o[2], o[3], c-w, d-h, c+w, d+h]; });
}

// ---- frame
function draw() {
  requestAnimationFrame(draw); if (anim) anim(); if (!dirty) return; dirty = false;
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.fillStyle = M.void[V.night]; cx.fillRect(0, 0, cv.width, cv.height); cx.imageSmoothingQuality = 'high'; pictures(); names(); pump(); scale(); keep();
}
function size() { R = Math.min(devicePixelRatio || 1, 3); W = innerWidth; H = innerHeight; cv.width = Math.round(W*R); cv.height = Math.round(H*R); limits(); }
const gmax = () => Math.max((M.ext[2]-M.ext[0])/W, (M.ext[3]-M.ext[1])/H)*1.05;
function limits() { V.g = clamp(V.g, .08, gmax()); V.x = clamp(V.x, M.ext[0], M.ext[2]); V.y = clamp(V.y, M.ext[1], M.ext[3]); dirty = true; }
function scale() { let d = 110*V.g, e = 10**Math.floor(Math.log10(d)), n = [5, 2, 1].find(k => k*e <= d)*e; $('#scale i').style.width = n/V.g+'px'; $('#scale span').textContent = n >= 1000 ? n/1000+' km' : n+' m'; }
let kt; function keep() { clearTimeout(kt); kt = setTimeout(() => { try { history.replaceState(null, '', '#'+[V.x.toFixed(0), V.y.toFixed(0), V.g.toPrecision(4), [V.night, V.real, V.cut, V.planned, V.labels].join('')].join(',')); } catch {} }, 250); }
function read() { const a = location.hash.slice(1).split(','); if (a.length < 4 || a.some(q => q === '' || isNaN(q))) return false; [V.x, V.y, V.g] = a.map(Number); ['night', 'real', 'cut', 'planned', 'labels'].forEach((k, i) => V[k] = +(a[3][i] === '1')); return true; }

// ---- moving
const world = (px, py) => [V.x+(px-W/2)*V.g, V.y+(py-H/2)*V.g];
function zoomAt(px, py, k) { const [a, b] = world(px, py); V.g = clamp(V.g*k, .08, gmax()); V.x = a-(px-W/2)*V.g; V.y = b-(py-H/2)*V.g; limits(); }
function glide(px, py, k, ms = 220) { const t0 = performance.now(), g0 = V.g; anim = () => { const t = clamp((performance.now()-t0)/ms, 0, 1), e = 1-(1-t)**3; zoomAt(px, py, g0*k**e/V.g); if (t >= 1) anim = null; }; }
function fly(x, y, g) {
  const a = {...V}, t0 = performance.now(), d = hyp(x-a.x, y-a.y), top = Math.max(a.g, g, Math.min(d/Math.min(W, H)*.9, gmax())), ms = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 900;
  anim = () => { const t = clamp((performance.now()-t0)/ms, 0, 1), e = t < .5 ? 4*t**3 : 1-(2-2*t)**3/2, up = Math.sin(Math.PI*t), lg = Math.log(a.g)*(1-e)+Math.log(g)*e; V.g = Math.exp(lg+(Math.log(top)-Math.max(Math.log(a.g), Math.log(g)))*up); V.x = a.x+(x-a.x)*e; V.y = a.y+(y-a.y)*e; dirty = true; if (t >= 1) { anim = null; limits(); } };
}
const P = new Map(); let moved = 0, vel = [0, 0, 0];
cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); P.set(e.pointerId, [e.clientX, e.clientY]); if (P.size === 1) moved = 0; anim = null; cv.classList.add('drag'); $('#hits').hidden = true; });
cv.addEventListener('pointermove', e => {
  const o = P.get(e.pointerId); if (!o) { if (e.pointerType === 'mouse') cv.classList.toggle('hit', !!pick(e.clientX, e.clientY)); return; }
  const q = [...P.entries()].filter(([i]) => i !== e.pointerId).map(([, v]) => v)[0], n = [e.clientX, e.clientY];
  if (q) { const d0 = hyp(o[0]-q[0], o[1]-q[1]), d1 = hyp(n[0]-q[0], n[1]-q[1]), m0 = [(o[0]+q[0])/2, (o[1]+q[1])/2], m1 = [(n[0]+q[0])/2, (n[1]+q[1])/2]; V.x -= (m1[0]-m0[0])*V.g; V.y -= (m1[1]-m0[1])*V.g; if (d1 > 0) zoomAt(...m1, d0/d1); moved = 99; }
  else { const dx = n[0]-o[0], dy = n[1]-o[1]; moved += Math.abs(dx)+Math.abs(dy); V.x -= dx*V.g; V.y -= dy*V.g; const t = performance.now(), dt = Math.max(1, t-vel[2]); vel = [dx/dt, dy/dt, t]; limits(); }
  P.set(e.pointerId, n);
});
function up(e) {
  if (!P.delete(e.pointerId)) return; if (P.size) return; cv.classList.remove('drag');
  if (e.type === 'pointerup' && moved < 6) { const s = pick(e.clientX, e.clientY); s ? open_(s) : ($('#card').hidden = true); return; }
  if (performance.now()-vel[2] < 60 && hyp(vel[0], vel[1]) > .25) { let [a, b] = vel, t = performance.now(); anim = () => { const n = performance.now(), d = n-t; t = n; V.x -= a*d*V.g; V.y -= b*d*V.g; const k = Math.exp(-d/170); a *= k; b *= k; limits(); if (hyp(a, b) < .02) anim = null; }; }
}
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
cv.addEventListener('wheel', e => { e.preventDefault(); anim = null; zoomAt(e.clientX, e.clientY, Math.exp(clamp(e.deltaY*(e.deltaMode ? 24 : 1), -200, 200)*(e.ctrlKey ? .008 : .0022))); }, {passive: false});
cv.addEventListener('dblclick', e => glide(e.clientX, e.clientY, .4));
$('#zoom').onclick = e => { const z = e.target.dataset.z; if (z) glide(W/2, H/2, z === 'in' ? .5 : 2); };
addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (!$('#plate').hidden) $('#plate').hidden = true; else $('#card').hidden = $('#hits').hidden = true; return; }
  if (/INPUT|BUTTON/.test(document.activeElement.tagName) || !$('#plate').hidden) return;
  const d = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (d) { V.x += d[0]*W*V.g/5; V.y += d[1]*H*V.g/5; limits(); } else if (e.key === '+' || e.key === '=') glide(W/2, H/2, .5); else if (e.key === '-') glide(W/2, H/2, 2); else if (e.key === '/') { e.preventDefault(); $('#q').focus(); }
});

// ---- switches
function sync() { document.body.classList.toggle('night', !!V.night); document.querySelectorAll('[data-set]').forEach(b => b.setAttribute('aria-pressed', V[b.dataset.set] === +b.dataset.v)); document.querySelectorAll('[data-t]').forEach(b => b.setAttribute('aria-pressed', !!V[b.dataset.t])); $('#credit').textContent = V.night ? M.credit+' · '+M.creditn : M.credit; dirty = true; }
$('#bar').onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.set) V[b.dataset.set] = +b.dataset.v; else V[b.dataset.t] = V[b.dataset.t] ? 0 : 1; sync(); };
$('#credit').onclick = e => e.target.setAttribute('aria-expanded', e.target.getAttribute('aria-expanded') !== 'true');

// ---- stations
const SI = new Map(ST.map(s => [s[0], s])), esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
function pick(px, py) {
  const [x, y] = world(px, py);
  for (let i = shown.length-1; i >= 0; i--) { const o = shown[i]; if (o[0] === 'station' && SI.has(o[1]) && x >= o[2] && x <= o[4] && y >= o[3] && y <= o[5]) return SI.get(o[1]); }
  if (V.g > 30) return null; let b = null, d = 13*V.g; for (const s of ST) if (V.planned || s[5] !== 'P') { const q = hyp(s[3]-x, s[4]-y); if (q < d) { d = q; b = s; } } return b;
}
const ink = h => { const [r, g, b] = [1, 3, 5].map(i => (parseInt(h.slice(i, i+2), 16)/255)**2.2); return .2126*r+.7152*g+.0722*b < .42 ? '#fff' : '#15191e'; };
const badge = l => l[0] ? `<span class="bd" style="background:${esc(l[1])};color:${ink(l[1])}">${esc(l[0])}</span>` : `<span class="bd" style="background:${esc(l[1])}">&nbsp;</span>`;
function open_(s) {
  const n = V.night && s[7] && PL[s[7]+'_night'] ? s[7]+'_night' : s[7], ls = s[6].filter(l => V.planned || l[2] !== 'P' || s[5] === 'P');
  if (n && PL[n]) { $('#card').hidden = true; $('#plate header').innerHTML = `<h2>${esc(s[1])}</h2><span>${esc(s[2])}</span>${ls.map(badge).join(' ')}<button class="x" aria-label="Close">×</button>`; $('#plate').hidden = false; plate(n); return; }
  $('#card').innerHTML = `<button class="x" aria-label="Close">×</button><h2>${esc(s[1])}</h2><p>${esc(s[2])}</p>`+ls.map(l => `<div class="ln">${badge(l)}<span>${esc(l[3])} ${esc(l[4])}</span>${l[5].length ? `<small>${l[5].map(t => esc(t[0])+' '+esc(t[1])).join('<br>')}</small>` : ''}</div>`).join(''); $('#card').hidden = false;
}
document.addEventListener('click', e => { if (e.target.classList.contains('x')) e.target.closest('section').hidden = true; });
const G = {x: 0, y: 0, k: 1, w: 1, h: 1}, sg = $('#stage'), im = $('#stage img'), PP = new Map();
const put = () => { im.style.transform = `translate(${G.x}px,${G.y}px) scale(${G.k})`; };
function plate(n) { [G.w, G.h] = PL[n]; im.width = G.w; im.height = G.h; im.src = `plates/${n}.webp`; const w = sg.clientWidth, h = sg.clientHeight; G.k = Math.min(w/G.w, h/G.h); G.x = (w-G.w*G.k)/2; G.y = (h-G.h*G.k)/2; put(); }
function pz(px, py, k) { const k2 = clamp(G.k*k, Math.min(sg.clientWidth/G.w, sg.clientHeight/G.h)*.8, 4), r = k2/G.k; G.x = px-(px-G.x)*r; G.y = py-(py-G.y)*r; G.k = k2; put(); }
const pt = e => { const b = sg.getBoundingClientRect(); return [e.clientX-b.left, e.clientY-b.top]; };
sg.addEventListener('wheel', e => { e.preventDefault(); pz(...pt(e), Math.exp(-clamp(e.deltaY, -200, 200)*.0022)); }, {passive: false});
sg.addEventListener('pointerdown', e => { sg.setPointerCapture(e.pointerId); PP.set(e.pointerId, pt(e)); });
sg.addEventListener('pointermove', e => { const o = PP.get(e.pointerId); if (!o) return; const n = pt(e), q = [...PP.entries()].filter(([i]) => i !== e.pointerId).map(([, v]) => v)[0]; if (q) pz((n[0]+q[0])/2, (n[1]+q[1])/2, hyp(n[0]-q[0], n[1]-q[1])/Math.max(1, hyp(o[0]-q[0], o[1]-q[1]))); else { G.x += n[0]-o[0]; G.y += n[1]-o[1]; put(); } PP.set(e.pointerId, n); });
for (const t of ['pointerup', 'pointercancel']) sg.addEventListener(t, e => PP.delete(e.pointerId));

// ---- search
const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f' -]/g, ''), IX = [...ST.map(s => ({s, zh: s[1], en: s[2], x: s[3], y: s[4], w: 2, g: 1.2})), ...PN.map(p => ({zh: p[0], en: p[1], x: p[2], y: p[3], w: p[4] === 'city' ? 3 : 1, g: {city: 40, district: 24, town: 10, island: 8, airport: 6, peak: 4}[p[4]] || 1}))].map(o => ({...o, a: norm(o.zh), b: norm(o.en)}));
let hit = [], cur = -1;
function find() {
  const q = norm($('#q').value), u = $('#hits'); if (!q) { u.hidden = true; return; }
  hit = IX.filter(o => (V.planned || !o.s || o.s[5] !== 'P') && (o.a.includes(q) || o.b.includes(q))).map(o => [(o.a === q || o.b === q ? 40 : 0)+(o.a.startsWith(q) || o.b.startsWith(q) ? 10 : 0)+o.w-Math.min(o.a.length, 20)/20, o]).sort((a, b) => b[0]-a[0]).slice(0, 12).map(v => v[1]); cur = hit.length ? 0 : -1;
  u.innerHTML = hit.map((o, i) => `<li data-i="${i}" class="${i === cur ? 'on' : ''}"><b>${esc(o.zh)}</b><span>${esc(o.en)}</span>${o.s ? o.s[6].slice(0, 4).map(badge).join('') : ''}</li>`).join(''); u.hidden = !hit.length;
}
function go(o) { if (!o) return; $('#hits').hidden = true; $('#q').blur(); fly(o.x, o.y, o.g); }
$('#q').oninput = find; $('#q').onfocus = find; $('#hits').onclick = e => { const l = e.target.closest('li'); if (l) go(hit[+l.dataset.i]); };
$('#q').onkeydown = e => { if (e.key === 'Enter') go(hit[Math.max(0, cur)]); else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); cur = clamp(cur+(e.key === 'ArrowDown' ? 1 : -1), 0, hit.length-1); [...$('#hits').children].forEach((l, i) => l.classList.toggle('on', i === cur)); } };

addEventListener('resize', size); addEventListener('hashchange', () => { if (read()) { limits(); sync(); } });
if (Object.keys(M.av).length) { const e = new Image(); e.onerror = () => { $('#note').hidden = false; }; e.src = 'data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAJAAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAABAAAAAQAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAALG1kYXQSAAoIGAR9ogIaDQgyFhrHh4XhzDDDAoRAAJA2IJvWmqBAhoA='; }      // most pictures are AVIF
const given = read(); size(); if (!given) { V.g = gmax()/1.05; limits(); } sync();
Promise.all([400, 500, 700].flatMap(w => ['HK', 'SC'].map(f => document.fonts.load(`${w} 12px ${f}`)))).finally(() => { dirty = true; }); requestAnimationFrame(draw);
window.V = V;
