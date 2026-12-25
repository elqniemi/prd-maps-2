//! façade photographs: the JPEG of the model is read when the first ray meets it and kept as 4 x 4 blocks of 8 bytes (two colours, 16 two-bit steps)
use std::sync::{atomic::*, OnceLock};
/// processor time spent on reading photographs, microseconds
pub static TIME: AtomicU64 = AtomicU64::new(0);
extern "C" { fn clock_gettime(c: i32, t: *mut [i64; 2]) -> i32; }
fn now() -> u64 { let mut t = [0i64; 2]; unsafe { clock_gettime(3, &mut t) }; t[0] as u64 * 1_000_000 + t[1] as u64 / 1000 }
pub struct Tex { src: String, red: usize, d: OnceLock<(usize, usize, usize, Vec<[u16; 4]>)> }
fn pk(c: [i32; 3]) -> u16 { let q = |v: i32, n: i32| ((v.clamp(0, 255) * n + 127) / 255) as u16; q(c[0], 31) << 11 | q(c[1], 63) << 5 | q(c[2], 31) }
fn up(c: u16) -> [i32; 3] { let (r, g, b) = ((c >> 11) as i32, (c >> 5 & 63) as i32, (c & 31) as i32); [r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2] }
fn block(p: &[[i32; 3]; 16]) -> [u16; 4] {
    let mut m = [0i32; 3]; for q in p { for k in 0..3 { m[k] += q[k] } } let mut cv = [0i64; 6]; for q in p { let d = [q[0] * 16 - m[0], q[1] * 16 - m[1], q[2] * 16 - m[2]].map(|v| v as i64); cv[0] += d[0] * d[0]; cv[1] += d[1] * d[1]; cv[2] += d[2] * d[2]; cv[3] += d[0] * d[1]; cv[4] += d[0] * d[2]; cv[5] += d[1] * d[2] }
    let mut a = [0.299f32, 0.587, 0.114]; for _ in 0..3 { let c = cv.map(|v| v as f32); let b = [c[0] * a[0] + c[3] * a[1] + c[4] * a[2], c[3] * a[0] + c[1] * a[1] + c[5] * a[2], c[4] * a[0] + c[5] * a[1] + c[2] * a[2]]; let l = (b[0] * b[0] + b[1] * b[1] + b[2] * b[2]).sqrt(); if l < 1.0 { break } a = b.map(|v| v / l) }
    let (mut lo, mut hi) = (f32::MAX, f32::MIN); let t = p.map(|q| { let t = q[0] as f32 * a[0] + q[1] as f32 * a[1] + q[2] as f32 * a[2]; lo = lo.min(t); hi = hi.max(t); t }); let mm = m.map(|v| v as f32 / 16.0); let t0 = mm[0] * a[0] + mm[1] * a[1] + mm[2] * a[2]; let ins = (hi - lo) / 20.0; let at = |t: f32| [0, 1, 2].map(|k| (mm[k] + a[k] * (t - t0)).round() as i32); let (c0, c1) = (pk(at(lo + ins)), pk(at(hi - ins)));
    let s = 3.0 / (hi - lo - 2.0 * ins).max(1e-3); let mut ix = 0u32; for (i, t) in t.iter().enumerate() { ix |= (((t - lo - ins) * s).round().clamp(0.0, 3.0) as u32) << (2 * i) } [c0, c1, ix as u16, (ix >> 16) as u16]
}
impl Tex {
    pub fn new(src: &str, red: usize) -> Tex { Tex { src: src.to_string(), red: red.max(1), d: OnceLock::new() } }
    fn load(&self) -> (usize, usize, usize, Vec<[u16; 4]>) {
        let o = zune_jpeg::zune_core::options::DecoderOptions::default().jpeg_set_out_colorspace(zune_jpeg::zune_core::colorspace::ColorSpace::RGB); let b = std::fs::read(&self.src).unwrap_or_default(); let mut j = zune_jpeg::JpegDecoder::new_with_options(&b[..], o); let (Ok(p), Some((w, h))) = (j.decode(), j.dimensions()) else { eprintln!("  photograph {} cannot be read", self.src); return (4, 4, 1, vec![[0x8410, 0x8410, 0, 0]]) };
        let r = self.red; let (nw, nh) = ((w / r).max(1), (h / r).max(1)); let bw = nw.div_ceil(4); let mut o = Vec::with_capacity(bw * nh.div_ceil(4)); let px = |x: usize, y: usize| -> [i32; 3] { let (x, y) = (x.min(nw - 1) * r, y.min(nh - 1) * r); let mut s = [0i32; 3]; let mut n = 0; for v in y..(y + r).min(h) { for u in x..(x + r).min(w) { let k = (v * w + u) * 3; for c in 0..3 { s[c] += p[k + c] as i32 } n += 1 } } s.map(|v| (v + n / 2) / n.max(1)) };
        for y in (0..nh).step_by(4) { for x in (0..nw).step_by(4) { let mut q = [[0; 3]; 16]; for i in 0..16 { q[i] = px(x + (i & 3), y + (i >> 2)) } o.push(block(&q)) } } (nw, nh, bw, o)
    }
    /// texel for a position 0..1, jittered by up to half a texel
    pub fn get(&self, u: f32, v: f32, j: (f32, f32)) -> [f32; 3] { let (w, h, bw, d) = self.d.get_or_init(|| { let t = now(); let r = self.load(); TIME.fetch_add(now() - t, Ordering::Relaxed); r }); let x = ((u * *w as f32 + j.0 - 0.5).max(0.0) as usize).min(w - 1); let y = ((v * *h as f32 + j.1 - 0.5).max(0.0) as usize).min(h - 1); let b = &d[(y >> 2) * bw + (x >> 2)]; let i = ((b[2] as u32 | (b[3] as u32) << 16) >> (2 * ((y & 3) << 2 | x & 3)) & 3) as i32; let (p, q) = (up(b[0]), up(b[1])); [0, 1, 2].map(|k| (p[k] * (3 - i) + q[k] * i) as f32 / 765.0) }
}
