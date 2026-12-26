//! Geometry tests at load time: which buildings hide a station opening from the camera, and road decks on bridge models
use crate::util::Hy; use crate::{raster::Proj, tile::Dem, world::*};
use crate::util::HashMap; use std::sync::Arc;
/// deck surfaces of one bridge model, hashed on a 16 m grid
pub struct Bridge { bb: [f64; 4], g: HashMap<(i32, i32), Vec<[[f32; 3]; 3]>>, o: (f64, f64) }
impl Bridge {
    pub fn new(i: &Inst, m: &Arc<Mesh>) -> Bridge {
        let z0 = i.z.unwrap_or(0.0); let mut g: HashMap<(i32, i32), Vec<[[f32; 3]; 3]>> = HashMap::default(); for f in (0..m.nf()).map(|t| m.face(t)) { let p = f.map(|k| { let (x, y, z) = i.w(m.v[k as usize]); [(x - i.x) as f32, (y - i.y) as f32, (z + z0) as f32] }); let (a, b) = ([p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]], [p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]]); let n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; let l = (n[0] * n[0] + n[1] * n[1] + n[2] * n[2]).sqrt(); if l < 24.0 || n[2].abs() < 0.96 * l { continue }
            let r = |k: usize| (p.iter().fold(f32::MAX, |m, q| m.min(q[k])), p.iter().fold(f32::MIN, |m, q| m.max(q[k]))); let (x, y) = (r(0), r(1)); for a in (x.0 / 16.0).floor() as i32..=(x.1 / 16.0).floor() as i32 { for b in (y.0 / 16.0).floor() as i32..=(y.1 / 16.0).floor() as i32 { g.entry((a, b)).or_default().push(p) } } }
        Bridge { bb: i.bbox(), g, o: (i.x, i.y) }
    }
    /// height of the model deck nearest to z, at most `tol` away
    pub fn z(&self, x: f64, y: f64, z: f32, tol: f32) -> Option<f32> {
        let (px, py) = ((x - self.o.0) as f32, (y - self.o.1) as f32); let mut b: Option<f32> = None; for t in self.g.get(&((px / 16.0).floor() as i32, (py / 16.0).floor() as i32))? { let e = |a: [f32; 3], c: [f32; 3]| (c[0] - a[0]) * (py - a[1]) - (c[1] - a[1]) * (px - a[0]); let (u, v, w) = (e(t[1], t[2]), e(t[2], t[0]), e(t[0], t[1])); if (u < 0.0 || v < 0.0 || w < 0.0) && (u > 0.0 || v > 0.0 || w > 0.0) { continue } let s = u + v + w; if s.abs() < 1e-6 { continue } let q = (u * t[0][2] + v * t[1][2] + w * t[2][2]) / s; if b.map_or(true, |b| (q - z).abs() < (b - z).abs()) { b = Some(q) } } b.filter(|q| (q - z).abs() < tol)
    }
}
impl World {
    /// road centre line with model deck heights where a bridge model carries it; the flag marks points on a model
    pub fn on_bridge(&self, p: &[[f32; 3]]) -> Option<(Vec<[f32; 3]>, Vec<bool>)> {
        let bb = p.iter().fold([f64::MAX, f64::MAX, f64::MIN, f64::MIN], |b, q| [b[0].min(q[0] as f64), b[1].min(q[1] as f64), b[2].max(q[0] as f64), b[3].max(q[1] as f64)]); let l: Vec<&Bridge> = self.bridges.iter().filter(|b| b.bb[0] <= bb[2] && b.bb[2] >= bb[0] && b.bb[1] <= bb[3] && b.bb[3] >= bb[1]).collect(); if l.is_empty() { return None }
        let mut o = vec![]; let mut f = vec![]; let mut any = false; for k in 0..p.len() { let n = if k + 1 < p.len() { ((p[k + 1][0] - p[k][0]).hyp(p[k + 1][1] - p[k][1]) / 12.0).ceil().max(1.0) as i32 } else { 1 }; for j in 0..n { let t = j as f32 / n as f32; let q = if j == 0 { p[k] } else { [0, 1, 2].map(|m| p[k][m] + (p[k + 1][m] - p[k][m]) * t) }; let z = l.iter().filter_map(|b| b.z(q[0] as f64, q[1] as f64, if q[2].is_finite() { q[2] } else { 20.0 }, if q[2].is_finite() { 3.0 } else { 26.0 })).next(); any |= z.is_some(); f.push(z.is_some()); o.push([q[0], q[1], z.map_or(q[2], |z| z + 0.12)]) } } if any { Some((o, f)) } else { None }
    }
    /// how far the deck of a bridge model reaches beyond the edges of a road on it: left and right of the axis, within 4 m
    pub fn deck_edges(&self, x: f64, y: f64, z: f64, n: (f64, f64), hw: f64) -> Option<(f64, f64)> {
        let l: Vec<&Bridge> = self.bridges.iter().filter(|b| b.bb[0] <= x && b.bb[2] >= x && b.bb[1] <= y && b.bb[3] >= y).collect(); let hit = |o: f64| l.iter().any(|b| b.z(x + n.0 * o, y + n.1 * o, z as f32, 3.0).is_some()); if l.is_empty() || !hit(0.0) { return None }
        let edge = |s: f64| { let mut o = (hw - 4.0).max(0.5); if !hit(s * o) { return 0.0 } while o < hw + 4.0 { if !hit(s * (o + 0.25)) { return o - hw } o += 0.25 } 0.0 }; Some((edge(1.0), edge(-1.0)))
    }
    /// (building rows, model instances) that stand between the camera and the opening
    pub fn blockers(&self, lip: &CutP) -> (Vec<u32>, Vec<usize>, Vec<u32>) {
        let pj: Proj = self.proj; if pj.cp < 1e-3 { return (vec![], vec![], vec![]) } let k = pj.sp / pj.cp * self.ve() / self.veb(); let hm = 620.0; let far = hm / k; let b = lip.bb; let (dx, dy) = (-pj.n * far, -pj.c * far); let bb = [b[0].min(b[0] + dx) - 5.0, b[1].min(b[1] + dy) - 5.0, b[2].max(b[2] + dx) + 5.0, b[3].max(b[3] + dy) + 5.0]; let dem = Dem::new(self, bb);
        let st = (((b[2] - b[0]) * (b[3] - b[1])).sqrt() / 90.0).clamp(1.5, 6.0); let mut s = vec![]; let mut y = b[1]; while y < b[3] { let mut x = b[0]; while x < b[2] { if lip.has(x, y) { s.push((x, y, dem.z(x, y) as f64)) } x += st } y += st } let need = ((s.len() as f64 * 0.004).max(14.0 / (st * st))) as usize;
        // samples hidden by a prism: footprint test, box, base height, height
        let hid = |f: &dyn Fn(f64, f64) -> bool, q: [f64; 4], zb: f64, h: f64| -> bool { let c = [(q[0], q[1]), (q[2], q[1]), (q[0], q[3]), (q[2], q[3])].map(|p| pj.ug(p.0, p.1)); let (u0, u1) = c.iter().fold((f64::MAX, f64::MIN), |m, p| (m.0.min(p.0), m.1.max(p.0))); let (g0, g1) = c.iter().fold((f64::MAX, f64::MIN), |m, p| (m.0.min(p.1), m.1.max(p.1))); let mut n = 0; for &(x, y, z) in &s { let (u, g) = pj.ug(x, y); let top = (zb + h - z) / k; if u < u0 || u > u1 || g < g0 || g - top.max(0.0) > g1 { continue } let mut d = (g - g1).max(0.0); let e = top.min(g - g0); while d <= e { if f(x - pj.n * d, y - pj.c * d) { n += 1; break } d += st.min(3.0) } if n > need { return true } } false };
        let mut o = vec![]; let mut lots = vec![]; if let Some(p) = &self.bld { p.query(bb, |i| { let it = p.items.bld(i); let rep = self.skip.contains(&(i as u32)) || (it.lm != 0 && self.skip_lm[it.lm as usize]); if it.h < 2.5 { return } let r: Vec<(f64, f64)> = p.ring(it.ring0 as usize).iter().map(|q| (q[0] as f64, q[1] as f64)).collect(); if r.len() < 3 { return } let q = it.bb.map(|v| v as f64); let zb = dem.z((q[0] + q[2]) * 0.5, (q[1] + q[3]) * 0.5) as f64; if hid(&|x, y| inside(&r, x, y), q, zb, it.h as f64) { if rep { lots.push(i as u32) } else { o.push(i as u32) } } }) }
        let mut m = vec![]; for (n, i) in self.inst.iter().enumerate() { if i.station || i.tile || i.ug || i.b[5] < 3.0 { continue } let q = i.bbox(); if q[0] > bb[2] || q[2] < bb[0] || q[1] > bb[3] || q[3] < bb[1] { continue } let (cx, cy, rx, ry) = ((q[0] + q[2]) * 0.5, (q[1] + q[3]) * 0.5, (q[2] - q[0]) * 0.5, (q[3] - q[1]) * 0.5); let zb = i.z.unwrap_or(dem.z(i.x, i.y) as f64); if lip.has(i.x, i.y) || hid(&|x, y| ((x - cx) / rx).powi(4) + ((y - cy) / ry).powi(4) < 0.45, q, zb, i.b[5] as f64) { m.push(n) } } (o, m, lots)
    }
    /// faces of a city sheet whose building hides more than a trace of the opening: tested in the picture, triangle by triangle.
    /// 1 = ghost; 3 = low building, taken away; 2 = long structure (viaduct, podium block): stays, with the opening cut out of it in the picture; 4 = large low building: the same, with a line along the cut
    pub fn sheet_glass(&self, k: usize, c: usize, m: &Mesh, z0: f64) -> std::sync::Arc<Vec<u8>> {
        if let Some(q) = self.sheet.lock().unwrap().get(&(k, c)) { return q.clone() }
        let (inst, lip, pj) = (&self.inst[k], &self.stcuts[c].c, self.proj); let ve = self.ve(); let vz = self.ve(); let b = lip.bb; let dem = Dem::new(self, b); let st = (((b[2] - b[0]) * (b[3] - b[1])).sqrt() / 90.0).clamp(1.5, 6.0); let mut out = vec![0u8; m.nf()];
        let mut s: Vec<(f64, f64, f64)> = vec![]; let mut y = b[1]; while y < b[3] { let mut x = b[0]; while x < b[2] { if lip.has(x, y) { let z = dem.z(x, y) as f64 * ve; let (u, g) = pj.ug(x, y); s.push((u, pj.v(g, z), z)) } x += st } y += st } let need = ((s.len() as f64 * 0.004).max(14.0 / (st * st))) as usize;
        let w = s.iter().fold([f64::MAX, f64::MAX, f64::MIN, f64::MIN], |a, q| [a[0].min(q.0), a[1].min(q.1), a[2].max(q.0), a[3].max(q.1)]); let cs = st * 2.0; let nx = ((w[2] - w[0]) / cs).max(0.0) as usize + 1; let ny = ((w[3] - w[1]) / cs).max(0.0) as usize + 1; let mut bin: Vec<Vec<u32>> = vec![vec![]; if s.is_empty() { 0 } else { nx * ny }]; for (i, q) in s.iter().enumerate() { bin[((q.0 - w[0]) / cs) as usize * ny + ((q.1 - w[1]) / cs) as usize].push(i as u32) }
        let mut hits: crate::util::HashMap<u32, crate::util::HashSet<u32>> = crate::util::HashMap::default(); let mut plan: crate::util::HashMap<u32, f64> = crate::util::HashMap::default(); let long = |g: u32| { let q = &m.gbb[g as usize]; (q[3] - q[0]).max(q[4] - q[1]) > 150.0 };
        if !s.is_empty() && !m.grp.is_empty() { for (t, f) in (0..m.nf()).map(|t| (t, m.face(t))) { let p = f.map(|i| { let (x, y, z) = inst.w(m.v[i as usize]); let (u, g) = pj.ug(x, y); let z = z0 + z * vz; (u, pj.v(g, z), z) }); let (u0, u1) = (p[0].0.min(p[1].0).min(p[2].0), p[0].0.max(p[1].0).max(p[2].0)); let (v0, v1) = (p[0].1.min(p[1].1).min(p[2].1), p[0].1.max(p[1].1).max(p[2].1)); if u1 < w[0] || u0 > w[2] || v1 < w[1] || v0 > w[3] { continue }
            let de = (p[1].0 - p[0].0) * (p[2].1 - p[0].1) - (p[2].0 - p[0].0) * (p[1].1 - p[0].1); if de.abs() < 1e-9 { continue } let ix = |a: f64| ((a - w[0]) / cs).max(0.0) as usize; let iy = |a: f64| ((a - w[1]) / cs).max(0.0) as usize;
            for i in ix(u0)..=ix(u1).min(nx - 1) { for j in iy(v0)..=iy(v1).min(ny - 1) { for &q in &bin[i * ny + j] { let a = s[q as usize]; let e = ((a.0 - p[0].0) * (p[2].1 - p[0].1) - (p[2].0 - p[0].0) * (a.1 - p[0].1)) / de; let h = ((p[1].0 - p[0].0) * (a.1 - p[0].1) - (a.0 - p[0].0) * (p[1].1 - p[0].1)) / de; if e < 0.0 || h < 0.0 || e + h > 1.0 { continue } if p[0].2 + (p[1].2 - p[0].2) * e + (p[2].2 - p[0].2) * h > a.2 + 0.8 { hits.entry(m.grp[t]).or_default().insert(q); } } } } }
            // lamps, signs and other small parts over or in front of the opening go as soon as they hide anything
            let small = |g: u32| { let q = &m.gbb[g as usize]; (q[3] - q[0]).max(q[4] - q[1]) < 22.0 }; let mid = |g: u32| { let q = &m.gbb[g as usize]; let (x, y, _) = inst.w([(q[0] + q[3]) * 0.5, (q[1] + q[4]) * 0.5, q[2]]); (x, y) };
            let gl: crate::util::HashSet<u32> = hits.iter().filter(|(g, h)| h.len() > need || small(**g)).map(|q| *q.0).chain((0..m.gbb.len() as u32).filter(|&g| small(g) && { let (x, y) = mid(g); lip.has(x, y) })).collect(); for (t, g) in m.grp.iter().enumerate() { if gl.contains(g) { *plan.entry(*g).or_default() += roof_part(m, t) } } let top = |g: u32| { let q = &m.gbb[g as usize]; q[5] + z0 as f32 - dem.z((inst.x + (q[0] + q[3]) as f64 * 0.5).clamp(b[0], b[2]), (inst.y + (q[1] + q[4]) as f64 * 0.5).clamp(b[1], b[3])) }; let hall = |g: u32| { let q = &m.gbb[g as usize]; let a = plan.get(&g).copied().unwrap_or(0.0); a > KEEP_AREA && top(g) < KEEP_TOP && (!long(g) || a > 25.0 * ((q[3] - q[0]) as f64).hypot((q[4] - q[1]) as f64)) };
            let hl: crate::util::HashSet<u32> = gl.iter().copied().filter(|&g| hall(g)).collect(); for (t, g) in m.grp.iter().enumerate() { out[t] = if gl.contains(g) { if hl.contains(g) { 4 } else if long(*g) { 2 } else if top(*g) < 16.0 { 3 } else { 1 } } else { 0 } } }
        let o = std::sync::Arc::new(out); self.sheet.lock().unwrap().insert((k, c), o.clone()); o
    }
}
/// large low buildings over an opening stay and only the opening is cut out of them: footprint in m2, height in m
pub const KEEP_AREA: f64 = 2500.0;
pub const KEEP_TOP: f32 = 25.0;
/// plan area of a face that looks up
fn roof_part(m: &Mesh, t: usize) -> f64 { let p = m.face(t).map(|i| m.v[i as usize]); let a = ((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) as f64 * 0.5; a.max(0.0) }
impl World {
    /// splits what blocks an opening: buildings and models that stay with the opening cut out of them come second
    pub fn split_keep(&self, glass: Vec<u32>, gm: Vec<usize>) -> ((Vec<u32>, Vec<u32>), (Vec<usize>, Vec<usize>)) {
        let b = glass.into_iter().partition(|&i| { let Some(p) = &self.bld else { return true }; let it = p.items.bld(i as usize); if it.h >= KEEP_TOP { return true } let area = |k: usize| { let r = p.ring(k); let n = r.len(); if n < 3 { return 0.0 } let o = r[0]; (0..n).map(|k| { let (a, b) = (r[k], r[(k + 1) % n]); (a[0] - o[0]) as f64 * (b[1] - o[1]) as f64 - (b[0] - o[0]) as f64 * (a[1] - o[1]) as f64 }).sum::<f64>().abs() * 0.5 }; let a = area(it.ring0 as usize) - (1..it.nring as usize).map(|k| area(it.ring0 as usize + k)).sum::<f64>(); a <= KEEP_AREA });
        // a station hall may carry a sign or a clock tower: flat means lower than a fifth of its shorter side
        let m = gm.into_iter().partition(|&k| { let i = &self.inst[k]; let q = i.bbox(); let (s, h) = ((q[2] - q[0]).min(q[3] - q[1]), i.b[5] as f64 * i.scale); if (q[2] - q[0]) * (q[3] - q[1]) <= KEEP_AREA || (h >= KEEP_TOP as f64 && h >= 0.2 * s) { return true } match self.mesh(&i.path) { Ok(m) => (0..m.nf()).map(|t| roof_part(&m, t)).sum::<f64>() * i.scale * i.scale <= KEEP_AREA, Err(_) => true } });
        (b, m)
    }
}
