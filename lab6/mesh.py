from collections import Counter
from functools import lru_cache
from math import atan2, cos, pi, radians, sin
from random import Random

from math3d import cross, dot, length, subtract


def cross2(a, b):
    return a[0]*b[1]-a[1]*b[0]


def ear_clip(points):
    remaining = list(range(len(points)))
    triangles = []
    while len(remaining) > 3:
        for i, b in enumerate(remaining):
            a, c = remaining[i-1], remaining[(i+1) % len(remaining)]
            edges = [(points[j], subtract(points[k], points[j])) for j,k in ((a,b),(b,c),(c,a))]
            if cross2(edges[0][1], edges[1][1]) <= 0:
                continue
            if any(all(cross2(v, subtract(points[k], p)) >= 0 for p,v in edges)
                   for k in remaining if k not in (a,b,c)):
                continue
            triangles.append((a,b,c))
            remaining.pop(i)
            break
        else:
            raise ValueError("Не удалось разбить контур на треугольники")
    triangles.append(tuple(remaining))
    return triangles


def connect(triangles, base, size, offset, count, reverse=False):
    for i in range(count):
        a = base+offset+i
        b = base+offset+(i+1) % count
        pair = [(a,b,b+size), (a,b+size,a+size)]
        triangles.extend((x,z,y) if reverse else (x,y,z) for x,y,z in pair)


@lru_cache(maxsize=1)
def letter():
    contour = [(55,-65),(-55,-65),(-55,65),(55,65),(55,38),
               (-27,38),(-27,-38),(55,-38)][::-1]
    n = len(contour)
    vertices = [(x,y,z,1) for z in (0,38) for x,y in contour]
    caps = ear_clip(contour)
    triangles = [(a,c,b) for a,b,c in caps]+[(a+n,b+n,c+n) for a,b,c in caps]
    connect(triangles, 0,n,0,n)
    frame = [(base+i,base+(i+1)%n) for base in (0,n) for i in range(n)]
    frame.extend((i,i+n) for i in range(n))
    return vertices, triangles, frame, {}


def polar(radius, angle):
    return (radius*cos(angle),radius*sin(angle))


def slice_rings(outer, inner, center):
    angles = sorted(atan2(y-center[1],x-center[0]) % (2*pi) for x,y in outer+inner)
    directions = []
    for angle in angles:
        if not directions or angle-directions[-1] > 1e-10:
            directions.append(angle)
    if directions[0]+2*pi-directions[-1] < 1e-10:
        directions.pop()

    def intersections(ring):
        contour = []
        for angle in directions:
            ray = polar(1, angle)
            hits = []
            for i,point in enumerate(ring):
                a = subtract(point, center)
                v = subtract(ring[(i+1)%len(ring)],point)
                det = cross2(ray, v)
                if abs(det) < 1e-10:
                    continue
                t, s = cross2(a,v)/det, cross2(a,ray)/det
                if t>0 and -1e-10 <= s <= 1+1e-10:
                    hits.append(t)
            radius = min(hits)
            contour.append(tuple(c+radius*d for c,d in zip(center,ray)))
        return contour

    return intersections(outer), intersections(inner)


@lru_cache(maxsize=20)
def gear(seed, layers):
    rng = Random(seed)
    n,m = rng.randint(5,8),rng.randint(3,6)
    outer_radius, inner_radius = 100, rng.uniform(55,75)
    hole = inner_radius*rng.uniform(.31,.49)
    offset = polar(inner_radius*rng.uniform(.09,.19),rng.uniform(0,2*pi))
    height, twist, taper = rng.uniform(40,80),rng.uniform(15,45),rng.uniform(.75,.95)
    outer = [polar(outer_radius if i%2==0 else inner_radius,pi*i/n) for i in range(2*n)]
    phase = rng.uniform(0, 2*pi)
    inner = [tuple(x+c for x,c in zip(polar(hole, phase+2*pi*i/m),offset))
             for i in range(m)]
    outer,inner = slice_rings(outer,inner,offset)
    count = len(outer)
    size = 2*count
    vertices, triangles = [], []
    for j in range(layers+1):
        t = j/layers
        a, k = radians(twist*t),1+(taper-1)*t
        c,s = cos(a),sin(a)
        vertices.extend((k*(x*c-y*s),k*(x*s+y*c),height*t,1) for x,y in outer+inner)
    for j in range(layers):
        connect(triangles,j*size,size,0,count)
        connect(triangles,j*size,size,count,count,reverse=True)
    for i in range(count):
        j = (i+1)%count
        cap = [(i,j,count+j),(i,count+j,count+i)]
        triangles.extend((a,c,b) for a,b,c in cap)
        triangles.extend((a+layers*size,b+layers*size,c+layers*size) for a,b,c in cap)
    params = dict(n=n,m=m,rout=outer_radius,rin=inner_radius,hole=hole,
                  offset=offset,height=height,twist=twist,taper=taper,layers=layers)
    return vertices,triangles,unique_edges(triangles),params


def unique_edges(triangles):
    return sorted({tuple(sorted((a,b))) for i,j,k in triangles for a,b in ((i,j),(j,k),(k,i))})


def topology(vertices, triangles):
    directed = Counter((a,b) for i,j,k in triangles for a,b in ((i,j),(j,k),(k,i)))
    e = len({tuple(sorted(pair)) for pair in directed})
    v,f = len(set(vertices)),len(triangles)
    return dict(v=v,e=e,f=f,euler=v-e+f,
                closed=v==len(vertices) and all(count==1 and directed[b,a]==1
                                                 for (a,b),count in directed.items()))


def measures(vertices, triangles):
    center = tuple(sum(coordinates)/len(vertices) for coordinates in zip(*vertices))
    area = 0.
    volume = 0.
    for i,j,k in triangles:
        a,b,c = vertices[i],vertices[j],vertices[k]
        area += length(cross(subtract(b,a),subtract(c,a)))/2
        volume += dot(a,cross(b,c))/6
    return center,area,volume
