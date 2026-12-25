//! vectors, random numbers, colour helpers
use std::ops::*;
#[derive(Clone, Copy, Debug, Default, PartialEq)] #[repr(C)] pub struct V3 { pub x: f32, pub y: f32, pub z: f32 }
#[inline(always)] pub const fn v3(x: f32, y: f32, z: f32) -> V3 { V3 { x, y, z } }
pub const O3: V3 = v3(0.0, 0.0, 0.0); pub const I3: V3 = v3(1.0, 1.0, 1.0); pub const PI: f32 = std::f32::consts::PI;
impl Add for V3 { type Output = V3; #[inline(always)] fn add(self, o: V3) -> V3 { v3(self.x + o.x, self.y + o.y, self.z + o.z) } }
impl Sub for V3 { type Output = V3; #[inline(always)] fn sub(self, o: V3) -> V3 { v3(self.x - o.x, self.y - o.y, self.z - o.z) } }
impl Mul<f32> for V3 { type Output = V3; #[inline(always)] fn mul(self, o: f32) -> V3 { v3(self.x * o, self.y * o, self.z * o) } }
impl Mul<V3> for V3 { type Output = V3; #[inline(always)] fn mul(self, o: V3) -> V3 { v3(self.x * o.x, self.y * o.y, self.z * o.z) } }
impl Div<f32> for V3 { type Output = V3; #[inline(always)] fn div(self, o: f32) -> V3 { self * (1.0 / o) } }
impl Neg for V3 { type Output = V3; #[inline(always)] fn neg(self) -> V3 { v3(-self.x, -self.y, -self.z) } }
impl AddAssign for V3 { #[inline(always)] fn add_assign(&mut self, o: V3) { *self = *self + o } }
impl MulAssign<f32> for V3 { #[inline(always)] fn mul_assign(&mut self, o: f32) { *self = *self * o } }
impl MulAssign<V3> for V3 { #[inline(always)] fn mul_assign(&mut self, o: V3) { *self = *self * o } }
impl V3 {
    #[inline(always)] pub fn dot(self, o: V3) -> f32 { self.x * o.x + self.y * o.y + self.z * o.z }
    #[inline(always)] pub fn cross(self, o: V3) -> V3 { v3(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x) }
    #[inline(always)] pub fn len(self) -> f32 { self.dot(self).sqrt() } #[inline(always)] pub fn norm(self) -> V3 { self * (1.0 / self.dot(self).max(1e-30).sqrt()) }
    #[inline(always)] pub fn mix(self, o: V3, t: f32) -> V3 { self * (1.0 - t) + o * t } #[inline(always)] pub fn maxc(self) -> f32 { self.x.max(self.y).max(self.z) }
    #[inline(always)] pub fn lum(self) -> f32 { 0.2126 * self.x + 0.7152 * self.y + 0.0722 * self.z } #[inline(always)] pub fn a(self) -> [f32; 3] { [self.x, self.y, self.z] }
    #[inline(always)] pub fn min(self, o: V3) -> V3 { v3(self.x.min(o.x), self.y.min(o.y), self.z.min(o.z)) } #[inline(always)] pub fn max(self, o: V3) -> V3 { v3(self.x.max(o.x), self.y.max(o.y), self.z.max(o.z)) }
    pub fn exp(self) -> V3 { v3(self.x.exp(), self.y.exp(), self.z.exp()) } pub fn ok(self) -> bool { self.x.is_finite() && self.y.is_finite() && self.z.is_finite() }
}
#[inline(always)] pub fn vf(a: [f32; 3]) -> V3 { v3(a[0], a[1], a[2]) }
#[inline(always)] pub fn mixf(a: f32, b: f32, t: f32) -> f32 { a + (b - a) * t }
#[inline(always)] pub fn smooth(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
#[inline(always)] pub fn basis(n: V3) -> (V3, V3) { let s = 1f32.copysign(n.z); let a = -1.0 / (s + n.z); let b = n.x * n.y * a; (v3(1.0 + s * n.x * n.x * a, s * b, -s * n.x), v3(b, s + n.y * n.y * a, -n.y)) }
#[inline(always)] pub fn hash(mut x: u32) -> u32 { x ^= x >> 16; x = x.wrapping_mul(0x7feb352d); x ^= x >> 15; x = x.wrapping_mul(0x846ca68b); x ^ (x >> 16) }
#[inline(always)] pub fn h2(a: u32, b: u32) -> u32 { hash(a ^ b.wrapping_mul(0x9e3779b9).rotate_left(7).wrapping_add(0x3c6ef372)) }
#[inline(always)] pub fn h3(a: u32, b: u32, c: u32) -> u32 { h2(h2(a, b), c) }
#[inline(always)] pub fn f01(h: u32) -> f32 { (h >> 8) as f32 * (1.0 / 16777216.0) }
/// uniform 0..1 from a seed and a running index
#[inline(always)] pub fn rnd(s: u32, k: u32) -> f32 { f01(h2(s, k)) }
#[inline(always)] pub fn s2l(c: f32) -> f32 { if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) } }
#[inline(always)] pub fn l2s(c: f32) -> f32 { if c <= 0.0031308 { c * 12.92 } else { 1.055 * c.powf(1.0 / 2.4) - 0.055 } }
pub fn hx(c: u32) -> V3 { v3(s2l((c >> 16 & 255) as f32 / 255.0), s2l((c >> 8 & 255) as f32 / 255.0), s2l((c & 255) as f32 / 255.0)) }
pub fn vnoise(x: f32, y: f32, s: u32) -> f32 { let (i, j) = (x.floor(), y.floor()); let (u, v) = (x - i, y - j); let (u, v) = (u * u * (3.0 - 2.0 * u), v * v * (3.0 - 2.0 * v)); let (i, j) = (i as i32 as u32, j as i32 as u32); let g = |a: u32, b: u32| f01(h3(i.wrapping_add(a), j.wrapping_add(b), s)); mixf(mixf(g(0, 0), g(1, 0), u), mixf(g(0, 1), g(1, 1), u), v) }
/// padded 2D Sobol points with hash based Owen scrambling (Burley 2020)
pub struct Rng { seed: u32, idx: u32, dim: u32, spare: Option<f32> }
#[inline(always)] fn lk(mut x: u32, s: u32) -> u32 { x = x.wrapping_add(s); x ^= x.wrapping_mul(0x6c50b47c); x ^= x.wrapping_mul(0xb82f1e52); x ^= x.wrapping_mul(0xc7afe638); x ^= x.wrapping_mul(0x8d22f6e6); x }
#[inline(always)] fn owen(x: u32, s: u32) -> u32 { lk(x.reverse_bits(), s).reverse_bits() }
#[inline(always)] fn sob1(mut i: u32) -> u32 { let mut r = 0u32; let mut v = 1u32 << 31; while i != 0 { if i & 1 != 0 { r ^= v } i >>= 1; v ^= v >> 1 } r }
impl Rng {
    pub fn new(px: u32, py: u32, s: u32) -> Rng { Rng { seed: h3(px, py, 0x51ed), idx: s, dim: 0, spare: None } }
    pub fn skip(mut self, n: u32) -> Rng { self.dim += n; self }
    #[inline] pub fn d2(&mut self) -> (f32, f32) { let s = h2(self.seed, self.dim); self.dim += 1; let i = owen(self.idx, s); let a = owen(i.reverse_bits(), hash(s ^ 0xa511)); let b = owen(sob1(i), hash(s ^ 0x63d8)); (f01(a), f01(b)) }
    #[inline] pub fn f(&mut self) -> f32 { if let Some(v) = self.spare.take() { return v } let (a, b) = self.d2(); self.spare = Some(b); a }
}
#[inline(always)] pub fn cos_hemi(n: V3, u: (f32, f32)) -> V3 { let r = u.0.sqrt(); let (s, c) = (2.0 * PI * u.1).sin_cos(); let (t, b) = basis(n); (t * (r * c) + b * (r * s) + n * (1.0 - u.0).max(0.0).sqrt()).norm() }
