//! Lighting: sun map with contact-hardening shadows, plan-view sky visibility
use crate::{raster::*, tile::*, util::*}; use std::f32::consts::{FRAC_PI_2, PI};
pub struct SunMap { /* map cells per geometry sample */ fine: f32, pub v: View, pub b: ZBuf, tan_soft: f32, cm: Coarse, lo: Coarse, wide: Coarse, /* reach of `wide` beyond a point, in map cells */ free: f32 }
/// one ring of the horizon search: level of the height pyramid, offsets of the eight samples, and the
/// highest point any of them can reach (a ring that cannot raise the horizon is not read)
struct Step { top: Coarse, lv: usize, k: f32, inv: f32, dx: [f32; 8], dy: [f32; 8] }
pub struct Plan { pub v: View, mips: Vec<(usize, usize, Vec<f32>)>, dirs: Vec<([f32; 8], [f32; 8])>, steps: Vec<Step>, cm: Coarse }
/// block maxima, dilated: cheap proof that nothing nearby is higher than a point
struct Coarse { k: usize, w: usize, h: usize, d: Vec<f32> }
impl Coarse {
    fn new(nx: usize, ny: usize, z: &[f32], k: usize, r: i64) -> Coarse { Self::of(nx, ny, z, k, r, f32::MIN, |a, b| if a > b { a } else { b }) }
    fn of(nx: usize, ny: usize, z: &[f32], k: usize, r: i64, e: f32, m: impl Fn(f32, f32) -> f32 + Copy) -> Coarse {
        let (w, h) = ((nx >> k) + 1, (ny >> k) + 1); let mut a = vec![e; w * h]; let n = 1usize << k; let mut t = vec![e; ny]; let mut i = 0; while i < nx { let i1 = (i + n).min(nx); t.fill(e); for i in i..i1 { for (t, &q) in t.iter_mut().zip(&z[i * ny..(i + 1) * ny]) { *t = m(*t, q) } } for (c, q) in t.chunks(n).zip(&mut a[(i >> k) * h..]) { *q = c.iter().fold(e, |a, &b| m(a, b)) } i = i1 }
        let mut b = vec![e; w * h]; for i in 0..w as i64 { let o = &mut b[i as usize * h..(i as usize + 1) * h]; for p in (i - r).max(0)..=(i + r).min(w as i64 - 1) { for (o, &q) in o.iter_mut().zip(&a[p as usize * h..(p as usize + 1) * h]) { *o = m(*o, q) } } }
        let mut d = b.clone(); let r = r as usize; for (o, q) in d.chunks_exact_mut(h).zip(b.chunks_exact(h)) { for s in 1..=r.min(h - 1) { for (o, &q) in o[..h - s].iter_mut().zip(&q[s..]) { *o = m(*o, q) } for (o, &q) in o[s..].iter_mut().zip(q) { *o = m(*o, q) } } } Coarse { k, w, h, d }
    }
    /// the same as `new` for blocks of 1 << k, from undilated blocks of 4
    fn from(c: &Coarse, nx: usize, ny: usize, k: usize, r: i64) -> Coarse { let (w, h) = ((nx >> k) + 1, (ny >> k) + 1); let s = k - 2; let mut q = Self::of(c.w, c.h, &c.d, s, r, f32::MIN, |a, b| if a > b { a } else { b }); if q.w != w || q.h != h { let mut d = vec![f32::MAX; w * h]; for i in 0..w { for j in 0..h { d[i * h + j] = q.d[i.min(q.w - 1) * q.h + j.min(q.h - 1)] } } q = Coarse { k, w, h, d } } q.k = k; q }
    #[inline(always)] fn at(&self, x: f32, y: f32) -> f32 { let i = (x.max(0.0) as usize >> self.k).min(self.w - 1); let j = (y.max(0.0) as usize >> self.k).min(self.h - 1); self.d[i * self.h + j] }
}
const DISC: [(f32, f32); 12] = [(-0.326, -0.406), (-0.840, -0.074), (-0.696, 0.457), (-0.203, 0.621), (0.962, -0.195), (0.473, -0.480), (0.519, 0.767), (0.185, -0.893), (0.507, 0.064), (0.896, 0.412), (-0.322, -0.933), (-0.792, -0.598)];
/// the disc as columns; first eight and the centre, then all twelve
const DX: [f32; 16] = { let mut a = [0.0; 16]; let mut k = 0; while k < 8 { a[k] = DISC[k].0; k += 1 } a };
const DY: [f32; 16] = { let mut a = [0.0; 16]; let mut k = 0; while k < 8 { a[k] = DISC[k].1; k += 1 } a };
const EX: [f32; 16] = { let mut a = [0.0; 16]; let mut k = 0; while k < 12 { a[k] = DISC[k].0; k += 1 } a };
const EY: [f32; 16] = { let mut a = [0.0; 16]; let mut k = 0; while k < 12 { a[k] = DISC[k].1; k += 1 } a };
/// sine and cosine of a fraction of a full turn, in 1/1024 steps
#[inline(always)] fn turn(f: f32) -> (f32, f32) { static L: std::sync::OnceLock<Vec<(f32, f32)>> = std::sync::OnceLock::new(); L.get_or_init(|| (0..1024).map(|i| (i as f32 / 1024.0 * 2.0 * PI).sin_cos()).collect())[((f * 1024.0 + 0.5) as i32 & 1023) as usize] }
impl SunMap {
    /// b = u,v box in the sun projection
    pub fn build(t: &mut Tile, b: [f64; 4], ds: f64) -> SunMap { let v = View::cover(t.w.sunp, ds, b[0], b[1], b[2], b[3], 16); let mut z = ZBuf::new(v.nx, v.ny); t.draw(&v, &mut z, false, true); let fine = (t.gds / ds).max(1.0) as f32; let r = (4.0 * fine).ceil() as i64; let cm = Coarse::new(v.nx, v.ny, &z.z, 2, r); let lo = Coarse::of(v.nx, v.ny, &z.z, 2, r, f32::MAX, |a, b| if a < b { a } else { b }); let wide = Coarse::new(v.nx, v.ny, &z.z, 4, r / 16 + 2); SunMap { fine, v, cm, lo, wide, free: 15.0, b: z, tan_soft: (t.w.cfg.sun.soft_deg.to_radians().tan() / t.w.cfg.sun.alt.to_radians().sin()) as f32 } }
    #[inline(always)] fn at(&self, x: f32, y: f32) -> f32 { let i = (x as i32).clamp(0, self.b.nx as i32 - 1) as usize; let j = (y as i32).clamp(0, self.b.ny as i32 - 1) as usize; unsafe { *self.b.z.get_unchecked(i * self.b.ny + j) } }
    /// eight taps on the disc and the centre: how many are above `t`, and their summed height over z
    #[inline(always)] fn higher(&self, sx: f32, sy: f32, s: f32, c: f32, t: f32, z: f32) -> (u32, f32) {
        #[cfg(target_feature = "avx512f")] unsafe { use std::arch::x86_64::*; let q = self.taps(sx, sy, s, c, &DX, &DY); let m = _mm512_mask_cmp_ps_mask::<_CMP_GT_OQ>(0x1ff, q, _mm512_set1_ps(t)); (m.count_ones(), _mm512_mask_reduce_add_ps(m, _mm512_sub_ps(q, _mm512_set1_ps(z)))) }
        #[cfg(not(target_feature = "avx512f"))] { let (mut n, mut sum) = (0, 0.0); for k in 0..9 { let (a, b) = (DX[k], DY[k]); let q = self.at(sx + a * c - b * s, sy + a * s + b * c); if q > t { n += 1; sum += q - z } } (n, sum) }
    }
    /// of twelve taps on the disc, those not above `t`
    #[inline(always)] fn open(&self, sx: f32, sy: f32, s: f32, c: f32, t: f32) -> u32 {
        #[cfg(target_feature = "avx512f")] unsafe { use std::arch::x86_64::*; _mm512_mask_cmp_ps_mask::<_CMP_LE_OQ>(0xfff, self.taps(sx, sy, s, c, &EX, &EY), _mm512_set1_ps(t)).count_ones() }
        #[cfg(not(target_feature = "avx512f"))] { (0..12).filter(|&k| self.at(sx + EX[k] * c - EY[k] * s, sy + EX[k] * s + EY[k] * c) <= t).count() as u32 }
    }
    #[cfg(target_feature = "avx512f")] #[inline(always)] unsafe fn taps(&self, sx: f32, sy: f32, s: f32, c: f32, dx: &[f32; 16], dy: &[f32; 16]) -> std::arch::x86_64::__m512 { use std::arch::x86_64::*; let (a, b) = (_mm512_loadu_ps(dx.as_ptr()), _mm512_loadu_ps(dy.as_ptr())); let (s, c) = (_mm512_set1_ps(s), _mm512_set1_ps(c));
        let x = _mm512_add_ps(_mm512_set1_ps(sx), _mm512_fmsub_ps(a, c, _mm512_mul_ps(b, s))); let y = _mm512_add_ps(_mm512_set1_ps(sy), _mm512_fmadd_ps(a, s, _mm512_mul_ps(b, c))); let o = _mm512_setzero_si512(); let i = _mm512_min_epi32(_mm512_max_epi32(_mm512_cvttps_epi32(x), o), _mm512_set1_epi32(self.b.nx as i32 - 1)); let j = _mm512_min_epi32(_mm512_max_epi32(_mm512_cvttps_epi32(y), o), _mm512_set1_epi32(self.b.ny as i32 - 1));
        _mm512_i32gather_ps::<4>(_mm512_add_epi32(_mm512_mullo_epi32(i, _mm512_set1_epi32(self.b.ny as i32)), j), self.b.z.as_ptr()) }
    /// nothing near these points is higher than they are: all fully lit. `m` = largest distance from the first one in m
    pub fn clear(&self, x: f64, y: f64, zmin: f32, zmax: f32, m: f32) -> bool { let ds = self.v.ds as f32; if (m + (zmax - zmin)) / ds > self.free { return false } let (u, g) = self.v.p.ug(x, y); let (sx, sy) = (self.v.sx(u) as f32, self.v.sy(self.v.p.v(g, zmin as f64)) as f32); self.wide.at(sx, sy) <= zmin + ds * 0.9 }
    /// 0 = in shadow, 1 = lit; `rot` in 0..1 varies the tap pattern between subsamples
    pub fn lit(&self, x: f64, y: f64, z: f64, rot: f32, noise: impl Fn() -> f32) -> f32 {
        let (u, g) = self.v.p.ug(x, y); let (sx, sy) = (self.v.sx(u) as f32, self.v.sy(self.v.p.v(g, z)) as f32); let z = z as f32; let ds = self.v.ds as f32; let bias = ds * 0.9; if self.cm.at(sx, sy) <= z + bias { return 1.0 } if self.lo.at(sx, sy) > z + bias * (0.7 + 5.6 * self.fine) { return 0.0 } let (s, c) = turn(rot);
        let rs = (60.0 * self.tan_soft / ds).clamp(1.5, 14.0 * self.fine); let (n, sum) = self.higher(sx, sy, s * rs, c * rs, z + bias, z);
        if n == 0 { return 1.0 } let r = (sum / n as f32 * self.tan_soft / ds).clamp(0.7, 16.0 * self.fine); let sl = bias * (0.6 + 0.35 * r); let (s, c) = { let q = ((r / self.fine - 3.0) / 8.0).clamp(0.0, 1.0); if q > 0.0 { turn(rot + noise() * q) } else { (s, c) } }; self.open(sx, sy, s * r, c * r, z + sl) as f32 * (1.0 / 12.0)
    }
}
impl Plan {
    pub fn build(t: &mut Tile, b: [f64; 4], ds: f64) -> Plan { let p = Proj { sp: 1.0, cp: 0.0, ..t.w.proj }; let v = View::cover(p, ds, b[0], b[1], b[2], b[3], 256); let mut z = ZBuf::new(v.nx, v.ny); t.draw(&v, &mut z, false, true); for q in z.z.iter_mut() { if *q <= EMPTY { *q = -200.0 } }
        let reach = (t.w.cfg.look.ao_px as f64 * t.pm / ds) as i64; let cm = Coarse::new(v.nx, v.ny, &z.z, 5, reach / 32 + 1); let mut mips = vec![(v.nx, v.ny, z.z)]; while mips.len() < 8 { let (w, h, d) = mips.last().unwrap(); let (nw, nh) = (w / 2, h / 2); if nw < 2 || nh < 2 { break } let mut o = vec![0f32; nw * nh]; for i in 0..nw { for j in 0..nh { let a = d[2 * i * h + 2 * j]; let b = d[2 * i * h + 2 * j + 1]; let c = d[(2 * i + 1) * h + 2 * j]; let e = d[(2 * i + 1) * h + 2 * j + 1]; let av = 0.25 * (a + b + c + e); o[i * nh + j] = av + 0.35 * (a.max(b).max(c).max(e) - av) } } mips.push((nw, nh, o)) }
        let ns = 1; let dirs = (0..ns).map(|s| { let mut c = [0f32; 8]; let mut n = [0f32; 8]; for q in 0..8 { let a = 2.0 * PI * (q as f32 + (s as f32 + 0.5) / ns as f32) / 8.0; c[q] = a.cos(); n[q] = a.sin() } (c, n) }).collect::<Vec<([f32; 8], [f32; 8])>>();
        let (f, last, reach) = (v.ds as f32, mips.len() - 1, t.w.cfg.look.ao_px * t.pm as f32); let cells = Coarse::new(mips[0].0, mips[0].1, &mips[0].2, 2, 0); let mut steps = vec![]; let mut r = 1.0f32; let mut l = 0f32; while r * f < reach { let lv = (l as usize).min(last); let d: &([f32; 8], [f32; 8]) = &dirs[0]; let k = ((r * 0.5).log2().floor() as usize).max(2); let top = Coarse::from(&cells, mips[0].0, mips[0].1, k, ((r + 1.5 * (1u32 << lv) as f32 + 1.0) / (1u32 << k) as f32).ceil() as i64); steps.push(Step { top, lv, k: 1.0 / (1u32 << lv) as f32, inv: 1.0 / (r * f), dx: d.0.map(|a| a * r), dy: d.1.map(|a| a * r) }); r *= 1.62; if r > 2.4 { l += 0.696 } }
        Plan { v, mips, dirs, steps, cm } }
    /// highest slope (rise over distance) in eight azimuths
    /// `low`: slopes up to this one make no visible difference on this surface
    pub fn horizon(&self, u: f64, g: f64, z: f32, low: f32) -> [f32; 8] {
        let (px, py) = (self.v.sx(u) as f32, self.v.sy(g) as f32); let (qx, qy) = (px, py); let mut t = [-0.05f32; 8]; if self.cm.at(px, py) <= z + 0.3 { return t }
        #[cfg(target_feature = "avx512f")] unsafe {
            use std::arch::x86_64::*; let s = |v: f32| _mm256_set1_ps(v); let (px, py, zz, half, zero) = (s(px), s(py), s(z), s(0.5), _mm256_setzero_ps()); let mut hi = s(-0.05); let mut lim = low;
            for q in &self.steps { if (q.top.at(qx, qy) - z) * q.inv <= lim { continue } let (w, h, m) = &self.mips[q.lv]; let k = s(q.k); let hh = _mm256_set1_epi32(*h as i32);
                let at = |p: __m256, d: &[f32; 8], n: usize| { let f = _mm256_sub_ps(_mm256_mul_ps(_mm256_add_ps(p, _mm256_loadu_ps(d.as_ptr())), k), half); _mm256_min_ps(_mm256_max_ps(f, zero), s(n as f32 - 1.01)) };
                let (fx, fy) = (at(px, &q.dx, *w), at(py, &q.dy, *h)); let (ix, iy) = (_mm256_cvttps_epi32(fx), _mm256_cvttps_epi32(fy)); let (fu, fv) = (_mm256_sub_ps(fx, _mm256_cvtepi32_ps(ix)), _mm256_sub_ps(fy, _mm256_cvtepi32_ps(iy)));
                let id = _mm256_add_epi32(_mm256_mullo_epi32(ix, hh), iy); let row = |id: __m256i| { let v = _mm512_i32gather_epi64::<4>(id, m.as_ptr() as *const _); let a = _mm256_castsi256_ps(_mm512_cvtepi64_epi32(v)); let b = _mm256_castsi256_ps(_mm512_cvtepi64_epi32(_mm512_srli_epi64::<32>(v))); _mm256_add_ps(a, _mm256_mul_ps(_mm256_sub_ps(b, a), fv)) };
                let (p, n) = (row(id), row(_mm256_add_epi32(id, hh))); hi = _mm256_max_ps(_mm256_mul_ps(_mm256_sub_ps(_mm256_add_ps(p, _mm256_mul_ps(_mm256_sub_ps(n, p), fu)), zz), s(q.inv)), hi); let a = _mm_min_ps(_mm256_castps256_ps128(hi), _mm256_extractf128_ps::<1>(hi)); let a = _mm_min_ps(a, _mm_movehl_ps(a, a)); lim = low.max(_mm_cvtss_f32(_mm_min_ss(a, _mm_shuffle_ps::<1>(a, a)))) }
            _mm256_storeu_ps(t.as_mut_ptr(), hi); return t
        }
        #[cfg(not(target_feature = "avx512f"))] { for q in &self.steps { if (q.top.at(qx, qy) - z) * q.inv <= t.iter().fold(f32::MAX, |a, &b| a.min(b)).max(low) { continue } let (w, h, m) = &self.mips[q.lv]; let (mx, my) = (*w as f32 - 1.01, *h as f32 - 1.01); for a in 0..8 { let fx = ((px + q.dx[a]) * q.k - 0.5).max(0.0).min(mx); let fy = ((py + q.dy[a]) * q.k - 0.5).max(0.0).min(my); let (ix, iy) = (fx as usize, fy as usize); let (fu, fv) = (fx - ix as f32, fy - iy as f32); let i = ix * h + iy;
            let p = m[i] + (m[i + 1] - m[i]) * fv; let n = m[i + h] + (m[i + h + 1] - m[i + h]) * fv; let y = (p + (n - p) * fu - z) * q.inv; if y > t[a] { t[a] = y } } } t }
    }
    /// cosine-weighted sky visibility for a point with normal n (u,g,Z components)
    pub fn open(&self, t: &[f32; 8], n: V3) -> f32 {
        let d = &self.dirs[0]; if n.2 > 0.995 && t.iter().all(|&q| q <= -0.05) { return 1.0 }
        let nz = n.2; let up = nz > 0.05; let inz = if up { 1.0 / nz } else { 0.0 }; let floor = if up { 0.0 } else { f32::MIN }; let steep = nz < 0.3; let mut v = [0f32; 8];
        for q in 0..8 { let a = n.0 * d.0[q] + n.1 * d.1[q]; let th = t[q].max(-a * inz + floor); let c2 = 1.0 / (1.0 + th * th); let ax = th.abs(); let big = ax > 1.0; let y = if big { 1.0 / ax } else { ax }; let y2 = y * y; let p = y * (0.999866 + y2 * (-0.3302995 + y2 * (0.180141 + y2 * (-0.085133 + 0.0208351 * y2)))); let p = if big { FRAC_PI_2 - p } else { p }; let hz = if th < 0.0 { -p } else { p }; let e = a * (0.5 * (FRAC_PI_2 - hz) - 0.5 * th * c2) + nz * c2 * 0.5; v[q] = if a < -0.55 && steep { 0.0 } else { e } }
        let e: f32 = v.iter().sum();
        (e * 0.25).clamp(0.0, 1.15)
    }
}
