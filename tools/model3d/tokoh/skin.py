"""Tekstur kulit MakeHuman (CC0) dengan alih warna ke rona kulit Melayu/Nusantara."""
import numpy as np, glob, functools
from PIL import Image
import os
SYS = os.environ.get('MH_SYS', '/tmp/mhsys')   # isi makehuman_system_assets_cc0.zip

def _lab(rgb):
    from skimage import color
    return color.rgb2lab(rgb)
def _rgb(lab):
    from skimage import color
    return np.clip(color.lab2rgb(lab), 0, 1)

@functools.lru_cache(None)
def src(name):
    f = glob.glob(f'{SYS}/skins/{name}/*.png')[0]
    return Image.open(f).convert('RGB')

def toned(name='young_asian_male', L=55, a=14.0, b=24.0, size=1024, contrast=1.0):
    im = src(name).resize((size, size), Image.LANCZOS)
    x = np.asarray(im).astype(float) / 255
    lab = _lab(x)
    # sampel kulit: wilayah dada/punggung (tengah atas tekstur) agar latar tidak ikut dihitung
    h = size
    torso = lab[int(h * 0.2):int(h * 0.3), int(h * 0.39):int(h * 0.5)].reshape(-1, 3).mean(0)
    face = lab[int(h * 0.47):int(h * 0.55), int(h * 0.86):int(h * 0.92)].reshape(-1, 3).mean(0)
    mu = 0.5 * (torso + face)
    out = lab.copy()
    out[..., 0] = (lab[..., 0] - mu[0]) * contrast * 0.75 + L
    out[..., 1] = (lab[..., 1] - mu[1]) * 0.9 + a
    out[..., 2] = (lab[..., 2] - mu[2]) * 0.9 + b
    rgb = _rgb(out)
    return Image.fromarray((rgb * 255).astype(np.uint8))

TONES = {   # (L, a, b) rona kulit
    'sawo_terang': (62, 13, 23), 'sawo': (55, 14, 24), 'sawo_gelap': (47, 14, 22), 'gelap': (40, 13, 19), 'kuning_langsat': (68, 9, 22),
}
