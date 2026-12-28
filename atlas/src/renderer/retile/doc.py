"""doc.py   writes the present state into docs/open_renderer.md"""
import json, re, time
A = '/home/user/prd-atlas/'; L = A + 'src/renderer/retile/'; G = json.load(open(L + 'groups.json')); d = {q.strip() for q in open(L + 'done.txt')}; o = {}
for k, (f, kind, t) in G.items(): q = o.setdefault((f, kind), [0, 0, 0, []]); q[0] += len(t); q[1] += len(t)*('new ' + k in d); q[2] += len(t)*('old ' + k in d); 'new ' + k in d or q[3].append(k)
s = [f'As of {time.strftime("%d %B %Y, %H:%M", time.gmtime())} UTC: {sum(q[1] for q in o.values())} of {sum(q[0] for q in o.values())} tiles drawn. `cut` = tiles with station openings; tiles of the city sheets without an opening leave no picture there.', '', '| folder | kind | tiles | drawn | of these compared | open groups |', '|---|---|---|---|---|---|']
s += [f'| {f} | {k} | {q[0]} | {q[1]} | {min(q[1], q[2])} | {(", ".join(q[3]) or "none") if len(q[3]) < 5 else f"{q[3][0]} to {q[3][-1]} ({len(q[3])} groups)"} |' for (f, k), q in o.items()]
p = A + 'docs/open_renderer.md'; t = open(p).read(); a, b = t.split('## State\n', 1); c = b.index('\nGreen roofs on the city sheets'); open(p, 'w').write(a + '## State\n\n' + '\n'.join(s) + '\n' + b[c:])
