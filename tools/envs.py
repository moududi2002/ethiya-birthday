from envlib import *
T=json.load(open(ENV+'tex.json')); pi=np.pi
def base(e):
    m=e.mat
    m('white',(.80,.77,.72),T['plaster'],tile=2); m('cream',(.86,.74,.56),T['plaster'],tile=2); m('tile',(.86,.82,.76),T['tile'],tile=1.2,refl=.14); m('wood',(.75,.7,.66),T['wood'],tile=1.0); m('woodd',(.62,.5,.45),T['woodd'],tile=1.2,refl=.03); m('woodl',(1,.95,.85),T['woodd'],tile=1.0)
    m('sign',(1,1,1),T['sign'],vary=0); m('signE',(1,1,1),T['sign'],emis=1.1); m('gold',(.72,.5,.2)); m('steel',(.55,.57,.6)); m('dark',(.05,.045,.05)); m('wire',(.03,.03,.03),nolm=True); m('pwhite',(.86,.85,.82))
    m('bulbW',(1,.72,.38),emis=5); m('bulbR',(1,.16,.22),emis=5); m('bulbG',(.2,1,.4),emis=4); m('bulbB',(.25,.5,1),emis=5); m('bulbP',(1,.3,.8),emis=5); m('bulbY',(1,.8,.15),emis=5); m('tubeL',(.9,.95,1),emis=9)
    m('leaf',(1,1,1),T['leaf'],alpha=True); m('krishna',(1,1,1),T['krishna'],alpha=True); m('palm',(1,1,1),T['palm'],alpha=True); m('marigold',(1,1,1),T['marigold'],alpha=True); m('rose',(1,1,1),T['rose'],alpha=True); m('bark',(.9,.9,.9),T['bark'],tile=.6)
    m('window',(1,1,1),T['window'],emis=1.6); m('winoff',(.05,.06,.09)); m('brick',(1,1,1),T['brick'],tile=1.0); m('asphalt',(.62,.62,.66),T['asphalt'],tile=2.0); m('paver',(.9,.86,.82),T['paver'],tile=1.2); m('dirt',(1,1,1),T['dirt'],tile=2.5); m('grass',(.95,.95,.95),T['grass'],tile=2); m('tin',(.8,.82,.85),T['tin'],tile=1.0)
    m('clay',(.52,.24,.13)); m('red',(.55,.06,.07)); m('green',(.08,.30,.18)); m('blue',(.08,.22,.48)); m('yellow',(.85,.55,.08)); m('pink',(.80,.28,.42)); m('teal',(.05,.34,.34)); m('orange',(.82,.32,.06)); m('concrete',(.52,.50,.47),T['plaster'],tile=1.5)
    m('stripeR',(1,1,1),T['stripeR'],tile=1.0,two=True); m('stripeB',(1,1,1),T['stripeB'],tile=1.0,two=True); m('stripeY',(1,1,1),T['stripeY'],tile=1.0,two=True); m('fabricR',(.55,.07,.12),T['fabric'],tile=.4); m('fabricT',(.09,.33,.33),T['fabric'],tile=.4); m('fabricC',(.86,.76,.60),T['fabric'],tile=.4); m('floral',(1,1,1),T['floral'],tile=1.0,two=True)
def room(e,x0,x1,z0,z1,h,wall,floor,ceil,openings=()):
    """inward-facing single-sided walls; openings: (side,a0,a1,y0,y1)"""
    e.quad(floor,(x0,0,z1),(x1,0,z1),(x1,0,z0),(x0,0,z0)); e.quad(ceil,(x0,h,z0),(x1,h,z0),(x1,h,z1),(x0,h,z1))
    def wl(side,P,L):
        op=sorted([o[1:] for o in openings if o[0]==side]); cuts=[]; a=0
        for a0,a1,y0,y1 in op:
            if a0>a: cuts.append((a,a0,0,h))
            if y0>0: cuts.append((a0,a1,0,y0))
            if y1<h: cuts.append((a0,a1,y1,h))
            a=a1
        if a<L: cuts.append((a,L,0,h))
        for a0,a1,y0,y1 in cuts: e.quad(wall,P(a0,y0),P(a1,y0),P(a1,y1),P(a0,y1))
    wl('n',lambda a,y:(x0+a,y,z0),x1-x0); wl('s',lambda a,y:(x1-a,y,z1),x1-x0); wl('w',lambda a,y:(x0,y,z1-a),z1-z0); wl('e',lambda a,y:(x1,y,z0+a),z1-z0)
def chair(e,p,ry,mat='woodd',cush='fabricR',solid=True):
    e.push(p,ry)
    for x in(-.2,.2):
        e.box(mat,(x,0,.19),(.04,.44,.04)); e.box(mat,(x,0,-.2),(.04,.95,.04),rx=-.06)
    e.box(mat,(0,.41,0),(.46,.035,.44)); e.box(cush,(0,.44,.01),(.43,.04,.40),bev=.015)
    for y in(.62,.74,.86): e.box(mat,(0,y,-.235-(y-.6)*.06),(.38,.055,.02))
    if solid: e.solid((0,0,0),.4,.4)
    e.pop()
def table(e,p,w,d,h=.75,mat='woodd',top=None,ry=0,cloth=None):
    e.push(p,ry); e.box(top or mat,(0,h-.04,0),(w,.04,d),bev=.012)
    for x in(-w/2+.07,w/2-.07):
        for z in(-d/2+.07,d/2-.07): e.box(mat,(x,0,z),(.06,h-.04,.06))
    if cloth:
        e.box(cloth,(0,h-.25,0),(w+.03,.256,d+.03),skip='d')
    e.solid((0,0,0),w,d); e.pop()
def plant(e,p,k=1,leaf='leaf',pot='clay'):
    e.push(p,k=k); e.lathe(pot,(0,0,0),[(.001,0),(.13,0),(.19,.30),(.21,.30),(.21,.34),(.17,.34),(.16,.28),(.001,.28)],14); R=np.random.default_rng(int(abs(p[0]*31+p[2]*7)))
    for i in range(9): a=i*.8; e.push((np.cos(a)*.10,.55+R.random()*.35,np.sin(a)*.10),a,-.3); e.quad(leaf,(-.28,-.22,0),(.28,-.22,0),(.28,.22,0),(-.28,.22,0),uv=(0,0,1,1)); e.pop()
    e.tube('bark',[(0,.28,0),(.01,.5,0),(0,.8,0)],.018,5); e.solid((0,0,0),.36,.36); e.pop()
def frame(e,id,p,w,h,ry=0): e.push(p,ry); e.box('woodd',(0,-h/2-.03,-.02),(w+.06,h+.06,.03)); e.sign(id,(0,0,.004),w,h); e.pop()
def balloons(e,p,n,seed=0,k=1):
    R=np.random.default_rng(seed); ms=['pink','gold2','bteal','bwhite']
    for i in range(n):
        a=R.random()*6.28; r=R.random()**.5*.30*k; q=np.array(p)+[np.cos(a)*r,R.random()*.55*k,np.sin(a)*r*.6]; rr=.125+.03*R.random(); e.lathe(ms[i%4],q,[(1e-3,-rr*1.25),(rr*.35,-rr*1.02),(rr*.78,-rr*.55),(rr,.02),(rr*.86,rr*.55),(rr*.5,rr*.9),(1e-3,rr)],12)
def garland(e,a,b,n,mat='marigold',sag=.25,s=.11):
    a,b=np.array(a,float),np.array(b,float); R=np.random.default_rng(n)
    for u in np.linspace(0,1,n): p=a+(b-a)*u; p[1]-=sag*4*u*(1-u); e.push(p,R.random()*.8-.4,0,R.random()*6); e.quad(mat,(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0),uv=(0,0,1,1)); e.pop()
def sofa(e,p,ry,w,mat='fabricT'):
    e.push(p,ry); e.box(mat,(0,.12,0),(w,.30,.80),bev=.05); n=int(round((w-.4)/.62)); 
    for i in range(n): x=(i-(n-1)/2)*(w-.42)/n; e.box(mat,(x,.40,.06),((w-.42)/n-.02,.14,.64),bev=.05); e.box('fabricC',(x+.02,.55,-.13),(.36,.34,.13),bev=.05,rx=-.28)
    e.box(mat,(0,.12,-.36),(w,.74,.18),bev=.06)
    for s in(-1,1): e.box(mat,(s*(w/2-.09),.12,0),(.18,.50,.80),bev=.05)
    for x in(-w/2+.1,w/2-.1):
        for z in(-.33,.33): e.box('woodd',(x,0,z),(.06,.13,.06))
    e.solid((0,0,0),w,.86); e.pop()
def fan(e,p):
    e.push(p); e.cyl('pwhite',(0,-.42,0),.018,.42,8); e.lathe('pwhite',(0,-.55,0),[(.001,0),(.10,.01),(.12,.06),(.10,.12),(.001,.14)],16)
    for i in range(3): e.push((0,-.49,0),i*2.094); e.box('pwhite',(.38,0,0),(.56,.008,.13)); e.pop()
    e.pop()
def home():
    e=Env('home'); base(e); m=e.mat; m('wallA',(.80,.62,.46),T['plaster'],tile=2); m('gold2',(.86,.60,.26)); m('bteal',(.10,.42,.42)); m('bwhite',(.92,.88,.84)); m('back',(.72,.36,.40),T['fabric'],tile=.5,two=True); m('sheer',(.95,.88,.80),T['fabric'],tile=.5,two=True); m('nightwall',(.45,.42,.40),T['brick'],tile=1.2); m('glass',(.25,.32,.36)); m('book1',(.5,.12,.12)); m('book2',(.1,.25,.42)); m('book3',(.7,.55,.2)); m('china',(.85,.88,.92))
    X0,X1,Z0,Z1,H=-4,4,-3.2,3.4,3.0
    room(e,X0,X1,Z0,Z1,H,'wallA','tile','white',[('n',5.6,7.2,0,2.25),('e',2.3,4.1,.9,2.2)])
    for a,b in(((X0,Z0),(1.6,Z0)),((3.2,Z0),(X1,Z0))): e.box('woodd',((a[0]+b[0])/2,0,Z0+.012),(b[0]-a[0],.11,.024),skip='db')
    e.box('woodd',(X0+.012,0,.1),(.024,.11,6.6),skip='dl'); e.box('woodd',(X1-.012,0,.1),(.024,.11,6.6),skip='dr')
    e.box('white',(0,H-.09,Z0+.05),(8,.09,.1),skip='u'); e.box('white',(X0+.05,H-.09,.1),(.1,.09,6.6),skip='u'); e.box('white',(X1-.05,H-.09,.1),(.1,.09,6.6),skip='u')
    # door frame + porch outside
    for x in(1.6,3.2): e.box('woodd',(x,0,Z0-.03),(.10,2.3,.20))
    e.box('woodd',(2.4,2.22,Z0-.03),(1.7,.10,.20)); e.box('concrete',(2.4,-.05,Z0-.08),(1.6,.055,.22))
    e.quad('paver',(-1,-.02,Z0),(6,-.02,Z0),(6,-.02,-7.5),(-1,-.02,-7.5)); e.quad('nightwall',(-1,0,-7.2),(6,0,-7.2),(6,2.2,-7.2),(-1,2.2,-7.2)); e.quad('nightwall',(-1,0,Z0-.2),(-1,0,-7.4),(-1,3,-7.4),(-1,3,Z0-.2)); e.quad('nightwall',(6,0,-7.4),(6,0,Z0-.2),(6,3,Z0-.2),(6,3,-7.4))
    e.quad('white',(-1,2.9,-4.9),(6,2.9,-4.9),(6,2.9,Z0-.2),(-1,2.9,Z0-.2)); plant(e,(.7,0,-4.2),1.3); plant(e,(4.3,0,-4.3),1.4); plant(e,(1.0,0,-6.6),1.6,'rose'); plant(e,(3.9,0,-6.7),1.6,'rose'); e.tree((5.2,0,-8.5),5.5,1.8,n=60,seed=3,solid=False); e.tree((-.4,0,-8.6),5,1.7,n=60,seed=4,solid=False,flower='krishna')
    e.ball('bulbW',(2.4,2.62,-4.1),.07); e.light((2.4,2.45,-4.1),55,.12,(1,.72,.42)); e.light((2.4,3.5,-6.6),60,.6,(.45,.6,1))
    garland(e,(1.6,2.32,Z0+.03),(3.2,2.32,Z0+.03),24,sag=.10,s=.09)
    for x in(1.52,3.28): garland(e,(x,2.3,Z0+.05),(x,1.0,Z0+.05),18,sag=0,s=.075)
    # birthday backdrop, left of the door
    e.push((-1.55,0,Z0+.07)); e.cloth('back',(-1.9,2.62,0),3.8,2.6,14,.03)
    e.cloth('sheer',(-1.95,2.66,.05),.62,2.6,5,.03); e.cloth('sheer',(1.33,2.66,.05),.62,2.6,5,.03); e.tube('gold',[(-2,2.66,.03),(0,2.66,.03),(2,2.66,.03)],.014)
    for i in range(12): e.fairy([(-1.25+i*.228,2.60,.075),(-1.25+i*.228,.7+.35*((i*7)%3),.075)],10,0,mats=('bulbW',),r=.010,wire=None)
    for i in range(9):
        x=-1.36+i*.34; y=2.36-.20*(1-((i-4)/4.2)**2); e.push((x,y,.16),0,0,(i-4)*.045); e.quad('sign',(-.135,-.17,0),(.135,-.17,0),(.135,.17,0),(-.135,.17,0),uv=SG[f'flag{i}']); e.pop()
    e.tube('gold',[(-1.36+i*.34,2.54-.20*(1-((i-4)/4.2)**2),.155) for i in range(9)],.006,4); e.pop()
    balloons(e,(-3.45,1.85,-2.8),12,1); balloons(e,(.35,1.95,-2.95),11,2); balloons(e,(-3.55,.15,-2.75),8,3,.8); balloons(e,(3.65,2.35,-2.9),6,5,.7); balloons(e,(3.6,2.3,3.0),7,6,.8); balloons(e,(-3.6,2.3,3.0),7,7,.8)
    for x in(-3.3,.2):
        e.lathe('gold',(x,0,-2.55),[(.001,0),(.14,0),(.12,.03),(.025,.06),(.025,.8),(.10,.86),(.12,1.0),(.10,1.0),(.001,.95)],14)
        for k in range(8): a=k*.8; e.push((x+np.cos(a)*.10,1.10+.08*np.sin(k*2.1),-2.55+np.sin(a)*.10),a,-.35); e.quad('rose',(-.19,-.17,0),(.19,-.17,0),(.19,.17,0),(-.19,.17,0),uv=(0,0,1,1)); e.pop()
        e.solid((x,0,-2.55),.3,.3)
    # cake table (cake itself is a prop) 
    e.push((-1.55,0,-1.25)); e.lathe('sheer',(0,0,0),[(.62+.0,.012),(.60,.4),(.575,.70),(.57,.745),(.001,.75)],40); 
    for i in range(16): a=i/16*6.283; e.push((np.sin(a)*.60,.70,np.cos(a)*.60),a); e.quad('rose',(-.085,-.075,0),(.085,-.075,0),(.085,.075,0),(-.085,.075,0),uv=(0,0,1,1)); e.pop()
    e.solid((0,0,0),1.12,1.12); e.pop()
    # ceiling lights and streamers
    e.box('tubeL',(X0+.05,2.45,.6),(.05,.05,1.1)); e.box('tubeL',(X1-.05,2.45,2.3),(.05,.05,1.1))
    fan(e,(.6,H,.4)); e.light((X0+.35,2.4,.6),45,.3,(.95,.97,1)); e.light((X1-.35,2.4,2.3),40,.3,(.95,.97,1)); e.light((-1.55,2.5,-1.9),55,.25,(1,.72,.48)); e.light((.9,2.6,.8),62,.35,(1,.80,.58)); e.light((2.4,2.5,-2.2),22,.25,(1,.75,.5))
    C=('bulbW','bulbP','bulbW','bulbY'); 
    for a,b in(((X0+.1,2.8,Z0+.1),(.6,2.82,.4)),((X1-.1,2.8,Z0+.1),(.6,2.82,.4)),((X0+.1,2.8,Z1-.1),(.6,2.82,.4)),((X1-.1,2.8,Z1-.1),(.6,2.82,.4))): e.fairy([a,b],26,.28,C,.014)
    # sofa corner, coffee table, rug
    sofa(e,(-3.45,0,.9),pi/2,2.3); sofa(e,(-1.3,0,2.85),pi,2.1); e.push((-1.75,0,.95)); e.quad('sign',(-1.05,.012,1.05),(1.05,.012,1.05),(1.05,.012,-1.05),(-1.05,.012,-1.05),uv=SG['rug']); e.pop()
    table(e,(-2.35,0,1.35),.95,.55,.40); e.lathe('china',(-2.45,.40,1.3),[(.001,0),(.05,0),(.045,.05),(.075,.12),(.06,.16),(.001,.15)],12); e.push((-2.45,.62,1.3)); e.quad('rose',(-.14,-.12,0),(.14,-.12,0),(.14,.12,0),(-.14,.12,0),uv=(0,0,1,1)); e.pop(); e.box('book2',(-2.12,.40,1.45),(.2,.03,.27),ry=.3); e.box('book1',(-2.12,.43,1.45),(.18,.025,.25),ry=.1)
    # showcase (china cabinet)
    e.push((3.72,0,-.55),-pi/2); e.box('woodd',(0,0,0),(1.5,.80,.46),solid=True); e.box('woodd',(0,.8,-.18),(1.5,1.35,.06)); e.box('woodd',(0,2.12,0),(1.56,.06,.48)); 
    for x in(-.73,.73): e.box('woodd',(x,.8,0),(.04,1.32,.42))
    for y in(.80,1.24,1.68): e.box('woodd',(0,y,0),(1.44,.025,.40))
    R=np.random.default_rng(3)
    for y in(.825,1.265,1.705):
        for i in range(7): x=-.6+i*.2; k=R.random(); e.lathe(['china','bteal','gold2'][i%3],(x,y,.02),[(.001,0),(.045,0),(.03,.03),(.06+.02*k,.10+.08*k),(.04,.16+.08*k),(.001,.16+.08*k)],10)
    for x in(-.37,.37): e.box('gold',(x*.2,.45,.235),(.02,.10,.02))
    e.pop()
    # dining corner
    table(e,(2.75,0,2.0),1.25,.85,.75,cloth='sheer'); chair(e,(1.85,0,2.0),pi/2); chair(e,(2.75,0,1.25),0); e.lathe('steel',(2.95,.76,2.1),[(.001,0),(.07,0),(.09,.12),(.05,.2),(.05,.24),(.001,.24)],12); e.lathe('china',(2.5,.76,1.9),[(.001,0),(.1,.01),(.17,.05),(.165,.05),(.001,.015)],16)
    for i,(c) in enumerate(('orange','red','yellow','orange','green')): e.ball(c,(2.5+.07*np.cos(i*1.3),.83,1.9+.07*np.sin(i*1.3)),.042,8)
    # east window with curtains + night outside
    e.push((X1+.02,0,-.0),-pi/2); e.quad('winoff',(-.9,.9,-.2),(.9,.9,-.2),(.9,2.2,-.2),(-.9,2.2,-.2)); 
    for x in np.linspace(-.9,.9,10): e.box('dark',(x,.9,-.06),(.016,1.3,.016))
    for y in(.88,1.54,2.18): e.box('woodd',(0,y,-.04),(1.9,.05,.10))
    e.tube('gold',[(-1.25,2.42,.09),(0,2.42,.09),(1.25,2.42,.09)],.014); e.cloth('floral',(-1.22,2.42,.08),.62,1.85,6,.035); e.cloth('floral',(.60,2.42,.08),.62,1.85,6,.035); e.pop()
    # wall art
    frame(e,'bism',(X0+.03,2.12,.9),1.15,.53,pi/2); frame(e,'photo1',(X0+.03,1.72,2.35),.42,.42,pi/2); frame(e,'photo2',(X0+.03,1.45,-1.35),.44,.44,pi/2); frame(e,'photo3',(X0+.03,2.0,-1.1),.40,.40,pi/2); e.sign('calendar',(1.18,1.62,Z0+.02),.42,.42)
    # bookshelf by the south wall, prayer mats, shoe rack
    e.push((.9,0,3.18),pi); e.box('woodd',(0,0,0),(1.1,1.5,.05)); 
    for x in(-.55,.55): e.box('woodd',(x,0,.14),(.03,1.5,.3))
    for y in(.05,.42,.79,1.16,1.48):
        e.box('woodd',(0,y,.14),(1.1,.025,.3))
        if y<1.4:
            x=-.5
            while x<.48: w=.025+.03*R.random(); h=.2+.1*R.random(); e.box(['book1','book2','book3','teal','cream'][R.integers(5)],(x+w/2,y+.025,.15),(w*.92,h,.2)); x+=w+(.0 if R.random()<.9 else .1)
    e.solid((0,0,.14),1.1,.34); e.pop()
    e.box('woodd',(3.75,0,-2.55),(.4,.42,.8),solid=True); e.box('fabricT',(3.75,.42,-2.5),(.3,.05,.5),bev=.02); e.box('fabricR',(3.75,.47,-2.5),(.29,.05,.48),bev=.02)
    plant(e,(-3.6,0,-1.75),1.05); plant(e,(1.15,0,-2.85),.8,'rose')
    e.meta=dict(bounds=[-3.8,3.8,-3.0,3.2],spawn=[.6,1.2],cam=[X0+.2,X1-.2,Z0+.2,Z1-.12,2.75],probe=[-.2,1.5,-.2])
    return e,dict(res=2048,samples=110,world=(.004,.006,.014),scale=2.4)
def building(e,x,z,w,d,fl,wall,seed,ry=0,sign=None,shutter=False,fh=3.0,roof=True):
    R=np.random.default_rng(seed); e.push((x,0,z),ry); H=fl*fh; e.box(wall,(0,0,-d/2),(w,H,d),skip='db'); 
    for f in range(fl+1): e.box('concrete',(0,f*fh-.08 if f else 0,.03-d/2),(w+.12,.14,d+.1),skip='d' if f else 'du')
    if roof:
        for s in np.arange(-w/2+.2,w/2,.5): e.box('concrete',(s,H+.06,.0),(.10,.55,.10))
        e.box('concrete',(0,H+.6,0),(w+.1,.10,.16))
    for f in range(1 if (sign or shutter) else 0,fl):
        n=max(1,int(w/2.4)); 
        for i in range(n):
            xx=(i-(n-1)/2)*w/n; lit=R.random()<.55; e.quad('window' if lit else 'winoff',(xx-.5,f*fh+.95,.012),(xx+.5,f*fh+.95,.012),(xx+.5,f*fh+2.15,.012),(xx-.5,f*fh+2.15,.012),uv=(0,0,1,1) if lit else None); e.box('concrete',(xx,f*fh+2.17,.12),(1.3,.07,.28)); e.box('concrete',(xx,f*fh+.86,.05),(1.15,.07,.12))
            if f>0 and R.random()<.4:
                e.box('concrete',(xx,f*fh-.02,.45),(1.7,.10,.95)); 
                for s in np.linspace(-.8,.8,9): e.box('dark',(xx+s,f*fh+.08,.88),(.02,.8,.02))
                e.box('dark',(xx,f*fh+.86,.88),(1.68,.04,.04)); 
                if R.random()<.7: e.box(['pink','teal','yellow','blue'][R.integers(4)],(xx-.3,f*fh+.38,.92),(.45,.52,.015))
    e.solid((0,0,-d/2),w,d); e.pop()
def lamp(e,p,ry=0,en=170,h=5.0,arm=1.1):
    e.push(p,ry); e.cyl('steel',(0,0,0),.06,h,8,.04); e.tube('steel',[(0,h-.1,0),(0,h+.12,arm*.4),(0,h+.16,arm)],.03,6); e.box('dark',(0,h+.10,arm),(.20,.07,.42)); e.box('bulbW',(0,h+.07,arm),(.15,.03,.34)); e.light((0,h-.12,arm),en,.16,(1,.66,.34)); e.solid((0,0,0),.2,.2); e.pop()
def pole(e,p): e.push(p); e.cyl('concrete',(0,0,0),.13,7.2,8,.09); e.box('woodd',(0,6.5,0),(.08,.08,1.6)); e.box('woodd',(0,6.0,0),(.08,.08,1.2)); e.lathe('steel',(.28,5.2,0),[(.001,0),(.18,0),(.18,.5),(.001,.55)],10); e.solid((0,0,0),.3,.3); e.pop()
def rickshaw(e,p,ry=0):
    e.push(p,ry); w=.34
    for x,z in((-.48,-.55),(.48,-.55),(0,1.15)):
        an=np.linspace(0,2*pi,19); e.tube('dark',[(x,w+np.sin(a)*w,z+np.cos(a)*w) for a in an],.022,5)
        for k in range(8): a=k/8*2*pi; e.tube('steel',[(x,w,z),(x,w+np.sin(a)*w,z+np.cos(a)*w)],.004,3)
    e.tube('red',[(0,w,1.15),(0,.95,.98),(0,1.02,.92)],.022); e.tube('red',[(0,.85,1.0),(0,.55,.45),(0,.45,-.1)],.022); e.tube('red',[(0,.80,.55),(0,.45,.45)],.02); e.tube('steel',[(-.26,1.04,.85),(0,1.02,.95),(.26,1.04,.85)],.014); e.box('dark',(0,.82,.52),(.16,.06,.26),bev=.02)
    e.box('blue',(0,.42,-.45),(.86,.10,.72)); e.box('fabricR',(0,.62,-.40),(.84,.14,.44),bev=.04); e.box('fabricR',(0,.74,-.68),(.84,.46,.10),bev=.04); e.box('yellow',(0,.52,-.40),(.80,.12,.40)); e.sign('rick',(0,.62,-.83),.84,.42,pi); e.sign('rick',(-.435,.66,-.45),.62,.30,-pi/2); e.sign('rick',(.435,.66,-.45),.62,.30,pi/2)
    P=[(-.70,1.05),(-.78,1.45),(-.62,1.78),(-.25,1.92),(.12,1.86)]
    for (z0,y0),(z1,y1) in zip(P[:-1],P[1:]): e.quad('teal2',(.43,y0,z0),(-.43,y0,z0),(-.43,y1,z1),(.43,y1,z1)); e.quad('yellow2',(-.43,y0,z0),(.43,y0,z0),(.43,y1-.01,z1),(-.43,y1-.01,z1))
    e.ball('bulbW',(0,.92,1.12),.035,8); e.solid((0,0,.15),1.0,2.0,0); e.pop()
def ext(e): m=e.mat; m('teal2',(.05,.36,.36),two=True); m('yellow2',(.7,.45,.1),two=True); m('pastelP',(.70,.44,.42),T['plaster'],tile=2.5); m('pastelG',(.42,.55,.44),T['plaster'],tile=2.5); m('pastelB',(.40,.50,.62),T['plaster'],tile=2.5); m('pastelY',(.78,.62,.36),T['plaster'],tile=2.5); m('gateG',(.10,.22,.18))
def wires(e,ps):
    for a,b in zip(ps[:-1],ps[1:]):
        for o in(-.7,-.3,.3,.7):
            u=np.linspace(0,1,9)[:,None]; A=np.array([a[0],6.58,a[1]+o]);B=np.array([b[0],6.58,b[1]+o]); P=A+(B-A)*u; P[:,1]-=(.6+.2*o)*4*u[:,0]*(1-u[:,0]); e.tube('wire',P,.012,3)
def lane():
    e=Env('lane'); base(e); ext(e); X=30
    e.quad('asphalt',(-X,0,2.3),(X,0,2.3),(X,0,-2.3),(-X,0,-2.3)); e.quad('paver',(-X,.06,-2.3),(X,.06,-2.3),(X,.06,-3.6),(-X,.06,-3.6)); e.quad('concrete',(-X,0,-2.3),(X,0,-2.3),(X,.06,-2.3),(-X,.06,-2.3)); e.quad('grass',(-X,-.01,16),(X,-.01,16),(X,-.01,2.3),(-X,-.01,2.3)); e.quad('grass',(-X,-.01,-3.6),(X,-.01,-3.6),(X,-.01,-16),(-X,-.01,-16))
    # our house: Snehoneer
    building(e,0,-7.6,8.4,6,2,'pastelY',2); e.quad('paver',(-1.1,.03,-3.6),(1.1,.03,-3.6),(1.1,.03,-7.0),(-1.1,.03,-7.0)); e.box('concrete',(0,0,-7.15),(2.6,.14,.9)); e.box('woodd',(0,.14,-7.56),(1.9,2.35,.10)); e.box('concrete',(0,2.75,-6.9),(3.2,.12,1.4)); 
    for x in(-1.4,1.4): e.box('cream',(x,.0,-6.35),(.2,2.76,.2),solid=True)
    e.ball('bulbW',(0,2.62,-6.9),.07); e.light((0,2.45,-6.8),85,.12,(1,.72,.42)); garland(e,(-1.35,2.7,-6.22),(1.35,2.7,-6.22),30,sag=.22,s=.11); e.sign('house',(1.72,1.75,-7.57),.62,.31)
    for x in(-2.9,2.9): e.push((x,0,-7.58)); e.quad('window',(-.6,1.0,0),(.6,1.0,0),(.6,2.2,0),(-.6,2.2,0),uv=(0,0,1,1)); e.box('concrete',(0,2.22,.12),(1.5,.08,.3)); e.pop(); e.light((x,1.6,-7.0),10,.4,(1,.7,.4))
    for i,x in enumerate(np.linspace(-4.1,4.1,14)): e.fairy([(x,6.6,-7.5),(x,5.0-.4*(i%3),-7.5)],9,0,('bulbW','bulbP','bulbY'),.028,wire=None,seed=i)
    for sx in(-1,1):
        e.box('brick',(sx*3.0,0,-3.75),(3.4,1.35,.2),solid=True); e.box('concrete',(sx*3.0,1.35,-3.75),(3.5,.08,.28)); e.box('cream',(sx*1.3,0,-3.75),(.34,1.9,.34),solid=True); e.box('concrete',(sx*1.3,1.9,-3.75),(.42,.08,.42)); e.ball('bulbW',(sx*1.3,2.09,-3.75),.09); e.light((sx*1.3,2.35,-3.6),16,.1,(1,.7,.4)); e.push((sx*1.13,0,-3.8),sx*1.35)
        for k in range(6): e.box('gateG',(-sx*(.08+k*.18),.1,0),(.03,1.45,.03))
        e.box('gateG',(-sx*.53,.25,0),(1.0,.05,.04)); e.box('gateG',(-sx*.53,1.3,0),(1.0,.05,.04)); e.pop()
        for k in range(3): plant(e,(sx*(2+k*1.0),0,-6.6),1.2,['rose','leaf','marigold'][k])
    e.tree((-3.6,0,-5.2),5.2,1.7,flower='krishna',seed=11); e.tree((3.8,0,-5.0),4.6,1.5,seed=12)
    # neighbours
    for x,w,f,mt,sd in((-10.2,9,2,'pastelP',5),(-20,8,3,'pastelB',6),(10.4,9.4,3,'pastelG',7),(20.6,8.4,2,'pastelP',8)): building(e,x,-6.0,w,7,f,mt,sd); e.box('brick',(x,0,-3.75),(w+.6,1.2,.2),solid=True); e.box('concrete',(x,1.2,-3.75),(w+.7,.07,.28))
    e.solid((0,0,-14),60,1); 
    # far side: low wall, pond trees, tea stall
    for x in(-24,-17,-3,4,24): e.box('brick',(x,0,3.3),(6.2,.8,.2),solid=True); e.box('concrete',(x,.8,3.3),(6.3,.06,.28))
    e.solid((0,0,3.5),60,.3)
    e.tree((-20,0,6),6.5,2.4,seed=21); e.palm((-14.5,0,5.6),6.8,1); e.tree((-7.5,0,6.4),6,2.3,flower='krishna',seed=23); e.palm((.5,0,6.2),7,2); e.palm((2.1,0,7.4),6.1,3); e.tree((7.5,0,6.5),6.4,2.4,seed=25); e.palm((15.5,0,5.4),6.6,4); e.tree((21,0,6.4),6.2,2.4,flower='krishna',seed=27); e.tree((27,0,5.8),6,2.2,seed=28); e.tree((-27,0,5.6),6,2.2,seed=29)
    for i in range(16): e.tree((-30+i*4.1,0,12+2.5*np.sin(i*2.1)),4.3+.8*np.sin(i),2.2,n=34,seed=40+i,solid=False)
    for x in(-23,-13.5,-5.2,5.4,14,23): lamp(e,(x,0,-2.55),0,430)
    P=[(x,2.75) for x in(-27,-16,-5.5,6.5,17,28)]; [pole(e,(x,0,z)) for x,z in P]; wires(e,P)
    # closed tea stall and parked rickshaw
    e.push((11.5,0,3.0),pi); e.box('wood',(0,0,0),(2.4,1.0,.8),solid=True); 
    for x in(-1.2,1.2):
        for z in(-.6,.5): e.box('woodd',(x,0,z),(.07,2.2,.07))
    e.quad('tin',(-1.5,2.05,.9),(1.5,2.05,.9),(1.5,2.4,-.8),(-1.5,2.4,-.8)); e.sign('shop7',(0,1.85,.62),2.2,.54); e.ball('bulbW',(0,1.75,.2),.05); e.light((0,1.6,.3),14,.1,(1,.7,.4)); e.box('wood',(0,.42,1.0),(2.0,.05,.3)); e.box('woodd',(-.8,0,1.0),(.05,.42,.25)); e.box('woodd',(.8,0,1.0),(.05,.42,.25)); e.pop()
    rickshaw(e,(-9.4,0,1.55),pi/2+.05); rickshaw(e,(16.6,0,1.6),-pi/2)
    e.light((-40,60,40),0.32,kind='SUN',col=(.62,.75,1),rot_=(.85,0,-2.6))
    e.meta=dict(bounds=[-28,28,-6.9,3.0],spawn=[0,-4.6],probe=[0,1.6,0])
    return e,dict(res=2048,samples=70,world=(.022,.032,.07),scale=2.2)
def lantern(e,p,en=26):
    e.push(p); e.tube('gold',[(0,0,0),(0,-.3,0),(0,-.62,0)],.008,4); e.lathe('gold',(0,-.72,0),[(.02,.10),(.10,.04),(.15,.0),(.14,-.01)],8); e.lathe('lampG',(0,-1.05,0),[(.05,0),(.14,.08),(.15,.2),(.12,.32)],8); e.lathe('gold',(0,-1.13,0),[(.001,0),(.03,.02),(.09,.08)],8); e.light((0,-1.3,0),en,.18,(1,.66,.36)); e.pop()
def kacchi():
    e=Env('kacchi'); base(e); m=e.mat; m('lattice',(1,1,1),T['lattice'],tile=1.0); m('wallK',(.74,.46,.32),T['plaster'],tile=2); m('lampG',(1,.62,.26),emis=3.2); m('ftile',(.62,.42,.34),T['tile'],tile=1.0,refl=.12); m('copper',(.62,.30,.14)); m('check',(1,1,1),T['check'],tile=.8); m('rice',(.88,.72,.42)); m('ceilK',(.5,.32,.22),T['wood'],tile=1.4); m('nwin',(.02,.03,.06)); m('glassc',(.55,.62,.62))
    X0,X1,Z0,Z1,H=-6,6,-4.6,4.6,3.5; room(e,X0,X1,Z0,Z1,H,'wallK','ftile','ceilK')
    for sx,ry in((X0+.02,pi/2),(X1-.02,-pi/2)):
        for z in(-2.9,0,2.9):
            e.push((sx,0,z),ry); e.quad('lattice',(-1.15,1.0,.01),(1.15,1.0,.01),(1.15,2.7,.01),(-1.15,2.7,.01)); 
            for x in(-1.2,1.2): e.box('woodd',(x,.95,.02),(.09,1.85,.06))
            e.box('woodd',(0,.93,.02),(2.5,.09,.06)); e.box('woodd',(0,2.7,.02),(2.5,.09,.06)); e.pop()
        e.box('woodd',(sx,0,0),(.05,.85,9.2)); 
    e.box('woodd',(0,0,Z0+.02),(12,.85,.05)); e.box('woodd',(0,0,Z1-.02),(12,.85,.05))
    for x in np.arange(-5,5.1,2.5): e.box('woodd',(x,H-.16,0),(.16,.16,9.2),skip='u')
    # serving counter with big degs
    e.push((2.6,0,-3.3)); e.box('woodd',(0,0,0),(5.2,1.0,.75),solid=True); e.box('gold',(0,1.0,0),(5.3,.04,.85)); e.box('lattice',(0,.12,.38),(4.9,.74,.012))
    for i,x in enumerate((-1.9,-.6,.7)):
        e.lathe('copper',(x,1.04,-.02),[(.001,0),(.24,.0),(.38,.12),(.40,.30),(.33,.44),(.36,.47),(.355,.49)],22); 
        if i==1: e.lathe('rice',(x,1.44,-.02),[(.35,0),(.24,.09),(.10,.13),(.001,.135)],18)
        else: e.lathe('fabricR',(x,1.50,-.02),[(.41,-.10),(.385,0),(.30,.07),(.10,.11),(.001,.115)],20)
    e.lathe('steel',(1.8,1.04,0),[(.001,0),(.12,0),(.14,.25),(.08,.36),(.08,.40),(.001,.4)],14)
    for i in range(5): e.lathe('glassc',(2.15+.1*(i%3),1.04,-.15+.14*(i//3)),[(.001,.005),(.03,0),(.036,.12)],8)
    e.pop(); e.box('woodd',(2.6,2.55,-4.3),(5.4,.9,.35)); e.sign('kacchi',(2.6,3.0,-4.1),3.0,.744); e.light((2.6,2.6,-3.1),45,.25,(1,.70,.40)); e.light((1.2,3.0,-3.2),18,.15,(1,.8,.6)); e.light((4,3.0,-3.2),18,.15,(1,.8,.6))
    e.box('woodd',(2.6,1.45,-4.45),(5.0,.05,.3)); 
    for i in range(12): e.lathe(['copper','china2','gold'][i%3],(0.4+i*.4,1.5,-4.45),[(.001,0),(.07,0),(.05,.05),(.10,.16),(.06,.26),(.001,.26)],10)
    frame(e,'menu',(-2.6,1.75,Z0+.05),1.5,1.23); frame(e,'bism',(-4.7,2.2,Z0+.05),1.2,.55)
    # tables
    def set_(p,main=False):
        table(e,p,1.55,.95,.75,cloth='check'); x,_,z=p
        for cx,cz,ry in((-.42,.80,pi),(.42,.80,pi),(-.42,-.80,0),(.42,-.80,0)): chair(e,(x+cx,0,z+cz),ry,cush='fabricT',solid=not main)
        e.lathe('steel',(x+.02,.76,z),[(.001,0),(.035,0),(.045,.14),(.03,.18),(.001,.19)],10)
    e.push((0,0,.35)); table(e,(0,0,0),1.7,1.0,.75,cloth='check')
    for cx,cz,ry in((-.45,-.84,0),(.45,-.84,0),(1.22,0,-pi/2)): chair(e,(cx,0,cz),ry,cush='fabricT',solid=False)
    e.pop(); set_((-3.9,0,-1.7)); set_((-3.9,0,2.4)); set_((3.9,0,-.9)); set_((3.9,0,2.6))
    for x,z in((-3.9,-1.7),(-3.9,2.4),(3.9,-.9),(3.9,2.6)): lantern(e,(x,H,z),52)
    lantern(e,(-.55,H,.35),60); lantern(e,(.65,H,.35),60); e.light((0,3.2,3.2),62,.5,(1,.75,.5))
    for a,b in(((X0+.1,3.1,Z0+.1),(0,3.15,Z0+.1)),((0,3.15,Z1-.1),(X1-.1,3.1,Z1-.1)),((X0+.1,3.1,Z1-.1),(0,3.15,Z1-.1)),((X0+.1,3.15,Z0),(X0+.1,3.15,Z1)),((X1-.1,3.15,Z0),(X1-.1,3.15,Z1))): e.fairy([a,b],30,.16,('bulbW','bulbY'),.016)
    plant(e,(-5.5,0,-4.1),1.3); plant(e,(-5.5,0,4.1),1.3); plant(e,(5.5,0,4.1),1.3)
    e.meta=dict(bounds=[-5.8,5.8,-2.7,4.3],spawn=[-.8,3.4],cam=[X0+.2,X1-.2,Z0+.2,Z1-.12,3.2],probe=[0,1.5,1.5],table=[0,.75,.35])
    return e,dict(res=2048,samples=100,world=(.004,.004,.008),scale=2.4)
def cart(e,p,id,col,canopy,ry=0,en=30):
    e.push(p,ry); e.box(col,(0,.55,0),(1.9,.42,.95),bev=.02); e.box('woodl',(0,.97,0),(2.0,.05,1.05),bev=.015); e.solid((0,0,0),2.0,1.1); e.sign(id,(0,.77,.485),1.7,.38)
    for x in(-.7,.7):
        an=np.linspace(0,2*pi,17); w=.33
        for z in(-.5,.5): e.tube('dark',[(x+np.cos(a)*w,w+np.sin(a)*w,z) for a in an],.026,5); [e.tube('red',[(x,w,z),(x+np.cos(k*pi/4)*w,w+np.sin(k*pi/4)*w,z)],.010,3) for k in range(8)]
    for x in(-.92,.92):
        for z in(-.46,.46): e.box('woodd',(x,1.0,z),(.045,1.25,.045))
    a=[(-1.15,2.12,.85),(1.15,2.12,.85),(1.15,2.52,0),(-1.15,2.52,0)]; b=[(1.15,2.12,-.85),(-1.15,2.12,-.85),(-1.15,2.52,0),(1.15,2.52,0)]; e.quad(canopy,*a); e.quad(canopy,*b)
    for i in range(12): x=-1.15+i*2.3/12; e.quad(canopy,(x,1.96,.85),(x+.19,1.96,.85),(x+.19,2.12,.85),(x,2.12,.85))
    e.sign(id,(0,2.30,.90),1.9,.47,mat='signE'); e.fairy([(-1.1,2.08,.88),(1.1,2.08,.88)],14,.06,('bulbW','bulbR','bulbY','bulbG'),.022); e.ball('bulbW',(0,1.98,.1),.05,8); e.light((0,1.86,.2),en,.10,(1,.72,.42)); e.pop()
def jars(e,p,n,cols,ry=0):
    e.push(p,ry)
    for i in range(n): x=(i-(n-1)/2)*.21; e.lathe(cols[i%len(cols)],(x,0,0),[(.001,0),(.075,0),(.08,.02),(.08,.14),(.055,.17)],12); e.lathe('red',(x,.17,0),[(.062,0),(.062,.035),(.001,.036)],12)
    e.pop()
def shopfront(e,x,z,w,id,goods,seed,ry=0,wall='white'):
    R=np.random.default_rng(seed); e.push((x,0,z),ry); D=1.5; e.quad('white',(-w/2+.1,.15,-D),(w/2-.1,.15,-D),(w/2-.1,2.55,-D),(-w/2+.1,2.55,-D)); e.quad('paver',(-w/2+.1,.15,0),(w/2-.1,.15,0),(w/2-.1,.15,-D),(-w/2+.1,.15,-D)); e.quad('white',(-w/2+.1,.15,0),(-w/2+.1,.15,-D),(-w/2+.1,2.55,-D),(-w/2+.1,2.55,0)); e.quad('white',(w/2-.1,.15,-D),(w/2-.1,.15,0),(w/2-.1,2.55,0),(w/2-.1,2.55,-D)); e.quad('white',(-w/2+.1,2.55,-D),(w/2-.1,2.55,-D),(w/2-.1,2.55,0),(-w/2+.1,2.55,0))
    for sx in(-1,1): e.box(wall,(sx*(w/2-.05),0,0),(.2,2.7,.24))
    e.box(wall,(0,2.55,-.05),(w,.5,.24)); e.sign(id,(0,2.83,.10),min(w-.3,3.0),.72,rx=.06,mat='signE'); e.box('wood',(0,.15,-.35),(w-.5,.85,.5)); e.box('tubeL',(0,2.46,-.8),(w*.5,.04,.05)); e.light((0,2.3,-.6),34,.3,(1,.90,.74)); e.light((0,2.5,.6),12,.3,(1,.8,.6))
    for y in(1.0,1.45,1.9):
        e.box('wood',(0,y,-D+.16),(w-.4,.03,.28)); xx=-w/2+.3
        while xx<w/2-.35: ww=.10+.14*R.random(); e.box(goods[R.integers(len(goods))],(xx+ww/2,y+.03,-D+.17),(ww*.9,.16+.18*R.random(),.18)); xx+=ww
    for i in range(int((w-.8)/.32)): e.lathe(goods[R.integers(len(goods))],(-w/2+.5+i*.32,1.0,-.35),[(.001,0),(.09,0),(.10,.12),(.06,.18),(.001,.18)],8)
    e.pop()
def street():
    e=Env('street'); base(e); ext(e); X=24
    e.quad('asphalt',(-X,0,4.2),(X,0,4.2),(X,0,-1.2),(-X,0,-1.2),); e.quad('paver',(-X,.08,-1.2),(X,.08,-1.2),(X,.08,-6),(-X,.08,-6)); e.quad('concrete',(-X,0,-1.2),(X,0,-1.2),(X,.08,-1.2),(-X,.08,-1.2)); e.quad('paver',(-X,.08,6.6),(X,.08,6.6),(X,.08,4.2),(-X,.08,4.2)); e.quad('concrete',(X,0,4.2),(-X,0,4.2),(-X,.08,4.2),(X,.08,4.2))
    G=['red','blue','yellow','pink','teal','orange','green','cream']
    ids=['shop1','shop2','shop3','shop4','shop5','shop6','shop8','kacchi']; ws=[5.4,5.0,5.2,4.8,5.6,5.2,5.0,5.4]; x=-20.6; mt=['pastelB','pastelP','pastelG','pastelY','pastelP','pastelB','cream','brick']
    for i,(id,w) in enumerate(zip(ids,ws)):
        shopfront(e,x+w/2,-5.6,w,id,G if id!='shop4' else ['rose','marigold','pink','red'],i,wall=mt[i]); e.push((0,3.05,0)); building(e,x+w/2,-5.6,w-.06,5,1+i%2,mt[i],i+30); e.pop(); x+=w
    e.col=[]; e.solid((0,0,-6.6),60,2.2)
    x=-20
    for i in range(7): w=5.4+(i%3)*.5; building(e,-(x+w/2),6.8,w,5,2+(i*2)%3,mt[(i*3+1)%7],i+60,ry=pi); x+=w+.15
    # food carts
    cs=[(-13.5,'fuchka','red','stripeR'),(-6.5,'chotpoti','green','stripeB'),(.3,'achar','teal','stripeY'),(7.0,'jhalmuri','yellow','stripeR'),(13.3,'icecream','blue','stripeB')]
    for x,id,c,cn in cs: cart(e,(x,.08,-3.1),id,c,cn,en=44)
    m=e.mat; m('fuch',(.72,.42,.14)); m('jar1',(.45,.16,.05)); m('jar2',(.55,.42,.08)); m('jar3',(.35,.05,.04)); m('jar4',(.30,.36,.08)); m('potato',(.75,.6,.3)); m('ice',(.75,.85,.9))
    R=np.random.default_rng(2)
    e.push((-13.5,1.10,-3.1)); e.lathe('glassy',(-.45,0,0),[(.30,0),(.30,.45)],18) if False else None
    for i in range(70): a=R.random()*6.28; r=R.random()**.5*.30; e.ball('fuch',(-.45+np.cos(a)*r,.05+(.30-r)*.9*R.random(),np.sin(a)*r),.036,6)
    e.lathe('steel',(.25,0,.1),[(.001,.01),(.15,0),(.19,.12),(.18,.12),(.001,.05)],16); e.lathe('potato',(.25,.06,.1),[(.17,0),(.08,.06),(.001,.08)],12); e.lathe('clay',(.68,0,0),[(.001,0),(.12,0),(.17,.14),(.12,.24),(.14,.27)],14); e.pop()
    e.push((-6.5,1.10,-3.1)); e.lathe('steel',(-.4,0,0),[(.001,0),(.30,0),(.33,.22),(.35,.22),(.35,.24)],20); e.lathe('potato',(-.4,.2,0),[(.32,0),(.2,.05),(.001,.07)],16); jars(e,(.5,0,-.2),4,['jar2','jar1','green','pwhite']); 
    for i in range(6): e.lathe('pwhite',(.35+.1*(i%3)*0,.012*i,.22),[(.001,0),(.08,.005),(.12,.03)],14)
    e.pop(); jars(e,(.3,1.10,-3.35),8,['jar1','jar2','jar3','jar4']); jars(e,(.3,1.10,-2.95),8,['jar3','jar4','jar1','jar2']); jars(e,(.3,1.28,-3.35),7,['jar4','jar1','jar2','jar3'])
    e.push((7.0,1.10,-3.1)); e.lathe('tin',(-.35,0,0),[(.001,0),(.22,0),(.26,.35),(.27,.35)],16); e.lathe('potato',(-.35,.30,0),[(.25,0),(.14,.12),(.001,.15)],14); jars(e,(.45,0,-.15),5,['jar1','jar4','jar3','yellow']); e.pop()
    e.push((13.3,1.10,-3.1)); e.box('ice',(-.35,0,0),(.8,.35,.6),bev=.03); [e.lathe(['pink','yellow','jar1','ice'][i%4],(.35+.16*(i%3),0,-.15+.2*(i//3)),[(.001,0),(.012,.0),(.045,.13),(.05,.17),(.03,.21),(.001,.22)],8) for i in range(6)]; e.pop()
    for x in(-17,-10,-3.1,3.6,10.2,17): lamp(e,(x,.08,-1.45),0,340,arm=1.3)
    for x in(-13.5,0,13.5): lamp(e,(x,.08,4.5),pi,300)
    P=[(x,4.9) for x in(-22,-11,1.5,12,22)]; [pole(e,(x,.08,z)) for x,z in P]; wires(e,P)
    for i in range(7): x=-19+i*6; e.fairy([(x,5.2,-5.4),(x+2,5.0,6.6)],34,.9,('bulbW','bulbY','bulbW','bulbR') if i%2 else ('bulbW','bulbP','bulbW','bulbB'),.030)
    rickshaw(e,(-18.5,0,3.4),pi/2); rickshaw(e,(18.2,0,3.3),-pi/2)
    for x in(-16,9.8,16.6): plant(e,(x,.08,-4.9),1.2)
    for x,z in((-11.6,-2.4),(-4.6,-2.4)): 
        for k in range(2): e.lathe('red' if k else 'blue',(x+k*.5,.08,z+.2*k),[(.17,0),(.14,.40),(.15,.42),(.001,.43)],12)
    e.solid((0,0,7.0),60,1); e.meta=dict(bounds=[-19,19,-5.0,5.6],spawn=[-18,.6],probe=[0,1.7,0],stops={c[1]:c[0] for c in cs})
    return e,dict(res=2048,samples=60,world=(.020,.026,.058),scale=2.4)
def stall(e,p,ry,id,canopy,goods,seed):
    R=np.random.default_rng(seed); e.push(p,ry); e.box('wood',(0,0,0),(2.9,.85,.8),solid=True); e.cloth(canopy,(-1.45,.86,.42),2.9,.78,9,.02)
    for x in(-1.45,1.45):
        for z in(-1.0,.45): e.box('woodd',(x,0,z),(.07,2.3,.07))
    e.quad(canopy,(-1.7,2.15,.95),(1.7,2.15,.95),(1.7,2.75,-.3),(-1.7,2.75,-.3)); e.quad(canopy,(1.7,2.25,-1.3),(-1.7,2.25,-1.3),(-1.7,2.75,-.3),(1.7,2.75,-.3)); e.quad(canopy,(-1.45,.0,-1.05),(1.45,0,-1.05),(1.45,2.3,-1.05),(-1.45,2.3,-1.05))
    e.sign(id,(0,2.45,.98),2.4,.595,mat='signE'); e.light((0,1.95,.2),40,.12,(1,.72,.42)); e.ball('bulbW',(0,2.1,.1),.05,8); e.fairy([(-1.7,2.12,.97),(1.7,2.12,.97)],18,.08,('bulbW','bulbR','bulbY','bulbB'),.026)
    for i in range(16): x=-1.25+(i%8)*.35; z=.18-(i//8)*.34; k=R.random(); g=goods[R.integers(len(goods))]; e.lathe(g,(x,.86,z),[(.001,0),(.10,0),(.12,.03+.10*k),(.05,.10+.16*k),(.001,.11+.16*k)],9)
    e.pop()
def fair():
    e=Env('fair'); base(e); ext(e)
    e.quad('grass',(-30,-.01,24),(30,-.01,24),(30,-.01,-30),(-30,-.01,-30)); e.quad('dirt',(-19,.0,17),(19,.0,17),(19,.0,-15),(-19,.0,-15))
    # gate
    for sx in(-1,1):
        e.box('stripeY',(sx*2.6,0,14),(.7,4.0,.7),solid=True); e.box('red',(sx*2.6,4.0,14),(.85,.12,.85)); e.ball('bulbY',(sx*2.6,4.32,14),.18); e.light((sx*2.6,3.4,13.2),50,.2,(1,.7,.4)); e.light((sx*2.6,3.4,14.9),50,.2,(1,.7,.4))
        for y in np.arange(.4,4,.3): e.ballq('bulbW',np.array((sx*2.6-.36,y,14.36)),.035); e.ballq('bulbP',np.array((sx*2.6+.36,y,14.36)),.035); e.ballq('bulbW',np.array((sx*2.6-.36,y,13.64)),.035); e.ballq('bulbP',np.array((sx*2.6+.36,y,13.64)),.035)
    e.box('red',(0,3.35,14),(4.6,1.2,.25)); e.sign('mela',(0,3.95,14.14),4.3,1.07,mat='signE'); e.sign('mela',(0,3.95,13.86),4.3,1.07,pi,mat='signE'); garland(e,(-2.3,3.35,14.2),(2.3,3.35,14.2),40,sag=.35,s=.14)
    g1=['clay','cream','yellow','orange'];g2=['pink','red','teal','gold','blue'];g3=['blue','yellow','red','green','pink']
    stall(e,(-15.5,0,7.5),pi/2,'pitha','stripeR',g1,1); stall(e,(-15.5,0,2.8),pi/2,'churi','stripeY',g2,2); stall(e,(15.5,0,8),-pi/2,'khelna','stripeB',g3,3); stall(e,(15.5,0,3.2),-pi/2,'churi','stripeR',g2,4); stall(e,(8.4,0,13.0),pi,'pitha','stripeB',g1,5); stall(e,(-8.4,0,13.0),pi,'khelna','stripeY',g3,6)
    # ride bases + booths (moving parts are props)
    e.push((-8.2,0,-7.5)); e.box('concrete',(0,0,0),(7.6,.22,4.6)); e.solid((0,0,0),7.6,4.4)
    e.pop(); e.push((8.2,0,-5.2)); e.lathe('concrete',(0,0,0),[(4.5,0),(4.4,.18),(.001,.18)],40); e.solid((0,0,0),7.4,7.4); e.solid((0,0,0),7.4,7.4,pi/4); e.pop()
    for x,z,id in((-3.4,-4.0,'nagor'),(3.4,-1.0,'ghurni')): e.push((x,0,z)); e.box('stripeY',(0,0,0),(1.0,2.1,1.0),solid=True); e.lathe('red',(0,2.1,0),[(.85,0),(.4,.4),(.001,.8)],4,ry=pi/4); e.sign(id,(0,2.45,.72),1.6,.40,mat='signE'); e.quad('window',(-.3,1.0,.505),(.3,1.0,.505),(.3,1.6,.505),(-.3,1.6,.505),uv=(0,0,1,1)); e.light((0,2.2,1.4),24,.12,(1,.72,.42)); e.pop()
    # swing boat (static) and shooting-balloon board
    e.push((0,0,-12.2)); 
    for x in(-1.7,1.7):
        for z in(-1,1): e.tube('blue',[(x,0,z*1.1),(x,2.2,z*.5),(x,4.2,0)],.06,6)
    e.tube('steel',[(-1.8,4.2,0),(0,4.2,0),(1.8,4.2,0)],.06,6); e.box('orange',(0,.9,0),(2.4,.45,.9),bev=.1); [e.tube('steel',[(x,4.2,0),(x,2.7,0),(x,1.3,0)],.025,5) for x in(-1.1,1.1)]; e.solid((0,0,0),3.6,2.4); e.pop()
    # poles + string lights
    PL=[(-12,11),(0,9.5),(12,11),(-13,0),(13,0),(0,1.5),(-15,-13),(0,-14.2),(15,-13)]
    for x,z in PL: e.cyl('woodd',(x,0,z),.07,5.6,7); e.ball('bulbW',(x,5.75,z),.13); e.light((x,5.4,z),430,.3,(1,.74,.46)); e.solid((x,0,z),.25,.25)
    S=[(0,1),(1,2),(3,5),(5,4),(0,5),(2,5),(3,0),(4,2),(3,6),(4,8),(6,7),(7,8),(5,7)]
    for k,(a,b) in enumerate(S): A=(PL[a][0],5.5,PL[a][1]);B=(PL[b][0],5.5,PL[b][1]); e.fairy([A,B],36,.8,[('bulbW','bulbR','bulbY'),('bulbB','bulbW','bulbP'),('bulbG','bulbY','bulbW')][k%3],.040)
    e.light((-8.2,5,-4),480,1.2,(1,.55,.45)); e.light((8.2,4.4,-5.2),420,1.0,(1,.75,.6))
    for i in range(22): a=i/22*6.283; r=24+3*np.sin(i*3.3); e.tree((np.cos(a)*r*1.05,0,np.sin(a)*r*.95-1),7+1.5*np.sin(i*1.7),2.6,n=36,seed=80+i,solid=False,flower='krishna' if i%5==0 else None)
    for i,(x,z) in enumerate(((-22,-20),(-12,-24),(0,-26),(12,-24),(22,-20))): building(e,x,z,7,6,3+i%3,['pastelB','pastelP','pastelG','pastelY','cream'][i],90+i)
    for sx in(-1,1):
        for z in(17,12): e.box('bamboo',(sx*(7.5+(17-z)*0),0,14.2),(9,1.0,.08))
    e.solid((-10.5,0,14.6),15,.6); e.solid((10.5,0,14.6),15,.6)
    e.meta=dict(bounds=[-16.5,16.5,-14.5,15.6],spawn=[0,13],probe=[0,2,4],wheel=[-8.2,0,-7.5],carousel=[8.2,.18,-5.2])
    return e,dict(res=2048,samples=60,world=(.020,.026,.06),scale=2.4)
_b=base
def base(e): _b(e); e.mat('bamboo',(.60,.46,.24),T['wood'],tile=.5); e.mat('china2',(.8,.84,.9))
if __name__=='__main__':
    q=float(os.environ.get('Q','1'))
    for n in sys.argv[1:]:
        e,k=globals()[n](); k['samples']=max(4,int(k['samples']*q)); 
        if q<.5: k['res']=1024
        e.finish(**k)
