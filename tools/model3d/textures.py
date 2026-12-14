# -*- coding: utf-8 -*-
"""Tekstur prosedural yang dapat diulang (tileable) untuk aset web glTF.
Albedo detail dibuat netral (dikalikan baseColorFactor di glTF), kecuali yang
memang berwarna khas (bata, rumput, tanah, marmer). Normal map dari peta tinggi."""
import numpy as np
from PIL import Image
import os

N = 512
rng = np.random.default_rng(7)


def pnoise(size=N, freq=8.0, beta=2.0, seed=0):
    """Derau periodik 1/f^beta lewat FFT (otomatis tileable). Kembalian 0..1."""
    r = np.random.default_rng(seed)
    w = r.standard_normal((size, size))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.fftfreq(size)[None, :] * size
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1.0
    amp = 1.0 / (f ** (beta / 2.0))
    amp *= np.exp(-(f / (freq * 6.0)) ** 2)
    amp[f < freq * 0.25] *= (f[f < freq * 0.25] / (freq * 0.25)) ** 2
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.min()
    out /= out.max() + 1e-9
    return out


def aniso(size=N, sx=1.0, sy=8.0, seed=0, freq=10.0):
    """Derau memanjang (serat kayu, jerami): skala berbeda per sumbu, tetap periodik."""
    r = np.random.default_rng(seed)
    w = r.standard_normal((size, size))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(size)[:, None] * size * sy
    fx = np.fft.fftfreq(size)[None, :] * size * sx
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1.0
    amp = 1.0 / f * np.exp(-(f / (freq * 8.0)) ** 2)
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.min()
    out /= out.max() + 1e-9
    return out


def normal_from_height(h, strength=4.0):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1)
    return ((n * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)


def save(path, arr, q=86):
    arr = np.asarray(arr)
    if arr.dtype != np.uint8:
        arr = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, -1)
    Image.fromarray(arr).save(path, quality=q, optimize=False)


def gray(v):
    return np.stack([v, v, v], -1)


def tint(v, c0, c1):
    c0, c1 = np.array(c0, float) / 255, np.array(c1, float) / 255
    return c0[None, None, :] * (1 - v[..., None]) + c1[None, None, :] * v[..., None]


def make_all(outdir):
    os.makedirs(outdir, exist_ok=True)
    yy, xx = np.mgrid[0:N, 0:N] / N
    made = {}

    # 1. plester (netral) + noda
    a = pnoise(freq=3, seed=1); b = pnoise(freq=40, seed=2); c = pnoise(freq=12, seed=3)
    pits = (pnoise(freq=80, seed=4) > 0.82).astype(float)
    alb = 0.86 + 0.09 * (a - 0.5) + 0.05 * (b - 0.5) - 0.08 * np.clip(c - 0.62, 0, 1) * 3 - 0.12 * pits
    save(f'{outdir}/plaster.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/plaster_n.jpg', normal_from_height(0.6 * b + 0.3 * a - 0.5 * pits, 2.0))
    made['plaster'] = 1

    # 2. papan horizontal (8 papan per ubin), alur dan bayangan tumpang
    boards = 8
    v = yy * boards
    k = np.floor(v); f = v - k
    grain = aniso(sx=1, sy=10, seed=5)
    per = np.random.default_rng(11).uniform(0.88, 1.04, boards)[k.astype(int) % boards]
    groove = np.clip(f / 0.06, 0, 1)
    lap = 0.86 + 0.14 * f
    alb = per * (0.80 + 0.2 * grain) * (0.25 + 0.75 * groove) * lap
    save(f'{outdir}/siding.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/siding_n.jpg', normal_from_height(f * 0.7 + groove * 0.5 + grain * 0.15, 6.0))
    made['siding'] = 1

    # 3. sirap (16 baris x 6 kolom per ubin, baris berselang setengah)
    rows, cols = 16, 6
    vr = yy * rows
    rk = np.floor(vr); rf = vr - rk
    uc = xx * cols + 0.5 * (rk % 2)
    ck = np.floor(uc); cf = uc - ck
    rid = (rk * 31 + ck * 7).astype(int)
    pal = np.random.default_rng(3).uniform(0.78, 1.06, 4096)
    piece = pal[rid % 4096]
    gap = np.clip(np.minimum(cf, 1 - cf) / 0.04, 0, 1) * np.clip(rf / 0.08, 0, 1)
    wv = pnoise(freq=6, seed=8)
    alb = piece * (0.7 + 0.3 * rf) * (0.3 + 0.7 * gap) * (0.88 + 0.12 * wv) * (0.9 + 0.1 * aniso(sx=1, sy=6, seed=9))
    save(f'{outdir}/shingle.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/shingle_n.jpg', normal_from_height(rf * 0.8 + gap * 0.6, 7.0))
    made['shingle'] = 1

    # 4. genteng tanah liat (baris 0,3 m; kolom lengkung)
    rows, cols = 7, 8
    vr = yy * rows; rk = np.floor(vr); rf = vr - rk
    uc = xx * cols; cf = uc - np.floor(uc)
    curve = np.sin(cf * np.pi)
    lip = np.clip(rf / 0.1, 0, 1)
    pal = np.random.default_rng(5).uniform(0.85, 1.05, 4096)
    piece = pal[((rk * 13 + np.floor(uc) * 5).astype(int)) % 4096]
    alb = tint(np.clip(piece * (0.55 + 0.45 * curve) * (0.5 + 0.5 * lip) * (0.85 + 0.15 * pnoise(freq=8, seed=12)), 0, 1), (60, 22, 12), (196, 98, 58))
    save(f'{outdir}/rooftile.jpg', alb)
    save(f'{outdir}/rooftile_n.jpg', normal_from_height(curve * 0.8 + rf * 0.6 + lip * 0.3, 7.0))
    made['rooftile'] = 1

    # 5. atap rumbia/nipah (jerami berlapis)
    rows = 10
    vr = yy * rows; rf = vr - np.floor(vr)
    streak = aniso(sx=14, sy=1, seed=13, freq=14)
    alb = (0.55 + 0.45 * streak) * (0.6 + 0.4 * rf) * (0.9 + 0.1 * pnoise(freq=5, seed=14))
    save(f'{outdir}/thatch.jpg', tint(np.clip(alb, 0, 1), (52, 40, 24), (176, 150, 102)))
    save(f'{outdir}/thatch_n.jpg', normal_from_height(rf * 0.7 + streak * 0.5, 6.0))
    made['thatch'] = 1

    # 6. marmer putih berurat
    t = pnoise(freq=4, seed=15) * 6 + xx * 2 * np.pi * 2
    veins = np.abs(np.sin(t + 3 * pnoise(freq=10, seed=16)))
    v = 0.93 - 0.16 * (1 - veins) ** 8 - 0.04 * pnoise(freq=30, seed=17)
    save(f'{outdir}/marble.jpg', tint(np.clip(v, 0, 1), (120, 118, 112), (246, 244, 238)))
    made['marble'] = 1

    # 7. bata merah (0,23 x 0,075 m; ubin 0,92 x 0,6 m)
    rows, cols = 8, 4
    vr = yy * rows; rk = np.floor(vr); rf = vr - rk
    uc = xx * cols + 0.5 * (rk % 2); cf = uc - np.floor(uc)
    mortar = (np.minimum(cf, 1 - cf) < 0.03) | (np.minimum(rf, 1 - rf) < 0.07)
    pal = np.random.default_rng(6).uniform(0.75, 1.05, 4096)
    piece = pal[((rk * 17 + np.floor(uc) * 3).astype(int)) % 4096]
    col = tint(np.clip(piece * (0.85 + 0.15 * pnoise(freq=30, seed=18)), 0, 1), (80, 30, 20), (170, 78, 52))
    col[mortar] = [196, 188, 170]
    save(f'{outdir}/brick.jpg', col)
    save(f'{outdir}/brick_n.jpg', normal_from_height(1.0 - mortar.astype(float) * 0.8 + pnoise(freq=40, seed=19) * 0.1, 5.0))
    made['brick'] = 1

    # 8. rumput
    a = pnoise(freq=2, seed=20); b = pnoise(freq=14, seed=21); c = pnoise(freq=60, seed=22)
    g = np.clip(0.45 * a + 0.35 * b + 0.2 * c, 0, 1)
    col = tint(g, (38, 70, 16), (120, 150, 52))
    dirt = np.clip((pnoise(freq=5, seed=23) - 0.7) * 6, 0, 1)[..., None]
    col = col * (1 - dirt * 0.7) + np.array([118, 98, 64]) / 255 * dirt * 0.7
    save(f'{outdir}/grass.jpg', col)
    made['grass'] = 1

    # 9. jalan tanah laterit berkerikil
    a = pnoise(freq=3, seed=24); b = pnoise(freq=50, seed=25)
    grav = (pnoise(freq=120, seed=26) > 0.78).astype(float)
    v = np.clip(0.55 * a + 0.35 * b + 0.25 * grav, 0, 1)
    save(f'{outdir}/dirt.jpg', tint(v, (110, 66, 38), (196, 148, 104)))
    save(f'{outdir}/dirt_n.jpg', normal_from_height(b * 0.4 + grav * 0.6, 3.0))
    made['dirt'] = 1

    # 10. papan lantai/dermaga (papan memanjang sumbu u)
    planks = 6
    v = yy * planks; k = np.floor(v); f = v - k
    off = np.random.default_rng(8).uniform(0, 1, planks)[k.astype(int) % planks]
    joint = np.abs(((xx + off) * 2) % 1 - 0.5) > 0.49
    grain = aniso(sx=1, sy=12, seed=27)
    per = np.random.default_rng(12).uniform(0.85, 1.05, planks)[k.astype(int) % planks]
    edge = np.clip(np.minimum(f, 1 - f) / 0.05, 0, 1)
    alb = per * (0.75 + 0.25 * grain) * (0.3 + 0.7 * edge) * np.where(joint, 0.4, 1.0)
    save(f'{outdir}/planks.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/planks_n.jpg', normal_from_height(edge * 0.6 + grain * 0.2 - joint * 0.4, 5.0))
    made['planks'] = 1

    # 11. ubin batu / paving (0,6 m; ubin 2,4 m -> 4x4)
    n4 = 4
    uc = xx * n4; vr = yy * n4
    cf, rf = uc - np.floor(uc), vr - np.floor(vr)
    joint = (np.minimum(cf, 1 - cf) < 0.015) | (np.minimum(rf, 1 - rf) < 0.015)
    pal = np.random.default_rng(9).uniform(0.86, 1.02, 64)
    piece = pal[((np.floor(uc) * 5 + np.floor(vr) * 11).astype(int)) % 64]
    alb = piece * (0.88 + 0.12 * pnoise(freq=20, seed=28))
    alb = np.where(joint, 0.45, alb)
    save(f'{outdir}/paving.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/paving_n.jpg', normal_from_height(1 - joint * 1.0, 3.0))
    made['paving'] = 1

    # 12. normal map air
    h = 0.6 * aniso(sx=1, sy=2.5, seed=29, freq=6) + 0.4 * pnoise(freq=24, seed=30)
    save(f'{outdir}/water_n.jpg', normal_from_height(h, 9.0))
    made['water_n'] = 1

    # 13. kulit batang palem (cincin)
    v = yy * 9; f = v - np.floor(v)
    ring = np.exp(-((f - 0.5) / 0.08) ** 2)
    alb = (0.75 + 0.25 * aniso(sx=8, sy=1, seed=31)) * (1 - 0.35 * ring)
    save(f'{outdir}/bark.jpg', gray(np.clip(alb, 0, 1)))
    save(f'{outdir}/bark_n.jpg', normal_from_height(-ring + 0.3 * aniso(sx=8, sy=1, seed=31), 5.0))
    made['bark'] = 1

    # 14. granit gelap berukir (panel puisi): garis-garis teks samar
    a = pnoise(freq=60, seed=32)
    lines = ((yy * 22) % 1 < 0.42) & ((yy * 22) % 1 > 0.18)
    words = pnoise(freq=40, seed=33) > 0.45
    eng = lines & words & (xx > 0.08) & (xx < 0.92) & (yy > 0.08) & (yy < 0.92)
    v = 0.22 + 0.12 * a + eng * 0.35
    save(f'{outdir}/granite_text.jpg', tint(np.clip(v, 0, 1), (10, 12, 14), (220, 205, 150)))
    made['granite_text'] = 1

    # 15. seng bergelombang (atap toko)
    cf = (xx * 20) % 1
    corr = np.sin(cf * 2 * np.pi) * 0.5 + 0.5
    rust = np.clip((pnoise(freq=6, seed=34) - 0.55) * 4, 0, 1)
    v = 0.62 + 0.28 * corr
    col = gray(v) * (1 - rust[..., None] * 0.6) + np.array([0.45, 0.22, 0.1]) * rust[..., None] * 0.6
    save(f'{outdir}/zinc.jpg', col)
    save(f'{outdir}/zinc_n.jpg', normal_from_height(corr, 4.0))
    made['zinc'] = 1
    return made


if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/web3d/tex'
    print(make_all(out))
