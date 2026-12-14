"""Daftar tokoh kawasan Langkat Era Sultan Abdul Aziz."""
import numpy as np
import fabrics as F, clips as C, props as PR, anim
from characters import tex_kotak
from qmath import qaxis, qmul, qrot
ASIA = {'asian': 0.72, 'african': 0.16, 'caucasian': 0.12}
CINA = {'asian': 0.92, 'african': 0.0, 'caucasian': 0.08}

# ------------------------------------------------------------------ pakaian per peran
def o_warga(baju_c='#ece4d2', sarung=0, hat='songkok', sleeve='long', hair='short02'):
    def f(o, r):
        o.hair(hair, shrink=0.25 if hat in ('songkok', 'destar') else 0.7)
        sar = o.sarung(tex_kotak(sarung))
        o.baju(F.plain(baju_c, 512, 0.1, dirt=0.08), sleeve=sleeve, rok=o.hipY - 0.07, over='sarung')
        if hat == 'songkok': o.songkok()
        elif hat == 'destar': o.destar(F.batik_parang('#2a1e14', '#b89a60'))
        elif hat == 'caping': o.caping()
    return f

def o_wanita(baju_c='#8a2f3a', kain='kawung', kerudung_c='#efe6cf'):
    def f(o, r):
        o.hair('ponytail01', shrink=0.35)
        kt = F.batik_kawung() if kain == 'kawung' else F.batik_parang()
        o.sarung(kt, name='Kain batik', front_bulge=0.0, folds=0.004)
        o.baju(F.plain(baju_c, 512, 0.08), sleeve='long', rok=o.knee + 0.02, over='sarung', collar='bulat', name='Baju kurung')
        o.kerudung(F.plain(kerudung_c, 256, 0.12))
    return f

def o_santri():
    def f(o, r):
        o.hair('short02', shrink=0.25)
        o.sarung(tex_kotak(1))
        o.baju(F.plain('#f4f1e8', 512, 0.08), sleeve='long', rok=o.hipY - 0.07, over='sarung', collar='bulat', name='Baju putih')
        o.songkok()
    return f

def o_kuli():
    def f(o, r):
        o.hair('short02', shrink=0.5)
        o.celana(F.plain('#4a4034', 256, 0.18, dirt=0.25), length='short', loose=0.02)
        o.destar(F.plain('#8a7a5a', 256, 0.2, dirt=0.2))
    return f

def o_petani():
    def f(o, r):
        o.hair('short02', shrink=0.5)
        o.celana(F.plain('#3a3a32', 256, 0.18, dirt=0.3), length='calf', loose=0.022)
        o.baju(F.plain('#6a5a42', 512, 0.15, dirt=0.3), sleeve='rolled', rok=None, collar=False, loose=0.014, name='Baju kerja')
        o.caping()
    return f

def o_tionghoa():
    def f(o, r):
        o.hair('short02', shrink=0.3)
        o.celana(F.plain('#1c1c22', 256, 0.1), length='ankle', loose=0.03, flare=0.025)
        o.baju(F.plain('#e9e4d8', 512, 0.08), sleeve='long', rok=o.hipY - 0.12, collar='tegak', loose=0.016, name='Baju tui-khim')
        o.caping()
    return f

def o_bentara(baju_c='#e8b923', samping=('#5a1020', '#d9a83a')):
    def f(o, r):
        o.hair('short02', shrink=0.25)
        o.celana(F.plain(baju_c, 256, 0.08), length='ankle', loose=0.018, name='Seluar')
        o.baju(F.plain(baju_c, 512, 0.06), sleeve='long', rok=None, collar='tegak', name='Baju Melayu')
        o.sarung(F.songket(*samping), top=o.waist + 0.02, bottom=o.knee + 0.03, name='Kain samping', hide=False, pad=0.045, front_bulge=0.0)
        o.destar(F.songket('#3a2a10', '#d9a83a'))
    return f

# ------------------------------------------------------------------ benda bawaan
def p_kitab(rig, cl, o):
    ref = anim.pose_at(rig, cl['SitRead'], 0)
    R, W = rig.fk(ref)
    c = (W['LeftHand'] + W['RightHand']) / 2 + np.array([0, 0.03, 0.06])
    cover, pages = PR.kitab()
    rot = qaxis([1, 0, 0], -0.5)
    cover = PR.xform(cover, R=rot, t=c); pages = PR.xform(pages, R=rot, t=c + [0, 0.004, 0])
    return [PR.skinned(PR.to_rest(rig, ref, 'LeftHand', cover), 'LeftHand', dict(name='Sampul kitab', color=(0.32, 0.14, 0.08, 1), rough=0.6), 'Prop_kitab'),
            PR.skinned(PR.to_rest(rig, ref, 'LeftHand', pages), 'LeftHand', dict(name='Kertas', color=(0.93, 0.89, 0.78, 1), rough=0.9), 'Prop_kitab')]

def p_karung(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkSack'], 0)
    R, W = rig.fk(ref)
    c = W['RightShoulder'] + qrot(R['Chest'], np.array([-0.05, 0.2, -0.02]))
    g = PR.xform(PR.karung(), R=qmul(qaxis([0, 0, 1], 1.35), qaxis([0, 1, 0], 0.2)), t=c)
    return [PR.skinned(PR.to_rest(rig, ref, 'RightHand', g), 'RightHand', dict(name='Karung goni', tex=F.plain('#b39a6a', 256, 0.35), rough=1.0), 'Prop_karung')]

def p_payung(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkUmbrella'], 0)
    R, W = rig.fk(ref)
    base = W['RightHand'] + np.array([0, -0.9, 0.04])
    pole, can, fr = PR.payung()
    s = 1.0
    gs = [PR.xform(x, t=base) for x in (pole, can, fr)]
    kuning = F.plain('#f0c419', 256, 0.08)
    return [PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[0]), 'RightHand', dict(name='Tiang payung', tex=PR.wood('#5a3a1e'), rough=0.6), 'Prop_payung'),
            PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[1]), 'RightHand', dict(name='Kain payung', tex=kuning, rough=0.55, double=True), 'Prop_payung'),
            PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[2]), 'RightHand', dict(name='Rumbai payung', tex=F.songket('#f0c419', '#c88a10'), rough=0.6, double=True), 'Prop_payung')]

def p_cangkul(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkHoe'], 0)
    R, W = rig.fk(ref)
    h = W['RightHand'] + qrot(R['RightHand'], np.array([0, -0.04, 0]))
    d = np.array([0.08, 0.45, -0.89]); d /= np.linalg.norm(d)
    from qmath import qarc
    rot = qarc([0, 1, 0], d)
    handle, blade = PR.cangkul()
    hd = PR.xform(handle, R=rot, t=h - d * 0.2)
    tip = h + d * 0.93
    bl = PR.xform(PR.box(0.19, 0.25, 0.014), t=tip + np.array([0, -0.11, 0.0]))
    return [PR.skinned(PR.to_rest(rig, ref, 'RightHand', hd), 'RightHand', dict(name='Gagang cangkul', tex=PR.wood(), rough=0.7), 'Prop_cangkul'),
            PR.skinned(PR.to_rest(rig, ref, 'RightHand', bl), 'RightHand', dict(name='Mata cangkul', color=(0.28, 0.27, 0.26, 1), metal=0.6, rough=0.5), 'Prop_cangkul')]

def p_bakul(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkBasket'], 0)
    R, W = rig.fk(ref)
    import hats
    top = hats.head_top(o.b) - rig.J['Head'][1]
    c = W['Head'] + qrot(R['Head'], np.array([0, top + 0.035, 0.0]))
    pad = PR.xform(PR.lathe([(0.0, 0.0), (0.06, 0.005), (0.08, 0.02), (0.06, 0.035), (0.0, 0.035)], 16), t=c - [0, 0.035, 0])
    g = PR.xform(PR.bakul(), t=c); isi = PR.xform(PR.isi_bakul(), t=c)
    g = PR.merge(g, pad)
    return [PR.skinned(PR.to_rest(rig, ref, 'Head', g), 'Head', dict(name='Bakul', tex=F.woven('#b8925a'), rough=0.9, double=True), 'Prop_bakul'),
            PR.skinned(PR.to_rest(rig, ref, 'Head', isi), 'Head', dict(name='Isi bakul', color=(0.55, 0.42, 0.2, 1), rough=0.9), 'Prop_bakul')]

def p_tombak(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkSpear'], 0)
    R, W = rig.fk(ref)
    base = W['RightHand'] + np.array([0, -1.0, 0.03])
    sh, hd, ts = PR.tombak()
    gs = [PR.xform(x, t=base) for x in (sh, hd, ts)]
    return [PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[0]), 'RightHand', dict(name='Gagang tombak', tex=PR.wood('#3a2414'), rough=0.6), 'Prop_tombak'),
            PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[1]), 'RightHand', dict(name='Mata tombak', color=(0.7, 0.68, 0.62, 1), metal=0.9, rough=0.3), 'Prop_tombak'),
            PR.skinned(PR.to_rest(rig, ref, 'RightHand', gs[2]), 'RightHand', dict(name='Jumbai', color=(0.7, 0.1, 0.08, 1), rough=0.8), 'Prop_tombak')]

def p_pikulan(rig, cl, o):
    ref = anim.pose_at(rig, cl['WalkPikul'], 0)
    R, W = rig.fk(ref)
    sh = W['RightShoulder'] + qrot(R['Chest'], np.array([-0.04, 0.06, 0.0]))
    pole, bk = PR.pikulan()
    rot = qaxis([1, 0, 0], np.pi / 2)
    pl = PR.xform(pole, R=rot, t=sh + [0, 0, -0.85])
    b1 = PR.xform(bk, t=sh + [0, -0.75, 0.72]); b2 = PR.xform(bk, t=sh + [0, -0.75, -0.72])
    ropes = []
    from qmath import qarc
    for zc in (0.72, -0.72):
        top = sh + np.array([0, 0.0, zc])
        for k in range(3):
            a = 2 * np.pi * k / 3
            bot = sh + np.array([0.2 * np.cos(a), -0.55, zc + 0.2 * np.sin(a)])
            dv = bot - top; L = np.linalg.norm(dv)
            ropes.append(PR.xform(PR.cyl(0.004, 0.004, L, 5, cap=False), R=qarc([0, 1, 0], dv), t=top))
    b1 = PR.merge(b1, b2)
    return [PR.skinned(PR.to_rest(rig, ref, 'RightShoulder', PR.merge(*ropes)), 'RightShoulder', dict(name='Tali', color=(0.55, 0.45, 0.3, 1), rough=1.0), 'Prop_pikulan'),PR.skinned(PR.to_rest(rig, ref, 'RightShoulder', pl), 'RightShoulder', dict(name='Pikulan', tex=PR.wood('#7a5a30'), rough=0.7), 'Prop_pikulan'),
            PR.skinned(PR.to_rest(rig, ref, 'RightShoulder', b1), 'RightShoulder', dict(name='Keranjang', tex=F.woven('#a88a50'), rough=0.9, double=True), 'Prop_pikulan')]

# ------------------------------------------------------------------ daftar
def ROSTER():
    W = lambda **k: C.walk(**k)
    return [
        dict(id='warga-pria-1', peran='Warga bersarung dan bersongkok', seed=11, tone='sawo',
             body=dict(gender=1, age=0.45, muscle=0.55, weight=0.5, race=ASIA, height=0.45),
             outfit=o_warga('#ece4d2', 0, 'songkok'), speeds={'Walk': 1.05}, clips={'Walk': lambda rig: C.walk(rig, v=1.05, T=1.0, lift=0.065), 'Idle': C.idle}),
        dict(id='warga-pria-2', peran='Warga berdestar', seed=23, tone='sawo_gelap', skin='middleage_asian_male',
             body=dict(gender=1, age=0.62, muscle=0.5, weight=0.42, race=ASIA, height=0.4),
             outfit=o_warga('#3a4a6a', 2, 'destar'), speeds={'Walk': 1.0}, clips={'Walk': lambda rig: C.walk(rig, v=1.0, T=1.02, lift=0.065), 'Idle': C.idle}),
        dict(id='warga-wanita-1', peran='Perempuan berbaju kurung dan berselendang', seed=31, tone='sawo_terang', skin='young_asian_female', brow='eyebrow001',
             body=dict(gender=0, age=0.42, muscle=0.45, weight=0.5, race=ASIA, height=0.4),
             outfit=o_wanita('#8a2f3a', 'kawung', '#efe6cf'), speeds={'Walk': 0.95}, clips={'Walk': lambda rig: C.walk(rig, v=0.95, T=0.98, lift=0.06, arm=0.22), 'WalkBasket': C.walk_basket, 'Idle': C.idle},
             props=[p_bakul]),
        dict(id='santri', peran='Santri Jam\'iyah Mahmudiyah', seed=41, tone='sawo_terang',
             body=dict(gender=1, age=0.36, muscle=0.5, weight=0.4, race=ASIA, height=0.5),
             outfit=o_santri(), speeds={'Walk': 1.0}, clips={'SitRead': C.sit_read, 'Walk': lambda rig: C.walk(rig, v=1.0, T=1.0, lift=0.065)}, props=[p_kitab]),
        dict(id='kuli', peran='Kuli angkut pelabuhan', seed=51, tone='gelap', skin='young_asian_male',
             body=dict(gender=1, age=0.4, muscle=0.8, weight=0.4, race=ASIA, height=0.45),
             outfit=o_kuli(), speeds={'Walk': 1.3}, clips={'WalkSack': C.walk_sack, 'Walk': lambda rig: C.walk(rig, v=1.3, T=0.95), 'Idle': C.idle}, props=[p_karung]),
        dict(id='petani', peran='Petani bercaping', seed=61, tone='sawo_gelap', skin='middleage_asian_male',
             body=dict(gender=1, age=0.55, muscle=0.65, weight=0.4, race=ASIA, height=0.42),
             outfit=o_petani(), speeds={'Walk': 1.1}, clips={'WalkHoe': C.walk_hoe, 'WalkLead': C.walk_lead, 'Drive': C.drive, 'Walk': lambda rig: C.walk(rig, v=1.1, T=1.02), 'Idle': C.idle}, props=[p_cangkul]),
        dict(id='pedagang-tionghoa', peran='Pedagang Tionghoa', seed=71, tone='kuning_langsat', skin='middleage_asian_male',
             body=dict(gender=1, age=0.55, muscle=0.45, weight=0.62, race=CINA, height=0.42),
             outfit=o_tionghoa(), speeds={'Walk': 1.05}, clips={'Sell': C.sell, 'Idle': C.idle, 'WalkPikul': C.walk_pikul, 'Walk': lambda rig: C.walk(rig, v=1.05, T=1.02)}, props=[p_pikulan]),
        dict(id='pedagang-melayu', peran='Pedagang Melayu', seed=81, tone='sawo', skin='middleage_asian_male',
             body=dict(gender=1, age=0.6, muscle=0.45, weight=0.7, race=ASIA, height=0.4),
             outfit=o_warga('#5a4a3a', 4, 'songkok'), speeds={'Walk': 0.95}, clips={'Sell': C.sell, 'Idle': C.idle, 'Walk': lambda rig: C.walk(rig, v=0.95, T=1.05)}),
        dict(id='pembawa-payung', peran='Bentara pembawa payung kuning', seed=91, tone='sawo',
             body=dict(gender=1, age=0.4, muscle=0.6, weight=0.45, race=ASIA, height=0.5),
             outfit=o_bentara('#e8b923', ('#5a1020', '#d9a83a')), clips={'WalkUmbrella': C.walk_umbrella, 'Idle': C.idle}, props=[p_payung]),
        dict(id='pengawal', peran='Pengawal Sultan', seed=97, tone='sawo_gelap',
             body=dict(gender=1, age=0.42, muscle=0.7, weight=0.45, race=ASIA, height=0.55),
             outfit=o_bentara('#1c1a1c', ('#e8b923', '#7a1020')), clips={'WalkSpear': C.walk_spear, 'Idle': C.idle}, props=[p_tombak]),
    ]
