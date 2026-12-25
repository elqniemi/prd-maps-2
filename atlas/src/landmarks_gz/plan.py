"""plan.py out.png title,lon,lat,r ... : footprint plans with id8 labels (from the full Overture file) + infrastructure lines"""
import duckdb,sys,numpy as np,shapely; from shapely import wkb; from kit import A,ll2xy; from PIL import Image,ImageDraw; from prev import font
c=duckdb.connect(); c.execute("set threads=2"); its=[a.split(',') for a in sys.argv[2:]]; S=640; cols=4; rows=-(-len(its)//cols); im=Image.new('RGB',(S*min(cols,len(its)),S*rows),'white'); D=ImageDraw.Draw(im); f=font(10)
for k,(t,lo,la,r) in enumerate(its):
    lo,la,r=map(float,(lo,la,r)); d=r/111000; ox,oy=ll2xy(lo,la); X,Y=(k%cols)*S,(k//cols)*S; sub=Image.new('RGB',(S-4,S-4),'white'); d2=ImageDraw.Draw(sub)
    P=lambda g:[tuple(q) for q in np.c_[(ll2xy(g[:,0],g[:,1])[0]-ox)*S/2/r+S/2,S/2-(ll2xy(g[:,0],g[:,1])[1]-oy)*S/2/r]]
    w=f"bbox.xmax>{lo-d*1.08} and bbox.xmin<{lo+d*1.08} and bbox.ymax>{la-d} and bbox.ymin<{la+d}"
    for g,cl in c.execute(f"select geometry,class from '{A}/data/raw/landmarks_gz/infrastructure.parquet' where {w} and subtype in ('bridge','pier','tower') and names.primary is not null").fetchall():
        g=wkb.loads(bytes(g)); 
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='LineString': d2.line(P(np.array(q.coords)),'#d08030',2)
    rs=c.execute(f"select id,names.primary,height,num_floors,geometry from read_parquet('{A}/data/raw/ov_building.parquet') where {w}").fetchall(); L=[]
    for i,n,h,fl,g in rs:
        g=wkb.loads(bytes(g))
        for q in getattr(g,'geoms',[g]):
            p=P(np.array(q.exterior.coords)); d2.polygon(p,'#dfe6ea','#406080')
            for hh in q.interiors: d2.polygon(P(np.array(hh.coords)),'white','#a0a0a0')
        a=g.area*1.1e10
        if a*(S/2/r)**2>300: m=P(np.array(g.representative_point().coords))[0]; L.append((m,i[:8],(n or '')[:9],f"{int(h) if h else ''}{'/'+str(fl) if fl else ''}"))
    for m,i,n,h in L: d2.text((m[0]-18,m[1]-9),i,'#b00000',f); d2.text((m[0]-18,m[1]),n+' '+h,'black',f)
    d2.text((4,2),f"{t} r={r:.0f}m",'blue',font(16)); im.paste(sub,(X,Y))
im.save(sys.argv[1])
