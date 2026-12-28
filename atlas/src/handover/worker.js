// The small private storage service behind the download links (Cloudflare Worker with one R2 bucket bound as B).
// To run it again: create a private R2 bucket with a rule that deletes objects after 7 days, put the SHA-256 (hex) of a long random upload key into HASH,
// deploy this file with the bucket bound as "B". PACK_URL is the address of the Worker, PACK_SECRET the upload key itself.
// CAP is the largest amount stored in all (bytes), PART the largest part, MAXN the number of parts of one object.
const HASH = "PUT_THE_SHA256_OF_THE_UPLOAD_KEY_HERE";
const CAP = 190e9, PART = 70e6, MAXN = 700;
const hex = async s => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, "0")).join("");
const same = (a, b) => { if (!a || !b || a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
const out = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const okKey = k => /^[A-Za-z0-9._-]{1,120}$/.test(k || "");
async function total(env) { let n = 0, c, l = []; do { const r = await env.B.list({ cursor: c }); for (const o of r.objects) { n += o.size; l.push({ key: o.key, size: o.size, uploaded: o.uploaded }); } c = r.truncated ? r.cursor : null; } while (c); return { n, l }; }
export default { async fetch(req, env) {
  try {
    const u = new URL(req.url), q = u.searchParams, p = u.pathname;
    if (p.startsWith("/d/") && (req.method === "GET" || req.method === "HEAD")) {
      const key = p.slice(3); if (!okKey(key)) return out({ error: "not found" }, 404);
      const h = await env.B.head(key); if (!h || !same(await hex(q.get("t") || ""), h.customMetadata && h.customMetadata.dl)) return out({ error: "not found" }, 404);
      const H = new Headers({ "content-type": (h.httpMetadata && h.httpMetadata.contentType) || "application/octet-stream", "content-disposition": 'attachment; filename="' + key + '"', etag: h.httpEtag, "accept-ranges": "bytes", "cache-control": "private, no-store", "x-robots-tag": "noindex" });
      let r = null; const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get("range") || ""), ir = req.headers.get("if-range");
      if (m && (m[1] || m[2]) && (!ir || ir === h.httpEtag)) { let a = m[1] ? +m[1] : Math.max(0, h.size - +m[2]), e = m[1] && m[2] ? Math.min(+m[2], h.size - 1) : h.size - 1; if (a > e || a >= h.size) { H.set("content-range", "bytes */" + h.size); return new Response(null, { status: 416, headers: H }); } r = { offset: a, length: e - a + 1 }; H.set("content-range", "bytes " + a + "-" + e + "/" + h.size); }
      H.set("content-length", String(r ? r.length : h.size));
      if (req.method === "HEAD") return new Response(null, { status: r ? 206 : 200, headers: H });
      const o = await env.B.get(key, r ? { range: r } : undefined); if (!o) return out({ error: "not found" }, 404);
      return new Response(o.body, { status: r ? 206 : 200, headers: H });
    }
    if (!same(await hex(req.headers.get("x-key") || ""), HASH)) return out({ error: "not found" }, 404);
    const key = q.get("key"), id = q.get("id");
    if (p === "/u/list") { const t = await total(env); return out({ total: t.n, objects: t.l }); }
    if (!okKey(key)) return out({ error: "bad key" }, 400);
    if (p === "/u/create" && req.method === "POST") { const t = await total(env); if (t.n + (+q.get("size") || 0) > CAP) return out({ error: "storage cap reached", total: t.n }, 507); if (!/^[0-9a-f]{64}$/.test(q.get("dl") || "")) return out({ error: "bad dl" }, 400); const m = await env.B.createMultipartUpload(key, { customMetadata: { dl: q.get("dl") }, httpMetadata: { contentType: q.get("type") || "application/octet-stream" } }); return out({ id: m.uploadId }); }
    if (p === "/u/part" && req.method === "PUT") { const n = +q.get("n"), c = +req.headers.get("content-length"); if (!(n >= 1 && n <= MAXN) || !(c > 0 && c <= PART)) return out({ error: "bad part" }, 400); const r = await env.B.resumeMultipartUpload(key, id).uploadPart(n, req.body); return out({ n: r.partNumber, etag: r.etag }); }
    if (p === "/u/complete" && req.method === "POST") { const L = await req.json(); const o = await env.B.resumeMultipartUpload(key, id).complete(L.map(x => ({ partNumber: x.n, etag: x.etag }))); return out({ key: o.key, size: o.size, etag: o.etag }); }
    if (p === "/u/abort" && req.method === "POST") { await env.B.resumeMultipartUpload(key, id).abort(); return out({ ok: true }); }
    if (p === "/u/delete" && req.method === "POST") { await env.B.delete(key); return out({ ok: true }); }
    return out({ error: "not found" }, 404);
  } catch (e) { return out({ error: String(e).slice(0, 300) }, 500); }
} };
