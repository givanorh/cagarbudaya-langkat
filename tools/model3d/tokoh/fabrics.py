"""Tekstur kain prosedural yang dapat diulang (tileable)."""
import numpy as np
from PIL import Image, ImageFilter
rng = np.random.default_rng(3)

def _hex(c): c = c.lstrip('#'); return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)

def weave(n=512, strength=0.10, seed=0):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n]
    th = 2 * np.pi * x / n * (n // 4); tv = 2 * np.pi * y / n * (n // 4)
    w = 0.5 + 0.5 * np.sign(np.sin(th) * np.sin(tv)) * (0.6 + 0.4 * np.abs(np.sin(th + tv)))
    noise = r.normal(0, 1, (n, n))
    from scipy.ndimage import gaussian_filter
    slub = gaussian_filter(r.normal(0, 1, (n, n)), (0.6, 6), mode='wrap')   # benang tidak rata
    slub2 = gaussian_filter(r.normal(0, 1, (n, n)), (6, 0.6), mode='wrap')
    m = 1 + strength * ((w - 0.5) * 0.8 + 0.25 * gaussian_filter(noise, 0.7, mode='wrap') + 0.9 * slub + 0.7 * slub2)
    return m

def plain(color, n=256, strength=0.10, seed=0, dirt=0.0):
    c = _hex(color)
    m = weave(n, strength, seed)
    img = c[None, None, :] * m[:, :, None]
    if dirt:
        from scipy.ndimage import gaussian_filter
        d = gaussian_filter(np.random.default_rng(seed + 7).normal(0, 1, (n, n)), 18, mode='wrap')
        d = (d - d.min()) / (np.ptp(d) + 1e-9)
        img = img * (1 - dirt * d[:, :, None]) + _hex('#7a6a50')[None, None, :] * dirt * d[:, :, None] * 0.6
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def plaid(stripes, n=512, seed=0, twill=0.18):
    """stripes: daftar (warna, lebar relatif) untuk lungsin dan pakan (simetris). Kain pelikat / sarung kotak."""
    seq = []
    tot = sum(w for _, w in stripes)
    for c, w in stripes: seq += [_hex(c)] * max(1, int(round(w / tot * n)))
    seq = np.array(seq)
    if len(seq) < n: seq = np.concatenate([seq, np.repeat(seq[-1:], n - len(seq), 0)])
    seq = seq[:n]
    warp = seq[None, :, :].repeat(n, 0); weft = seq[:, None, :].repeat(n, 1)
    y, x = np.mgrid[0:n, 0:n]
    tw = ((x + y) // 2) % 4 < 2          # anyaman kepar
    mix = np.where(tw[:, :, None], 0.5 + twill, 0.5 - twill)
    img = warp * mix + weft * (1 - mix)
    img *= weave(n, 0.08, seed)[:, :, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def batik_kawung(bg='#5a3a22', fg='#e9d9b6', line='#2a1a10', n=512, k=4):
    import cairocffi as cairo
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, n, n); cx = cairo.Context(s)
    cx.set_source_rgb(*(_hex(bg) / 255)); cx.paint()
    cell = n / k
    for i in range(k + 1):
        for j in range(k + 1):
            x0, y0 = i * cell, j * cell
            for ang in (0, np.pi / 2, np.pi, 3 * np.pi / 2):
                cx.save(); cx.translate(x0, y0); cx.rotate(ang + np.pi / 4)
                cx.scale(cell * 0.33, cell * 0.17); cx.arc(1.05, 0, 1, 0, 2 * np.pi); cx.restore()
                cx.set_source_rgb(*(_hex(fg) / 255)); cx.fill_preserve(); cx.set_source_rgb(*(_hex(line) / 255)); cx.set_line_width(2.2); cx.stroke()
            cx.arc(x0, y0, cell * 0.06, 0, 2 * np.pi); cx.set_source_rgb(*(_hex(line) / 255)); cx.fill()
            cx.arc(x0 + cell / 2, y0 + cell / 2, cell * 0.05, 0, 2 * np.pi); cx.set_source_rgb(*(_hex(fg) / 255)); cx.fill()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(n, n, 4)[:, :, [2, 1, 0]].astype(float)
    a *= weave(n, 0.06, 5)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))

def batik_parang(bg='#3a2414', fg='#d8c49a', n=512, k=3):
    import cairocffi as cairo
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, n, n); cx = cairo.Context(s)
    cx.set_source_rgb(*(_hex(bg) / 255)); cx.paint()
    step = n / k
    cx.set_source_rgb(*(_hex(fg) / 255))
    for i in range(-k - 2, 2 * k + 3):
        off = i * step
        for j in range(-2, 2 * k + 3):
            t = j * step / 2
            x, y = off + t, t
            cx.save(); cx.translate(x, y); cx.rotate(np.pi / 4)
            cx.scale(step * 0.30, step * 0.12); cx.arc(0, 0, 1, 0, 2 * np.pi); cx.restore(); cx.fill()
        cx.set_line_width(step * 0.05); cx.move_to(off - n, -n); cx.line_to(off + 2 * n, 2 * n); cx.stroke()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(n, n, 4)[:, :, [2, 1, 0]].astype(float)
    a *= weave(n, 0.06, 6)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))

def songket(bg='#5a1020', gold='#d9a83a', n=512, k=6):
    a = np.zeros((n, n, 3)) + _hex(bg)
    y, x = np.mgrid[0:n, 0:n] / n * k
    fx, fy = x % 1 - 0.5, y % 1 - 0.5
    lozenge = (np.abs(fx) + np.abs(fy) < 0.32) & (np.abs(fx) + np.abs(fy) > 0.22)
    dot = np.abs(fx) + np.abs(fy) < 0.08
    band = (np.abs(((y / k * 2) % 1) - 0.5) < 0.03)
    m = lozenge | dot | band
    g = _hex(gold)
    a[m] = g * (0.85 + 0.3 * np.random.default_rng(1).random((m.sum(), 1)))
    a *= weave(n, 0.07, 8)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def velvet(color='#141218', n=256):
    m = weave(n, 0.05, 9)
    from scipy.ndimage import gaussian_filter
    sheen = gaussian_filter(np.random.default_rng(2).normal(0, 1, (n, n)), 10, mode='wrap')
    img = _hex(color)[None, None] * (m + 0.25 * sheen)[:, :, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def woven(color='#c9a663', n=256, k=16):
    """anyaman bambu/pandan untuk caping dan bakul"""
    y, x = np.mgrid[0:n, 0:n]
    c = n // k
    over = ((x // c) + (y // c)) % 2 == 0
    sx = np.sin(np.pi * (x % c) / c); sy = np.sin(np.pi * (y % c) / c)
    h = np.where(over, sy, sx)
    img = _hex(color)[None, None] * (0.72 + 0.32 * h)[:, :, None]
    img *= weave(n, 0.08, 11)[:, :, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def normal_from_height(h, strength=2.0):
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))

def cloth_normal(n=256, seed=0):
    return normal_from_height(weave(n, 1.0, seed), 1.2)
