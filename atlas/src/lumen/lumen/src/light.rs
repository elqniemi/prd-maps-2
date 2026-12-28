//! emitters and the stochastic light tree
use crate::{bvh::Bb, math::*}; use std::arch::x86_64::*;
/// kind 0 cut-off street lamp, 1 floodlight, 2 all-round, 3 quad (one side), 4 quad (both sides), 5 triangle
#[derive(Clone, Copy, Default)] pub struct Light { pub p: V3, pub e: V3, pub a: V3, pub b: V3, pub n: V3, pub kind: u32, pub r: f32, pub id: u32 }
impl Light {
    fn bb(&self) -> Bb { let mut b = Bb::E; if self.kind <= 2 { b.pt(self.p); return b } if self.kind == 5 { b.pt(self.p); b.pt(self.p + self.a); b.pt(self.p + self.b); return b } for (i, j) in [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)] { b.pt(self.p + self.a * i + self.b * j) } b }
    fn pw(&self) -> f32 { let l = self.e.lum(); match self.kind { 0 => l * PI, 1 if self.a.x > 0.0 => l * self.a.y * (self.a.z + 6.0) * 0.6, 1 => l * 2.0, 2 => l * 4.0 * PI, 3 => l * PI * 4.0 * self.a.cross(self.b).len(), 4 => l * PI * 8.0 * self.a.cross(self.b).len(), _ => l * PI * 0.5 * self.a.cross(self.b).len() } }
    /// luminous intensity of a point source towards w (leaving the lamp)
    /// asymmetric floodlight in front of a wall (a = distance, height, width in metres): e is the illuminance on the wall just above the lamp,
    /// falling smoothly to 0.10 of it at the top; the intensity needed for that follows from the distance and the angle on the wall
    fn wall(&self, w: V3) -> f32 { let nh = v3(self.n.x, self.n.y, 0.0).norm(); let c = w.dot(nh); let (d, hh, ww) = (self.a.x, self.a.y, self.a.z); let stray = (d * d).min(144.0) * 0.004; if c < 1e-3 { return stray } let k = d / c; let h = w.z * k; let y = (w.x * -nh.y + w.y * nh.x).abs() * k; let f = (h / hh).max(0.0); let s = smooth(-3.0, 1.0, h) * smooth(1.10, 0.96, f) * smooth(ww * 0.5 + 6.0, ww * 0.5 + 1.0, y); (1.0 - 0.90 * f.min(1.0).powf(0.60)) * s * d * d / (c * c * c) + stray }
    pub fn inten(&self, w: V3) -> V3 { match self.kind { 0 => { let c = -w.z; let c0 = c.max(0.0); self.e * (c0 * (1.0 + 1.2 * (1.0 - c0 * c0)) / 1.6 + 0.045 * smooth(-0.45, 0.02, c)) } 1 if self.a.x > 0.0 => self.e * self.wall(w), 1 => { let c = w.dot(self.n).max(0.0); self.e * (c * c * 1.5 + 0.01) } _ => self.e } }
}
#[derive(Clone, Copy)] struct Nd { a: V3, b: V3, ax: V3, co: f32, pw: f32, l: u32, r: u32 }
#[derive(Default)] pub struct Tree { n: Vec<Nd>, w: Vec<W8>, way: Vec<u64>, pub of: std::collections::HashMap<u32, u32>, pub l: Vec<Light> }
/// glossy part of the receiver used to steer the choice: mirror direction, half-width of the lobe, weight
#[derive(Clone, Copy)] pub struct Lobe { pub r: V3, pub w: f32, pub k: f32 }
impl Tree {
    pub fn build(mut l: Vec<Light>) -> Tree { l.retain(|q| q.pw() > 0.0 && q.p.ok()); let mut t = Tree { n: Vec::with_capacity(l.len() * 2), w: vec![], way: vec![], of: Default::default(), l: vec![] }; if l.is_empty() { return t } let n = l.len(); t.rec(&mut l, 0, n); t.l = l; t.way = vec![0; n]; t.widen(); for (i, q) in t.l.iter().enumerate() { if q.kind > 2 { t.of.insert(q.id | ((q.kind == 5) as u32) << 31, i as u32); } } t }
    fn rec(&mut self, l: &mut [Light], s: usize, e: usize) -> u32 {
        let me = self.n.len() as u32; let mut b = Bb::E; let mut c = Bb::E; let mut ax = O3; let mut pw = 0.0; for q in &l[s..e] { let k = q.bb(); b.add(&k); c.pt((k.a + k.b) * 0.5); let w = q.pw(); pw += w; ax += axis(q) * w }
        let axl = ax.len() / pw; let ax = if axl > 0.05 { ax.norm() } else { v3(0.0, 0.0, -1.0) }; let mut co = 1f32; for q in &l[s..e] { co = co.min(if matches!(q.kind, 2 | 4) { -1.0 } else { ax.dot(axis(q)) }) } if axl <= 0.05 { co = -1.0 }
        self.n.push(Nd { a: b.a, b: b.b, ax, co, pw, l: s as u32, r: u32::MAX }); if e - s == 1 { return me }
        let d = c.b - c.a; let k = if d.x >= d.y && d.x >= d.z { 0 } else if d.y >= d.z { 1 } else { 2 }; let mid = (c.a.a()[k] + c.b.a()[k]) * 0.5; let (mut i, mut j) = (s, e); while i < j { let q = l[i].bb(); if (q.a.a()[k] + q.b.a()[k]) * 0.5 <= mid { i += 1 } else { j -= 1; l.swap(i, j) } }
        if i == s || i == e { i = (s + e) / 2 } let a = self.rec(l, s, i); let b = self.rec(l, i, e); self.n[me as usize].l = a; self.n[me as usize].r = b; me
    }
    /// collapses the binary tree to nodes with eight children, stored by component for AVX2
    fn widen(&mut self) {
        if self.n.is_empty() { return } let nil = W8 { c: [[0.0; 8]; 3], r2: [0.0; 8], ax: [[0.0; 8]; 3], co: [-1.0; 8], so: [0.0; 8], pw: [0.0; 8], ch: [0; 8] }; self.w.push(nil); let mut st = vec![(0usize, 0usize, 0u64, 0u32)];
        while let Some((i, at, way, lv)) = st.pop() { let mut k = vec![i]; loop { let mut b = usize::MAX; let mut bs = -1.0; for (j, &q) in k.iter().enumerate() { let q = &self.n[q]; if q.r != u32::MAX { let d = q.b - q.a; let s = q.pw * (d.dot(d) + 1e-3); if s > bs { bs = s; b = j } } } if b == usize::MAX || k.len() == 8 { break } let (l, r) = (self.n[k[b]].l as usize, self.n[k[b]].r as usize); k[b] = l; k.push(r) }
            let mut w = nil; for (j, &q) in k.iter().enumerate() { let q0 = q; let q = &self.n[q]; let (c, d) = ((q.a + q.b) * 0.5, q.b - q.a); let (c, a) = (c.a(), q.ax.a()); for x in 0..3 { w.c[x][j] = c[x]; w.ax[x][j] = a[x] } w.r2[j] = d.dot(d) * 0.25; w.co[j] = if q.co <= -0.999 { -2.0 } else { q.co }; w.so[j] = (1.0 - q.co * q.co).max(0.0).sqrt(); w.pw[j] = q.pw; let way = way | (j as u64) << (3 * lv.min(20)); w.ch[j] = if q.r == u32::MAX { self.way[q.l as usize] = way; LF | q.l } else { let z = self.w.len(); self.w.push(nil); st.push((q0, z, way, lv + 1)); z as u32 } } self.w[at] = w }
        self.n = vec![];
    }
    /// estimated contribution of the eight children (Conty and Kulla 2018, with a lobe term for glossy receivers); returns running sums
    #[inline(never)] fn imp(&self, i: usize, p: V3, n: V3, kd: f32, lb: &Option<Lobe>) -> [f32; 8] { unsafe {
        let q = self.w.get_unchecked(i); let f = |v: f32| _mm256_set1_ps(v); let l = |a: &[f32; 8]| _mm256_load_ps(a.as_ptr()); let one = f(1.0); let zero = _mm256_setzero_ps(); let dot = |a: [__m256; 3], b: [__m256; 3]| _mm256_fmadd_ps(a[0], b[0], _mm256_fmadd_ps(a[1], b[1], _mm256_mul_ps(a[2], b[2]))); let rt = |x: __m256| _mm256_sqrt_ps(_mm256_max_ps(x, zero));
        let v = [_mm256_sub_ps(l(&q.c[0]), f(p.x)), _mm256_sub_ps(l(&q.c[1]), f(p.y)), _mm256_sub_ps(l(&q.c[2]), f(p.z))]; let r2 = l(&q.r2); let d2 = dot(v, v); let id = _mm256_div_ps(one, _mm256_max_ps(_mm256_sqrt_ps(d2), f(1e-3))); let w = [_mm256_mul_ps(v[0], id), _mm256_mul_ps(v[1], id), _mm256_mul_ps(v[2], id)];
        let inside = _mm256_cmp_ps::<_CMP_LE_OQ>(d2, _mm256_fmadd_ps(r2, f(1.02), f(1e-6))); let s2 = _mm256_mul_ps(r2, _mm256_mul_ps(id, id)); let sb = rt(s2); let cb = rt(_mm256_sub_ps(one, s2)); let den = _mm256_max_ps(_mm256_max_ps(d2, _mm256_mul_ps(r2, f(0.25))), f(0.05));
        let shift = |cs: __m256, c1: __m256, s1: __m256| { let s = rt(_mm256_fnmadd_ps(cs, cs, one)); _mm256_blendv_ps(_mm256_fmadd_ps(cs, c1, _mm256_mul_ps(s, s1)), one, _mm256_cmp_ps::<_CMP_GE_OQ>(cs, c1)) };
        let co = l(&q.co); let ca = _mm256_sub_ps(zero, dot([l(&q.ax[0]), l(&q.ax[1]), l(&q.ax[2])], w)); let ce = _mm256_max_ps(shift(shift(ca, co, l(&q.so)), cb, sb), f(0.04)); let ce = _mm256_blendv_ps(ce, one, _mm256_or_ps(inside, _mm256_cmp_ps::<_CMP_LT_OQ>(co, f(-1.5)))); let ci = _mm256_max_ps(shift(dot([f(n.x), f(n.y), f(n.z)], w), cb, sb), zero); let ci = _mm256_blendv_ps(ci, one, inside);
        let mut g = _mm256_mul_ps(f(kd), ci); if let Some(b) = lb { let cs = _mm256_blendv_ps(shift(dot([f(b.r.x), f(b.r.y), f(b.r.z)], w), cb, sb), one, inside); let a2 = _mm256_max_ps(_mm256_mul_ps(f(2.0), _mm256_sub_ps(one, cs)), zero); let e = exp8(_mm256_mul_ps(a2, f(-1.0 / (b.w * b.w)))); g = _mm256_add_ps(g, _mm256_div_ps(_mm256_mul_ps(f(b.k), _mm256_add_ps(e, f(0.004))), _mm256_add_ps(f(PI * b.w * b.w), _mm256_div_ps(r2, den)))) }
        let x = _mm256_div_ps(_mm256_mul_ps(_mm256_mul_ps(l(&q.pw), ce), g), den);
        // running sums inside the register
        let x = _mm256_add_ps(x, _mm256_castsi256_ps(_mm256_slli_si256::<4>(_mm256_castps_si256(x)))); let x = _mm256_add_ps(x, _mm256_castsi256_ps(_mm256_slli_si256::<8>(_mm256_castps_si256(x)))); let c = _mm256_permute2f128_ps::<0x08>(x, x); let x = _mm256_add_ps(x, _mm256_permute_ps::<0xff>(c)); let mut o = [0f32; 8]; _mm256_storeu_ps(o.as_mut_ptr(), x); o
    } }
    pub fn ray<'a>(&'a self, p: V3, n: V3, kd: f32, lb: Option<Lobe>) -> Pick<'a> { Pick { t: self, p, n, kd, lb, c: [(u32::MAX, [0.0; 8]); 10] } }
}
/// choices for one receiver; estimates of nodes already visited are kept, so further picks cost little
#[derive(Clone)] pub struct Pick<'a> { pub t: &'a Tree, pub p: V3, n: V3, kd: f32, lb: Option<Lobe>, c: [(u32, [f32; 8]); 10] }
impl<'a> Pick<'a> {
    /// probability with which pick() would return light number i of the tree
    pub fn prob(&mut self, i: u32) -> f32 {
        let way = self.t.way[i as usize]; let mut n = 0u32; let mut pdf = 1.0; let mut lv = 0; loop { let slot = lv.min(9); if self.c[slot].0 != n { self.c[slot] = (n, self.t.imp(n as usize, self.p, self.n, self.kd, &self.lb)) } let s = &self.c[slot].1; let k = (way >> (3 * lv.min(20)) & 7) as usize; let w = s[k] - if k > 0 { s[k - 1] } else { 0.0 }; if !(w > 0.0) { return 0.0 } pdf *= w / s[7]; let c = self.t.w[n as usize].ch[k]; if c & LF != 0 { return if c & !LF == i { pdf } else { 0.0 } } n = c; lv += 1 }
    }
    /// picks one light with probability proportional to its estimated contribution
    #[inline] pub fn pick(&mut self, mut u: f32) -> Option<(&'a Light, f32)> {
        if self.t.w.is_empty() { return None } let mut i = 0u32; let mut pdf = 1.0; let mut lv = 0; loop { let slot = lv.min(9); if self.c[slot].0 != i { self.c[slot] = (i, self.t.imp(i as usize, self.p, self.n, self.kd, &self.lb)) } let s = &self.c[slot].1; let t = s[7]; if !(t > 0.0) || !t.is_finite() { return None } let x = u * t; let mut k = 0; while k < 7 && s[k] <= x { k += 1 } while k > 0 && s[k] <= s[k - 1] { k -= 1 }
            let a = if k == 0 { 0.0 } else { s[k - 1] }; let w = s[k] - a; if !(w > 0.0) { return None } pdf *= w / t; u = ((x - a) / w).clamp(0.0, 0.999999); let c = self.t.w[i as usize].ch[k]; if c & LF != 0 { return Some((&self.t.l[(c & !LF) as usize], pdf)) } i = c; lv += 1 }
    }
}
/// e^x for x <= 0, relative error below 2e-4
#[inline(always)] unsafe fn exp8(x: __m256) -> __m256 { let y = _mm256_mul_ps(_mm256_max_ps(x, _mm256_set1_ps(-80.0)), _mm256_set1_ps(1.442695)); let i = _mm256_floor_ps(y); let f = _mm256_sub_ps(y, i); let s = |v: f32| _mm256_set1_ps(v); let p = _mm256_fmadd_ps(_mm256_fmadd_ps(_mm256_fmadd_ps(s(0.0790208), f, s(0.2241268)), f, s(0.6968394)), f, s(0.9998119)); _mm256_mul_ps(p, _mm256_castsi256_ps(_mm256_slli_epi32::<23>(_mm256_add_epi32(_mm256_cvtps_epi32(i), _mm256_set1_epi32(127))))) }
const LF: u32 = 1 << 31;
#[repr(C, align(32))] #[derive(Clone, Copy)] struct W8 { c: [[f32; 8]; 3], r2: [f32; 8], ax: [[f32; 8]; 3], co: [f32; 8], so: [f32; 8], pw: [f32; 8], ch: [u32; 8] }
fn axis(q: &Light) -> V3 { match q.kind { 0 => v3(0.0, 0.0, -1.0), 1 => q.n, _ => q.n } }
