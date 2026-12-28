//! Built railway (decks, ballast, masts, trains) and moving objects (road vehicles, ferries) that follow mapped geometry
use crate::{io::*, tile::*, util::*, world::*};
use serde_json::Value;
use std::path::Path;
/// kind: 0 main 1 yard/siding 2 other; sys: 0 metro 1 railway 2 light rail 3 tram 4 monorail 5 funicular 6 people mover
pub struct Phys { pub v0: usize, pub nv: usize, pub kind: u8, pub sys: u8, pub col: [u8; 3], pub cars: u8, pub wires: bool, pub twin: bool, pub hs: bool, pub hk: bool, pub bb: [f32; 4] }
pub struct Rail { pub phys: Vec<Phys>, pub v: Npy, pub a: Npy }
fn cars(l: &str, sys: u8, hs: bool) -> u8 {
    match l {
        "TKL" | "KTL" | "TWL" | "ISL" | "TCL" | "AEL" | "TML" | "GZ13" | "GZ18" | "GZ22" | "SZ11" | "SZ13" | "SZ14" | "SZ20" => 8, "EAL" => 9, "DRL" | "GZ4" | "GZ6" | "GF" => 4, "SIL" => 3, "LR" => 2, "HKT" | "PEAK" => 1,
        _ => match sys { 0 => 6, 1 => 8, 2 => 2, 3 | 5 => 1, 4 => 4, _ => 2 },
    }.max(if hs { 8 } else { 1 })
}
impl Rail {
    pub fn open(d: &Path, status: &str) -> Res<Rail> {
        let j: Value = serde_json::from_str(&std::fs::read_to_string(d.join("rail.json")).map_err(es("rail.json"))?).map_err(|e| e.to_string())?;
        let v = Npy::read(&d.join("rail_phys.npy"))?; let a = Npy::read(&d.join("rail_phys_attr.npy"))?; let mut col = crate::util::HashMap::default();
        for l in j["lines"].as_array().ok_or("lines")? {
            let h = l["colour"].as_str().unwrap_or("#888888").trim_start_matches('#').to_string(); let h: String = if h.len() == 3 { h.chars().flat_map(|c| [c, c]).collect() } else { h };
            col.insert(l["id"].as_str().unwrap_or("").to_string(), (crate::cfg::rgb(&h), l["cls"].as_str().unwrap_or("").to_string()));
        }
        let vs = v.slice::<[f32; 6]>(); let mut phys = vec![];
        for p in j["phys"].as_array().ok_or("phys")? {
            let st = p["status"].as_str().unwrap_or(""); if st.is_empty() || !status.contains(st) { continue }
            let (v0, nv) = (p["v0"].as_u64().unwrap_or(0) as usize, p["nv"].as_u64().unwrap_or(0) as usize); if nv < 2 || v0 + nv > vs.len() { continue }
            let q = &vs[v0..v0 + nv]; let b = q.iter().fold([f32::MAX, f32::MAX, f32::MIN, f32::MIN], |b, q| [b[0].min(q[0]), b[1].min(q[1]), b[2].max(q[0]), b[3].max(q[1])]);
            let l = p["lines"][0].as_str().unwrap_or(""); let hs = p["hs"].as_u64() == Some(1); let c = col.get(l);
            let mut sys = match p["rail"].as_str().unwrap_or("") { "subway" => 0, "light_rail" => 2, "tram" => 3, "monorail" => 4, "funicular" => 5, _ => 1 }; if c.map_or(false, |c| c.1 == "apm") { sys = 6 }
            let hk = q[0][1] < -39500.0 && q[0][0] > 15000.0 && q[0][0] < 78000.0;
            phys.push(Phys { v0, nv, kind: match p["kind"].as_str().unwrap_or("") { "main" | "branch" => 0, "yard" | "siding" => 1, _ => 2 }, sys, col: c.map_or([0; 3], |c| c.0), cars: cars(l, sys, hs), wires: p["el"].as_str() == Some("contact_line"), twin: p["twin"].as_u64() == Some(1), hs, hk, bb: [b[0] - 6.0, b[1] - 6.0, b[2] + 6.0, b[3] + 6.0] })
        }
        eprintln!("  rail: {} tracks", phys.len()); Ok(Rail { phys, v, a })
    }
}
#[derive(Clone, Copy)] pub struct Wake { pub x: f64, pub y: f64, pub dx: f32, pub dy: f32, pub len: f32, pub w: f32 }
#[derive(Clone, Copy)] pub struct Cross { pub x: f32, pub y: f32, pub dx: f32, pub dy: f32, pub len: f32, pub wid: f32, pub sub: u8 }
fn hit(b: &[f32; 4], c: &[f64; 4]) -> bool { b[0] as f64 <= c[2] && b[2] as f64 >= c[0] && b[1] as f64 <= c[3] && b[3] as f64 >= c[1] }
fn inb(b: &[f64; 4], x: f64, y: f64) -> bool { x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] }
fn chain(n: usize, f: impl Fn(usize) -> (f32, f32)) -> Vec<f64> { let mut a = vec![0f64; n]; for k in 1..n { let (p, q) = (f(k - 1), f(k)); a[k] = a[k - 1] + (((q.0 - p.0) as f64).powi(2) + ((q.1 - p.1) as f64).powi(2)).sqrt() } a }
/// segment index and fraction at chainage d
fn locate(acc: &[f64], d: f64) -> (usize, f64) { let k = acc.partition_point(|a| *a <= d).clamp(1, acc.len() - 1); (k, ((d - acc[k - 1]) / (acc[k] - acc[k - 1]).max(1e-6)).clamp(0.0, 1.0)) }
const CARS: [[u8; 3]; 9] = [[238, 239, 238], [226, 228, 230], [196, 200, 204], [120, 126, 132], [52, 55, 60], [70, 74, 80], [70, 96, 130], [150, 52, 46], [205, 196, 178]];
/// top of the track bed for a rail level zr over ground zg
fn bed(t: u8, zr: f64, zg: f64) -> f64 { match t { 2 | 4 => (zr - 0.22).max(zg + 0.3), 3 => (zr - 0.22).max(zg + 0.35), _ => if zr > zg + 1.7 { zr - 0.22 } else { zg + 0.35 } } }
impl<'a> Tile<'a> {
    pub fn gather_rail(&mut self, cast: [f64; 4], ve: f64) {
        let w = self.w; let Some(r) = &w.rail else { return }; let (vs, at) = (r.v.slice::<[f32; 6]>(), r.a.slice::<[u8; 4]>()); let ds = self.pm / w.cfg.ss as f64;
        // carriageways on the ground, side and service roads too: the slope of a track on fill ends at their edge (steeper, as with a retaining wall)
        let mut ways: Vec<([f64; 4], f64)> = vec![]; if let Some(l) = &w.lines { l.query(grow(cast, 40.0), |i| if matches!(l.items.u1(i, "cls"), 1..=9) && l.items.u1(i, "cls") <= w.cfg.look.slope_cls && l.items.u1(i, "flags") & 3 == 0 { let hw = l.items.f(i, "width") as f64 * 0.5; for k in l.pts(i).windows(2) { ways.push(([k[0][0] as f64, k[0][1] as f64, k[1][0] as f64, k[1][1] as f64], hw)) } }) }
        let foot = |q: &((f64, f64, f64), (f64, f64), f64, f64, f64), sg: f64, w0: f64, h: f64| -> f64 {
            if q.0 .2 - q.4 < 2.0 { return h } let (x, y) = (q.0 .0, q.0 .1); let m = w0 + h + 24.0; let near: Vec<_> = ways.iter().filter(|(a, _)| a[0].min(a[2]) < x + m && a[0].max(a[2]) > x - m && a[1].min(a[3]) < y + m && a[1].max(a[3]) > y - m).collect(); if near.is_empty() { return h }
            let on = |d: f64| [-7.5, -3.75, 0.0, 3.75, 7.5].iter().any(|t| { let (x, y) = (x + q.1 .0 * sg * (w0 + d) + q.1 .1 * t, y + q.1 .1 * sg * (w0 + d) - q.1 .0 * t); near.iter().any(|(a, hw)| { let (dx, dy) = (a[2] - a[0], a[3] - a[1]); let e = (((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy).max(1e-6)).clamp(0.0, 1.0); (x - a[0] - e * dx).hypot(y - a[1] - e * dy) < hw + 0.6 }) });
            let mut d = 0.0; while d < h { if on(d) { return (d - 0.5).max(0.3) } d += 0.5 } h
        };
        let mut masts: Vec<(f64, f64, f64, f64, f64, f64)> = vec![]; let mut trains: Vec<(usize, f64)> = vec![];
        for (pi, p) in r.phys.iter().enumerate() {
            if !hit(&p.bb, &cast) { continue } let q = &vs[p.v0..p.v0 + p.nv]; let n = q.len(); let key = seed_xy(q[0][0] as f64, q[0][1] as f64, 71);
            let nrm = |k: usize| { let (a, b) = (q[k], q[k + 1]); let (x, y) = ((b[0] - a[0]) as f64, (b[1] - a[1]) as f64); let l = (x * x + y * y).sqrt().max(1e-6); (-y / l, x / l) };
            let mit = |k: usize| { let a = nrm(k.max(1) - 1); let b = nrm(k.min(n - 2)); let (mx, my) = (a.0 + b.0, a.1 + b.1); let d = (mx * a.0 + my * a.1).max(0.6); (mx / d, my / d) };
            let mut s0 = 0f64;
            for k in 0..n - 1 {
                let (a, b) = (q[k], q[k + 1]); let (dx, dy) = ((b[0] - a[0]) as f64, (b[1] - a[1]) as f64); let l = (dx * dx + dy * dy).sqrt(); let sc = s0; s0 += l; let t = at[p.v0 + k][0]; if t == 1 || l < 0.01 { continue }
                if !hit(&[a[0].min(b[0]) - 8.0, a[1].min(b[1]) - 8.0, a[0].max(b[0]) + 8.0, a[1].max(b[1]) + 8.0], &cast) { continue }
                let (ma, mb) = (mit(k), mit(k + 1)); let elev = t == 2 || t == 4; let m = if elev { 1 } else { (l / 15.0).ceil().max(1.0) as usize };
                let pt = |f: f64| { let x = a[0] as f64 + dx * f; let y = a[1] as f64 + dy * f; let zg = self.ter.z(x, y).max(0.0) as f64; let zr = (a[2] + (b[2] - a[2]) * f as f32) as f64 * ve; let mut zb = bed(t, zr, zg); if elev && !w.nopier.is_empty() && w.hang(x, y, zr / ve).is_some() { if let Some(d) = w.bridges.iter().find_map(|b| b.z(x, y, (zr / ve) as f32, 2.0)) { let d = d as f64 * ve; if (d - zr).abs() < 2.0 { zb = zb.max(d + 0.10 * ve) } } } // track on a bridge model
                    ((x, y, zb), (ma.0 + (mb.0 - ma.0) * f, ma.1 + (mb.1 - ma.1) * f), (a[4] + (b[4] - a[4]) * f as f32) as f64, (a[5] + (b[5] - a[5]) * f as f32) as f64, zg) };
                let sl = l / m as f64; let base = Seg { p: [(0.0, 0.0, 0.0); 4], x: 0.0, y: 0.0, dx: (dx / l) as f32, dy: (dy / l) as f32, s0: 0.0, w: 1.0, wl: 1.0, wr: 1.0, rail: 0, st: 9, cls: 0, cable: false };
                for i in 0..m {
                    let off = |q: &((f64, f64, f64), (f64, f64), f64, f64, f64), o: f64, z: f64| (q.0 .0 + q.1 .0 * o, q.0 .1 + q.1 .1 * o, z); let (c, e) = (pt(i as f64 / m as f64), pt((i + 1) as f64 / m as f64)); if self.clipped(c.0 .0, c.0 .1) || !self.stays(sl, "rail", |f, o| { let w = if o < 0.0 { -(c.3 + (e.3 - c.3) * f) } else if o > 0.0 { c.2 + (e.2 - c.2) * f } else { 0.0 }; let (a, b) = (off(&c, w, 0.0), off(&e, w, 0.0)); let z = c.0 .2 + (e.0 .2 - c.0 .2) * f; let (x, y) = (a.0 + (b.0 - a.0) * f, a.1 + (b.1 - a.1) * f); (self.in_cut(x, y, z), x, y, z) }) { continue }
                    
                    self.segs.push(Seg { p: [off(&c, c.2, c.0 .2), off(&c, -c.3, c.0 .2), off(&e, -e.3, e.0 .2), off(&e, e.2, e.0 .2)], x: c.0 .0, y: c.0 .1, s0: (sc + sl * i as f64) as f32, w: (c.2 + c.3) as f32, wl: c.2 as f32, wr: c.3 as f32, rail: pi as u32 + 1, st: t, ..base });
                    // embankment slopes down to the ground
                    if !elev && c.0 .2 - c.4 > 0.8 { for (sg, wa, wb) in [(1.0, c.2, e.2), (-1.0, c.3, e.3)] {
                        if wa < 2.5 { continue } let (ha, hb) = ((c.0 .2 - c.4 + 1.0) * 1.5, (e.0 .2 - e.4 + 1.0) * 1.5); let (ha, hb) = (foot(&c, sg, wa, ha), foot(&e, sg, wb, hb));
                        self.segs.push(Seg { p: [off(&c, sg * wa, c.0 .2), off(&c, sg * (wa + ha), c.4 - 1.0), off(&e, sg * (wb + hb), e.4 - 1.0), off(&e, sg * wb, e.0 .2)], x: c.0 .0, y: c.0 .1, ..base })
                    } }
                    if p.wires && ds < 0.5 && p.kind == 0 { let g = sc + sl * i as f64; let mut d = (g / 50.0).ceil() * 50.0; while d < g + sl { let f = (d - g) / sl; let of = if c.2 >= c.3 { c.2 - 0.35 } else { 0.35 - c.3 }; let (x, y) = (c.0 .0 + (e.0 .0 - c.0 .0) * f, c.0 .1 + (e.0 .1 - c.0 .1) * f); if inb(&cast, x, y) && !self.in_cut(x, y, c.0 .2 + (e.0 .2 - c.0 .2) * f) { masts.push((x, y, -dy / l * of.signum(), dx / l * of.signum(), of.abs(), c.0 .2 + (e.0 .2 - c.0 .2) * f)) } d += 50.0 } }
                }
            }
            // trains: running lines at a plain spacing, parked sets in open-air depots
            if p.twin || !w.cfg.layers.vehicles { continue } let tl = self.car(p).0 * p.cars as f64;
            if p.kind == 0 && p.col != [0; 3] {
                let sp = [2300.0, 5200.0, 700.0, 900.0, 1100.0, 1e9, 900.0][p.sys as usize]; let k = ((s0 / sp + rnd(key, 5) as f64 * 0.9).floor() as i32).max((p.sys == 5) as i32);
                for i in 0..k { trains.push((pi, (i as f64 + 0.2 + 0.6 * rnd(key ^ (i as u32).wrapping_mul(7919), 6) as f64) / k as f64 * (s0 - tl).max(0.0))) }
            } else if p.kind == 1 && matches!(p.sys, 0 | 2 | 3) && s0 > tl + 15.0 && s0 < 700.0 && rnd(key, 7) < 0.62 { trains.push((pi, (s0 - tl) * 0.5)) }
        }
        let t = 0.22f64.max(0.8 * ds); let g = [176, 180, 182];
        for (x, y, nx, ny, of, z) in masts { self.prism(x + nx * of, y + ny * of, 1.0, 0.0, t, t, z, z + 7.2 * ve, false, g); self.prism(x + nx * of * 0.45, y + ny * of * 0.45, nx, ny, of + 0.4, t * 0.7, z + 6.2 * ve, z + 6.45 * ve, false, g) }
        for (pi, s) in trains { self.train(pi, s, cast, ve) }
    }
    /// car length, width, height
    fn car(&self, p: &Phys) -> (f64, f64, f64) { match p.sys { 0 => if p.hk { (22.8, 3.1, 3.7) } else { (20.0, 2.9, 3.8) }, 1 => if p.hs { (25.0, 3.35, 3.8) } else { (24.5, 3.3, 3.8) }, 2 => (20.2, 2.65, 3.4), 3 => if p.hk { (8.6, 2.0, 4.7) } else { (33.0, 2.65, 3.5) }, 4 => (15.0, 2.9, 3.6), 5 => (18.0, 2.6, 3.4), _ => (11.8, 2.8, 3.5) } }
    fn train(&mut self, pi: usize, s: f64, cast: [f64; 4], ve: f64) {
        let w = self.w; let r = w.rail.as_ref().unwrap(); let p = &r.phys[pi]; let (vs, at) = (r.v.slice::<[f32; 6]>(), r.a.slice::<[u8; 4]>()); let q = &vs[p.v0..p.v0 + p.nv]; let (cl, cw, ch) = self.car(p); let acc = chain(q.len(), |k| (q[k][0], q[k][1])); let tot = *acc.last().unwrap();
        let pos = |d: f64| { let (k, f) = locate(&acc, d); let (a, b) = (q[k - 1], q[k]); (a[0] as f64 + (b[0] - a[0]) as f64 * f, a[1] as f64 + (b[1] - a[1]) as f64 * f, (a[2] + (b[2] - a[2]) * f as f32) as f64 * ve, at[p.v0 + k - 1][0]) };
        for c in 0..p.cars as usize {
            let (d0, d1) = (s + c as f64 * cl + 0.25, s + (c + 1) as f64 * cl - 0.25); if d1 > tot + 0.5 { break } let (a, b) = (pos(d0), pos(d1)); if a.3 == 1 || b.3 == 1 || !inb(&cast, a.0, a.1) { continue }
            let (dx, dy) = (b.0 - a.0, b.1 - a.1); let l = (dx * dx + dy * dy).sqrt().max(0.1); let (x, y) = ((a.0 + b.0) * 0.5, (a.1 + b.1) * 0.5); if self.clipped(x, y) { continue }
            let z = bed(a.3, (a.2 + b.2) * 0.5, self.ter.z(x, y).max(0.0) as f64) + 0.2; if [0.0, 0.46, -0.46].iter().any(|f| self.in_cut(x + dx * f, y + dy * f, z)) { continue }
            self.prism(x, y, dx / l, dy / l, l, cw, z + 0.25, z + ch * ve, false, [214, 218, 220]); let m = self.blds.last_mut().unwrap(); m.unit = 11; m.zb = z; m.fc = if p.col == [0; 3] { [150, 160, 170] } else { p.col }; m.cls = p.sys; m.h = ch as f32;
            m.seed = (c == 0) as u32 | ((c + 1 == p.cars as usize) as u32) << 1 | (p.hk as u32) << 2 | (p.hs as u32) << 3
        }
    }
    /// inside a station opening and not high above it
    pub fn in_cut(&self, x: f64, y: f64, z: f64) -> bool { self.w.cuts.iter().any(|c| !c.keep && c.has(x, y)) || self.sc.iter().any(|&i| { let c = &self.w.stcuts[i]; (c.foot.has(x, y) && (c.open || ((!c.sunk || !c.grade.is_empty()) && z > self.ter.z(x, y) as f64 + 3.0))) || (c.c.has(x, y) && z < self.ter.z(x, y) as f64 + 3.0) }) }
    /// road vehicles on mapped lanes
    pub fn gather_vehicles(&mut self, v: &crate::raster::View, cast: [f64; 4], ve: f64) {
        let w = self.w; let Some(l) = &w.lines else { return }; if self.sm > 1.9 { return } let fine = self.pm < 0.7; let mut ids = vec![]; l.query(cast, |i| if matches!(l.items.u1(i, "cls"), 1..=7 | 14..=17) && l.items.u1(i, "flags") & 2 == 0 { ids.push(i) });
        let mut out: Vec<(f64, f64, f64, f64, f64, u32, bool, u8)> = vec![];
        for i in ids {
            let c = l.items.u1(i, "cls"); let fl = l.items.u1(i, "flags"); let sn = if fl & 1 != 0 { w.on_bridge(l.pts(i)) } else { None }; let p = sn.as_ref().map_or(l.pts(i), |q| &q.0[..]); let n = p.len(); let wd = l.items.f(i, "width") as f64; if n < 2 || wd < 4.4 { continue } let (one, br) = (fl & 4 != 0, fl & 1 != 0); let left = w.lattr.as_ref().map_or(false, |a| a.u1(i, "drive_left") != 0);
            let mut la = l.items.u1(i, "lanes") as i32; if la == 0 { la = ((wd - 1.0) / 3.4).round().max(1.0) as i32 } if !one && la < 2 { la = 2 } if one && wd / (la as f64) < 2.7 { la = (wd / 3.0).max(1.0) as i32 }
            let sp = match c { 1 | 14 => 62.0, 2 | 15 => 50.0, 3 | 4 | 16 => 40.0, 5 | 17 => 55.0, 6 => 85.0, _ => 130.0 }; let acc = chain(n, |k| (p[k][0], p[k][1])); let tot = acc[n - 1]; let lw = (wd - 0.8) / la as f64;
            let key = hash2((p[0][0] * 4.0) as i32, (p[0][1] * 4.0) as i32, n as u32); for a in 0..la {
                let of = (a as f64 + 0.5) * lw - (wd - 0.8) * 0.5; let sg = if one || (of > 0.0) == left { 1.0 } else { -1.0 }; let mut s = sp * rnd(key ^ (a as u32 * 7919), 1) as f64; let mut m = 0;
                while s < tot - 5.0 {
                    let h = hash2(key as i32, a * 4096 + m, 9); m += 1; let d = s; s += sp * (0.35 + 1.5 * f01(hash1(h)) as f64) + 6.0; if d < 5.0 { continue }
                    let (k, f) = locate(&acc, d); let (u, e) = (p[k - 1], p[k]); let (dx, dy) = ((e[0] - u[0]) as f64, (e[1] - u[1]) as f64); let q = (dx * dx + dy * dy).sqrt(); if q < 0.2 { continue } let (ex, ey) = (dx / q, dy / q); let (x, y) = (u[0] as f64 + dx * f - ey * of, u[1] as f64 + dy * f + ex * of); if !inb(&cast, x, y) || self.clipped(x, y) { continue }
                    let zg = self.ter.z(x, y) as f64; let z = if br { let zz = u[2] + (e[2] - u[2]) * f as f32; if zz.is_finite() { (zz as f64 * ve).max(zg + 0.3) } else { zg + 5.5 * ve } } else { if self.ter.wat(x, y) > 0.3 { continue } zg.max(0.0) };
                    if !seen(v, x, y, z, if self.w.night { 32.0 } else { 15.0 } /* headlights reach 28 m */) || self.in_cut(x, y, z) { continue } out.push((x, y, z + 0.05, ex * sg, ey * sg, h, left, c))
                }
            }
        }
        // Macau drives on the left like Hong Kong but has its own buses (single deck) and taxis (black, cream roof)
        let west = ll2xy(113.7, 22.2).0; for (x, y, z, dx, dy, h, left, c) in out { let (hk, mo) = (left && x >= west, left && x < west);
            let r = f01(hash1(h ^ 21)); let big = matches!(c, 1..=5 | 14..=17); let k3 = (h >> 9) as usize % 3; let col = CARS[((f01(hash1(h ^ 4)) * 12.0) as usize) % 9];
            let (l, wd, ht, rgb, k) = if big && r < 0.10 { if hk { (11.8, 2.5, 4.4, [[188, 40, 40], [226, 196, 70], [214, 60, 44]][k3], 2) } else { (11.5, 2.5, 3.1, [[84, 150, 110], [70, 120, 170], [206, 210, 206]][k3], 2) } } else if big && r < 0.19 { (9.2, 2.45, 3.5, [[226, 226, 222], [196, 200, 204], [120, 140, 160]][k3], 3) } else if r < 0.32 { (5.2, 1.95, 2.2, [232, 233, 231], 4) } else if left && r < 0.52 { (4.6, 1.75, 1.45, if mo { [38, 40, 44] } else { [186, 38, 40] }, 5) } else { (4.6, 1.8, 1.45, col, 1) };
            if !self.sc.is_empty() && [(0.0, 0.0), (0.5, 0.4), (0.5, -0.4), (-0.5, 0.4), (-0.5, -0.4)].iter().any(|(a, b)| self.cut_state(x + dx * a * l - dy * b * wd, y + dy * a * l + dx * b * wd).is_some()) { continue } // no wheel over an opening
            if fine && (k == 1 || k == 5) { self.prism(x, y, dx, dy, l, wd, z + 0.15, z + 0.85 * ve, false, rgb); self.tag(12, k, h); self.prism(x - dx * 0.25, y - dy * 0.25, dx, dy, l * 0.52, wd * 0.88, z + 0.8 * ve, z + ht * ve, false, if k == 5 { if mo { [228, 214, 176] } else { [216, 218, 218] } } else { rgb }); self.tag(12, 9, h) } else { self.prism(x, y, dx, dy, l, wd, z + 0.2, z + ht * ve, false, rgb); self.tag(12, k, h) }
        }
    }
    fn tag(&mut self, unit: u8, cls: u8, h: u32) { let m = self.blds.last_mut().unwrap(); m.unit = unit; m.cls = cls; m.seed = h }
    /// containers, berthed ships and moored boats from the ground module (port_items.npy): one straight solid per record, sizes in real metres
    pub fn gather_port(&mut self, cast: [f64; 4], ve: f64) {
        let w = self.w; let Some(q) = &w.port else { return }; let mut l = vec![]; q.query(grow(cast, 200.0), |i| l.push(i)); let t = &q.it;
        for i in l {
            let (x, y, dx, dy, len, wd) = (t.f(i, "x") as f64, t.f(i, "y") as f64, t.f(i, "dx") as f64, t.f(i, "dy") as f64, t.f(i, "len") as f64, t.f(i, "wid") as f64); let r = 0.5 * (len + wd); if x + r < cast[0] || x - r > cast[2] || y + r < cast[1] || y - r > cast[3] || self.clipped(x, y) || self.cut_state(x, y).is_some() { continue }
            let sea = t.u1(i, "ref") == 1; let zb = if sea { 0.0 } else { self.ground(x, y) as f64 }; let (z0, z1) = (t.f(i, "z0") as f64, t.f(i, "z1") as f64); let kind = t.u1(i, "kind"); let c = t.rgb(i, "rgb"); let seed = t.u4(i, "seed"); let low = if !sea && z0 < 0.3 { 0.6 } else { 0.0 };
            if !sea { self.yard.push([x, y, dx, dy, len * 0.5, wd * 0.5]); if let (Some(o), Some(ov)) = (self.occ.as_mut(), self.occ_v) { let p = |s: f64| [(x + dx * len * 0.5 * s) as f32, (y + dy * len * 0.5 * s) as f32, 0.0]; crate::tile::stroke(&ov, p(-1.0), p(1.0), (wd * 0.5 + 3.0) as f32, |i, _| o.z[i] = o.z[i].max(1.0)) } } if kind == 2 { let s0 = self.pts.len() as u32; let (a, b) = (len * 0.5, wd * 0.5); for (p, o) in [(-a, -b * 0.85), (a * 0.45, -b), (a * 0.82, -b * 0.6), (a, 0.0), (a * 0.82, b * 0.6), (a * 0.45, b), (-a, b * 0.85)] { self.pts.push((x + dx * p - dy * o, y + dy * p + dx * o)) } let r0 = self.rings.len() as u32; self.rings.push((s0, 7, true));
                self.blds.push(Bld { item: 0x0fffffff, r0, nr: 1, zb: zb + z0.max(0.0) * ve, lo: zb + z0 * ve - 0.5, hi: zb + z1 * ve, p0: 0, np: 0, h: z1 as f32, cls: 1, seed, fc: c, rc: c.map(|v| (v as f32 * 0.55 + 206.0 * 0.45) as u8), cx: x, cy: y, ax: dx as f32, ay: dy as f32, hl: a as f32, hw: b as f32, area: (len * wd) as f32, unit: 13, roof: 0, kp: false }); continue }
            self.prism(x, y, dx, dy, len, wd, zb + z0 * ve - low, zb + z1 * ve, false, c); let b = self.blds.last_mut().unwrap(); b.zb = zb + z0 * ve; b.seed = seed; b.h = (z1 - z0) as f32; match kind { 1 => { b.unit = 10; b.cls = 40 } 4 if sea => { b.unit = 13; b.cls = 21 } _ => {} }
        }
    }
    /// ferries on mapped ferry routes, with wakes
    pub fn gather_ships(&mut self, cast: [f64; 4], ve: f64) {
        let w = self.w; let Some(l) = &w.lines else { return }; let wide = [cast[0] - 900.0, cast[1] - 900.0, cast[2] + 900.0, cast[3] + 900.0]; let mut ids = vec![]; l.query(wide, |i| if l.items.u1(i, "cls") == 34 { ids.push(i) }); if ids.is_empty() { return } let sea = w.lc.as_ref().map(|t| t.window([wide[0] - 200.0, wide[1] - 200.0, wide[2] + 200.0, wide[3] + 200.0], 2, 0.0)); /* same answer in every tile */ let mut out = vec![];
        for i in ids {
            let p = l.pts(i); if p.len() < 2 { continue } let key = seed_xy(p[0][0] as f64, p[0][1] as f64, 72); let acc = chain(p.len(), |k| (p[k][0], p[k][1])); let tot = *acc.last().unwrap(); let mut d = 350.0 + 900.0 * rnd(key, 1) as f64; let mut m = 0;
            while d < tot { let h = hash2(key as i32, m, 4); m += 1; let (k, f) = locate(&acc, d); let (u, v) = (p[k - 1], p[k]); let (dx, dy) = ((v[0] - u[0]) as f64, (v[1] - u[1]) as f64); let q = (dx * dx + dy * dy).sqrt().max(0.1); let sg = if h & 1 == 0 { 1.0 } else { -1.0 }; let (ex, ey) = (dx / q * sg, dy / q * sg); let (x, y) = (u[0] as f64 + dx * f - ey * 22.0, u[1] as f64 + dy * f + ex * 22.0); if inb(&wide, x, y) { out.push((x, y, ex, ey, h)) } d += 1500.0 + 1700.0 * f01(hash1(h)) as f64 }
        }
        for (x, y, dx, dy, h) in out {
            let long = if f01(hash1(h ^ 3)) < 0.35 { 44.0 } else { 30.0 }; let wd = long * 0.27; if (0..5).any(|k| { let d = (k as f64 - 3.0) * long * 0.8; [-14.0, 0.0, 14.0].iter().any(|e| sea.as_ref().map_or(false, |s| s.near(x + dx * d - dy * e, y + dy * d + dx * e) != 1.0)) }) || self.clipped(x, y) { continue }
            self.wakes.push(Wake { x, y, dx: dx as f32, dy: dy as f32, len: long as f32, w: wd as f32 }); if !inb(&cast, x, y) { continue }
            let green = f01(hash1(h ^ 8)) < 0.4; let hull = if green { [40, 104, 78] } else { [236, 238, 238] }; let s0 = self.pts.len() as u32; let (a, b) = (long * 0.5, wd * 0.5);
            for (p, q) in [(-a, -b * 0.85), (a * 0.45, -b), (a * 0.82, -b * 0.6), (a, 0.0), (a * 0.82, b * 0.6), (a * 0.45, b), (-a, b * 0.85)] { self.pts.push((x + dx * p - dy * q, y + dy * p + dx * q)) } let r0 = self.rings.len() as u32; self.rings.push((s0, 7, true));
            self.blds.push(Bld { item: 0x0fffffff, r0, nr: 1, zb: 0.0, lo: -0.5, hi: 2.2 * ve, p0: 0, np: 0, h: 2.2, cls: 1, seed: h, fc: hull, rc: [206, 200, 188], cx: x, cy: y, ax: dx as f32, ay: dy as f32, hl: a as f32, hw: b as f32, area: (long * wd) as f32, unit: 13, roof: 0, kp: false });
            for (o, l, k, z0, z1, c) in [(-0.05, long * 0.72, wd * 0.82, 2.2, 4.8, [244, 245, 243]), (-0.04, long * 0.56, wd * 0.72, 4.8, 7.2, [240, 241, 238]), (0.14, long * 0.12, wd * 0.5, 7.2, 9.4, [246, 246, 244]), (-0.16, 2.2, 2.2, 7.2, 10.2, if green { [70, 120, 92] } else { [90, 128, 168] })] { self.prism(x + dx * o * long, y + dy * o * long, dx, dy, l, k, z0 * ve, z1 * ve, false, c); self.tag(13, 2, h) }
        }
    }
}
/// cells of 32 m that a wake can touch
pub struct WakeGrid { x0: f64, y0: f64, w: usize, h: usize, d: Vec<u8> }
impl WakeGrid {
    pub fn new(l: &[Wake]) -> Option<WakeGrid> { if l.is_empty() { return None } let c = 32.0; let box_ = |k: &Wake| { let (dx, dy) = (k.dx as f64, k.dy as f64); let (a0, a1, o) = (-16.0 * k.len as f64, 0.55 * k.len as f64, 4.6 * k.len as f64); [(a0, -o), (a0, o), (a1, -o), (a1, o)].map(|(a, o)| (k.x + a * dx - o * dy, k.y + a * dy + o * dx)) };
        let b = l.iter().flat_map(|k| box_(k)).fold([f64::MAX, f64::MAX, f64::MIN, f64::MIN], |b, p| [b[0].min(p.0), b[1].min(p.1), b[2].max(p.0), b[3].max(p.1)]); let (w, h) = (((b[2] - b[0]) / c) as usize + 1, ((b[3] - b[1]) / c) as usize + 1); if w * h > 4_000_000 { return None } let mut d = vec![0u8; w * h];
        for k in l { let q = box_(k); let r = |f: fn((f64, f64)) -> f64, o: f64, n: usize| { let (lo, hi) = q.iter().fold((f64::MAX, f64::MIN), |m, p| (m.0.min(f(*p)), m.1.max(f(*p)))); (((lo - o) / c).max(0.0) as usize)..(((hi - o) / c) as usize + 1).min(n) };
            for i in r(|p| p.0, b[0], w) { for j in r(|p| p.1, b[1], h) { let (rx, ry) = (b[0] + (i as f64 + 0.5) * c - k.x, b[1] + (j as f64 + 0.5) * c - k.y); let (dx, dy, m) = (k.dx as f64, k.dy as f64, k.len as f64); let a = -(rx * dx + ry * dy); let o = (-rx * dy + ry * dx).abs(); if a > -m * 0.55 - 23.0 && a < m * 16.0 + 23.0 && o < m * 4.6 + 23.0 { d[i * h + j] = 1 } } } }
        Some(WakeGrid { x0: b[0], y0: b[1], w, h, d }) }
    #[inline(always)] pub fn near(&self, x: f64, y: f64) -> bool { let (a, b) = ((x - self.x0) * (1.0 / 32.0), (y - self.y0) * (1.0 / 32.0)); a >= 0.0 && b >= 0.0 && (a as usize) < self.w && (b as usize) < self.h && self.d[a as usize * self.h + b as usize] != 0 }
}
impl<'a> Tile<'a> { #[inline] pub fn foam(&self, x: f64, y: f64) -> f32 { match &self.wakeg { Some(g) if !g.near(x, y) => 0.0, _ => foam(&self.wakes, x, y) } } }
/// foam of moving vessels at a water point: 0..1
pub fn foam(w: &[Wake], x: f64, y: f64) -> f32 {
    let mut m = 0f32;
    for k in w {
        let (rx, ry) = ((x - k.x) as f32, (y - k.y) as f32); let a = -(rx * k.dx + ry * k.dy); if a < -k.len * 0.55 || a > k.len * 16.0 { continue } let o = (-rx * k.dy + ry * k.dx).abs(); if o > k.len * 4.6 { continue }
        let nz = vnoise(x as f32 / 2.6, y as f32 / 2.6, 13); let b = a + k.len * 0.5; let fade = (1.0 - b / (k.len * 16.0)).clamp(0.0, 1.0).powi(2);
        let core = if a > k.len * 0.35 { (1.0 - o / (k.w * 0.42 + 0.03 * b)).clamp(0.0, 1.0) * (0.35 + 0.65 * nz) } else { 0.0 }; let arm = (1.0 - (o - k.w * 0.4 - b * 0.27).abs() / (0.7 + 0.022 * b)).clamp(0.0, 1.0) * (0.3 + 0.7 * nz) * 0.75; m = m.max(core.max(arm) * fade)
    } m
}
/// painted crossing: a along the road, o across it
pub fn stripes(c: &Cross, a: f32, o: f32, hk: bool) -> bool { let hw = c.wid * 0.5; if a.abs() > hw || o.abs() > c.len * 0.5 - 0.25 { return false } let k = c.sub & 15; if k == 3 || k == 5 || (!hk && matches!(k, 2 | 4)) { (o / 1.1).rem_euclid(1.0) < 0.5 } else { k != 1 && a.abs() > hw - 0.22 && (o / 0.9).rem_euclid(1.0) < 0.55 } }
