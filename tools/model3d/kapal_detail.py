"""Bangun perahu dagang dan tongkang di dua glTF tanpa mengubah rute.

Jalankan dengan Python dan NumPy setelah optimize.sh. Koordinat desain
dalam meter, +X ke haluan, +Y ke kiri kapal, +Z ke atas.
"""
from collections import defaultdict
from functools import lru_cache
from math import cos, sin, pi, tau, sqrt
from pathlib import Path
import json
import struct
import sys
import zlib

import numpy as np


def vec(p):
    return np.asarray(p, dtype=float)


def unit(v):
    return v / max(1e-10, np.linalg.norm(v))


def lerp(a, b, t):
    return vec(a) * (1-t) + vec(b) * t


def path(fn, n):
    return [fn(i/n) for i in range(n+1)]


@lru_cache(None)
def rgb(hexcode):
    value = np.array(list(bytes.fromhex(hexcode)), float)/255
    return np.maximum(1, np.round(255*((value+.055)/1.055)**2.4))


TEAK, DARK, OAK, EDGE = '885331', '48291c', 'b28048', '321f1a'
GOLD, IVORY, IRON = 'efb650', 'ffe2aa', '392d28'
RED, GREEN, ROPE = 'ae3020', '126348', 'ac8558'


class Model:
    """Gabungkan bagian menurut tekstur. Warna disimpan per simpul."""
    def __init__(self):
        self.groups = defaultdict(lambda: ([], [], [], []))

    def patch(self, mat, color, nx, ny, fn, uv=None, light=None, wrap=False, reverse=False):
        pos, tex, tint, faces = self.groups[mat]
        start = len(pos)
        stride = nx if wrap else nx+1
        base = rgb(color)
        for j in range(ny+1):
            v = j/ny
            for i in range(stride):
                u = i/nx
                pos.append(fn(u, v))
                tex.append(uv(u, v) if uv else (u, v))
                tint.append(base * light(u, v) if light else base)
                if j and i < nx:
                    a = start + (j-1)*stride+i
                    b = start + (j-1)*stride+(i+1)%stride
                    if reverse:
                        faces.extend(((a, a+stride, b), (b, a+stride, b+stride)))
                    else:
                        faces.extend(((a, b, a+stride), (b, b+stride, a+stride)))

    def tube(self, color, points, r, n=5, mat='trim'):
        points = vec(points)
        sides = []
        offset = None
        for j, p in enumerate(points):
            axis = unit(points[min(j+1,len(points)-1)]-points[max(0,j-1)])
            if offset is None:
                offset = np.eye(3)[np.argmin(abs(axis))]
            other = unit(np.cross(axis,offset))
            offset = np.cross(other,axis)
            radius = r[j] if isinstance(r, list) else r
            sides.append((p, offset*radius, other*radius))

        def side(u, v):
            c, a, b = sides[round(v*(len(points)-1))]
            return c + a*cos(tau*u) + b*sin(tau*u)
        self.patch(mat, color, n, len(points)-1, side, wrap=True)

    def pole(self, color, start, end, r, r2=None, n=7):
        radius = r if r2 is None else r2
        self.tube(color, [start, end], [r, radius], n)
        if min(r,radius)>=.052:
            pos, tex, tint, faces = self.groups['trim']
            for k in range(1,n-1):
                a = len(pos)-2*n
                faces.extend([(a,a+k+1,a+k),(a+n,a+n+k,a+n+k+1)])

    def rope(self, a, b, sag=.12, r=.019, color=ROPE, steps=5):
        self.tube(color, path(lambda t: lerp(a,b,t)-(0,0,4*t*(1-t)*sag), steps), r, 4)

    def box(self, color, center, size, mat='trim', yaw=0):
        directions = vec([(cos(yaw),sin(yaw),0),(-sin(yaw),cos(yaw),0),(0,0,1)])
        half = directions*vec(size)[:,None]*.5
        for i in range(3):
            a, b = (i+1)%3, (i+2)%3
            for side in [-1,1]:
                p = vec(center)+side*half[i]
                self.patch(mat, color, 1, 1,
                           lambda u,v:p+half[a]*(2*u-1)+half[b]*(2*v-1),
                           lambda u,v:(u*size[a]/3,v*size[b]/1.3),
                           reverse=side<0)

    def lathe(self, color, center, levels, n=10, mat='trim'):
        def sample(u,v):
            z, r = levels[round(v*(len(levels)-1))]
            return vec(center)+(r*cos(u*tau),r*sin(u*tau),z)
        self.patch(mat, color, n, len(levels)-1, sample, wrap=True,
                   light=lambda u,v:.64+.36*v)

    def loop(self, color, center, axis_a, axis_b, radius, n=18):
        self.tube(color,path(lambda t:vec(center)+vec(axis_a)*cos(t*tau)
                             +vec(axis_b)*sin(t*tau),n),radius,5)


def cargo(m, deck, x, y, kind, scale=1, lift=0):
    z = deck(x) + lift - .018
    def point(dx,dy,dz):
        return vec((x,y,z)) + vec((dx,dy,dz))*scale
    def box(col, c, size, mat='trim'):
        m.box(col,point(*c),vec(size)*scale,mat)
    if kind == 'peti':
        box('bb854b',(0,0,.34),(.97,.76,.68),'wood')
        for s in [-1,1]:
            box(TEAK,(s*.37,0,.345),(.084,.82,.75))
            for y1 in [-.4,.4]:
                box(OAK,(0,y1,.34+s*.292),(.98,.04,.068))
            m.pole('87502c',point(-.42,s*.41,.09),point(.42,s*.41,.59),.043*scale,n=4)
        for j in [-.19,.19]:
            box(ROPE,(j,0,.34),(.029,.792,.727))
    elif kind == 'tong':
        levels = [(0,.28),(.12,.31),(.41,.335),(.71,.31),(.83,.28),(.83,.001)]
        m.lathe('93542c',point(0,0,0),vec(levels)*scale,12)
        for dz,r in [(.1,.315),(.41,.343),(.73,.312),(.819,.292)]:
            m.pole(IRON,point(0,0,dz-.022),point(0,0,dz+.022),r*scale,n=12)
        for a in np.arange(8)*pi/4:
            m.tube(DARK,[point(r*cos(a),r*sin(a),h) for h,r in levels[:5]],.009*scale,3)
        m.pole(OAK,point(-.143,0,.83),point(-.143,0,.85),.045*scale)
    elif kind == 'karung':
        m.lathe('dfc292',point(0,0,0),vec([(0,.22),(.11,.31),(.4,.325),(.58,.25),
                (.67,.07),(.74,.097),(.74,.01)])*scale,9,'cloth')
        m.pole(TEAK,point(0,0,.653),point(0,0,.696),.081*scale)
    elif kind == 'tali':
        for i in range(3):
            r = .218+(.043*i)
            m.loop('d6ae6d',point(0,0,.067),vec((r,0,0))*scale,vec((0,r,0))*scale,.025*scale,15)
        m.rope(point(-.30,0,.06),point(-.75,.15,.08),.007,.018)


class Boat(Model):
    def __init__(self, junk):
        super().__init__()
        self.junk = junk
        self.end = 7 if junk else 8.5
        self.paint = RED if junk else GREEN
        self.beam = 2.6 if junk else 2.2

    def width(self, x):
        a = min(1,abs(x/self.end))
        if x<0 and self.junk:
            return self.beam*(1-.28*a**2.45)
        return .058+(self.beam-.058)*(1-a**(2.4 if x<0 else 2.02))**.68

    def deck(self, x):
        t = x/self.end
        return (.99+.46*t*t+.22*t**4 if self.junk else .79+.39*t*t+.34*t**4)

    def rail(self, x):
        t = abs(x/self.end)
        return self.deck(x)+.27+(.44 if self.junk else .25)*t**4

    def hull(self):
        # Lambung lengkung dengan lis berlapis dan bibir yang meninggi.
        length = self.end
        count = 34
        def station(t):
            return -length*cos(pi*t)

        def skin(x,s,h):
            a = abs(x/length)
            w = self.width(x)
            keel = -.97 + .52*a**3
            return (x*(.928+.072*h),s*w*(.095+.905*h**.4),
                    keel+(self.rail(x)-keel)*h)

        for s in [-1,1]:
            self.patch('wood','75462e',count,10,
                       lambda u,v:skin(station(u),s,v),
                       lambda u,v:(station(u)*.255,v*1.555),
                       light=lambda u,v:.43+.57*v,reverse=s>0)
            for h,r,c in [(.588,.046,EDGE),(.75,.055,DARK),(.866,.078,self.paint),
                           (.91,.025,GOLD),(.966,.04,self.paint),(1,.065,DARK)]:
                self.tube(c,path(lambda u:skin(station(u),s,h),count),r,6)
            def inner(u,v):
                x = station(u)
                return (x, s*(self.width(x)-.055), lerp(self.deck(x),self.rail(x),v))
            self.patch('wood','905831',count,2,inner,
                       lambda u,v:(station(u)*.25,v*.32),reverse=s<0)
            for x in np.linspace(-length+.52,length-.52,17):
                y = s*(self.width(x)-.106)
                self.box(DARK,(x,y,(self.rail(x)+self.deck(x))*.5),
                         (.078,.093,self.rail(x)-self.deck(x)))
            # Sisakan bukaan untuk bongkar muat di tengah pagar.
            for start,end in [((-3.48 if self.junk else -length+.48),-1.36),(.72,length-.58)]:
                pts = np.linspace(start,end,11)
                for h in [.19,.41]:
                    self.tube(TEAK if h<.3 else OAK,
                              [(x,s*(self.width(x)-.07),self.rail(x)+h) for x in pts],
                              .028 if h<.3 else .046)
                for x in pts[::2]:
                    y = s*(self.width(x)-.07)
                    self.pole(self.paint,(x,y,self.rail(x)-.01),(x,y,self.rail(x)+.46),.052,n=5)
            # Dua bantalan tambang tergantung di sisi geladak muat.
            for x in [-1.32,.7]:
                y = s*(self.width(x)+.108)
                top = self.rail(x)
                self.rope((x,y-s*.24,top+.142),(x,y,top-.245),.018,.031,ROPE,2)
                self.lathe('b78b58',(x,y,top-.546),
                           [(-.29,.038),(-.238,.128),(-.09,.158),(.16,.154),(.29,.081),(.33,.041)],8)
                for dz in [-.124,.121]:
                    self.pole('66422a',(x,y,top-.57+dz),(x,y,top-.52+dz),.158,n=8)
            for x in [-1.33,.68,length-1.22]:
                y = s*(self.width(x)-.165)
                self.pole(DARK,(x,y,self.deck(x)),(x,y,self.rail(x)+.23),.078)
                self.pole(OAK,(x-.17,y,self.rail(x)+.12),(x+.17,y,self.rail(x)+.12),.054)
        self.patch('wood','c59466',count,9,
                   lambda u,v:(station(u),self.width(station(u))*(2*v-1)*.995,self.deck(station(u))),
                   lambda u,v:(station(u)/3.8, self.width(station(u))*(2*v-1)/1.42),
                   light=lambda u,v:.72+.28*sin(v*pi))
        for sign in [-1,1]:
            x=sign*length
            self.patch('wood',TEAK,5,9,lambda u,v:skin(x,2*u-1,v),reverse=sign<0)
            self.pole(DARK,(x*.96,0,-.12),(x*1.035,0,self.rail(x)+.35),.127,.084)
            self.pole(GOLD,(x*1.032,0,self.rail(x)+.28),(x*1.036,0,self.rail(x)+.39),.10)
        # Daun dan poros kemudi.
        self.box(TEAK,(-length-.27,0,.16),(.5,.133,1.54))
        self.pole(DARK,(-length-.13,0,-.41),(-length-.13,0,self.rail(-length)+.4),.092)
        for h in [.35,.75]:
            self.box(IRON,(-length-.18,0,h),(.7,.17,.074))
        if self.junk:
            for s in [-1,1]:
                x = 6.12
                center = vec((x,s*self.width(x),self.rail(x)-.31))
                a = vec((.26,-s*.33,.045))
                b = vec((0,0,.28))
                norm = unit(np.cross(a,b)) * -s
                for i,(col,r) in enumerate([(RED,1.14),(IVORY,1),(IRON,.59),('f9d889',.2)]):
                    self.patch('trim',col,18,1,lambda t,v:center+norm*(.09+i*.016)
                               +r*(.001+.999*v)*(a*cos(t*tau)+b*sin(t*tau)),wrap=True)
        else:
            self.pole(TEAK,(7.04,0,1.38),(10.94,0,2.86),.125,.064)
            for x in [7.88,8.10,8.32,10.72]:
                a = (x-7.04)/3.9
                self.pole(OAK,(x,0,1.38+1.48*a),(x+.083,0,1.412+1.48*a),.139-.062*a)
            for side in [-1,1]:
                for x in (5.89,6.27,6.65,7.03,7.41,7.79):
                    def accent(u,v):
                        xx = x + .165*(u+v-1)
                        point = vec(skin(xx,side,.808+.031*(u-v)))
                        return point + (.018,.021*side,0)
                    self.patch('trim',GOLD,1,1,accent)
            self.rope((10.93,0,2.84),(8.36,0,.38),.06)
            for s in [-1,1]:
                self.rope((10.8,0,2.82),(6.57,s*self.width(6.57),self.rail(6.57)),.04)

    def kajang(self):
        # Anyaman dengan rusuk lengkung dan pengikat di kedua sisi.
        def arch(u,v,r=0):
            x = -6.55+4.98*u
            a = (v-.5)*pi
            w = 1.37+.39*sin(u*pi*.68)
            return (x,(w+r)*sin(a),1.49+(1.43+r)*cos(a)+.08*(1-u))
        self.patch('mat','fff2ca',12,20,arch,lambda u,v:(u*2.3,v*2),
                   light=lambda u,v:.65+.35*sin(pi*v),reverse=True)
        for i in range(8):
            u = i/7
            self.tube(TEAK if i in [0,7] else OAK,path(lambda t:arch(u,t,.018),18),.045)
            for v in [0,1]:
                x,y,z = arch(u,v)
                self.pole(DARK,(x,y,self.deck(x)),(x,y,z+.03),.05)
        for v in [0,.5,1]:
            self.tube(DARK,path(lambda u:arch(u,v,.03),12),.054)
        for x in [-5.95,-4.2,-2.6]:
            self.box(OAK,(x,0,self.deck(x)+.17),(.26,2.8,.24),'wood')
        for side in [-1,1]:
            cargo(self,self.deck,-2.03,.77*side,'peti',.85)
            self.pole(TEAK,(-6.2,1.59*side,1.56),(-1.6,1.71*side,1.5),.052)
        cargo(self,self.deck,-7.21,0,'tali')

    def cabin(self):
        # Kabin buritan, teritis melengkung, kisi jendela dan pintu.
        self.box(DARK,(-5.02,0,1.50),(3.87,4.1,.60),'wood')
        self.box('87422b',(-5.05,0,2.62),(3.47,3.77,1.89),'wood')
        for s in [-1,1]:
            self.patch('wood',TEAK,1,8,lambda u,v:(-5.05+s*1.73,3.77*(v-.5),
                       3.51+u*(.23+.46*(1-abs(2*v-1))**2)),reverse=s>0)
        for s in [-1,1]:
            for x in [-6.72,-5.57,-4.48,-3.37]:
                self.box(RED,(x,s*1.921,2.63),(.13,.155,2.02))
            for x in [-6.14,-5.03,-3.92]:
                self.box(DARK,(x,s*1.903,2.72),(.92,.045,.97))
                self.box('213232',(x,s*1.926,2.72),(.78,.035,.82))
                for dx in [-.39,-.13,.13,.39]:
                    self.box(OAK,(x+dx,s*1.961,2.72),(.042,.05,.86))
                for h in [2.32,2.72,3.12]:
                    self.box(OAK,(x,s*1.965,h),(.85,.042,.05))
            for h in [1.85,2.13,3.3,3.53]:
                self.box(GOLD if h in [2.13,3.3] else RED,(-5.03,1.96*s,h),
                         (3.58,.102,.07))
            self.box('31251e',(-3.297,.45*s,2.55),(.06,.83,1.55))
            for j in range(5):
                self.box(TEAK,(-3.24,s*(.13+.16*j),2.55),(.075,.142,1.45),'wood')
            self.box(GOLD,(-3.20,s*.16,2.56),(.08,.08,.12))
            for j in range(3):
                self.box(OAK,(-2.76-j*.14,s*.44,1.19+.19*j),(.29,.88,.135),'wood')
            for j in range(6):
                self.box(OAK,(-6.96,s*(.19+.305*j),2.65),(.27,.084,1.76))
            # Lentera kertas
            for x in [-6.76,-3.19]:
                y = 2.06*s
                self.pole(DARK,(x,y,3.35),(x,y,3.72),.019)
                self.lathe('d8471d',(x,y,3.10),[(-.26,.095),(-.17,.185),(0,.215),
                           (.17,.185),(.26,.095)],12)
                for h in [2.84,3.36]:
                    self.pole(GOLD,(x,y,h-.032),(x,y,h+.032),.111)
                self.pole(RED,(x,y,2.66),(x,y,2.84),.033)
        def roof(u,v):
            a,b = 2*u-1,2*v-1
            return (-5.04+2.16*a,2.32*b,3.63+.46*(1-abs(b))**2+.31*a**4*(.45+.55*b*b))
        self.patch('wood','a73926',16,16,roof,lambda u,v:(u*1.2,v*3.6))
        for j in range(17):
            self.tube('c45433',path(lambda v:roof(j/16,v),12),.034)
        for v in [0,.5,1]:
            self.tube(RED,path(lambda u:roof(u,v),20),.097)
            self.tube('e89c55',path(lambda u:vec(roof(u,v))+(0,0,.085),20),.024)
        for u in [0,1]:
            self.tube(RED,path(lambda v:roof(u,v),16),.087)
        for s in [-1,1]:
            self.rope((-6.78,s*1.83,1.85),(-6.83,s*1.89,3.55),.08)
            self.box(RED,(-6.91,s*1.018,3.38),(.15,2.05,.14))
            self.box(RED,(-6.91,s*1.018,1.95),(.15,2.05,.14))

    def details(self):
        for s in [-1,1]:
            x = -1.74 if self.junk else -.88
            cargo(self,self.deck,x,s*1.06,'peti',.9)
            cargo(self,self.deck,x,s*1.06,'peti' if s>0 else 'karung',.73,.67)
            cargo(self,self.deck,x+.88,s*1.4,'tong',.89)
            cargo(self,self.deck,2.04,s*1.24,'karung',.89)
            cargo(self,self.deck,2.68,s*1.23,'karung',.84)
            if self.junk:
                cargo(self,self.deck,-.28,s*1.32,'karung',.95)
                cargo(self,self.deck,3.48,s*1.24,'peti',.78)
        x=3.03
        h=self.deck(x)
        self.box(DARK,(x,0,h+.091),(1.64,1.35,.245))
        for j in range(10):
            self.box('b48751',(x-.73+j*.162,0,h+.235),(.137,1.28,.072))
        for s in [-1,1]:
            self.box(TEAK,(x,.64*s,h+.249),(1.68,.094,.093))
        cargo(self,self.deck,4.12,-.74,'tali')
        cargo(self,self.deck,4.16,.77,'tong',.74)
        cargo(self,self.deck,5.72,0,'tali',.73)
        # Palang penambat dan gulungan tambang.
        fx = self.end-1.26
        for s in [-1,1]:
            self.box(TEAK,(fx,s*.54,self.deck(fx)+.353),(.17,.17,.73))
        self.pole(OAK,(fx,-.91,self.deck(fx)+.58),(fx,.91,self.deck(fx)+.58),.11,.11,10)
        for j in range(8):
            y = (j-3.5)*.066
            self.pole(ROPE,(fx,y,self.deck(fx)+.58),(fx,y+.059,self.deck(fx)+.58),.154)

    def mast(self,x,top,main):
        h = self.deck(x)
        r = .157 if main else .12
        self.pole(TEAK,(x,0,h-.02),(x,0,top),r,.62*r,10)
        self.lathe(DARK,(x,0,h-.01),[(0,.325),(.17,.325),(.19,.24),(.48,.22)],10)
        for a in [h+.43,h+1.05,top-.72,top-.39,top-.08]:
            self.pole(OAK if a<top-.5 else GOLD,(x,0,a),(x,0,a+.092),
                      r*(1.46 if a<h+.6 else 1.15 if a<h+2 else .85),n=10)
        self.lathe(GOLD,(x,0,top),[(0,.07),(.06,.122),(.16,.088),(.22,.002)],9)
        for s in [-1,1]:
            for dx in [-1.36,.61]:
                xx=x+dx
                q = (xx,s*(self.width(xx)-.11),self.rail(xx)+.02)
                p = (x,s*.09,top-.48 if s<0 else (2.29 if self.junk else 3.26))
                self.rope(q,p,.13,.021,'775035')
                self.pole(TEAK,q,lerp(q,p,.067),.044)
            if main and s<0:
                def end(a,t):
                    xx=x+a
                    return lerp((xx,s*(self.width(xx)-.11),self.rail(xx)+.02),
                                (x,s*.09,top-.48),t)-(0,0,.52*t*(1-t))
                for t in np.linspace(.093,.68,14):
                    self.pole('826342',end(-1.36,t),end(.61,t),.016,n=4)
        if main:
            def pennant(u,v):
                return (x-1.88*u,.035+.21*sin(u*8)*u,top-.24-.59*v*(1-.76*u)-.11*u+.12*sin(u*5)*u)
            self.patch('cloth',RED if not self.junk else 'edb23c',12,2,pennant)
            self.tube(GOLD if not self.junk else RED,path(lambda u:pennant(u,.91),12),.024)
            if self.junk:
                # Ikat tali di atas bubungan agar teritis tetap bebas.
                tie = (-7.32,0,4.61)
                self.pole(TEAK,(-7.2,0,2.51),tie,.088,.07)
                self.pole(GOLD,(-7.32,0,4.53),(-7.32,0,4.68),.094)
            else:
                tie = (-self.end*1.029,0,self.rail(-self.end)+.29)
            self.rope((x,0,top-.61),tie,.19,.025)
            self.rope((x,0,top-.49),(5,0,8.11 if self.junk else 9.14),.089,.022)
        else:
            self.rope((x,0,top-.32), (7.20,0,2.42) if self.junk else (10.89,0,2.88),.11,.022)

    def sail(self,main):
        # Empat sudut layar: kaki belakang, kaki depan, puncak belakang dan depan.
        if self.junk:
            corners = ((-2.65,3.78),(2.82,2.72),(-1.69,10.11),(2.35,11.51)) if main else (
                      (3.19,2.52),(6.68,2.68),(3.74,7.24),(6.03,8.24))
            bands = 8 if main else 6
            color = 'c56b36' if main else 'd1874e'
            spar = '65351d'
        else:
            corners = ((-3.75,3.54),(3.45,5.05),(-3.04,8.86),(3.58,11.94)) if main else (
                      (3.81,3.37),(8.30,4.44),(3.94,7.0),(7.57,8.84))
            bands = 6 if main else 4
            color = 'ffefc8'
            spar = TEAK
        a,b,c,d = map(vec,corners)
        def surf(u,v):
            x,z = lerp(lerp(a,b,u),lerp(c,d,u),v)
            if self.junk:
                x -= .39*sin(pi*v)*(1-u)
                z += .24*sin(pi*u)*v
                y = .27+.14*u+.31*sin(pi*u)+.128*sin(pi*bands*v)**2*(.23+.77*sin(pi*u))
            else:
                x -= .13*sin(pi*v)
                z -= .17*sin(pi*u)
                y = .225+.33*u+(.77 if main else .53)*sin(pi*u)*(.26+.74*sin(pi*v))
                y += .024*sin(12*pi*u)*sin(pi*v)
            return vec((x,y,z))

        self.patch('cloth',color,20,bands*4,surf,lambda u,v:(u*2.7,v*2.58),
                   light=lambda u,v:.75+.21*sin(pi*u)+.039*sin(pi*v*bands*2))
        for u in [0,1]:
            self.tube('874429' if self.junk else 'b09165',path(lambda v:surf(u,v),bands*2),.034)
        if self.junk:
            # Layar jung berbilah dengan tali pengendali di tepi belakang.
            for j in range(bands+1):
                v=j/bands
                full=j in (0,bands)
                self.tube(spar,path(lambda t:surf(t*1.065-.034,v),13),.076 if full else .046,6)
                for u in [-.021,1.018]:
                    self.pole(OAK,surf(u-.012,v),surf(u+.012,v),.084 if full else .053)
                if j%2==0:
                    gathering=(-3.21,-1.13,5.41) if main else (2.91,-.16,3.09)
                    self.rope(surf(-.013,v),gathering,.135,.017,'8b6642')
            self.rope(gathering,(-2.19,-2.38,self.rail(-2.19)+.19) if main else (2.5,-1.94,1.46),.06,.022)
        else:
            for u in np.linspace(0,1,bands+1)[1:-1]:
                self.tube('c5ac82',path(lambda v:surf(u,v),12),.012,4)
            for v in [0,1]:
                self.tube(spar,path(lambda t:surf(t*1.086-.043,v),16),.066,7)
                for u in [.01,.5,.99]:
                    self.pole(ROPE,surf(u-.016,v),surf(u+.016,v),.075)
            self.rope(surf(0,0),(-6.55,0,3.04) if main else (2.46,2.02,1.22),.06,.022)
            self.rope(surf(1,0),(4.46,1.62,1.35) if main else (10.23,0,2.55),.15,.019)
        mx = (.72 if self.junk else .85) if main else 5
        height = (12.14 if self.junk else 12.65) if main else (8.56 if self.junk else 9.33)
        self.mast(mx,height,main)
        for u in [.17,.81]:
            self.rope((mx,0,height-.46),surf(u,1),.08,.019)
        self.rope(surf(.5,0),(mx,0,self.deck(mx)+.445),.093,.021)

    def build(self):
        self.hull()
        self.cabin() if self.junk else self.kajang()
        self.details()
        self.sail(True)
        self.sail(False)
        return self.groups

# Kedua manifest menggunakan satu berkas geometri bersama.
BUFFER = 'kapal-layar.bin'
CANVAS = 'tex/layar.png'
TYPES = ('Perahu_Melayu','Tongkang_Tionghoa')
SCALE = 14.0


def canvas_tile():
    """Ubin kain tak berarah. Pangkat dua agar dapat diulang di WebGL."""
    n = 256
    rng = np.random.default_rng(219)
    y,x = np.indices((n,n))*tau/n
    tone = 229+6*np.sin(3*x)*np.cos(2*y)+3*np.sin(16*x+np.sin(3*y))
    tone += 4*np.sin(92*y)+4*np.cos(97*x)+rng.normal(0,6,(n,n))
    tone += rng.normal(0,3,(n,1))+rng.normal(0,3,(1,n))
    pix = np.clip(tone,0,255).astype('u1')
    def block(k,data):
        return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data))
    lines=b''.join(b'\0'+row.tobytes() for row in pix)
    return (b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>2I5B',n,n,8,0,0,0,0))
            +block(b'IDAT',zlib.compress(lines,9))+block(b'IEND',b''))


def encode():
    binary = bytearray()
    views, accessors, meshes = [], [], []

    def view(array,target,stride=None):
        while len(binary)%4:
            binary.append(0)
        obj = dict(byteOffset=len(binary),byteLength=array.nbytes,target=target)
        if stride:
            obj['byteStride'] = stride
        views.append(obj)
        binary.extend(array.tobytes())
        return len(views)-1

    def accessor(v,off,typ,ct,n,**options):
        accessors.append(dict(bufferView=v,byteOffset=off,type=typ,componentType=ct,
                              count=n,**options))
        return len(accessors)-1

    for kind in TYPES:
        groups = Boat(kind==TYPES[1]).build()
        parts = []
        total = 0
        for mat,(verts,uv,colors,faces) in groups.items():
            # Ubah sumbu atas Z ke Y. Hitung normal setelah kuantisasi.
            xyz = vec(verts)[:,[0,2,1]]*[1,1,-1]
            assert np.isfinite(xyz).all() and np.max(abs(xyz))<SCALE
            q = np.rint(xyz*(32767/SCALE)).astype('<i2')
            indices = np.array(faces)
            a,b,c = q.astype(float)[indices].transpose(1,0,2)
            N = np.cross(b-a,c-a)
            valid = np.linalg.norm(N,axis=1)>0
            N,indices = N[valid],indices[valid]
            N /= np.linalg.norm(N,axis=1)[:,None]
            normal = np.zeros_like(xyz)
            for col in indices.T:
                np.add.at(normal,col,N)
            normal[np.linalg.norm(normal,axis=1)<1e-6] = [0,1,0]
            normal /= np.linalg.norm(normal,axis=1)[:,None]
            n = len(verts)
            assert n<65536
            stride = 16 if mat=='trim' else 24
            packed = np.zeros((n,stride),dtype='u1')
            packed[:,:6] = np.ascontiguousarray(q).view('u1').reshape(n,6)
            packed[:,8:11] = np.rint(normal*127).astype('i1').view('u1')
            packed[:,12:15] = np.clip(np.round(colors),0,255)
            packed[:,15] = 255
            if mat!='trim':
                packed[:,16:] = np.array(uv,dtype='<f4').view('u1').reshape(n,8)
            v = view(packed,34962,stride)
            attrs = dict(POSITION=accessor(v,0,'VEC3',5122,n,normalized=True,
                                           min=q.min(0).tolist(),max=q.max(0).tolist()),
                         NORMAL=accessor(v,8,'VEC3',5120,n,normalized=True),
                         COLOR_0=accessor(v,12,'VEC4',5121,n,normalized=True))
            if mat!='trim':
                attrs['TEXCOORD_0'] = accessor(v,16,'VEC2',5126,n)
            iv = view(indices.astype('<u2'),34963)
            parts.append(dict(material=mat,attributes=attrs,
                              indices=accessor(iv,0,'SCALAR',5123,indices.size)))
            total += len(indices)
        print(kind, total, 'triangles,',len(parts),'primitives')
        meshes.append(dict(name=kind,primitives=parts))
    return binary,views,accessors,meshes


def filter_gallery(doc, source):
    """Pertahankan indeks kapal api, sampan dan air dalam buffer asli.

    Optimasi mengelompokkan bahan yang sama. Segitiga setiap kapal tetap
    berurutan sesuai urutan pembuatan. Hentikan bila tata letaknya berbeda.
    """
    def read_access(i,width,dtype):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        assert v['buffer']==0
        offset = a.get('byteOffset',0)+v.get('byteOffset',0)
        return np.ndarray((a['count'],width), dtype=dtype, buffer=source,
                          offset=offset, strides=(v.get('byteStride',width*2),2))

    root = next(n for n in doc['nodes'] if n['name']=='Kapal_Dagang_Root')
    kept = []
    for child in root['children']:
        node = doc['nodes'][child]
        if node['name'] in TYPES:
            continue
        if node['name']=='KD_water':
            kept.append(child)
            continue
        mesh = doc['meshes'][node['mesh']]
        assert len(mesh['primitives'])==1
        prim = mesh['primitives'][0]
        ai = prim['attributes']['POSITION']
        assert doc['accessors'][ai]['componentType']==5122
        pos = read_access(ai,3,'<i2')/32767*node['scale']+node['translation']
        # Perahu berada di z=0, tongkang di z=-12, sampan di -6 dan +5.
        z = pos[:,2]
        keep = (abs(z)>3) & (abs(z+12)>3)
        ia = prim['indices']
        assert doc['accessors'][ia]['componentType']==5123
        tri = keep[read_access(ia,1,'<u2').reshape(-1,3)]
        assert np.all(tri==tri[:,:1])
        selected = np.flatnonzero(tri[:,0])
        if not len(selected):
            continue
        if len(selected)!=len(tri):
            if selected[-1]-selected[0]+1!=len(selected):
                raise ValueError('Indeks kapal tidak berurutan: '+node['name'])
            a = doc['accessors'][ia].copy()
            a['count'] = 3*len(selected)
            a['byteOffset'] = a.get('byteOffset',0)+int(selected[0])*6
            prim['indices'] = len(doc['accessors'])
            doc['accessors'].append(a)
        kept.append(child)
    root['children'] = kept
    return [(root,0,[0,0,0]),(root,1,[-2,0,-12])]


def filter_area(doc):
    targets = []
    for node in doc['nodes']:
        if not node['name'].startswith('Kapal_') or not node.get('children'):
            continue
        names = {doc['nodes'][i]['name'] for i in node['children']}
        if TYPES[0] in names or any(n.endswith('_sail') for n in names):
            model = 0
        elif TYPES[1] in names or any(n.endswith('_sail_brown') for n in names):
            model = 1
        else:
            continue
        node['children'] = []
        targets.append((node,model,[0,0,0]))
    if {t[1] for t in targets} != {0,1}:
        raise ValueError('Perahu atau tongkang tidak ditemukan di kawasan')
    return targets


def compact(doc):
    """Buang entri yang tak dirujuk tanpa memindah byte di berkas biner asli."""
    def remap(key, refs):
        refs = list(refs)
        keep = sorted({o[k] for o,k in refs})
        mapping = {old:i for i,old in enumerate(keep)}
        doc[key] = [doc[key][i] for i in keep]
        for o,k in refs:
            o[k] = mapping[o[k]]

    assert not doc.get('animations') and not doc.get('skins')
    children = [scene['nodes'] for scene in doc['scenes']]
    children += [n['children'] for n in doc['nodes'] if n.get('children')]
    remap('nodes', ((ls,k) for ls in children for k in range(len(ls))))
    remap('meshes',((n,'mesh') for n in doc['nodes'] if 'mesh' in n))
    primitives = [p for mesh in doc['meshes'] for p in mesh['primitives']]
    remap('accessors',[(p,'indices') for p in primitives]+[
        (p['attributes'],key) for p in primitives for key in p['attributes']])
    remap('bufferViews',((a,'bufferView') for a in doc['accessors']))
    remap('buffers',((v,'buffer') for v in doc['bufferViews']))
    remap('materials',((p,'material') for p in primitives))
    # Bahan tambahan selalu berada di akhir daftar tekstur.
    if doc['images'][-1]['uri']==CANVAS:
        assert doc['textures'][-1]['source']==len(doc['images'])-1
        doc['textures'].pop()
        doc['images'].pop()


def install(doc, targets, payload):
    compact(doc)
    binary,views,accessors,meshes = payload
    bi,vi,ai,mi = (len(doc[k]) for k in ('buffers','bufferViews','accessors','meshes'))
    doc['buffers'].append(dict(uri=BUFFER,byteLength=len(binary)))
    doc['bufferViews'].extend(dict(v,buffer=bi) for v in views)
    doc['accessors'].extend(dict(a,bufferView=a['bufferView']+vi) for a in accessors)
    doc['textures'].append(dict(source=len(doc['images']),sampler=0))
    doc['images'].append(dict(uri=CANVAS,mimeType='image/png',name='Kanvas'))

    def texture(uri):
        return next(i for i,t in enumerate(doc['textures']) if
                    doc['images'][t['source']]['uri']==uri)

    materials = {}
    for key,uri,rough in [('wood','tex/planks.jpg',.76),('trim',None,.63),
                          ('cloth',CANVAS,.92),('mat','tex/thatch.jpg',.91)]:
        pbr = dict(roughnessFactor=rough,metallicFactor=0)
        mat = dict(name='M_Kapal_'+key,doubleSided=True,pbrMetallicRoughness=pbr)
        if uri:
            pbr['baseColorTexture'] = dict(index=texture(uri))
        if key in ('wood','mat'):
            mat['normalTexture'] = dict(index=texture(uri.replace('.jpg','_n.jpg')),scale=.48)
        materials[key] = len(doc['materials'])
        doc['materials'].append(mat)
    for mesh in meshes:
        parts = []
        for p in mesh['primitives']:
            attrs = {k:a+ai for k,a in p['attributes'].items()}
            parts.append(dict(attributes=attrs,indices=ai+p['indices'],material=materials[p['material']]))
        doc['meshes'].append(dict(name=mesh['name'],primitives=parts))
    for root,kind,translation in targets:
        root['children'].append(len(doc['nodes']))
        doc['nodes'].append(dict(name=TYPES[kind],mesh=mi+kind,translation=translation,scale=[SCALE]*3))
    assert 'KHR_mesh_quantization' in doc['extensionsRequired']


def main(base):
    payload = encode()
    files = {}
    for name in ('kapal-dagang.gltf','env-base.gltf'):
        file = base/name
        doc = json.loads(file.read_text(encoding='utf-8'))
        targets = (filter_gallery(doc,(base/'kapal-dagang.bin').read_bytes())
                   if name=='kapal-dagang.gltf' else filter_area(doc))
        install(doc,targets,payload)
        files[file] = json.dumps(doc,separators=(',',':'),ensure_ascii=False,allow_nan=False)
    (base/BUFFER).write_bytes(payload[0])
    (base/CANVAS).write_bytes(canvas_tile())
    for file,result in files.items():
        file.write_bytes(result.encode('utf-8'))


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else
         Path(__file__).resolve().parents[2]/'public/model3d')
