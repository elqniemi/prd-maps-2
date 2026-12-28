//! Night edition from the same visibility pass: baked street-light grid, lit windows, signs, vehicle lights, bloom.
//! Unit: relative radiance 1.0 = 60 cd/m2 (a lit office window); illuminance in lux.
use crate::{io::*, raster::*, tile::*, util::*, world::*};
use std::path::Path;
/// point-like records in spatial order with bounding boxes per block of 512
pub struct Pts { pub it: Items, bb: Vec<[f32; 4]> }
impl Pts {
    pub fn open(p: &Path) -> Option<Pts> { let it = Items::open(p).map_err(|e| eprintln!("  {e}")).ok()?; let bb = (0..it.n).step_by(512).map(|a| (a..(a + 512).min(it.n)).fold([f32::MAX, f32::MAX, f32::MIN, f32::MIN], |b, i| { let (x, y) = (it.f(i, "x"), it.f(i, "y")); [b[0].min(x), b[1].min(y), b[2].max(x), b[3].max(y)] })).collect(); eprintln!("  {}: {}", p.file_name().unwrap().to_string_lossy(), it.n); Some(Pts { it, bb }) }
    pub fn query(&self, b: [f64; 4], mut f: impl FnMut(usize)) { let b = b.map(|v| v as f32); for (k, q) in self.bb.iter().enumerate() { if q[0] <= b[2] && q[2] >= b[0] && q[1] <= b[3] && q[3] >= b[1] { for i in k * 512..((k + 1) * 512).min(self.it.n) { let (x, y) = (self.it.f(i, "x"), self.it.f(i, "y")); if x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] { f(i) } } } } }
}
/// table prepared by lightprep.py when there is one that is newer than its source
pub fn prepared(d: &Path, n: &str) -> Option<Pts> { let (a, b) = (d.join(format!("{n}_r.npy")), d.join(format!("{n}.npy"))); let t = |p: &Path| std::fs::metadata(p).and_then(|m| m.modified()).ok(); Pts::open(if t(&a) >= t(&b) && a.exists() { &a } else { &b }) }
/// one sign panel ready to draw
#[derive(Clone, Copy)] pub struct Sign { pub p: [[f64; 3]; 4], pub w: f32, pub h: f32, pub mean: V3, pub bg: V3, pub fg: V3, pub lb: f32, pub lf: f32, pub seed: u32, pub tid: i32, pub fl: u8, pub n: V3, /* extra light of the place */ pub ct: f32 }
impl<'a> Tile<'a> {
    pub fn gather_signs(&mut self, v: &View, cast: [f64; 4], ve: f64) {
        let w = self.w; let Some(s) = &w.signs else { return }; if self.sm > 2.0 { return } let i4 = &s.it; let mut out = vec![];
        s.query(cast, |i| {
            let (x, y, z) = (i4.f(i, "x") as f64, i4.f(i, "y") as f64, i4.f(i, "z") as f64 * ve); if self.clipped(x, y) || self.in_cut(x, y, z) || self.at_glass(x, y) { return } { let (a, b) = (x - i4.f(i, "nx") as f64 * 1.5, y - i4.f(i, "ny") as f64 * 1.5); if !self.sc.is_empty() && self.cut_state(a, b).is_some() { return } } // its wall is taken away with the opening
            let (nx, ny) = (i4.f(i, "nx") as f64, i4.f(i, "ny") as f64); let (wd, ht) = (i4.f(i, "w") as f64, i4.f(i, "h") as f64); if !w.hide.is_empty() && w.hide.contains(&i4.u4(i, "bld")) { return } let fl = i4.u1(i, "flags"); let off = { let (a, b) = (x - nx * 0.6, y - ny * 0.6); let mut r = 0.3; if let Some(q) = &w.bld { q.query([a, b, a, b], |k| if w.skip.contains(&(k as u32)) { r = 0.45 }) } r }; let near = if off > 0.4 { 1.5 } else { 0.0 }; let pj = &v.p; let (ox, oy, z) = (x + nx * off - pj.n * near, y + ny * off - pj.c * near, z + near * pj.sp / pj.cp.max(0.2)); /* along the line of sight: same place in the picture, in front of the wall */ let (tx, ty) = (-ny * wd * 0.5, nx * wd * 0.5); let hz = ht * 0.5 * ve;
            let c = |k: &str| i4.rgb(i, k); let p = [[ox - tx, oy - ty, z - hz], [ox + tx, oy + ty, z - hz], [ox + tx, oy + ty, z + hz], [ox - tx, oy - ty, z + hz]];
            out.push(Sign { p, w: wd as f32, h: ht as f32, mean: V3(i4.f(i, "r"), i4.f(i, "g"), i4.f(i, "b")), bg: lin(c("bg")), fg: lin(c("fg")), lb: i4.f(i, "lb"), lf: i4.f(i, "lf"), seed: seed_xy(x + z, y, 74), tid: i4.i4(i, "tid"), fl, n: V3(nx as f32, ny as f32, 0.0), ct: w.city(x, y) })
        }); if w.night { self.glow = out.clone() } out.retain(|q| { let m = |k: usize| (q.p[0][k] + q.p[2][k]) * 0.5; seen(v, m(0), m(1), m(2), 12.0 + (q.w.max(q.h) * 0.6) as f64) }); self.signs = out
    }
    pub fn draw_signs<S: Sink>(&self, v: &View, s: &mut S) { for (i, q) in self.signs.iter().enumerate() { let m = q.p.map(|p| { let (u, g) = v.p.ug(p[0], p[1]); [u, g, p[2]] }); v.tri(s, [m[0], m[1], m[2]], pk(SIGN, i), true); v.tri(s, [m[0], m[2], m[3]], pk(SIGN, i), true) } }
}
/// outlines of the characters as distance fields, and the characters of every text (signtext.py)
pub struct Letters { g: crate::io::Npy, adv: crate::io::Npy, t: crate::io::Npy }
impl Letters {
    pub fn open(d: &std::path::Path) -> Option<Letters> { let f = |n: &str| crate::io::Npy::open(&d.join(n)).ok(); Some(Letters { g: f("signs_glyph.npy")?, adv: f("signs_adv.npy")?, t: f("signs_text.npy")? }) }
    fn text(&self, id: i32) -> &[i16] { if id < 0 || id as usize >= self.t.len() { return &[] } let q = &self.t.slice::<i16>()[id as usize * 14..id as usize * 14 + 14]; &q[..q.iter().position(|&a| a < 0).unwrap_or(14)] }
    /// share of a filter of width `w` (in em) covered by glyph k; x right, y down in em
    fn cover(&self, k: usize, x: f32, y: f32, w: f32) -> f32 { let g = &self.g.bytes()[k * 1024..k * 1024 + 1024]; let (fx, fy) = ((x * 32.0 - 0.5).clamp(0.0, 30.999), (y * 32.0 - 0.5).clamp(0.0, 30.999)); let (i, j) = (fx as usize, fy as usize); let (u, v) = (fx - i as f32, fy - j as f32); let a = |i: usize, j: usize| g[j * 32 + i] as f32; let p = a(i, j) + (a(i + 1, j) - a(i, j)) * u; let q = a(i, j + 1) + (a(i + 1, j + 1) - a(i, j + 1)) * u; let d = (p + (q - p) * v - 128.0) / (16.0 * 32.0); (0.5 + d / w).clamp(0.0, 1.0) }
}
/// day colour and glow of a sign at a point of the panel (metres from its lower left corner). `ds` = width of the
/// filter. Letters are drawn from 3 pixels of height on (from about 6 they can be read), smaller ones leave a plain board
pub fn sign_at(le: Option<&Letters>, s: &Sign, a: f32, h: f32, pm: f32, ds: f32) -> (V3, V3) {
    let mean_e = { let l = s.mean.lum().max(1e-3); s.mean * (0.55 * (1.0 - (-l / 1.6).exp()) / l) }; let lum = |c: V3, l: f32| c * (l / c.lum().max(0.05));
    if s.fl & 16 != 0 && s.w.min(s.h) > 3.0 * pm { let t = fbm(a / s.w * 2.5 + (s.seed & 255) as f32, h / s.w * 2.5, s.seed); let c = V3(vnoise(a / s.w * 3.0, h / s.w * 3.0, s.seed ^ 1), vnoise(a / s.w * 3.0, h / s.w * 3.0, s.seed ^ 2), vnoise(a / s.w * 3.0, h / s.w * 3.0, s.seed ^ 3)); return (c * 0.4, mean_e.mix(c * (1.6 * mean_e.lum() / c.lum().max(0.1)), 0.7) * (0.5 + t)) }
    let plain = (if s.tid < 0 && s.lb <= 0.0 { /* official board without a known name: dark, unlit */ V3(0.075, 0.080, 0.088) } else { s.bg.mix(s.fg, if s.fl & 8 != 0 { 0.6 } else { 0.15 }) }, mean_e); let Some(le) = le else { return plain }; let t = le.text(s.tid); if t.is_empty() || s.fl & 16 != 0 { return plain }
    let adv = le.adv.slice::<f32>(); let v = s.fl & 2 != 0 || s.h > 1.6 * s.w; let n = t.len() as f32; let sum: f32 = t.iter().map(|&k| adv[k as usize].max(0.2)).sum(); let em = if v { (s.w * 0.80).min(s.h * 0.94 / n) } else { (s.h * 0.78).min(s.w * 0.94 / sum) }; if em * 0.86 < 3.0 * pm { return plain }
    let (k, x, y) = if v { let d = (s.h + n * em) * 0.5 - h; let k = (d / em).floor(); if k < 0.0 || k >= n { (99, 0.0, 0.0) } else { (k as usize, (a - s.w * 0.5) / em + 0.5, d / em - k) } } else { let mut d = (a - (s.w - sum * em) * 0.5) / em; let mut k = 0; if d < 0.0 { k = 99 } while k < t.len() { let q = adv[t[k] as usize].max(0.2); if d < q { d += (1.0 - q) * 0.5; break } d -= q; k += 1 } (k, d, 0.5 - (h - s.h * 0.5) / em) };
    let on = if k < t.len() && (0.0..1.0).contains(&x) && (0.0..1.0).contains(&y) { le.cover(t[k] as usize, x, y, (ds / em).max(1.0 / 40.0)) } else { 0.0 };
    let lum = |c: V3, l: f32| lum(c, 0.62 * (1.0 - (-l / 1.6).exp())); (s.bg.mix(s.fg, on), lum(s.bg, s.lb).mix(lum(s.fg, s.lf), on))
}
/// illuminance on the ground (lux, rgb) and façade floodlighting, plan view
pub struct Lights { v: View, /* number of signs around a place: only streets with many of them have rows of shop fronts */ bz: Vec<V3>, e: Vec<V3>, up: Vec<V3>, /* share of `e` from lamps on high bridges, which does not reach the water */ hi: Vec<V3>, pub dots: Vec<(f64, f64, f32, V3)>, /* roof lights near an opening: `support::roofs` keeps those with a drawn roof */ pub ask: Vec<(f64, f64, f32, V3)> }
impl Lights {
    /// b = u0,u1,g0,g1
    pub fn build(t: &Tile, b: [f64; 4]) -> Lights {
        let w = t.w; let ds = (t.pm * 1.25).max(0.8); let v = View::cover(Proj { sp: 1.0, cp: 0.0, ..w.proj }, ds, b[0], b[1], b[2], b[3], 8); let n = v.nx * v.ny; let mut o = Lights { v, bz: vec![], e: vec![V3::default(); n], up: vec![], hi: vec![], dots: vec![], ask: vec![] };
        let wb = corners(&v.p, b[0] - 60.0, b[1] + 60.0, b[2] - 60.0, b[3] + 60.0);
        /* large low buildings: a lamp below their roof is hidden and sends no light through it; at a side it stays the lamp of the street */
        let mut low: Vec<(&[[f32; 2]], Vec<&[[f32; 2]]>, [f64; 4], f64)> = vec![]; if let Some(l) = &w.bld { l.query(wb, |i| { let it = l.items.bld(i); let q = it.bb.map(|v| v as f64); if w.hide.contains(&(i as u32)) || it.h < 2.5 || (q[2] - q[0]) * (q[3] - q[1]) < 500.0 { return } let r = l.ring(it.ring0 as usize); if r.len() < 3 { return } let mut a = 0.0; for k in 0..r.len() { let (p, e) = (r[k], r[(k + 1) % r.len()]); a += (p[0] - r[0][0]) * (e[1] - r[0][1]) - (e[0] - r[0][0]) * (p[1] - r[0][1]) } if a.abs() < 1000.0 { return }
            let zb = t.ter.z((q[0] + q[2]) * 0.5, (q[1] + q[3]) * 0.5).max(0.0) as f64; low.push((r, (1..it.nring as usize).map(|k| l.ring(it.ring0 as usize + k)).filter(|r| r.len() > 2).collect(), q, zb + (it.h as f64 + 3.0) * w.veb())) }) }
        let under = |x: f64, y: f64, z: f64| low.iter().any(|(r, holes, q, hi)| x > q[0] && y > q[1] && x < q[2] && y < q[3] && z < *hi && { let f = |r: &[[f32; 2]]| -> Vec<(f64, f64)> { r.iter().map(|p| (p[0] as f64, p[1] as f64)).collect() }; let r = f(r); inside(&r, x, y) && crate::tile::ring_dist(&r, x, y) > 2.0 && !holes.iter().any(|h| inside(&f(h), x, y)) });
        if let Some(l) = &w.lights { let i4 = &l.it; l.query(wb, |i| {
            let (x, y, z) = (i4.f(i, "x") as f64, i4.f(i, "y") as f64, i4.f(i, "z")); let c = V3(i4.f(i, "r"), i4.f(i, "g"), i4.f(i, "b")); let pw = i4.f(i, "power"); let kind = i4.u1(i, "kind"); let (c, pw) = if kind == 4 && w.cfg.look.city > 0.0 && inside(&w.hkb, x, y) { let t = w.cfg.look.city.min(1.0); (c.mix(V3(1.27, 0.97, 0.56), t), pw * (1.0 - 0.4 * t)) } else { (c, pw) }; let zg = t.ter.z(x, y).max(0.0);
            if kind == 6 && !t.sc.is_empty() && (t.at_glass(x, y) || t.taken(x, y, z as f64 * w.ve()) || t.cut_state(x, y).is_some()) { o.ask.push((x, y, z, c * 3.0)); return }
            if t.sc.iter().any(|&q| w.stcuts[q].open && w.stcuts[q].c.has(x, y)) { return } // street lamps do not hang over an opening
            if matches!(kind, 0 | 2 | 3 | 4) && under(x, y, z as f64 * w.ve()) { return }
            match kind { 10 => { /* masts, cranes and decks of ports (portlight.py) */ let (h, d) = (i4.f(i, "dirx"), i4.f(i, "diry")); if pw > 1.0 { o.splat(false, x, y, h, pw, c) } if d > 0.0 { o.dots.push((x, y, z, c * d)) } } 1 => { if o.up.is_empty() { o.up = vec![V3::default(); n] } o.splat(true, x, y, 10.0, pw * 0.5, c) } 6 => o.dots.push((x, y, z, c * 3.0)), 8 | 9 => { /* rows of lamps under a roof: hidden where the roof covers them, one in six drawn */ let s = seed_xy(x, y, 91); if f01(s) < 0.17 { o.dots.push((x, y, z - 2.3, c.mix(V3(1.21, 0.97, 0.70), 0.6) * 3.2)) } o.splat(false, x, y, 6.0, pw * 0.30, c.mix(V3(1.21, 0.97, 0.70), 0.6)) } _ => { let mut h = (z - zg).clamp(3.5, 40.0); if h > 16.0 && kind == 0 { h = 10.0 } let r = 1.2 * h; if kind == 2 && pw == 60000.0 && w.cfg.look.pitch { /* three aims from the edge to the middle of the pitch */ for (f, e, k) in [(0.4, 1.0, 0.30), (1.0, 1.4, 0.44), (1.5, 1.5, 0.52)] { o.splat(false, x + i4.f(i, "dirx") as f64 * f * h as f64, y + i4.f(i, "diry") as f64 * f * h as f64, h * e, pw * k, c) } o.dots.push((x, y, z, c * 10.0)); return } let high = z - zg > 18.0 && t.ter.wat(x, y) > 0.5; if high && o.hi.is_empty() { o.hi = vec![V3::default(); n] } let (dx, dy) = (i4.f(i, "dirx") as f64, i4.f(i, "diry") as f64); { let (a, b) = (x + dx * 0.4 * h as f64, y + dy * 0.4 * h as f64); let r = h.max(r * 0.8); o.splat(false, a, b, r, pw, c); if high { std::mem::swap(&mut o.up, &mut o.hi); o.splat(true, a, b, r, pw, c); std::mem::swap(&mut o.up, &mut o.hi) } } if kind == 0 || kind == 2 { o.dots.push((x, y, z, c * if kind == 2 { 10.0 } else { 6.0 })) } } }
        }) }
        // signs light the pavement in front of them
        if t.glow.iter().any(|s| s.ct > 0.0) { o.bz = vec![V3::default(); n]; for s in &t.glow { let (x, y) = ((s.p[0][0] + s.p[1][0]) * 0.5, (s.p[0][1] + s.p[1][1]) * 0.5); if (s.p[0][2] as f32 - t.ter.z(x, y)) > 14.0 * w.ve() as f32 { continue } let v = o.v; let (sx, sy) = v.xy2s(x, y, 0.0); let r = 26.0 / v.ds;
            for i in (sx - r).max(0.0) as usize..((sx + r).max(0.0) as usize).min(v.nx) { for j in (sy - r).max(0.0) as usize..((sy + r).max(0.0) as usize).min(v.ny) { let d = ((i as f64 + 0.5 - sx).powi(2) + (j as f64 + 0.5 - sy).powi(2)) / (r * r); if d < 1.0 { o.bz[i * v.ny + j].0 += (1.0 - d as f32).powi(2) } } } } }
        // light of the signs: several sources along the length of each, summed apart from the lamps and then held at the
        // level of a street lamp, with a limit for the saturation: coloured light, never a glaring spot
        let (e0, u0) = (std::mem::replace(&mut o.e, vec![V3::default(); n]), std::mem::replace(&mut o.up, vec![V3::default(); n])); let mut any = false;
        for s in &t.glow { let (p, q) = (s.p[0], s.p[1]); let c = ((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5); let h = ((s.p[0][2] + s.p[2][2]) * 0.5) as f32 - t.ter.z(c.0, c.1); let r = h.clamp(2.5, 18.0); let m = { let q = s.mean.sat(1.5 + 0.9 * s.ct); V3(q.0.max(0.0), q.1.max(0.0), q.2.max(0.0)) }; let l = m.lum().max(1e-3); let m = m * (1.0 / l);
            let k = 60.0 * std::f32::consts::PI * s.w * s.h * 0.85 * (1.0 + 1.5 * s.ct) * l * (18.0 / h.max(18.0)); let ns = (s.w / (0.8 * r)).ceil().clamp(1.0, 14.0); let k = k / ns; any = true;
            for a in 0..ns as usize { let f = (a as f64 + 0.5) / ns as f64; let (x, y) = (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f); let mut put = |up: bool, d: f32, r: f32, k: f32| o.splat(up, x + (s.n.0 * d) as f64, y + (s.n.1 * d) as f64, r, k, m); put(false, r * 0.7, r, k);
                if s.w * s.h > 1.5 { put(true, 1.5, r * 0.7, k * (0.22 + 0.16 * s.ct)); /* wall around the sign, then the opposite side of the street */ if s.ct > 0.0 { put(true, 13.0, 9.0, k * 0.24 * s.ct) } } } }
        let lim = |c: V3, top: f32| { let l = c.lum(); if l < 1e-4 { return c } let c = c * (top * (1.0 - (-l / top).exp()) / l); let (a, b) = (c.0.max(c.1).max(c.2), c.0.min(c.1).min(c.2)); let l = c.lum(); let s = (a - b) / a; if s <= 0.74 { return c } /* mix with grey of the same luminance until the spread is 0.74 of the brightest channel */ let t = ((a - b - 0.74 * a) / ((a - b) - 0.74 * a + 0.74 * l)).clamp(0.0, 1.0); c.mix(V3(l, l, l), t) };
        o.e.iter_mut().zip(&e0).for_each(|(s, e)| *s = *e + lim(*s, 26.0)); if any || !u0.is_empty() { if u0.is_empty() { o.up.iter_mut().for_each(|s| *s = lim(*s, 20.0)) } else { o.up.iter_mut().zip(&u0).for_each(|(s, e)| *s = *e + lim(*s, 20.0)) } } else { o.up = vec![] }
        for b in &t.blds { if b.unit == 12 && b.cls != 9 { let f = (b.hl + 7.0) as f64; o.splat(false, b.cx + b.ax as f64 * f, b.cy + b.ay as f64 * f, 3.2, 700.0, V3(1.0, 0.93, 0.80)); let r = (b.hl + 1.5) as f64; o.splat(false, b.cx - b.ax as f64 * r, b.cy - b.ay as f64 * r, 1.8, 40.0, V3(2.6, 0.25, 0.10)) } }
        o
    }
    /// cut-off lamp of `pw` lumen at height h over flat ground
    fn splat(&mut self, up: bool, x: f64, y: f64, h: f32, pw: f32, c: V3) {
        let v = self.v; let (sx, sy) = v.xy2s(x, y, 0.0); let r = ((h * 4.5).min(60.0) as f64 / v.ds).max(1.0); let ds = v.ds as f32; let k = pw / std::f32::consts::PI * h * h; let ny = v.ny; let cap = pw / (ds * ds).max(1.0); let g = if up { &mut self.up } else { &mut self.e };
        for i in (sx - r).max(0.0) as usize..((sx + r).max(0.0) as usize).min(v.nx) { for j in (sy - r).max(0.0) as usize..((sy + r).max(0.0) as usize).min(ny) { let (dx, dy) = ((i as f64 + 0.5 - sx) as f32 * ds, (j as f64 + 0.5 - sy) as f32 * ds); let d2 = dx * dx + dy * dy; let f = 1.0 - (d2 / (r as f32 * ds).powi(2)).min(1.0); let q = d2 + h * h; g[i * ny + j] += c * ((k / (q * q)).min(cap) * f * f) } }
    }
    fn at(&self, a: &[V3], u: f64, g: f64) -> V3 { if a.is_empty() { return V3::default() } let v = &self.v; let (x, y) = ((v.sx(u) - 0.5).clamp(0.0, v.nx as f64 - 1.01), (v.sy(g) - 0.5).clamp(0.0, v.ny as f64 - 1.01)); let k = x as usize * v.ny + y as usize; let (fx, fy) = (x.fract() as f32, y.fract() as f32); a[k].mix(a[k + v.ny], fx).mix(a[k + 1].mix(a[k + v.ny + 1], fx), fy) }
    pub fn sig(&self, h: &mut crate::sig::H) { for c in self.e.iter().chain(&self.up).chain(&self.hi) { h.c(*c) } for d in &self.dots { h.f(d.0); h.f(d.1); h.fs(&[d.2]); h.c(d.3) } }
    /// 0 .. 1: how much a place is a shopping street
    pub fn busy(&self, u: f64, g: f64) -> f32 { smooth(1.4, 4.0, self.at(&self.bz, u, g).0) }
    /// lux at a point: hz = height above ground, up = upward-facing share
    /// lux on water at the foot of the shore
    pub fn lux_water(&self, u: f64, g: f64) -> V3 { let q = self.at(&self.e, u, g) - self.at(&self.hi, u, g); V3(q.0.max(0.0), q.1.max(0.0), q.2.max(0.0)) }
    /// light of the street climbs walls further than it reaches flat roofs
    pub fn lux(&self, u: f64, g: f64, hz: f32, wall: bool) -> V3 { let e = self.at(&self.e, u, g); let d = (hz - 1.0).max(0.0); e * if wall { 0.80 * (-d / 7.0).exp() + 0.28 * (-d / 26.0).exp() } else { (-d / 6.0).exp() } + self.at(&self.up, u, g) * (-hz.max(0.0) / 30.0).exp() }
}
/// stronger light of a sign or shop front that keeps its colour: the brightest channel approaches `top`, the others keep their share
pub fn boost(e: V3, k: f32, top: f32) -> V3 { let q = (e * k).sat(1.0 + 0.12 * (k - 1.0)); let q = V3(q.0.max(0.0), q.1.max(0.0), q.2.max(0.0)); let p = q.0.max(q.1).max(q.2); if p < 1e-5 { return q } q * (top * (1.0 - (-p / top).exp()) / p) }
/// colour of light by temperature class: 0 warm .. 1 cool white
pub fn temp(t: f32) -> V3 { V3(1.44, 0.92, 0.40).mix(V3(0.84, 1.0, 1.32), t) }
/// light of one room (home) or tenant (office): `d` shifts the mixture, `m` = rooms in the area, mean colour where there are many
pub fn room(home: bool, h: u32, house: f32, d: f32, m: f32) -> V3 {
    let (r, q) = (f01(hash1(h ^ 31)), f01(hash1(h ^ 47))); let r = (r + house).clamp(0.0, 1.0);
    let c = if home { if r < 0.62 { temp(0.02 + 0.24 * q + d) } else if r < 0.86 { temp(0.38 + 0.22 * q + d) } else if r < 0.95 { temp(0.80) } else { V3(0.46, 0.80, 1.50) * 0.55 } } else if r < 0.24 { temp(0.24 + 0.20 * q + d) } else if r < 0.70 { temp(0.48 + 0.22 * q + d) } else { temp(0.76 + 0.24 * q + d) };
    if m <= 1.5 { c } else { c.mix(temp((if home { 0.26 } else { 0.56 }) + d), 1.0 - 1.0 / m.sqrt()) }
}
/// shop fronts of a busy street, `ct` = extra light of the place: up to twice as bright, warm and neutral white with a coloured one here and there
pub fn shop(sd: u32, s: f32, h: f32, fw: f32, fh: f32, lv: f32, ct: f32) -> V3 {
    let bay = 4.5; let i = (s / bay).floor() as i32; let r = hash2(i, 77, sd); if f01(r) >= 0.25 + 0.6 * lv { return V3::default() } let busy = ct; let q = hash1(r); let m = pulse(s, bay, 0.08, 0.92, fw) * pulse(h, 40.0, 0.01, 0.085, fh); let white = temp(f01(q)); let white = white.mix(temp(0.25 + 0.5 * f01(hash1(q ^ 3))), 0.5 * busy.min(1.0));
    let c = if f01(hash1(r ^ 5)) < 0.16 { let t = [V3(2.3, 0.45, 0.42), V3(0.45, 1.25, 0.62), V3(0.42, 0.95, 2.2), V3(2.0, 0.55, 1.25), V3(1.9, 0.90, 0.22)][(hash1(r ^ 6) >> 7) as usize % 5]; white.mix(t, 0.62 * busy.min(1.0)) } else { white }; boost(c * ((0.28 + 1.25 * f01(hash1(r ^ 9))) * lv.max(0.4) * 0.8), 1.0 + busy, 1.05) * m
}
/// lit windows of an extruded building. `lv` = observed brightness of the district 0..1
#[allow(clippy::too_many_arguments)]
pub fn windows(b: &Bld, s: f32, h: f32, len: f32, top: f32, fw: f32, fh: f32, px: f32, py: f32, lv: f32, ct: f32) -> V3 {
    if b.unit > 0 || h < 0.0 { return V3::default() } let sd = b.seed; let tall = b.h; let mut cls = b.cls; if cls == 0 { cls = if tall > 60.0 { 1 } else if tall > 24.0 { 2 } else { 3 } }
    if h < 4.6 && !matches!(cls, 6 | 8 | 9 | 10) && lv > 0.22 { let bay = 4.5; let i = (s / bay).floor() as i32; let r = hash2(i, 77, sd); if ct > 0.0 { return shop(sd, s, h, fw, fh, lv, ct) } if f01(r) < 0.25 + 0.6 * lv { let m = pulse(s, bay, 0.08, 0.92, fw) * pulse(h, 40.0, 0.01, 0.085, fh); return temp(f01(hash1(r))) * (m * (0.28 + 1.25 * f01(hash1(r ^ 9))) * lv.max(0.4)) } return V3::default() }
    if top - h < 1.0 { return V3::default() }
    match cls { 12 => { let r = hash2((s / 6.0).floor() as i32, (h / 3.6).floor() as i32, sd); if f01(r) < 0.06 { temp(0.8) * 0.5 } else { V3::default() } } 4 => grid_glow(sd, s, h, 4.0, 1.5, 9.0, 0.30 + 0.22 * lv, 0.40, 0.46, fw, fh, px, py), 5 => grid_glow(sd, s, h, 4.0, if tall > 30.0 { 1.5 } else { 4.0 }, 4.0, 0.35 + 0.3 * lv, 0.36, 0.30, fw, fh, px, py), 6 | 8 | 9 | 10 => grid_glow(sd, s, h, 5.0, 6.0, 6.0, 0.08 + 0.10 * lv, 0.26, 0.80, fw, fh, px, py),
        _ => { let vil = cls == 3; let fl = if vil { 3.3 } else { 2.85 + 0.35 * rnd(sd, 32) }; let bay = if vil { 3.2 + 0.9 * rnd(sd, 7) } else { 2.7 + 2.3 * rnd(sd, 7) }; let bw = len / (len / bay).round().max(1.0); grid_glow(sd, s, h, fl, bw, bw, if vil { 0.24 + 0.2 * lv } else { 0.36 }, 0.25, 0.15, fw, fh, px, py) } }
}
/// lit cells: fl storey, bw window pitch, zone = width sharing one switch
#[allow(clippy::too_many_arguments)]
pub fn grid_glow(sd: u32, s: f32, h: f32, fl: f32, bw: f32, zone: f32, p: f32, l: f32, cool: f32, fw: f32, fh: f32, px: f32, py: f32) -> V3 {
    let (pf, _) = crate::facade::lod(fl, 2.4 * py); let (pw, _) = crate::facade::lod(bw, 2.4 * px); let curtain = zone > bw; let near = pw <= bw * 1.01; let j = (h / pf).floor() as i32; let v = if curtain { pulse(h, pf, 0.20, 0.90, fh) } else { pulse(h, pf, 0.28, 0.80, fh) }; let u = if near { if curtain { pulse(s, pw, 0.07, 0.97, fw) } else { pulse(s, pw, 0.22, 0.74, fw) } } else { pulse(s, pw, 0.12, 0.88, fw) * if curtain { 0.92 } else { 0.65 } };
    // offices: tenants of differing width on every floor, each with its own hours, lamps and level; homes: single rooms
    let zone = if curtain { zone * [0.7, 1.0, 1.7, 2.6][(hash2(j / 2, 11, sd) >> 9) as usize & 3] } else { zone }; let zw = zone.max(pw); let i = (s / zw + if curtain { f01(hash2(j, 5, sd)) } else { 0.0 }).floor() as i32; let q = hash2(i, j, sd ^ 0x51); let m = (zw / zone * pf / fl).max(1.0); let whole = f01(hash2(j, 3, sd ^ 0x77)); let occ = 0.6 + 0.8 * rnd(sd, 61); let p = p * occ; let p = if curtain { if whole < p * 0.35 { 0.85 } else if whole < p * 0.35 + 0.45 { p * 1.25 } else { p * 0.30 } } else { p };
    let a = if m < 1.5 { if f01(q) < p { let v = f01(hash1(q)); if curtain { 0.14 + 1.15 * v * v } else { 0.10 + 1.40 * v * v } } else if curtain && f01(q) < p + 0.22 { 0.07 } else { 0.012 } } else { ((p + (f01(q) - 0.5) * 1.7 * (p * (1.0 - p)).sqrt() / m.sqrt() * 1.6).max(0.02)) * 0.72 }; let house = (rnd(sd, 62) - 0.5) * 0.30;
    let t = cool - if curtain { 0.46 } else { 0.15 }; let ceil = if near && py < 0.7 { let e = h / pf - j as f32; if curtain { 0.30 + 1.0 * smooth(0.30, 0.88, e) } else { 0.62 + 0.75 * smooth(0.35, 0.9, e) } } else { 0.85 }; let pane = if near && curtain { let r = f01(hash2((s / pw).floor() as i32, j, sd ^ 0x19)); if r < 0.13 { 0.30 } else { 0.62 + 0.62 * r } } else { 1.0 }; room(!curtain, q, house, t, m) * (a * l * u * v * ceil * pane)
}
/// working lights and lit plant rooms on some roofs: a pool of light around one or two points; a, b = position along the axes, la, lb = half extents
pub fn roof_pool(sd: u32, a: f32, b: f32, la: f32, lb: f32, lv: f32) -> V3 {
    let mut o = V3::default(); for k in 0..if la * lb > 700.0 { 2 } else { 1 } { let q = hash2(k, 171, sd); if f01(q) > 0.04 + 0.12 * lv { continue } let (p, r) = (hash1(q ^ 5), hash1(q ^ 9)); let (da, db) = (a - la * (2.0 * f01(p) - 1.0), b - lb * (2.0 * f01(r) - 1.0)); let d2 = da * da + db * db; if d2 > 64.0 { continue } let w = 1.0 - d2 / 64.0; o += temp(0.75 * f01(hash1(q ^ 13))) * ((0.06 + 0.12 * f01(hash1(q ^ 17))) * w * w / (1.0 + d2 / 4.0)) } o
}
/// lamps and lit windows of vehicles, trains, vessels
pub fn vehicle_glow(b: &Bld, s: f32, h: f32, len: f32, fwd: f32, pm: f32) -> V3 {
    let band = |a: f32, z: f32| smooth(a - 0.25 * pm, a + 0.25 * pm, h) * (1.0 - smooth(z - 0.25 * pm, z + 0.25 * pm, h)); let cab = V3(1.0, 0.98, 0.90);
    match b.unit { 11 => { if fwd.abs() > 0.5 { let lead = (fwd > 0.0 && b.seed & 2 != 0) || (fwd < 0.0 && b.seed & 1 != 0); return if lead { let e = band(0.9, 1.4) * pulse(s, len, 0.08, 0.28, 0.5 * pm).max(pulse(s, len, 0.72, 0.92, 0.5 * pm)); (if fwd > 0.0 { V3(1.0, 0.97, 0.9) * 6.0 } else { V3(2.4, 0.12, 0.05) }) * e + cab * (0.25 * band(1.6, 3.0)) } else { V3::default() } } let two = b.cls == 3 && b.seed & 4 != 0; let w = if two { band(1.2, 2.1) + band(3.05, 3.95) } else { band(1.65, 2.75) }; cab * (w * 0.95) }
        12 if b.cls != 9 => { if fwd.abs() > 0.5 { let e = band(0.35, 0.85) * (pulse(s, len, 0.04, 0.30, 0.5 * pm) + pulse(s, len, 0.70, 0.96, 0.5 * pm)).min(1.0); (if fwd > 0.0 { V3(1.05, 0.98, 0.85) * 7.0 } else { V3(3.0, 0.14, 0.06) }) * e } else if b.cls == 2 { cab * (0.6 * (band(0.9, 1.9) + if b.h > 3.8 { band(2.6, 3.6) } else { 0.0 })) } else { V3::default() } }
        13 if b.cls == 21 => { /* moored: most small boats are dark, one in ten has a weak light; larger ones a few windows; a ship's house about a third of them */
            let q = hash1(b.seed ^ 0x51); let r = f01(q); let ar = 4.0 * b.hl * b.hw; let on = pulse(h, 2.6, 0.32, 0.68, (0.87 * pm).max(0.2)) * pulse(s, 1.8, 0.1, 0.85, 0.5 * pm); let v = 0.10 + 0.22 * f01(hash1(q));
            if ar < 45.0 { if r < 0.10 { V3(1.2, 0.86, 0.48) * (0.6 * v * on) } else { V3::default() } } else if ar < 200.0 { if r < 0.45 { V3(1.15, 0.92, 0.62) * (v * on) } else { V3::default() } }
            else { let k = f01(hash2((s / 1.8).floor() as i32, (h / 2.6).floor() as i32, b.seed)); V3(1.12, 0.96, 0.72) * if k < 0.30 { (0.18 + 0.9 * k) * on } else { 0.03 } } }
        13 if b.cls == 2 => { V3(1.15, 0.98, 0.70) * (0.9 * pulse(h, 2.5, 0.32, 0.72, (0.87 * pm).max(0.2)) * pulse(s, 1.8, 0.1, 0.85, 0.5 * pm)) } _ => V3::default() }
}
/// separable Gaussian blur of a w*h image
fn gauss(a: &[V3], w: usize, h: usize, sg: f32) -> Vec<V3> {
    let r = (sg * 2.6).ceil() as usize; let k: Vec<f32> = (0..=2 * r).map(|i| { let i = i as f32 - r as f32; (-i * i / (2.0 * sg * sg)).exp() }).collect(); let t: f32 = k.iter().sum(); let k: Vec<f32> = k.iter().map(|q| q / t).collect(); let n = w * 3; let fl = |a: &[V3]| -> Vec<f32> { a.iter().flat_map(|q| [q.0, q.1, q.2]).collect() }; let a = fl(a); let mut b = vec![0f32; n * h]; let mut p = vec![0f32; (w + 2 * r) * 3];
    for y in 0..h { let s = &a[y * n..(y + 1) * n]; for x in 0..w + 2 * r { let q = x.clamp(r, r + w - 1) - r; p[x * 3..x * 3 + 3].copy_from_slice(&s[q * 3..q * 3 + 3]) } let o = &mut b[y * n..(y + 1) * n]; for (i, &kk) in k.iter().enumerate() { for (o, &q) in o.iter_mut().zip(&p[i * 3..i * 3 + n]) { *o += q * kk } } }
    let mut c = vec![V3::default(); w * h]; let mut l = vec![0f32; n]; for y in 0..h { l.fill(0.0); for (i, &kk) in k.iter().enumerate() { let q = (y + i).clamp(r, r + h - 1) - r; for (o, &q) in l.iter_mut().zip(&b[q * n..(q + 1) * n]) { *o += q * kk } } for (o, q) in c[y * w..(y + 1) * w].iter_mut().zip(l.chunks_exact(3)) { *o = V3(q[0], q[1], q[2]) } } c
}
/// margin in pixels that `finish` needs around a tile
pub const MARGIN: usize = 24;
/// glare, then display transform; input and output linear, w*h incl. margins
/// `sg`: light of signs alone, with a wider glow of its own, `wide` = radius in pixels
pub fn finish(a: Vec<V3>, w: usize, h: usize, ex: f32, sg: Option<(Vec<V3>, f32)>) -> Vec<V3> {
    let mut a = a; if let Some((s, wide)) = sg { let g = gauss(&s, w, h, (wide * 0.55).min(9.0)); for ((c, q), o) in a.iter_mut().zip(&g).zip(&s) { /* the glow lies around the sign, not on it: letters stay readable */ *c += *q * (0.75 * (1.0 - (o.lum() * 8.0).min(1.0))) } }
    let br: Vec<V3> = a.iter().map(|c| { let l = c.lum(); *c * smooth(0.10, 1.2, l) }).collect(); let g1 = gauss(&br, w, h, 1.7); let g2 = gauss(&g1, w, h, 7.0);
    a.iter().zip(g1.iter().zip(&g2)).map(|(c, (p, q))| { let x = (*c + *p * 0.16 + *q * 0.13) * ex; let f = |v: f32| 1.0 - (-v).exp(); let m = x.lum(); let y = V3(f(x.0), f(x.1), f(x.2)); /* half on luminance: bright lamps and windows keep their colour */ let k = f(m) / m.max(1e-5); let q = V3((x.0 * k).min(1.0), (x.1 * k).min(1.0), (x.2 * k).min(1.0)); y.mix(q, 0.55) }).collect()
}

/// lights of the shore in the water. A point at height z mirrors at row j - 2 z cos(phi); waves draw it out along the line
/// of sight, mostly towards the viewer, and break it up. Works per column of the page on finished light, so all that is
/// needed from outside the tile is the strip above it (`hh` rows, of which `fh` are drawn).
#[allow(clippy::too_many_arguments)]
pub fn mirror(a: &mut [V3], wet: &[u8], w: usize, hh: usize, fh: usize, full: f32, pm: f32, kz: f32, o: [f32; 2], gain: f32, z: impl Fn(usize, usize) -> (f32, bool), low: impl Fn(usize, usize) -> f32) {
    // every pond mirrors at its own level: one pass per 2 m of height, the sea is level 0; only things above that level count
    let mut lv: std::collections::BTreeMap<i32, [usize; 4]> = Default::default(); let level = |x: usize, j: usize| (low(x, j) * 0.5).round().max(0.0) as i32;
    for x in 0..w { for j in 0..fh { if wet[j * w + x] as f32 >= full * 0.5 { let e = lv.entry(level(x, j)).or_insert([x, x, j, j]); e[1] = x; e[2] = e[2].min(j); e[3] = e[3].max(j) } } } let one = lv.len() == 1;
    for (&lk, &[xa, xb, ya, yb]) in &lv { let zp = lk as f32 * 2.0; let far = (12.0 / pm) as usize + 34; let (ca, cb) = (xa.saturating_sub(far), (xb + far + 1).min(w));
    // rows that the water of this level can see, and columns beside it
    let l3 = 88.0 / pm; let r0 = ya.saturating_sub((0.18 * l3 + 4.0 / pm) as usize + 3); let r1 = (yb + (0.82 * l3 + 4.0 / pm) as usize + 5).min(hh); let (n, top) = (r1 - r0, (r1 + (200.0 * kz / pm) as usize + 2).min(hh)); let wc = cb - ca;
    let row = n + 1; let mut cum = vec![V3::default(); wc * row]; let nb = wc.div_ceil(16); let mut cnt = vec![0u32; nb * row]; let mut m = vec![V3::default(); n]; // cnt: lights per 16 columns, to pass over open sea
    for x in ca..cb { m.fill(V3::default());
        // the nearest thing (lowest row) hides what mirrors in the same place behind it
        for j in (r0..top).rev() { if wet[j * w + x] as f32 >= full * 0.5 { continue } let (h, up) = z(x, j); if h <= zp + 0.3 { continue } let q = j as f32 - (h - zp) * kz / pm; if q < r0 as f32 || q >= r1 as f32 { continue } let mut c = a[j * w + x]; let l = c.lum(); if up { c = c * smooth(0.5, 1.4, l) } // the water sees surfaces that face up from below: only the lamps on them count
            let f = smooth(195.0, 95.0, h); m[q as usize - r0] = c * (f * if l > 3.0 { 3.0 / l } else { 1.0 }) }
        let i = x - ca; let c = &mut cum[i * row..(i + 1) * row]; let mut s = V3::default(); let bc = &mut cnt[i / 16 * row..(i / 16 + 1) * row]; let mut e = 0; for (j, q) in m.iter().enumerate() { s += *q; c[j + 1] = s; e += (q.lum() > 1e-4) as u32; bc[j + 1] += e }
    }
    // facets: each column of a streak is a chain of glints whose place and width change from wave to wave
    let ln = [10.0f32, 32.0, 88.0].map(|l| (l / pm).max(1.0)); let wt = [0.44f32, 0.34, 0.22]; let wd = [1.1f32, 1.9, 3.0].map(|d| (d / pm).max(0.5)); let fade = |c: f32| smooth(1.2, 3.0, c / pm); let (f1, f2) = (fade(5.0), fade(1.6));
    for j in ya..=yb { let gy = (o[1] + j as f32) * pm; for x in xa..=xb { let k = wet[j * w + x] as f32 / full; if k < 0.5 || (!one && level(x, j) != lk) { continue } let bl = (j as f32 - 0.18 * ln[2] - 4.0 / pm).max(0.0) as usize; let bh = ((j as f32 + 0.82 * ln[2] + 4.0 / pm) as usize + 2).clamp(r0, r1) - r0; let bl = bl.clamp(r0, r1) - r0; let rr = (8.0 / pm) as usize + 2; if ((x - ca).saturating_sub(rr) / 16..=((x - ca + rr) / 16).min(nb - 1)).all(|b| cnt[b * row + bh] == cnt[b * row + bl]) { continue } let gx = (o[0] + x as f32) * pm;
        let n1 = vnoise(gx / 24.0, gy / 5.0, 65) - 0.5; let n2 = vnoise(gx / 5.0, gy / 1.6, 66) - 0.5; let g = ((1.0 + 0.9 * n1 * f1) * (1.0 + 1.9 * n2 * f2)).max(0.04); let dx = n1 * 2.2 * f1 / pm; let jt = (f01(hash2((o[0] as i64 + x as i64) as i32, (o[1] as i64 + j as i64) as i32, 67)) - 0.5) * 0.8; let dj = n2 * 3.0 / pm * f2; let mut s = V3::default();
        for q in 0..3 { let l = ln[q]; let lo = (j as f32 + dj - 0.18 * l).max(0.0) as usize; let hi = ((j as f32 + dj + 0.82 * l) as usize + 1).min(r1); let (lo, hi) = (lo.max(r0) - r0, hi.max(r0) - r0); if hi <= lo { continue } for (e, a) in [(-1.6f32, 0.10f32), (-0.8, 0.22), (0.0, 0.36), (0.8, 0.22), (1.6, 0.10)] { let xx = (x as f32 + dx + (e + jt) * wd[q] + 0.5).clamp(ca as f32, cb as f32 - 1.0) as usize - ca; let c = &cum[xx * row..]; s += (c[hi] - c[lo]) * (a * wt[q] / l) } }
        let s = s * (gain * g); a[j * w + x] += s * (k * 0.45 / (0.45 + s.lum())) } }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// a pool on a podium at 10 m mirrors a lamp above it, but none below its own level (behind or under the building)
    #[test] fn pool_on_podium() {
        let (w, hh, fh) = (64usize, 400usize, 200usize); let run = |lamp: f32| -> f32 {
            let mut a = vec![V3::default(); w * hh]; let mut wet = vec![0u8; w * hh]; for x in 0..w { for j in 40..60 { wet[j * w + x] = 4 } }
            let row = 50 + ((lamp - 10.0).abs() * 1.147 / 0.4) as usize; for x in 28..36 { a[row * w + x] = V3(2.0, 2.0, 2.0) }
            mirror(&mut a, &wet, w, hh, fh, 4.0, 0.4, 1.147, [0.0, 0.0], 1.0, |_, j| if j == row { (lamp, false) } else { (10.0, false) }, |_, _| 10.0);
            (40..60).flat_map(|j| (0..w).map(move |x| (j, x))).map(|(j, x)| a[j * w + x].lum()).sum() };
        assert!(run(25.0) > 0.1, "lamp above"); assert_eq!(run(4.0), 0.0, "lamp below");
    }
}
