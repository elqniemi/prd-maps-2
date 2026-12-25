//! small vector maths, hashes and the sample sequence
use std::arch::x86_64::*;
pub type V = [f32; 3];
#[inline(always)] pub fn add(a: V, b: V) -> V { [a[0]+b[0], a[1]+b[1], a[2]+b[2]] }
#[inline(always)] pub fn sub(a: V, b: V) -> V { [a[0]-b[0], a[1]-b[1], a[2]-b[2]] }
#[inline(always)] pub fn mul(a: V, s: f32) -> V { [a[0]*s, a[1]*s, a[2]*s] }
#[inline(always)] pub fn mm(a: V, b: V) -> V { [a[0]*b[0], a[1]*b[1], a[2]*b[2]] }
#[inline(always)] pub fn dot(a: V, b: V) -> f32 { a[0]*b[0]+a[1]*b[1]+a[2]*b[2] }
#[inline(always)] pub fn cross(a: V, b: V) -> V { [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]] }
#[inline(always)] pub fn norm(a: V) -> V { let l = dot(a, a).sqrt().max(1e-20); mul(a, 1.0/l) }
pub struct Rng(pub u32);
impl Rng { #[inline(always)] pub fn f(&mut self) -> f32 { let s = self.0; self.0 = s.wrapping_mul(747796405).wrapping_add(2891336453); let w = ((s >> ((s >> 28)+4)) ^ s).wrapping_mul(277803737); (((w >> 22) ^ w) >> 8) as f32*(1.0/16777216.0) } }
#[inline(always)] pub fn hash(a: u32) -> u32 { let mut x = a; x ^= x >> 16; x = x.wrapping_mul(0x7feb352d); x ^= x >> 15; x = x.wrapping_mul(0x846ca68b); x ^ (x >> 16) }
/// sine and cosine of 2 pi u, u in 0..1
#[inline(always)] pub fn circle(u: f32) -> (f32, f32) { let q = (u*4.0).floor(); let x = (u*4.0-q)*1.5707963-0.78539816; let x2 = x*x; let s = x*(1.0+x2*(-0.16666667+x2*(0.008333331+x2*(-0.00019840874)))); let c = 1.0+x2*(-0.5+x2*(0.041666638+x2*(-0.0013888378+x2*0.0000247)));
    let (s, c) = ((s+c)*0.70710678, (c-s)*0.70710678); match q as i32 & 3 { 0 => (s, c), 1 => (c, -s), 2 => (-s, -c), _ => (-c, s) } }
/// Owen-scrambled Sobol pairs along a Morton curve: neighbouring pixels share one well spread set, which the filter then averages
pub struct Seq { t: [[u32; 256]; 4] }
#[inline(always)] fn lk(mut x: u32, s: u32) -> u32 { x = x.wrapping_add(s); x ^= x.wrapping_mul(0x6c50b47c); x ^= x.wrapping_mul(0xb82f1e52); x ^= x.wrapping_mul(0xc7afe638); x ^ x.wrapping_mul(0x8d22f6e6) }
#[inline(always)] fn owen(x: u32, s: u32) -> u32 { lk(x.reverse_bits(), s).reverse_bits() }
impl Seq {
    pub fn new() -> Self { let mut t = [[0u32; 256]; 4]; for k in 0..4 { for i in 0..256u32 { let (mut n, mut v, mut r) = (i << (8*k), 1u32 << 31, 0u32); while n != 0 { if n & 1 != 0 { r ^= v; } n >>= 1; v ^= v >> 1; } t[k][i as usize] = r; } } Seq { t } }
    #[inline(always)] pub fn index(x: u32, y: u32, n: u32, s: u32) -> u32 { let e = |v: u32| { let mut v = v & 0xffff; v = (v|(v << 8)) & 0x00ff00ff; v = (v|(v << 4)) & 0x0f0f0f0f; v = (v|(v << 2)) & 0x33333333; (v|(v << 1)) & 0x55555555 }; (e(x)|(e(y) << 1)).wrapping_mul(n).wrapping_add(s) }
    #[inline(always)] pub fn get(&self, i: u32, dim: u32) -> (f32, f32) { let h = hash(dim.wrapping_mul(0x9e3779b9)+77); let i = owen(i, h); let y = self.t[0][(i & 255) as usize]^self.t[1][(i >> 8 & 255) as usize]^self.t[2][(i >> 16 & 255) as usize]^self.t[3][(i >> 24) as usize]; let b = owen(y, hash(h ^ 2)); 
        ((owen(i.reverse_bits(), hash(h ^ 3)) >> 8) as f32*(1.0/16777216.0), (b >> 8) as f32*(1.0/16777216.0)) }
}
#[inline(always)] pub unsafe fn exp16(x: __m512) -> __m512 { let s = |v| _mm512_set1_ps(v); let y = _mm512_mul_ps(_mm512_max_ps(x, s(-80.0)), s(1.44269504)); let k = _mm512_roundscale_ps::<8>(y); let f = _mm512_sub_ps(y, k);
    let p = _mm512_fmadd_ps(_mm512_fmadd_ps(_mm512_fmadd_ps(_mm512_fmadd_ps(_mm512_fmadd_ps(s(0.0013333558), f, s(0.009618129)), f, s(0.05550411)), f, s(0.2402265)), f, s(0.6931472)), f, s(1.0)); _mm512_scalef_ps(p, k) }
