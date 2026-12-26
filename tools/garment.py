import numpy as np, bpy, bmesh
from scipy.spatial import cKDTree
from mh import *
from chars import *
def seg_t(p,a,b): d=b-a; return ((p-a)@d)/(d@d)
def subset(v,f):
    u,i=np.unique(f,return_inverse=True); return u,i.reshape(f.shape)
def sub1(v,f,att):
    """catmull-clark-like subdivision by blender subsurf; att: per-vertex floats (n,k)"""
    me=bpy.data.meshes.new('t'); me.from_pydata(v.tolist(),[],[tuple(dict.fromkeys(x)) for x in f.tolist()]); ob=bpy.data.objects.new('t',me); bpy.context.collection.objects.link(ob)
    gs=[ob.vertex_groups.new(name=str(k)) for k in range(att.shape[1])]
    for k,g in enumerate(gs):
        for i in np.nonzero(att[:,k]>1e-5)[0]: g.add([int(i)],float(min(1,att[i,k])),'REPLACE')
    m=ob.modifiers.new('s','SUBSURF'); m.levels=1; m.render_levels=1
    dg=bpy.context.evaluated_depsgraph_get(); e=ob.evaluated_get(dg); me2=e.to_mesh()
    V=np.empty(len(me2.vertices)*3); me2.vertices.foreach_get('co',V); V=V.reshape(-1,3)
    fc=np.array([list(p.vertices) for p in me2.polygons])
    A=np.zeros((len(V),att.shape[1]))
    for i,vt in enumerate(me2.vertices):
        for g in vt.groups: A[i,g.group]=g.weight
    bpy.data.objects.remove(ob); return V,fc,A
def boundary_loops(f):
    from collections import defaultdict
    cnt={}
    for q in f:
        for a,b in zip(q,np.roll(q,-1)):
            if a!=b: cnt[(a,b)]=1
    nxt={a:b for (a,b) in cnt if (b,a) not in cnt}
    loops=[]; seen=set()
    for s in list(nxt):
        if s in seen: continue
        l=[]; x=s
        while x not in seen and x in nxt: seen.add(x); l.append(x); x=nxt[x]
        loops.append(np.array(l))
    return loops
def lap(v,f,it,lam=.5,fix=None):
    n=len(v); from scipy.sparse import coo_matrix
    e=np.concatenate([np.stack([f[:,i],f[:,(i+1)%4]],1) for i in range(4)]); e=e[e[:,0]!=e[:,1]]; e=np.concatenate([e,e[:,::-1]]); e=np.unique(e,axis=0)
    A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); d=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(it):
        w=v+lam*(A@v/np.maximum(d,1)-v); v=w if fix is None else np.where(fix[:,None],v,w)
    return v
def sim(gv,gf,pin,cv,cf,frames=45,stiff=.6,dist=.004,mass=.3,name='g'):
    sc=bpy.context.scene
    Z=lambda p:np.c_[p[:,0],-p[:,2],p[:,1]]
    me=bpy.data.meshes.new('c'); me.from_pydata(Z(cv).tolist(),[],[tuple(dict.fromkeys(x)) for x in cf.tolist()]); co=bpy.data.objects.new('c',me); sc.collection.objects.link(co)
    m=co.modifiers.new('col','COLLISION'); co.collision.thickness_outer=dist; co.collision.cloth_friction=8
    mg=bpy.data.meshes.new('g'); mg.from_pydata(Z(gv).tolist(),[],[tuple(dict.fromkeys(x)) for x in gf.tolist()]); g=bpy.data.objects.new('g',mg); sc.collection.objects.link(g)
    vgp=g.vertex_groups.new(name='pin')
    for i in np.nonzero(pin>0)[0]: vgp.add([int(i)],float(pin[i]),'REPLACE')
    c=g.modifiers.new('cl','CLOTH'); s=c.settings; s.quality=6; s.mass=mass; s.tension_stiffness=20; s.compression_stiffness=12; s.shear_stiffness=6; s.bending_stiffness=stiff; s.air_damping=3
    s.vertex_group_mass='pin'; s.pin_stiffness=1
    c.collision_settings.distance_min=dist; c.collision_settings.collision_quality=3; c.point_cache.frame_end=frames
    sc.frame_start=1; sc.frame_end=frames
    for fr in range(1,frames+1): sc.frame_set(fr)
    e=g.evaluated_get(bpy.context.evaluated_depsgraph_get()); me2=e.to_mesh(); V=np.empty(len(me2.vertices)*3); me2.vertices.foreach_get('co',V); V=V.reshape(-1,3)
    bpy.data.objects.remove(g); bpy.data.objects.remove(co)
    return np.c_[V[:,0],V[:,2],-V[:,1]]
def push(p,tree,cv,cn,off):
    d,i=tree.query(p,k=4); w=1/(d+1e-4); w/=w.sum(1,keepdims=True)
    q=(cv[i]*w[...,None]).sum(1); n=(cn[i]*w[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    s=((p-q)*n).sum(1); k=np.maximum(0,off-s); return p+n*k[:,None]
NCH=8
def make_garment(b,waist,hem,flare,sleeve=.93,gather=(18,.012),loose=.016,neck_r=.0,dosim=True,frames=45,ring=.03,pleat=False):
    """top from helper-tights + skirt rings. returns dict with v,f,W(bone weights incl skirt chain ids),tag (0 body,1 sleeve), sleeve t"""
    T=F[G=='helper-tights']; v=b.v.copy(); W=b.W
    arm=np.zeros(len(v)); 
    for s in 'lr': arm+=W[:,[BONES.index(x+'_'+s) for x in ('upperarm','lowerarm','hand')]].sum(1)+W[:,[i for i,n in enumerate(BONES) if n.endswith('_'+s) and n.split('_')[0] in('thumb','index','middle','ring','pinky')]].sum(1)
    st=np.zeros(len(v)); J=lambda n:b.J[BONES.index(n)]
    for s,sg in (('l',1),('r',-1)):
        m=v[:,0]*sg>0; a,e,h=J('upperarm_'+s),J('lowerarm_'+s),J('hand_'+s); t2=seg_t(v,e,h); t1=seg_t(v,a,e); t=np.where(t2>0,.5+.5*t2,.5*np.minimum(t1,1)); st[m]=t[m]
    isarm=arm>.5
    keep=np.where(isarm,st<sleeve,v[:,1]>waist)
    f=T[keep[T].all(1)]
    # drop anything detached/below
    u,ff=subset(v,f); att=np.c_[W[u],isarm[u].astype(float),np.clip(st[u],0,1)]
    vv,ff,att=sub1(v[u],ff,att)
    N=vnormals(vv,ff); smv=lap(vv,ff,26); N=vnormals(smv,ff); nkf=sm(smv[:,1],b.J[BONES.index('neck_01')][1]-.05,b.J[BONES.index('neck_01')][1]+.01)[:,None]*(1-att[:,-2:-1]); vv=smv+N*(loose*(1+att[:,-2:-1]*(.25+.9*att[:,-1:]**3))*(1-.72*nkf))
    W2=att[:,:-2]; sl=att[:,-2]; stt=att[:,-1]
    loops=boundary_loops(ff); wl=min(loops,key=lambda l:vv[l][:,1].mean())
    th=np.arctan2(vv[wl][:,0],vv[wl][:,2]); 
    vv[wl,1]=vv[wl,1].mean()
    c=np.array([0,0,vv[wl][:,2].mean()]); yw=vv[wl,1].mean(); K=int(np.ceil((yw-hem)/ring)); P=[vv];Fs=[ff];prev=wl;n0=len(vv); hipJ=J('thigh_l')[1]; kneeJ=J('calf_l')[1]
    base=vv[wl]; rad=np.hypot(base[:,0],base[:,2]-c[2]); hipR=max(.155*b.c['h']/1.6,rad.max()*1.0)
    tag=[np.zeros(len(vv))]; arc=np.cumsum(np.r_[0,np.linalg.norm(np.diff(base,axis=0),axis=1)])
    for k in range(1,K+1):
        y=yw-(yw-hem)*k/K; d=yw-y; t=k/K
        g=1+flare*t**1.1; r=rad*(1-sm(d,0,.12))+np.maximum(rad,hipR*(.86+.14*np.abs(np.sin(th))))*sm(d,0,.12)
        amp=gather[1]*sm(t,0,.6)*g
        fold=np.cos(gather[0]*th)+.35*np.cos((gather[0]*2.3)*th+1.7+t*2)
        if pleat: fold=fold*.35+np.where(np.abs(th)<.55,np.cos(34*th)*1.1,0)
        rr=r*g+amp*fold
        q=np.c_[np.sin(th)*rr,np.full(len(th),y),np.cos(th)*rr*.94+c[2]]
        P.append(q); tag.append(np.full(len(q),t)); cur=n0+(k-1)*len(wl)+np.arange(len(wl)); a,b_=prev,np.roll(prev,-1); c_,d_=np.roll(cur,-1),cur
        Fs.append(np.stack([b_,a,d_,c_],1)); prev=cur
    V=np.concatenate(P); Fc=np.concatenate(Fs); tag=np.concatenate(tag); n=len(V)
    # orientation check
    N=vnormals(V,Fc); 
    pin=np.zeros(n); neckY=J('neck_01')[1]; shy=J('upperarm_l')[1]
    pin[:n0]=np.where(sl>.5,1-sm(stt,.0,.10),sm(vv[:,1],shy-.09,shy-.01)); 
    pin[:n0]=np.maximum(pin[:n0],np.where(sl>.5,.0,0))
    amp0=[vv]; 
    for k in range(1,K+1):
        y=yw-(yw-hem)*k/K; g_=1+flare*(k/K)**1.1; amp0.append(np.c_[np.sin(th)*hipR*g_,np.full(len(th),y),np.cos(th)*hipR*g_*.94+c[2]])
    REST=np.concatenate(amp0)
    if dosim:
        body=F[G=="body"]; bs=b.v.copy(); ub,fb=subset(b.v,body); tor=(b.W[ub][:,[BONES.index(x) for x in ("spine_01","spine_02","spine_03","pelvis")]].sum(1)>.6); sv=lap(b.v[ub],fb,30); bs[ub[tor]]=sv[tor]; hd=b.W[:,HBi]>.5; cf=body[~hd[body].any(1)]; u,cf2=subset(b.v,cf)
        V=sim(V,Fc,pin,bs[u],cf2,frames=frames)
        V=lap(V,Fc,1,.35)
    # weights
    nb=len(b.bones); Wt=np.zeros((n,nb+NCH*2)); Wt[:n0,:len(BONES)]=W2
    S=Wt.sum(1); 
    pel=BONES.index('pelvis'); 
    leg=[i for i,x in enumerate(BONES) if x.split('_')[0] in('thigh','calf','foot','ball')]
    Wt[:n0,pel]+=Wt[:n0][:,leg].sum(1); Wt[:n0][:,leg]=0
    for l in leg: Wt[:n0,l]=0
    tth=np.arctan2(V[:,0],V[:,2]-c[2]); 
    sk=np.arange(n)>=0
    y=V[:,1]; dw=np.clip((yw-y)/.13,0,1); dw=dw*dw*(3-2*dw); dw[:n0]=np.where(sl>.5,0,dw[:n0]); 
    s2=sm(kneeJ+.07-y,0,.14)
    ph=(tth%(2*np.pi))/(2*np.pi)*NCH; i0=np.floor(ph).astype(int)%NCH; fr=ph-np.floor(ph); i1=(i0+1)%NCH
    inherit=np.zeros((n,Wt.shape[1])); inherit[:n0]=Wt[:n0]
    # below-waist rows inherit waist-loop weights
    for k in range(K): inherit[n0+k*len(wl):n0+(k+1)*len(wl)]=Wt[wl]
    Wt=inherit*(1-dw[:,None]); r=np.arange(n)
    for ii,ww in ((i0,1-fr),(i1,fr)):
        Wt[r,nb+ii*2]+=dw*ww*(1-s2); Wt[r,nb+ii*2+1]+=dw*ww*s2
    return dict(rest=REST,v=V,f=Fc,W=Wt,sl=np.r_[sl>.5,np.zeros(n-n0,bool)],st=np.r_[stt,np.zeros(n-n0)],t=tag,n0=n0,cz=c[2],yw=yw,hem=hem,hipJ=hipJ,kneeJ=kneeJ,K=K,nl=len(wl))
HBi=BONES.index('head')
def skirt_bones(b,g):
    for i in range(NCH):
        a=i/NCH*2*np.pi; r=.12; p=np.array([np.sin(a)*r,g['hipJ'],np.cos(a)*r+g['cz']])
        b.addb(f'sk{i}_1','pelvis',p); b.addb(f'sk{i}_2',f'sk{i}_1',[p[0],g['kneeJ'],p[2]])
def membrane(P,closed,tree,cv,cn,off,it=160,fixed=None,lam=.5):
    """P (nu,nt,3) grid relaxed under tension while staying outside the collider"""
    for k in range(it):
        up=np.roll(P,1,0) if closed else np.concatenate([P[:1],P[:-1]]); dn=np.roll(P,-1,0) if closed else np.concatenate([P[1:],P[-1:]])
        l=np.concatenate([P[:,:1],P[:,:-1]],1); r=np.concatenate([P[:,1:],P[:,-1:]],1)
        Q=P+lam*((up+dn+l*1.0+r*1.0)/4-P)
        if fixed is not None: Q=np.where(fixed[...,None],P,Q)
        q=push(Q.reshape(-1,3),tree,cv,cn,off if np.isscalar(off) else off.reshape(-1)).reshape(P.shape)
        P=np.where(fixed[...,None],P,q) if fixed is not None else q
    return P
def grid_faces(nu,nt,closed):
    I=[]
    for i in range(nu if closed else nu-1):
        for j in range(nt-1): a=i*nt+j; b_=((i+1)%nu)*nt+j; I.append([a,b_,b_+1,a+1])
    return np.array(I)
