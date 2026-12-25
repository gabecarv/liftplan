#!/usr/bin/env python3
"""Draws LiftPlan's cut-paper animations and writes them into index.html.

Each scene is a small tree of flat shapes. Moving groups are sampled over one loop and written as CSS keyframes
(transform and opacity only), so the pictures need no script and stop under Reduce Motion.
Run from the repo root:  python3 tools/cut_paper_art.py          (rewrites the ART blocks in index.html)
                         python3 tools/cut_paper_art.py --preview out.html
"""
import math, re, sys, json
# ---------------- palette
COL=dict(ink='#1d2350',skin='#8d5637',hair='#231a2e',shirt='#ffffff',shorts='#1d2350',shoe='#ffffff',metal='#1d2350',
         red='#e8472f',navy='#1d2350',paper='#ffffff',faint='#c9d3ee',sun='#ffbf2e',soft='rgba(255,255,255,.55)',
         ground='rgba(29,35,80,.16)',shade='rgba(29,35,80,.2)')
FIG=dict(w=13.5,head=9.5,tw=19)
# ---------------- scene tree
class G:
    def __init__(s,kids,f=None,at=(0,0),kind=None): s.k=kids; s.f=f; s.at=at; s.kind=kind
class S:
    def __init__(s,t,c,**k): s.t=t; s.c=c; s.__dict__.update(k)
def R(c,x,y,w,h,r=0): return S('r',c,x=x,y=y,w=w,h=h,r=r)
def C(c,x,y,r): return S('c',c,x=x,y=y,r=r)
def P(c,pts): return S('p',c,pts=pts)
def L(c,pts,w): return S('l',c,pts=pts,w=w)
def ring(c,x,y,r,w): return S('ring',c,x=x,y=y,r=r,w=w)
def limb(c,n,w): return S('b',c,n=n,w=w)
def ground(y,W,H): return S('ground','ground',x=0,y=y,w=W,h=H-y)
def ez(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def rep(t,a=.08,b=.42,c=.56,d=.94): return ez((t-a)/(b-a)) if t<c else 1-ez((t-c)/(d-c))
def ang(vx,vy): return math.degrees(math.atan2(-vx,vy))
def ik(sx,sy,hx,hy,a,b,side):
    dx,dy=hx-sx,hy-sy; d0=math.hypot(dx,dy) or 1; d=min(d0,a+b-.01)
    p=(a*a-b*b+d*d)/(2*d); q=math.sqrt(max(0,a*a-p*p)); ux,uy=dx/d0,dy/d0
    return sx+ux*p-uy*q*side, sy+uy*p+ux*q*side
def chain(root,tip,a,b,side,upper,lower):
    "Two-bone limb from root(t) to tip(t). upper/lower are shape lists drawn along +y from each joint."
    def A1(t):
        s,h=root(t),tip(t); e=ik(*s,*h,a,b,side); return (s[0],s[1],ang(e[0]-s[0],e[1]-s[1]))
    def A2(t):
        s,h=root(t),tip(t); e=ik(*s,*h,a,b,side); return (0,a,ang(h[0]-e[0],h[1]-e[1])-A1(t)[2])
    return G(upper+[G(lower,A2)],A1)
def arm(root,tip,a,b,side,sleeve='shirt',fist=True):
    w=FIG['w']
    return chain(root,tip,a,b,side,[limb('skin',a,w*.92),limb(sleeve,a*.45,w*1.12)],[limb('skin',b,w*.86)]+([C('skin',0,b,w*.62)] if fist else []))
def st(x=0,y=0): return lambda t:(x,y)
def head(back=False):
    h=FIG['head']; y=-12-h
    return [C('skin',0,y,h)]+([C('hair',0,y-1,h*1.03)] if back else [S('hairf','hair',x=0,y=y,r=h*1.04)])
def torso():
    tw=FIG['tw']
    return [R('skin',-4.5,-14,9,14,3),P('shirt',[(-tw,-5),(tw,-5),(tw+1,2),(12.5,45),(-12.5,45),(-tw-1,2)]),R('shorts',-13,39,26,10,4)]
def legs(n=54,spread=17):
    w=FIG['w']; k=[]
    for s in(-1,1):
        x0,x1=s*8.5,s*spread; a=ang(x1-x0,n); m=math.hypot(x1-x0,n)
        k+=[G([limb('skin',m,w*1.08),limb('shorts',m*.42,w*1.5)],None,(x0,42,a)),R('shoe',x1-(6 if s>0 else 11),40+n,17,8,3)]
    return k
def body(back=False,n=54,spread=17): return G(legs(n,spread)+torso()+head(back),kind='fig')
def barbell(n):
    return G([R('metal',-n,-2.2,2*n,4.4,2)]+[x for s in(-1,1) for x in(R('red',s*(n-20)-5,-27,10,54,3.5),R('navy',s*(n-9)-4,-19,8,38,3))],kind='obj')
def pop(a,z=.93,d=.07):
    def f(t):
        if t<a or t>z: return (0,0,0,.01,.01,0)
        x=(t-a)/d; s=1 if x>=1 else (1.25*x/.7 if x<.7 else 1.25-.25*(x-.7)/.3)
        return (0,0,0,max(.01,s),max(.01,s),1)
    return f
def at(x,y,f): return lambda t:(x,y)+tuple(f(t)[2:])
def fade(z=.94,e=.99): return lambda t:(0,0,0,1,1,1 if t<z else max(0,1-(t-z)/(e-z)))
# ---------------- lifts
def press(W=350,H=196,s=.86):
    Y=lambda t:-2-rep(t)*52
    arms=G([arm(st(sd*(FIG['tw']-1),0),(lambda sd:(lambda t:(sd*28,Y(t))))(sd),27,27,sd) for sd in(-1,1)],kind='fig')
    gy=H-17
    return W,H,[ground(gy,W,H),G([body(),G([barbell(108)],lambda t:(0,Y(t),0)),arms],None,(W/2,gy-100*s,0,s))],3.2
def pullup(W=165,H=120,s=1):
    top=25; Y=lambda t:55-rep(t)*22
    arms=G([arm(st(sd*(FIG['tw']-1),0),(lambda sd:(lambda t:(sd*27,(top-Y(t))/.72)))(sd),22,22,sd) for sd in(-1,1)],kind='fig')
    man=G([arms,body(True,36,13)],lambda t:(82.5,Y(t),0,.72))
    rack=G([R('metal',22,21,121,5,2),R('metal',22,21,6,93,2),R('metal',137,21,6,93,2)],kind='obj')
    return W,H,[ground(H-8*s,W,H),G([rack,man],None,((W-165*s)/2,H-120*s,0,s))],2.8
def squat(W=350,H=196,s=.86):
    D=lambda t:rep(t)*25; w=FIG['w']
    leg=lambda sd:chain(lambda t:(sd*8.5,42+D(t)),st(sd*21,95),28,28,-sd,[limb('skin',28,w*1.08),limb('shorts',17,w*1.5)],[limb('skin',28,w)])
    up=G([G([barbell(104)],None,(0,-3)),G(torso()+head(),kind='fig'),
          G([arm(st(sd*(FIG['tw']-1),0),st(sd*27,-3),20,20,-sd) for sd in(-1,1)],kind='fig')],lambda t:(0,D(t),0))
    gy=H-17
    return W,H,[ground(gy,W,H),G([G([leg(-1),leg(1)],kind='fig'),G([R('shoe',-32,94,17,8,3),R('shoe',15,94,17,8,3)],kind='fig'),up],None,(W/2,gy-100*s,0,s))],3.4
def pushup(W=350,H=84):
    toe=(92,69); n=104; w=FIG['w']
    F=lambda t:-(6.5+15.5*(1-rep(t,.06,.4,.5,.92)))
    def sh(t):
        r=math.radians(F(t)); return (toe[0]+n*math.cos(r),toe[1]+n*math.sin(r)+1)
    bod=G([G([limb('skin',52,w*1.05)],None,(0,0,-90)),G([limb('shorts',20,w*1.45)],None,(34,0,-90)),
           R('shirt',52,-9,n-46,17,8),R('skin',n+4,-5,12,8,3),C('skin',n+20,-5,FIG['head']*.95),S('hairs','hair',x=n+20,y=-5,r=FIG['head']),R('shoe',-6,-9,8,15,3)],lambda t:(toe[0],toe[1],F(t)),kind='fig')
    A=chain(st(196,73),sh,21,21,-1,[C('skin',0,0,w*.6)],[limb('skin',21,w*.92),G([limb('shirt',11,w*1.14)],None,(0,21,180))])
    return W,H,[ground(76,W,H),bod,G([A],kind='fig')],2.6
# ---------------- objects
def glyph(i):
    if i==0: return [R('ink',-11,-1.5,22,3,1),R('red',-11,-6,5,12,1.5),R('red',6,-6,5,12,1.5)]
    if i==1: return [ring('ink',0,-4,5,2.6),C('navy',0,2.5,6)]
    return [R('ink',-13,-1.2,26,2.4,1),R('red',-10,-7,4,14,1.5),R('red',6,-7,4,14,1.5),R('navy',-14,-4.5,3,9,1),R('navy',11,-4.5,3,9,1)]
def routines(W=165,H=120):
    k=[G([R('navy',44,14,77,98,8),R('paper',50,24,65,82,3),R('ink',68,8,29,12,4)],kind='obj')]
    for i in range(3):
        y=41+i*24
        k+=[G(glyph(i),None,(68,y,0)),R('faint',84,y-2,12,4,2),G([L('red',[(-5,0),(-1.5,4),(6,-5)],3.4)],at(106,y,pop(.12+i*.2)))]
    return W,H,k,4.2
def kettlebell(c='navy'): return G([ring('ink',0,-17,7,4),C(c,0,-6,11),R(c,-8,0,16,5,2)],kind='obj')
def schedule(W=165,H=120):
    k=[G([R('paper',27,18,111,94,8),R('red',27,18,111,20,8),R('ink',48,11,5,14,2),R('ink',112,11,5,14,2)],kind='obj')]
    cells=[(37+c*19.2,45+r*21) for r in range(3) for c in range(5)]
    k+=[R('faint',x,y,14,15,3) for x,y in cells]
    stops=[5,7,9]
    for sp,a in zip(stops,[.10,.36,.62]):
        x,y=cells[sp]; k.append(G([R('red',-7,-7.5,14,15,3)],at(x+7,y+7.5,pop(a+.08,.95))))
    xs=[cells[sp][0]+7 for sp in stops]; gy=cells[5][1]+8
    def K(t):
        pts=[(-.02,-22),(.17,xs[0]),(.43,xs[1]),(.69,xs[2]),(.95,187)]
        for (a,xa),(b,xb) in zip(pts,pts[1:]):
            if a<=t<=b:
                q=(t-a)/(b-a); hold=.28; u=0 if q<hold else (q-hold)/(1-hold)
                sq=1-(.16*math.sin(math.pi*q/hold) if q<hold else -.07*math.sin(math.pi*u))
                return (xa+(xb-xa)*u,gy-math.sin(math.pi*u)*30,0,2-sq,sq,1)
        return (187,gy,0,1,1,1)
    return W,H,k+[G([kettlebell()],K)],4.4
def stack(W=165,H=120):
    k=[ground(108,W,H)]; n=0
    for c in range(4):
        x=36+c*31
        for j in range(c+1+(c==3)):
            a=.04+n*.052; y=101-j*15.2
            def f(t,a=a,y=y,x=x):
                if t<a or t>.965: return (x,y-70,0,1,1,0)
                q=(t-a)/.075
                if q<1: return (x,y-70*(1-q*q),0,1,1,min(1,q*4))
                sq=.18*max(0,1-(q-1)/.8); return (x,y+sq*6,0,1+sq*.5,1-sq,1)
            k.append(G([G([R('red' if (j+c)%2==0 else 'navy',-12.5,-7,25,13.6,3.5)],kind='obj')],f)); n+=1
    return W,H,k,4.6
def week(W=350,H=196):
    "Seven day columns grow, then a trend line is drawn across their tops."
    base=H-22; hs=[46,70,58,92,80,112,128]; xs=[52+i*41 for i in range(7)]
    k=[ground(base,W,H)]
    for i,(x,h) in enumerate(zip(xs,hs)):
        a=.04+i*.045
        k.append(G([G([R('paper',-13,-h,26,h,4)],kind='obj')],(lambda a,x:(lambda t:(x,base,0,1,max(.02,ez((t-a)/.12)),1)))(a,x)))
    pts=[(x,base-h-16) for x,h in zip(xs,hs)]; t0=.44; dt=.055
    for i,((x0,y0),(x1,y1)) in enumerate(zip(pts,pts[1:])):
        n=math.hypot(x1-x0,y1-y0); r=math.degrees(math.atan2(y1-y0,x1-x0)); a=t0+i*dt
        k.append(G([R('red',-3.5,-3.5,n+7,7,3.5)],(lambda a,x0,y0,r:(lambda t:(x0,y0,r,max(.01,min(1,(t-a)/dt)),1,1 if t>=a else 0)))(a,x0,y0,r)))
    k.append(G([G([C('navy',0,0,10),C('paper',0,0,4)],kind='obj')],at(pts[-1][0],pts[-1][1],pop(t0+6*dt,2))))
    return W,H,[G(k[1:],fade()),k[0]][::-1],5.2
def rack(W=350,H=196):
    "Two shelves of dumbbells that hop in a wave."
    gy=H-17
    k=[ground(gy,W,H),G([R('metal',78,36,8,gy-36,2),R('metal',264,36,8,gy-36,2),R('metal',70,96,210,7,2),R('metal',70,152,210,7,2)],kind='obj')]
    n=0
    for row,y in enumerate((96,152)):
        for i in range(4):
            x=113+i*41.5; c=('red','navy','paper')[(i+row)%3]; a=.06+n*.085
            def f(t,a=a,x=x,y=y):
                u=(t-a)/.16; return (x,y-(math.sin(math.pi*u)*15 if 0<u<1 else 0),0)
            k.append(G([G([R('ink',-12,-16,24,5,2),R(c,-18,-27,10,27,3),R(c,8,-27,10,27,3)],kind='obj')],f)); n+=1
    return W,H,k,4.0
def rest(W=350,H=196):
    "A kettlebell asleep."
    gy=H-17; cx=162
    kb=G([G([ring('ink',0,-88,22,11),C('navy',0,-40,44),R('navy',-34,-14,68,14,5),C('red',0,-40,15)],kind='obj')],lambda t:(cx,gy+1,0,1+.012*math.sin(2*math.pi*t),1+.03*math.sin(2*math.pi*t)))
    zs=[]
    for i in range(3):
        def f(t,i=i):
            u=(t+i/3)%1; return (cx+44+u*52,gy-104-u*62,-8,.55+u*.9,.55+u*.9,math.sin(math.pi*u)**.7)
        zs.append(G([L('paper',[(-6,-7),(6,-7),(-6,7),(6,7)],4)],f))
    return W,H,[ground(gy,W,H),kb]+zs,4.2
# ---------------- small tiles (118 x 112)
def pin(W=118,H=112):
    m=[G([P('paper',[(8,24),(38,16),(70,24),(102,16),(102,66),(70,74),(38,66),(8,74)])],kind='obj'),
       L('faint',[(8,50),(38,42),(70,52),(102,42)],4),L('faint',[(30,18),(44,70)],4),L('faint',[(84,22),(76,72)],4)]
    def rp(t):
        q=(t-.42)/.4
        return (55,56,0,.3+q*1.3,(.3+q*1.3)*.45,max(0,.55*(1-q))) if 0<=q<=1 else (55,56,0,.3,.13,0)
    def pn(t):
        if t<.42: return (55,56-math.sin(math.pi*t/.42)*9,0,1,1,1)
        q=(t-.42)/.2; s=.2*math.sin(math.pi*q) if q<1 else 0
        return (55,56,0,1+s*.6,1-s,1)
    p=G([G([P('navy',[(-13,-23),(13,-23),(0,0)]),C('navy',0,-28,15.5)],kind='obj'),R('paper',-8,-29.5,16,3,1),R('paper',-9,-34,4.5,12,1.5),R('paper',4.5,-34,4.5,12,1.5)],pn)
    return W,H,[G(m+[G([C('red',0,0,20)],rp),p],None,(4,22))],2.6
def split(W=118,H=112):
    "Six day blocks drop into place: push, pull, legs, twice."
    k=[]
    for i in range(6):
        x=31+(i%3)*28; y=40+(i//3)*30
        k.append(G([G([R(('red','navy','paper')[i%3],-11,-11,22,22,4)],kind='obj')],at(x,y,pop(.08+i*.11,.94))))
    return W,H,k,4.0
def inbox(W=118,H=112):
    "A plan sheet drops into a tray."
    def f(t):
        if t<.1: return (59,-20,0,1,1,0)
        q=(t-.1)/.22
        if q<1: return (59,-20+70*q*q,-10*(1-q),1,1,min(1,q*3))
        b=max(0,1-(q-1)/.5); o=1 if t<.92 else max(0,1-(t-.92)/.06)
        return (59,50-math.sin(math.pi*(1-b))*5*b,0,1,1,o)
    sheet=G([G([R('paper',-21,-28,42,54,4)],kind='obj'),R('faint',-14,-18,28,4,2),R('faint',-14,-8,28,4,2),R('faint',-14,2,18,4,2)],f)
    tray=G([P('navy',[(22,62),(40,62),(46,74),(72,74),(78,62),(96,62),(96,92),(22,92)])],kind='obj')
    return W,H,[sheet,tray],3.6
def scan(W=118,H=112):
    "Brackets around a plate, with a scan line passing over it."
    br=[L('ink',p,5) for p in ([(26,40),(26,24),(42,24)],[(76,24),(92,24),(92,40)],[(92,72),(92,88),(76,88)],[(42,88),(26,88),(26,72)])]
    line=G([R('paper',-36,-2.5,72,5,2.5)],lambda t:(59,56+29*math.sin(2*math.pi*t),0))
    return W,H,[G([C('red',59,56,25),C('paper',59,56,8),C('ink',59,56,3)],kind='obj')]+br+[line],2.8
def clock(W=118,H=112):
    "A clock whose hand runs backwards."
    return W,H,[G([C('navy',59,56,36),C('paper',59,56,29)],kind='obj'),R('ink',57,36,4,22,2),
                G([R('red',-2,-25,4,27,2)],lambda t:(59,56,-360*t+90)),C('ink',59,56,4.5)],6.0
SCENES=dict(push=(press,.5),pull=(lambda:pullup(350,196,1.52),.5),legs=(squat,.25),rest=(rest,.2),rack=(rack,0),week=(week,.9),
            quick=(pushup,0),exercises=(pullup,.5),routines=(routines,.8),schedule=(schedule,.75),progress=(stack,.85),
            gyms=(pin,0),split=(split,.8),inbox=(inbox,.6),scan=(scan,.1),history=(clock,0))
# ---------------- SVG writer
def tf(v):
    v=tuple(v); v=v+(0,)*(3-len(v))
    return v[0],v[1],v[2],(v[3] if len(v)>3 else 1),(v[4] if len(v)>4 else (v[3] if len(v)>3 else 1)),(v[5] if len(v)>5 else 1)
n=lambda v:('%.1f'%v).rstrip('0').rstrip('.') if abs(v)>=.05 else '0'
n2=lambda v:('%.2f'%v).rstrip('0').rstrip('.') if abs(v)>=.005 else '0'
unit=lambda v:abs(v[3]-1)<.005 and abs(v[4]-1)<.005
css=lambda v:f'translate({n(v[0])}px,{n(v[1])}px) rotate({n(v[2])}deg)'+('' if unit(v) else f' scale({n2(v[3])},{n2(v[4])})')
attr=lambda v:f'translate({n(v[0])} {n(v[1])}) rotate({n(v[2])})'+('' if unit(v) else f' scale({n2(v[3])} {n2(v[4])})')
def hair(x,y,r,side):
    if side: return [(x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))) for a in range(180,376,15)]
    return [(x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))) for a in range(-188,9,14)]+[(x+r*.55,y-r*.32),(x-r*.35,y-r*.42)]
def shape(x,shadow):
    c=COL['shade'] if shadow else COL[x.c]
    if x.t=='ground': return f'<rect y="{n(x.y)}" width="{n(x.w)}" height="{n(x.h)}" fill="{c}"/>'
    if x.t=='l': return f'<polyline points="{" ".join(f"{n(a)},{n(b)}" for a,b in x.pts)}" fill="none" stroke="{c}" stroke-width="{n(x.w)}" stroke-linecap="round" stroke-linejoin="round"/>'
    if x.t=='ring': return f'<circle cx="{n(x.x)}" cy="{n(x.y)}" r="{n(x.r)}" fill="none" stroke="{c}" stroke-width="{n(x.w)}"/>'
    if x.t=='r': return f'<rect x="{n(x.x)}" y="{n(x.y)}" width="{n(x.w)}" height="{n(x.h)}"'+(f' rx="{n(min(x.r,min(x.w,x.h)/2))}"' if x.r else '')+f' fill="{c}"/>'
    if x.t=='c': return f'<circle cx="{n(x.x)}" cy="{n(x.y)}" r="{n(x.r)}" fill="{c}"/>'
    if x.t=='b': return f'<rect x="{n(-x.w/2)}" y="{n(-x.w/2)}" width="{n(x.w)}" height="{n(x.n+x.w)}" rx="{n(x.w/2)}" fill="{c}"/>'
    pts=x.pts if x.t=='p' else hair(x.x,x.y,x.r,x.t=='hairs')
    return '<polygon points="'+' '.join(f'{n(a)},{n(b)}' for a,b in pts)+f'" fill="{c}"/>'
class Writer:
    N=36
    def __init__(s): s.kf={}
    def anim(s,g,dur):
        V=[tf(g.f(i/s.N if i<s.N else .9999)) for i in range(s.N+1)]
        F=[(css(v),n2(v[5])) for v in V]; op=any(o!='1' for _,o in F); keys=[]
        for i,x in enumerate(F):
            if 0<i<s.N and F[i-1]==x==F[i+1]: continue
            keys.append(f'{n(i*100/s.N)}%{{transform:{x[0]}'+(f';opacity:{x[1]}' if op else '')+'}')
        b=''.join(keys); s.kf.setdefault(b,f'cp{len(s.kf)}')
        return f'animation:{s.kf[b]} {dur}s linear infinite'
    def node(s,x,t0,dur,shadow=None):
        if not isinstance(x,G): return shape(x,shadow)
        if x.f:
            v=tf(x.f(t0)); a=f' class="cpa" transform="{attr(v)}" style="{s.anim(x,dur)}"'+(f' opacity="{n2(v[5])}"' if v[5]!=1 else '')
        else: a=f' transform="{attr(tf(x.at))}"' if any(x.at) else ''
        if x.kind=='obj' and shadow is None:
            inner='<g transform="translate(2.5 3)">'+''.join(s.node(k,t0,dur,True) for k in x.k)+'</g>'+''.join(s.node(k,t0,dur,False) for k in x.k)
        else: inner=''.join(s.node(k,t0,dur,shadow) for k in x.k)
        return f'<g{a}>{inner}</g>' if a else inner
    def scene(s,name):
        fn,t0=SCENES[name]; w,h,k,dur=fn()
        return f'<svg class="cp" viewBox="0 0 {w} {h}" aria-hidden="true">'+''.join(s.node(c,t0,dur) for c in k)+'</svg>'
def build():
    w=Writer(); art={k:w.scene(k) for k in SCENES}
    kf=''.join(f'@keyframes {v}{{{b}}}\n' for b,v in w.kf.items())
    return art,kf
def swap(text,tag,body,a='/*',b='*/'):
    pat=re.compile(re.escape(f'{a}{tag}:BEGIN{b}')+'.*?'+re.escape(f'{a}{tag}:END{b}'),re.S)
    assert pat.search(text),f'{tag} markers missing'
    return pat.sub(lambda m:f'{a}{tag}:BEGIN{b}\n{body}{a}{tag}:END{b}',text,1)
if __name__=='__main__':
    art,kf=build()
    if '--preview' in sys.argv:
        out=sys.argv[sys.argv.index('--preview')+1]
        bg=dict(push='sun',pull='sun',legs='sun',rest='#f7a9bd',rack='#7fc0f2',week='#8fd0a4',quick='sun',exercises='sun',routines='#f7a9bd',schedule='#7fc0f2',progress='#8fd0a4',gyms='#7fc0f2',split='#f7a9bd',inbox='#8fd0a4',scan='sun',history='#f7a9bd')
        open(out,'w').write('<!doctype html><meta charset="utf-8"><style>'+kf+'body{margin:12px;background:#eaf0fd;display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start}svg{display:block;width:100%}div{border-radius:10px;overflow:hidden}</style>'+
            ''.join(f'<div style="width:{int(re.search(r"viewBox=.0 0 (\d+)",v).group(1))}px;background:{COL.get(bg[k],bg[k])}">{v}</div>' for k,v in art.items()))
    else:
        s=open('index.html').read()
        s=swap(s,'CUT-PAPER-ART',kf)
        s=swap(s,'ART','const ART='+json.dumps(art,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';\n')
        open('index.html','w').write(s)
    print({k:len(v) for k,v in art.items()},len(kf))
