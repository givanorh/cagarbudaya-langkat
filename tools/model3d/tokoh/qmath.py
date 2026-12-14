import numpy as np
def qnorm(q): return q / np.linalg.norm(q)
def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2, w1*z2 + x1*y2 - y1*x2 + z1*w2, w1*w2 - x1*x2 - y1*y2 - z1*z2])
def qinv(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def qaxis(axis, ang):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); s = np.sin(ang / 2)
    return np.array([a[0]*s, a[1]*s, a[2]*s, np.cos(ang / 2)])
def qrot(q, v):
    qv = np.array([v[0], v[1], v[2], 0.0]); r = qmul(qmul(q, qv), qinv(q)); return r[:3]
def qarc(a, b):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b)
    d = np.dot(a, b)
    if d < -0.999999:
        ax = np.cross([1, 0, 0], a)
        if np.linalg.norm(ax) < 1e-6: ax = np.cross([0, 1, 0], a)
        return qaxis(ax, np.pi)
    c = np.cross(a, b); q = np.array([c[0], c[1], c[2], 1 + d]); return qnorm(q)
def qslerp(a, b, t):
    d = np.dot(a, b)
    if d < 0: b = -b; d = -d
    if d > 0.9995: return qnorm(a + (b - a) * t)
    th = np.arccos(d); return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)
def qeuler(x=0, y=0, z=0):
    """rotasi X lalu Y lalu Z (intrinsik urutan Z*Y*X dalam ruang induk)"""
    return qmul(qmul(qaxis([0, 0, 1], z), qaxis([0, 1, 0], y)), qaxis([1, 0, 0], x))
