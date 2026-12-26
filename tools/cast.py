"""dress and cast the realistic avatars: python3 cast.py ethia ethia2 labiba mia ma dadi moududi npcman npcwoman"""
import sys; from rb import *; from build import strands
OUT='/home/claude/out/'; TS=1024
B=lambda n:BONES.index(n)
hx=lambda h:np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)
FING=[i for i,n in enumerate(BONES) if n.split('_')[0] in('hand','index','middle','ring','pinky','thumb')]; FEET=[i for i,n in enumerate(BONES) if n.split('_')[0] in('foot','ball')]
def arr(im,S=TS): return np.asarray(im.convert('RGB').resize((S,S),Image.LANCZOS)).astype(np.float32)
def posmap(p,S=TS):
    uv=p['U'].copy(); uv[:,1]=1-uv[:,1]; o,m=raster(uv,p['T'],np.c_[p['P'],p['N'],p['W'][:,FING].sum(1),p['W'][:,FEET].sum(1)],S); return o,m
def blur(m,s): return cv2.GaussianBlur(m.astype(np.float32),(0,0),s)
def recolor(col,mask,target,contrast=1.0,ref=None):
    """keep the photographed folds, change the dye"""
    lum=col@np.array([.3,.59,.11],np.float32); m0=np.average(lum,weights=mask+1e-6) if ref is None else ref; k=np.clip((lum/m0),.05,1.9); k=1+(k-1)*contrast; return col*(1-mask[...,None])+np.clip(hx(target)*k[...,None],0,255)*mask[...,None]
def tone(col,mask,target,core=None,keep=.0):
    c=mask if core is None else core; mean=(col*c[...,None]).sum((0,1))/c.sum(); g=hx(target)/mean; return col*(1-mask[...,None])+np.clip(col*g,0,255)*mask[...,None]
def flower(dx,dy,R,p=5): r=np.hypot(dx,dy); a=np.arctan2(dy,dx); e=R*(.62+.38*np.cos(p*a)); return (1-sm(r,e*.82,e))-.8*(1-sm(r,R*.16,R*.22))
def band(d,s,w,per=.03):
    e=np.exp(-((d-w*.06)/(w*.045))**2)+np.exp(-((d-w*.94)/(w*.045))**2); u=(s/per)%1-.5; q=(d/w-.5); dia=1-sm(np.abs(u)*1.3+np.abs(q)*1.6,.34,.42); hole=1-sm(np.abs(u)*1.3+np.abs(q)*1.6,.14,.2); dots=1-sm(np.hypot((np.abs(u)-.5)*per,q*w),w*.07,w*.11); return np.clip((e+dia-hole+dots)*((d>0)&(d<w)),0,1)
def gilt(col,g,c): 
    g=blur(np.clip(g,0,1),.6)[...,None]; n=(.8+.45*np.random.default_rng(1).random(col.shape[:2]))[...,None]; return np.clip(col*(1-g)+hx(c)*n*g,0,255)
class Cast:
    def __init__(s): s.ms=[];s.mats=[];s.ims=[]
    def img(s,a): s.ims.append(Image.fromarray(np.clip(a,0,255).astype(np.uint8)) if isinstance(a,np.ndarray) else a); return len(s.ims)-1
    def mat(s,name,a,nrm=None,ns=1.,**k):
        m=std(name,s.img(a) if a is not None else None,**k)
        if nrm is not None: m['normalTexture']={'index':s.img(nrm),'scale':ns}
        s.mats.append(m); return len(s.mats)-1
    def add(s,name,p,mat,morph=False): s.ms.append(mesh(name,p,mat,morph))
    def save(s,name,J,H):
        top=max(m['pos'][:,1].max() for m in s.ms if m['name'] in('face','cloth')); k=H/s.top if hasattr(s,'top') else H/top; 
        for m in s.ms:
            m['pos']=m['pos']*k
            if m.get('morphs'): m['morphs']={a:(d*k,n) for a,(d,n) in m['morphs'].items()}
        par=list(PAR)+[B('head')]*2; hb=getattr(s,'hair',[]); nb=BONES+XB+(['hair_1','hair_2','hair_3','hairf_l','hairf_r'] if hb else []); i=len(BONES)+2; par+=[B('head'),i,i+1,B('head'),B('head')] if hb else []; J=np.concatenate([J,np.array(hb)]) if hb else J; write_glb(OUT+name+'.glb',s.ms,nb,par,J*k,materials=s.mats,images=s.ims); print(name,{m['name']:len(m['idx']) for m in s.ms},os.path.getsize(OUT+name+'.glb')//1024,'KB',flush=True)
def nrm_img(av,kind,S=TS):
    a=arr(tex(av,kind+'_normal'),S); return a
def split_eyes(h):
    e=h['W'][:,len(BONES):].sum(1)>.5; k=e[h['T']].all(1); return sub(h,k),sub(h,~k)
def warp_head(parts,J,lm,sx=1,sy=1,sz=1,jaw=0):
    """gentle face proportions about the eye line"""
    c=np.array([0,(lm['LEye'][1]+lm['REye'][1])/2,J[B('head')][2]]); nk=J[B('neck_01')][1]
    for p in parts:
        w=sm(p['P'][:,1],nk+.02,nk+.10)[:,None]*np.clip(p['W'][:,B('head')]+p['W'][:,len(BONES):].sum(1),0,1)[:,None]; d=(p['P']-c); s=np.tile([sx,sy,sz],(len(d),1)).astype(float); s[:,0]+=jaw*sm(c[1]-.02-p['P'][:,1],0,.06); p['P']=p['P']+d*(s-1)*w
        for k in p['M']: p['M'][k]=p['M'][k]*(1+(np.array([sx,sy,sz])-1)*w)
    for k in range(2): i=len(BONES)+k; J[i]=c+(J[i]-c)*np.array([sx,sy,sz])
    for k in lm: lm[k]=c+(lm[k]-c)*np.array([sx,sy,sz]) if lm[k][1]>nk+.05 else lm[k]
def smile_boost(ps,k=1.25,base=.30):
    for p in ps:
        p['P']=p['P']+p['M']['smile']*base+p['M']['browSad']*.18
        for m in('smile','laugh'): p['M'][m]=p['M'][m]*k
def shift(p,d): p['P']=p['P']+d
def paint_tunic(c,pm,main,alt,gold,hem=.05,buti=True,trous=None,shawl=False):
    """F06 / M15 body sheets: centre column = tunic, sides = sleeves and trousers"""
    return c
def body_F06(main,alt,gold,skin,buti=True):
    P,m=posmap(F06['body']); col=arr(tex('Female_Adult_06','body_color')); x,y,z=P[...,0],P[...,1],P[...,2]; S=TS; X=np.tile(np.arange(S)/S,(S,1)); Y=X.T; sat=(col.max(-1)-col.min(-1)); hue=col[...,0]-col[...,2]
    hand=blur(((P[...,6]>.5)&(Y<.27))|((P[...,7]>.5)&(hue>70)&(Y<.30)),2)
    black=((Y>.10)&(Y<.31)&((X<.34)|(X>.66))&(col.max(-1)<75)); cloth=blur((~(hand>.4))&~black,1.2)*(1-np.clip(hand,0,1)); cent=(X>.335)&(X<.668)
    slv=(Y>.36)&(Y<.62)&~cent; tr=(Y>=.61)&~cent; c=recolor(col,cloth*(cent|slv),main,1.15,ref=95); c=recolor(c,cloth*tr,alt,1.15,ref=95)
    g=np.zeros((S,S),np.float32); hy=F06['body']['P'][(F06['body']['U'][:,0]>.36)&(F06['body']['U'][:,0]<.64)][:,1].min()+.0; cy=.0; th=np.arctan2(x,z-cy); r=np.maximum(np.hypot(x,z),.12); s=th*r; tun=cent&m
    g=np.maximum(g,band(y-hy-.008,s,.062,.042)*tun); g=np.maximum(g,band(y-hy-.082,s,.022,.022)*tun)
    if buti: iy=np.floor(y/.085); a=(x/.075+.5*(iy%2))%1-.5; g=np.maximum(g,np.clip(flower(a*.075,(y/.085-iy-.5)*.085,.0125),0,1)*tun*(y>hy+.13)*.9)
    # placket and cuffs
    g=np.maximum(g,band(x+.017,y,.034,.03)*tun*(P[...,5]>.2)*(y>1.05)); L=np.abs(x); wr=np.abs(F06J[B('hand_l')][0]); el=np.abs(x)
    ax=F06J[B('hand_l')]-F06J[B('lowerarm_l')]; q=np.stack([np.abs(x),y,z],-1)-F06J[B('lowerarm_l')]; t=(q@ax)/(ax@ax); perp=np.linalg.norm(q-t[...,None]*ax,axis=-1); an=np.arctan2(q[...,2],q[...,1]-t*ax[1]); g=np.maximum(g,band((t-.80)*np.linalg.norm(ax),an*.05,.036,.026)*slv*m)
    c=gilt(c,g,gold); c=tone(c,np.clip(hand,0,1),skin); return c,g
def triclass(p,col):
    """0 skin, 1 cloth or hair, 2 eyes and mouth, by the photographed colour under each triangle"""
    T=p['T']; uc=p['U'][T]; pts=np.concatenate([uc.mean(1,keepdims=True),uc*.6+uc.mean(1,keepdims=True)*.4],1); q=col[np.clip((pts[...,1]*TS).astype(int),0,TS-1),np.clip((pts[...,0]*TS).astype(int),0,TS-1)].mean(1); c=uc.mean(1); inn=((c[:,0]<.155)&(c[:,1]>.635)); inn|=p['W'][T][:,:,len(BONES):].sum(-1).mean(1)>.4; return np.where(inn,2,np.where((q.max(1)-q.min(1)>38)&(q.mean(1)>85),0,1))
def trimask(p,k): _,m=raster(np.c_[p['U'][:,0],1-p['U'][:,1]],p['T'][k],p['P'],TS); return cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
def scarf_F06(head,color,gold,skin,tag=True):
    """returns head texture with dyed scarf"""
    col=arr(tex('Female_Adult_06','head_color')); k=triclass(F06['head'],col); w=trimask(F06['head'],k==1); f=trimask(F06['head'],k==0); w=np.where(f>0,0,w); Y=np.tile(np.arange(TS)[:,None]/TS,(1,TS)); w=np.maximum(w,(Y<.11)&(f==0)); g=col-col.mean(-1,keepdims=True); c=recolor(np.repeat((col@np.array([.3,.59,.11],np.float32))[...,None],3,-1),np.ones(w.shape,np.float32),color,1.35,ref=208); c=col*(1-w[...,None])+c*w[...,None]; core=f*(col.mean(-1)>130); return tone(c,blur(f,2)*(1-w),skin,core=core)
def fringe(color,av='Female_Adult_06'):
    im=tex(av,'opacity_color'); a=np.asarray(im).astype(np.float32); h,w=a.shape[:2]; X=np.tile(np.arange(w)/w,(h,1)); lash=X>.645; lash&=(np.arange(h)[:,None]/h<.45); k=(a[...,:3].mean(-1)/205)[...,None]; o=np.where(lash[...,None],a[...,:3],np.clip(hx(color)*np.clip(k,.3,1.25),0,255)); return Image.fromarray(np.dstack([o,a[...,3]]).astype(np.uint8),'RGBA')
def glasses(c,J,lm,col=(.05,.03,.028)):
    ex=abs(lm['LEye'][0]); ey=lm['LEye'][1]; ez=lm['LEye'][2]; Rg=.0255; zc=ez+.0275; V=[];Fq=[]
    def tube(path,rad,closed):
        n=len(path); tg=np.roll(path,-1,0)-np.roll(path,1,0) if closed else np.gradient(path,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); a=np.cross(tg,[.01,.02,1.]) if closed else np.cross(tg,[0,1.,.05]); a/=np.linalg.norm(a,axis=1,keepdims=True); q=np.cross(tg,a); k0=sum(len(v) for v in V); an=np.arange(8)/8*2*np.pi; V.append((path[:,None]+rad*(a[:,None]*np.cos(an)[None,:,None]+q[:,None]*np.sin(an)[None,:,None])).reshape(-1,3))
        for i in range(n if closed else n-1):
            for j in range(8): Fq.append([k0+i*8+j,k0+i*8+(j+1)%8,k0+((i+1)%n)*8+(j+1)%8,k0+((i+1)%n)*8+j])
    an=np.linspace(0,2*np.pi,48,endpoint=False); lens=[]; ear=.0745
    for sd in(1,-1):
        cx=sd*(ex+.001); ring=np.c_[cx+Rg*np.cos(an),ey-.002+Rg*np.sin(an),zc-np.abs(cx+Rg*np.cos(an))*.13]; tube(ring,.00115,True); lens.append(ring); x0=abs(cx)+Rg; tube(np.array([[sd*x0,ey+.004,zc-x0*.13],[sd*(x0+.008),ey+.005,zc-.020],[sd*(ear+.001),ey+.004,ez-.030],[sd*(ear+.001),ey-.002,ez-.090]]),.0009,False)
    bx=ex-Rg; t=np.linspace(-1,1,9); tube(np.c_[t*bx,ey+.004+.003*(1-t**2),zc-.003+.003*(1-t**2)],.0010,False); V_=np.concatenate(V); Fq=np.array(Fq); W=np.zeros((len(V_),len(BONES)+2)); W[:,B('head')]=1
    c.ms.append(dict(name='glasses',pos=V_,nrm=vnormals(V_,Fq),uv=np.zeros((len(V_),2)),idx=tris(Fq),mat=c.mat('glasses',None,color=col,rough=.25,metal=.7,ds=True),jnt=top4(W)[0],wgt=top4(W)[1])); Lv=[];Lf=[]
    for ring in lens: k=len(Lv); Lv+=[ring.mean(0)+[0,0,.0012]]+list(ring); Lf+=[[k,k+1+i,k+1+(i+1)%48] for i in range(48)]
    i=c.mat('lens',None,color=(1,1,1),rough=.03); c.mats[i]['alphaMode']='BLEND'; c.mats[i]['pbrMetallicRoughness']['baseColorFactor'][3]=.03; W=np.zeros((len(Lv),len(BONES)+2)); W[:,B('head')]=1; c.ms.append(dict(name='lens',pos=np.array(Lv),nrm=np.tile([0,0,1.],(len(Lv),1)),uv=np.zeros((len(Lv),2)),idx=np.array(Lf),mat=i,jnt=top4(W)[0],wgt=top4(W)[1]))
def hairtri(p,col,lm):
    c=p['P'][p['T']].mean(1); return (triclass(p,col)==1)&~((np.abs(c[:,0])<.045)&(c[:,2]>lm['LEye'][2]-.075)&(c[:,1]<lm['LEye'][1]+.03))
def curtain_tex():
    """long hair painted from one photographed lock"""
    im=np.asarray(tex('Female_Adult_08','opacity_color').resize((2048,2048),Image.LANCZOS)).astype(np.float32); lock=im[60:1930,1790:2030]; R=np.random.default_rng(4); W_,H_=1024,1024; o=np.zeros((H_,W_,4),np.float32)
    for i in range(120):
        w=int(60+50*R.random()); l=int(H_*(.80+.22*R.random())) if i>10 else int(H_*.93); q=cv2.resize(lock,(w,l),interpolation=cv2.INTER_AREA); q=q[:,::-1] if i%2 else q; q=q.copy(); q[...,:3]*=(np.array([1.0,.93,.88])*(.55+.40*R.random())); x=int((i*.6180339%1)*(W_-w)); a=q[:min(l,H_),:,3:]/255; d=o[:len(a),x:x+w]; d[...,:3]=d[...,:3]*(1-a)+q[:len(a),:,:3]*a; d[...,3:]=np.maximum(d[...,3:],a*255)
    o[:90,:,3]=np.maximum(o[:90,:,3],255*np.linspace(1.2,0,90)[:,None].clip(0,1)*(o[:90,:,:3].sum(-1)>0)); return Image.fromarray(np.clip(o,0,255).astype(np.uint8),'RGBA')
def curtain(c,h,body,shawl,J,lm,hb):
    from garment import push,grid_faces
    nk=J[B('neck_01')]; hp=np.concatenate([x['P'] for x in(h['head'],h['opacity'])]); hn=np.concatenate([x['N'] for x in(h['head'],h['opacity'])]); fp=F06['opacity']; fk=fp['P'][:,1]<1.45; V=np.concatenate([body['P'],shawl['P'],fp['P'][fk],hp[hp[:,2]<nk[2]+.02]]); N=np.concatenate([body['N'],shawl['N'],fp['N'][fk],hn[hp[:,2]<nk[2]+.02]])
    f=((V-np.array([0,0,nk[2]+.02]))[:,[0,2]]*N[:,[0,2]]).sum(1)>0; V,N=V[f],N[f]; tree=cKDTree(V); nu,nv=34,30; ph=np.linspace(-1.62,1.62,nu); v=np.linspace(0,1,nv); y=(lm['LEye'][1]+.005)*(1-v)+(nk[1]-.50)*v; k=sm(v,.12,.40); parts=[]
    for lay,off in((0,.021),(1,.029)):
        ww=.070+.044*sm(v,.03,.36)-.012*sm(v,.6,1); wz=.088*(1-k)+.050*k; zc=(J[B('head')][2]-.004)*(1-k)+(nk[2]-.055)*k; P=np.stack([np.sin(ph)[:,None]*ww[None]*(1-.03*lay),np.tile(y,(nu,1)),zc[None]-np.cos(ph)[:,None]*wz[None]],-1)
        for it in range(40):
            Q=P.copy(); Q[1:-1]=(P[:-2]+P[2:]+2*P[1:-1])/4; Q[:,1:-1]=(Q[:,:-2]+Q[:,2:]+2*Q[:,1:-1])/4; Q[...,1]=P[...,1]; Q=push(Q.reshape(-1,3),tree,V,N,np.tile(-.004+(off+.004)*sm(v,.03,.22),nu)).reshape(P.shape); Q[...,1]=y; P=Q
        P=P+np.stack([.004*np.sin(ph*9+lay)[:,None]*np.ones(nv)[None]*k,0*P[...,0],-.004*np.cos(ph*13+lay*2)[:,None]*k[None]],-1); Fc=grid_faces(nu,nv,False); X=P.reshape(-1,3); n=vnormals(X,Fc); 
        if (n*(X-[0,0,nk[2]+.05]))[:,2].sum()<0 and False: pass
        if (n[:,2]*np.sign(X[:,2]-nk[2]-.02)).mean()<0: Fc=Fc[:,::-1]; n=-n
        uv=np.stack(np.meshgrid(np.linspace(0,1,nu),v,indexing='ij'),-1).reshape(-1,2); uv[:,0]=(uv[:,0]*.96+.02)if lay==0 else 1-(uv[:,0]*.96+.02); W=np.zeros((len(X),len(BONES)+7)); i0=len(BONES)+2; yy=X[:,1]; a=sm(hb[0][1]+.03-yy,0,.12); c2=sm(hb[1][1]+.07-yy,0,.14); c3=sm(hb[2][1]+.07-yy,0,.14); W[:,B('head')]=1-a; W[:,i0]=a*(1-c2); W[:,i0+1]=a*c2*(1-c3); W[:,i0+2]=a*c2*c3; parts.append((X,n,uv,tris(Fc),W))
    k0=0; I=[]
    for X,_,_,T,_ in parts: I.append(T+k0); k0+=len(X)
    p=dict(P=np.concatenate([q[0] for q in parts]),N=np.concatenate([q[1] for q in parts]),U=np.concatenate([q[2] for q in parts]),T=np.concatenate(I),W=np.concatenate([q[4] for q in parts]),M={}); c.add('curtain',p,c.mat('hair',curtain_tex(),rough=.62,ds=True,alpha=.4))
def longhair(c,h,col,body,shawl,J,lm):
    """lengthen the photographed hair over shoulders and back, let it rest on the clothes and hang it on spring bones"""
    from garment import push
    nk=J[B('neck_01')]; V=np.concatenate([body['P'],shawl['P'],h['head']['P'][np.unique(h['head']['T'][triclass(h['head'],col)==0])]]); N=np.concatenate([body['N'],shawl['N'],h['head']['N'][np.unique(h['head']['T'][triclass(h['head'],col)==0])]]); tree=cKDTree(V); y0=lm['MBottomLip'][1]+.012; hd=J[B('head')]
    hb=[hd+[0,-.02,-.075],np.array([0,nk[1]-.10,nk[2]-.105]),np.array([0,nk[1]-.30,nk[2]-.115]),hd+[.075,-.05,.0],hd+[-.075,-.05,.0]]; c.hair=hb; i0=len(BONES)+2
    for part in('head','opacity'):
        p=h[part]; k=hairtri(p,col,lm) if part=='head' else p['T'][:,0]>=0
        if part=='opacity': u=p['U'][p['T']].mean(1); im=np.asarray(tex('Female_Adult_08','opacity_color').resize((TS,TS))).astype(float); lash=(np.abs(p['P'][p['T']].mean(1)[:,1]-lm['LEye'][1])<.03)&(p['P'][p['T']].mean(1)[:,2]>lm['LEye'][2]); k=~lash
        vi=np.unique(p['T'][k]); P=p['P'][vi].copy(); ym=min(h['opacity']['P'][:,1].min(),h['head']['P'][np.unique(h['head']['T'][hairtri(h['head'],col,lm)])][:,1].min()); t=np.clip((y0-P[:,1])/(y0-ym),0,1.02); a_=sm(t,.0,.42); zt=nk[2]-.085+.02*np.abs(P[:,0])/.1; P[:,2]=P[:,2]*(1-a_)+np.minimum(P[:,2],zt)*a_; xs=np.abs(P[:,0]); lx=.118+.012*np.sin(P[:,1]*40+P[:,0]*30); P[:,0]=np.sign(P[:,0])*np.where(t>.1,np.minimum(xs,lx),xs)
        for _ in range(8): P=np.where(t[:,None]>.02,push(P,tree,V,N,.014),P)
        p['P'][vi]=P; W=np.zeros((len(P),p['W'].shape[1])); y=P[:,1]; a=sm(hb[0][1]+.03-y,0,.10); c2=sm(hb[1][1]+.07-y,0,.14); c3=sm(hb[2][1]+.07-y,0,.14); X=np.zeros((len(P),5)); X[:,0]=a*(1-c2); X[:,1]=a*c2*(1-c3); X[:,2]=a*c2*c3; H_=1-a; fr=np.zeros(len(P),bool); a2=sm(hb[3][1]+.02-y,0,.12); X[fr]=0; X[fr,3]=np.where(P[fr,0]>0,a2[fr],0); X[fr,4]=np.where(P[fr,0]<=0,a2[fr],0); H_=np.where(fr,1-a2,H_); W[:,B('head')]=H_
        full=np.zeros((len(p['P']),p['W'].shape[1]+5)); full[:,:p['W'].shape[1]]=p['W']; full[vi]=np.c_[W,X]; p['W']=full
        for m in p['M']: q=p['M'][m][vi]; p['M'][m][vi]=q*(t<.02)[:,None]
        # hair normals follow the new shape
        n=vnormals(p['P'],p['T']); s_=np.sign((n*p['N']).sum(1)); g=np.zeros(len(n),bool); g[vi]=t>.02; p['N'][g]=(n*np.where(s_==0,1,s_)[:,None])[g]
    curtain(c,h,body,shawl,J,lm,hb)
def plug(b,J):
    """closes the chest that the other avatar's scarf used to hide"""
    n=20; nk=J[B('neck_01')]; z0=J[B('spine_03')][2]; V=[]; ys=[nk[1]-.03,nk[1]-.07,nk[1]-.13,nk[1]-.21,nk[1]-.30]; rx=[.050,.105,.128,.128,.120]; rz=[.045,.066,.082,.092,.088]; an=np.arange(n)/n*2*np.pi
    for y,a,c_ in zip(ys,rx,rz): V.append(np.c_[np.sin(an)*a,np.full(n,y),z0+.012+np.cos(an)*c_])
    V=np.concatenate(V); T=[]
    for i in range(4):
        for j in range(n): a,b_=i*n+j,i*n+(j+1)%n; T+=[[a,a+n,b_],[b_,a+n,b_+n]]
    T=np.array(T); N=vnormals(V,T); 
    if (N*(V-[0,1.3,z0])).sum()<0: T=T[:,::-1]; N=-N
    W=np.zeros((len(V),b['W'].shape[1])); W[:,B('spine_03')]=1; k=len(b['P']); return dict(P=np.r_[b['P'],V],N=np.r_[b['N'],N],U=np.r_[b['U'],np.tile([[.5,.83]],(len(V),1))],T=np.r_[b['T'],T+k],W=np.r_[b['W'],W],M={q:np.r_[v,np.zeros((len(V),3))] for q,v in b['M'].items()},src=np.r_[b['src'],V],vi=np.r_[b['vi'],np.zeros(len(V),int)])
def beard(c,h,lm,pick,n,ln,wd,col,down=1.,name='beard',seed=3,curl=.1,lift=.15):
    R=np.random.default_rng(seed); T=h['T'][pick]; a=h['P'][T]; ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1); i=R.choice(len(T),n,p=ar/ar.sum()); u=R.random((n,2)); f=u.sum(1)>1; u[f]=1-u[f]; b=np.c_[1-u.sum(1),u]; q=lambda X:(X[T[i]]*b.reshape(n,3,*([1]*(X.ndim-1)))).sum(1); P=q(h['P']); N=q(h['N']); N/=np.linalg.norm(N,axis=1,keepdims=True); W=q(h['W'])
    k=np.clip(1-np.abs(P[:,0])/(.055 if name=='beard' else .034),0,1); D=np.c_[-P[:,0]*3 if name=='beard' else P[:,0]*28,np.full(n,-down),np.full(n,.12)]+R.normal(0,.10,(n,3)); D/=np.linalg.norm(D,axis=1,keepdims=True); L=(ln[0]+(ln[1]-ln[0])*k)*(.75+.4*R.random(n)); hp,hn,hu,hi,src=strands(None,P,N,D,L,wd,2,curl=curl,lift=lift); M={k_:q(v)[src] for k_,v in h['M'].items() if np.abs(v).max()>1e-4 and k_ in('aa','oo','smile','laugh')}; j,w=top4(W[src]); c.ms.append(dict(name=name,pos=hp,nrm=hn,uv=hu,idx=hi,mat=c.mat('moustache',None,color=col,rough=.6,ds=True),jnt=j,wgt=w,morphs={k_:(v,None) for k_,v in M.items()}))
def fix_lids(col,P,lm):
    x,y=np.abs(P[...,0]),P[...,1]; e=lm['LEye']; m=(((x-e[0])/.0185)**2+((y-e[1])/.0095)**2<1)&(P[...,2]>e[2]-.02)&(col.mean(-1)<118)&(P[...,1]>1); S_=col.shape[0]; X_=np.tile(np.arange(S_)/S_,(S_,1)); m&=~((X_>.18)&(X_<.36)&(X_.T>.84)); m=cv2.dilate(m.astype(np.uint8),np.ones((5,5),np.uint8)); i=cv2.inpaint(np.clip(col,0,255).astype(np.uint8),m,7,cv2.INPAINT_TELEA).astype(np.float32); w=blur(m,1.5)[...,None]*.86; return col*(1-w)+i*.88*w
def age_face(col,P,lm,amt):
    """soft wrinkles placed by landmarks"""
    x,y=np.abs(P[...,0]),P[...,1]; fr=sm(P[...,5],.0,.4); ex,ey=lm['LEye'][0],lm['LEye'][1]; mx,my=lm['LMouthCorner'][0],lm['LMouthCorner'][1]; nx,ny=.017,lm['MNose'][1]-.004 if 'MNose' in lm else my+.03; d=np.zeros(x.shape,np.float32)
    line=lambda a,b,w,bow=0:(lambda t:np.exp(-((np.hypot(x-(a[0]+(b[0]-a[0])*t+bow*np.sin(np.pi*t)),y-(a[1]+(b[1]-a[1])*t)))/w)**2))(np.clip(((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2),0,1))
    d+=line((nx,ny),(mx+.009,my-.003),.0022,.005)*.9+line((mx+.004,my-.004),(mx+.004,my-.024),.0022,.002)*.55
    for k in range(3): d+=line((ex+.020,ey-.002+.005*(k-1)),(ex+.036,ey-.003+.011*(k-1)),.0011)*.6
    d+=line((ex-.014,ey-.013),(ex+.016,ey-.014),.0016,0)*.7+line((ex-.012,ey-.019),(ex+.017,ey-.019),.0022,0)*.45
    for k in range(4): d+=np.exp(-((y-(ey+.036+.0085*k)-.002*np.sin(x*70+k))/.0012)**2)*(x<.040)*.5
    d*=fr*amt; hl=blur(d,2.5); n=noise(x.shape,14,5)*.10*amt*fr+noise(x.shape,5,9)*.06*amt*fr
    return np.clip(col*(1-np.clip(d,0,1)[...,None]*np.array([.30,.40,.42],np.float32)+np.clip(hl-d,0,1)[...,None]*.12+n[...,None]),0,255)
F06,F06J,F06L=load('Female_Adult_06'); F08=F08J=F08L=None
SK={'ethia':'#dcb092','labiba':'#d3a686','mia':'#bb8762','ma':'#c89773','dadi':'#c69876','moududi':'#c4926e'}
def cp(o): return {k:{**{a:(b.copy() if a!='M' else {q:w.copy() for q,w in b.items()}) for a,b in v.items()}} for k,v in o.items()}
def make(name):
    global F08,F08J,F08L; c=Cast()
    if name in('labiba','nafisa'):
        nf=name=='nafisa'; main,sc_='#5d3f7d' if nf else '#12665f','#c3aed6' if nf else '#cf9d8e'; SK.setdefault('nafisa',SK['labiba'])
        o,J,lm=cp(F06),F06J.copy(),{k:v.copy() for k,v in F06L.items()}; warp_head([o['head'],o['opacity']],J,lm,*((1.045,.965,1.0,.02) if nf else (.955,1.025,1.0))); smile_boost([o['head']]); body,g=body_F06(main,'#d9cbb0','#e3bd6b',SK[name]); bm=c.mat('cloth',body,nrm_img('Female_Adult_06','body'),.9,rough=.78); c.add('cloth',o['body'],bm)
        ht=fix_lids(scarf_F06(o,sc_,'#e3bd6b',SK[name]),posmap(o['head'])[0],lm); e,h=split_eyes(o['head']); hm=c.mat('face',ht,nrm_img('Female_Adult_06','head'),.8,rough=.62); c.add('face',h,hm,True); c.mats.append({**std('eye',0,rough=.08)}); c.mats[-1]['pbrMetallicRoughness']['baseColorTexture']={'index':c.mats[hm]['pbrMetallicRoughness']['baseColorTexture']['index']}; c.add('eyes',e,len(c.mats)-1,True); c.add('hair',o['opacity'],c.mat('hair',fringe(sc_),rough=.8,ds=True,alpha=.4),True); c.save(name,J,1.55 if nf else 1.58)
    if name in('ethia','ethia2'):
        if F08 is None: F08,F08J,F08L=load('Female_Adult_08')
        o=cp(F06); J=F06J.copy(); d=F06J[B('neck_01')]-F08J[B('neck_01')]; h=cp(F08); lm={k:v+d for k,v in F08L.items()}
        for p in(h['head'],h['opacity']): shift(p,d)
        for n in('head',): J[B(n)]=F08J[B(n)]+d
        J[len(BONES):]=F08J[len(BONES):]+d; warp_head([h['head'],h['opacity']],J,lm,1.035,.985,1.0,jaw=.03); smile_boost([h['head']])
        # the shawl of the other avatar, without its head covering
        hsrc=o['head']; kc=triclass(hsrc,arr(tex('Female_Adult_06','head_color'))); tp_=hsrc['P'][hsrc['T']]; nk=F06J[B('neck_01')]; lim=nk[1]+CUT; shawl=sub(hsrc,(kc==1)&(tp_[...,1]<lim).any(1)); l2=nk[1]+CUT+0*shawl['P'][:,2]; ov=shawl['P'][:,1]>l2; shawl['P'][ov,1]=l2[ov]; shawl['W']=shawl['W'].copy(); hw=shawl['W'][:,B('head')].copy(); shawl['W'][:,B('head')]=0; shawl['W'][:,B('neck_01')]+=hw
        v=dict(ethia=('#c9546f','#f1ddd0','#f0cf86','#f3dcc4'),ethia2=('#6f9fcf','#f4f1ea','#f6f0dc','#f7f3ea'))[name]; body,g=body_F06(v[0],v[1],v[2],SK['ethia']); o['body']=plug(o['body'],J); c.add('cloth',o['body'],c.mat('cloth',body,nrm_img('Female_Adult_06','body'),.9,rough=.75))
        c.add('scarf',shawl,c.mat('hijab',scarf_F06(o,v[3],v[2],SK['ethia']),nrm_img('Female_Adult_06','head'),.9,rough=.8,ds=True)); fr=o['opacity']; ft=fr['U'][fr['T']].mean(1); col=arr(tex('Female_Adult_08','head_color')); longhair(c,h,col,o['body'],shawl,J,lm); c.add('fringe',sub(fr,~((ft[:,0]>.645)&(ft[:,1]<.45))),c.mat('fringe',fringe(v[3]),rough=.85,ds=True,alpha=.4))
        kc=triclass(h['head'],col); f=trimask(h['head'],kc==0); X=np.tile(np.arange(TS)/TS,(TS,1)); ey=((X<.155)&(X.T>.57))|((X>.19)&(X<.345)&(X.T>.86)); isk=sm(col[...,0]-col[...,2],26,44)*sm(col.mean(-1),70,105); sk=blur(isk*(~ey),1.2); t=tone(col,sk,SK['ethia'],core=((col.mean(-1)>140)&(isk>.9)&~ey).astype(np.float32)); t=t*(1-((1-sk)*(~ey))[...,None]*.28)
        # brown eyes
        e,hd=split_eyes(h['head']); kc=hairtri(hd,col,lm); sc=hd['src'][hd['T']].mean(1); inner=kc&(sc[:,1]<F08L['Neck'][1]+.03)&(sc[:,2]>F08L['Neck'][2]-.03)&(np.abs(sc[:,0])<.12); print('inner shirt',inner.sum()); in2=(triclass(hd,col)==1)&(sc[:,1]<F08L['Neck'][1]+.005)&(sc[:,2]>F08L['Neck'][2]-.01); print('shirt front',in2.sum()); hs=sub(hd,kc&~inner&~in2); hd=sub(hd,~kc&~in2); er=(X>.19)&(X<.345)&(X.T>.86); ie=np.argmax(e['P'][:,2]+(e['P'][:,0]>0)); cx,cy=e['U'][ie]*TS; print('iris',cx,cy); YY,XX=np.mgrid[0:TS,0:TS]; d_=np.hypot(YY-cy,XX-cx)/TS; k=blur((d_<IR)&er,1.2)[...,None]; lum=t.mean(-1,keepdims=True); t=t*(1-k)+np.clip(lum*np.array([.80,.50,.30]),0,255)*k; t=fix_lids(t,posmap(h['head'])[0],lm); hm=c.mat('face',t,nrm_img('Female_Adult_08','head'),.7,rough=.60); c.add('face',hd,hm,True); c.mats.append(std('scalp',c.mats[hm]['pbrMetallicRoughness']['baseColorTexture']['index'],rough=.72,ds=True)); c.add('scalp',hs,len(c.mats)-1); c.mats.append(std('eye',c.mats[hm]['pbrMetallicRoughness']['baseColorTexture']['index'],rough=.08)); c.add('eyes',e,len(c.mats)-1,True)
        oi=np.asarray(tex('Female_Adult_08','opacity_color').resize((TS,TS),Image.LANCZOS)).astype(np.float32); oi[...,:3]*=.74; c.add('hair',h['opacity'],c.mat('hair',Image.fromarray(oi.astype(np.uint8),'RGBA'),rough=.55,ds=True,alpha=.4),True); glasses(c,J,lm); c.top=h['head']['P'][:,1].max(); c.save(name,J,1.665)
    if name in('ma','dadi','npcwoman'):
        o,J,lm=load('Female_Adult_10'); npc=name=='npcwoman'; main,bord,gold={'ma':('#9c2233','#1f4b3a','#e2b964'),'dadi':('#efe9dc','#5f8a63','#c9b06a'),'npcwoman':('#8c8c92','#77777d','#a9a9ae')}[name]; warp_head([o['head'],o['opacity']],J,lm,*((1.05,.985,1) if name=='dadi' else (1.03,1,1))); smile_boost([o['head']],1.2); P,m=posmap(o['body']); col=arr(tex('Female_Adult_10','body_color')); Y=np.tile(np.arange(TS)[:,None]/TS,(1,TS)); skin=blur((((P[...,6]>.5)|(P[...,7]>.3))&(col.max(-1)>100)&(Y<.31)),2.); foot=(P[...,7]>.4)&(col.max(-1)<=110)&(Y<.3); cl=(1-skin)*(~foot); lum=blur(col.mean(-1),.8); ct=.40 if name=='dadi' else .62; c2=recolor(np.dstack([lum]*3),cl,main,ct,ref=32); c2=np.where((cl>.5)[...,None],c2,col)
        x,y,z=P[...,0],P[...,1],P[...,2]; s=np.arctan2(x,z)*np.maximum(np.hypot(x,z),.15); g=np.zeros((TS,TS),np.float32)
        if not npc:
            dt=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); gx=np.linalg.norm(np.gradient(P[...,:3],axis=1),axis=-1); px=np.median(gx[(dt>8)&(Y>.35)&(Y<.6)]); dist=np.where(m&~((np.abs(x)<.05)&(y>.70))&(Y>.1)&(Y<.68)&(y<1.30)&(cl>.3),dt*px,9.).astype(np.float32); hy=o['body']['P'][:,1].min(); sk_=(Y>.60)&(y<.75)&(cl>.3)&m; dist=np.where(sk_,np.minimum(np.maximum(y-hy-.045,0)+.0,9),dist); mm=m&(cl>.3); bz=dist<.05; c2=np.where(bz[...,None],recolor(np.dstack([lum]*3),np.ones_like(cl),bord,ct,ref=32),c2); g=np.maximum(g,band(dist-.006,s+y,.038,.034)*mm); iy=np.floor(y/.095); a=(s/.085+.5*(iy%2))%1-.5; g=np.maximum(g,np.clip(flower(a*.085,(y/.095-iy-.5)*.095,.011,4),0,1)*(dist>.09)*mm*.85)
        c2=gilt(c2,g,gold) if not npc else c2; c2=tone(c2,np.clip(skin,0,1),SK.get(name,'#a97a58')); c.add('cloth',o['body'],c.mat('cloth',c2,nrm_img('Female_Adult_10','body') if not npc else None,.9,rough=.72 if name=='ma' else .8))
        col=arr(tex('Female_Adult_10','head_color')); Ph,_=posmap(o['head']); X=np.tile(np.arange(TS)/TS,(TS,1)); inn=(X<.345)&(X.T>.55); f=blur((col.mean(-1)>45)&~inn,3); col=tone(col,f,SK.get(name,'#a97a58'),core=((col.mean(-1)>120)&~inn).astype(np.float32)); 
        col=fix_lids(col,Ph,lm)
        if name=='ma': col=age_face(col,Ph,lm,.55)
        if name=='dadi': col=age_face(col,Ph,lm,1.05)
        e,hd=split_eyes(o['head']); hm=c.mat('face',col,nrm_img('Female_Adult_10','head') if not npc else None,.8,rough=.62); c.add('face',hd,hm,True); c.mats.append(std('eye',c.mats[hm]['pbrMetallicRoughness']['baseColorTexture']['index'],rough=.08)); c.add('eyes',e,len(c.mats)-1,True); c.add('hair',o['opacity'],c.mat('hair',tex('Female_Adult_10','opacity_color'),rough=.8,ds=True,alpha=.4),True); c.save(name,J,{'ma':1.56,'dadi':1.5,'npcwoman':1.55}[name])
    if name in('mia','moududi','npcman'):
        o,J,lm=load('Male_Adult_15'); P,m=posmap(o['body']); col=arr(tex('Male_Adult_15','body_color')); Y=np.tile(np.arange(TS)[:,None]/TS,(1,TS)); X=Y.T; cent=(X>.335)&(X<.67); hand=blur((P[...,6]>.5)&(Y>.8),2.); foot=(P[...,7]>.3)&(Y>.70)&(col.mean(-1)<150); cl=(1-np.clip(hand,0,1))*(1-blur(foot,1.5)); trous=(Y<.44)&~cent; main,alt,gold={'mia':('#1b2950','#e9e3d6','#d9b26a'),'moududi':('#efe3c6','#e7dcc2','#c4963c'),'npcman':('#c9c9cc','#8d9097','#c9c9cc')}[name]; c2=recolor(col,cl*(~trous),main,1.25,ref=205); c2=recolor(c2,cl*trous,alt,1.1,ref=200); g=np.zeros((TS,TS),np.float32); x,y,z=P[...,0],P[...,1],P[...,2]; nk=J[B('neck_01')][1]
        if name!='npcman':
            sl=(~trous)&(~cent); ax=J[B('hand_l')]-J[B('lowerarm_l')]; q=np.stack([np.abs(x),y,z],-1)-J[B('lowerarm_l')]; t=(q@ax)/(ax@ax); an=np.arctan2(q[...,2],q[...,1]-t*ax[1]); g=np.maximum(g,band((t-.78)*np.linalg.norm(ax),an*.05,.034,.024)*sl*m*(P[...,6]<.5)); fr=(P[...,5]>.15); g=np.maximum(g,band(x+.021,y,.042,.028)*m*fr*(y>nk-.36)*(y<nk-.005)*(~trous)); g=np.maximum(g,band(y-(nk-.012),np.arctan2(x,z)*.07,.030,.02)*m*(np.abs(x)<.10)*(~trous)*(P[...,6]<.1)); 
        c2=gilt(c2,g,gold); src='Male_Adult_15'
        if name=='mia':
            h,hJ,hl=load('Business_Male_05'); d=J[B('neck_01')]-hJ[B('neck_01')]+np.array([0,.004,0]); shift(h['head'],d); J[B('head')]=hJ[B('head')]+d; J[len(BONES):]=hJ[len(BONES):]+d; lm={k:v+d for k,v in hl.items()}; hd=h['head']; src='Business_Male_05'
        elif name=='npcman':
            h,hJ,hl=load('Male_Adult_17'); d=J[B('neck_01')]-hJ[B('neck_01')]+np.array([0,.004,0]); shift(h['head'],d); J[B('head')]=hJ[B('head')]+d; J[len(BONES):]=hJ[len(BONES):]+d; lm={k:v+d for k,v in hl.items()}; hd=h['head']; src='Male_Adult_17'
        else: hd=o['head']
        warp_head([hd],J,lm,*({'mia':(.99,1.0,1),'moududi':(1.05,.985,1),'npcman':(1,1,1)}[name])); smile_boost([hd],1.25); hc=arr(tex(src,'head_color')); Ph,_=posmap(hd); inn=(X<.345)&(Y>.55); skin=((hc[...,0]-hc[...,2])>28)&(hc.mean(-1)>70)&~inn&(Y<.75); core=(skin&(hc.mean(-1)>110)).astype(np.float32)
        if name=='mia':
            gx,gy=lm['MBottomLip'][0],lm['MBottomLip'][1]; go=(np.abs(Ph[...,0])<.030)&(Ph[...,1]<gy-.006)&(Ph[...,1]>gy-.048)&(Ph[...,5]>-.2)&(X>.3)&(X<.7)&(Y<.65); mk=cv2.dilate(go.astype(np.uint8),np.ones((9,9),np.uint8)); inp=cv2.inpaint(np.clip(hc,0,255).astype(np.uint8),mk,9,cv2.INPAINT_TELEA).astype(np.float32); w=blur(mk,4)[...,None]; hc=hc*(1-w)+(inp+(noise((TS,TS),3,3)*14+noise((TS,TS),9,5)*8)[...,None])*w
        moust=None
        w=blur(skin,4) ; hc=tone(hc,w*(hc.mean(-1)>60),SK.get(name,'#9a6a49'),core=core); 
        hc=fix_lids(hc,Ph,lm)
        if name=='mia':
            ut=lm['MUpperLip'][1]; ax_=np.abs(Ph[...,0]); u_=ax_/.031; top=ut+.0135-.0075*u_**2; bot=ut+.0030-.0062*u_**2+.0012*np.exp(-(ax_/.004)**2); st=noise((TS,TS),2,71)*.9+cv2.resize(noise((TS//6,TS),2,72),(TS,TS),interpolation=cv2.INTER_LINEAR)*1.3; dn=sm(top-Ph[...,1]+st*.0022,-.0012,.0030)*sm(Ph[...,1]-bot+st*.0026,-.0014,.0022)*(1-sm(u_+st*.10,.84,1.03))*(Ph[...,5]>-.1)*(Ph[...,2]>lm['LEye'][2]-.01)*(X>.3)*(X<.7)*(Y<.62); dn=dn*(1-.45*np.exp(-(ax_/.0022)**2)); hc=hc*(1-.86*dn[...,None])+np.array([24,17,14])*(1+st[...,None]*.9)*.86*dn[...,None]
        if name=='moududi': cap=(Y>.62)&(X>.28)&~inn; hc=np.where(cap[...,None],np.clip(hc*np.array([1.12,1.0,.78]),0,255),hc)
        c.add('cloth',o['body'],c.mat('cloth',tone(c2,np.clip(hand,0,1),SK.get(name,'#9a6a49')),nrm_img('Male_Adult_15','body') if name!='npcman' else None,.9,rough=.8)); e,hh=split_eyes(hd); hm=c.mat('face',hc,nrm_img(src,'head') if name!='npcman' else None,.8,rough=.62); c.add('face',hh,hm,True); c.mats.append(std('eye',c.mats[hm]['pbrMetallicRoughness']['baseColorTexture']['index'],rough=.08)); c.add('eyes',e,len(c.mats)-1,True)
        tc=hh['P'][hh['T']].mean(1); tn=hh['N'][hh['T']].mean(1); by=lm['MBottomLip'][1]; mw=hh['W'][hh['T']][...,B('head')].mean(1); ez=lm['LEye'][2]
        if name=='moududi':
            q=arr(tex(src,'head_color')); uc=hh['U'][hh['T']].mean(1); dk=q[np.clip((uc[:,1]*TS).astype(int),0,TS-1),np.clip((uc[:,0]*TS).astype(int),0,TS-1)].mean(1)<95; pick=dk&(tc[:,1]<by-.004)&(tc[:,1]>by-.075)&(tc[:,2]>ez-.085)&(uc[:,1]<.7)&(tn[:,1]<.5); print('beard faces',pick.sum()); beard(c,hh,lm,pick,3200,(.012,.044),.0006,(.014,.010,.008),curl=.16)
        if name=='mia':
            ut=(lm['MUpperLip'][1]); pick=(np.abs(tc[:,0])<.030)&(tc[:,1]>ut+.001)&(tc[:,1]<ut+.011)&(tc[:,2]>ez+.005)&(tn[:,2]>.2); print('moustache faces',pick.sum()); beard(c,hh,lm,pick,420,(.0018,.0052),.00026,(.012,.008,.006),down=.9,name='moustache',curl=.02,lift=.05)
        c.top=hh['P'][:,1].max(); c.save(name,J,{'mia':1.78,'moududi':1.74,'npcman':1.68}[name])
CUT=.058; IR=.0215
if __name__=='__main__':
    for a in sys.argv[1:]: make(a)
