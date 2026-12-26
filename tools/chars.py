"""Character configuration + face/skin building."""
import numpy as np, cv2
from scipy.spatial import cKDTree
from mh import *
rng=np.random.default_rng(7)
SA={'caucasian':.52,'asian':.24,'african':.24}
def E(**k): return k
CH={
 'ethia':dict(h=1.665,macro=(.0,.47,.42,.47,.5,{'caucasian':.55,'asian':.33,'african':.12},.75),skin=(212,158,124),lip=(196,92,96),blush=.55,hair=(26,17,14),iris=(66,38,22),brow=.8,
   face={'head/head-round':.42,'cheek/lr-cheek-volume-incr':.42,'chin/chin-triangle':.15,'cheek/lr-cheek-inner-incr':.25,'chin/chin-width-decr':.1,'chin/chin-height-decr':.35,'head/head-scale-vert-decr':.12,'eyes/lr-eye-scale-incr':.75,'eyes/lr-eye-height2-incr':.45,'eyes/lr-eye-epicanthus-out':.4,'nose/nose-scale-horiz-decr':.3,'nose/nose-scale-vert-decr':.25,'nose/nose-point-width-decr':.2,'mouth/mouth-angles-up':.35,'mouth/mouth-lowerlip-volume-incr':.25,'mouth/mouth-dimples-in':.3,'forehead/forehead-nubian-incr':.15,'head/head-age-decr':.3}),
 'labiba':dict(h=1.58,macro=(.0,.53,.45,.54,.5,{'caucasian':.6,'asian':.2,'african':.2},.7),skin=(206,150,116),lip=(182,74,82),blush=.45,hair=(24,15,12),iris=(58,33,20),brow=.78,
   face={'head/head-oval':.7,'head/head-scale-vert-incr':.35,'head/head-scale-horiz-decr':.25,'chin/chin-height-incr':.25,'chin/chin-triangle':.25,'chin/chin-width-decr':.3,'cheek/lr-cheek-bones-incr':.3,'eyes/lr-eye-scale-incr':.7,'eyes/lr-eye-height2-incr':.4,'eyes/lr-eye-corner2-up':.25,'nose/nose-scale-horiz-decr':.35,'nose/nose-width1-decr':.3,'nose/nose-point-width-decr':.3,'mouth/mouth-scale-horiz-incr':.5,'mouth/mouth-scale-vert-decr':.2,'mouth/mouth-angles-up':.5,'mouth/mouth-lowerlip-volume-incr':.3,'mouth/mouth-upperlip-volume-incr':.2,'head/head-age-decr':.15}),
 'mia':dict(h=1.78,macro=(1.,.55,.62,.5,.5,{'caucasian':.62,'asian':.1,'african':.28},.85),skin=(170,115,82),lip=(150,84,74),blush=.12,hair=(20,14,12),iris=(48,28,18),brow=.95,
   face={'head/head-rectangular':.45,'head/head-oval':.3,'head/head-scale-vert-incr':.35,'head/head-scale-horiz-decr':.3,'chin/chin-height-incr':.25,'chin/chin-jaw-drop-decr':.1,'cheek/lr-cheek-bones-incr':.35,'eyes/lr-eye-scale-incr':.45,'eyes/lr-eye-height2-incr':.15,'nose/nose-scale-horiz-decr':.3,'nose/nose-hump-incr':.1,'nose/nose-width2-decr':.2,'mouth/mouth-angles-up':.35,'mouth/mouth-scale-horiz-incr':.05,'head/head-age-decr':.2,'eyebrows/eyebrows-trans-down':.15}),
 'ma':dict(h=1.56,macro=(.0,.70,.4,.66,.5,SA,.55),skin=(192,136,102),lip=(168,82,78),blush=.25,hair=(38,30,28),iris=(54,32,20),brow=.9,
   face={'head/head-oval':.45,'cheek/lr-cheek-volume-incr':.35,'eyes/lr-eye-scale-incr':.25,'mouth/mouth-angles-up':.5,'nose/nose-scale-horiz-decr':.2,'eyes/lr-eye-bag-decr':.3,'mouth/mouth-lowerlip-volume-incr':.2}),
 'dadi':dict(h=1.50,macro=(.0,.93,.35,.6,.5,SA,.5),skin=(188,136,106),lip=(166,100,92),blush=.2,hair=(214,210,206),iris=(70,48,34),brow=.6,
   face={'head/head-round':.3,'cheek/lr-cheek-volume-incr':.25,'eyes/lr-eye-scale-incr':.25,'mouth/mouth-angles-up':.7,'mouth/mouth-laugh-lines-in':.2}),
 'npcman':dict(h=1.68,macro=(1.,.62,.5,.55,.5,SA,.6),skin=(150,100,70),lip=(140,80,70),blush=.05,hair=(22,17,15),iris=(48,28,18),brow=.85,face={'mouth/mouth-angles-up':.3,'eyes/lr-eye-scale-incr':.15}),
 'npcwoman':dict(h=1.55,macro=(.0,.58,.45,.58,.5,SA,.6),skin=(180,126,94),lip=(170,78,78),blush=.25,hair=(24,17,14),iris=(48,28,18),brow=1.,face={'mouth/mouth-angles-up':.3,'eyes/lr-eye-scale-incr':.25,'head/head-oval':.4}),
}
UN=['eye-left-closure','eye-right-closure','mouth-corner-puller','mouth-open','mouth-pursing','eyebrows-left-up','eyebrows-right-up','eyebrows-left-inner-up','eyebrows-right-inner-up','eyebrows-left-down','eyebrows-right-down','eye-left-slit','eye-right-slit','mouth-depression','nose-left-elevation','nose-right-elevation','mouth-compression','mouth-part-later','mouth-upward-retraction','mouth-elevation','eye-left-opened-up','eye-right-opened-up','mouth-parling']
MIX={ # game morphs from FACS-like units
 'blinkL':{'eye-left-closure':1},'blinkR':{'eye-right-closure':1},
 'smile':{'mouth-corner-puller':.85,'eye-left-slit':.18,'eye-right-slit':.18},
 'laugh':{'mouth-corner-puller':.8,'mouth-open':.42,'mouth-elevation':.35,'eye-left-slit':.45,'eye-right-slit':.45},
 'aa':{'mouth-open':.55},'oo':{'mouth-pursing':.8,'mouth-open':.15},
 'browUp':{'eyebrows-left-up':1,'eyebrows-right-up':1,'eye-left-opened-up':.5,'eye-right-opened-up':.5},
 'browSad':{'eyebrows-left-inner-up':1,'eyebrows-right-inner-up':1},
 'browDown':{'eyebrows-left-down':1,'eyebrows-right-down':1},
 'sour':{'mouth-pursing':.6,'mouth-compression':.3,'nose-left-elevation':.8,'nose-right-elevation':.8,'eye-left-slit':.8,'eye-right-slit':.8,'eyebrows-left-down':.7,'eyebrows-right-down':.7},
 'sad':{'mouth-depression':.55,'eyebrows-left-inner-up':.8,'eyebrows-right-inner-up':.8},
}
class Body: pass
def build_body(name):
    c=CH[name]; g,a,mu,we,he,race,pr=c['macro']
    v=V0+macro(g,a,mu,we,he,race,pr)+detail(c['face'])
    body=vg('body'); y0=v[body,1].min(); H=v[body,1].max()-y0
    s=c['h']/H; b=Body(); b.name=name; b.c=c; b.s=s
    f=lambda p:(p-np.array([0,y0,0]))*s
    b.v=f(v); b.J=joints(v); b.J=f(b.J); b.W=weights()
    # gentle stylisation: head a touch larger, scaled about the neck joint
    k=1.045 if g<.5 else 1.02
    hw=b.W[:,BONES.index('head')][:,None]; hj=b.J[BONES.index('neck_01')]
    b.v=b.v+(b.v-hj)*(k-1)*hw
    for n in ['head']: i=BONES.index(n); b.J[i]=hj+(b.J[i]-hj)*k
    b.units={}
    for u in UN:
        b.units[u]=sum(w*target(f'expression/units/{r}/{u}') for r,w in race.items())*s*k
    b.morphs={m:sum(w*b.units[u] for u,w in d.items()) for m,d in MIX.items()}
    e=vg('helper-l-eye'); p=b.v[e]; b.eyeC=(p.min(0)+p.max(0))/2; b.eyeR=float((p.max(0)-p.min(0))[:2].mean()/2)
    b.N=vnormals(b.v,F[G=='body'])
    return b
def vnormals(v,f):
    f=np.asarray(f); t=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]) if f.shape[1]==4 else f
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); o=np.zeros_like(v)
    for i in range(3): np.add.at(o,t[:,i],n)
    return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-12)
def tris(f): f=np.asarray(f); t=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); return t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
def raster(uv,tri,attrs,S):
    """uv in 0..1 (v up). returns (S,S,k), mask"""
    out=np.zeros((S,S,attrs.shape[1]),np.float32); mask=np.zeros((S,S),bool)
    P=np.c_[uv[:,0]*S,(1-uv[:,1])*S]
    for t in tri:
        p=P[t]; x0,y0=np.floor(p.min(0)-1).astype(int); x1,y1=np.ceil(p.max(0)+1).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,S);y1=min(y1,S)
        if x1<=x0 or y1<=y0: continue
        d=(p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
        a=((p[1,1]-p[2,1])*(X-p[2,0])+(p[2,0]-p[1,0])*(Y-p[2,1]))/d; b_=((p[2,1]-p[0,1])*(X-p[2,0])+(p[0,0]-p[2,0])*(Y-p[2,1]))/d; c=1-a-b_
        e=-.06 if (x1-x0)>6 else -.3
        m=(a>=e)&(b_>=e)&(c>=e)
        if m.any():
            A=attrs[t]; v=a[m][:,None]*A[0]+b_[m][:,None]*A[1]+c[m][:,None]*A[2]
            sub=out[y0:y1,x0:x1]; sub[m]=v; mask[y0:y1,x0:x1]|=m
    return out,mask
def noise(shape,cell,seed=0):
    r=np.random.default_rng(seed); g=r.random((shape[0]//cell+3,shape[1]//cell+3)).astype(np.float32)
    return cv2.resize(g,(shape[1],shape[0]),interpolation=cv2.INTER_CUBIC)-.5
def sm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
FACEBOX=(.70,1.0,.325,.690) # image coords x0,x1,y0(top),y1
def face_split():
    b=F[G=='body']; t=FT[G=='body']; uv=VT[t]; x=uv[...,0]; y=1-uv[...,1]
    x0,x1,y0,y1=FACEBOX
    inside=((x>x0)&(x<x1)&(y>y0)&(y<y1)).all(1); return b,t,inside
def face_uv(vt):
    x0,x1,y0,y1=FACEBOX; o=vt.copy(); o[:,0]=(vt[:,0]-x0)/(x1-x0); o[:,1]=1-((1-vt[:,1])-y0)/(y1-y0); return o
def mask_tex(n): return cv2.imread(D+f'textures/mpfb_{n}.jpg',0).astype(np.float32)/255
def front_layer(b,S=1600):
    """painted make-up layers in the frontal projection; returns dict of float maps and mapping"""
    c=b.c; r=b.eyeR; ex,ey,_=b.eyeC; W=.26; cx,cy=0,ey-.02
    k=S/W; px=lambda x,y:(int(((x-cx)*k+S/2)*16),int((S/2-(y-cy)*k)*16))
    brow=np.zeros((S,S),np.uint8); R=np.random.default_rng(3)
    male=c['macro'][0]>.5
    P=np.array([[-1.12,1.30],[-.5,1.50],[.35,1.70],[1.0,1.64],[1.85,1.16]])*r*(1 if not male else np.array([1.05,.90]))
    from scipy.interpolate import CubicSpline
    t=np.linspace(0,1,5); sp=CubicSpline(t,P)
    th=lambda u:((.30 if not male else .34)*(1-u)**.55*(sm(u,-.02,.18)*.65+.35)+.05)*r*c['brow']
    for side in (1,-1):
        for _ in range(int(900*c['brow'])):
            u=R.random()**1.1; q=sp(u)+np.array([0,(R.random()-.5)*2])*th(u); d=sp(u,1); d=d/np.linalg.norm(d)
            up=np.array([-d[1],d[0]]); a=(.75-.85*u) + R.normal(0,.13); hd=d*np.cos(a)+up*np.sin(a)*(1 if q[1]<sp(u)[1]+.05*r else .25)
            L=(.42+.25*R.random())*r*(.8+.2*c['brow']); e=q+hd*L*.55; s0=q-hd*L*.45
            cv2.line(brow,px(side*(ex+s0[0]),ey+s0[1]),px(side*(ex+e[0]),ey+e[1]),int(120+90*R.random()),2 if male else 1,cv2.LINE_AA,4)
    brow=cv2.GaussianBlur(brow,(0,0),1.1).astype(np.float32)/255
    soft=cv2.GaussianBlur(brow,(0,0),7)
    b.browP=(sp,th)
    return dict(brow=np.clip(brow*.85+soft*.75,0,1)),k,S,cx,cy
def skin_color(b,pos,nrm,uv0,face,masks,lay):
    """pos,nrm (...,3) -> rgb float 0..255"""
    c=b.c; sh=pos.shape[:2]; base=np.array(c['skin'],np.float32); col=np.tile(base,(sh[0],sh[1],1)).astype(np.float32)
    x,y,z=pos[...,0],pos[...,1],pos[...,2]; r=b.eyeR; ex,ey,ez=b.eyeC
    n=noise(sh,64,1)*.6+noise(sh,18,2)*.4; col*=1+n[...,None]*np.array([.05,.07,.08])
    fine=noise(sh,3,4); col*=1+fine[...,None]*.035
    red=np.zeros(sh,np.float32)
    g=lambda cx,cy,sx,sy:np.exp(-(((np.abs(x)-cx)/sx)**2+((y-cy)/sy)**2))
    front=sm(nrm[...,2],-.1,.4)
    red+=g(ex*1.32,ey-2.35*r,1.75*r,1.25*r)*c['blush']*front
    red+=np.exp(-((x/(.8*r))**2+((y-(ey-2.5*r))/(.9*r))**2))*.22*front*(z>ez+r)
    age=max(0,(c['macro'][1]-.5)*2)
    # finger/ear warmth
    jh=b.J[BONES.index('hand_l')]; red+=sm(np.abs(x),abs(jh[0])+.05,abs(jh[0])+.13)*.22
    warm=np.array([1.02,.80,.80]); col=col*(1-red[...,None])+col*warm*red[...,None]
    # T-zone lighter / jaw darker, painted form shading
    col*= (1+.05*np.exp(-((x/(2.2*r))**2+((y-(ey+2.8*r))/(1.8*r))**2))*front)[...,None]
    neck=b.J[BONES.index('neck_01')][1]; col*=(1-.10*np.exp(-((y-(neck+.045))/.035)**2)*sm(z,-.02,.05))[...,None]
    if face:
        d=np.minimum(np.linalg.norm(pos-b.eyeC,axis=-1),np.linalg.norm(pos-b.eyeC*np.array([-1,1,1]),axis=-1))/r
        lid=cv2.GaussianBlur(masks['eyelids'],(0,0),6); shade=.17+.12*age
        col*=1-lid[...,None]*np.array([shade*.7,shade,shade*.95])
        under=g(ex,ey-1.25*r,1.1*r,.35*r)*front*(.06+.12*age); col*=(1-under)[...,None]
        lm=masks['lips'][...,None]; lp=np.array(c['lip'],np.float32)*(1+noise(sh,5,9)[...,None]*.12); lp=np.broadcast_to(lp,col.shape)
        col=col*(1-lm*.86)+lp*lm*.86
        im=masks['inside-mouth'][...,None]; col=col*(1-im)+np.array([120,44,44],np.float32)*im
        layer,k,S,cx,cy=lay
        mx=((x-cx)*k+S/2).astype(np.float32); my=(S/2-(y-cy)*k).astype(np.float32)
        br=cv2.remap(layer['brow'],mx,my,cv2.INTER_LINEAR)*front
        hc=np.array(c['hair'],np.float32)*(1.0 if c['macro'][1]<.9 else .62)+8
        br=np.clip(br,0,1)[...,None]*(.9 if c['macro'][1]<.9 else .5); col=col*(1-br)+hc*br
        # lash line / waterline
        male=c['macro'][0]>.5; ln=(1-sm(d,1.045,1.13))*(z>ez+.3*r)
        col=col*(1-ln[...,None]*(.45 if male else .82))+np.array([26,14,14])*ln[...,None]*(.45 if male else .82)
        if not male and age<.5:
            wing=(1-sm(d,1.10,1.22))*(y>ey)*(z>ez+.3*r)*.55; col=col*(1-wing[...,None])+np.array([40,22,20])*wing[...,None]
        if male:
            lipy=b.lipY; st=sm(ey-2.2*r-y,0,1.6*r)*sm(y,neck+.01,neck+.05)*sm(z,-.01,.05)*(1-masks['lips'])
            st*=.75+.25*noise(sh,2,11)*2
            col=col*(1-.22*st[...,None])+np.array([70,62,62])*.22*st[...,None]
            ms=np.exp(-((x/(1.6*r))**4+((y-(b.mousY-.16*r*(np.abs(x)/(1.6*r))**2))/(.42*r))**4))*front*(1-masks['lips'])*.6
            col=col*(1-ms[...,None])+np.array([38,28,26])*ms[...,None]
        if age>.3:
            w=noise(sh,9,21)*age*.10; col*=(1-np.abs(w))[...,None]
    return np.clip(col,0,255)
def dilate(img,mask,it=12):
    img=img.astype(np.float32); m=mask.astype(np.float32)
    for _ in range(it):
        k=np.ones((3,3),np.float32); s=cv2.filter2D(img*m[...,None],-1,k); w=cv2.filter2D(m,-1,k); new=(m==0)&(w>0)
        img[new]=(s[new]/w[new][:,None]); m[new]=1
    return img
