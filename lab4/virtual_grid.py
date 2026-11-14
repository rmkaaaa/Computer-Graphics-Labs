class VirtualGrid:
    def __init__(self, limit=100):
        self.limit = limit
        self.size = 2 * limit + 1
        self.clear()

    def clear(self):
        self.pixels = [[0] * self.size for _ in range(self.size)]

    def set_pixel(self, x, y, intensity=1.0):
        if -self.limit <= x <= self.limit and -self.limit <= y <= self.limit:
            row = self.pixels[self.limit - y]
            row[x + self.limit] = max(row[x + self.limit], intensity)

