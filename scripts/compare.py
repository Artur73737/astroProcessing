"""Read-only comparison of matched regions in normalized float FITS images."""
import argparse
import numpy as np
import cv2 as cv
from astropy.io import fits

def region(s):
    label,coords=s.split('=',1)
    x,y,w,h=map(int,coords.split(','))
    if min(x,y)<0 or min(w,h)<24:raise ValueError('ROI must be at least 24x24 with a zero-based origin')
    return label,x,y,w,h

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('images',nargs='+')
    ap.add_argument('--roi',type=region,action='append',required=True)
    ap.add_argument('--order',choices=['TOP-DOWN','BOTTOM-UP'])
    args=ap.parse_args()
    shape=None
    for p in args.images:
        d,h=fits.getdata(p,header=True)
        if d.ndim==2:d=d[None]
        if d.ndim!=3 or d.shape[0] not in (1,3) or d.dtype.kind!='f':raise ValueError('Expected monochrome or RGB float FITS')
        if shape and shape!=d.shape:raise ValueError('Match image scale and geometry on working copies before comparison')
        shape=d.shape
        order=str(h.get('ROWORDER') or args.order).strip().upper()
        if order not in ('TOP-DOWN','BOTTOM-UP'):raise ValueError('Verify orientation and specify --order')
        if order=='BOTTOM-UP':d=d[:,::-1]
        if not np.isfinite(d).all() or d.min()<0 or d.max()>1:raise ValueError('Expected finite values in [0,1]')
        print(p,shape,order,'samples at 0/1',np.count_nonzero(d==0),np.count_nonzero(d==1))
        for label,x,y,w,t in args.roi:
            if x+w>shape[2] or y+t>shape[1]:raise ValueError('ROI outside image bounds')
            z=d[:,y:y+t,x:x+w].astype('f')
            l=z.mean(0)
            g=lambda s:cv.GaussianBlur(l,(0,0),s)
            r=(l-g(1))[3:-3,3:-3]
            print(label,'medians',np.median(z,axis=(1,2)),'MAD1',float(1.4826*np.median(abs(r-np.median(r)))),'std3-12',float(np.std(g(3)-g(12))))
if __name__=='__main__':main()
