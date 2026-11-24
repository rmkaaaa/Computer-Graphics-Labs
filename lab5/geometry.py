from collections import defaultdict
from math import atan2, dist, hypot, pi

EPS = 1e-7


def code(p, box):
    x, y = p
    l, b, r, t = box
    return int(x < l-EPS) | (int(x > r+EPS) << 1) | (int(y < b-EPS) << 2) | (int(y > t+EPS) << 3)


def cohen(line, box, ops):
    x, y, u, v = line
    l, b, r, t = box
    for _ in range(10):
        a, z = code((x, y), box), code((u, v), box)
        if not (a | z):
            return (x, y, u, v)
        if a & z:
            return None
        side = a or z
        if side & 12:
            h = t if side & 8 else b
            k = (u-x)/(v-y)
            p = (x+k*(h-y), h)
        else:
            h = r if side & 2 else l
            k = (v-y)/(u-x)
            p = (h, y+k*(h-x))
        ops[0] += 1
        ops[1] += 1
        if a:
            x, y = p
        else:
            u, v = p
    raise ArithmeticError("Не удалось определить пересечение")


def liang(line, box, ops):
    x, y, u, v = line
    l, b, r, t = box
    dx, dy = u-x, v-y
    lo, hi = 0., 1.
    for p, q in ((-dx,x-l),(dx,r-x),(-dy,y-b),(dy,t-y)):
        if abs(p) <= EPS:
            if q < -EPS:
                return None
            continue
        k = q/p
        ops[1] += 1
        if p < 0:
            lo = max(lo,k)
        else:
            hi = min(hi,k)
    if (lo-hi)*max(abs(dx),abs(dy)) > EPS:
        ops[0] += 1
        return None
    ops[0] += 5
    lo, hi = min(1.,lo), max(0.,hi)
    if lo > hi:
        hi = lo
    return (x+lo*dx,y+lo*dy,x+hi*dx,y+hi*dy)


def rectangle(box):
    l,b,r,t = box
    return [(l,b),(r,b),(r,t),(l,t)]


def edges(ring):
    return zip(ring, ring[1:]+ring[:1])


def hodgman(ring, box):
    for axis, border, sign in ((0,box[0],1),(0,box[2],-1),(1,box[1],1),(1,box[3],-1)):
        out = []
        for a,b in edges(ring):
            inside = (a[axis]-border)*sign >= -EPS
            next_inside = (b[axis]-border)*sign >= -EPS
            if inside != next_inside:
                k = min(1.,max(0.,(border-a[axis])/(b[axis]-a[axis])))
                out.append(tuple(i+k*(j-i) for i,j in zip(a,b)))
            if next_inside:
                out.append(b)
        ring = out
    return ring


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def delta(a,b):
    return (b[0]-a[0],b[1]-a[1])


def inside(p,rings):
    x,y = p
    parity = False
    for ring in rings:
        for (a,b),(c,d) in edges(ring):
            if (b > y) != (d > y) and x < a+(y-b)*(c-a)/(d-b):
                parity = not parity
    return parity


def split_parameters(a,b,c,d):
    u,v,w = delta(a,b),delta(c,d),delta(a,c)
    size = hypot(*u)
    det = cross(u,v)
    if abs(det) > EPS*max(size,hypot(*v)):
        k,h = cross(w,v)/det, cross(w,u)/det
        if -EPS <= h*hypot(*v) <= hypot(*v)+EPS:
            return [k]
        return []
    if abs(cross(w,u)) > EPS*size:
        return []
    axis = int(abs(u[1]) > abs(u[0]))
    return [(p[axis]-a[axis])/u[axis] for p in (c,d)]


def boundary_contours(rings,box):
    window = [rectangle(box)]
    segments = [(a,b) for ring in rings+window for a,b in edges(ring) if dist(a,b)>EPS]
    nodes = []
    outgoing = defaultdict(set)

    def vertex(p):
        for i,q in enumerate(nodes):
            if dist(p,q) <= EPS:
                return i
        nodes.append(p)
        return len(nodes)-1

    def common(p):
        return inside(p,rings) and inside(p,window)

    for a,b in segments:
        dx,dy = delta(a,b)
        length = hypot(dx,dy)
        cuts = [0.,1.]
        for c,d in segments:
            cuts.extend(k for k in split_parameters(a,b,c,d) if 0 < k < 1)
        cuts.sort()
        for s,t in zip(cuts,cuts[1:]):
            if (t-s)*length <= EPS:
                continue
            start,end = [(a[0]+k*dx,a[1]+k*dy) for k in (s,t)]
            x,y = (start[0]+end[0])/2,(start[1]+end[1])/2
            step = min(EPS/4,(t-s)*length/8)
            nx,ny = -dy/length*step,dx/length*step
            left,right = common((x+nx,y+ny)),common((x-nx,y-ny))
            if left != right:
                u,v = vertex(start),vertex(end)
                if not left:
                    u,v = v,u
                if u != v:
                    outgoing[u].add(v)
    remaining = {(u,v) for u in outgoing for v in outgoing[u]}
    contours = []
    while remaining:
        start = next(iter(remaining))
        edge = start
        ring = []
        while edge in remaining:
            remaining.remove(edge)
            u,v = edge
            ring.append(nodes[u])
            angle = atan2(nodes[u][1]-nodes[v][1],nodes[u][0]-nodes[v][0])
            def turn(w):
                return (angle-atan2(nodes[w][1]-nodes[v][1],nodes[w][0]-nodes[v][0])) % (2*pi)
            if not outgoing[v]:
                break
            edge = v,min(outgoing[v],key=turn)
        if edge == start and len(ring)>=3:
            contours.append(ring)
    return contours

def weiler(rings, box):
    if len(rings) != 1:
        return boundary_contours(rings, box)
    ring = list(rings[0])
    for i,(a,b) in enumerate(edges(ring)):
        if dist(a,b) <= EPS:
            return boundary_contours(rings,box)
        for j,(c,d) in enumerate(edges(ring)):
            if j > i+1 and (i,j) != (0,len(ring)-1):
                if any(-EPS <= k*dist(a,b) <= dist(a,b)+EPS for k in split_parameters(a,b,c,d)):
                    return boundary_contours(rings,box)
    if sum(cross(a,b) for a,b in edges(ring)) < 0:
        ring.reverse()
    window = rectangle(box)
    subject_nodes = [[(0.,p)] for p in ring]
    window_nodes = [[(0.,p)] for p in window]
    entries,exits = set(),set()
    for i,(a,b) in enumerate(edges(ring)):
        for j,(c,d) in enumerate(edges(window)):
            u,v = delta(a,b),delta(c,d)
            det = cross(u,v)
            if abs(det) <= EPS*max(hypot(*u),hypot(*v)):
                if abs(cross(delta(a,c),u)) <= EPS*hypot(*u):
                    return boundary_contours(rings,box)
                continue
            k = cross(delta(a,c),v)/det
            h = cross(delta(a,c),u)/det
            if min(k,1-k)*hypot(*u) < -EPS or min(h,1-h)*hypot(*v) < -EPS:
                continue
            if min(k,1-k)*hypot(*u) <= EPS or min(h,1-h)*hypot(*v) <= EPS:
                return boundary_contours(rings,box)
            p = (a[0]+k*u[0],a[1]+k*u[1])
            subject_nodes[i].append((k,p))
            window_nodes[j].append((h,p))
            (entries if det < 0 else exits).add(p)
    if not entries:
        if ring and inside(ring[0],[window]):
            return [ring]
        return [window] if inside(window[0],[ring]) else []
    def successors(groups):
        order = [p for group in groups for k,p in sorted(group)]
        return dict(edges(order))
    subject_next,window_next = successors(subject_nodes),successors(window_nodes)
    unused = entries.copy()
    result = []
    while unused:
        start = next(iter(unused))
        p = start
        contour = []
        follow = subject_next
        while True:
            if p in entries:
                unused.discard(p)
                follow = subject_next
            elif p in exits:
                follow = window_next
            contour.append(p)
            p = follow[p]
            if p == start:
                break
        result.append(contour)
    return result
