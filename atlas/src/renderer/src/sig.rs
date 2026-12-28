//! Fingerprints of finished tiles. A tile stores three numbers next to its picture: `code` (renderer sources, style, scene settings),
//! `files` (size and time of every input file) and `content` (what was actually gathered for that tile). When only `files` differs,
//! the tile is gathered again without shading; it is rendered again only if its `content` changed.
use crate::{io::Win, ground::Overlay, night::Lights, symb::Net, tile::*, util::*, world::*};
use std::path::Path;
#[derive(Clone, Copy)] pub struct H(pub u64);
impl H {
    pub fn new() -> H { H(0x51ab_3c97_11d5_08e3) }
    #[inline(always)] pub fn u(&mut self, v: u64) { self.0 = (self.0 ^ v).wrapping_mul(0x9E37_79B9_7F4A_7C15); self.0 ^= self.0 >> 29 }
    #[inline(always)] pub fn f(&mut self, v: f64) { self.u(v.to_bits()) }
    pub fn fs(&mut self, v: &[f32]) { self.u(v.len() as u64); for q in v.chunks(2) { self.u((q[0].to_bits() as u64) << 32 | q.get(1).map_or(0, |a| a.to_bits() as u64)) } }
    pub fn b(&mut self, v: &[u8]) { self.u(v.len() as u64); for q in v.chunks(8) { let mut a = [0u8; 8]; a[..q.len()].copy_from_slice(q); self.u(u64::from_le_bytes(a)) } }
    pub fn c(&mut self, v: V3) { self.fs(&[v.0, v.1, v.2]) }
    pub fn file(&mut self, p: &Path) { self.b(p.to_string_lossy().as_bytes()); if let Ok(m) = std::fs::metadata(p) { self.u(m.len()); self.u(m.modified().ok().and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok()).map_or(0, |d| d.as_nanos() as u64)) } }
}
pub fn code(scene: &serde_json::Value, style: &str) -> u64 {
    let mut h = H::new(); for s in [include_str!("../night.json"), include_str!("earth.rs"), include_str!("bake.rs"), include_str!("cover.rs"), include_str!("courts.rs"), include_str!("dress.rs"), include_str!("districts.rs"), include_str!("facade.rs"), include_str!("ground.rs"), include_str!("hks.rs"), include_str!("light.rs"), include_str!("night.rs"), include_str!("raster.rs"), include_str!("render.rs"), include_str!("shade.rs"), include_str!("symb.rs"), include_str!("tile.rs"), include_str!("util.rs"), include_str!("world.rs")] { h.b(s.as_bytes()) }
    h.b(style.as_bytes()); let mut v = scene.clone(); if let Some(o) = v.as_object_mut() { for k in ["window_mm", "center", "tile"] { o.remove(k); } if let Some(q) = o.get_mut("out").and_then(|q| q.as_object_mut()) { for k in ["dir", "prefix", "sparse", "single", "tiles", "set", "id"] { q.remove(k); } } } if let Some(q) = v.get_mut("data").and_then(|q| q.as_object_mut()) { q.remove("mesh_cache_mb"); } h.b(v.to_string().as_bytes()); h.0
}
pub fn files(w: &World) -> u64 {
    let mut h = H::new(); let d = Path::new(&w.cfg.data.dir); let mut l: Vec<std::path::PathBuf> = vec![]; for (dir, all) in [(d.to_path_buf(), false), (d.join(&w.cfg.data.models), false), (d.join(&w.cfg.data.stations), true)] { if let Ok(r) = std::fs::read_dir(dir) { for e in r.flatten() { let n = e.file_name().to_string_lossy().to_string(); if all || n.starts_with("index") || ["dem", "landcover", "land_mask", "canopy", "albedo", "bld_", "ar_", "dk_", "ln_", "pt_", "hks_", "rail", "lights", "signs", "night_30", "bridge_nopier", "docks", "port_"].iter().any(|p| n.starts_with(p)) && !n.contains(".part") && !n.contains(".tmp") { l.push(e.path()) } } } } l.sort(); for p in &l { h.file(p) } for i in &w.inst { h.file(&i.path); led(&mut h, i) } h.0
}
fn led(h: &mut H, i: &crate::world::Inst) { if i.led.is_some() { h.b(include_str!("ledwall.rs").as_bytes()); for e in ["png", "json"] { h.file(&i.path.with_file_name(format!("{}_wall.{e}", i.slug))) } } }
fn blds(h: &mut H, l: &[Bld]) { h.u(l.len() as u64); for b in l { for v in [b.zb, b.lo, b.hi, b.cx, b.cy] { h.f(v) } h.fs(&[b.h, b.ax, b.ay, b.hl, b.hw]); h.u((b.cls as u64) << 32 | b.seed as u64); h.b(&[b.fc[0], b.fc[1], b.fc[2], b.rc[0], b.rc[1], b.rc[2], b.unit, b.roof]); h.u((b.nr as u64) << 32 | b.np as u64) } }
#[allow(clippy::too_many_arguments)]
pub fn content(t: &Tile, ov: &Overlay, li: Option<&Lights>, wins: &[Option<&Win>], net: Option<&Net>, bb: [f64; 4]) -> u64 {
    let mut h = H::new(); h.fs(&t.ter.z); h.fs(&t.ter.wat); h.fs(&t.ter.bed); blds(&mut h, &t.blds); blds(&mut h, &t.glass); h.u(t.pts.len() as u64); for p in &t.pts { h.f(p.0); h.f(p.1) } for p in &t.planes { for q in p { h.f(*q) } }
    h.u(t.trees.len() as u64); for q in &t.trees { h.f(q.x); h.f(q.y); h.f(q.z); h.fs(&[q.r, q.rz]); h.u(q.seed as u64) } for s in &t.segs { for p in s.p { h.f(p.0); h.f(p.1); h.f(p.2) } h.fs(&[s.s0, s.w, s.wl, s.wr]); h.b(&[s.st, s.cls, s.cable as u8]) }
    for (m, k, _, z) in &t.mesh { let i = &t.w.inst[*k]; h.file(&i.path); led(&mut h, i); for v in [i.x, i.y, i.rot, i.scale, *z] { h.f(v) } h.u(m.nf() as u64) } for (i, p, j) in &t.rparks { h.u(*i as u64); h.fs(&[*j]); for r in p { for q in r { h.f(q.0); h.f(q.1) } } } for q in t.sheet.iter().flatten() { h.b(q) } for s in t.signs.iter().chain(&t.glow) { for p in s.p { h.f(p[0]); h.f(p[1]); h.f(p[2]) } h.c(s.mean); h.c(s.bg); h.c(s.fg); h.fs(&[s.lb, s.lf]) } for s in &t.wakes { h.f(s.x); h.f(s.y); h.fs(&[s.dx, s.dy, s.len]) }
    for &i in &t.sc { for r in &t.w.stcuts[i].c.p { for p in r { h.f(p.0); h.f(p.1) } } h.f(t.w.stcuts[i].c.z) }
    for q in ov.c.chunks(2) { let a = q[0]; let b = q.get(1).copied().unwrap_or([0; 4]); h.u(u64::from_le_bytes([a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3]])) } h.b(&ov.m); if let Some(l) = li { l.sig(&mut h) } for w in wins.iter().flatten() { h.fs(&w.d) } if let Some(n) = net { n.sig(&mut h, bb) } h.0
}
