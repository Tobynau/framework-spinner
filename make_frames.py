"""Images for framework-fade: gear (traced from this laptop's firmware logo) morphing into a spinner arc and back, bullet, entry box."""
import math, cairo
import numpy as np
from PIL import Image
g = np.pad(np.asarray(Image.open("/sys/firmware/acpi/bgrt/image").convert("L")).astype(float)[:, :126] / 255, 8)
ys, xs = np.nonzero(g > .5)
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
th = np.arange(720) * 2 * np.pi / 720

def edge(a, b):
    """Ink length along each ray between radius a and b (sub-pixel)."""
    r = np.arange(a, b, .05); out = []
    for t in th:
        x, y = cx + r * np.cos(t), cy + r * np.sin(t)
        i, j = x.astype(int), y.astype(int); u, v = x - i, y - j
        out.append(((g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v).sum() * .05)
    return np.array(out)
hole = 45 - edge(20, 45).mean()
rim = 45 + edge(45, 63)
# Gear has six identical teeth: average them (and their mirror image) to remove pixel noise.
rim = np.mean([np.roll(rim, 120 * k) for k in range(6)], axis=0)
rim = (rim + np.roll(rim[::-1], 1)) / 2
f = np.fft.rfft(rim); f[43:] = 0; rim = np.fft.irfft(f, 720)

N, H = 208, 184                                  # canvas, gear height
k = H / (ys.max() - ys.min() + 1); rim = rim * k; hole = hole * k
R_ARC, W_ARC, SWEEP, SPEED = 46, 9, 100.0, 6.0   # final arc; degrees per frame at 60 fps = 1 turn/s
SS = 4                                           # supersampling

def ease(x):
    x = min(max(x, 0), 1); return x * x * x * (x * (6 * x - 15) + 10)

def shape(m, angle, name):
    """m=0 is the gear, m=1 the arc. Teeth melt and ring thins first, then the ring opens."""
    melt, thin, open_ = ease(m / .62), ease(m / .85), ease((m - .38) / .62)
    outer = rim * (1 - melt) + rim.mean() * melt
    outer = outer * (1 - thin) + (R_ARC + W_ARC / 2) * thin
    inner = hole * (1 - thin) + (R_ARC - W_ARC / 2) * thin
    sweep = 360 - (360 - SWEEP) * open_
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N * SS, N * SS); c = cairo.Context(s)
    c.scale(SS, SS); c.translate(N / 2, N / 2); c.rotate(math.radians(angle)); c.set_source_rgba(1, 1, 1, 1)
    if open_ <= 0:
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for t, r in zip(th, outer): c.line_to(r * math.cos(t), r * math.sin(t))
        c.close_path(); c.new_sub_path(); c.arc(0, 0, inner, 0, 2 * math.pi); c.fill()
    else:
        ts = np.radians(np.linspace(0, sweep, 720)); rs = np.interp(ts, np.append(th, 2 * np.pi), np.append(outer, outer[0]))
        for t, r in zip(ts, rs): c.line_to(r * math.cos(t), r * math.sin(t))
        for t in ts[::-1]: c.line_to(inner * math.cos(t), inner * math.sin(t))
        c.close_path(); c.fill()
        for t, r in ((ts[0], rs[0]), (ts[-1], rs[-1])):
            mid = (r + inner) / 2; c.arc(mid * math.cos(t), mid * math.sin(t), (r - inner) / 2, 0, 2 * math.pi); c.fill()
    s.flush()
    px = np.ndarray((N * SS, N * SS, 4), np.uint8, s.get_data())[:, :, 3]
    al = Image.fromarray(px.copy()).reduce(SS)
    im = Image.new("RGBA", (N, N), (255, 255, 255, 0)); im.putalpha(al); im.save(f"framework-fade/{name}.png", optimize=True)

IN, OUT = 84, 72
# Gear -> arc, spinning up from rest to full speed.
v = np.array([SPEED * ease(i / (IN * .8)) for i in range(IN)]); ang = np.concatenate([[0], np.cumsum(v)])
for i in range(IN): shape(i / IN, ang[i], f"in-{i}")
base = ang[IN]
for i in range(60): shape(1, base + SPEED * i, f"spin-{i}")
# Arc -> gear, still turning forwards, coming to rest with the teeth exactly where they started.
v = np.array([SPEED * (1 - ease(i / OUT)) for i in range(OUT)])
bump = np.sin(np.pi * np.arange(OUT) / OUT) ** 2
off = (-(base + v.sum())) % 60; off = off - 60 if off > 30 else off
v = v + bump * off / bump.sum(); ang = base + np.concatenate([[0], np.cumsum(v)])
print("min speed", v.min(), "rest angle mod 60:", round(ang[OUT] % 60, 6))
for i in range(OUT): shape(1 - i / OUT, ang[i], f"out-{i}")

def surf(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_BEST); c.set_source_rgba(1, 1, 1, 1); return s, c
s, c = surf(16, 16); c.arc(8, 8, 7, 0, 2 * math.pi); c.fill(); s.write_to_png("framework-fade/bullet.png")
w, h, r = 560, 72, 34
s, c = surf(w, h); c.set_line_width(3); c.set_source_rgba(1, 1, 1, .45)
c.arc(w - r - 2, h / 2, r, -math.pi / 2, math.pi / 2); c.arc(r + 2, h / 2, r, math.pi / 2, 3 * math.pi / 2)
c.close_path(); c.stroke(); s.write_to_png("framework-fade/entry.png")
