//! Parallel-projection views and column-major z-buffer rasterisation.
//! One rasteriser serves the page view, the sun view (shadow map) and the plan view (sky visibility).
//! Model space: (u, g, Z): u = page-right, g = ground distance along the view, Z = exaggerated height. Nearer to the eye = larger Z.
#[derive(Clone, Copy, Debug)]
pub struct Proj { pub c: f64, pub n: f64, pub sp: f64, pub cp: f64 }
impl Proj {
    pub fn new(heading: f64, phi: f64) -> Proj { let (h, p) = (heading.to_radians(), phi.to_radians()); Proj { c: h.cos(), n: h.sin(), sp: p.sin(), cp: if phi >= 90.0 { 0.0 } else { p.cos() } } }
    #[inline(always)] pub fn ug(&self, x: f64, y: f64) -> (f64, f64) { (x * self.c - y * self.n, x * self.n + y * self.c) }
    #[inline(always)] pub fn xy(&self, u: f64, g: f64) -> (f64, f64) { (u * self.c + g * self.n, -u * self.n + g * self.c) }
    #[inline(always)] pub fn v(&self, g: f64, z: f64) -> f64 { g * self.sp + z * self.cp }
}
#[derive(Clone, Copy, Debug)]
pub struct View { pub p: Proj, pub ds: f64, pub ou: f64, pub ov: f64, pub ix0: i64, pub iy0: i64, pub nx: usize, pub ny: usize }
impl View {
    #[inline(always)] pub fn sx(&self, u: f64) -> f64 { (u - self.ou) / self.ds - self.ix0 as f64 }
    #[inline(always)] pub fn sy(&self, v: f64) -> f64 { (v - self.ov) / self.ds - self.iy0 as f64 }
    #[inline(always)] pub fn u(&self, i: usize) -> f64 { self.ou + (self.ix0 + i as i64) as f64 * self.ds + 0.5 * self.ds }
    #[inline(always)] pub fn v(&self, j: usize) -> f64 { self.ov + (self.iy0 + j as i64) as f64 * self.ds + 0.5 * self.ds }
    pub fn xy2s(&self, x: f64, y: f64, z: f64) -> (f64, f64) { let (u, g) = self.p.ug(x, y); (self.sx(u), self.sy(self.p.v(g, z))) }
    /// view covering a u,v box, snapped to multiples of `snap` samples
    pub fn cover(p: Proj, ds: f64, u0: f64, u1: f64, v0: f64, v1: f64, snap: i64) -> View {
        let f = |a: f64| (a / ds / snap as f64).floor() as i64 * snap; let c = |a: f64| (a / ds / snap as f64).ceil() as i64 * snap; let (a, b, e, d) = (f(u0), c(u1), f(v0), c(v1));
        View { p, ds, ou: 0.0, ov: 0.0, ix0: a, iy0: e, nx: (b - a).max(snap) as usize, ny: (d - e).max(snap) as usize }
    }
}
pub trait Sink { fn put(&mut self, i: usize, z: f32, prim: u32); fn dims(&self) -> (usize, usize); }
pub const EMPTY: f32 = -1e9;
pub struct VisBuf { pub nx: usize, pub ny: usize, pub z: Vec<f32>, pub p: Vec<u32> }
impl VisBuf { pub fn new(nx: usize, ny: usize) -> Self { VisBuf { nx, ny, z: vec![EMPTY; nx * ny], p: vec![0; nx * ny] } } }
impl Sink for VisBuf {
    #[inline(always)] fn put(&mut self, i: usize, z: f32, prim: u32) { unsafe { let q = self.z.get_unchecked_mut(i); if z > *q { *q = z; *self.p.get_unchecked_mut(i) = prim; } } }
    #[inline(always)] fn dims(&self) -> (usize, usize) { (self.nx, self.ny) }
}
pub struct ZBuf { pub nx: usize, pub ny: usize, pub z: Vec<f32> }
impl ZBuf { pub fn new(nx: usize, ny: usize) -> Self { ZBuf { nx, ny, z: vec![EMPTY; nx * ny] } } }
/// a sink with a window cut out of it
pub struct Holed<'a, S: Sink> { pub s: &'a mut S, pub hole: &'a [bool] }
impl<S: Sink> Sink for Holed<'_, S> {
    #[inline(always)] fn put(&mut self, i: usize, z: f32, prim: u32) { if !self.hole[i] { self.s.put(i, z, prim) } }
    #[inline(always)] fn dims(&self) -> (usize, usize) { self.s.dims() }
}
impl Sink for ZBuf {
    #[inline(always)] fn put(&mut self, i: usize, z: f32, _p: u32) { unsafe { let q = self.z.get_unchecked_mut(i); if z > *q { *q = z } } }
    #[inline(always)] fn dims(&self) -> (usize, usize) { (self.nx, self.ny) }
}
/// scan-converts rings (sample coords) column by column; calls f(col, row0, row1) for each inside span
pub struct Filler { x: Vec<(i32, f64)>, cnt: Vec<u32> }
impl Filler {
    pub fn new() -> Self { Filler { x: vec![], cnt: vec![] } }
    pub fn begin(&mut self) { self.x.clear() }
    #[inline] pub fn edge(&mut self, a: (f64, f64), b: (f64, f64), nx: usize) {
        let (a, b) = if a.0 <= b.0 { (a, b) } else { (b, a) }; let i0 = (a.0 - 0.5).ceil().max(0.0); let i1 = (b.0 - 0.5).ceil().min(nx as f64); if i0 >= i1 { return }
        let k = (b.1 - a.1) / (b.0 - a.0); let mut i = i0 as i32; let e = i1 as i32; while i < e { self.x.push((i, a.1 + (i as f64 + 0.5 - a.0) * k)); i += 1 }
    }
    pub fn ring(&mut self, p: &[(f64, f64)], nx: usize) { let n = p.len(); if n < 3 { return } let mut a = p[n - 1]; for &b in p { self.edge(a, b, nx); a = b } }
    pub fn end(&mut self, ny: usize, mut f: impl FnMut(usize, usize, usize)) {
        if self.x.len() < 2 { return }
        let _ = &self.cnt; self.x.sort_unstable_by(|a, b| a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)));
        let mut k = 0; while k + 1 < self.x.len() { let (a, b) = (self.x[k], self.x[k + 1]); if a.0 != b.0 { k += 1; continue }
            let j0 = (a.1 - 0.5).ceil().max(0.0); let j1 = (b.1 - 0.5).ceil().min(ny as f64); if j0 < j1 { f(a.0 as usize, j0 as usize, j1 as usize) } k += 2 }
    }
}
/// Z over sample coords: z = z0 + zx*sx + zy*sy
#[derive(Clone, Copy, Debug)] pub struct ZPlane { pub z0: f64, pub zx: f64, pub zy: f64 }
impl View {
    /// plane Z = a*u + b*g + c seen in this view; None if it faces away
    pub fn plane(&self, a: f64, b: f64, c: f64) -> Option<ZPlane> {
        let p = &self.p; let d = 1.0 + b * p.cp / p.sp; if d <= 1e-6 { return None }
        // Z*d = a u + b v/sp + c ; u = ou+(ix0+sx)ds ...
        let (ax, by) = (a / d, b / p.sp / d); let u0 = self.ou + self.ix0 as f64 * self.ds; let v0 = self.ov + self.iy0 as f64 * self.ds;
        Some(ZPlane { z0: ax * u0 + by * v0 + c / d, zx: ax * self.ds, zy: by * self.ds })
    }
    pub fn fill<S: Sink>(&self, s: &mut S, fl: &mut Filler, z: ZPlane, prim: u32) { let (_, ny) = s.dims(); fl.end(ny, |i, a, b| { let zc = z.z0 + z.zx * (i as f64 + 0.5); for j in a..b { s.put(i * ny + j, (zc + z.zy * (j as f64 + 0.5)) as f32, prim) } }) }
    /// vertical wall a→b (u,g) with linear bottom/top; optional ceiling function of (u,g)
    pub fn wall<S: Sink>(&self, s: &mut S, a: (f64, f64), b: (f64, f64), za: (f64, f64), zb: (f64, f64), prim: u32, ceil: Option<&dyn Fn(f64, f64) -> f64>) {
        let (nx, ny) = s.dims(); let p = &self.p; if p.cp < 1e-6 { return }
        let (a, b, za, zb) = if a.0 <= b.0 { (a, b, za, zb) } else { (b, a, zb, za) }; let (x0, x1) = (self.sx(a.0), self.sx(b.0)); let i0 = (x0 - 0.5).ceil().max(0.0); let i1 = (x1 - 0.5).ceil().min(nx as f64); if i0 >= i1 { return }
        let k = 1.0 / (x1 - x0); let kz = self.ds / p.cp; let v0 = self.ov + self.iy0 as f64 * self.ds; let mut i = i0 as usize; while (i as f64) < i1 {
            let t = (i as f64 + 0.5 - x0) * k; let g = a.1 + (b.1 - a.1) * t; let lo = za.0 + (zb.0 - za.0) * t; let mut hi = za.1 + (zb.1 - za.1) * t; if let Some(f) = ceil { hi = hi.min(f(a.0 + (b.0 - a.0) * t, g)) }
            let j0 = (self.sy(p.v(g, lo)) - 0.5).ceil().max(0.0); let j1 = (self.sy(p.v(g, hi)) - 0.5).ceil().min(ny as f64); let zc = (v0 + 0.5 * self.ds - g * p.sp) / p.cp;
            let mut j = j0 as usize; while (j as f64) < j1 { s.put(i * ny + j, (zc + j as f64 * kz) as f32, prim); j += 1 } i += 1
        }
    }
    /// ellipsoid centre (u,g,Z), horizontal radius r, vertical radius rz
    #[inline] pub fn ball<S: Sink>(&self, s: &mut S, u: f64, g: f64, z: f64, r: f64, rz: f64, prim: u32) {
        let (nx, ny) = s.dims(); let p = &self.p; let vr = ((r * p.sp).powi(2) + (rz * p.cp).powi(2)).sqrt(); let (cx, cy) = (self.sx(u), self.sy(p.v(g, z))); let (rx, ry) = (r / self.ds, vr / self.ds);
        let i0 = (cx - rx - 0.5).ceil().max(0.0); let i1 = (cx + rx - 0.5).ceil().min(nx as f64); if i0 >= i1 || cy + ry < 0.0 || cy - ry > ny as f64 { return }
        let isr = 1.0 / (p.sp * p.sp * r * r); let a = p.cp * p.cp * isr + 1.0 / (rz * rz); let ia = 1.0 / a; let mut i = i0 as usize; while (i as f64) < i1 {
            let dx = (i as f64 + 0.5 - cx) / rx; let k = 1.0 - dx * dx; if k > 0.0 { let h = ry * k.sqrt(); let j0 = (cy - h - 0.5).ceil().max(0.0) as usize; let j1 = (cy + h - 0.5).ceil().min(ny as f64); let mut j = j0; while (j as f64) < j1 {
                let dv = (j as f64 + 0.5 - cy) * self.ds; let b = -dv * p.cp * isr; let c = dv * dv * isr - k; let w = (-b + (b * b - a * c).max(0.0).sqrt()) * ia; s.put(i * ny + j, (z + w) as f32, prim); j += 1 } } i += 1 }
    }
    /// triangle in model space
    #[inline] pub fn tri<S: Sink>(&self, s: &mut S, t: [[f64; 3]; 3], prim: u32, two_sided: bool) { tri_s(s, t.map(|a| [self.sx(a[0]), self.sy(self.p.v(a[1], a[2])), a[2]]), prim, two_sided) }
    /// linear map from (x, y, Z) in world metres to samples: columns sx, sy as [x, y, Z, 1]
    pub fn lin(&self) -> [[f64; 4]; 2] { let p = &self.p; let k = 1.0 / self.ds; [[p.c * k, -p.n * k, 0.0, -self.ou * k - self.ix0 as f64], [p.n * p.sp * k, p.c * p.sp * k, p.cp * k, -self.ov * k - self.iy0 as f64]] }
}
/// triangle with corners in samples (sx, sy) and height Z
#[inline] pub fn tri_s<S: Sink>(s: &mut S, q: [[f64; 3]; 3], prim: u32, two_sided: bool) {
    let xm = q[0][0].min(q[1][0]).min(q[2][0]); let xx = q[0][0].max(q[1][0]).max(q[2][0]); let i0 = (xm - 0.5).ceil().max(0.0); let i1 = (xx - 0.5).ceil(); if i0 >= i1 { return } let ym = q[0][1].min(q[1][1]).min(q[2][1]); let yx = q[0][1].max(q[1][1]).max(q[2][1]); let ya = (ym - 0.5).ceil().max(0.0); let yb = (yx - 0.5).ceil(); if ya >= yb { return }
    let (nx, ny) = s.dims(); let (i1, yb) = (i1.min(nx as f64), yb.min(ny as f64)); if i0 >= i1 || ya >= yb { return } let d = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1]); if d == 0.0 || (d < 0.0 && !two_sided) { return }
    let (z1, z2) = (q[1][2] - q[0][2], q[2][2] - q[0][2]); let id = 1.0 / d; let zx = (z1 * (q[2][1] - q[0][1]) - z2 * (q[1][1] - q[0][1])) * id; let zy = (z2 * (q[1][0] - q[0][0]) - z1 * (q[2][0] - q[0][0])) * id;
    // edges from left to right: x range, start, slope
    let e = [(0, 1), (1, 2), (2, 0)].map(|(a, b)| { let (a, b) = if q[a][0] <= q[b][0] { (q[a], q[b]) } else { (q[b], q[a]) }; (a[0], b[0], a[1], (b[1] - a[1]) / (b[0] - a[0])) });
    for i in i0 as usize..i1 as usize { let xc = i as f64 + 0.5; let (mut lo, mut hi) = (f64::MAX, f64::MIN); for (a, b, y, k) in e { if a <= xc && xc < b { let y = y + k * (xc - a); lo = lo.min(y); hi = hi.max(y) } }
        if lo < hi { let j0 = (lo - 0.5).ceil().max(0.0) as usize; let j1 = (hi - 0.5).ceil().min(ny as f64); if j1 <= j0 as f64 { continue } let zc = q[0][2] + (xc - q[0][0]) * zx - q[0][1] * zy; for j in j0..j1 as usize { s.put(i * ny + j, (zc + (j as f64 + 0.5) * zy) as f32, prim) } } }
}
