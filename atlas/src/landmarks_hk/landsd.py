"""LandsD Building outlines (official heights, mPD) -> pickle in PRDTM: (id,type,en,zh,base,top,storeys,geom)"""
import sqlite3, glob, pickle, sys, shapely, numpy as np
sys.path.insert(0, '/home/user/prd-atlas/src')
from common.proj import A, PRDTM
from pyproj import Transformer
T = Transformer.from_crs(2326, PRDTM, always_xy=True)
c = sqlite3.connect(glob.glob(A+'/data/raw/landsd_building/*.gpkg')[0]); out = []
def wkb(b): return b[8+{0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(b[3] >> 1) & 7]:]
R = c.execute("select BuildingCSUID,BuildingBlockType,BuildingNameEN,BuildingNameTC,BaseHeight,TopHeight,Storeys,geom from Building where geom is not null").fetchall()
g = shapely.force_2d(shapely.from_wkb([wkb(r[7]) for r in R])); xy = shapely.get_coordinates(g); x, y = T.transform(xy[:, 0], xy[:, 1]); g = shapely.set_coordinates(g, np.stack([x, y], 1))
pickle.dump([(*r[:7], q) for r, q in zip(R, g)], open(A+'/data/raw/landmarks_hk/landsd.pkl', 'wb'))
