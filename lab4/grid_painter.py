import math


class GridPainter:
    def __init__(self, canvas, grid):
        self.canvas = canvas
        self.grid = grid
        self.scale = 18
        self.offset_x = 0
        self.offset_y = 0

    def origin(self):
        return (self.canvas.winfo_width() / 2 + self.offset_x,
                self.canvas.winfo_height() / 2 + self.offset_y)

    def coordinates(self, screen_x, screen_y):
        ox, oy = self.origin()
        return (math.floor((screen_x - ox) / self.scale + 0.5),
                math.floor((oy - screen_y) / self.scale + 0.5))

    def draw(self):
        canvas, scale, limit = self.canvas, self.scale, self.grid.limit
        canvas.delete('all')
        width, height = canvas.winfo_width(), canvas.winfo_height()
        ox, oy = self.origin()
        left = max(-limit, math.floor(-ox / scale) - 1)
        right = min(limit, math.ceil((width - ox) / scale) + 1)
        bottom = max(-limit, math.floor((oy - height) / scale) - 1)
        top = min(limit, math.ceil(oy / scale) + 1)

        for y in range(bottom, top + 1):
            for x in range(left, right + 1):
                alpha = self.grid.pixels[limit - y][x + limit]
                if alpha > 0:
                    shade = int(255 * (1 - alpha))
                    color = '#{0:02x}{0:02x}{0:02x}'.format(shade)
                    cx, cy = ox + x * scale, oy - y * scale
                    canvas.create_rectangle(cx - scale / 2, cy - scale / 2,
                                            cx + scale / 2, cy + scale / 2,
                                            fill=color, outline='')
        for x in range(left, right + 2):
            px = ox + (x - 0.5) * scale
            canvas.create_line(px, 0, px, height, fill='#dddddd')
        for y in range(bottom, top + 2):
            py = oy - (y - 0.5) * scale
            canvas.create_line(0, py, width, py, fill='#dddddd')
        canvas.create_line(0, oy, width - 12, oy, fill='#35679b', arrow='last')
        canvas.create_line(ox, height, ox, 12, fill='#35679b', arrow='last')
        interval = 5 if scale >= 12 else 10
        for x in range(left, right + 1):
            if x % interval == 0:
                canvas.create_text(ox + x * scale, oy + 12, text=str(x), fill='#245282')
        for y in range(bottom, top + 1):
            if y % interval == 0 and y != 0:
                canvas.create_text(ox - 15, oy - y * scale, text=str(y), fill='#245282')
        canvas.create_text(width - 15, oy - 14, text='X', fill='#245282')
        canvas.create_text(ox + 15, 15, text='Y', fill='#245282')
