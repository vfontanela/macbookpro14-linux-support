#!/usr/bin/python3 -I
"""Shows the brightness level as a square on the text console.

Watches the display and keyboard backlight in sysfs and draws on /dev/fb0, then
puts back what was there. With a desktop running, the kernel does not show this
framebuffer, so nothing appears.
"""
import glob
import math
import os
import sys
import time

SIZE, RADIUS, SEGMENTS = 400, 36, 16
BAR_X, BAR_Y, BAR_HEIGHT, SEGMENT = 40, 330, 16, 20
BACKGROUND, LIGHT, DARK = (38, 38, 40), (225, 225, 228), (72, 72, 74)
SECONDS = 1.3


def pixel(color):
    red, green, blue = color
    return bytes((blue, green, red, 0))


def line(x, y, x1, y1, x2, y2, width):
    """Signed distance from (x, y) to a line with round ends."""
    dx, dy = x2 - x1, y2 - y1
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - x1 - t * dx, y - y1 - t * dy) - width / 2


def rays(cx, cy, first, count):
    for i in range(count):
        c, s = math.cos(first + i * math.pi / 4), math.sin(first + i * math.pi / 4)
        yield cx + c * 66, cy + s * 66, cx + c * 92, cy + s * 92, 12


def icon(kind):
    """The empty square with its symbol, as a list of rows."""
    if kind == "display":
        cx, cy, lines = 200, 165, list(rays(200, 165, 0, 8))
    else:
        cx, cy = 200, 205
        lines = [*rays(cx, cy, math.pi, 5), (cx - 86, cy + 28, cx + 86, cy + 28, 12)]
    background = pixel(BACKGROUND)
    rows = [bytearray(background * SIZE) for _ in range(SIZE)]
    for y in range(cy - 100, cy + 101):
        for x in range(cx - 100, cx + 101):
            distance = min(line(x, y, *item) for item in lines)
            ring = abs(math.hypot(x - cx, y - cy) - 36) - 6
            if kind != "display":
                ring = max(ring, y - cy)  # only the upper half
            cover = max(0.0, min(1.0, 0.5 - min(distance, ring)))
            if cover:
                rows[y][x * 4:x * 4 + 4] = pixel(
                    [round(b + (f - b) * cover) for b, f in zip(BACKGROUND, LIGHT)])
    return rows


def with_level(rows, level):
    rows = list(rows)
    gap = pixel(BACKGROUND) * 3
    bar = b"".join(pixel(LIGHT if i < level else DARK) * (SEGMENT - 3) + gap
                   for i in range(SEGMENTS))
    for y in range(BAR_Y, BAR_Y + BAR_HEIGHT):
        rows[y] = rows[y][:BAR_X * 4] + bar + rows[y][BAR_X * 4 + len(bar):]
    return rows


def corner(y):
    """Pixels to leave out at each end of row y."""
    d = max(RADIUS - y, y - (SIZE - 1 - RADIUS), 0)
    return RADIUS - int(math.sqrt(max(0, RADIUS * RADIUS - d * d))) if d else 0


def number(path):
    with open(path) as file:
        return int(file.read())


class Screen:
    def __init__(self, device="/dev/fb0", sysfs="/sys/class/graphics/fb0"):
        if number(sysfs + "/bits_per_pixel") != 32:
            sys.exit("the console framebuffer is not 32 bits per pixel")
        with open(sysfs + "/virtual_size") as file:
            width, height = map(int, file.read().split(","))
        if width < SIZE or height < SIZE * 2:
            sys.exit("the console framebuffer is too small")
        self.stride = number(sysfs + "/stride")
        self.fd = os.open(device, os.O_RDWR)
        self.x, self.y = (width - SIZE) // 2, height - SIZE - height // 8
        self.saved = None
        self.drawn = []

    def offset(self, y):
        return (self.y + y) * self.stride + self.x * 4

    def show(self, rows):
        if self.saved is None:
            self.saved = [os.pread(self.fd, SIZE * 4, self.offset(y)) for y in range(SIZE)]
        self.drawn = []
        for y, row in enumerate(rows):
            cut, old = corner(y) * 4, self.saved[y]
            new = old[:cut] + bytes(row[cut:SIZE * 4 - cut]) + old[SIZE * 4 - cut:]
            os.pwrite(self.fd, new, self.offset(y))
            self.drawn.append(new)

    def hide(self):
        if self.saved is None:
            return
        for y in range(SIZE):  # skip rows the console has written since
            if os.pread(self.fd, SIZE * 4, self.offset(y)) == self.drawn[y]:
                os.pwrite(self.fd, self.saved[y], self.offset(y))
        self.saved = None


class Light:
    def __init__(self, kind, directory):
        self.path = directory + "/brightness"
        self.maximum = number(directory + "/max_brightness")
        self.value = number(self.path)
        self.rows = icon(kind)

    def changed(self):
        value = number(self.path)
        if value == self.value:
            return False
        self.value = value
        return True

    def picture(self):
        level = max(1, round(self.value * SEGMENTS / self.maximum)) if self.value else 0
        return with_level(self.rows, level)


def main():
    screen = Screen()
    lights = [Light(kind, directory)
              for kind, pattern in (("display", "/sys/class/backlight/*"),
                                    ("keyboard", "/sys/class/leds/*kbd_backlight"))
              for directory in sorted(glob.glob(pattern))[:1]]
    if not lights:
        sys.exit("no backlight found")
    until = 0
    try:
        while True:
            for light in lights:
                if light.changed():
                    screen.show(light.picture())
                    until = time.monotonic() + SECONDS
            if until and time.monotonic() > until:
                screen.hide()
                until = 0
            time.sleep(0.04 if until else 0.1)
    finally:
        screen.hide()


if __name__ == "__main__":
    main()
