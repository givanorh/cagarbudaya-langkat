"""Penyusun klip animasi untuk rangka 21 tulang dengan kerangka diam tanpa rotasi (sumbu dunia).
Konvensi: +X kiri tokoh, +Y atas, +Z depan."""
import numpy as np
from qmath import qmul, qinv, qaxis, qrot, qarc, qslerp
import mh
BONES, PARENT = mh.BONES, mh.PARENT
X, Y, Z = np.array([1., 0, 0]), np.array([0., 1, 0]), np.array([0., 0, 1])

class Rig:
    def __init__(self, J):
        self.J = J  # posisi kepala tulang (meter)
        self.child = {'Hips': 'Spine', 'Spine': 'Chest', 'Chest': 'Neck', 'Neck': 'Head'}
        for s in ('Left', 'Right'):
            self.child.update({s + 'Shoulder': s + 'UpperArm', s + 'UpperArm': s + 'LowerArm', s + 'LowerArm': s + 'Hand',
                               s + 'UpperLeg': s + 'LowerLeg', s + 'LowerLeg': s + 'Foot', s + 'Foot': s + 'Toes'})
        # arah diam setiap tulang (kepala -> kepala anak)
        self.rdir = {}
        for b in BONES:
            if b in self.child: d = J[self.child[b]] - J[b]
            elif b.endswith('Hand'):
                d = J[b] - J[b.replace('Hand', 'LowerArm')]
            elif b.endswith('Toes'): d = np.array([0, -0.01, 0.06])
            else: d = np.array([0, 0.15, 0.0])
            self.rdir[b] = d / np.linalg.norm(d)

    def fk(self, pose):
        """pose: dict tulang -> kuaternion lokal; '_root' -> translasi pinggul. Kembalikan (rot dunia, posisi dunia)."""
        R, P = {}, {}
        for b in BONES:
            q = pose.get(b, np.array([0, 0, 0, 1.0]))
            p = PARENT[b]
            if p is None:
                R[b] = q; P[b] = self.J[b] + pose.get('_root', np.zeros(3))
            else:
                R[b] = qmul(R[p], q); P[b] = P[p] + qrot(R[p], self.J[b] - self.J[p])
        return R, P

class Pose(dict):
    """Pembangun pose: rotasi diberikan dalam ruang dunia-induk lalu diubah ke lokal berurutan dari akar."""
    def __init__(self, rig):
        super().__init__(); self.rig = rig; self.Rw = {}
        self['_root'] = np.zeros(3)

    def world(self, b):
        p = PARENT[b]
        if not p: return np.array([0, 0, 0, 1.0])
        if p not in self.Rw:      # induk belum diatur: rotasi lokal identitas
            self.Rw[p] = self.world(p) if p not in self else qmul(self.world(p), self[p])
        return self.Rw[p]

    def set_world(self, b, qw):
        """tetapkan rotasi dunia tulang b (setelah induk ditetapkan)"""
        self.Rw[b] = qw; self[b] = qmul(qinv(self.world(b)), qw)

    def rel(self, b, q):
        """rotasi tulang relatif terhadap induknya, dinyatakan pada sumbu dunia diam"""
        self.set_world(b, qmul(self.world(b), q))

    def aim(self, b, d, twist=0.0):
        """arahkan tulang b ke arah dunia d (busur terpendek dari arah diam yang sudah dibawa induk), lalu puntir"""
        par = self.world(b)
        cur = qrot(par, self.rig.rdir[b])
        q = qmul(qarc(cur, d), par)
        if twist: q = qmul(qaxis(d, twist), q)
        self.Rw[b] = q; self[b] = qmul(qinv(par), q)

def sample(rig, fn, dur, fps=30):
    """fn(t) -> Pose. Kembalikan trek per tulang: (waktu, nilai)."""
    n = int(round(dur * fps)) + 1
    ts = np.linspace(0, dur, n)
    poses = [fn(t) for t in ts]
    tracks = {}
    for b in BONES:
        qs = np.array([p.get(b, np.array([0, 0, 0, 1.0])) for p in poses])
        for i in range(1, len(qs)):          # kontinuitas tanda
            if np.dot(qs[i], qs[i - 1]) < 0: qs[i] = -qs[i]
        tracks[b] = (ts, qs)
    root = np.array([p['_root'] for p in poses])
    return tracks, (ts, root)

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

# ------------------------------------------------------------------ bagian tubuh
def legs(P, ph, stride=0.42, lift=0.5, knee_base=0.06):
    """siklus langkah; ph 0..2pi; kiri memimpin pada ph=0"""
    for s, off in (('Left', 0.0), ('Right', np.pi)):
        a = ph + off
        sw = np.sin(a)                          # >0 kaki ke depan
        thigh = -stride * sw                     # rotasi sumbu X: negatif = ke depan
        swing = max(0.0, np.cos(a - 0.5 * np.pi + 0.35))  # fase ayun (kaki diangkat saat bergerak maju)
        knee = knee_base + lift * max(0.0, np.sin(a + 0.55 * np.pi)) ** 2 * 1.0
        P.rel(s + 'UpperLeg', qaxis(X, thigh - 0.12 * swing))
        P.rel(s + 'LowerLeg', qaxis(X, knee))
        # telapak tetap kira-kira datar: kompensasi
        P.rel(s + 'Foot', qaxis(X, -(thigh + knee) * 0.75 + 0.1 * max(0, -sw)))
        P.rel(s + 'Toes', qaxis(X, -0.35 * max(0.0, -np.sin(a + 0.3)) ** 3))

def arms_down(P, swingL=0.0, swingR=0.0, elbow=0.25, out=0.12, fwd=0.0, palm=0.0):
    """lengan tergantung di sisi tubuh; swing >0 ke depan"""
    for s, sx, sw in (('Left', 1, swingL), ('Right', -1, swingR)):
        P.rel(s + 'Shoulder', qaxis(Z, 0.0))
        d = unit([sx * np.sin(out), -np.cos(out), 0.0])
        d = qrot(qaxis(X, -(sw + fwd)), d)
        P.aim(s + 'UpperArm', d)
        dl = qrot(qaxis(X, -(sw + fwd) - elbow), unit([sx * np.sin(out * 0.6), -1, 0]))
        P.aim(s + 'LowerArm', dl, twist=0.0)
        dh = qrot(qaxis(X, -(sw + fwd) - elbow * 1.2), unit([sx * 0.05, -1, 0.02]))
        P.aim(s + 'Hand', dh, twist=sx * palm)

# ------------------------------------------------------------------ IK kaki (bidang sagital) dan siklus berjalan
def leg_ik(P, s, ankle_target, foot_pitch=0.0, toe=0.0, knee_out=0.04):
    """letakkan pergelangan kaki tulang sisi s pada ankle_target (dunia); lutut menekuk ke depan"""
    rig = P.rig; J = rig.J
    R, Pw = rig.fk(P)  # posisi pinggul saat ini (Hips/root sudah ditetapkan)
    hip = Pw[s + 'UpperLeg']
    L1 = np.linalg.norm(J[s + 'LowerLeg'] - J[s + 'UpperLeg']); L2 = np.linalg.norm(J[s + 'Foot'] - J[s + 'LowerLeg'])
    d = ankle_target - hip; D = np.linalg.norm(d); D = min(D, (L1 + L2) * 0.999)
    dn = d / np.linalg.norm(d)
    a = np.arccos(np.clip((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1))
    # bidang tekuk: sumbu = kanan tokoh (-X) diputar mengikuti hadap pinggul
    side = qrot(P.Rw.get('Hips', np.array([0, 0, 0, 1.0])), np.array([-1.0, 0, 0]))
    fwd = np.cross(side, dn); fwd /= np.linalg.norm(fwd)     # arah lutut (depan)
    sx = 1 if s == 'Left' else -1
    knee_dir = dn * np.cos(a) + fwd * np.sin(a) + qrot(P.Rw.get('Hips', np.array([0, 0, 0, 1.0])), np.array([sx * knee_out, 0, 0]))
    knee = hip + unit(knee_dir) * L1
    P.aim(s + 'UpperLeg', knee - hip)
    P.aim(s + 'LowerLeg', ankle_target - knee if np.linalg.norm(ankle_target - hip) <= (L1 + L2) else (hip + dn * D) - knee)
    # kaki: arah diam Foot->Toes diputar oleh pitch di sekitar sumbu samping
    hipR = P.Rw.get('Hips', np.array([0, 0, 0, 1.0]))
    fdir = qrot(hipR, rig.rdir[s + 'Foot']); fdir = qrot(qaxis(side, -foot_pitch), fdir)
    P.aim(s + 'Foot', fdir)
    P.rel(s + 'Toes', qaxis(X, toe))

def gait(P, t, T, v, duty=0.62, lift=0.09, hipdrop=0.03, bob=0.018, feet_x=None, turn=0.0):
    """Siklus berjalan dengan kaki menapak (tanpa tergelincir) pada kecepatan v (m/s), periode T (s)."""
    rig = P.rig; J = rig.J
    ph = (t / T) % 1.0
    A = v * T * duty / 2.0                    # setengah jarak tapak saat menumpu
    hip0 = J['Hips'][1]
    # pinggul turun sedikit agar lutut tidak lurus penuh
    P['_root'] = np.array([0.0, -hipdrop + bob * np.cos(4 * np.pi * (ph - duty / 2)), 0.0])
    P.rel('Hips', qmul(qaxis(Y, 0.07 * np.sin(2 * np.pi * ph)), qaxis(Z, 0.035 * np.cos(2 * np.pi * ph))))
    ank0 = {s: J[s + 'Foot'].copy() for s in ('Left', 'Right')}
    out = {}
    for s, off in (('Left', 0.0), ('Right', 0.5)):
        u = (ph + off) % 1.0
        if u < duty:                            # menumpu: dari depan (+A) ke belakang (-A)
            k = u / duty
            z = A - 2 * A * k; y = 0.0
            heel = max(0.0, (k - 0.72) / 0.28)  # tumit terangkat di akhir tumpuan
            pitch = 0.0 + 0.45 * heel ** 1.5 + (-0.25 * max(0.0, 1 - k / 0.12))   # jari terangkat saat tumit menyentuh
            y = 0.045 * heel ** 1.3
            toe = -0.55 * heel ** 1.5
        else:                                   # mengayun: dari belakang ke depan
            k = (u - duty) / (1 - duty)
            e = 0.5 - 0.5 * np.cos(np.pi * k)
            z = -A + 2 * A * e; y = lift * np.sin(np.pi * k) ** 1.2 + 0.03 * (1 - k)
            pitch = 0.35 * (1 - k) ** 2 - 0.22 * k ** 3
            toe = -0.2 * (1 - k)
        tgt = ank0[s] + np.array([0.0, y, z])
        leg_ik(P, s, tgt, foot_pitch=pitch, toe=toe)
        out[s] = (u, z)
    return ph

def walk_upper(P, ph, arm=0.32, lean=0.04, head=0.0, swing_scale=(1, 1)):
    P.rel('Spine', qmul(qaxis(X, lean), qaxis(Y, -0.05 * np.sin(2 * np.pi * ph))))
    P.rel('Chest', qaxis(Y, -0.06 * np.sin(2 * np.pi * ph)))
    P.rel('Neck', qaxis(Y, 0.04 * np.sin(2 * np.pi * ph))); P.rel('Head', qaxis(X, head))
    sw = np.sin(2 * np.pi * ph + 0.25)
    return -arm * sw * swing_scale[0], arm * sw * swing_scale[1]

def arm_ik(P, s, target, pole, hand_dir=None, hand_twist=0.0):
    """letakkan pergelangan (kepala tulang Hand) pada target dunia; siku mengarah ke 'pole' (vektor dunia)"""
    rig = P.rig; J = rig.J
    R, Pw = rig.fk(P)
    sh = Pw[s + 'UpperArm']
    L1 = np.linalg.norm(J[s + 'LowerArm'] - J[s + 'UpperArm']); L2 = np.linalg.norm(J[s + 'Hand'] - J[s + 'LowerArm'])
    d = target - sh; D = np.linalg.norm(d); D = np.clip(D, 0.05, (L1 + L2) * 0.999); dn = d / np.linalg.norm(d)
    a = np.arccos(np.clip((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1))
    pv = np.asarray(pole, float); pv = pv - np.dot(pv, dn) * dn
    if np.linalg.norm(pv) < 1e-6: pv = np.array([0, 0, -1.0])
    pv /= np.linalg.norm(pv)
    elbow = sh + (dn * np.cos(a) + pv * np.sin(a)) * L1
    wrist = sh + dn * D
    P.aim(s + 'UpperArm', elbow - sh)
    P.aim(s + 'LowerArm', wrist - elbow)
    if hand_dir is not None: P.aim(s + 'Hand', hand_dir, twist=hand_twist)
    else: P.aim(s + 'Hand', wrist - elbow, twist=hand_twist)

def world_of(P):
    return P.rig.fk(P)

def breathe(P, t, amt=0.012):
    P.rel('Chest', qaxis(X, -amt * np.sin(2 * np.pi * t / 4.2)))

def idle_legs(P, t, shift=0.02, period=6.0):
    """berdiri: berat bergeser pelan, kaki tetap menapak"""
    J = P.rig.J
    s = np.sin(2 * np.pi * t / period)
    P['_root'] = np.array([shift * s, -0.012 - 0.004 * abs(s), 0.0])
    P.rel('Hips', qaxis(Z, -0.03 * s))
    for side in ('Left', 'Right'):
        tgt = J[side + 'Foot'].copy()
        tgt[0] += 0.02 * (1 if side == 'Left' else -1)
        leg_ik(P, side, tgt, foot_pitch=0.0, toe=0.0, knee_out=0.06)

def pose_at(rig, clip, i=0):
    tracks, (rt, rv) = clip
    P = {'_root': rv[i]}
    for b in BONES: P[b] = tracks[b][1][i]
    return P
