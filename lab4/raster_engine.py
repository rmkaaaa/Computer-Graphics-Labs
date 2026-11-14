from math import floor


def nearest(value):

    return floor(value + 0.5)


def step_line(grid, x1, y1, x2, y2):

    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        grid.set_pixel(x1, y1)
    elif abs(dx) >= abs(dy):
        step = 1 if dx > 0 else -1
        for x in range(x1, x2 + step, step):
            y = y1 + dy * (x - x1) / dx
            grid.set_pixel(x, nearest(y))
    else:
        step = 1 if dy > 0 else -1
        for y in range(y1, y2 + step, step):
            x = x1 + dx * (y - y1) / dy
            grid.set_pixel(nearest(x), y)


def dda_line(grid, x1, y1, x2, y2):

    dx, dy = x2 - x1, y2 - y1
    steps = max(abs(dx), abs(dy))
    if steps == 0:
        grid.set_pixel(x1, y1)
        return
    x, y = float(x1), float(y1)
    x_step, y_step = dx / steps, dy / steps
    for _ in range(steps + 1):
        grid.set_pixel(nearest(x), nearest(y))
        x += x_step
        y += y_step


def bresenham_line(grid, x1, y1, x2, y2):

    dx, dy = abs(x2 - x1), abs(y2 - y1)
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1
    error = dx - dy
    while True:
        grid.set_pixel(x1, y1)
        if x1 == x2 and y1 == y2:
            break
        doubled = 2 * error
        if doubled > -dy:
            error -= dy
            x1 += sx
        if doubled < dx:
            error += dx
            y1 += sy


def bresenham_circle(grid, xc, yc, radius):

    if radius < 0:
        raise ValueError('Радиус не может быть отрицательным')
    x, y = 0, radius
    decision = 3 - 2 * radius
    while x <= y:
        for px, py in ((x, y), (-x, y), (x, -y), (-x, -y),
                       (y, x), (-y, x), (y, -x), (-y, -x)):
            grid.set_pixel(xc + px, yc + py)
        if decision < 0:
            decision += 4 * x + 6
        else:
            decision += 4 * (x - y) + 10
            y -= 1
        x += 1


def wu_line(grid, x1, y1, x2, y2):

    if x1 == x2 and y1 == y2:
        grid.set_pixel(x1, y1)
        return
    steep = abs(y2 - y1) > abs(x2 - x1)
    if steep:
        x1, y1, x2, y2 = y1, x1, y2, x2
    if x1 > x2:
        x1, y1, x2, y2 = x2, y2, x1, y1
    gradient = (y2 - y1) / (x2 - x1)

    def plot(x, y, alpha):
        if steep:
            grid.set_pixel(y, x, alpha)
        else:
            grid.set_pixel(x, y, alpha)


    plot(x1, y1, 0.5)
    plot(x2, y2, 0.5)
    inter_y = y1 + gradient
    for x in range(x1 + 1, x2):
        y = floor(inter_y)
        fraction = inter_y - y
        plot(x, y, 1 - fraction)
        plot(x, y + 1, fraction)
        inter_y += gradient


def castle_pitteway_line(grid, x1, y1, x2, y2):

    dx, dy = abs(x2 - x1), abs(y2 - y1)
    sx = 1 if x2 >= x1 else -1
    sy = 1 if y2 >= y1 else -1
    major, minor = max(dx, dy), min(dx, dy)
    if minor == 0:
        word = 's' * major
    elif minor == major:
        word = 'd' * major
    else:
        a, b = major - minor, minor
        first, second = 's', 'd'
        while a != b:
            if a > b:
                a -= b
                second = first + second[::-1]
            else:
                b -= a
                first = second + first[::-1]
        word = (second + first[::-1]) * a
    grid.set_pixel(x1, y1)
    for step in word:
        if dx >= dy:
            x1 += sx
            if step == 'd':
                y1 += sy
        else:
            y1 += sy
            if step == 'd':
                x1 += sx
        grid.set_pixel(x1, y1)


def midpoint_ellipse(grid, xc, yc, a, b):


    if a < 0 or b < 0:
        raise ValueError('Полуоси не могут быть отрицательными')
    if a == 0 or b == 0:
        bresenham_line(grid, xc - a, yc - b, xc + a, yc + b)
        return

    def plot(x, y):
        for px, py in ((x, y), (-x, y), (x, -y), (-x, -y)):
            grid.set_pixel(xc + px, yc + py)

    aa, bb = a * a, b * b
    x, y = 0, b
    dx, dy = 0, 2 * aa * y
    decision = 4 * bb - 4 * aa * b + aa
    while dx < dy:
        plot(x, y)
        x += 1
        dx += 2 * bb
        if decision < 0:
            decision += 4 * (dx + bb)
        else:
            y -= 1
            dy -= 2 * aa
            decision += 4 * (dx - dy + bb)
    decision = bb * (2 * x + 1) ** 2 + 4 * aa * (y - 1) ** 2 - 4 * aa * bb
    while y >= 0:
        plot(x, y)
        y -= 1
        dy -= 2 * aa
        if decision > 0:
            decision += 4 * (aa - dy)
        else:
            x += 1
            dx += 2 * bb
            decision += 4 * (dx - dy + aa)


    while x < a:
        x += 1
        plot(x, 0)


LINE_ALGORITHMS = {
    'Пошаговый': step_line,
    'ЦДА': dda_line,
    'Брезенхем — отрезок': bresenham_line,
    'Ву': wu_line,
    'Кастл–Питвей — отрезок': castle_pitteway_line,
}
ALGORITHMS = dict(LINE_ALGORITHMS)
ALGORITHMS['Брезенхем — окружность'] = bresenham_circle
ALGORITHMS['Средняя точка — эллипс'] = midpoint_ellipse
