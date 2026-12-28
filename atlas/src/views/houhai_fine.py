"""houhai_fine.py [division]: Shenzhen Bay sports centre and culture square in a finer division for the perspective views (data/derived/views_models/).
Same shapes as the map models (src/landmarks_sz/m_nanshan.py, there with RES = 1); only the facets are smaller."""
import sys,os,shutil,tempfile
A=os.path.abspath(os.path.dirname(__file__)+'/../..'); sys.path.insert(0,A+'/src/landmarks_sz'); os.chdir(A+'/src/landmarks_sz')
import reg as RG,m_nanshan as M
if __name__=='__main__':
    M.RES=float(sys.argv[1]) if len(sys.argv)>1 else .4; t=tempfile.mkdtemp(); RG.A=t; os.makedirs(t+'/data/models')
    for s in('sz_spring_cocoon','sz_shenzhenbay_culture'): RG.build(s); d=A+'/data/derived/views_models/'+s+'.npz'; shutil.copy(t+'/data/models/'+s+'.npz',d+'.tmp'); os.replace(d+'.tmp',d)
    shutil.rmtree(t)
