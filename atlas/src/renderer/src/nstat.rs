//! Measurement only (cargo feature `nstat`): light per visible wall pixel of every building and model, written as JSON lines to the file in ATLASR_NSTAT
use crate::{tile::*, util::*};
use std::{collections::HashMap, io::Write, sync::Mutex};
type K = (u32, u32, u32);
static S: Mutex<Option<HashMap<K, ([f64; 6], String)>>> = Mutex::new(None);
/// kind 0 generic building, 1 model, 2 group of an official sheet; n, sum of light, lit pixels (> 0.10); same for the roof
pub fn add(t: &Tile, prim: u32, n: V3, em: V3) {
    let i = (prim & 0x0fffffff) as usize; let up = n.2 >= 0.5;
    let (k, name): (K, Box<dyn Fn() -> String>) = match prim >> 28 {
        WALL | ROOF => { let b = &t.blds[if prim >> 28 == WALL { t.walls[i].b as usize } else { i }]; if b.unit != 0 { return } ((0, b.item, 0), Box::new(move || format!("\"cls\":{},\"h\":{:.1},\"x\":{:.0},\"y\":{:.0}", b.cls, b.h, b.cx, b.cy))) }
        TRI => { let q = t.mesh.partition_point(|m| m.2 <= i) - 1; let (m, ii, base, _) = &t.mesh[q]; let inst = &t.w.inst[*ii]; if inst.station { return } let f = i - base; let g = if inst.tile { m.grp.get(f).copied().unwrap_or(0) } else { 0 }; ((1 + inst.tile as u32, *ii as u32, g), Box::new(move || { let b = if inst.tile { m.gbb.get(g as usize).copied().unwrap_or([0.0; 6]) } else { [0.0, 0.0, 0.0, 0.0, 0.0, inst.b[5] as f32] }; let (x, y, _) = inst.w([(b[0] + b[3]) * 0.5, (b[1] + b[4]) * 0.5, b[2]]); format!("\"slug\":\"{}\",\"g\":{},\"h\":{:.1},\"x\":{:.0},\"y\":{:.0}", inst.slug, g, b[5] - b[2], x, y) })) }
        _ => return };
    let l = em.lum() as f64; let mut s = S.lock().unwrap(); let e = s.get_or_insert_with(HashMap::new).entry(k).or_insert_with(|| ([0.0; 6], name())); let o = if up { 3 } else { 0 }; e.0[o] += 1.0; e.0[o + 1] += l; if l > 0.10 { e.0[o + 2] += 1.0 }
}
pub fn write() { if let (Ok(p), Some(m)) = (std::env::var("ATLASR_NSTAT"), S.lock().unwrap().as_ref()) { let mut f = std::fs::File::create(p).unwrap(); for (k, (v, n)) in m { writeln!(f, "{{\"k\":{},\"i\":{},{},\"v\":[{},{:.4},{},{},{:.4},{}]}}", k.0, k.1, n, v[0], v[1], v[2], v[3], v[4], v[5]).unwrap() } } }
