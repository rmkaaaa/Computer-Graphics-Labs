from time import perf_counter
import numpy as np
from geometry import EPS


def generate(n, extent, seed):
    rng = np.random.default_rng(seed)
    xy = rng.uniform(-extent+4,extent-4,(n,2))
    return np.column_stack((xy,xy+rng.uniform(-4,4,(n,2))))


class Quad:
    def __init__(self, lines, extent, depth):
        self.lines = lines
        self.low = np.minimum(lines[:,:2],lines[:,2:])
        self.high = np.maximum(lines[:,:2],lines[:,2:])
        self.root = self.build(np.arange(len(lines)),(-extent,-extent,extent,extent),depth)

    def build(self, ids, box, depth):
        children = []
        if depth and len(ids)>48:
            l,b,r,t = box
            x,y = (l+r)/2,(b+t)/2
            low,high = self.low[ids],self.high[ids]
            west,east = high[:,0]<x-EPS,low[:,0]>x+EPS
            south,north = high[:,1]<y-EPS,low[:,1]>y+EPS
            for mask,sub in ((west & south,(l,b,x,y)),(east & south,(x,b,r,y)),
                             (west & north,(l,y,x,t)),(east & north,(x,y,r,t))):
                if np.any(mask):
                    children.append(self.build(ids[mask],sub,depth-1))
            ids = ids[~((west|east)&(south|north))]
        return box,ids,children

    def visible(self, box):
        l,b,r,t = box
        chunks = []
        stack = [self.root]
        while stack:
            (x,y,u,v),ids,children = stack.pop()
            if u<l-EPS or x>r+EPS or v<b-EPS or y>t+EPS:
                continue
            if len(ids):
                chunks.append(ids)
            stack.extend(children)
        if not chunks:
            return np.empty((0,4))
        ids = np.concatenate(chunks)
        low,high = self.low[ids],self.high[ids]
        mask = (high[:,0]<l-EPS).astype('u1')
        mask |= (low[:,0]>r+EPS).astype('u1') << 1
        mask |= (high[:,1]<b-EPS).astype('u1') << 2
        mask |= (low[:,1]>t+EPS).astype('u1') << 3
        lines = self.lines[ids[mask==0]]
        origin = lines[:,:2]
        diff = lines[:,2:]-origin
        lo,hi = np.zeros(len(lines)),np.ones(len(lines))
        for axis,lower,upper in ((0,l,r),(1,b,t)):
            d = diff[:,axis]
            valid = np.abs(d)>EPS
            a = np.divide(lower-origin[:,axis],d,out=np.zeros_like(d),where=valid)
            z = np.divide(upper-origin[:,axis],d,out=np.ones_like(d),where=valid)
            lo = np.maximum(lo,np.minimum(a,z))
            hi = np.minimum(hi,np.maximum(a,z))
        keep = (lo-hi)*np.max(np.abs(diff),axis=1)<=EPS
        lo = np.minimum(1,lo[keep,None])
        hi = np.maximum(lo,np.maximum(0,hi[keep,None]))
        return np.column_stack((origin[keep]+lo*diff[keep],origin[keep]+hi*diff[keep]))


class Scene:
    def __init__(self,extent=2000,depth=6):
        self.extent = extent
        self.tree = Quad(generate(499500,extent,19),extent,depth)
        self.moving = generate(500,extent,20)
        self.started = perf_counter()

    def visible(self,box):
        elapsed = perf_counter()-self.started
        drift = 6*np.sin(elapsed*.3)
        shifted_box = np.asarray(box)-drift
        shift = 20*np.sin(elapsed)
        dynamic = Quad(self.moving+shift,self.extent+21,0)
        return np.vstack((self.tree.visible(shifted_box)+drift,dynamic.visible(box)))
