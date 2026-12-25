//! Lighting: sun map with contact-hardening shadows, plan-view sky visibility
use crate::{raster::*, tile::*, util::*}; use std::f32::consts::{FRAC_PI_2, PI};
pub struct SunMap { /* map cells per geometry sample */ fine: f32, pub v: View, pub b: ZBuf, tan_soft: f32, cm: Coarse, lo: Coarse }
pub struct Plan { pub v: View, mips: Vec<(usize, usize, Vec<f32>)>, dirs: Vec<([f32; 8], [f32; 8])>, cm: Coarse }
/// block maxima, dilated: cheap proof that nothing nearby is higher than a point
struct Coarse { k: usize, w: usize, h: usize, d: Vec<f32> }
impl Coarse {
    fn new(nx: usize, ny: usize, z: &[f32], k: usize, r: i64) -> Coarse { Self::of(nx, ny, z, k, r, f32::MIN, |a, b| if a > b { a } else { b }) }
    fn of(nx: usize, ny: usize, z: &[f32], k: usize, r: i64, e: f32, m: impl Fn(f32, f32) -> f32 + Copy) -> Coarse {
        let (w, h) = ((nx >> k) + 1, (ny >> k) + 1); let mut a = vec![e; w * h]; let n = 1usize << k; let mut t = vec![e; ny]; let mut i = 0; while i < nx { let i1 = (i + n).min(nx); t.fill(e); for i in i..i1 { for (t, &q) in t.iter_mut().zip(&z[i * ny..(i + 1) * ny]) { *t = m(*t, q) } } for (c, q) in t.chunks(n).zip(&mut a[(i >> k) * h..]) { *q = c.iter().fold(e, |a, &b| m(a, b)) } i = i1 }
        let mut b = vec![e; w * h]; for i in 0..w as i64 { let o = &mut b[i as usize * h..(i as usize + 1) * h]; for p in (i - r).max(0)..=(i + r).min(w as i64 - 1) { for (o, &q) in o.iter_mut().zip(&a[p as usize * h..(p as usize + 1) * h]) { *o = m(*o, q) } } }
        let mut d = b.clone(); let r = r as usize; for (o, q) in d.chunks_exact_mut(h).zip(b.chunks_exact(h)) { for s in 1..=r.min(h - 1) { for (o, &q) in o[..h - s].iter_mut().zip(&q[s..]) { *o = m(*o, q) } for (o, &q) in o[s..].iter_mut().zip(q) { *o = m(*o, q) } } } Coarse { k, w, h, d }
    }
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
    pub fn build(t: &mut Tile, b: [f64; 4], ds: f64) -> SunMap { let v = View::cover(t.w.sunp, ds, b[0], b[1], b[2], b[3], 16); let mut z = ZBuf::new(v.nx, v.ny); t.draw(&v, &mut z, false, true); let fine = (t.gds / ds).max(1.0) as f32; let r = (4.0 * fine).ceil() as i64; let cm = Coarse::new(v.nx, v.ny, &z.z, 2, r); let lo = Coarse::of(v.nx, v.ny, &z.z, 2, r, f32::MAX, |a, b| if a < b { a } else { b }); SunMap { fine, v, cm, lo, b: z, tan_soft: (t.w.cfg.sun.soft_deg.to_radians().tan() / t.w.cfg.sun.alt.to_radians().sin()) as f32 } }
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
        let ns = 1; let dirs = (0..ns).map(|s| { let mut c = [0f32; 8]; let mut n = [0f32; 8]; for q in 0..8 { let a = 2.0 * PI * (q as f32 + (s as f32 + 0.5) / ns as f32) / 8.0; c[q] = a.cos(); n[q] = a.sin() } (c, n) }).collect(); Plan { v, mips, dirs, cm } }
    /// highest slope (rise over distance) in eight azimuths
    pub fn horizon(&self, u: f64, g: f64, z: f32, reach: f32) -> [f32; 8] {
        let (px, py) = (self.v.sx(u) as f32, self.v.sy(g) as f32); let ds = self.v.ds as f32; let mut t = [-0.05f32; 8]; if self.cm.at(px, py) <= z + 0.3 { return t } let d = &self.dirs[0]; let mut r = 1.0f32; let mut l = 0f32; let last = self.mips.len() - 1;
        while r * ds < reach { let lv = (l as usize).min(last); let (w, h, m) = &self.mips[lv]; let k = 1.0 / (1u32 << lv) as f32; let (mx, my) = (*w as f32 - 1.01, *h as f32 - 1.01); let hh = *h as i32; let inv = 1.0 / (r * ds); let (mut ix, mut iy, mut fu, mut fv) = ([0i32; 8], [0i32; 8], [0f32; 8], [0f32; 8]);
            for q in 0..8 { let fx = ((px + d.0[q] * r) * k - 0.5).max(0.0).min(mx); let fy = ((py + d.1[q] * r) * k - 0.5).max(0.0).min(my); ix[q] = fx as i32; iy[q] = fy as i32; fu[q] = fx - ix[q] as f32; fv[q] = fy - iy[q] as f32; }
            let mut id = [0i32; 8]; for q in 0..8 { id[q] = ix[q] * hh + iy[q] } let mut id2 = [0i32; 8]; for q in 0..8 { id2[q] = id[q] + hh } let (a, b, c, e) = unsafe { (gather(m, 0, &id), gather(m, 1, &id), gather(m, 0, &id2), gather(m, 1, &id2)) };
            for q in 0..8 { let p = a[q] + (b[q] - a[q]) * fv[q]; let s = c[q] + (e[q] - c[q]) * fv[q]; let y = (p + (s - p) * fu[q] - z) * inv; t[q] = if y > t[q] { y } else { t[q] } } r *= 1.62; if r > 2.4 { l += 0.696 } }
        t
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
#[inline(always)]
unsafe fn gather(m: &[f32], o: usize, i: &[i32; 8]) -> [f32; 8] {
    #[cfg(target_feature = "avx2")] { use std::arch::x86_64::*; let v = _mm256_i32gather_ps::<4>(m.as_ptr().add(o), _mm256_loadu_si256(i.as_ptr() as *const _)); let mut r = [0f32; 8]; _mm256_storeu_ps(r.as_mut_ptr(), v); r }
    #[cfg(not(target_feature = "avx2"))] { let mut r = [0f32; 8]; for q in 0..8 { r[q] = *m.get_unchecked(o + i[q] as usize) } r }
}
