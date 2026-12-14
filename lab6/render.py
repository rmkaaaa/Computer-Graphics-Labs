from base64 import b64encode
from io import BytesIO
from math import ceil, cos, floor, radians, sin
from time import perf_counter

import numpy as np
from PIL import Image

from math3d import apply, cross, determinant, dot, length, look_at, multiply, perspective, subtract
from mesh import measures, topology

PLANES = ((0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1))


def clip_polygon(poly):
    for axis,sign in PLANES:
        result = []
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da,db = a[3]+sign*a[axis],b[3]+sign*b[axis]
            if (da>=0) != (db>=0):
                t = da/(da-db)
                result.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
            if db>=0:
                result.append(b)
        poly = result
    return poly


def clip_line(a,b):
    low,high = 0.,1.
    for axis,sign in PLANES:
        da,db = a[3]+sign*a[axis],b[3]+sign*b[axis]
        if da<0 and db<0:
            return []
        if da<0:
            low = max(low,da/(da-db))
        elif db<0:
            high = min(high,da/(da-db))
    if low>high:
        return []
    return [tuple(x+t*(y-x) for x,y in zip(a,b)) for t in (low,high)]


def screen(p,w,h):
    x,y,z,q = p
    return ((x/q+1)*w/2,(1-y/q)*h/2,z/q)


def edge(a,b,x,y):
    return (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])


def paint(rgb,depth,a,b,c,color):
    h,w = depth.shape
    x0,x1 = max(0,floor(min(a[0],b[0],c[0]))),min(w,ceil(max(a[0],b[0],c[0])))
    y0,y1 = max(0,floor(min(a[1],b[1],c[1]))),min(h,ceil(max(a[1],b[1],c[1])))
    total = edge(a,b,c[0],c[1])
    if x0>=x1 or y0>=y1 or abs(total)<1e-10:
        return
    y,x = np.ogrid[y0:y1,x0:x1]
    x,y = x+.5,y+.5
    u,v = edge(b,c,x,y)/total,edge(c,a,x,y)/total
    t = 1-u-v
    z = a[2]*u+b[2]*v+c[2]*t
    view = depth[y0:y1,x0:x1]
    keep = (u>=-1e-9)&(v>=-1e-9)&(t>=-1e-9)&(z<view)
    view[keep] = z[keep]
    rgb[y0:y1,x0:x1][keep] = color


def camera(points, yaw, pitch, zoom, fov, aspect):
    target = tuple((min(column)+max(column))/2 for column in zip(*points))
    radius = max(length(subtract(p,target)) for p in points)
    yaw,pitch = radians(yaw),radians(pitch)
    half_fov = radians(fov)/2
    distance = radius*1.14/(sin(half_fov)*min(1,aspect))*zoom
    direction = (cos(pitch)*sin(yaw),sin(pitch),cos(pitch)*cos(yaw))
    eye = tuple(c+distance*d for c,d in zip(target,direction))
    near,far = max(radius*.003,distance-radius*1.3),distance+radius*3
    return eye,multiply(perspective(fov,aspect,near,far),look_at(eye,target)),radius


def render(mesh, matrix, yaw, pitch, zoom, fov, p1, p2, light, width, height,
           wire=False, cull=True):
    start = perf_counter()
    vertices, triangles, edges, params = mesh
    world = [apply(matrix,p)[:3] for p in vertices]
    center, area, _ = measures(world,triangles)
    eye, vp, radius = camera(world,yaw,pitch,zoom,fov,width/height)
    clip = [apply(vp,(*p,1)) for p in world]
    outside = [any(p[3]+s*p[i]<0 for i,s in PLANES) for p in clip]
    pixels = np.zeros((height,width,4),dtype=np.uint8)
    depth = np.full((height,width),np.inf)
    sign = -1 if determinant(matrix)<0 else 1
    rendered = 0
    if not wire:
        for i,j,k in triangles:
            a,b,c = world[i],world[j],world[k]
            normal = cross(subtract(b,a),subtract(c,a))
            norm = length(normal)
            if norm<1e-12:
                continue
            normal = tuple(sign*x/norm for x in normal)
            mid = tuple((x+y+z)/3 for x,y,z in zip(a,b,c))
            if cull and dot(normal,subtract(eye,mid))<=0:
                continue
            incident = subtract(light,mid)
            bright = max(0,dot(normal,incident)/max(1e-10,length(incident)))
            color = tuple(int(level*(.26+.74*bright)) for level in (102,192,226))+(255,)
            poly = [clip[i],clip[j],clip[k]]
            if outside[i] or outside[j] or outside[k]:
                poly = clip_polygon(poly)
            if len(poly)<3:
                continue
            pts = [screen(p,width,height) for p in poly]
            for a,b in zip(pts[1:],pts[2:]):
                paint(pixels,depth,pts[0],a,b,color)
            rendered += 1
    def projected_line(a,b):
        endpoints = clip_line(a,b)
        return [[round(x,2) for x in screen(p,width,height)[:2]] for p in endpoints]

    def segment(a,b):
        return projected_line(apply(vp,(*a,1)),apply(vp,(*b,1)))

    axis = [segment((0,0,0),tuple(radius*.73 if i==j else 0 for i in range(3)))
            for j in range(3)]
    result = dict(views=[[[round(p[i],6), round(p[j],6)] for p in world]
                         for i,j in ((0,1),(0,2),(1,2))],
                  edges=edges, axis=axis, rotation_axis=segment(p1,p2),
                  topology=topology(vertices,triangles), center=center,area=area,
                  params=params, drawn=rendered)
    if wire:
        result['lines'] = [projected_line(clip[a],clip[b]) for a,b in edges]
    else:
        stream = BytesIO()
        Image.fromarray(pixels).save(stream,format='PNG',compress_level=1)
        result['image'] = b64encode(stream.getvalue()).decode('ascii')
    result['ms'] = (perf_counter()-start)*1000
    return result
