"""Klip animasi peran: berjalan, diam, berjualan, duduk membaca, membawa payung/karung/bakul/cangkul, menuntun kerbau, kusir."""
import numpy as np
import anim
from anim import Pose, X, Y, Z, unit
from qmath import qaxis, qmul, qrot

def _walk_base(rig, t, T, v, **kw):
    P = Pose(rig); ph = anim.gait(P, t, T, v, **kw); return P, ph

def walk(rig, v=1.15, T=1.05, arm=0.32, lean=0.03, lift=0.075):
    def f(t):
        P, ph = _walk_base(rig, t, T, v, lift=lift)
        l, r = anim.walk_upper(P, ph, arm=arm, lean=lean)
        anim.arms_down(P, swingL=l, swingR=r)
        return P
    return anim.sample(rig, f, T)

def idle(rig, dur=6.0, look=0.25):
    def f(t):
        P = Pose(rig); anim.idle_legs(P, t, period=dur)
        anim.breathe(P, t)
        P.rel('Spine', qaxis(X, 0.02)); P.rel('Neck', qaxis(Y, look * 0.4 * np.sin(2 * np.pi * t / dur * 2 + 0.5)))
        P.rel('Head', qaxis(Y, look * 0.6 * np.sin(2 * np.pi * t / dur + 1.0)))
        s = np.sin(2 * np.pi * t / dur)
        anim.arms_down(P, swingL=0.04 * s, swingR=-0.04 * s, elbow=0.3)
        return P
    return anim.sample(rig, f, dur, fps=15)

def sell(rig, dur=5.0):
    """pedagang: menawarkan barang dengan tangan, mengangguk"""
    J = rig.J
    def f(t):
        P = Pose(rig); anim.idle_legs(P, t, period=dur, shift=0.012)
        anim.breathe(P, t); P.rel('Spine', qaxis(X, 0.05))
        u = t / dur
        P.rel('Head', qmul(qaxis(X, 0.08 + 0.06 * np.sin(2 * np.pi * u * 3)), qaxis(Y, 0.2 * np.sin(2 * np.pi * u))))
        R, W = rig.fk(P)
        ch = W['Chest']
        g = 0.5 - 0.5 * np.cos(2 * np.pi * u)          # gerak menawarkan
        tgtR = ch + np.array([-0.18 - 0.08 * g, -0.22 + 0.06 * g, 0.28 + 0.12 * g])
        anim.arm_ik(P, 'Right', tgtR, pole=[-1, -0.6, -0.5])
        tgtL = ch + np.array([0.16, -0.30, 0.18])
        anim.arm_ik(P, 'Left', tgtL, pole=[1, -0.6, -0.6])
        return P
    return anim.sample(rig, f, dur, fps=15)

def sit_read(rig, dur=6.0):
    """duduk bersila sambil membaca kitab di pangkuan"""
    J = rig.J
    hipH = J['Hips'][1]
    def f(t):
        P = Pose(rig)
        drop = hipH - 0.16
        P['_root'] = np.array([0, -drop + 0.004 * np.sin(2 * np.pi * t / 4.2), 0])
        P.rel('Hips', qaxis(X, 0.12))
        # bersila: paha keluar-depan, betis menyilang
        for s, sx in (('Left', 1), ('Right', -1)):
            P.aim(s + 'UpperLeg', unit([sx * 0.75, 0.02, 0.65]))
            P.aim(s + 'LowerLeg', unit([-sx * 0.85, -0.05, 0.25 + (0.06 if s == 'Left' else -0.06)]))
            P.aim(s + 'Foot', unit([-sx * 0.6, -0.1, 0.5]))
        P.rel('Spine', qaxis(X, 0.14)); P.rel('Chest', qaxis(X, 0.1 + 0.01 * np.sin(2 * np.pi * t / 4.2)))
        u = t / dur
        P.rel('Neck', qaxis(X, 0.25)); P.rel('Head', qmul(qaxis(X, 0.28 + 0.03 * np.sin(2 * np.pi * u * 2)), qaxis(Y, 0.08 * np.sin(2 * np.pi * u))))
        R, W = rig.fk(P)
        lap = W['Hips'] + np.array([0, 0.16, 0.3])
        turn = max(0.0, np.sin(2 * np.pi * (u - 0.7) / 0.3)) if u > 0.7 else 0.0   # membalik halaman
        anim.arm_ik(P, 'Left', lap + np.array([0.09, 0.0, 0.0]), pole=[1, -0.3, -1], hand_dir=unit([0.1, 0.25, 1]))
        anim.arm_ik(P, 'Right', lap + np.array([-0.09 + 0.08 * turn, 0.02 * turn, 0.01]), pole=[-1, -0.3, -1], hand_dir=unit([-0.1, 0.25, 1]))
        return P
    return anim.sample(rig, f, dur, fps=15)

def walk_hold(rig, v, T, right=None, left=None, arm=0.3, lean=0.03, lift=0.07, bob_obj=0.0):
    """berjalan dengan satu/dua tangan memegang sesuatu; right/left: fungsi(W)->(target, pole, hand_dir)"""
    def f(t):
        P, ph = _walk_base(rig, t, T, v, lift=lift)
        l, r = anim.walk_upper(P, ph, arm=arm, lean=lean)
        anim.arms_down(P, swingL=l, swingR=r)
        R, W = rig.fk(P)
        if right:
            tg, pole, hd = right(W, R, ph); anim.arm_ik(P, 'Right', tg, pole, hand_dir=hd)
        if left:
            tg, pole, hd = left(W, R, ph); anim.arm_ik(P, 'Left', tg, pole, hand_dir=hd)
        return P
    return anim.sample(rig, f, T)

def walk_umbrella(rig, v=0.72, T=1.25):
    """pembawa payung: kedua tangan memegang tiang di depan dada"""
    def R_(W, R, ph):
        c = W['Chest'] + qrot(R['Hips'], np.array([-0.02, 0.02, 0.26]))
        return c, [-1, -0.4, -0.4], unit([0, 1, 0.15])
    def L_(W, R, ph):
        c = W['Chest'] + qrot(R['Hips'], np.array([0.0, -0.12, 0.27]))
        return c, [1, -0.4, -0.4], unit([0, 1, 0.15])
    return walk_hold(rig, v, T, right=R_, left=L_, arm=0.0, lean=0.0, lift=0.06)

def walk_sack(rig, v=1.0, T=1.05):
    """kuli memikul karung di bahu kanan"""
    def R_(W, R, ph):
        c = W['RightShoulder'] + qrot(R['Chest'], np.array([-0.08, 0.2, 0.08]))
        return c, [-1, 0, 0.3], unit([0.4, 0.6, 0.3])
    return walk_hold(rig, v, T, right=R_, arm=0.3, lean=0.1, lift=0.06)

def walk_basket(rig, v=0.95, T=1.05):
    """perempuan menjunjung bakul di kepala, tangan kanan memegang bibir bakul"""
    def R_(W, R, ph):
        c = W['Head'] + qrot(R['Chest'], np.array([-0.17, 0.27, 0.02]))
        return c, [-1, -0.2, -0.4], unit([0.2, 1, 0.1])
    return walk_hold(rig, v, T, right=R_, arm=0.25, lean=0.0, lift=0.06)

def walk_hoe(rig, v=1.05, T=1.05):
    """petani memikul cangkul di bahu kanan"""
    def R_(W, R, ph):
        c = W['RightShoulder'] + qrot(R['Chest'], np.array([-0.03, -0.12, 0.22]))
        return c, [-1, -0.8, -0.2], unit([0, 0.5, 1])
    return walk_hold(rig, v, T, right=R_, arm=0.3, lean=0.05)

def walk_lead(rig, v=0.85, T=1.15):
    """menuntun kerbau: tangan kanan ke belakang memegang tali"""
    def R_(W, R, ph):
        c = W['RightUpperLeg'] + qrot(R['Hips'], np.array([-0.18, 0.08, -0.28]))
        return c, [-1, 0.2, 0.3], unit([0, -0.3, -1])
    return walk_hold(rig, v, T, right=R_, arm=0.25, lean=0.06)

def walk_pikul(rig, v=1.1, T=0.95):
    """pedagang keliling: pikulan di bahu kanan, tangan kanan menahan di depan"""
    def R_(W, R, ph):
        c = W['RightShoulder'] + qrot(R['Chest'], np.array([0.02, 0.0, 0.3]))
        return c, [-1, -1, 0], unit([0, 0.2, 1])
    return walk_hold(rig, v, T, right=R_, arm=0.35, lean=0.06, lift=0.07)

def walk_spear(rig, v=0.72, T=1.25):
    """pengawal: tombak tegak di tangan kanan"""
    def R_(W, R, ph):
        c = W['RightUpperLeg'] + qrot(R['Hips'], np.array([-0.17, 0.2, 0.12]))
        return c, [-1, -0.3, -0.6], unit([0, 1, 0.1])
    return walk_hold(rig, v, T, right=R_, arm=0.22, lean=0.0, lift=0.06)

def drive(rig, dur=2.0):
    """kusir duduk di depan pedati, kaki menjuntai, tangan memegang tali"""
    J = rig.J; hipH = J['Hips'][1]
    def f(t):
        P = Pose(rig)
        P['_root'] = np.array([0, -(hipH - 0.52) + 0.01 * abs(np.sin(2 * np.pi * t / 1.0)), 0])
        P.rel('Hips', qaxis(X, 0.08))
        for s in ('Left', 'Right'):
            P.rel(s + 'UpperLeg', qaxis(X, -1.45)); P.rel(s + 'LowerLeg', qaxis(X, 1.35 + 0.05 * np.sin(2 * np.pi * t / dur + (0 if s == 'Left' else 1))))
            P.rel(s + 'Foot', qaxis(X, -0.2))
        P.rel('Spine', qaxis(X, 0.12)); P.rel('Head', qaxis(Y, 0.15 * np.sin(2 * np.pi * t / dur)))
        R, W = rig.fk(P)
        c = W['Hips'] + np.array([0, 0.22, 0.38])
        anim.arm_ik(P, 'Left', c + [0.12, 0, 0], pole=[1, -0.5, -0.5]); anim.arm_ik(P, 'Right', c + [-0.12, 0.02, 0], pole=[-1, -0.5, -0.5])
        return P
    return anim.sample(rig, f, dur, fps=15)

def rest(rig):
    return anim.sample(rig, lambda t: Pose(rig), 0.1)
