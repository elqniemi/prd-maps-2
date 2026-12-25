//! 8-wide BVH over boxes of any primitive, binned SAH build, AVX2 traversal
use crate::math::*; use std::arch::x86_64::*;
#[derive(Clone, Copy)] pub struct Bb { pub a: V3, pub b: V3 }
impl Bb { pub const E: Bb = Bb { a: v3(f32::MAX, f32::MAX, f32::MAX), b: v3(f32::MIN, f32::MIN, f32::MIN) }; #[inline(always)] pub fn add(&mut self, o: &Bb) { self.a = self.a.min(o.a); self.b = self.b.max(o.b) } #[inline(always)] pub fn pt(&mut self, p: V3) { self.a = self.a.min(p); self.b = self.b.max(p) } #[inline(always)] fn area(&self) -> f32 { let d = self.b - self.a; if d.x < 0.0 { 0.0 } else { d.x * d.y + d.y * d.z + d.z * d.x } } }
#[repr(C, align(32))] #[derive(Clone, Copy)] pub struct N8 { lo: [[f32; 8]; 3], hi: [[f32; 8]; 3], ch: [u32; 8] }
const EMPTY: u32 = u32::MAX; const LEAF: u32 = 1 << 31;
#[derive(Default)] pub struct Bvh { pub n: Vec<N8> }
#[derive(Clone, Copy)] struct Rf { b: Bb, i: u32 }
struct B2 { b: Bb, l: u32, r: u32, s: u32, c: u32 }
impl Bvh {
    /// returns the tree and the order in which primitives must be stored. ty = kind of a primitive (0..3): a leaf holds one kind, its index counts within that kind
    pub fn build(bb: impl ExactSizeIterator<Item = Bb>, maxleaf: usize, ty: impl Fn(u32) -> u32) -> (Bvh, Vec<u32>) {
        let mut r: Vec<Rf> = bb.enumerate().map(|(i, b)| Rf { b: if (b.b - b.a).ok() && b.a.ok() && b.b.x >= b.a.x && b.b.y >= b.a.y && b.b.z >= b.a.z { b } else { Bb { a: v3(0.0, 0.0, -9e3), b: v3(0.0, 0.0, -9e3) } }, i: i as u32 }).collect(); if r.is_empty() { return (Bvh::default(), vec![]) }
        let mut t: Vec<B2> = Vec::with_capacity(r.len() + r.len() / 4); let mut st = vec![(0usize, r.len(), u32::MAX, false)];
        while let Some((s, e, par, right)) = st.pop() {
            let me = t.len() as u32; if par != u32::MAX { if right { t[par as usize].r = me } else { t[par as usize].l = me } }
            let mut b = Bb::E; let mut c = Bb::E; for q in &r[s..e] { b.add(&q.b); c.pt((q.b.a + q.b.b) * 0.5) } let n = e - s; let d = c.b - c.a; let ax = if d.x >= d.y && d.x >= d.z { 0 } else if d.y >= d.z { 1 } else { 2 }; let dl = d.a()[ax];
            let one = n <= maxleaf && { let k = ty(r[s].i); r[s + 1..e].iter().all(|q| ty(q.i) == k) }; if n == 1 || (dl <= 0.0 && one) { t.push(B2 { b, l: 0, r: 0, s: s as u32, c: n as u32 }); continue }
            let mut mid = s + n / 2;
            if n <= maxleaf && !one && dl <= 0.0 { r[s..e].sort_unstable_by_key(|q| ty(q.i)); let k = ty(r[s].i); mid = s + r[s..e].iter().take_while(|q| ty(q.i) == k).count() }
            if dl > 0.0 { const K: usize = 16; let k0 = c.a.a()[ax]; let ks = K as f32 * 0.9999 / dl; let bin = |q: &Rf| ((((q.b.a.a()[ax] + q.b.b.a()[ax]) * 0.5 - k0) * ks) as usize).min(K - 1); let mut bs = [(Bb::E, 0usize); K]; for q in &r[s..e] { let z = &mut bs[bin(q)]; z.0.add(&q.b); z.1 += 1 }
                let mut ra = [0f32; K]; let mut a = Bb::E; let mut m = 0; for i in (1..K).rev() { a.add(&bs[i].0); m += bs[i].1; ra[i] = a.area() * m as f32 } let mut a = Bb::E; let mut m = 0; let mut best = (f32::MAX, 0); for i in 0..K - 1 { a.add(&bs[i].0); m += bs[i].1; let c = a.area() * m as f32 + ra[i + 1]; if m > 0 && m < n && c < best.0 { best = (c, i) } }
                if one && best.0 + b.area() * 1.2 >= b.area() * n as f32 { t.push(B2 { b, l: 0, r: 0, s: s as u32, c: n as u32 }); continue }
                if best.0 < f32::MAX { let (mut i, mut j) = (s, e); while i < j { if bin(&r[i]) <= best.1 { i += 1 } else { j -= 1; r.swap(i, j) } } mid = i } }
            t.push(B2 { b, l: 0, r: 0, s: 0, c: 0 }); st.push((mid, e, me, true)); st.push((s, mid, me, false));
        }
        let ord: Vec<u32> = r.iter().map(|q| q.i).collect(); let mut ct = [0u32; 4]; for q in r.iter_mut() { let k = ty(q.i) as usize; q.i = (k as u32) << 27 | ct[k]; ct[k] += 1 } let mut o = Bvh { n: Vec::with_capacity(t.len() / 5 + 1) }; let nil = N8 { lo: [[f32::MAX; 8]; 3], hi: [[f32::MIN; 8]; 3], ch: [EMPTY; 8] }; o.n.push(nil); let mut st = vec![(0u32, 0usize)];
        while let Some((i, w)) = st.pop() { let mut k = vec![i]; loop { let mut bi = usize::MAX; let mut ba = -1.0; for (j, &q) in k.iter().enumerate() { let q = &t[q as usize]; if q.c == 0 && (bi == usize::MAX || q.b.area() > ba) { ba = q.b.area(); bi = j } } if bi == usize::MAX || k.len() == 8 { break } let q = &t[k[bi] as usize]; let (l, r) = (q.l, q.r); k[bi] = l; k.push(r) }
            let mut nd = nil; for (j, &q) in k.iter().enumerate() { let b = &t[q as usize]; let (lo, hi) = (b.b.a.a(), b.b.b.a()); for a in 0..3 { nd.lo[a][j] = lo[a]; nd.hi[a][j] = hi[a] } nd.ch[j] = if b.c > 0 { LEAF | (b.c - 1) << 29 | r[b.s as usize].i } else { let z = o.n.len(); o.n.push(nil); st.push((q, z)); z as u32 } } o.n[w] = nd }
        (o, ord)
    }
    /// calls `f(kind, first, count, &mut tmax)`; returns early when it answers true
    #[inline(always)] pub fn walk(&self, o: V3, d: V3, tmin: f32, tmax: &mut f32, f: impl FnMut(u32, usize, usize, &mut f32) -> bool) -> bool { self.walk_from(0, o, d, tmin, tmax, f) }
    #[inline(always)] pub fn walk_from(&self, start: u32, o: V3, d: V3, tmin: f32, tmax: &mut f32, mut f: impl FnMut(u32, usize, usize, &mut f32) -> bool) -> bool {
        if self.n.is_empty() { return false }
        unsafe {
            let inv = |v: f32| 1.0 / if v.abs() < 1e-12 { 1e-12f32.copysign(v) } else { v }; let i = [inv(d.x), inv(d.y), inv(d.z)]; let iv = [_mm256_set1_ps(i[0]), _mm256_set1_ps(i[1]), _mm256_set1_ps(i[2])]; let og = [_mm256_set1_ps(o.x * i[0]), _mm256_set1_ps(o.y * i[1]), _mm256_set1_ps(o.z * i[2])]; let tn = _mm256_set1_ps(tmin);
            let mut sm = [std::mem::MaybeUninit::<(f32, u32)>::uninit(); 192]; let st = std::slice::from_raw_parts_mut(sm.as_mut_ptr() as *mut (f32, u32), 192); *st.get_unchecked_mut(0) = (0.0, start); let mut sp = 1;
            while sp > 0 { sp -= 1; let (t, c) = *st.get_unchecked(sp); if t > *tmax { continue }
                if c & LEAF != 0 { if f(c >> 27 & 3, (c & 0x7ffffff) as usize, (c >> 29 & 3) as usize + 1, tmax) { return true } continue }
                let n = self.n.get_unchecked(c as usize); let mut a = tn; let mut b = _mm256_set1_ps(*tmax);
                for k in 0..3 { let (p, q) = if i[k] >= 0.0 { (&n.lo[k], &n.hi[k]) } else { (&n.hi[k], &n.lo[k]) }; a = _mm256_max_ps(a, _mm256_fmsub_ps(_mm256_load_ps(p.as_ptr()), iv[k], og[k])); b = _mm256_min_ps(b, _mm256_mul_ps(_mm256_fmsub_ps(_mm256_load_ps(q.as_ptr()), iv[k], og[k]), _mm256_set1_ps(1.0000004))) }
                let mut m = _mm256_movemask_ps(_mm256_cmp_ps::<_CMP_LE_OQ>(a, b)) as u32; if m == 0 { continue } let mut ta = [0f32; 8]; _mm256_storeu_ps(ta.as_mut_ptr(), a); let s0 = sp;
                while m != 0 { let j = m.trailing_zeros() as usize; m &= m - 1; let c = n.ch[j]; if c == EMPTY { continue } let e = (ta[j], c); let mut k = sp; debug_assert!(sp < 191); while k > s0 && st.get_unchecked(k - 1).0 < e.0 { *st.get_unchecked_mut(k) = *st.get_unchecked(k - 1); k -= 1 } *st.get_unchecked_mut(k) = e; sp += 1; if sp > 190 { sp = 190 } } }
        }
        false
    }
    /// the same for a bundle of up to 16 rays from one point: nodes are tested once against the intervals of the inverse directions
    #[inline(always)] pub fn beam(&self, b: &mut Beam, mut f: impl FnMut(u32, usize, usize, &mut Beam), mut one: impl FnMut(u32, usize, &mut f32)) {
        if self.n.is_empty() { return } unsafe {
            let s = |v: f32| _mm256_set1_ps(v); let o = b.o.a(); let og = [s(o[0]), s(o[1]), s(o[2])]; let lo = [s(b.lo[0]), s(b.lo[1]), s(b.lo[2])]; let hi = [s(b.hi[0]), s(b.hi[1]), s(b.hi[2])]; let up = s(1.000001); let dn = s(0.999999); let tn = s(b.tmin);
            let mut sm = [std::mem::MaybeUninit::<(f32, u32, bool)>::uninit(); 192]; let st = std::slice::from_raw_parts_mut(sm.as_mut_ptr() as *mut (f32, u32, bool), 192); *st.get_unchecked_mut(0) = (0.0, 0, false); let mut sp = 1; let mut tm = b.far(); let wd = s(b.wide * SPLIT);
            while sp > 0 { sp -= 1; let (t, c, small) = *st.get_unchecked(sp); if t > tm { continue } if small { for j in 0..b.n { if b.t[j] > t { one(c, j, &mut b.t[j]) } } tm = b.far(); continue }
                if c & LEAF != 0 { f(c >> 27 & 3, (c & 0x7ffffff) as usize, (c >> 29 & 3) as usize + 1, b); tm = b.far(); continue }
                let n = self.n.get_unchecked(c as usize); let mut a = tn; let mut e = s(tm); let mut z = _mm256_setzero_ps();
                for k in 0..3 { let (p, q) = if b.lo[k] >= 0.0 { (&n.lo[k], &n.hi[k]) } else { (&n.hi[k], &n.lo[k]) }; z = _mm256_max_ps(z, _mm256_andnot_ps(s(-0.0), _mm256_sub_ps(_mm256_load_ps(p.as_ptr()), _mm256_load_ps(q.as_ptr())))); let p = _mm256_sub_ps(_mm256_load_ps(p.as_ptr()), og[k]); let q = _mm256_sub_ps(_mm256_load_ps(q.as_ptr()), og[k]); a = _mm256_max_ps(a, _mm256_mul_ps(_mm256_min_ps(_mm256_mul_ps(p, lo[k]), _mm256_mul_ps(p, hi[k])), dn)); e = _mm256_min_ps(e, _mm256_mul_ps(_mm256_max_ps(_mm256_mul_ps(q, lo[k]), _mm256_mul_ps(q, hi[k])), up)) }
                let mut m = _mm256_movemask_ps(_mm256_cmp_ps::<_CMP_LE_OQ>(a, e)) as u32; if m == 0 { continue } let sm = _mm256_movemask_ps(_mm256_cmp_ps::<_CMP_LT_OQ>(z, _mm256_mul_ps(a, wd))) as u32; let mut ta = [0f32; 8]; _mm256_storeu_ps(ta.as_mut_ptr(), a); let s0 = sp;
                while m != 0 { let j = m.trailing_zeros() as usize; m &= m - 1; let c = n.ch[j]; if c == EMPTY { continue } let e = (ta[j], c, sm >> j & 1 != 0); let mut k = sp; while k > s0 && st.get_unchecked(k - 1).0 < e.0 { *st.get_unchecked_mut(k) = *st.get_unchecked(k - 1); k -= 1 } *st.get_unchecked_mut(k) = e; sp += 1; if sp > 190 { sp = 190 } } }
        }
    }
}
/// nodes smaller than SPLIT times the width of the bundle are visited by each ray alone
const SPLIT: f32 = 2.0;
/// up to 16 rays from one point whose directions have the same signs
#[repr(C, align(64))] pub struct Beam { pub d: [[f32; 16]; 3], pub t: [f32; 16], pub o: V3, pub lo: [f32; 3], pub hi: [f32; 3], pub tmin: f32, pub wide: f32, pub n: usize }
impl Beam {
    pub fn new(o: V3, d: impl ExactSizeIterator<Item = V3>, tmin: f32, tmax: f32) -> Option<Beam> { let n = d.len(); let mut b = Beam { d: [[0.0; 16]; 3], t: [-1.0; 16], o, lo: [f32::MAX; 3], hi: [f32::MIN; 3], tmin, wide: 0.0, n }; let (mut l, mut h) = (v3(9.0e9, 9.0e9, 9.0e9), v3(-9.0e9, -9.0e9, -9.0e9)); for (i, v) in d.enumerate() { l = l.min(v); h = h.max(v); let v = v.a(); b.t[i] = tmax; for k in 0..3 { let q = if v[k].abs() < 1e-12 { 1e-12f32.copysign(v[k]) } else { v[k] }; b.d[k][i] = v[k]; let q = 1.0 / q; b.lo[k] = b.lo[k].min(q); b.hi[k] = b.hi[k].max(q) } } b.wide = (h - l).maxc(); if (0..3).any(|k| b.lo[k] < 0.0 && b.hi[k] > 0.0) { None } else { Some(b) } }
    #[inline(always)] fn far(&self) -> f32 { let mut m = -1f32; for v in self.t { m = m.max(v) } m }
    /// triangle a, e1, e2 against all rays: hit mask and t, u, v
    #[inline(always)] pub fn tri(&self, a: V3, e1: V3, e2: V3) -> Option<(u16, [[f32; 16]; 3])> { unsafe {
        let s = |v: f32| _mm512_set1_ps(v); let d = [_mm512_load_ps(self.d[0].as_ptr()), _mm512_load_ps(self.d[1].as_ptr()), _mm512_load_ps(self.d[2].as_ptr())]; let cr = |y: usize, z: usize, by: f32, bz: f32| _mm512_fmsub_ps(d[y], s(bz), _mm512_mul_ps(d[z], s(by))); let p = [cr(1, 2, e2.y, e2.z), cr(2, 0, e2.z, e2.x), cr(0, 1, e2.x, e2.y)]; let dot = |v: V3, w: &[__m512; 3]| _mm512_fmadd_ps(s(v.x), w[0], _mm512_fmadd_ps(s(v.y), w[1], _mm512_mul_ps(s(v.z), w[2])));
        let det = dot(e1, &p); let i = _mm512_div_ps(s(1.0), det); let sv = self.o - a; let u = _mm512_mul_ps(dot(sv, &p), i); let q = sv.cross(e1); let v = _mm512_mul_ps(dot(q, &d), i); let t = _mm512_mul_ps(s(e2.dot(q)), i);
        let m = _mm512_cmp_ps_mask::<_CMP_GE_OQ>(u, s(-1e-6)) & _mm512_cmp_ps_mask::<_CMP_GE_OQ>(v, s(-1e-6)) & _mm512_cmp_ps_mask::<_CMP_LE_OQ>(_mm512_add_ps(u, v), s(1.000001)) & _mm512_cmp_ps_mask::<_CMP_GT_OQ>(t, s(self.tmin)) & _mm512_cmp_ps_mask::<_CMP_LT_OQ>(t, _mm512_load_ps(self.t.as_ptr())) & _mm512_cmp_ps_mask::<_CMP_GT_OQ>(_mm512_abs_ps(det), s(1e-20)); if m == 0 { return None } let mut o = [[0f32; 16]; 3]; _mm512_storeu_ps(o[0].as_mut_ptr(), t); _mm512_storeu_ps(o[1].as_mut_ptr(), u); _mm512_storeu_ps(o[2].as_mut_ptr(), v); Some((m, o))
    } }
    #[inline(always)] pub fn dir(&self, i: usize) -> V3 { v3(self.d[0][i], self.d[1][i], self.d[2][i]) }
}
