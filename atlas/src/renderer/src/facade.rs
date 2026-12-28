//! Building palettes and procedural façades with level of detail tied to the size of a printed pixel
use crate::{tile::Bld, util::*};
const WALLS_RES: [u32; 10] = [0xf1ece2, 0xeee4d5, 0xe8dccd, 0xf4f1ea, 0xe6e0d8, 0xebd9cc, 0xe3e0da, 0xefe6d2, 0xdfe3e2, 0xe6d2c3];
const WALLS_VIL: [u32; 9] = [0xeee9e0, 0xe7ddd0, 0xe2d5c6, 0xefede7, 0xdcd6cd, 0xe7d8c8, 0xdfdfdb, 0xdfcbbd, 0xece4d4];
const WALLS_IND: [u32; 6] = [0xe8e8e4, 0xdedfdd, 0xe9e4d8, 0xd3dadd, 0xe2ddd2, 0xf0efec];
const WALLS_OFF: [u32; 8] = [0x86a6b8, 0x9db6c2, 0x7d9bb0, 0xa9bcc0, 0x8fa9a6, 0xb6c0c2, 0x7391a8, 0xc4cbc9];
const ROOF_GEN: [u32; 8] = [0xdad7cf, 0xcfccc5, 0xe2dfd8, 0xc6c6c2, 0xd8cfc2, 0xd2d6d4, 0xe6e2da, 0xcbc3b7];
const ROOF_VIL: [u32; 9] = [0xd6d0c6, 0xc9c4bb, 0xdcd4c7, 0xcdb9a6, 0xc7a892, 0xd9d9d4, 0xbfbab2, 0xd1c6b8, 0xb9c4c2];
const ROOF_IND: [u32; 14] = [0xdfe3e4, 0xcfd9df, 0xa9bfcc, 0x9ab3c4, 0xe6e6e2, 0xd6d8d6, 0xc3cfd4, 0xe0dccf, 0xb9c8cd, 0xd9dcdc, 0xc9c4ba, 0xd2cfc8, 0xbfc3c4, 0xc7cdc6];
const TILE: [u32; 4] = [0xb98268, 0xa87a66, 0x9c8f86, 0xc08f74];
pub fn pick(p: &[u32], s: u32, k: u32) -> V3 { let r = rnd(s, k); hx(p[((r * p.len() as f32) as usize).min(p.len() - 1)]) }
/// Hong Kong neighbourhoods: muted illustrative wall tints (districts.rs) blended into the general palette
pub fn district(cls: u8, h: f32, sd: u32, cx: f64, cy: f64) -> Option<[u8; 3]> {
    if !(matches!(cls, 0..=3) || cls == 5 && h <= 30.0) || rnd(sd, 41) < 0.18 { return None } let (x, y) = (cx as f32 + (rnd(sd, 42) - 0.5) * 130.0, cy as f32 + (rnd(sd, 43) - 0.5) * 130.0);
    let mut b = (1f32, None); for q in crate::districts::D { let d = ((x - q.0) / q.2).powi(2) + ((y - q.1) / q.3).powi(2); if d < b.0 { b = (d, Some(&q.4)) } } let p = b.1?; let t = lin(p[((rnd(sd, 44) * 6.0) as usize).min(5)]);
    let g = if cls == 3 || (cls == 0 && h <= 24.0) { pick(&WALLS_VIL, sd, 1) } else { pick(&WALLS_RES, sd, 1) }; let c = g.mix(t, 0.30 + 0.45 * rnd(sd, 45)); Some([enc(c.0), enc(c.1), enc(c.2)].map(|v| (v + 0.5).clamp(1.0, 255.0) as u8))
}
pub fn wall_col(b: &Bld) -> V3 { let s = b.seed; let j = 0.95 + 0.1 * rnd(s, 11); if b.unit > 0 { return lin(b.fc) } if b.fc != [0; 3] { return lin(b.fc) * j } let c = match b.cls { 1 | 2 => pick(&WALLS_RES, s, 1), 3 => pick(&WALLS_VIL, s, 1), 4 => pick(&WALLS_OFF, s, 1), 5 => if rnd(s, 2) < 0.35 { pick(&WALLS_OFF, s, 1) } else { pick(&WALLS_RES, s, 1) }, 6 | 8 | 9 => pick(&WALLS_IND, s, 1), 11 => hx(0xd8b9a0), _ => pick(&WALLS_RES, s, 1) }; c * j }
/// paths on a planted roof in the axes of the building: one winding along it, others across every 46 m, a round place in the middle; distance to the edge of the path
pub fn roof_path(b: &Bld, a: f32, o: f32) -> f32 { /* covered reservoirs and small roofs: grass only */ if b.h < 5.0 || b.area < 400.0 { return 99.0 } let s = rnd(b.seed, 71) * 6.28; let k = 6.28 / (1.25 * b.hl).clamp(60.0, 190.0); let am = (0.34 * b.hw).min(26.0); let w = |a: f32| am * (a * k + s).sin(); let m = (o - w(a)).abs() / (1.0 + (am * k * (a * k + s).cos()).powi(2)).sqrt() - 1.5; let q = a - 8.0 * (o / 11.0 + s).sin(); let c = (q - (q / 46.0).round() * 46.0).abs() * 0.82 - 1.0; m.min(c).min(a.hypot(o - w(0.0)) - (0.16 * b.hw).clamp(3.0, 9.0)) }
pub fn roof_col(b: &Bld) -> V3 { let s = b.seed; let j = 0.93 + 0.14 * rnd(s, 12); if b.unit > 0 { return lin(b.rc) } if b.roof == 5 { return hx(0x9dbc8a) * j } if b.roof == 6 { return hx(0xb6c893) } if b.rc != [0; 3] { return lin(b.rc) * j } let c = match b.cls { 3 => if b.np > 0 { pick(&TILE, s, 4) } else { pick(&ROOF_VIL, s, 4) }, 6 => pick(&ROOF_IND, s, 4), 11 => hx(0xc89a4a), 8..=10 => hx(0xe6e8e8), _ => if b.np > 0 { pick(&TILE, s, 4) } else { pick(&ROOF_GEN, s, 4) } }; c * j }
/// period doubled until ≥ `min` m, plus contrast fade
#[inline] pub fn lod(p: f32, min: f32) -> (f32, f32) { let mut q = p; let mut k = 1.0; while q < min && q < 400.0 { q *= 2.0; k *= 0.80 } (q, f32::max(k, 0.42)) }
/// curtain wall from a base colour. s along wall, h height (m), f* = subsample footprint, p* = printed-pixel footprint
#[allow(clippy::too_many_arguments)]
pub fn curtain(c: V3, sd: u32, s: f32, h: f32, fl: f32, mull: f32, vert: f32, fw: f32, fh: f32, px: f32, py: f32, k: f32) -> (V3, f32) {
    let near = px < 0.9; let (pf, cf) = lod(fl, 2.4 * py); let (pw, cw) = lod(mull, 2.4 * px); let sp = pulse(h, pf, 0.0, if near { 0.28 } else { 0.42 }, fh) * cf; let mu = pulse(s, pw, 0.0, if near { 0.10 } else { 0.40 }, fw) * cw * 0.55; let (sp, mu) = if vert < 0.35 { (sp * 0.35, mu * 1.8) } else { (sp, mu) };
    let gl = c.mix(hx(0x6f8da0), 0.40); let li = c.mix(hx(0xe4e8e8), 0.55); let t = (sp.max(mu) * 0.75 * k).min(0.9); let mut a = gl.mix(li, t); a = a * (0.86 + 0.30 * vnoise(s / 21.0 + 7.0, h / 33.0, sd)); if near { a = a * (0.90 + 0.2 * f01(hash2((s / pw).floor() as i32, (h / pf).floor() as i32, sd))) } (a, 0.85 * (1.0 - t))
}
/// punched windows in a solid wall
#[allow(clippy::too_many_arguments)]
pub fn punched(c: V3, glass: V3, sd: u32, s: f32, h: f32, len: f32, fl: f32, bw: f32, balcony: bool, fw: f32, fh: f32, px: f32, py: f32, k: f32) -> (V3, f32) {
    let (pf, cf) = lod(fl, 2.4 * py); let (pw, cw) = lod(bw, 2.4 * px);
    if px < 0.9 { let i = (s / bw).floor() as i32; let col = f01(hash2(i, 5, sd)); let balc = balcony && col < 0.42; let v = pulse(h, pf, 0.28, 0.80, fh); let sty = (rnd(sd, 31) * 5.0) as u32; let rec = sty == 2 && i.rem_euclid(3 + (sd >> 7 & 1) as i32) == 0; let (wa, wb) = if sty == 1 && col > 0.2 { (0.03, 0.97) } else if rec { (0.14, 0.86) } else if sty == 3 { (0.32, 0.66) } else if balc { (0.08, 0.92) } else if col < 0.75 { (0.24, 0.72) } else { (0.36, 0.60) }; let u = pulse(s, bw, wa, wb, fw); let cell = f01(hash2(i, (h / pf).floor() as i32, sd)); let c = if rec { c * (1.0 - 0.34 * u * k) } else if sty == 4 && (h / pf).floor() as i32 % 2 == 0 { c * 0.93 } else { c }; let mut a = c.mix(glass * (0.7 + 0.7 * cell), u * v * 0.82 * k); if px < 0.55 { a = a * (1.0 - 0.30 * u * pulse(h, pf, 0.72, 0.84, fh)); if balc { a = a * (1.0 - 0.32 * u * pulse(h, pf, 0.80, 0.99, fh)) } else { a = a.mix(c * 1.06, 0.5 * pulse(s, bw, wa - 0.05, wa, fw)) } }
        if balc { a = a.mix(c.mix(hx(0xf4f2ec), 0.6), pulse(h, pf, 0.0, 0.26, fh) * u * 0.8) } else { a = a * (1.0 - 0.10 * pulse(h, pf, 0.0, 0.05, fh)); if cell > 0.62 && u > 0.0 { a = a.mix(hx(0xd8d8d4), pulse(h, pf, 0.08, 0.22, fh) * pulse(s, bw, wa, wa + 0.2, fw) * 0.8) } } (a, u * v * 0.35) }
    else { let v = pulse(h, pf, 0.30, 0.82, fh) * cf; let u = 1.0 - 0.62 * pulse(s, pw, 0.0, 0.36, fw) * if len > 2.2 * pw { cw } else { 0.0 }; let t = v * u * 0.50 * k; (c.mix(glass, t), t * 0.4) }
}
pub fn glass_tone(sd: u32) -> V3 { hx([0x5d7484, 0x687c86, 0x566b7c, 0x6d8288][(rnd(sd, 21) * 4.0) as usize & 3]) }
/// returns albedo and glassiness of a building wall point
#[allow(clippy::too_many_arguments)]
pub fn facade(b: &Bld, s: f32, h: f32, len: f32, top: f32, fw: f32, fh: f32, px: f32, py: f32, k: f32) -> (V3, f32) {
    let c = wall_col(b); let sd = b.seed; if b.unit > 0 || k <= 0.0 { return (c, 0.0) } let glass = glass_tone(sd); let tall = b.h; let near = px < 0.9; let ds = top - h; let mut cls = b.cls; if cls == 0 { cls = if tall > 60.0 { 1 } else if tall > 24.0 { 2 } else { 3 } }
    match cls {
        12 => { let v = pulse(h, 3.6, 0.16, 1.0, fh); let col = pulse(s, 6.0, 0.08, 1.0, fw); let net = rnd(sd, 3) < 0.45 && h < top * 0.8; let mut a = c.mix(hx(0x6d6a64), v * col * 0.85); if net { a = a.mix(hx(0x6f9c84), 0.75 * v.max(0.6)) } (a, 0.0) }
        4 => { let (mut a, mut g) = curtain(c, sd, s, h, 4.0, if rnd(sd, 5) < 0.5 { 3.0 } else { 4.5 }, rnd(sd, 6), fw, fh, px, py, k); if ds < 4.5 && tall > 40.0 { a = a.mix(c.mix(hx(0xe4e8e8), 0.55), 0.5); g *= 0.5 } if h < 7.0 { a = a.mix(hx(0x55606a), 0.35) } (a, g) }
        5 if tall > 30.0 => curtain(c, sd, s, h, 4.0, 4.5, rnd(sd, 6), fw, fh, px, py, k),
        6 | 8 | 9 | 10 => { let fl = if tall > 16.0 { 5.0 } else { 6.0 }; let (pf, cf) = lod(fl, 2.4 * py); let rib = pulse(h, pf, 0.42, 0.74, fh) * cf; let (pw, _) = lod(6.0, 2.4 * px); let col = pulse(s, pw, 0.0, if near { 0.08 } else { 0.2 }, fw); let t = rib * (1.0 - 0.8 * col) * 0.55 * k; let mut a = c.mix(glass, t); let mut g = t * 0.6;
            if near && h < 4.0 { a = a.mix(pick(&[0x6f8796, 0x8b8f90, 0x587089, 0x99a29f], sd, 9), 0.85 * pulse(s, 12.0, 0.25, 0.65, fw) * k) } if near && ds < 0.7 { a = c * 1.05; g = 0.0 } (a, g) }
        _ => { let vil = cls == 3; let fl = if vil { 3.3 } else { 2.85 + 0.35 * rnd(sd, 32) }; let bay = if vil { 3.2 + 0.9 * rnd(sd, 7) } else { 2.7 + 2.3 * rnd(sd, 7) }; let bw = len / (len / bay).round().max(1.0); let (mut a, mut g) = punched(c, glass, sd, s, h, len, fl, bw, !vil, fw, fh, px, py, k);
            if near { if rnd(sd, 8) < 0.4 && !vil { let acc = pick(&[0xc98d6e, 0xb9a07f, 0x9fb0b4, 0xcfa98e], sd, 9); let e = pulse(s, len, 0.0, 0.10, fw) + pulse(s, len, 0.90, 0.9999, fw); a = a.mix(acc, e.min(1.0) * 0.6 * (1.0 - (g / 0.35).min(1.0))) } if h < fl * 1.2 { a = a.mix(pick(&[0x7a7470, 0x8f6f5c, 0x6c7d86, 0x9a8a72], sd, 10), 0.55 * pulse(s, bw, 0.08, 0.92, fw)) } if ds < 1.0 { a = c * 1.04; g = 0.0 } } (a, g) }
    }
}
/// side and end faces of trains (unit 11), road vehicles (12) and vessels (13)
pub fn vehicle(b: &Bld, s: f32, h: f32, len: f32, end: bool, pm: f32) -> (V3, f32) {
    let c = lin(b.fc); let dark = hx(0x3a454d); let band = |a: f32, z: f32| smooth(a - 0.25 * pm, a + 0.25 * pm, h) * (1.0 - smooth(z - 0.25 * pm, z + 0.25 * pm, h));
    match b.unit {
        11 => { let tram = b.cls == 3 && b.seed & 4 != 0; let body = if tram { c } else { hx(0xe3e6e7) }; let mut a = body; if tram { let w = pulse(s, 1.15, 0.12, 0.92, 0.5 * pm); let t = (band(1.2, 2.1) + band(3.05, 3.95)) * w; a = a.mix(dark, t * 0.9); return (a, t * 0.5) }
            if end { let lead = b.seed & 3 != 0; a = a.mix(c, band(0.7, 1.4)); let t = band(1.6, 3.0); return (a.mix(dark, if lead { t } else { t * 0.4 }), t * 0.5) }
            a = a.mix(c, (band(0.62, 1.15) + 0.8 * band(3.0, 3.25)).min(1.0)); let n = if b.cls == 1 { 2.0 } else { 5.0 }; let door = pulse(s, len / n, 0.38, 0.62, 0.5 * pm); let win = band(1.65, 2.75) * (1.0 - 0.25 * pulse(s, len / n * 0.5, 0.0, 0.12, 0.5 * pm)); a = a.mix(dark, win * 0.88); if b.cls != 1 { a = a.mix(c.mix(hx(0xe3e6e7), 0.35), door * band(0.6, 2.9) * 0.45) } (a * (1.0 - 0.6 * (1.0 - smooth(0.25, 0.6, h))), win * 0.5) }
        12 => match b.cls { 2 => { let t = (band(0.9, 1.9) + if b.h > 3.8 { band(2.6, 3.6) } else { 0.0 }) * 0.9; (c.mix(dark, t), t * 0.5) } 9 => (dark.mix(c, 0.12), 0.5), 3 => (if s < 0.0 { dark } else { c }, 0.0), _ => { let t = band(0.75, 1.3) * 0.8; (c.mix(dark, if b.h < 1.0 { 0.0 } else { t }), t * 0.4) } },
        _ => { if b.cls == 1 { return (c.mix(hx(0x7a3b34), 1.0 - smooth(0.0, 0.5, h)), 0.0) } let t = pulse(h, 2.5, 0.32, 0.72, (0.87 * pm).max(0.2)) * pulse(s, 1.8, 0.1, 0.85, 0.5 * pm); (c.mix(dark, t * 0.8), t * 0.5) }
    }
}
/// tops of the same objects; a along, o across the centre line
pub fn vehicle_top(b: &Bld, a: f32, o: f32, pm: f32) -> V3 {
    let c = lin(b.rc); let dark = hx(0x465058);
    match b.unit { 11 => { let k = lin(b.fc); let e = b.hw - o.abs(); if b.cls == 3 && b.seed & 4 != 0 { return hx(0xd9d8d0).mix(k, 0.25) } let mut q = c.mix(k, 0.10); if e < 0.45f32.max(0.35 * pm) { q = q.mix(k, 0.75) } else if pm < 0.9 && o.abs() < 0.85 && (a.abs() - b.hl * 0.5).abs() < 1.6 { q = hx(0xa9b0b4) } q }
        12 if b.cls == 1 || b.cls == 5 => { if b.h > 1.0 { if (0.35..1.0).contains(&a) || (-1.9..-1.5).contains(&a) { dark } else { c } } else { c } } 12 if b.cls == 9 => if a.abs() > b.hl - 0.32 { dark } else { c }, 12 if b.cls == 2 && pm < 0.8 => c.mix(hx(0xf2f2ee), if (a - 2.0).abs() < 1.2 && o.abs() < 0.7 { 0.8 } else { 0.35 }), 12 if b.cls == 3 => if a > b.hl - 2.0 { c * 0.75 } else { c }, _ => c }
}
const BOX: [u32; 10] = [0xb0604a, 0x4a748f, 0x6a8a74, 0xc6ab66, 0xd8d5ce, 0x8a5a58, 0x4f7590, 0x7fa0b0, 0xaab2b4, 0xc3c6c4];
fn box_col(sd: u32, k: i32) -> V3 { pick(&BOX, hash2(k, 77, sd), 1) }
/// one stack of containers, one box long and wide: a colour per tier, thin joints, corrugated sides
pub fn box_top(b: &Bld, a: f32, o: f32, pm: f32) -> V3 { let v = box_col(b.seed, ((b.h / 2.59).round() as i32 - 1).max(0)); if pm < 0.6 && (b.hl - a.abs()).min(b.hw - o.abs()) < 0.14 { v * 0.72 } else { v * 0.96 } }
pub fn box_side(b: &Bld, s: f32, h: f32, len: f32, pm: f32) -> V3 { let k = (h / 2.59).floor().clamp(0.0, 12.0); let v = box_col(b.seed, k as i32); let e = h - k * 2.59; let j = if pm < 0.9 { pulse(h, 2.59, 0.0, 0.10f32.max(0.35 * pm / 2.59).min(0.3), 0.87 * pm) } else { 0.0 }; let _ = (s, len, e); v * (1.0 - 0.38 * j) }
/// stacked containers: colour per box, thin joints
pub fn container(sd: u32, a: f32, c: f32, pm: f32) -> V3 { let (i, j) = ((a / 12.6).floor(), (c / 2.55).floor()); let v = pick(&[0xb0604a, 0x4a748f, 0x6a8a74, 0xc6ab66, 0xd8d5ce, 0x8a5a58, 0x4f7590, 0x7fa0b0, 0xaab2b4, 0xc3c6c4], hash2(i as i32, j as i32, sd), 1); if pm < 0.6 { let e = (a / 12.6 - i).min(1.0 - a / 12.6 + i) * 12.6; let f = (c / 2.55 - j).min(1.0 - c / 2.55 + j) * 2.55; if e.min(f) < 0.12 { return v * 0.6 } } v }
