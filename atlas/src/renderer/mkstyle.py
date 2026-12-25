"""writes style.json: ground-cover and road styling keyed by the class ids of src/ground/classes.py"""
import json, os
A = {}; L = {}
def a(ids, rgb, pri, mat="", alpha=1, water=False, z=0, jit=.06):
    for i in ids if isinstance(ids, (list, tuple)) else [ids]: A[str(i)] = {k: v for k, v in dict(rgb=rgb, pri=pri, mat=mat, a=alpha, water=water, z=z, jit=jit).items() if v not in ("", False) or k in ("pri",)}
# translucent tints keep the raster land cover / satellite texture visible
a([34, 36, 54], "#c6bfb3", 10, alpha=.35); a(35, "#c1bebb", 10, alpha=.45); a(40, "#c9c9b4", 12, alpha=.3); a(31, "#cdd2a0", 14, "field", .35); a(32, "#a9bd84", 15, "field", .4); a(33, "#dfe6e2", 16, alpha=.8)
a(50, "#c2cda4", 18, "grass", .8); a(28, "#8ba274", 20, "forest", .35); a(29, "#a9b688", 21, "grass", .35); a(18, "#cdb899", 22, "sand", .75); a(39, "#d0c0a4", 23, "sand", .55); a(20, "#b4b0ac", 24, "container", .85); a(41, "#bdb8b1", 25, alpha=.6); a(30, "#b6c893", 26, "grass", .55)
a(12, "#efe2be", 30, "sand"); a(13, "#bdb2a1", 31, "rock", .7); a(27, "#bfb59a", 32, "tidal", .55); a(26, "#8aa67f", 33, "forest", .5)
a(22, "#93b9b0", 34, "pond", .95, jit=.22); a([23, 24, 25], "#93c0bf", 36, "water", water=True)
a(52, "#d3cdab", 39, alpha=.5); a(1, "#aec893", 40, "grass", .75); a(2, "#a3c688", 41, "grass", .9); a(19, "#bfc7a9", 42, "grass", .7); a(37, "#d9ceb5", 43, alpha=.55); a(38, "#dccdc4", 43, alpha=.5); a(49, "#c3cda9", 44, "grass", .55); a(53, "#d8c7a8", 45, alpha=.5); a(45, "#bdbbbd", 46, "concrete", .8); a(59, "#d6c7b6", 47, alpha=.6)
a(9, "#babbbb", 50, "asphalt", .95); a(10, "#dcd4c8", 52, "concrete", .9); a(55, "#c2c2c0", 56, "asphalt"); a(58, "#a9bf92", 57, "grass"); a(21, "#4d6183", 58, "solar"); a(57, "#9fc283", 59, "grass", .9); a(3, "#8fc474", 60, "grass"); a(48, "#dfb68a", 61, "court"); a(4, "#f0e4c4", 62, "sand"); a(7, "#c07a62", 63, "court"); a(5, "#7fb56a", 64, "grass"); a(6, "#8aa79c", 65, "court"); a(16, "#bdbdb9", 66, "concrete"); a(46, "#84aaa6", 67, "pond"); a(15, "#9c9fa1", 68, "asphalt"); a(14, "#7f8387", 70, "asphalt"); a(17, "#a5a8a8", 71, "asphalt"); a(8, "#7cbfcd", 72, "pond"); a(56, "#7fb2b0", 73, "pond")
a(42, "#c6c2b9", 74, "concrete", z=3); a(43, "#b5aea3", 75, "rock", z=2.2); a(11, "#d2cbbf", 80, "concrete", z=3.2); a(51, "#dbd7cf", 81, "concrete", z=1.1); a(44, "#cbc8c2", 82, "concrete", 0); a(47, "#ecebe6", 84, z=12)
def l(ids, rgb, pri, kind="road", min_px=.7, case=None, case_mm=0, alpha=1, max_S=1e9):
    for i in ids if isinstance(ids, (list, tuple)) else [ids]:
        L[str(i)] = dict(rgb=rgb, pri=pri, kind=kind, min_px=min_px, a=alpha)
        if case: L[str(i)].update(case=case, case_mm=case_mm)
        if max_S < 1e9: L[str(i)]["max_S"] = max_S
cs = "#9d9a94"
l([32, 33], "#8fbcbc", 5, "water", .5, alpha=.8); l([30, 31], "#93c0bf", 6, "none"); l(45, "#c6c2b9", 8, "none"); l([41, 44, 47], "#b9b4aa", 10, "path", .35, alpha=.7, max_S=30); l(40, "#b7afa3", 10, "path", .35, alpha=.8, max_S=40)
l(11, "#b8a27c", 12, "path", .45, alpha=.75, max_S=60); l([10, 12, 13], "#d9cfbf", 13, "path", .4, alpha=.8, max_S=30); l(9, "#cbbb98", 14, "path", .6, alpha=.8)
l(7, "#c6c5c1", 20, min_px=.5, alpha=.85); l(8, "#d8d0c4", 21, min_px=.6); l([6, 18], "#cfcdc8", 22, min_px=.7); l(19, "#8f9294", 22)
l([26, 27, 28], "#aba69f", 25, "rail", .5, alpha=.7); l([22, 23], "#a59f97", 30, "rail", .7); l(24, "#a8a6a4", 31, "rail", .8); l(25, "#aaa6a4", 31, "rail", .7)
l(5, "#dcdad4", 40, min_px=1, case=cs, case_mm=.012); l(16, "#e2ded0", 41, min_px=.9, case=cs, case_mm=.012); l(17, "#d7cfc4", 41, min_px=.8); l(4, "#e4dfcd", 42, min_px=1.1, case=cs, case_mm=.015); l(3, "#e8dfc2", 43, min_px=1.3, case=cs, case_mm=.018); l([14, 15], "#ead9b0", 44, min_px=1.0, case=cs, case_mm=.015); l(2, "#ecd9ab", 45, min_px=1.5, case=cs, case_mm=.02); l(1, "#efd29a", 46, min_px=1.7, case="#94897a", case_mm=.022)
l(20, "#9c9fa1", 50, "runway"); l(21, "#7f8387", 51, "runway"); l([34, 35, 36, 37, 38, 39, 42, 43, 46], "#aaaaaa", 60, "none")
json.dump(dict(areas=A, lines=L), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.json"), "w"), indent=0)
