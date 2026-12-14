from math import cos, radians, sin, sqrt, tan


def subtract(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def length(v):
    return sqrt(dot(v, v))


def unit(v):
    size = length(v)
    if size < 1e-10:
        raise ValueError("Для оси нужны две разные точки")
    return tuple(x/size for x in v)


def identity():
    return [[int(i == j) for j in range(4)] for i in range(4)]


def multiply(a, b):
    return [[dot(row, col) for col in zip(*b)] for row in a]


def apply(matrix, v):
    return tuple(dot(row, v) for row in matrix)


def translation(v):
    matrix = identity()
    for i, x in enumerate(v):
        matrix[i][3] = x
    return matrix


def scaling(v):
    matrix = identity()
    for i, x in enumerate(v):
        if abs(x) < 1e-5:
            raise ValueError("Коэффициент масштаба должен отличаться от нуля")
        matrix[i][i] = x
    return matrix


def rodrigues(axis, angle):
    x, y, z = unit(axis)
    s, c = sin(radians(angle)), cos(radians(angle))
    k = 1-c
    return [
        [c+k*x*x, k*x*y-s*z, k*x*z+s*y, 0],
        [k*y*x+s*z, c+k*y*y, k*y*z-s*x, 0],
        [k*z*x-s*y, k*z*y+s*x, c+k*z*z, 0],
        [0, 0, 0, 1],
    ]


def around(p1, p2, angle):
    move = translation(tuple(-x for x in p1))
    rotation = rodrigues(subtract(p2, p1), angle)
    return multiply(translation(p1), multiply(rotation, move))


def determinant(matrix):
    a, b, c = [row[:3] for row in matrix[:3]]
    return dot(a, cross(b, c))


def look_at(eye, target, up=(0, 1, 0)):
    forward = unit(subtract(target, eye))
    right = unit(cross(forward, up))
    new_up = cross(right, forward)
    back = tuple(-x for x in forward)
    return [list(v)+[-dot(v, eye)] for v in (right, new_up, back)] + [[0, 0, 0, 1]]


def perspective(fov, aspect, near, far):
    f = 1/tan(radians(fov)/2)
    return [[f/aspect, 0, 0, 0], [0, f, 0, 0],
            [0, 0, (far+near)/(near-far), 2*far*near/(near-far)],
            [0, 0, -1, 0]]
