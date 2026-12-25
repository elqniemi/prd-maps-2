//! npy memmaps, npz, tiled GeoTIFF windows with a shared chunk cache
use memmap2::Mmap;
use crate::util::HashMap; use std::{fs::File, io::{BufReader, Read}, path::Path, sync::{Arc, Mutex}};
pub type Res<T> = Result<T, String>;
pub fn es<E: std::fmt::Display>(c: &str) -> impl Fn(E) -> String + '_ { move |e| format!("{c}: {e}") }

pub struct NpyHead { pub off: usize, pub descr: String, pub shape: Vec<usize>, pub fortran: bool }
pub fn npy_head(b: &[u8]) -> Res<NpyHead> {
    if b.len() < 12 || &b[..6] != b"\x93NUMPY" { return Err("not npy".into()) }
    let (n, o) = if b[6] == 1 { (u16::from_le_bytes([b[8], b[9]]) as usize, 10) } else { (u32::from_le_bytes([b[8], b[9], b[10], b[11]]) as usize, 12) };
    let h = String::from_utf8_lossy(b.get(o..o + n).ok_or("short npy header")?).to_string();
    let after = |k: &str| h.find(&format!("'{k}':")).map(|i| h[i + k.len() + 3..].trim_start().to_string()).unwrap_or_default();
    let d = after("descr");
    let descr = if d.starts_with('[') { let mut depth = 0; let mut e = 0; for (i, c) in d.char_indices() { if c == '[' { depth += 1 } if c == ']' { depth -= 1; if depth == 0 { e = i + 1; break } } } d[..e].into() }
        else { d.trim_start_matches('\'').split('\'').next().unwrap_or("").to_string() };
    let s = after("shape"); let s = s.trim_start_matches('(').split(')').next().unwrap_or("");
    Ok(NpyHead { off: o + n, descr, shape: s.split(',').filter_map(|t| t.trim().parse().ok()).collect(), fortran: after("fortran_order").starts_with("True") })
}
/// structured dtype: name -> (offset, type)
pub fn dtype_fields(d: &str) -> (HashMap<String, (usize, String)>, usize) {
    let mut m = HashMap::default(); let mut off = 0; let toks: Vec<&str> = d.split('\'').collect(); let mut i = 1;
    while i + 2 < toks.len() { let (n, t) = (toks[i], toks[i + 2]); let sz: usize = t.trim_start_matches(|c: char| !c.is_ascii_digit()).parse().unwrap_or(1); if !n.is_empty() { m.insert(n.to_string(), (off, t.to_string())); } let sz = sz * toks.get(i + 3).and_then(|q| q.trim_start().strip_prefix(',')).and_then(|q| q.trim_start().strip_prefix('(')).and_then(|q| q.split([',', ')']).next()).and_then(|q| q.trim().parse::<usize>().ok()).unwrap_or(1); off += sz; i += 4 }
    (m, off)
}
pub struct Npy { map: Mmap, pub h: NpyHead }
impl Npy {
    pub fn open(p: &Path) -> Res<Npy> { let c = p.display().to_string(); let f = File::open(p).map_err(es(&c))?; let map = unsafe { Mmap::map(&f) }.map_err(es(&c))?; let h = npy_head(&map).map_err(es(&c))?; Ok(Npy { map, h }) }
    /// private copy in memory: safe when another program rewrites the file
    pub fn read(p: &Path) -> Res<Npy> { let c = p.display().to_string(); let b = std::fs::read(p).map_err(es(&c))?; let mut m = memmap2::MmapOptions::new().len(b.len().max(1)).map_anon().map_err(es(&c))?; m[..b.len()].copy_from_slice(&b); let map = m.make_read_only().map_err(es(&c))?; let h = npy_head(&map).map_err(es(&c))?; Ok(Npy { map, h }) }
    pub fn slice<T: Copy>(&self) -> &[T] { let b = &self.map[self.h.off..]; let n = b.len() / std::mem::size_of::<T>(); assert_eq!(b.as_ptr() as usize % std::mem::align_of::<T>(), 0); unsafe { std::slice::from_raw_parts(b.as_ptr() as *const T, n) } }
    pub fn bytes(&self) -> &[u8] { &self.map[self.h.off..] }
    pub fn len(&self) -> usize { self.h.shape.first().copied().unwrap_or(0) }
}
/// read all arrays of an .npz as f64-agnostic raw (head, bytes)
pub fn npz(p: &Path) -> Res<HashMap<String, (NpyHead, Vec<u8>)>> {
    let c = p.display().to_string(); let mut z = zip::ZipArchive::new(BufReader::new(File::open(p).map_err(es(&c))?)).map_err(es(&c))?; let mut m = HashMap::default();
    for i in 0..z.len() { let mut e = z.by_index(i).map_err(es(&c))?; let n = e.name().trim_end_matches(".npy").to_string(); let mut b = vec![]; e.read_to_end(&mut b).map_err(es(&c))?; if let Ok(h) = npy_head(&b) { let d = b[h.off..].to_vec(); m.insert(n, (h, d)); } }
    Ok(m)
}
pub fn to_f64(h: &NpyHead, b: &[u8]) -> Vec<f64> {
    macro_rules! cv { ($t:ty) => { b.chunks_exact(std::mem::size_of::<$t>()).map(|c| <$t>::from_le_bytes(c.try_into().unwrap()) as f64).collect::<Vec<f64>>() } }
    let v = match h.descr.trim_start_matches(['<', '|', '=']) { "f4" => cv!(f32), "f8" => cv!(f64), "u4" => cv!(u32), "i4" => cv!(i32), "u8" => cv!(u64), "i8" => cv!(i64), "u2" => cv!(u16), "i2" => cv!(i16), "u1" | "b1" => cv!(u8), "i1" => cv!(i8), "f2" => b.chunks_exact(2).map(|c| { let h = u16::from_le_bytes([c[0], c[1]]) as u32; let (s, e, m) = (h >> 15, (h >> 10) & 31, h & 1023); let v = if e == 0 { m as f64 / 16777216.0 } else { (1.0 + m as f64 / 1024.0) * 2f64.powi(e as i32 - 15) }; if s == 1 { -v } else { v } }).collect(), d => { eprintln!("npz: unsupported dtype {d}"); vec![] } };
    if h.fortran && h.shape.len() == 2 { let (n, m) = (h.shape[0], h.shape[1]); (0..n * m).map(|i| v[(i % m) * n + i / m]).collect() } else { v }
}

#[derive(Clone)]
enum Chunk { U8(Vec<u8>), F32(Vec<f32>) }
type Dec = tiff::decoder::Decoder<BufReader<File>>;
pub struct Tiff {
    pub w: usize, pub h: usize, tw: usize, th: usize, pub nb: usize, planar: bool, pub x0: f64, pub y1: f64, pub res: f64, pub nodata: Option<f32>,
    path: std::path::PathBuf, pool: Mutex<Vec<Dec>>, cache: Mutex<(HashMap<usize, (u64, Arc<Chunk>)>, u64)>, cap: usize, pub bits8: bool, ras: Option<crate::bake::Ras>,
}
/// raster window: row 0 = north, cell centres at x0+(i+.5)res, y1-(j+.5)res
pub struct Win { pub w: usize, pub h: usize, pub nb: usize, pub x0: f64, pub y1: f64, pub res: f64, pub d: Vec<f32> }
impl Tiff {
    pub fn open(p: &Path, cache_mb: usize) -> Res<Tiff> {
        use tiff::tags::Tag; let c = p.display().to_string(); let mut d = Self::dec(p)?;
        let (w, h) = d.dimensions().map_err(es(&c))?; let (tw, th) = d.chunk_dimensions();
        let nb = d.find_tag_unsigned::<u16>(Tag::SamplesPerPixel).ok().flatten().unwrap_or(1) as usize;
        let planar = d.find_tag_unsigned::<u16>(Tag::PlanarConfiguration).ok().flatten().unwrap_or(1) == 2;
        let sc = d.get_tag_f64_vec(Tag::ModelPixelScaleTag).map_err(es(&c))?; let tp = d.get_tag_f64_vec(Tag::ModelTiepointTag).map_err(es(&c))?;
        let nodata = d.find_tag(Tag::GdalNodata).ok().flatten().and_then(|v| v.into_string().ok()).and_then(|s| s.trim_matches(|c: char| c == '\0' || c.is_whitespace()).parse::<f32>().ok());
        let bits = d.find_tag_unsigned::<u16>(Tag::BitsPerSample).ok().flatten().unwrap_or(8) as usize;
        let cb = tw as usize * th as usize * if planar { 1 } else { nb } * if bits == 8 { 1 } else { 4 };
        Ok(Tiff { w: w as usize, h: h as usize, tw: tw as usize, th: th as usize, nb, planar, x0: tp[3] - tp[0] * sc[0], y1: tp[4] + tp[1] * sc[1], res: sc[0], nodata, path: p.into(), pool: Mutex::new(vec![d]), cache: Mutex::new((HashMap::default(), 0)), cap: (cache_mb << 20) / cb.max(1) + 1, bits8: bits == 8, ras: None })
    }
    /// prefer the prepared copy in `dir`
    pub fn open_in(p: &Path, cache_mb: usize, dir: &Path) -> Res<Tiff> { let mut t = Self::open(p, cache_mb)?; t.ras = crate::bake::Ras::open(&crate::bake::ras_path(dir, p), cache_mb); Ok(t) }
    pub fn baked(&self) -> bool { self.ras.is_some() }
    /// one block of n x n cells as stored, outside the raster the no-data value or zero
    pub fn block(&self, i: usize, j: usize, n: usize) -> Vec<f32> { let nb = self.nb; let f = self.nodata.unwrap_or(0.0); let mut d = vec![f; n * n * nb]; let na = self.w.div_ceil(self.tw); let nd = self.h.div_ceil(self.th);
        for pl in 0..if self.planar { nb } else { 1 } { for y in j..(j + n).min(self.h) { let mut x = i; while x < (i + n).min(self.w) { let (ti, tj) = (x / self.tw, y / self.th); let c = self.chunk(tj * na + ti + pl * na * nd); let cw = self.tw.min(self.w - ti * self.tw); let e = (ti * self.tw + cw).min(i + n); let cn = if self.planar { 1 } else { nb }; for x in x..e { for k in 0..cn { let s = ((y - tj * self.th) * cw + x - ti * self.tw) * cn + k; d[((y - j) * n + x - i) * nb + pl + k] = match &*c { Chunk::U8(v) => v.get(s).map(|&a| a as f32), Chunk::F32(v) => v.get(s).copied() }.unwrap_or(f) } } x = e } } } d }
    fn dec(p: &Path) -> Res<Dec> { let c = p.display().to_string(); Ok(tiff::decoder::Decoder::new(BufReader::with_capacity(1 << 16, File::open(p).map_err(es(&c))?)).map_err(es(&c))?.with_limits(tiff::decoder::Limits::unlimited())) }
    fn chunk(&self, i: usize) -> Arc<Chunk> {
        { let mut c = self.cache.lock().unwrap(); c.1 += 1; let t = c.1; if let Some(e) = c.0.get_mut(&i) { e.0 = t; return e.1.clone() } }
        let d = self.pool.lock().unwrap().pop(); let mut d = match d { Some(d) => d, None => Self::dec(&self.path).expect("reopen tiff") };
        use tiff::decoder::DecodingResult as R;
        let r = match d.read_chunk(i as u32) { Ok(R::U8(v)) => Chunk::U8(v), Ok(R::F32(v)) => Chunk::F32(v), Ok(R::I16(v)) => Chunk::F32(v.iter().map(|&a| a as f32).collect()), Ok(R::U16(v)) => Chunk::F32(v.iter().map(|&a| a as f32).collect()), Ok(R::F64(v)) => Chunk::F32(v.iter().map(|&a| a as f32).collect()),
            Ok(_) => { eprintln!("{}: unsupported sample type", self.path.display()); Chunk::U8(vec![]) } Err(e) => { eprintln!("{} chunk {i}: {e}", self.path.display()); Chunk::U8(vec![]) } };
        self.pool.lock().unwrap().push(d); let r = Arc::new(r);
        let mut c = self.cache.lock().unwrap(); if c.0.len() >= self.cap { let mut a: Vec<(u64, usize)> = c.0.iter().map(|(k, v)| (v.0, *k)).collect(); a.sort_unstable(); for (_, k) in a.iter().take(self.cap / 4 + 1) { c.0.remove(k); } } c.1 += 1; let t = c.1; c.0.insert(i, (t, r.clone())); r
    }
    /// window covering the world box plus `pad` cells; outside / nodata → `fill`
    pub fn window(&self, b: [f64; 4], pad: i64, fill: f32) -> Win {
        let i0 = ((b[0] - self.x0) / self.res).floor() as i64 - pad; let i1 = ((b[2] - self.x0) / self.res).ceil() as i64 + pad;
        let j0 = ((self.y1 - b[3]) / self.res).floor() as i64 - pad; let j1 = ((self.y1 - b[1]) / self.res).ceil() as i64 + pad;
        let (w, h, nb) = ((i1 - i0) as usize, (j1 - j0) as usize, self.nb); let mut d = vec![fill; w * h * nb]; if let Some(r) = &self.ras { r.window(i0, j0, w, h, &mut d); return Win { w, h, nb, x0: self.x0 + i0 as f64 * self.res, y1: self.y1 - j0 as f64 * self.res, res: self.res, d } }
        let (ci0, ci1) = (i0.max(0), i1.min(self.w as i64)); let (cj0, cj1) = (j0.max(0), j1.min(self.h as i64)); let na = (self.w + self.tw - 1) / self.tw; let nd = (self.h + self.th - 1) / self.th;
        if ci0 < ci1 && cj0 < cj1 { for tj in cj0 as usize / self.th..=(cj1 as usize - 1) / self.th { for ti in ci0 as usize / self.tw..=(ci1 as usize - 1) / self.tw { for pl in 0..if self.planar { nb } else { 1 } {
            let c = self.chunk(tj * na + ti + pl * na * nd); let (ox, oy) = (ti * self.tw, tj * self.th); let cw = self.tw.min(self.w - ox); let ch = self.th.min(self.h - oy); let cn = if self.planar { 1 } else { nb };
            let (a, b) = ((ci0 as usize).max(ox), (ci1 as usize).min(ox + cw)); let (e, f) = ((cj0 as usize).max(oy), (cj1 as usize).min(oy + ch));
            if nb == 1 { let nod = self.nodata.unwrap_or(f32::NAN); for y in e..f { let s = (y - oy) * cw + a - ox; let t = (y as i64 - j0) as usize * w + (a as i64 - i0) as usize; let n = b - a; let d = &mut d[t..t + n];
                match &*c { Chunk::U8(v) => if let Some(v) = v.get(s..s + n) { for (d, &v) in d.iter_mut().zip(v) { let v = v as f32; if v != nod { *d = v } } }, Chunk::F32(v) => if let Some(v) = v.get(s..s + n) { for (d, &v) in d.iter_mut().zip(v) { if v.is_finite() && v != nod { *d = v } } } } } continue }
            for y in e..f { for x in a..b { for k in 0..cn {
                let s = ((y - oy) * cw + x - ox) * cn + k; let v = match &*c { Chunk::U8(v) => v.get(s).map(|&a| a as f32), Chunk::F32(v) => v.get(s).copied() }.unwrap_or(fill);
                if !v.is_finite() || Some(v) == self.nodata { continue } d[((y as i64 - j0) as usize * w + (x as i64 - i0) as usize) * nb + pl + k] = v;
            } } }
        } } } }
        Win { w, h, nb, x0: self.x0 + i0 as f64 * self.res, y1: self.y1 - j0 as f64 * self.res, res: self.res, d }
    }
}
impl Win {
    #[inline(always)] pub fn at(&self, i: i64, j: i64, k: usize) -> f32 { let i = i.clamp(0, self.w as i64 - 1) as usize; let j = j.clamp(0, self.h as i64 - 1) as usize; unsafe { *self.d.get_unchecked((j * self.w + i) * self.nb + k) } }
    #[inline] pub fn near(&self, x: f64, y: f64) -> f32 { self.at(((x - self.x0) / self.res).floor() as i64, ((self.y1 - y) / self.res).floor() as i64, 0) }
    #[inline] pub fn bil(&self, x: f64, y: f64, k: usize) -> f32 {
        let fx = (x - self.x0) / self.res - 0.5; let fy = (self.y1 - y) / self.res - 0.5; let (i, j) = (fx.floor(), fy.floor()); let (u, v) = ((fx - i) as f32, (fy - j) as f32); let (i, j) = (i as i64, j as i64);
        let a = self.at(i, j, k); let b = self.at(i + 1, j, k); let c = self.at(i, j + 1, k); let d = self.at(i + 1, j + 1, k); let p = a + (b - a) * u; let q = c + (d - c) * u; p + (q - p) * v
    }
    /// Catmull-Rom, `NaN` cells fall back to bilinear of valid / NaN
    pub fn cubic(&self, x: f64, y: f64) -> f32 {
        let fx = (x - self.x0) / self.res - 0.5; let fy = (self.y1 - y) / self.res - 0.5; let (i, j) = (fx.floor(), fy.floor()); let (u, v) = ((fx - i) as f32, (fy - j) as f32); let (i, j) = (i as i64, j as i64);
        let w = |t: f32| [((-0.5 * t + 1.0) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1.0, ((-1.5 * t + 2.0) * t + 0.5) * t, (0.5 * t - 0.5) * t * t]; let (wx, wy) = (w(u), w(v)); let mut s = 0.0;
        for b in 0..4 { let mut r = 0.0; for a in 0..4 { r += wx[a] * self.at(i - 1 + a as i64, j - 1 + b as i64, 0) } s += r * wy[b] }
        if s.is_finite() { s } else { self.bil(x, y, 0) }
    }
}
pub fn write_png(p: &Path, w: usize, h: usize, ct: png::ColorType, bd: png::BitDepth, data: &[u8], text: &[(String, String)]) -> Res<()> {
    let c = p.display().to_string(); let f = std::io::BufWriter::with_capacity(1 << 20, File::create(p).map_err(es(&c))?); let mut e = png::Encoder::new(f, w as u32, h as u32); e.set_color(ct); e.set_depth(bd); e.set_compression(png::Compression::Fast);
    for (k, v) in text { e.add_text_chunk(k.clone(), v.clone()).map_err(es(&c))?; }
    let mut wr = e.write_header().map_err(es(&c))?; wr.write_image_data(data).map_err(es(&c))?; wr.finish().map_err(es(&c))
}
