"""Legend samples of open, under construction and planned lines, drawn like the renderer's network layers. All ratios are those of src/renderer/src/symb.rs, as shares of the ribbon width w:
city sheets with lines: net (lines.sh 4.4 mm, EDGE_MM 0.3,0.2, dark); overview by day: lines2d (dark), by night: lines2 (light edge); wall: ribbons of the base tiles;
editions without lines: glass tubes of 5.8 m (ghost), overview: narrow tracks (slim), left half as above ground, right half as below. After a change of the renderer's style change it here too."""
import numpy as np, lift
def _lin(h): h = h.lstrip('#'); v = np.array([int(h[i:i+2], 16) for i in (0, 2, 4)])/255.; return np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4)
def _hex(v): v = np.clip(v, 0, 1); v = np.where(v <= .0031308, v*12.92, 1.055*v**(1/2.4)-.055); return '#%02X%02X%02X' % tuple(int(round(x*255)) for x in v)
def _smooth(a, b, x): t = min(max((x-a)/(b-a), 0), 1); return t*t*(3-2*t)
def _mix(a, b, t):                                                     # opacity t of a over b, in the values of the picture as tiles.over does
    p, q = (np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], 'f8') for h in (a, b)); return '#%02X%02X%02X' % tuple(int(round(v)) for v in q+(p-q)*t)
UNIT = {'net': ((2.3, .9), (3.1, 1.9)), 'band': ((2.3, .9), (1., .9)), 'tube': ((27/5.8, 9/5.8), (11/5.8, 13/5.8)), 'slim': ((4.6, 1.8), (6.2, 3.8))}      # length of a piece and of the gap: under construction, planned
def kind(name, mode, S): return ('slim' if name == 'overview' else 'tube') if mode[0] == 'R' else 'net' if S < 10 or name == 'overview' else 'band'
def length(k): on, gap = UNIT[k][0]; n = 4 if k == 'slim' else 3; return n*on+(n-1)*gap                 # three pieces, two fields; narrow tracks: two pieces above ground, two below
def dashes(k, st, L):
    """pieces on the length L, a whole one at each end; pieces and gaps stretched alike"""
    if st == 'O': return [(0, L)]
    on, gap = UNIT[k][st == 'P']; n = max(2, round((L+gap)/(on+gap))); f = L/(n*on+(n-1)*gap); return [(i*(on+gap)*f, (i*(on+gap)+on)*f) for i in range(n)]
def sample(name, k, st, x, y, w, c, night, paper, rail=False):
    """primitives of one sample, left end x, axis y, ribbon width w (mm)"""
    c = '#737A80' if k == 'net' and c == '#3C4650' else c      # the wide ribbons have this grey for high-speed rail
    G = '#70604F' if night else '#B2ADA4'      # mean ground, on which glass tubes and traces lie
    c = lift.hexa(c) if night else c; L = length(k); D = dashes(k, st, L); O = []; r = lambda a, b, h, f, rad=0: O.append(['r', x+a*w, y-h*w, (b-a)*w, 2*h*w, rad*w, f, None, 0, None])
    if k == 'net':
        if name == 'overview':
            hw = .5*(.5625 if rail else 1); case = .17*hw; out = 0 if night else min(max((.0625 if rail else .1125)-case, 0), case); hw += out; case += out
        else: hw = .5*(.61 if rail else 1); case = (.2 if rail else .3)/4.4
        Y = float(_lin(c)@[.2126, .7152, .0722]); f = .45-.05*_smooth(.30, .45, Y)
        if name == 'overview' and night: edge = _mix('#FFFFFF', paper, .88); field = edge
        else: q = c.lstrip('#'); edge = _hex(_lin(c)*f**2.2); field = '#F3F3F3'
        for a, b in [(0, L)] if st != 'P' else D: r(a, b, hw, edge, hw if st == 'O' else 0)
        if st == 'U': r(case, L-case, hw-case, field)
        for a, b in D:
            if st == 'U': a, b = max(a, case), min(b, L-case)
            else: a, b = a+case, b-case
            r(a, b, hw-case, c, hw-case if st == 'O' else 0)
        m = 1-_smooth(.20, .30, Y)
        if st == 'O' and not rail and m > 0: r(hw, L-hw, (hw-case)*.14, _mix('#FFFFFF', c, .34*m))
    elif k == 'band':
        r(0, L, .5, _mix('#FFFFFF', paper, .96*(.75 if st == 'P' else 1)), .5)
        for a, b in D: r(max(a, .11), min(b, L-.11), .39, c, .39 if st == 'O' else 0)
    elif k == 'slim':
        up = (lambda h: _mix('#FFFFFF', h, .16)) if night else (lambda h: h); dim = (lambda h: _mix(h, '#000000', .36)) if night else (lambda h: h)
        from tiles import trace                                        # above ground a light deck with the core in the line colour, below ground a trace of the colour alone; planned lines are traces everywhere
        q = c.lstrip('#'); t = float(trace(np.array([[int(q[i:i+2], 16) for i in (0, 2, 4)]], 'u1'), night)[0])*(.85 if st == 'P' else 1); m = 0 if st == 'P' else L/2; f = _mix(up(c), G, t)
        if m:
            r(0, m, .645, dim('#2E3438')); r(.145, m, .5, dim('#E9E6DF'))
            for a, b in D: b > a < m and r(max(a, .145), min(b, m), .258, up(c))
        for a, b in D: b > m and r(max(a, m), b, .5, f)
    else:
        from tiles import trace
        light = c if c == '#3C4650' and st != 'O' and not night else _hex(_lin(c)*.82+.18); q = light.lstrip('#'); t = 2*float(trace(np.array([[int(q[i:i+2], 16) for i in (0, 2, 4)]], 'u1'), night)[0])
        for a, b in D:
            for u in np.linspace(1, .1, 10): r(a, b, .5*u, _mix(light, G, min((.34+.42*(u-.05)**4)*t, 1)))
            m = _mix('#FFFFFF', _mix(light, G, min(.35*t, 1)), .30); O.append(['r', x+a*w, y-(.38+.12)*.5*w, (b-a)*w, .12*w, 0, m, None, 0, None])
    return O
