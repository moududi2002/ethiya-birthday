import sys, numpy as np, cv2
from PIL import Image
from chars import *
from glb import write_glb
OUT='/home/claude/out/'; import os; os.makedirs(OUT,exist_ok=True)
HB=BONES.index('head')
def top4(W):
    i=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,i,1); s=w.sum(1,keepdims=True); w=np.where(s>0,w/np.maximum(s,1e-9),[1,0,0,0]); 
    return i.astype(np.uint8),w.astype(np.float32)
def mk(b,name,f,ft,uvf,mat,morph=False,v=None,N=None,W=None,keep=None):
    """mesh from quads with (vertex,uv) splitting"""
    v=b.v if v is None else v; N=b.N if N is None else N; W=b.W if W is None else W
    t=tris(np.c_[f]) ; q=np.asarray(f); qt=np.asarray(ft)
    a=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); at=np.concatenate([qt[:,[0,1,2]],qt[:,[0,2,3]]])
    ok=(a[:,0]!=a[:,1])&(a[:,1]!=a[:,2])&(a[:,0]!=a[:,2]); a=a[ok];at=at[ok]
    key=a.astype(np.int64)*100000+at; u,inv=np.unique(key.reshape(-1),return_inverse=True)
    vi=(u//100000).astype(int); ti=(u%100000).astype(int)
    j,w=top4(W[vi]); m=dict(name=name,pos=v[vi],nrm=N[vi],uv=np.c_[uvf[ti][:,0],1-uvf[ti][:,1]],idx=inv.reshape(-1,3),mat=mat,jnt=j,wgt=w)
    if morph:
        m['morphs']={}
        bf=F[G=='body'] if morph=='body' else f
        for k,d in b.morphs.items():
            dn=vnormals(v+d,bf)-vnormals(v,bf); m['morphs'][k]=(d[vi],dn[vi])
    m['vi']=vi
    return m
def eye_tex(iris,S=256):
    y,x=np.mgrid[0:S,0:S]; # equirect-like polar: u angle, v polar from front
    im=np.zeros((S,S,3),np.float32); a=x/S*2*np.pi; r=y/S*1.0  # r: 0 front pole ->1 back pole
    R0=.158
    iris=np.array(iris,np.float32); fib=noise((S,S),2,5)*.5+noise((S,S),5,6)*.5; fib=cv2.blur(fib,(1,9))
    base=np.array([238,232,228],np.float32)
    im[:]=base; im-= (sm(r,.2,.45)*28)[...,None]*np.array([.3,1,1])
    ir=iris*(1.25-sm(r,.05,R0)[...,None]*.55)+fib[...,None]*55
    ir+= (np.exp(-((r-.085)/.03)**2)*26)[...,None]*np.array([1,.75,.5])
    m=(1-sm(r,R0-.012,R0+.012))[...,None]; im=im*(1-m)+ir*m
    ring=np.exp(-((r-R0)/.017)**2)[...,None]*.8; im=im*(1-ring)+np.array([18,11,9])*ring
    p=(1-sm(r,.06,.072))[...,None]; im=im*(1-p)+np.array([6,4,4])*p
    return Image.fromarray(np.clip(im,0,255).astype(np.uint8))
def eye_mesh(b,side,mat):
    c=b.eyeC*np.array([side,1,1]); R=b.eyeR*.985; nu,nv=28,20; P=[];N=[];U=[];I=[]
    for j in range(nv+1):
        pol=j/nv; pol=pol**1.25; th=pol*np.pi
        for i in range(nu+1):
            a=i/nu*2*np.pi; d=np.array([np.sin(th)*np.cos(a),np.sin(th)*np.sin(a),np.cos(th)])
            bulge=1+.035*np.exp(-(pol/.15)**4)
            P.append(c+d*R*bulge);N.append(d);U.append([i/nu,pol])
    for j in range(nv):
        for i in range(nu):
            k=j*(nu+1)+i; I+=[[k,k+nu+1,k+1],[k+1,k+nu+1,k+nu+2]]
    n=len(P); W=np.zeros((n,4),np.float32);W[:,0]=1; J=np.zeros((n,4),np.uint8); J[:,0]=len(b.bones)+(0 if side>0 else 1) if False else b.boneIdx['eye_l' if side>0 else 'eye_r']
    return dict(name='eye_'+('l' if side>0 else 'r'),pos=np.array(P),nrm=np.array(N),uv=np.array(U),idx=np.array(I),mat=mat,jnt=J,wgt=W)
def nearest_morph(b,P,region):
    """copy morph deltas & weights for new verts from nearest body vertices"""
    t=cKDTree(b.v[region]); d,i=t.query(P,k=3); w=1/np.maximum(d,1e-6)**2; w/=w.sum(1,keepdims=True); i=region[i]
    M={k:((x[i]*w[...,None]).sum(1),None) for k,x in b.morphs.items()}
    return M,(b.W[i]*w[...,None]).sum(1),i,w
def strands(b,roots,nrm,dirs,L,wd,seg=2,curl=0,lift=.35):
    """thin tapered hair ribbons"""
    P=[];N=[];U=[];I=[];src=[]
    for q,(p,n,d,l) in enumerate(zip(roots,nrm,dirs,L)):
        s=np.cross(d,n); s/=np.linalg.norm(s)+1e-9; k0=len(P); cur=p.copy(); dd=d.copy()
        for j in range(seg+1):
            t=j/seg; w=wd*(1-t*.85)
            P+= [cur-s*w,cur+s*w]; N+=[n,n]; U+=[[0,t],[1,t]]; src+=[q,q]
            dd=dd+n*(lift if j==0 else -curl); dd/=np.linalg.norm(dd); cur=cur+dd*l/seg
            if j<seg: a=k0+j*2; I+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    return np.array(P),np.array(N),np.array(U),np.array(I),np.array(src)
def base_parts(name,texS=1024):
    b=build_body(name); c=b.c
    b.bones=list(BONES); b.par=list(PAR); jl=list(b.J)
    def addb(n,p,pos): b.bones.append(n); b.par.append(b.bones.index(p)); jl.append(np.array(pos))
    addb('eye_l','head',b.eyeC); addb('eye_r','head',b.eyeC*[-1,1,1])
    b.addb=addb; b.jl=jl; b.boneIdx={n:i for i,n in enumerate(b.bones)}
    bf,bt,inside=face_split()
    lipm=mask_tex('lips'); uvpx=lambda t:(np.clip((VT[t][:,0]*2047).astype(int),0,2047),np.clip(((1-VT[t][:,1])*2047).astype(int),0,2047))
    ux,uy=uvpx(bt.reshape(-1)); lv=np.unique(bf.reshape(-1)[lipm[uy,ux]>.5]); b.lipv=lv
    lp=b.v[lv]; b.lipY=lp[:,1].mean(); b.lipTop=lp[np.abs(lp[:,0])<.012][:,1].max(); b.mousY=b.lipTop+.22*b.eyeR
    b.masks={n:mask_tex(n) for n in ['lips','eyelids','inside-mouth','ears']}
    lay=front_layer(b)
    def bake(faces,ft,uv,S,face):
        t=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]); tt=np.concatenate([ft[:,[0,1,2]],ft[:,[0,2,3]]])
        key=t.astype(np.int64)*100000+tt; u,inv=np.unique(key.reshape(-1),return_inverse=True); vi=u//100000; ti=u%100000
        A=np.c_[b.v[vi],b.N[vi],VT[ti]]; o,m=raster(uv[ti],inv.reshape(-1,3),A,S)
        mx=(o[...,6]*2048).astype(np.float32); my=((1-o[...,7])*2048).astype(np.float32)
        mk_={k:cv2.remap(x,mx,my,cv2.INTER_LINEAR)*m for k,x in b.masks.items()}
        col=skin_color(b,o[...,:3],o[...,3:6],o[...,6:8],face,mk_,lay); col=dilate(col,m,14)
        col[col.sum(-1)==0]=c['skin']; return Image.fromarray(col.astype(np.uint8))
    fuv=face_uv(VT)
    ftex=bake(bf[inside],bt[inside],fuv,texS,True); stex=bake(bf[~inside],bt[~inside],VT,1024,False)
    b.bf,b.bt,b.inside=bf,bt,inside; b.fuv=fuv
    return b,ftex,stex
def std(name,tex=None,color=(1,1,1),rough=.6,ds=False,alpha=None,metal=0):
    m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*color,1],'metallicFactor':metal,'roughnessFactor':rough}}
    if tex is not None: m['pbrMetallicRoughness']['baseColorTexture']={'index':tex}
    if ds: m['doubleSided']=True
    if alpha: m['alphaMode']='MASK'; m['alphaCutoff']=alpha
    return m
def head_extras(b,mats):
    """teeth, tongue, lashes; mats dict name->index"""
    o=[]
    for n in ['helper-upper-teeth','helper-lower-teeth','helper-tongue']:
        s=G==n; f=F[s]; N=vnormals(b.v,f); W=np.zeros((len(b.v),len(b.bones))); W[:,HB]=1
        o.append(mk(b,n[7:],f,FT[s],VT,mats['teeth' if 'teeth' in n else 'tongue'],morph=True,N=N,W=W))
    for n in ['helper-l-eyelashes-1','helper-r-eyelashes-1','helper-l-eyelashes-2','helper-r-eyelashes-2']:
        s=G==n; f=F[s]; N=vnormals(b.v,f); W=np.zeros((len(b.v),len(b.bones))); W[:,HB]=1
        o.append(mk(b,n[7:],f,FT[s],VT,mats['lash'],morph=True,N=N,W=W))
    return o
def merge(ms,name):
    o=dict(name=name,mat=ms[0]['mat']); k0=0; idx=[]
    for m in ms: idx.append(m['idx']+k0); k0+=len(m['pos'])
    for k in ['pos','nrm','uv','jnt','wgt']: o[k]=np.concatenate([m[k] for m in ms])
    o['idx']=np.concatenate(idx)
    if ms[0].get('morphs'): o['morphs']={k:(np.concatenate([m['morphs'][k][0] for m in ms]),None if ms[0]['morphs'][k][1] is None else np.concatenate([m['morphs'][k][1] for m in ms])) for k in ms[0]['morphs']}
    return o
if __name__=='__main__':
    for name in sys.argv[1:]:
        b,ft,st=base_parts(name)
        mats=[std('face',0,rough=.52),std('skin',1,rough=.6),std('eye',2,rough=.06),std('teeth',color=(.86,.82,.76),rough=.25),std('tongue',color=(.6,.22,.22),rough=.4),std('lash',color=(.012,.008,.008),rough=.8,ds=True)]
        ms=[mk(b,'face',b.bf[b.inside],b.bt[b.inside],b.fuv,0,morph='body',W=np.c_[b.W,np.zeros((len(b.v),2))]),mk(b,'skin',b.bf[~b.inside],b.bt[~b.inside],VT,1,W=np.c_[b.W,np.zeros((len(b.v),2))]),eye_mesh(b,1,2),eye_mesh(b,-1,2)]
        ms+=head_extras(b,{'teeth':3,'tongue':4,'lash':5})
        write_glb(OUT+name+'_base.glb',ms,b.bones,b.par,np.array(b.jl),materials=mats,images=[ft,st,eye_tex(b.c['iris'])]); ft.save(OUT+name+'_face.png')
        print(name,b.J[HB],b.eyeC,b.eyeR,os.path.getsize(OUT+name+'_base.glb')//1024)
