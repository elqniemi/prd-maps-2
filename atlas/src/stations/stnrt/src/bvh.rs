//! 8-wide bounding volume hierarchy with leaves of up to 8 triangles, tested with AVX-512VL. Needs `target-cpu=native` (see .cargo/config.toml).
use crate::vm::*;
use std::arch::x86_64::*;
pub const LEAF: u32 = 0x8000_0000;
#[derive(Clone, Copy)] #[repr(C, align(64))] pub struct Node { pub b: [[f32; 8]; 6], pub c: [u32; 8] }      // lo xyz, hi xyz; c: child node, LEAF|block, MAX empty
#[derive(Clone, Copy)] #[repr(C, align(64))] pub struct Block { pub p: [[f32; 8]; 3], pub e1: [[f32; 8]; 3], pub e2: [[f32; 8]; 3], pub id: [u32; 8], pub used: u8, pub nosh: u8, pub trans: u8 }
#[derive(Default)] pub struct Bvh { pub nodes: Vec<Node>, pub blocks: Vec<Block> }
struct Bin { lo: V, hi: V, a: u32, n: u32 }
type Ref = (V, V, V, u32);
fn area(l: &V, h: &V) -> f32 { let d = sub(*h, *l); if d[0] < 0.0 { 0.0 } else { d[0]*d[1]+d[1]*d[2]+d[2]*d[0] } }
/// boxes of the triangles; long thin or diagonal ones are split so that the hierarchy stays tight
fn split(v: &[V], f: &[u32], use_: impl Fn(usize) -> bool) -> Vec<Ref> {
    let nf = f.len()/3; let mut out = Vec::with_capacity(nf*3/2); let (mut l, mut h) = ([f32::MAX; 3], [f32::MIN; 3]);
    for i in 0..nf { if use_(i) { for k in 0..3 { let q = v[f[i*3+k] as usize]; for a in 0..3 { l[a] = l[a].min(q[a]); h[a] = h[a].max(q[a]); } } } } let tot = area(&l, &h);
    let mut st: Vec<([V; 12], usize, u32)> = vec![];
    for i in 0..nf { if !use_(i) { continue; } let mut q = [[0f32; 3]; 12]; for k in 0..3 { q[k] = v[f[i*3+k] as usize]; } st.push((q, 3, 0));
        while let Some((pl, n, dep)) = st.pop() { let (mut lo, mut hi) = ([f32::MAX; 3], [f32::MIN; 3]); for q in &pl[..n] { for k in 0..3 { lo[k] = lo[k].min(q[k]); hi[k] = hi[k].max(q[k]); } } let a = area(&lo, &hi);
            if dep < 8 && a > tot*3e-5 { let mut pa = [0f32; 3]; for k in 1..n-1 { pa = add(pa, cross(sub(pl[k], pl[0]), sub(pl[k+1], pl[0]))); }
                if a > 0.75*(pa[0].abs()+pa[1].abs()+pa[2].abs()) { let d = sub(hi, lo); let ax = if d[0] >= d[1] && d[0] >= d[2] { 0 } else if d[1] >= d[2] { 1 } else { 2 }; let m = (lo[ax]+hi[ax])*0.5;
                    let (mut l, mut r, mut nl, mut nr) = ([[0f32; 3]; 12], [[0f32; 3]; 12], 0, 0);
                    for k in 0..n { let (p, q) = (pl[k], pl[(k+1)%n]); if p[ax] <= m && nl < 12 { l[nl] = p; nl += 1; } if p[ax] >= m && nr < 12 { r[nr] = p; nr += 1; }
                        if (p[ax] < m) != (q[ax] < m) && p[ax] != m && q[ax] != m { let t = (m-p[ax])/(q[ax]-p[ax]); let mut x = add(p, mul(sub(q, p), t)); x[ax] = m; if nl < 12 { l[nl] = x; nl += 1; } if nr < 12 { r[nr] = x; nr += 1; } } }
                    if nl >= 3 && nr >= 3 && nl < 12 && nr < 12 { st.push((l, nl, dep+1)); st.push((r, nr, dep+1)); continue; } } }
            for k in 0..3 { lo[k] -= 1e-3; hi[k] += 1e-3; } out.push((lo, hi, mul(add(lo, hi), 0.5), i as u32)); } }
    out }
fn binary(r: &mut [Ref]) -> Vec<Bin> {
    let z = || Bin { lo: [0.0; 3], hi: [0.0; 3], a: 0, n: 0 }; let mut nodes = vec![z()]; let mut st = vec![(0usize, 0usize, r.len())];
    while let Some((ni, s, e)) = st.pop() { let (mut lo, mut hi, mut cl, mut ch) = ([f32::MAX; 3], [f32::MIN; 3], [f32::MAX; 3], [f32::MIN; 3]);
        for t in &r[s..e] { for k in 0..3 { lo[k] = lo[k].min(t.0[k]); hi[k] = hi[k].max(t.1[k]); cl[k] = cl[k].min(t.2[k]); ch[k] = ch[k].max(t.2[k]); } }
        let n = e-s; nodes[ni].lo = lo; nodes[ni].hi = hi; if n <= 1 { nodes[ni].a = s as u32; nodes[ni].n = n as u32; continue; }
        const B: usize = 16; let mut best = (f32::MAX, 0usize, 0usize); let c8 = |n: usize| ((n+3)/4) as f32;
        for ax in 0..3 { let ext = ch[ax]-cl[ax]; if ext < 1e-6 { continue; } let sc = B as f32/ext;
            let (mut bl, mut bh, mut bc) = ([[f32::MAX; 3]; B], [[f32::MIN; 3]; B], [0usize; B]);
            for t in &r[s..e] { let b = (((t.2[ax]-cl[ax])*sc) as usize).min(B-1); bc[b] += 1; for k in 0..3 { bl[b][k] = bl[b][k].min(t.0[k]); bh[b][k] = bh[b][k].max(t.1[k]); } }
            let (mut ra, mut rc) = ([0f32; B], [0usize; B]); let (mut l, mut h, mut c) = ([f32::MAX; 3], [f32::MIN; 3], 0);
            for b in (1..B).rev() { for k in 0..3 { l[k] = l[k].min(bl[b][k]); h[k] = h[k].max(bh[b][k]); } c += bc[b]; ra[b] = area(&l, &h); rc[b] = c; }
            let (mut l, mut h, mut c) = ([f32::MAX; 3], [f32::MIN; 3], 0);
            for b in 0..B-1 { for k in 0..3 { l[k] = l[k].min(bl[b][k]); h[k] = h[k].max(bh[b][k]); } c += bc[b]; if c == 0 || rc[b+1] == 0 { continue; } let cost = area(&l, &h)*c8(c)+ra[b+1]*c8(rc[b+1]); if cost < best.0 { best = (cost, ax, b); } } }
        let m; if n <= 8 && best.0+0.45*area(&lo, &hi) >= area(&lo, &hi)*c8(n) { nodes[ni].a = s as u32; nodes[ni].n = n as u32; continue; }
        if best.0 == f32::MAX { m = s+n/2; } else { let (_, ax, bb) = best; let sc = B as f32/(ch[ax]-cl[ax]); let (mut i, mut j) = (s, e); while i < j { if (((r[i].2[ax]-cl[ax])*sc) as usize).min(B-1) <= bb { i += 1; } else { j -= 1; r.swap(i, j); } } m = i; }
        let c = nodes.len(); nodes[ni].a = c as u32; nodes.push(z()); nodes.push(z()); st.push((c, s, m)); st.push((c+1, m, e)); }
    nodes }
impl Bvh {
    pub fn new(v: &[V], f: &[u32], fl: &[u8], opaque: &[bool], use_: impl Fn(usize) -> bool) -> Bvh {
        let mut r = split(v, f, use_); if r.is_empty() { return Bvh { nodes: vec![Node { b: [[1e30; 8], [1e30; 8], [1e30; 8], [-1e30; 8], [-1e30; 8], [-1e30; 8]], c: [u32::MAX; 8] }], blocks: vec![] }; } let nd = binary(&mut r);
        let e = Node { b: [[1e30; 8], [1e30; 8], [1e30; 8], [-1e30; 8], [-1e30; 8], [-1e30; 8]], c: [u32::MAX; 8] }; let mut out = vec![e]; let mut bl = vec![]; let mut st = vec![(0usize, 0usize)];
        while let Some((q, b)) = st.pop() { let mut ch: Vec<usize> = if nd[b].n > 0 { vec![b] } else { vec![nd[b].a as usize, nd[b].a as usize+1] };
            while ch.len() < 8 { let k = (0..ch.len()).filter(|&i| nd[ch[i]].n == 0).max_by(|&i, &j| area(&nd[ch[i]].lo, &nd[ch[i]].hi).partial_cmp(&area(&nd[ch[j]].lo, &nd[ch[j]].hi)).unwrap()); let Some(k) = k else { break }; let c = ch.swap_remove(k); ch.push(nd[c].a as usize); ch.push(nd[c].a as usize+1); }
            for (i, &c) in ch.iter().enumerate() { for k in 0..3 { out[q].b[k][i] = nd[c].lo[k]; out[q].b[k+3][i] = nd[c].hi[k]; }
                if nd[c].n > 0 { let mut t = Block { p: [[0.0; 8]; 3], e1: [[0.0; 8]; 3], e2: [[0.0; 8]; 3], id: [0; 8], used: 0, nosh: 0, trans: 0 }; let mut n = 0usize; let mut seen = [u32::MAX; 8];
                    for x in &r[nd[c].a as usize..(nd[c].a+nd[c].n) as usize] { let i = x.3 as usize; if seen[..n].contains(&x.3) { continue; } seen[n] = x.3; let (a, b, c) = (v[f[i*3] as usize], v[f[i*3+1] as usize], v[f[i*3+2] as usize]); for k in 0..3 { t.p[k][n] = a[k]; t.e1[k][n] = b[k]-a[k]; t.e2[k][n] = c[k]-a[k]; } t.id[n] = x.3; t.used |= 1 << n; if fl[i] & 2 != 0 { t.nosh |= 1 << n; } if !opaque[i] { t.trans |= 1 << n; } n += 1; }
                    out[q].c[i] = LEAF|bl.len() as u32; bl.push(t); }
                else { let m = out.len(); out.push(e); out[q].c[i] = m as u32; st.push((m, c)); } } }
        Bvh { nodes: out, blocks: bl } }
    /// nearest hit, or any hit (ANY, skips triangles that cast no shadow). `alpha(tri, u, v)` decides about see-through triangles. returns (t, triangle)
    #[inline(always)] pub fn hit<const ANY: bool>(&self, o: V, d: V, tmax: f32, mut alpha: impl FnMut(u32, f32, f32) -> bool) -> Option<(f32, u32)> { unsafe {
        let id = [0, 1, 2].map(|k| 1.0/(if d[k].abs() < 1e-9 { 1e-9f32.copysign(d[k]) } else { d[k] })); let sg = [0, 1, 2].map(|k| if id[k] < 0.0 { 3usize } else { 0 });
        let iv = [0, 1, 2].map(|k| _mm256_set1_ps(id[k])); let oi = [0, 1, 2].map(|k| _mm256_set1_ps(o[k]*id[k])); let dv = [0, 1, 2].map(|k| _mm256_set1_ps(d[k])); let ov = [0, 1, 2].map(|k| _mm256_set1_ps(o[k]));
        let mut st = [(0u32, 0f32); 128]; let mut sp = 0usize; let mut cur = 0u32; let mut tm = tmax; let mut best = u32::MAX; let grow = _mm256_set1_ps(1.0000004); let nodes = self.nodes.as_ptr(); let blocks = self.blocks.as_ptr();
        loop {
            if cur & LEAF == 0 { let n = &*nodes.add(cur as usize); let mut a = _mm256_setzero_ps(); let mut b = _mm256_set1_ps(tm);
                for k in 0..3 { a = _mm256_max_ps(_mm256_fmsub_ps(_mm256_load_ps(n.b[k+sg[k]].as_ptr()), iv[k], oi[k]), a); b = _mm256_min_ps(_mm256_fmsub_ps(_mm256_load_ps(n.b[k+3-sg[k]].as_ptr()), iv[k], oi[k]), b); }
                let mut m = _mm256_cmp_ps_mask::<_CMP_LE_OQ>(a, _mm256_mul_ps(b, grow)) as u32;
                if m != 0 { let i = m.trailing_zeros() as usize; m &= m-1; if m == 0 { cur = n.c[i]; continue; }
                    let mut ts = [0f32; 8]; _mm256_storeu_ps(ts.as_mut_ptr(), a);
                    if ANY { cur = n.c[i]; while m != 0 { let i = m.trailing_zeros() as usize; m &= m-1; *st.get_unchecked_mut(sp) = (n.c[i], ts[i]); sp += 1; } continue; }
                    let mut nb = (n.c[i], ts[i]); let s0 = sp;
                    while m != 0 { let i = m.trailing_zeros() as usize; m &= m-1; let mut e = (n.c[i], ts[i]); if e.1 < nb.1 { std::mem::swap(&mut e, &mut nb); } let mut j = sp; while j > s0 && st.get_unchecked(j-1).1 < e.1 { *st.get_unchecked_mut(j) = *st.get_unchecked(j-1); j -= 1; } *st.get_unchecked_mut(j) = e; sp += 1; }
                    cur = nb.0; continue; } }
            else { let t = &*blocks.add((cur & !LEAF) as usize); let l = |a: &[f32; 8]| _mm256_load_ps(a.as_ptr());
                let (e10, e11, e12, e20, e21, e22) = (l(&t.e1[0]), l(&t.e1[1]), l(&t.e1[2]), l(&t.e2[0]), l(&t.e2[1]), l(&t.e2[2]));
                let cr = |ax, ay, bx, by| _mm256_fmsub_ps(ax, by, _mm256_mul_ps(ay, bx)); let dt = |a: [__m256; 3], b: [__m256; 3]| _mm256_fmadd_ps(a[0], b[0], _mm256_fmadd_ps(a[1], b[1], _mm256_mul_ps(a[2], b[2])));
                let p = [cr(dv[1], dv[2], e21, e22), cr(dv[2], dv[0], e22, e20), cr(dv[0], dv[1], e20, e21)]; let det = dt([e10, e11, e12], p); let inv = _mm256_div_ps(_mm256_set1_ps(1.0), det);
                let s = [_mm256_sub_ps(ov[0], l(&t.p[0])), _mm256_sub_ps(ov[1], l(&t.p[1])), _mm256_sub_ps(ov[2], l(&t.p[2]))]; let u = _mm256_mul_ps(dt(s, p), inv);
                let q = [cr(s[1], s[2], e11, e12), cr(s[2], s[0], e12, e10), cr(s[0], s[1], e10, e11)]; let v = _mm256_mul_ps(dt(dv, q), inv); let tt = _mm256_mul_ps(dt([e20, e21, e22], q), inv); let z = _mm256_setzero_ps();
                let mut m = t.used & _mm256_cmp_ps_mask::<_CMP_GE_OQ>(u, z) & _mm256_cmp_ps_mask::<_CMP_GE_OQ>(v, z) & _mm256_cmp_ps_mask::<_CMP_LE_OQ>(_mm256_add_ps(u, v), _mm256_set1_ps(1.0)) & _mm256_cmp_ps_mask::<_CMP_GT_OQ>(tt, _mm256_set1_ps(1e-4)) & _mm256_cmp_ps_mask::<_CMP_LT_OQ>(tt, _mm256_set1_ps(tm));
                if ANY { m &= !t.nosh; }
                if m != 0 { if ANY && m & !t.trans != 0 { return Some((0.0, t.id[(m & !t.trans).trailing_zeros() as usize])); }
                    let (mut ta, mut ua, mut va) = ([0f32; 8], [0f32; 8], [0f32; 8]); _mm256_storeu_ps(ta.as_mut_ptr(), tt); if m & t.trans != 0 { _mm256_storeu_ps(ua.as_mut_ptr(), u); _mm256_storeu_ps(va.as_mut_ptr(), v); }
                    while m != 0 { let i = m.trailing_zeros() as usize; m &= m-1; if ta[i] >= tm { continue; } if t.trans >> i & 1 != 0 && !alpha(t.id[i], ua[i], va[i]) { continue; } if ANY { return Some((ta[i], t.id[i])); } tm = ta[i]; best = t.id[i]; } } }
            loop { if sp == 0 { return if best == u32::MAX { None } else { Some((tm, best)) }; } sp -= 1; let e = *st.get_unchecked(sp); if e.1 < tm { cur = e.0; break; } } } } }
    /// triangles inside a widening beam along +z (light space): x0 x1 y0 y1 z0, widening `r` per metre. false = more than `cap`
    pub fn beam(&self, b: [f32; 5], r: f32, cap: usize, out: &mut Vec<(u32, u8)>) -> bool { unsafe { out.clear(); let mut st = [0u32; 256]; let mut sp = 1; let s = |x| _mm256_set1_ps(x);
        let (x0, x1, y0, y1, z0, rv) = (s(b[0]), s(b[1]), s(b[2]), s(b[3]), s(b[4]), s(r)); let test = |lx, hx, ly, hy, hz| { let g = _mm256_mul_ps(rv, _mm256_max_ps(_mm256_sub_ps(hz, z0), _mm256_setzero_ps())); _mm256_cmp_ps_mask::<_CMP_GE_OQ>(hz, z0) & _mm256_cmp_ps_mask::<_CMP_LE_OQ>(lx, _mm256_add_ps(x1, g)) & _mm256_cmp_ps_mask::<_CMP_GE_OQ>(hx, _mm256_sub_ps(x0, g)) & _mm256_cmp_ps_mask::<_CMP_LE_OQ>(ly, _mm256_add_ps(y1, g)) & _mm256_cmp_ps_mask::<_CMP_GE_OQ>(hy, _mm256_sub_ps(y0, g)) };
        while sp > 0 { sp -= 1; let c = st[sp];
            if c & LEAF == 0 { let n = &*self.nodes.as_ptr().add(c as usize); let l = |k: usize| _mm256_load_ps(n.b[k].as_ptr()); let mut m = test(l(0), l(3), l(1), l(4), l(5)); while m != 0 { let i = m.trailing_zeros() as usize; m &= m-1; st[sp] = n.c[i]; sp += 1; } }
            else { let k = c & !LEAF; let t = &*self.blocks.as_ptr().add(k as usize); let mm = |j: usize| { let p = _mm256_load_ps(t.p[j].as_ptr()); let a = _mm256_load_ps(t.e1[j].as_ptr()); let b = _mm256_load_ps(t.e2[j].as_ptr()); let z = _mm256_setzero_ps(); (_mm256_add_ps(p, _mm256_min_ps(z, _mm256_min_ps(a, b))), _mm256_add_ps(p, _mm256_max_ps(z, _mm256_max_ps(a, b)))) };
                let (x, y, z) = (mm(0), mm(1), mm(2)); let m = t.used & !t.nosh & test(x.0, x.1, y.0, y.1, z.1); if m != 0 { if out.len() >= cap { return false; } out.push((k, m)); } } }
        true } }
}
/// 16 rays against one triangle: lanes that hit it beyond 1e-4, with u, v
#[inline(always)] pub unsafe fn tri16(t: &Block, i: usize, o: [__m512; 3], d: [__m512; 3]) -> (u16, __m512, __m512) { let s = |x| _mm512_set1_ps(x);
    let e1 = [s(t.e1[0][i]), s(t.e1[1][i]), s(t.e1[2][i])]; let e2 = [s(t.e2[0][i]), s(t.e2[1][i]), s(t.e2[2][i])]; let cr = |ax, ay, bx, by| _mm512_fmsub_ps(ax, by, _mm512_mul_ps(ay, bx)); let dt = |a: [__m512; 3], b: [__m512; 3]| _mm512_fmadd_ps(a[0], b[0], _mm512_fmadd_ps(a[1], b[1], _mm512_mul_ps(a[2], b[2])));
    let p = [cr(d[1], d[2], e2[1], e2[2]), cr(d[2], d[0], e2[2], e2[0]), cr(d[0], d[1], e2[0], e2[1])]; let inv = _mm512_div_ps(s(1.0), dt(e1, p)); let c = [_mm512_sub_ps(o[0], s(t.p[0][i])), _mm512_sub_ps(o[1], s(t.p[1][i])), _mm512_sub_ps(o[2], s(t.p[2][i]))]; let u = _mm512_mul_ps(dt(c, p), inv);
    let q = [cr(c[1], c[2], e1[1], e1[2]), cr(c[2], c[0], e1[2], e1[0]), cr(c[0], c[1], e1[0], e1[1])]; let v = _mm512_mul_ps(dt(d, q), inv); let tt = _mm512_mul_ps(dt(e2, q), inv); let z = _mm512_setzero_ps();
    (_mm512_cmp_ps_mask::<_CMP_GE_OQ>(u, z) & _mm512_cmp_ps_mask::<_CMP_GE_OQ>(v, z) & _mm512_cmp_ps_mask::<_CMP_LE_OQ>(_mm512_add_ps(u, v), s(1.0)) & _mm512_cmp_ps_mask::<_CMP_GT_OQ>(tt, s(1e-4)), u, v) }
