//! Prepared inputs: rasters as packed blocks, models as flat arrays, both memory-mapped.
//! Nothing is decoded or converted per process, and all threads and processes share the pages.
use crate::{io::*, util::*, world::*}; use memmap2::Mmap; use std::{fs::File, io::{BufWriter, Seek, SeekFrom, Write}, ops::{Deref, DerefMut}, path::{Path, PathBuf}, sync::{Arc, Mutex}};
/// plain array, owned or a part of a mapped file
pub struct Buf<T: 'static> { p: *const T, n: usize, v: Vec<T>, pub _m: Option<Arc<Mmap>> }
unsafe impl<T: Send> Send for Buf<T> {} unsafe impl<T: Sync> Sync for Buf<T> {}
impl<T> Deref for Buf<T> { type Target = [T]; #[inline(always)] fn deref(&self) -> &[T] { unsafe { std::slice::from_raw_parts(self.p, self.n) } } }
impl<T> DerefMut for Buf<T> { fn deref_mut(&mut self) -> &mut [T] { assert!(self._m.is_none(), "mapped arrays are read only"); &mut self.v } }
impl<T> From<Vec<T>> for Buf<T> { fn from(v: Vec<T>) -> Buf<T> { Buf { p: v.as_ptr(), n: v.len(), v, _m: None } } }
impl<T> Default for Buf<T> { fn default() -> Buf<T> { vec![].into() } }
impl<'a, T> IntoIterator for &'a Buf<T> { type Item = &'a T; type IntoIter = std::slice::Iter<'a, T>; fn into_iter(self) -> Self::IntoIter { self.iter() } }

const MM: &[u8; 8] = b"ATLMSH04"; const RM: &[u8; 8] = b"ATLRAS03"; const T: usize = 256;
struct Wr { f: BufWriter<File>, at: u64, tab: Vec<[u64; 2]> }
impl Wr {
    fn raw(&mut self, b: &[u8]) -> std::io::Result<()> { self.f.write_all(b)?; self.at += b.len() as u64; Ok(()) }
    fn put<X>(&mut self, v: &[X]) -> std::io::Result<()> { let k = (64 - self.at % 64) % 64; self.raw(&[0u8; 64][..k as usize])?; self.tab.push([self.at, v.len() as u64]); self.raw(unsafe { std::slice::from_raw_parts(v.as_ptr() as *const u8, std::mem::size_of_val(v)) }) }
}
fn mtime(p: &Path) -> (u64, u64) { std::fs::metadata(p).map(|m| (m.len(), m.modified().ok().and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok()).map_or(0, |d| d.as_nanos() as u64))).unwrap_or((0, 0)) }
pub fn key(files: &[PathBuf], more: &[u64]) -> u64 { let mut h = 0xcbf2_9ce4_8422_2325u64; let mut a = |v: u64| for b in v.to_le_bytes() { h = (h ^ b as u64).wrapping_mul(0x100_0000_01b3) }; for f in files { let (l, m) = mtime(f); a(l); a(m) } for &m in more { a(m) } h }
fn tmp(p: &Path) -> PathBuf { p.with_extension(format!("part{}-{:?}", std::process::id(), std::thread::current().id()).replace(['(', ')'], "")) }
/// Mesh as it is drawn: normals, chunk boxes, tints, station walls on the ground, texture mips
pub fn save_mesh(p: &Path, m: &Mesh) -> Res<()> {
    let c = p.display().to_string(); let t = tmp(p); let go = || -> std::io::Result<()> { let mut w = Wr { f: BufWriter::with_capacity(1 << 20, File::create(&t)?), at: 0, tab: vec![] }; let head = vec![0u8; 4096.max(32 + (16 + m.tex.iter().map(|t| t.mips.len() * 2 + 1).sum::<usize>()) * 16)]; w.raw(&head)?;
        w.put(&m.v)?; w.put(&m.fs)?; w.put(&m.c)?; w.put(&m.m)?; w.put(&m.n)?; w.put(&m.chunks)?; w.put(&m.uv)?; w.put(&m.ti)?; w.put(&m.part)?; w.put(&m.e)?; w.put(&m.grp)?; w.put(&m.gbb)?; w.put(&m.fb)?; w.put(&m.uvr)?;
        for t in &m.tex { let i: Vec<u64> = [t.w as u64, t.h as u64, t.drop as u64, t.den.to_bits(), t.mips.len() as u64].into_iter().chain(t.mips.iter().flat_map(|m| [m.0 as u64, m.1 as u64])).collect(); w.put(&i)?; for l in &t.mips { w.put(&l.2)?; w.put(&l.3)? } } if !m.wd.is_empty() { w.put(&m.wd)? }
        let mut h = MM.to_vec(); h.extend((w.tab.len() as u64).to_le_bytes()); h.extend((m.tex.len() as u64).to_le_bytes()); h.extend(w.at.to_le_bytes()); for e in &w.tab { h.extend(e[0].to_le_bytes()); h.extend(e[1].to_le_bytes()) } w.f.seek(SeekFrom::Start(0))?; w.f.write_all(&h)?; w.f.flush() };
    go().map_err(es(&c))?; std::fs::rename(&t, p).map_err(es(&c))
}
/// `ds`: metres per sample, decides which texture levels are ever read
pub fn load_mesh(p: &Path, ds: f32) -> Option<Mesh> {
    let map = Arc::new(unsafe { Mmap::map(&File::open(p).ok()?) }.ok()?); if map.len() < 32 || &map[..8] != MM { return None } let q = |o: usize| u64::from_le_bytes(map[o..o + 8].try_into().unwrap()) as usize; let (n, nt) = (q(8), q(16)); if q(24) != map.len() { return None }
    fn sl<X>(map: &Arc<Mmap>, i: usize, n: usize) -> Option<Buf<X>> { if i >= n { return None } let q = |o: usize| u64::from_le_bytes(map[o..o + 8].try_into().unwrap()) as usize; let (o, k) = (q(32 + i * 16), q(40 + i * 16)); if o + k * std::mem::size_of::<X>() > map.len() { return None } Some(Buf { p: unsafe { map.as_ptr().add(o) } as *const X, n: k, v: vec![], _m: Some(map.clone()) }) }
    let mut tex = vec![]; let mut i = 14; for _ in 0..nt { let h: Buf<u64> = sl(&map, i, n)?; let (w, hh, drop, den, nm) = (h[0] as usize, h[1] as usize, h[2] as usize, f64::from_bits(h[3]), h[4] as usize); let want = tdrop(ds, den).min(drop + nm - 1).max(drop); let mut mips = vec![]; for l in want - drop..nm { mips.push((h[5 + l * 2] as usize, h[6 + l * 2] as usize, sl(&map, i + 1 + 2 * l, n)?, sl(&map, i + 2 + 2 * l, n)?)) } tex.push(Tex { w, h: hh, drop: want, den, mips }); i += 1 + 2 * nm } let ur: Buf<f32> = sl(&map, 13, n)?;
    Some(Mesh { v: sl(&map, 0, n)?, f: vec![].into(), fs: sl(&map, 1, n)?, fb: sl(&map, 12, n)?, uvr: [ur[0], ur[1], ur[2], ur[3]], c: sl(&map, 2, n)?, m: sl(&map, 3, n)?, n: sl(&map, 4, n)?, chunks: sl(&map, 5, n)?, uv: sl(&map, 6, n)?, ti: sl(&map, 7, n)?, part: sl(&map, 8, n)?, e: sl(&map, 9, n)?, grp: sl(&map, 10, n)?, gbb: sl(&map, 11, n)?, wd: if i < n { sl(&map, i, n)? } else { vec![].into() }, tex, bytes: 0 })
}
/// texture levels finer than the picture can show
pub fn tdrop(ds: f32, den: f64) -> usize { (ds as f64 * den * 0.6).max(1.0).log2().floor() as usize }

/// raster in blocks of 256 cells: constant, or packed: bytes with zstd, heights and light as 16-bit steps of the range of their block (centimetres)
pub struct Ras { map: Mmap, w: usize, h: usize, nb: usize, f32_: bool, nod: Option<f32>, idx: Vec<[u64; 2]>, lru: Mutex<(HashMap<usize, (u64, Arc<Vec<u8>>)>, u64)>, cap: usize }
pub fn ras_path(dir: &Path, tif: &Path) -> PathBuf { dir.join(format!("{}-{:016x}.ras", tif.file_stem().unwrap_or_default().to_string_lossy(), key(&[tif.into()], &[3]))) }
pub fn save_ras(p: &Path, t: &Tiff, u8_: bool) -> Res<()> {
    let c = p.display().to_string(); let tp = tmp(p); let (nx, ny) = (t.w.div_ceil(T), t.h.div_ceil(T)); let mut idx = vec![[0u64; 2]; nx * ny]; let mut f = BufWriter::with_capacity(1 << 20, File::create(&tp).map_err(es(&c))?); let hl = 128 + idx.len() * 16; let hl = hl.div_ceil(4096) * 4096; let mut at = hl as u64; f.write_all(&vec![0u8; hl]).map_err(es(&c))?;
    for j in 0..ny { for i in 0..nx { let d = t.block(i * T, j * T, T); let b: Vec<u8> = if u8_ { d.iter().map(|&v| v as u8).collect() } else { d.iter().flat_map(|v| v.to_le_bytes()).collect() }; let u = t.nb * if u8_ { 1 } else { 4 }; let e = &mut idx[j * nx + i];
        if u <= 4 && b.chunks_exact(u).all(|q| *q == b[..u]) { let mut q = [0u8; 8]; q[..u].copy_from_slice(&b[..u]); *e = [u64::from_le_bytes(q), 0]; continue }
        let bad = |v: f32| !v.is_finite() || Some(v) == t.nodata; let (o, k) = if u8_ { (zstd::bulk::compress(&b, 5).map_err(es(&c))?, 2u64) } else { let (lo, hi) = d.iter().filter(|v| !bad(**v)).fold((f32::MAX, f32::MIN), |a, &v| (a.0.min(v), a.1.max(v))); let s = ((hi - lo) / 65534.0).max(1e-9); let mut o = Vec::with_capacity(T * T * 2 + 8); o.extend(lo.to_le_bytes()); o.extend(s.to_le_bytes()); for &v in &d { o.extend((if bad(v) { 65535 } else { ((v - lo) / s + 0.5) as u16 }).to_le_bytes()) } (o, 1) }; let pad = (64 - at % 64) % 64; f.write_all(&[0u8; 64][..pad as usize]).map_err(es(&c))?; at += pad; f.write_all(&o).map_err(es(&c))?; *e = [at, (o.len() as u64) << 2 | k]; at += o.len() as u64 } }
    let mut h = RM.to_vec(); for v in [t.w as u64, t.h as u64, t.nb as u64, u8_ as u64, t.nodata.map_or(u64::MAX, |v| v.to_bits() as u64), at] { h.extend(v.to_le_bytes()) } h.resize(128, 0); for e in &idx { h.extend(e[0].to_le_bytes()); h.extend(e[1].to_le_bytes()) } f.seek(SeekFrom::Start(0)).map_err(es(&c))?; f.write_all(&h).map_err(es(&c))?; f.flush().map_err(es(&c))?; drop(f); std::fs::rename(&tp, p).map_err(es(&c))
}
pub enum Blk<'a> { Const([u8; 4]), Raw(&'a [u8]), Own(Arc<Vec<u8>>) }
impl Ras {
    pub fn open(p: &Path, mb: usize) -> Option<Ras> {
        let map = unsafe { Mmap::map(&File::open(p).ok()?) }.ok()?; if map.len() < 128 || &map[..8] != RM { return None } let q = |o: usize| u64::from_le_bytes(map[o..o + 8].try_into().unwrap()); let (w, h, nb) = (q(8) as usize, q(16) as usize, q(24) as usize); if q(48) as usize != map.len() { return None } let n = w.div_ceil(T) * h.div_ceil(T);
        let idx = (0..n).map(|i| [q(128 + i * 16), q(136 + i * 16)]).collect(); let nod = q(40); let f = q(32) == 0; Some(Ras { w, h, nb, f32_: f, nod: if nod == u64::MAX { None } else { Some(f32::from_bits(nod as u32)) }, idx, cap: (mb << 20) / (T * T * nb * if f { 4 } else { 1 }) + 1, lru: Default::default(), map })
    }
    fn blk(&self, i: usize) -> Blk<'_> {
        let e = self.idx[i]; let (o, n) = (e[0] as usize, (e[1] >> 2) as usize); match e[1] & 3 { 0 => Blk::Const(e[0].to_le_bytes()[..4].try_into().unwrap()), 1 => Blk::Raw(&self.map[o..o + n]), _ => {
            { let mut c = self.lru.lock().unwrap(); c.1 += 1; let t = c.1; if let Some(e) = c.0.get_mut(&i) { e.0 = t; return Blk::Own(e.1.clone()) } }
            let d = Arc::new(zstd::bulk::decompress(&self.map[o..o + n], T * T * self.nb).unwrap_or_else(|e| { eprintln!("raster block {i}: {e}"); vec![0; T * T * self.nb] })); let mut c = self.lru.lock().unwrap(); if c.0.len() >= self.cap { let mut a: Vec<(u64, usize)> = c.0.iter().map(|(k, v)| (v.0, *k)).collect(); a.sort_unstable(); for (_, k) in a.iter().take(self.cap / 4 + 1) { c.0.remove(k); } } c.1 += 1; let t = c.1; c.0.insert(i, (t, d.clone())); Blk::Own(d) } }
    }
    /// fills `d` (row 0 = north, cells i0.., j0..) where the raster has valid values
    pub fn window(&self, i0: i64, j0: i64, w: usize, h: usize, d: &mut [f32]) {
        let nb = self.nb; let (ci0, ci1) = (i0.max(0), (i0 + w as i64).min(self.w as i64)); let (cj0, cj1) = (j0.max(0), (j0 + h as i64).min(self.h as i64)); if ci0 >= ci1 || cj0 >= cj1 { return } let (ci0, ci1, cj0, cj1) = (ci0 as usize, ci1 as usize, cj0 as usize, cj1 as usize); let na = self.w.div_ceil(T); let nod = self.nod.unwrap_or(f32::NAN);
        for tj in cj0 / T..=(cj1 - 1) / T { for ti in ci0 / T..=(ci1 - 1) / T { let b = self.blk(tj * na + ti); let (a, e) = (ci0.max(ti * T), ci1.min(ti * T + T)); for y in cj0.max(tj * T)..cj1.min(tj * T + T) { let n = (e - a) * nb; let o = ((y as i64 - j0) as usize * w + (a as i64 - i0) as usize) * nb; let o = &mut d[o..o + n]; let s = ((y - tj * T) * T + a - ti * T) * nb;
            let r: &[u8] = match &b { Blk::Const(q) => { if self.f32_ { let v = f32::from_le_bytes(*q); if v.is_finite() && v != nod { o.fill(v) } } else { for (k, d) in o.iter_mut().enumerate() { let v = q[k % nb] as f32; if v != nod { *d = v } } } continue } Blk::Raw(r) => r, Blk::Own(r) => r };
            if self.f32_ { let g = |a: usize| f32::from_le_bytes(r[a..a + 4].try_into().unwrap()); let (lo, st) = (g(0), g(4)); for (d, q) in o.iter_mut().zip(r[8 + s * 2..8 + (s + n) * 2].chunks_exact(2)) { let v = u16::from_le_bytes([q[0], q[1]]); if v != 65535 { *d = lo + v as f32 * st } } } else { for (d, &q) in o.iter_mut().zip(&r[s..s + n]) { let v = q as f32; if v != nod { *d = v } } } } } }
    }
}
