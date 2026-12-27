//! path integrator: explicit light sampling (light tree + resampling), GGX, separate buffers for the denoiser
use crate::{facade::fres, light::*, math::*, scene::*, sky::*, surf::*};
pub struct Ctx<'a> { pub sc: &'a Scene, pub sky: &'a Sky, pub wv: Waves, pub day: f32, pub bounces: usize, pub clamp: f32, pub rr: f32, pub split: usize }
/// a sampled direction: k weight, pb density, spread half-angle of the lobe
#[derive(Clone, Copy)] struct Bnc { d: V3, k: V3, spec: bool, delta: bool, pb: f32, spread: f32 }
#[derive(Clone, Copy, Default)] pub struct Px { pub e: V3, pub d: V3, pub s: V3, pub alb: V3, pub sa: V3, pub n: V3, pub z: f32, pub w: f32 }
#[inline] fn ggx_d(nh: f32, a: f32) -> f32 { let a2 = a * a; let k = nh * nh * (a2 - 1.0) + 1.0; a2 / (PI * k * k).max(1e-12) }
#[inline] fn g1(c: f32, a: f32) -> f32 { let a2 = a * a; 2.0 * c / (c + (a2 + (1.0 - a2) * c * c).sqrt()).max(1e-6) }
#[inline] fn schlick(f0: f32, c: f32) -> f32 { f0 + (1.0 - f0) * (1.0 - c.clamp(0.0, 1.0)).powi(5) }
/// microfacet sample over visible normals (Heitz 2018)
fn vndf(v: V3, n: V3, a: f32, u: (f32, f32)) -> V3 { let (t, b) = basis(n); let l = v3(v.dot(t), v.dot(b), v.dot(n)); let vh = v3(l.x * a, l.y * a, l.z.max(1e-4)).norm(); let q = vh.x * vh.x + vh.y * vh.y; let t1 = if q > 0.0 { v3(-vh.y, vh.x, 0.0) * (1.0 / q.sqrt()) } else { v3(1.0, 0.0, 0.0) }; let t2 = vh.cross(t1); let r = u.0.sqrt(); let (s, c) = (2.0 * PI * u.1).sin_cos(); let p1 = r * c; let k = 0.5 * (1.0 + vh.z); let p2 = (1.0 - k) * (1.0 - p1 * p1).max(0.0).sqrt() + k * r * s; let h = t1 * p1 + t2 * p2 + vh * (1.0 - p1 * p1 - p2 * p2).max(0.0).sqrt(); let h = v3(h.x * a, h.y * a, h.z.max(0.0)).norm(); (t * h.x + b * h.y + n * h.z).norm() }
impl<'a> Ctx<'a> {
    #[inline] fn eps(p: V3) -> f32 { 2e-3 + 3e-6 * (p.x.abs() + p.y.abs() + p.z.abs()) }
    /// density of the direction l among reflections drawn with vndf()
    #[inline] fn pdf(s: &Surf, v: V3, l: V3) -> f32 { let h = (l + v).norm(); let nv = s.n.dot(v).max(1e-3); ggx_d(s.n.dot(h).max(0.0), s.alpha) * g1(nv, s.alpha) / (4.0 * nv) }
    /// light from sampled emitters and the sun: (diffuse without albedo, glossy)
    #[inline(never)] fn direct(&self, s: &Surf, v: V3, r: &mut Rng, wantd: bool, ps: f32, keep: &mut Option<Pick<'a>>) -> (V3, V3) {
        let (mut dd, mut ds) = (O3, O3); let nv = s.n.dot(v).max(1e-3); let org = s.p + s.ng * Self::eps(s.p); let spec = |l: V3| -> f32 { let nl = s.n.dot(l); if nl <= 0.0 { return 0.0 } let h = (l + v).norm(); let a = s.alpha.max(0.02); let f = if s.water { fres(v.dot(h).max(0.0), 1.333) } else { schlick(s.f0, v.dot(h)) }; ggx_d(s.n.dot(h).max(0.0), a) * g1(nl, a) * g1(nv, a) * f / (4.0 * nv) };
        if self.day > 0.5 { let u = r.d2(); let (t, b) = basis(self.sky.sun); let q = u.0.sqrt() * 0.0075; let (sn, cs) = (u.1 * 2.0 * PI).sin_cos(); let l = (self.sky.sun + t * (q * cs) + b * (q * sn)).norm(); let c = s.n.dot(l); let back = s.back.maxc() > 0.0; if (c > 0.0 && s.ng.dot(l) > 0.0) || back { let o = if s.ng.dot(l) > 0.0 { org } else { s.p - s.ng * Self::eps(s.p) }; if !self.sc.blocked(o, l, 0.0, 1e6) { let e = self.sky.sunc; dd += e * ((c.max(0.0) + if back { 0.35 * (c * 0.5 + 0.5).max(0.0) } else { 0.0 }) / PI); if c > 0.0 { ds += e * spec(l) } } } return (dd, ds) }
        let lb = if s.alpha < 0.5 { let m = s.n * (2.0 * nv) - v; Some(Lobe { r: m, w: (s.alpha * 1.6).max(0.05), k: if s.water { fres(nv, 1.333) } else { schlick(s.f0, nv) } * PI }) } else { None }; let kd = if wantd { s.alb.lum().max(0.004) } else { 0.0 };
        let mut best: Option<(V3, V3, V3, f32)> = None; let mut ws = 0.0; const M: usize = 4;
        let mut pk = self.sc.tree.ray(s.p, s.n, kd, lb); let u0 = r.f(); let mut ur = r.f(); let w0 = r.d2();
        for i in 0..M { let u = (i as f32 + u0) / M as f32; let w2 = { const A: f32 = 0.7548777; const B: f32 = 0.5698403; ((w0.0 + A * i as f32).fract(), (w0.1 + B * i as f32).fract()) }; let Some((q, pdf)) = pk.pick(u) else { continue };
            let mut pl = 0.0; let (l, dist, e, g) = if q.kind <= 2 { let v = q.p - s.p; let d2 = v.dot(v).max(0.04); let dist = d2.sqrt(); let l = v / dist; (l, dist, q.inten(-l), 1.0 / d2) } else { let (pt, ar) = if q.kind == 5 { let k = w2.0.sqrt(); (q.p + q.a * (1.0 - k) + q.b * (w2.1 * k), 0.5 * q.a.cross(q.b).len()) } else { (q.p + q.a * (w2.0 * 2.0 - 1.0) + q.b * (w2.1 * 2.0 - 1.0), 4.0 * q.a.cross(q.b).len()) }; let v = pt - s.p; let d2 = v.dot(v); let dist = d2.sqrt().max(1e-3); let l = v / dist; let c = -q.n.dot(l); let c = if q.kind == 4 { c.abs() } else { c }; if c <= 0.0 { continue } pl = pdf * d2 / (c * ar); (l, dist, q.e, c * ar / d2.max(ar * 0.06)) };
            let c = s.n.dot(l); if c <= 0.0 || s.ng.dot(l) <= 0.0 { continue } let ld = if wantd { e * (g * c / PI) } else { O3 }; let ls = if s.alpha < 0.03 { O3 } else { e * (g * spec(l) * if q.kind > 2 && s.alpha < 0.5 { let b = ps * Self::pdf(s, v, l); pl * pl / (pl * pl + b * b).max(1e-30) } else { 1.0 }) }; let tgt = (ld * s.alb + ls).lum(); if tgt <= 0.0 { continue } let w = tgt / (pdf * M as f32); ws += w; let k = w / ws; if ur < k { ur = (ur / k).min(0.9999999); best = Some((ld, ls, l * (dist * 0.9995 - 0.01).max(0.0), tgt)) } else { ur = ((ur - k) / (1.0 - k)).min(0.9999999) } }
        if let Some((ld, ls, to, tgt)) = best { let dist = to.len(); let k = ws / tgt; /* on water the own mast and arm of a lamp throw no shadow: the lamp is wider than the point that stands for it */ /* and the glow of a shore comes from many points: the shadow ray of water ends up to 14 m beside the lamp, so that no single mast cuts it */ let (sd, far) = if s.water && dist > 25.0 { let q = v3(-to.y, to.x, 0.0).norm() * ((r.d2().0 - 0.5) * 28.0f32.min(dist * 0.3)) + to; let l = q.len(); (q / l, l - 6.0) } else { (to / dist, dist) }; if far < 0.02 || !self.sc.blocked(org, sd, 0.0, far) { dd += ld * k; ds += ls * k } else if s.water { dd += ld * k } /* light scattered in the water shows no sharp shadows */ } *keep = Some(pk); (dd, ds)
    }
    /// direction of sample i of a pixel
    pub fn ray(&self, x: u32, y: u32, i: u32) -> V3 { let cam = &self.sc.cam; let j = Rng::new(x, y, i).d2(); let tent = |u: f32| { let u = u * 2.0; if u < 1.0 { u.sqrt() - 1.0 } else { 1.0 - (2.0 - u).sqrt() } }; let ps = 2.0 * cam.t / cam.w as f32; let (px, py) = ((x as f32 + 0.5 + tent(j.0) * 0.8 - cam.w as f32 * cam.cx) * ps, (cam.h as f32 * cam.cy - y as f32 - 0.5 - tent(j.1) * 0.8) * ps); (cam.f + cam.r * px + cam.u * py).norm() }
    /// one camera path along d with its first hit; full = false stops after the light that is seen directly
    pub fn path(&self, x: u32, y: u32, i: u32, full: bool, d: V3, first: Option<Hit>) -> Px {
        let sc = self.sc; let ps = 2.0 * sc.cam.t / sc.cam.w as f32; let mut r = Rng::new(x, y, i).skip(1); let o = sc.cam.p; let mut out = Px::default();
        let Some(h) = first else { out.e = self.sky.miss(o, d); out.z = 9e4; out.n = -d; return out };
        let (thr, ins) = self.sky.haze(o.z, d, h.t); out.e = ins; let foot = h.t * ps; let s = surface(sc, &self.wv, &h, o, d, self.day, foot, r.d2()); let v = -d; let fr = Self::fr(&s, v);
        if s.em.maxc() > 0.0 { out.e += thr * if s.delta { s.em * (1.0 - fr) } else { s.em } }
        out.z = h.t; out.n = if s.water { v3(0.0, 0.0, 1.0) } else { s.n }; out.w = if s.water { 1.0 + smooth(0.5, 6.0, foot / (-d.z).max(1e-4)) } else if s.delta && foot > 0.10 { 0.5 } else { 0.0 }; let kd = s.alb * (1.0 - fr); let al = kd.lum(); let gloss = s.delta || s.alpha < 0.5; out.alb = thr * kd; out.sa = if gloss { thr * s.tint * fr } else { O3 }; if !full { return out }
        let ps_ = Self::pspec(&s, fr, al); let mut pk = None;
        if !(s.delta && al <= 0.0) { let (a, b) = self.direct(&s, v, &mut r, al > 0.0, ps_, &mut pk); out.d += self.cl(thr * kd * a); if gloss { out.s += self.cl(thr * b) } }
        if s.delta && al > 0.0 { // glass seen directly: reflection and frame both, no draw between them
            if let Some(b) = self.bounce(&s, v, fr, al, kd, 1.0, &mut r) { out.s += self.tail(&s, &b, thr * b.k, foot, ps, None, &mut r) } let q = (al * 6.0).clamp(0.2, 1.0); if r.f() < q { if let Some(b) = self.bounce(&s, v, fr, al, kd, 0.0, &mut r) { out.d += self.tail(&s, &b, thr * b.k / q, foot, ps, None, &mut r) } } return out }
        let n = if s.water { self.split } else { 1 }; let k = 1.0 / n as f32; for _ in 0..n { let Some(b) = self.bounce(&s, v, fr, al, kd, ps_, &mut r) else { continue }; let c = self.tail(&s, &b, thr * b.k, foot, ps, if n > 1 { pk.clone() } else { pk.take() }, &mut r) * k; if b.spec { out.s += c } else { out.d += c } } out
    }
    #[inline] fn cl(&self, c: V3) -> V3 { if !c.ok() { return O3 } let m = c.maxc(); if m > self.clamp { c * (self.clamp / m) } else { c } }
    /// share of the light a surface reflects without entering it
    #[inline] fn fr(s: &Surf, v: V3) -> f32 { let nv = s.n.dot(v).max(1e-3); let f = if s.water { fres(nv, 1.333) } else if s.delta { let f = fres(nv, 1.52); (2.0 * f / (1.0 + f)).max(s.f0 + (1.0 - s.f0) * (1.0 - nv).powi(5)) } else { schlick(s.f0, nv) }; if s.alpha >= 0.5 { f * 0.6 } else { f } }
    #[inline] fn pspec(s: &Surf, fr: f32, al: f32) -> f32 { if s.delta && al <= 0.0 { 1.0 } else if s.delta || s.alpha < 0.5 { (fr / (fr + al).max(1e-4)).clamp(0.08, 0.92) } else { 0.0 } }
    /// next direction, glossy or diffuse
    #[inline] fn bounce(&self, s: &Surf, v: V3, fr: f32, al: f32, kd: V3, ps: f32, r: &mut Rng) -> Option<Bnc> {
        if r.f() < ps { let a = if s.delta { 0.0 } else { s.alpha.max(0.012) }; let hn = if a < 0.013 { s.n } else { vndf(v, s.n, a, r.d2()) }; let mut l = hn * (2.0 * v.dot(hn)) - v; if l.dot(s.ng) <= 0.0 { if s.water { l.z = l.z.abs() + 1e-3; l = l.norm() } else if s.delta { l = s.ng * (2.0 * v.dot(s.ng)) - v } else { return None } } let f = if s.water { fres(v.dot(hn).max(0.0), 1.333) } else if s.delta { fr } else { schlick(s.f0, v.dot(hn)) }; let g = if a < 0.013 { 1.0 } else { g1(s.n.dot(l).max(1e-3), a) }; let dl = a < 0.03; Some(Bnc { d: l, k: (if s.water { I3 } else { s.tint }) * (f * g / ps), spec: true, delta: dl, pb: if dl { 0.0 } else { ps * Self::pdf(s, v, l) }, spread: a * 1.5 }) }
        else { if al <= 0.0 { return None } let back = s.back.maxc() > 0.0 && r.f() < 0.25; let l = cos_hemi(if back { -s.n } else { s.n }, r.d2()); if !back && l.dot(s.ng) <= 0.0 { return None } Some(Bnc { d: l, k: kd * (1.0 / (1.0 - ps)), spec: false, delta: false, pb: 0.0, spread: 0.4 }) }
    }
    /// light that arrives along the ray b which left the surface s
    fn tail(&self, s0: &Surf, b0: &Bnc, thr: V3, foot: f32, ps: f32, pk: Option<Pick<'a>>, r: &mut Rng) -> V3 {
        let sc = self.sc; let start = |s: &Surf, d: V3| s.p + s.ng * (Self::eps(s.p) * if d.dot(s.ng) < 0.0 { -1.0 } else { 1.0 }); let mut o = start(s0, b0.d); let mut b = *b0; let mut thr = thr; let mut foot = foot; let mut spread = if b.spec { ps.max(b.spread) } else { b.spread }; let mut pk = pk; let mut sum = O3;
        for dep in 1..self.bounces { let d = b.d;
            let Some(h) = sc.trace(o, d, 0.0, 6e5) else { let mut c = self.sky.miss(o, d); if self.day > 0.5 && b.delta && d.dot(self.sky.sun) > 0.99995 { c += self.sky.sunc * 40.0 } sum += self.cl(thr * c); break };
            if !b.delta || h.t > 300.0 { let (tr, ins) = self.sky.haze(o.z, d, h.t); sum += self.cl(thr * ins); thr *= tr }
            foot += h.t * spread; let s = surface(sc, &self.wv, &h, o, d, self.day, foot.max(h.t * 0.02), r.d2()); let v = -d; let fr = Self::fr(&s, v);
            if s.em.maxc() > 0.0 { // lights that are also sampled explicitly: the reflected ray and the light sample share the work by their densities
                let k = if !s.lit || b.delta { 1.0 } else if !b.spec { 0.0 } else if let (Some(p), Some(&i)) = (&mut pk, sc.tree.of.get(&sc.light_id(&h, s.p))) { let q = &sc.tree.l[i as usize]; let ar = q.a.cross(q.b).len() * if q.kind == 5 { 0.5 } else { 4.0 }; let w = s.p - p.p; let c = q.n.dot(d).abs().max(1e-4); let pl = p.prob(i) * w.dot(w) / (c * ar).max(1e-9); b.pb * b.pb / (b.pb * b.pb + pl * pl).max(1e-30) } else { 1.0 };
                if k > 0.0 { sum += self.cl(thr * if s.delta { s.em * (1.0 - fr) } else { s.em } * k) } }
            // what follows is reflected light: computed with a probability after its possible share in the pixel
            let kd = s.alb * (1.0 - fr); let al = kd.lum(); if self.rr > 0.0 { let q = (thr.lum() * (al + fr) * self.rr).clamp(0.10, 1.0); if q < 1.0 { if r.f() >= q { break } thr *= 1.0 / q } }
            let gloss = s.delta || s.alpha < 0.5; let ps_ = Self::pspec(&s, fr, al); pk = None; if !(s.delta && al <= 0.0) { let (a, c) = self.direct(&s, v, r, al > 0.0, ps_, &mut pk); sum += self.cl(thr * (kd * a + if gloss { c } else { O3 })) }
            if dep + 1 == self.bounces { break } let Some(n) = self.bounce(&s, v, fr, al, kd, ps_, r) else { break }; thr = thr * n.k; spread = if n.spec { spread.max(n.spread) } else { n.spread }; b = n; o = start(&s, b.d); let q = thr.maxc().min(0.95); if q < 0.05 { if r.f() > q * 20.0 { break } thr *= 1.0 / (q * 20.0) } }
        sum
    }
    /// street lamps are far smaller than a pixel: visibility is traced and their light added directly to the film. (x, y, radiance*pixels, radius)
    pub fn splats(&self) -> Vec<[f32; 6]> {
        let cam = &self.sc.cam; let ps = 2.0 * cam.t / cam.w as f32; let mut o = vec![]; for l in &self.sc.lamps { if l.r < 0.05 { continue } /* hidden in a crown: only its light */ let v = l.p - cam.p; let z = v.dot(cam.f); if z < 2.0 { continue } let (x, y) = (v.dot(cam.r) / z / ps + cam.w as f32 * cam.cx, cam.h as f32 * cam.cy - v.dot(cam.u) / z / ps); if x < -20.0 || y < -20.0 || x > cam.w as f32 + 20.0 || y > cam.h as f32 + 20.0 { continue }
            let dist = v.len(); let d = v / dist; let (a, b) = basis(d); let mut vis = 0.0; for k in 0..6 { let q = l.p + (a * [0.0, 0.8, -0.8, 0.0, 0.5, -0.5][k] + b * [0.0, 0.0, 0.0, 0.8, -0.5, 0.5][k]) * l.r; let w = q - cam.p; let t = w.len(); if !self.sc.blocked(cam.p, w / t, 0.3, t - 0.8) { vis += 1.0 / 6.0 } } if vis <= 0.0 { continue }
            let (tr, _) = self.sky.haze(cam.p.z, d, dist); let om = ps * ps * (z / dist).powi(3); /* view key lamphead: the glass of near lamps glows also when seen from high above */ let hd = if l.kind == 0 { self.sc.cfg["lamphead"].as_f64().unwrap_or(0.0) as f32 * smooth(1700.0, 800.0, dist) } else { 0.0 }; let li = l.inten(-d); let li = if hd > 0.0 && li.lum() < l.e.lum() * hd { l.e * hd } else { li }; let e = li * tr * (self.sc.splat * vis / (dist * dist) / om); if e.lum() > 1e-4 { o.push([x, y, e.x, e.y, e.z, l.r / dist / ps]) } } o
    }
}
