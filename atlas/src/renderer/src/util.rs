//! small maths helpers: vectors, hashes, noise, colour
use std::ops::*;
/// fast hash for small integer keys (the default of the standard library resists attacks, which nothing here needs)
#[derive(Default, Clone, Copy)] pub struct Fx(u64);
impl std::hash::Hasher for Fx {
    #[inline] fn finish(&self) -> u64 { self.0 ^ (self.0 >> 29) }
    #[inline] fn write(&mut self, b: &[u8]) { for c in b.chunks(8) { let mut a = [0u8; 8]; a[..c.len()].copy_from_slice(c); self.write_u64(u64::from_le_bytes(a)) } }
    #[inline] fn write_u64(&mut self, v: u64) { self.0 = (self.0.rotate_left(5) ^ v).wrapping_mul(0x9e37_79b9_7f4a_7c15) }
    #[inline] fn write_u8(&mut self, v: u8) { self.write_u64(v as u64) } #[inline] fn write_u32(&mut self, v: u32) { self.write_u64(v as u64) } #[inline] fn write_i32(&mut self, v: i32) { self.write_u64(v as u32 as u64) } #[inline] fn write_i64(&mut self, v: i64) { self.write_u64(v as u64) } #[inline] fn write_usize(&mut self, v: usize) { self.write_u64(v as u64) }
}
pub type HashMap<K, V> = std::collections::HashMap<K, V, std::hash::BuildHasherDefault<Fx>>;
pub type HashSet<K> = std::collections::HashSet<K, std::hash::BuildHasherDefault<Fx>>;
/// length of a vector; the C library's hypot guards against overflow and is many times slower
pub trait Hy { fn hyp(self, o: Self) -> Self; }
impl Hy for f64 { #[inline(always)] fn hyp(self, o: f64) -> f64 { (self * self + o * o).sqrt() } }
impl Hy for f32 { #[inline(always)] fn hyp(self, o: f32) -> f32 { (self * self + o * o).sqrt() } }
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct V3(pub f32, pub f32, pub f32);
impl Add for V3 { type Output = V3; #[inline(always)] fn add(self, o: V3) -> V3 { V3(self.0 + o.0, self.1 + o.1, self.2 + o.2) } }
impl Sub for V3 { type Output = V3; #[inline(always)] fn sub(self, o: V3) -> V3 { V3(self.0 - o.0, self.1 - o.1, self.2 - o.2) } }
impl Mul<f32> for V3 { type Output = V3; #[inline(always)] fn mul(self, k: f32) -> V3 { V3(self.0 * k, self.1 * k, self.2 * k) } }
impl Mul<V3> for V3 { type Output = V3; #[inline(always)] fn mul(self, o: V3) -> V3 { V3(self.0 * o.0, self.1 * o.1, self.2 * o.2) } }
impl AddAssign for V3 { #[inline(always)] fn add_assign(&mut self, o: V3) { *self = *self + o } }
impl V3 {
    #[inline(always)] pub fn dot(self, o: V3) -> f32 { self.0 * o.0 + self.1 * o.1 + self.2 * o.2 }
    #[inline(always)] pub fn norm(self) -> V3 { let l = self.dot(self).sqrt().max(1e-12); self * (1.0 / l) }
    #[inline(always)] pub fn cross(self, o: V3) -> V3 { V3(self.1 * o.2 - self.2 * o.1, self.2 * o.0 - self.0 * o.2, self.0 * o.1 - self.1 * o.0) }
    #[inline(always)] pub fn mix(self, o: V3, t: f32) -> V3 { self * (1.0 - t) + o * t }
    #[inline(always)] pub fn lum(self) -> f32 { self.0 * 0.2126 + self.1 * 0.7152 + self.2 * 0.0722 }
    #[inline(always)] pub fn sat(self, s: f32) -> V3 { let l = self.lum(); V3(l, l, l).mix(self, s) }
}
/// sRGB 0..255 hex → linear
pub const fn hex(h: u32) -> [u8; 3] { [(h >> 16) as u8, (h >> 8) as u8, h as u8] }
#[inline] pub fn s2l(c: f32) -> f32 { if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) } }
#[inline] pub fn l2s(c: f32) -> f32 { if c <= 0.0031308 { c * 12.92 } else { 1.055 * c.powf(1.0 / 2.4) - 0.055 } }
pub struct Lut { pub s2l: [f32; 256], pub l2s: Vec<f32> }
pub fn lut() -> &'static Lut {
    static L: std::sync::OnceLock<Lut> = std::sync::OnceLock::new();
    L.get_or_init(|| { let mut a = [0f32; 256]; for i in 0..256 { a[i] = s2l(i as f32 / 255.0) }
        // sqrt-spaced table for speed and accuracy in the darks
        Lut { s2l: a, l2s: (0..=4096).map(|i| { let t = i as f32 / 4096.0; l2s(t * t) * 255.0 }).collect() } })
}
#[inline] pub fn enc(c: f32) -> f32 { let t = c.clamp(0.0, 1.0).sqrt() * 4096.0; let i = (t as usize).min(4095); let l = &lut().l2s; l[i] + (l[i + 1] - l[i]) * (t - i as f32) }
#[inline] pub fn lin(c: [u8; 3]) -> V3 { let l = &lut().s2l; V3(l[c[0] as usize], l[c[1] as usize], l[c[2] as usize]) }
#[inline] pub fn hx(h: u32) -> V3 { lin(hex(h)) }

#[inline(always)] pub fn hash1(mut x: u32) -> u32 { x ^= x >> 16; x = x.wrapping_mul(0x7feb352d); x ^= x >> 15; x = x.wrapping_mul(0x846ca68b); x ^ (x >> 16) }
#[inline(always)] pub fn hash2(x: i32, y: i32, s: u32) -> u32 { hash1((x as u32).wrapping_mul(0x9E3779B1) ^ hash1((y as u32).wrapping_mul(0x85EBCA77) ^ s.wrapping_mul(0xC2B2AE3D))) }
#[inline(always)] pub fn f01(h: u32) -> f32 { (h >> 8) as f32 * (1.0 / 16777216.0) }
#[inline] pub fn rnd(seed: u32, k: u32) -> f32 { f01(hash1(seed ^ k.wrapping_mul(0x9E3779B1).wrapping_add(0x7F4A7C15))) }
#[inline(always)] pub fn smooth(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
#[inline(always)] pub fn mixf(a: f32, b: f32, t: f32) -> f32 { a + (b - a) * t }
/// value noise 0..1
#[inline] pub fn vnoise(x: f32, y: f32, s: u32) -> f32 {
    let (fx, fy) = (x.floor(), y.floor()); let (ix, iy) = (fx as i32, fy as i32); let (mut u, mut v) = (x - fx, y - fy);
    u = u * u * (3.0 - 2.0 * u); v = v * v * (3.0 - 2.0 * v);
    let a = f01(hash2(ix, iy, s)); let b = f01(hash2(ix + 1, iy, s)); let c = f01(hash2(ix, iy + 1, s)); let d = f01(hash2(ix + 1, iy + 1, s));
    let p = a + (b - a) * u; let q = c + (d - c) * u; p + (q - p) * v
}
/// eight points at once
#[inline] pub fn vnoise8(x: &[f32; 8], y: &[f32; 8], s: u32) -> [f32; 8] {
    let mut o = [0f32; 8]; let (mut ix, mut iy, mut u, mut v) = ([0i32; 8], [0i32; 8], [0f32; 8], [0f32; 8]); for k in 0..8 { let (fx, fy) = (x[k].floor(), y[k].floor()); ix[k] = fx as i32; iy[k] = fy as i32; let (a, b) = (x[k] - fx, y[k] - fy); u[k] = a * a * (3.0 - 2.0 * a); v[k] = b * b * (3.0 - 2.0 * b) }
    for k in 0..8 { let (i, j) = (ix[k], iy[k]); let a = f01(hash2(i, j, s)); let b = f01(hash2(i.wrapping_add(1), j, s)); let c = f01(hash2(i, j.wrapping_add(1), s)); let d = f01(hash2(i.wrapping_add(1), j.wrapping_add(1), s)); let p = a + (b - a) * u[k]; let q = c + (d - c) * u[k]; o[k] = p + (q - p) * v[k] } o
}
/// four corner values per octave, up to four octaves at once; same numbers as `vnoise`
#[cfg(target_feature = "avx512f")] #[inline] fn octaves(x: [f32; 4], y: [f32; 4], s: [u32; 4]) -> [f32; 4] { unsafe {
    use std::arch::x86_64::*; let (x, y) = (_mm_loadu_ps(x.as_ptr()), _mm_loadu_ps(y.as_ptr())); let (fx, fy) = (_mm_floor_ps(x), _mm_floor_ps(y)); let (ix, iy) = (_mm_cvttps_epi32(fx), _mm_cvttps_epi32(fy)); let (u, v) = (_mm_sub_ps(x, fx), _mm_sub_ps(y, fy));
    let f = |u: __m128| _mm_mul_ps(_mm_mul_ps(u, u), _mm_sub_ps(_mm_set1_ps(3.0), _mm_mul_ps(_mm_set1_ps(2.0), u))); let (u, v) = (f(u), f(v)); let one = _mm_set1_epi32(1);
    // lanes: a (x, y), b (x + 1, y), c (x, y + 1), d (x + 1, y + 1)
    let xs = { let l = _mm256_set_m128i(_mm_add_epi32(ix, one), ix); _mm512_inserti64x4::<1>(_mm512_castsi256_si512(l), l) }; let ys = _mm512_inserti64x4::<1>(_mm512_castsi256_si512(_mm256_broadcastsi128_si256(iy)), _mm256_broadcastsi128_si256(_mm_add_epi32(iy, one))); let ss = _mm512_broadcast_i32x4(_mm_loadu_si128(s.as_ptr() as *const _));
    let k = |c: u32| _mm512_set1_epi32(c as i32); let h1 = |x: __m512i| { let x = _mm512_xor_si512(x, _mm512_srli_epi32::<16>(x)); let x = _mm512_mullo_epi32(x, k(0x7feb352d)); let x = _mm512_xor_si512(x, _mm512_srli_epi32::<15>(x)); let x = _mm512_mullo_epi32(x, k(0x846ca68b)); _mm512_xor_si512(x, _mm512_srli_epi32::<16>(x)) };
    let h = h1(_mm512_xor_si512(_mm512_mullo_epi32(xs, k(0x9E3779B1)), h1(_mm512_xor_si512(_mm512_mullo_epi32(ys, k(0x85EBCA77)), _mm512_mullo_epi32(ss, k(0xC2B2AE3D)))))); let r = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_srli_epi32::<8>(h)), _mm512_set1_ps(1.0 / 16777216.0));
    let (a, b, c, d) = (_mm512_extractf32x4_ps::<0>(r), _mm512_extractf32x4_ps::<1>(r), _mm512_extractf32x4_ps::<2>(r), _mm512_extractf32x4_ps::<3>(r)); let m = |a: __m128, b: __m128, t: __m128| _mm_add_ps(a, _mm_mul_ps(_mm_sub_ps(b, a), t)); let mut o = [0f32; 4]; _mm_storeu_ps(o.as_mut_ptr(), m(m(a, b, u), m(c, d, u), v)); o
} }
#[cfg(target_feature = "avx512f")] #[inline] pub fn fbm(x: f32, y: f32, s: u32) -> f32 { let o = octaves([x, x * 2.03 + 17.1, x * 4.1 - 3.7, 0.0], [y, y * 2.03 - 5.3, y * 4.1 + 9.2, 0.0], [s, s + 1, s + 2, 0]); o[0] * 0.5 + o[1] * 0.3 + o[2] * 0.2 }
#[cfg(not(target_feature = "avx512f"))] #[inline] pub fn fbm(x: f32, y: f32, s: u32) -> f32 { vnoise(x, y, s) * 0.5 + vnoise(x * 2.03 + 17.1, y * 2.03 - 5.3, s + 1) * 0.3 + vnoise(x * 4.1 - 3.7, y * 4.1 + 9.2, s + 2) * 0.2 }
/// box-filtered periodic pulse: fraction of [x-w/2,x+w/2] where frac(x/p) in [a,b) (a<b<=1)
#[inline] pub fn pulse(x: f32, p: f32, a: f32, b: f32, w: f32) -> f32 {
    let w = (w / p).max(1e-4); let x = x / p; let i = |t: f32| { let f = t.floor(); f * (b - a) + (t - f).clamp(a, b) - a };
    ((i(x + 0.5 * w) - i(x - 0.5 * w)) / w).clamp(0.0, 1.0)
}
/// seed from a position, stable when the data files are rebuilt in another order
/// memory trace, only with ATLASR_MEM set
pub fn rss() -> usize { let s = std::fs::read_to_string("/proc/self/status").unwrap_or_default(); s.lines().find(|l| l.starts_with("RssAnon")).unwrap_or("").split_whitespace().nth(1).and_then(|k| k.parse::<usize>().ok()).unwrap_or(0) / 1024 }
pub fn mem(tag: &str) { if std::env::var_os("ATLASR_MEM").is_none() { return } let a = rss(); let c = std::fs::read_to_string("/proc/thread-self/schedstat").ok().and_then(|s| s.split_whitespace().next()?.parse::<f64>().ok()).unwrap_or(0.0); eprintln!("  mem {:5} MB {:7.2} cpu-s  {tag}", a, c / 1e9) }
pub fn seed_xy(x: f64, y: f64, salt: u32) -> u32 { hash2((x * 2.0).round() as i32, (y * 2.0).round() as i32, salt) }
