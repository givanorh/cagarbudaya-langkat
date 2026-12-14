"""Data geospasial kawasan Tanjung Pura dalam koordinat lokal (meter)."""
import json, math
LAT0, LON0 = 3.8925, 98.4245
KX, KY = 111064.6, 110574.0
def loc(lat, lon): return ((lon - LON0) * KX, (lat - LAT0) * KY)
def esri_px(px, py, x0=101365, y0=64112, z=17):
    n = 256 * 2 ** z
    X, Y = x0 * 256 + px, y0 * 256 + py
    lon = X / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))
    return loc(lat, lon)

SITES = {  # slug: (x, y, heading_deg arah muka; 0 = utara, 90 = timur)
    'situs-istana-darussalam': (68, 268, 90),
    'situs-istana-darul-aman': (231, 204, 270),
    'rumah-datuk-bendahara': (142, 292, 180),
    'masjid-azizi': (-57, -103, None),
    'komplek-makam-kesultanan-langkat': (-98, -90, None),
    'taman-puisi-amir-hamzah': (-84, -40, None),
    'sekolah-jam-iyah-mahmudiyah': (-42, -200, None),
    'kolam-pemandian-kesultanan': (-67, -323, None),
    'museum-daerah-kabupaten-langkat': (122, 33, None),
    'pesanggrahan-kesultanan-siak': (179, 506, None),
    'komplek-pertokoan-lama': (-286, 306, None),
    'komplek-pertokoan': (None, None, None),
}
EXTRA = {'gapura-timur': (156, 257), 'gedung-keamanan': (250, 256), 'rumah-darus': (178, 44), 'lapas': (287, -62)}

# sungai mati (jejak citra Esri z17)
MATI_PX = [(2370,1457),(2340,1367),(2300,1247),(2230,1157),(2100,1117),(1980,1147),(1900,1207),
           (1890,1280),(1880,1330),(1868,1380),(1862,1430),(1866,1470),(1880,1505),(1905,1540),(1930,1575),(1945,1610),(1940,1640),(1920,1665),(1895,1690),(1870,1705),
           (1750,1720),(1700,1750),(1650,1790),(1600,1820),(1550,1840),(1450,1900),(1350,1980)]

def load_osm():
    return json.load(open('/home/claude/ref/osm_tanjungpura_3d.json'))
