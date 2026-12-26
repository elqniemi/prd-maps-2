//! night: what is behind a lit window. Offices with rows of ceiling lamps, desks, partitions and blinds, homes with curtains; all by rule
use crate::vm::*;
use crate::scene::Scene;
fn rnd(s: u32, k: u32) -> f32 { hash(s ^ k.wrapping_mul(0x9e3779b9).wrapping_add(0x51)) as f32/4294967296.0 }
fn h3(a: i32, b: i32, c: u32) -> u32 { hash((a as u32).wrapping_mul(73856093) ^ (b as u32).wrapping_mul(19349663) ^ c.wrapping_mul(2654435761)) }
fn mix(a: V, b: V, t: f32) -> V { add(mul(a, 1.0-t), mul(b, t)) }
fn step(a: f32, b: f32, x: f32) -> f32 { let t = ((x-a)/(b-a)).clamp(0.0, 1.0); t*t*(3.0-2.0*t) }
/// seen from slightly below, so that ceiling, back wall and desks all show; dx: slant along the wall. x, y inside a room w wide and h high
fn office(sd: u32, pane: u32, x: f32, y: f32, w: f32, h: f32, dx: f32) -> V {
    let up = 0.24; let depth = 4.5+7.0*rnd(sd, 1); let m = rnd(sd, 2); let bs = if m < 0.26 { sd } else if m < 0.62 { pane } else { 0 };
    if bs != 0 && rnd(bs, 3) < 0.80 { let e = h*(1.0-0.90*rnd(bs, 4).powf(1.7)); if y > e { if y-e < 0.05 { return [0.20, 0.19, 0.18]; } let q = (y/h).clamp(0.0, 1.0); let pool = 0.30+0.34*q*q+0.10*((x/2.4+rnd(sd, 5))*6.2831853).cos()*q; let slat = 0.93+0.07*((y/0.10).fract()*6.2831853).cos(); return mul([1.0, 0.975, 0.93], pool*slat); } }
    let side = if dx > 0.0 { (w-x)/dx } else if dx < 0.0 { -x/dx } else { 1e9 }; let zc = (h-y)/up; let end = side.min(zc).min(depth);
    for n in 0..2u32 { let z = if n == 0 { 0.5+0.9*rnd(sd, 6) } else { depth*(0.45+0.25*rnd(sd, 7)) }; if z > end { break; } let (fx, fy) = (x+dx*z, y+up*z+0.18); let c = (fx/1.5).floor(); let k = h3(c as i32, n as i32, sd); let q = rnd(k, 1); let u = (fx/1.5-c-0.5).abs()*1.5;
        let top = if q < 0.42 { if u < 0.62 { 1.16 } else { 0.74 } } else if q < 0.50 { if u < 0.20 { 1.66-0.9*u } else { 0.74 } } else if q < 0.60 { 0.0 } else if q > 0.93 && n == 1 { 9.0 } else { 0.74 };
        if fy < top { if q < 0.30 && (fy-0.98).abs() < 0.14 && (u-0.32).abs() < 0.22 { return [0.34, 0.44, 0.56]; } let t = 0.10+0.16*rnd(k, 2)+0.10*step(0.0, 1.2, fy); return mul([1.0, 0.94, 0.86], t); } }
    if zc <= side && zc <= depth { let (qx, qz) = (x+dx*zc, zc); let row = ((qz/1.9+rnd(sd, 8)).fract()-0.5).abs()*1.9; let long = rnd(sd, 9) < 0.55; let a = ((qx/if long { 2.4 } else { 1.8 }).fract()-0.5).abs()*if long { 2.4 } else { 1.8 }; let lamp = if long { a < 0.80 && row < 0.17 } else { a < 0.30 && row < 0.30 }; if lamp { return [2.7, 2.7, 2.65]; } return mul([1.0, 0.985, 0.95], 0.80-0.022*qz); }
    if side < depth { return mul([0.96, 0.95, 0.92], 0.42+0.16*(y+up*side)/h); }
    let (qx, qy) = (x+dx*depth, y+up*depth); let c = (qx/1.8).floor(); let k = h3(c as i32, 3, sd); let q = rnd(k, 1); let f = (qx/1.8-c-0.5).abs()*1.8; let g = 0.34+0.24*(qy/h).clamp(0.0, 1.0);
    if q < 0.22 && qy < 2.05 && f < 0.45 { mul([0.80, 0.66, 0.52], g*0.72) } else if q > 0.80 && (qy-1.75).abs() < 0.38 && f < 0.62 { mul(mix([0.62, 0.70, 0.78], [0.86, 0.72, 0.56], rnd(k, 2)), g*0.85) } else { mul(mix([1.0, 0.98, 0.94], [0.92, 0.84, 0.74], rnd(sd, 10)), g) } }
fn home(sd: u32, x: f32, y: f32, w: f32, h: f32, dx: f32) -> V {
    let c = rnd(sd, 1); let open = if c < 0.42 { 0.0 } else if c < 0.80 { 0.14+0.30*rnd(sd, 2) } else { 0.5 }; let u = x/w; let q = (y/h).clamp(0.0, 1.0);
    if c < 0.42 || u < 0.5-open || u > 0.5+open { let f = 0.80+0.20*((x*(26.0+16.0*rnd(sd, 3))+6.0*rnd(sd, 4)).sin()*0.5+0.5); let t = [[1.0, 0.90, 0.75], [0.94, 0.95, 0.94], [1.0, 0.80, 0.62], [0.78, 0.86, 0.90], [1.0, 0.97, 0.90]][(rnd(sd, 5)*5.0) as usize%5]; let g = 0.24+0.70*(-((u-0.3-0.4*rnd(sd, 6))*1.7).powi(2)-((q-0.88)*1.35).powi(2)).exp(); return mul(t, f*g); }
    let d = 2.6+1.8*rnd(sd, 7); let (qx, qy) = (x+dx*d, y+0.24*d); let zc = (h-y)/0.24; if zc < d { let l = ((x+dx*zc-w*0.5).powi(2)+(zc-d*0.5).powi(2)).sqrt(); return if l < 0.26 { [2.3, 2.2, 2.0] } else { mul([1.0, 0.96, 0.88], 0.52+0.42*(-l*0.9).exp()) }; }
    let k = h3((qx/1.1).floor() as i32, 5, sd); let p = rnd(k, 1); if qy < 0.55+0.95*p*p { return mul([0.80, 0.66, 0.52], 0.16+0.16*p); } mul([[1.0, 0.95, 0.85], [0.95, 0.95, 0.92], [0.90, 0.84, 0.72], [1.0, 0.86, 0.74]][(rnd(sd, 8)*4.0) as usize&3], 0.36+0.28*(qy/h).clamp(0.0, 1.0)) }
/// light behind a pane of clean glass: offices are lit by floor, by zone or by room. -> strength, colour, seed, place in the room, size of the room
fn work(p: V, n: V, s: &Scene, i: usize) -> Option<(f32, V, u32, u32, f32, f32, f32, f32)> {
    let m = s.wall(i, n); let o = (m[0]*7.0) as i32 as u32; let k = (p[2]/4.0).floor(); let y = p[2]-k*4.0-0.80; let x = p[0]*m[1]-p[1]*m[0]; let j = (x/1.5).floor(); if y < 0.0 || x/1.5-j < 0.06 { return None; }
    let (z, r) = ((x/24.0).floor(), (x/6.0).floor()); let zs = h3(k as i32, z as i32, o ^ 0x77); let rs = h3(k as i32, r as i32, o); let t = rnd(zs, 1); let wide = t < 0.20; if !(rnd(rs, 1) < if wide { 0.92 } else if t > 0.58 { 0.10 } else { 0.33 }) { return None; }
    let ps = h3(k as i32, j as i32, o ^ 0x1234); let e = |s: u32, w: f32| ((rnd(s, 21)+rnd(s, 22)+rnd(s, 23)-1.5)*w).exp(); let lev = e(zs, 0.55)*e(rs, if wide { 0.25 } else { 0.7 })*(0.93+0.14*rnd(ps, 24))*if rnd(ps, 25) < 0.045 { 0.12 } else { 1.0 };
    let b = rnd(zs, 26)*0.75+rnd(rs, 27)*0.25; let col = mix(if b < 0.30 { [1.0, 0.72, 0.42] } else if b < 0.72 { [1.0, 0.84, 0.62] } else { [0.93, 0.95, 1.0] }, [1.0, 0.80, 0.55], 0.35*rnd(rs, 28));
    Some((lev, col, if wide { zs } else { rs }, ps, if wide { x-z*24.0 } else { x-r*6.0 }, y, if wide { 24.0 } else { 6.0 }, 3.2)) }
/// window of a punched wall: place in the window, its size, office or home
fn punched(p: V, m: V, obj: u32) -> (f32, f32, f32, f32, bool) { let ty = hash(obj ^ 0x9e37)%5; let sh = if ty == 1 { 3.9 } else { 3.2 }; let a = (p[2]/sh).rem_euclid(1.0); let w = if ty >= 3 { 6.4 } else { 3.0 }; let b = ((p[0]*m[1]-p[1]*m[0])/w).rem_euclid(1.0);
    let (a0, a1, b0, b1) = match ty { 1 => (0.24, 1.0, 0.0, 1.0), 2 => (0.34, 0.84, 0.035, 1.0), 0 => (0.30, 0.80, 0.12, 0.90), _ => if b < 0.35 { (0.28, 0.80, 0.05, 0.31) } else { (0.28, 0.80, 0.38, 0.64) } }; ((b-b0)*w, (a-a0)*sh, (b1-b0)*w, (a1-a0)*sh, ty == 1 || ty == 2 && obj & 1 == 0) }
impl Scene {
    /// glow of a surface as the camera sees it: rooms behind the panes, the street mirrored in the lowest ones
    pub fn glow_cam(&self, i: u32, p: V, n: V) -> V { let k = i as usize; let mt = self.mat[k]; if !self.night || n[2].abs() >= 0.5 || !matches!(mt, 8 | 11 | 12 | 13) { return self.glow(i, p, n); } let m = self.wall(k, n); let dx = 0.6*(self.f[0]*m[1]-self.f[1]*m[0]);
        let street = |g: f32| { let h = p[2]-self.foot[k]; if h > 22.0 { return [0.0; 3]; } let x = p[0]*m[1]-p[1]*m[0]; let q = Self::noise([x*0.55, p[2]*0.07, 4.0], 1.0); let q2 = Self::noise([x*0.17, p[2]*0.03, 9.0], 1.0); mul(mix([1.0, 0.62, 0.30], [0.95, 0.86, 0.74], q2), g*(-h.max(0.0)/6.5).exp()*(0.25+2.2*(q-0.35).max(0.0))) };
        if mt == 13 { return add(self.glow(i, p, n), street(0.10)); }
        if mt == 12 { let r = street(0.12); return match work(p, n, self, k) { Some((l, c, sd, ps, x, y, w, h)) => add(r, mul(mm(c, office(sd, ps, x, y, w, h, dx)), 1.25*l)), None => if Self::pane(p, m).0 == 1 { { let v = Self::pane(p, m); add(r, mul([0.0085, 0.0105, 0.0140], (0.5+0.9*(p[2]/4.0).rem_euclid(1.0))*(0.6+0.7*v.1)+if v.1 > 0.93 { 1.6 } else { 0.0 })) } } else { mul(r, 0.4) } }; }
        let (w, r, q) = Self::cell(p, m, self.obj[k]); if w != 1 { return self.glow(i, p, n); } if r >= 0.42 { return add(self.glow(i, p, n), street(0.10)); }
        let sd = hash((r*65536.0) as u32 ^ ((q*65536.0) as u32) << 16); let (x, y, ww, hh, of) = punched(p, m, self.obj[k]); let l = (0.42+1.0*q)*(0.75+0.5*rnd(sd, 31)); let b = (r*97.0).fract(); let c = mix(if b < 0.25 { [1.0, 0.70, 0.40] } else if b < 0.66 { [1.0, 0.82, 0.58] } else { [0.90, 0.94, 1.0] }, [1.0, 0.86, 0.66], 0.3*rnd(sd, 32));
        add(street(0.10), mul(mm(c, if of { office(sd, sd ^ 5, x, y, ww, hh, dx) } else { home(sd, x, y, ww, hh, dx) }), 1.35*l)) }
    /// mean of the same for light on its way through the scene
    pub fn office_mean(&self, k: usize, p: V, n: V) -> V { match work(p, n, self, k) { Some((l, c, ..)) => mul(c, 0.72*l), None => [0.0; 3] } }
}
