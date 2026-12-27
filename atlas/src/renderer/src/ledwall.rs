//! Light wall of a model: a picture in the plane of one facade (`<slug>_wall.png` + `<slug>_wall.json` beside the model).
//! The picture holds the lit content alone, black = off. A model with such a wall is drawn without windows and without its own glow.
use crate::io::{es, Res};
use crate::util::V3;
use std::path::Path;

pub struct LedWall { o: [f32; 3], d: (f32, f32), len: f32, h: f32, pub night: f32, pub day: f32, nx: usize, ny: usize, /* sums over all cells left of and above a corner, for exact means over any window */ sum: Vec<[f64; 3]> }
impl LedWall {
    pub fn load(png: &Path) -> Res<LedWall> {
        let c = png.display().to_string(); let j: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(png.with_extension("json")).map_err(es(&c))?).map_err(es(&c))?;
        let p = |k: &str| [0, 1, 2].map(|i| j[k][i].as_f64().unwrap_or(0.0) as f32); let (a, b) = (p("p0"), p("p1")); let (dx, dy) = (b[0] - a[0], b[1] - a[1]); let len = (dx * dx + dy * dy).sqrt(); let h = j["top"].as_f64().unwrap_or(0.0) as f32 - a[2]; if len < 1.0 || h < 1.0 { return Err(format!("{c}: bad frame")) }
        let mut d = png::Decoder::new(std::io::BufReader::new(std::fs::File::open(png).map_err(es(&c))?)); d.set_transformations(png::Transformations::normalize_to_color8()); let mut r = d.read_info().map_err(es(&c))?; let mut px = vec![0u8; r.output_buffer_size().ok_or("png size")?]; let f = r.next_frame(&mut px).map_err(es(&c))?;
        let (w, hh, n) = (f.width as usize, f.height as usize, f.color_type.samples()); if n < 3 { return Err(format!("{c}: not RGB")) } let lin: Vec<f64> = (0..256).map(|v| { let v = v as f64 / 255.0; if v <= 0.04045 { v / 12.92 } else { ((v + 0.055) / 1.055).powf(2.4) } }).collect();
        let k = (w as f32 / len * 0.1).round().max(1.0) as usize; let (nx, ny) = (w / k, hh / k); let mut sum = vec![[0f64; 3]; (nx + 1) * (ny + 1)];
        for y in 0..ny { let mut row = [0f64; 3]; for x in 0..nx { for v in 0..k { for u in 0..k { let q = ((y * k + v) * w + x * k + u) * n; for (r, p) in row.iter_mut().zip(&px[q..q + 3]) { *r += lin[*p as usize] / (k * k) as f64 } } } let up = sum[y * (nx + 1) + x + 1]; sum[(y + 1) * (nx + 1) + x + 1] = [0, 1, 2].map(|i| up[i] + row[i]) } }
        Ok(LedWall { o: a, d: (dx / len, dy / len), len, h, night: j["night"].as_f64().unwrap_or(0.5) as f32, day: j["day"].as_f64().unwrap_or(0.11) as f32, nx, ny, sum })
    }
    /// mean of the picture over `fw` x `fh` metres round a point of the model; `n` = unit normal there
    pub fn at(&self, p: V3, n: V3, fw: f32, fh: f32) -> V3 {
        let (x, y) = (p.0 - self.o[0], p.1 - self.o[1]); let off = x * self.d.1 - y * self.d.0; if off.abs() > 1.2 || (n.0 * self.d.1 - n.1 * self.d.0).abs() < 0.8 { return V3::default() } let (s, t) = (x * self.d.0 + y * self.d.1, self.h - (p.2 - self.o[2])); if s < 0.0 || t < 0.0 || s > self.len || t > self.h { return V3::default() }
        let (kx, ky) = (self.nx as f32 / self.len, self.ny as f32 / self.h); let f = |c: f32, w: f32, n: usize| { let a = (c - w * 0.5).max(0.0); let b = (c + w * 0.5).min(n as f32); (a.min(b - 0.01), b) }; let (x0, x1) = f(s * kx, (fw * kx).max(1.0), self.nx); let (y0, y1) = f(t * ky, (fh * ky).max(1.0), self.ny);
        let g = |x: f32, y: f32| { let (i, j) = ((x as usize).min(self.nx - 1), (y as usize).min(self.ny - 1)); let (u, v) = ((x - i as f32) as f64, (y - j as f32) as f64); let q = |i: usize, j: usize| self.sum[j * (self.nx + 1) + i]; let (a, b, c, d) = (q(i, j), q(i + 1, j), q(i, j + 1), q(i + 1, j + 1)); [0, 1, 2].map(|k| (a[k] * (1.0 - u) + b[k] * u) * (1.0 - v) + (c[k] * (1.0 - u) + d[k] * u) * v) };
        let (a, b, c, d) = (g(x0, y0), g(x1, y0), g(x0, y1), g(x1, y1)); let m = 1.0 / ((x1 - x0) as f64 * (y1 - y0) as f64); let o = [0, 1, 2].map(|k| ((d[k] - b[k] - c[k] + a[k]) * m).max(0.0) as f32); V3(o[0], o[1], o[2])
    }
}
