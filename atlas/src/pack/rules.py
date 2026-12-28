"""What goes into the archive and why. Paths are relative to the project folder; the first rule that matches decides.
ROOTS: folders beside the project that are packed under another name. PICK: from such a folder only these paths. EXTRA: single files packed at another place.
Classes: code, render (needed to draw), source (needed to remake the render data), output (finished products), None = left out."""
HOME = '..'
ROOTS = {'metro-map': '../metro-map', 'data/raw/hktwin/packs': '@twin'}      # @twin = path in pack_private.json
PICK = {'data/raw/hktwin/packs': ['data/%s.hk' % n for n in 'terrain highways grade streetscape luminaires rail rail_profiles roofs'.split()]+['data/*.txt', 'src/facade_districts.hpp', 'licenses/*', 'docs/sources.md']}
EXTRA = [('metro-map/data/ras.npz', 'data/work/metro/ras.npz'), ('metro-map/data/ov_division.parquet', 'data/work/metro/ov_division.parquet'), ('metro-map/data/ov_land_cover.parquet', 'data/work/metro/ov_land_cover.parquet'), ('metro-map/data/wstn.json', 'data/work/metro/wstn.json')]+[(f'metro-map/data/work/{q}', f'data/work/metro/work/{q}') for q in ('qb/lay.json', 'vd/lay.json', 've/before.json', 've/lay.json', 'we/lay.json')]
TOP = 'src/pack/files/'          # files of this folder stand at the top of the archive
RULES = [
 # never
 ('**/__pycache__/**', None, 'cache'), ('**/*.pyc', None, 'cache'), ('**/*.log', None, 'log'), ('out/stations/*.[0-9]*.pdf', None, 'unfinished file'), ('**/.git/**', None, 'version control'), ('**/*.bak*', None, 'backup'), ('**/*.tmp*', None, 'unfinished file'), ('**/*.new', None, 'unfinished file'), ('**/*.new.*', None, 'unfinished file'), ('**/*.part', None, 'unfinished file'), ('**/*.lock.*', None, 'lock'),
 ('data/ref_photos/**', None, 'reference photographs'), ('**/compare_*', None, 'comparison with reference photographs'), ('pack_private.json', None, 'private names'),
 ('src/**/target/**', None, 'build output'), ('*.whl', None, 'public packages, see requirements.txt'), ('*.png', None, 'test picture'), ('*.sh', None, 'tools of this folder'), ('docs/SPEC_v1.md', None, 'old specification'), ('docs/preview_model.md', None, 'working note'), ('docs/removed_intermediates.md', None, 'now in RECONSTRUCT.md'),
 ('data/work/metro/**', None, 'packed as part of metro-map'), ('data/work/**', 'source', 'work inputs that no script can remake'),
 ('data/tmp_renderer/tiles_core.json', 'render', 'tile lists of the overview'), ('data/tmp_renderer/tiles_edge.json', 'render', ''), ('data/tmp_renderer/sheets2.json', 'render', ''), ('data/tmp_renderer/all_slugs.txt', 'render', 'stations with openings'), ('data/tmp_renderer/signs_off.json', 'render', ''), ('data/tmp_ground/lights_dropped.npy', 'source', ''), ('data/tmp_lumen/sign_walls.npz', 'source', ''),
 ('data/tmp_renderer/snap/derived/lights_r.npy', 'render', 'prepared lamps of the delivered tiles, a new run places masts elsewhere'), ('data/tmp_renderer/snap/derived/port_r.npy', 'render', 'masts of the port lamps, belongs to lights_r'), ('data/tmp_renderer/snap/derived/signs_r.npy', 'render', 'prepared signs'), ('data/tmp_renderer/snap/derived/dk_items.npy', 'render', 'piers and breakwaters'), ('data/tmp_renderer/snap/derived/dk_rings.npy', 'render', ''), ('data/tmp_renderer/snap/derived/dk_verts.npy', 'render', ''),
 ('data/staging_tools/*.json', 'source', 'tile lists of the last exchanges'), ('data/tmp_*/**', None, 'cache and work files'), ('data/locks/**', None, 'locks'), ('data/staging_rail/**', None, 'same as data/derived'), ('data/backup/**', None, 'older states'),
 # code
 ('src/**', 'code', ''), ('docs/**', 'code', ''), ('SPEC.md', 'code', ''),
 # render data
 ('data/derived/bld_macau*', 'source', 'change lists'), ('data/derived/bld_changed*', 'source', 'change lists'), ('data/derived/**', 'render', ''), ('data/staging_edge/**', 'render', ''), ('data/models/**', 'render', ''), ('data/tex/**', 'render', 'light wall of the M+ tower, for maps and views'), ('data/models_map/**', 'render', 'model versions the map tiles are drawn with'), ('data/stations/**', 'render', ''), ('data/raw/stations/fonts/**', 'render', 'fonts'),
 # source data
 ('data/raw/rail/geom0.pkl', None, 'step file, pipeline.sh writes it'), ('data/raw/terrain/rec30.npy', None, 'not read by any program'),
 ('data/raw/**', 'source', ''),
 # finished products
 ('out/final/**', 'output', ''), ('out/deliver/**', 'output', ''), ('out/viewer/**', 'output', ''), ('out/views/final/**', 'output', ''), ('out/stations/raw/**', None, 'pictures before the plate is set, make.py draws them'), ('out/stations/**', 'output', ''), ('out/**', None, 'previews, proofs and tiles that can be drawn again'),
 # the schematic map
 ('metro-map/**/*.pdf', 'output', ''), ('metro-map/**/*preview.png', 'output', ''), ('metro-map/v1/map.svg', 'output', ''), ('metro-map/**', 'code', ''),
]
