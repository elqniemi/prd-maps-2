"""portboxes.py: machine-detected "buildings" that are container stacks or quay cranes -> data/derived/bld_port_boxes.npy (row, kind 4, h_old, h0_old, h_new 0; same layout as bld_hidden.npy).
Rule: outside Hong Kong, centre inside a container terminal (class 20, YARD['c'] in ports.py), no name, height only from the height model, footprint under 700 m2. The list changes nothing by itself."""
import re,os,numpy as np,shapely,pyarrow.parquet as pq,ports as P
nm={r['i']:r['name'] or '' for r in pq.read_table(P.D+'ar_names.parquet').to_pylist()}; Y=shapely.union_all([P.poly(P.AI,P.AR,P.AV,i) for i in np.nonzero(np.asarray(P.AI['cls'])==20)[0] if re.search(P.YARD['c'],nm.get(int(i),''))]); k=[]
for g in shapely.get_parts(Y): j=P.near(P.BI,g.bounds); shapely.prepare(g); k+=j[shapely.contains_xy(g,(P.BI['x0'][j]+P.BI['x1'][j])/2,(P.BI['y0'][j]+P.BI['y1'][j])/2)].tolist()
k=np.unique(k); f=pq.ParquetFile(P.D+'bld_ids.parquet'); off=0; ok=[]
for i in range(f.metadata.num_row_groups):
    n=f.metadata.row_group(i).num_rows; m=k[(k>=off)&(k<off+n)]-off
    if len(m): ok+=[int(a+off) for a,r in zip(m,f.read_row_group(i,columns=['name','h_source']).take(m).to_pylist()) if not r['name'] and r['h_source'] in('model (no gba)','gba+model','gba footprint+height','rule')]
    off+=n
ok=np.array(ok); B=P.BI[ok]; x,y=P.xy2ll(B['x0'].astype(float),B['y0'].astype(float)); a=np.array([P.poly(P.BI,P.BR,P.BV,i).area for i in ok]); ok=ok[(a<700)&(B['lm']==0)&~((y<22.42)&(x>113.93))]
Z=np.zeros(len(ok),[('row','<u4'),('kind','u1'),('h_old','<f4'),('h0_old','<f4'),('h_new','<f4')]); Z['row']=ok; Z['kind']=4; Z['h_old']=P.BI['h'][ok]; Z['h0_old']=P.BI['h0'][ok]; np.save(P.D+'bld_port_boxes.new.npy',Z); os.replace(P.D+'bld_port_boxes.new.npy',P.D+'bld_port_boxes.npy'); print(len(Z),'rows of',len(k))
