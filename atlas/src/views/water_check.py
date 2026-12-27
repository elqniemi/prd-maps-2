"""water_check.py <picture> x,y,w,h …: does the water repeat? Autocorrelation of a crop after the slow changes and each row's and column's mean are taken out; highest side peak outside the central
lobe and its place. Above about 0.10 a pattern is visible; random waves stay below."""
import sys,numpy as np
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
from scipy.ndimage import gaussian_filter,maximum_filter
def peak(a):
    a=a.astype(float); a=a-gaussian_filter(a,24); s=np.sqrt(gaussian_filter(a*a,40))+1e-3; a=np.clip(a/s,-3,3); a-=a.mean(1,keepdims=True); w=np.hanning(a.shape[0])[:,None]*np.hanning(a.shape[1]); a=a*w
    def ac(q): F=np.fft.rfft2(q,[2*n for n in q.shape]); return np.fft.fftshift(np.fft.irfft2(abs(F)**2))
    c=ac(a)/np.maximum(ac(w),1e-3*ac(w).max()); cy,cx=a.shape; c/=c[cy,cx]; r=min(a.shape)//3; c=c[cy-r:cy+r+1,cx-r:cx+r+1]; Y,X=np.mgrid[-r:r+1,-r:r+1]; m=(c==maximum_filter(c,9))&(np.hypot(X,Y)>9)&(abs(X)>5); i=np.argmax(np.where(m,c,-1)); return float(c.flat[i]),int(X.flat[i]),int(Y.flat[i])
if __name__=='__main__':
    I=Image.open(sys.argv[1]).convert('L')
    for q in sys.argv[2:]:
        x,y,w,h=map(int,q.split(',')); print(q,'highest side peak %.3f at dx %d dy %d'%peak(np.asarray(I.crop((x,y,x+w,y+h)))))
